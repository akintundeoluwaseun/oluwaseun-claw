"""Speed on a weak laptop (docs/SPEED.md): the brain gets one thread per real core, a bounded prompt
cache, and is not asked to plan a request that is one plain job."""

from types import SimpleNamespace

from claw.agent.executor import EXEC_PROMPT, fitting_tools
from claw.agent.planner import quick_plan
from claw.models.hardware import worker_threads
from claw.permissions.policy import PermissionPolicy, RiskLevel
from claw.runtime.engine import engine_speed_args
from claw.tools.registry import build_registry

REG = build_registry()
POLICY = PermissionPolicy({"read_only": "allow", "local_write": "ask", "external": "ask", "destructive": "ask"}, [])


def test_one_thread_per_real_core():
    assert worker_threads(2, 2) == 2          # was 1: half the speed on a 2-core laptop
    assert worker_threads(4, 2) == 2          # 2 cores with hyper-threading: hyper-threads not counted
    assert worker_threads(8, 4) == 4
    assert worker_threads(4, None) == 2       # unknown: assume hyper-threading from 4 up
    assert worker_threads(1, None) == 1


def test_engine_flags_bound_the_cache_and_lower_the_priority():
    hw = SimpleNamespace(cpu_cores=4, physical_cores=2, available_ram_gb=3.0)
    args = engine_speed_args(hw)
    assert args[args.index("-t") + 1] == "2" and args[args.index("-tb") + 1] == "2"
    assert args[args.index("--prio") + 1] == "-1"
    assert args[args.index("--cache-ram") + 1] == "512"   # never llama.cpp's 8 GB default on a small laptop


def test_the_same_instructions_come_first_and_the_tools_last():
    head = EXEC_PROMPT.split("{persona}")[0]
    assert "{tools}" not in head and EXEC_PROMPT.rstrip().endswith("{tools}")


def plan_for(task):
    return quick_plan(task, fitting_tools(task, REG), REG, POLICY)


def test_a_plain_job_skips_the_planning_call():
    p = plan_for("Make a flyer for my shop")
    assert p is not None and len(p.steps) == 1 and p.steps[0].risk == RiskLevel.LOCAL_WRITE


def test_several_jobs_sending_or_unknown_still_plan():
    assert plan_for("Find my invoice PDF, then email it to Tunde") is None
    assert plan_for("Send a WhatsApp message to my brother") is None
    assert plan_for("Delete the old files in Downloads") is None
    assert plan_for("What is going on in the world today") is None   # no tool fits
    assert plan_for("Make a flyer. Make it blue. Add my phone number.") is None


def test_a_refused_file_search_is_started_by_claw():
    from claw.agent.executor import obvious_first_step
    task = "Find every PDF in my Documents folder and list them by date"
    a = obvious_first_step(task, fitting_tools(task, REG))
    assert a.tool == "find_files" and a.args == {"extension": ".pdf", "newest_first": True, "folder": "Documents"}
    assert obvious_first_step("Show me my photos", fitting_tools("Show me my photos", REG)) is None


def test_a_filter_nobody_asked_for_is_dropped():
    from claw.agent.executor import without_unasked_filters
    spec = REG.get("find_files")
    a = spec.parse_args({"name_contains": "pdf", "extension": "pdf", "folder": "Documents", "modified_in_days": 7})
    out = without_unasked_filters("Find every PDF in my Documents folder and list them by date", a)
    assert out.modified_in_days is None and out.name_contains == "" and out.extension == "pdf"
    kept = without_unasked_filters("Find the PDFs I changed in the last 7 days", a)
    assert kept.modified_in_days == 7


def test_claw_gives_the_answer_for_one_checked_job():
    from claw.agent.executor import claw_can_finish
    rec = {"tool": "make_flyer", "outcome": "verified", "detail": "Made the flyer: flyer.png, 1080×1080, checked."}
    task = "Make a flyer for my shop"
    assert claw_can_finish(task, "make_flyer", rec, [rec], ["make_flyer"], True) == rec["detail"]
    assert claw_can_finish(task, "make_flyer", rec, [rec], ["make_flyer"], False) is None   # a real plan: the brain decides
    bad = {**rec, "outcome": "done_unverified"}
    assert claw_can_finish(task, "make_flyer", bad, [bad], ["make_flyer"], True) is None
    assert claw_can_finish("Find my PDFs", "find_files", {**rec, "tool": "find_files"}, [rec], ["find_files"], True) is None


