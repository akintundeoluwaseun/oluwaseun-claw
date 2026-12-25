"""Speed trial: how long everyday requests take with the REAL brain, and where the time goes.

    python scripts/speed_trial.py --port 18765 --token T --log DATA_DIR/logs/claw.log --out report.json [--label before]

The backend must already be running with a brain chosen. For each request this records the wall time
and, from the backend's log, every brain call: prompt tokens, tokens reused from llama-server's cache,
seconds spent reading the prompt and seconds spent writing the reply. Built for a weak computer
(two cores, no graphics card), which is where slowness shows.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from real_trial import Api, run_task  # noqa: E402

TASKS = [
    {"id": "hi", "task": "hi"},
    {"id": "talk", "task": "What is the difference between RAM and storage?", "mode": "talk"},
    {"id": "find-pdfs", "task": "Find every PDF in my Documents folder and list them by date"},
    {"id": "spreadsheet", "task": "Create a spreadsheet of five Nigerian states and their capitals and save it in Documents"},
    {"id": "flyer", "task": "Make a square flyer for 'Seun Laptop Repairs' in Ado Ekiti, 20% off this week, and save it in Documents"},
    {"id": "follow-up", "task": "Now make the same flyer as a story size", "follow": "flyer"},
    {"id": "invoice", "task": "Read invoice.pdf in my Documents folder and tell me the total amount due"},
    {"id": "long-doc", "task": "Read contract.pdf in my Documents folder and tell me the monthly service fee"},
    {"id": "two-jobs", "task": "Find invoice.pdf in Documents, then copy it into a new folder called Backup"},
]


def model_calls(log: Path, start: int) -> tuple[list[dict], int]:
    calls = []
    with log.open("rb") as fh:
        fh.seek(start)
        for line in fh.read().decode("utf-8", "replace").splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if rec.get("msg") == "model timings":
                calls.append(rec.get("fields") or {})
    return calls, log.stat().st_size


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--token", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--per-task-seconds", type=int, default=1800)
    a = ap.parse_args()
    api, log = Api(a.port, a.token), Path(a.log)
    only = {x for x in a.only.split(",") if x}
    results, threads = [], {}
    for t in TASKS:
        if only and t["id"] not in only:
            continue
        pos = log.stat().st_size if log.exists() else 0
        body = {"task": t["task"], **({"mode": t["mode"]} if t.get("mode") else {})}
        if t.get("follow") in threads:
            body["thread_id"] = threads[t["follow"]]
        # run_task posts only the text; post the full body here and reuse its polling.
        r = run_task(_Wrapped(api, body), t["task"], a.per_task_seconds)
        threads[t["id"]] = r.get("thread_id") or r.get("id")
        calls, _ = model_calls(log, pos)
        r.update(id_=t["id"], calls=calls, prompt_tokens=sum(c.get("prompt_tokens") or 0 for c in calls),
                 cached_tokens=sum(c.get("cached_tokens") or 0 for c in calls),
                 prompt_s=round(sum(c.get("prompt_s") or 0 for c in calls), 1),
                 reply_s=round(sum(c.get("reply_s") or 0 for c in calls), 1))
        results.append(r)
        print(f"{t['id']:12} {r['status']:10} {r['seconds']:7.1f}s  calls={len(calls)} prompt={r['prompt_tokens']} "
              f"(cached {r['cached_tokens']}) read={r['prompt_s']}s write={r['reply_s']}s", flush=True)
    Path(a.out).write_text(json.dumps({"label": a.label, "results": results}, indent=1, default=str), encoding="utf-8")
    return 0


class _Wrapped:
    """Api whose task POST carries the extra fields (mode, thread)."""

    def __init__(self, api: Api, body: dict):
        self.api, self.body = api, body

    def call(self, method, path, body=None, timeout=60):
        if method == "POST" and path == "/tasks/run":
            code, res = self.api.call(method, path, self.body, timeout)
            if isinstance(res, dict) and res.get("thread_id"):
                self.thread_id = res["thread_id"]
            return code, res
        return self.api.call(method, path, body, timeout)


if __name__ == "__main__":
    raise SystemExit(main())