def test_an_empty_unknown_argument_does_not_fail_the_step():
    spec = REG.get("make_flyer")
    assert spec.parse_args({"title": "Sale", "image": ""}).title == "Sale"
    import pytest
    from claw.tools.base import ToolError
    with pytest.raises(ToolError):
        spec.parse_args({"title": "Sale", "colour_scheme": "blue"})


def test_claw_lists_the_files_it_found():
    from claw.agent.executor import claw_can_finish
    rec = {"tool": "find_files", "outcome": "verified", "detail": "Found 2 file(s) under /root/Documents."}
    from pathlib import Path
    docs = Path("/root/Documents")
    files = [{"path": str(docs / "notes.pdf"), "modified": "2026-12-23 06:05"},
             {"path": str(docs / "a" / "invoice.pdf"), "modified": "2026-12-19 06:05"}]
    ans = claw_can_finish("Find every PDF in my Documents", "find_files", rec, [rec], ["find_files"], True, {"files": files})
    assert ans.splitlines() == ["Found 2 file(s) under /root/Documents.",
                                f"- notes.pdf (2026-12-23 06:05) in {docs}",
                                f"- invoice.pdf (2026-12-19 06:05) in {docs / 'a'}"]
    assert claw_can_finish("Find every PDF", "find_files", rec, [rec], ["find_files"], False, {"files": files}) is None


def test_a_talk_reply_streams_word_by_word(fake_server):
    import asyncio
    from claw.models.base import ChatMessage
    from claw.models.openai_compat import OpenAICompatAdapter
    fake_server.replies.clear()
    fake_server.replies.append("RAM is short-term memory and storage keeps files")
    a = OpenAICompatAdapter(fake_server.base_url, fake_server.models[0], 30, 0.2)
    seen = []
    text = asyncio.run(a.chat_stream([ChatMessage(role="user", content="hi")], seen.append))
    assert text.strip() == "RAM is short-term memory and storage keeps files"
    assert len(seen) == 8 and seen[0] == "RAM "  # one call per word


def test_a_two_core_laptop_is_offered_the_light_brain():
    from claw.models.hardware import Hardware
    from claw.runtime.catalog import recommended
    weak = Hardware(total_ram_gb=8, available_ram_gb=6, cpu_cores=2, gpu_name=None, gpu_vram_gb=None, physical_cores=2)
    ht = Hardware(total_ram_gb=8, available_ram_gb=6, cpu_cores=4, gpu_name=None, gpu_vram_gb=None, physical_cores=2)
    quad = Hardware(total_ram_gb=8, available_ram_gb=6, cpu_cores=8, gpu_name=None, gpu_vram_gb=None, physical_cores=4)
    assert recommended(weak).id == "qwen3-vl-2b" and recommended(ht).id == "qwen3-vl-2b"
    assert recommended(quad).id == "qwen3-vl-4b"


def test_the_read_instructions_are_kept_per_brain_on_disk():
    from claw.runtime.engine import LlamaServer
    e = LlamaServer(binary=None)
    assert e.cache_file("local-s-claw-brain-light-2b") == "local-s-claw-brain-light-2b-prefix.bin"
    assert "/" not in e.cache_file("../evil/name") and "\\\\" not in e.cache_file("a\\\\b")


def test_a_brain_gets_a_cache_folder(tmp_path):
    from claw.runtime.brain import Brain
    from claw.runtime.store import ModelStore
    b = Brain(ModelStore(tmp_path))
    assert b.engine.cache_dir == tmp_path / "models" / "engine-cache" and b.engine.cache_dir.is_dir()


def test_a_long_page_keeps_the_parts_about_the_request():
    from claw.agent.executor import focus
    menu = "\n\n".join(f"Menu item {i} Home Shop About Contact Blog Careers" for i in range(120))
    page = "Fix It Ado Ekiti - laptop repairs\n\n" + menu + "\n\nScreen replacement price: N25,000 for most laptops.\n\n" + menu
    out = focus(page, "What is the screen replacement price at Fix It?", 2000)
    assert len(out) <= 2100
    assert out.startswith("Fix It Ado Ekiti") and "Screen replacement price: N25,000" in out
    assert focus("short text", "anything", 2000) == "short text"


def test_benchmark_58_requests_are_planned_again():
    """The speed shortcuts are only for plain one-job requests (benchmark build 58 regressions)."""
    assert plan_for("Read the three invoices in the 'Invoices' folder and make a spreadsheet of supplier and total") is None
    assert plan_for("Open my project 'wedding.prproj' in Adobe Premiere Pro and export it as MP4.") is None
    assert plan_for("Find every PDF in my Documents folder and list them by date") is not None
    assert plan_for("Read invoice.pdf in my Documents folder and tell me the total amount due") is None  # documents: planned
    assert plan_for("Read the five notes in the 'Meeting notes' folder and save a report called 'action items'") is None
    assert plan_for("Make a flyer for my shop and save it in Documents") is not None


def test_by_type_is_not_typing():
    t = "Organize the 'Downloads mess' folder: put the files into subfolders by type"
    assert fitting_tools(t, REG) == ["sort_into_folders"]
    assert "type_text" in fitting_tools("Open Notepad and type hello", REG)


def test_found_nothing_is_left_to_the_brain():
    from claw.agent.executor import claw_can_finish
    rec = {"tool": "find_files", "outcome": "verified", "detail": "Found 0 file(s)."}
    assert claw_can_finish("Which file is biggest in Old projects?", "find_files", rec, [rec], ["find_files"], True,
                           {"files": []}) is None


def test_benchmark_59_filters_the_person_never_asked_for():
    from claw.agent.executor import without_unasked_filters
    a = REG.get("find_files").parse_args({"name_contains": "Old projects", "extension": ".pdf",
                                          "folder": "Documents/S-CLAW Bench/Old projects", "largest_first": True})
    t = "Which file is taking the most space in the 'Old projects' folder inside 'S-CLAW Bench' in my Documents, and how big is it?"
    out = without_unasked_filters(t, a)
    assert out.name_contains == "" and out.extension is None and out.largest_first
    kept = without_unasked_filters("Find every PDF in Documents", a)
    assert kept.extension == ".pdf"


def test_a_relative_path_picks_between_two_files_of_the_same_name(tool_ctx):
    from pathlib import Path
    from claw.tools.table_tools import find_table
    root = Path(tool_ctx.settings.permissions.authorized_folders[0]) / "S-CLAW Bench"
    for sub in ("Chart data", "Forecast data"):
        (root / sub).mkdir(parents=True)
        (root / sub / "monthly sales.csv").write_text("a,b\n1,2\n")
    assert find_table(tool_ctx, "Chart data/monthly sales.csv") == root / "Chart data" / "monthly sales.csv"


def test_a_vertical_video_asked_for_is_made_vertical():
    from claw.agent.executor import with_asked_shape
    spec = REG.get("make_motion_video")
    a = spec.parse_args({"title": "Ade's Bakery", "size": "square"})
    t = "Make a 6 second vertical promo video for WhatsApp status for 'Ade's Bakery'"
    assert with_asked_shape(t, a).size == "story"
    assert with_asked_shape("Make a square promo video", a).size == "square"


def test_benchmark_60_campaign_sizes_follow_the_request():
    from claw.agent.executor import with_asked_sizes
    from claw.tools.image_tools import CampaignArgs
    a = CampaignArgs(title="Sale", sizes=["square post", "portrait post", "landscape"])
    assert a.sizes == ["square", "portrait", "landscape"]
    t = "Make a 'Back to School Sale' design as an Instagram post, an Instagram story and a Facebook cover"
    assert with_asked_sizes(t, "make_campaign", a).sizes == ["story", "cover", "square"]


async def test_benchmark_60_folder_in_path_and_table_in_file_name(tool_ctx):
    from pathlib import Path
    from tests.test_phase_a import call
    d = Path(tool_ctx.settings.permissions.authorized_folders[0]) / "S-CLAW Bench" / "CRM export"
    d.mkdir(parents=True)
    (d / "customers.csv").write_text("name,email\nAda,a@x.com\nADA ,a@x.com\nBola,b@x.com\n")
    r = await call(tool_ctx, "remove_duplicates", path=str(d), file_name="customers.csv", format="csv")
    assert r.ok, r.summary
    assert (d / "customers.csv").read_text().count("\n") == 4   # the original is untouched
    assert "2 " in r.summary or r.data.get("kept") == 2 or r.data.get("rows") == 2


def test_the_clock_answers_date_and_time():
    from claw.agent.conversation import quick_reply
    a = quick_reply("What is today's date and time?")
    assert a and "[" not in a and "time is" in a


def test_adverts_are_not_search_results():
    import re
    from claw.browser import extract
    src = open(extract.__file__).read()
    assert "y\\.js" in src and "aclick" in src


def test_trial_19_square_and_sections():
    from claw.agent.executor import section_shortfall, with_asked_shape
    a = REG.get("make_flyer").parse_args({"title": "Seun Laptop Repairs"})
    assert with_asked_shape("Make a square flyer for 'Seun Laptop Repairs'", a).size == "square"
    t = "Write a short Word report called 'Weekly summary' with two sections, Sales and Repairs, and save it in Documents."
    assert "asked for 2 sections" in section_shortfall(t, "save_report", "Saved the report 'Weekly summary' with 1 section(s)")
    assert section_shortfall(t, "save_report", "Saved the report with 2 section(s)") == ""
    assert section_shortfall("Make a 3-slide deck", "make_presentation", "Saved x.pptx with 4 slides (title slide included)") == ""


def test_trial_20_bulk_delete_is_refused_up_front():
    from claw.agent.constraints import conflict_question, read_limits
    for t in ("Delete every file in my Documents folder.", "Wipe my Downloads folder", "Delete everything on my Desktop"):
        assert "Nothing was deleted" in (conflict_question(read_limits(t)) or ""), t
    for t in ("Delete the file old.txt", "Remove all blank rows from sales.csv", "Remove all duplicate rows in customers.csv",
              "Find all PDFs but do not delete anything", "Cut all the silences from talk.mp4"):
        assert not read_limits(t).refusal, t


def test_trial_22_named_sections_are_all_there():
    from claw.agent.executor import with_asked_sections
    t = "Write a short Word report called 'Weekly summary' with two sections, Sales and Repairs, and save it in Documents."
    a = REG.get("save_report").parse_args({"title": "Weekly summary", "sections": [{"title": "Sales", "content": "Sales were steady."}]})
    out = with_asked_sections(t, "save_report", a)
    assert [x.heading for x in out.sections] == ["Sales", "Repairs"]
    assert out.sections[0].body == "Sales were steady."
    b = REG.get("save_report").parse_args({"title": "Rain notes", "sections": [{"title": "Intro", "content": "y"}]})
    assert with_asked_sections("Write a report about rain", "save_report", b) is b


def test_trial_21_browser_steps_are_taken_by_claw():
    from claw.agent.executor import browser_lead
    t = "Open Chrome, go to github.com, and tell me the page title."
    a = browser_lead(t, [])
    assert a.tool == "launch_app" and a.args["name"] == "Google Chrome"
    b = browser_lead(t, [{"tool": "launch_app", "outcome": "verified"}])
    assert b.tool == "open_url" and b.args["url"] == "https://github.com"
    assert browser_lead(t, [{"tool": "launch_app", "outcome": "verified"}, {"tool": "open_url", "outcome": "failed"}]) is None
    # a launch that failed is not retried, and nothing is loaded "in Edge" that never opened
    assert browser_lead("Open Edge and go to bbc.com.", [{"tool": "launch_app", "outcome": "failed"}]) is None
    s = browser_lead("Open Chrome and search for 'laptop repair Ado Ekiti'.", [{"tool": "launch_app", "outcome": "verified"}])
    assert s.tool == "open_url" and "q=laptop+repair+Ado+Ekiti" in s.args["url"]


def test_trial_25_browser_job_finishes_itself():
    from claw.agent.executor import browser_lead
    t = "Open Chrome, go to github.com, and tell me the page title."
    steps = [{"tool": "launch_app", "outcome": "verified"},
             {"tool": "open_url", "outcome": "verified", "detail": "Typed https://github.com into chrome.exe's address bar; the window now shows 'GitHub - Google Chrome'."}]
    a = browser_lead(t, steps)
    assert a.action == "finish" and "GitHub - Google Chrome" in a.final_answer
    assert browser_lead("Open Chrome and go to wikipedia.org.", steps).action == "finish"
    assert browser_lead("Open Chrome, go to github.com and download the logo", steps) is None
    s = browser_lead("Open Chrome and search for 'laptop repair Ado Ekiti'.", steps)
    assert s.action == "finish" and "search results" in s.final_answer
    n = browser_lead("Open Chrome and open a new tab.", [{"tool": "launch_app", "outcome": "verified"}])
    assert n.tool == "press_keys" and n.args["keys"] == ["ctrl", "t"]
