# Speed on a budget laptop

Measured on 25 December 2026 on a machine like a cheap laptop: **2 processor cores, 8 GB of memory, no graphics card**. I used the Light brain (Qwen3-VL 2B, Q4_K_M) and llama.cpp built for the CPU (AVX2).
The tool is `scripts/speed_trial.py`. It runs real requests through S-CLAW's own API with the real brain. For each brain call it reads, from `claw.log`, how many prompt tokens were read, how many came from the cache, and how long the reading and the writing took. Each brain call now logs a `model timings` line, so a slow request on someone's laptop can be explained from their log file.

## Results

Wall time per request, including approvals and checks. ✗ means the request did not get done.

| Stage | Talk reply | Find my PDFs, list by date | Spreadsheet of 5 states | Square flyer | "Same flyer, story size" |
|---|---|---|---|---|---|
| Before (today's code) | 20 s | 144 s ✗ | 111 s | 135 s | 207 s ✗ |
| + one thread per real core | 18 s | 78 s ✗ | 75 s | 89 s | 66 s |
| + no planning call for one plain job, fixed instructions first | 17 s | 83 s ✗ | 41 s | 57 s | 48 s ✗ |
| + first reply must call a fitting tool | 15 s | 51 s | 36 s | 45 s | 38 s |
| + Claw writes the answer, tool names cached, engine primed | 14 s | 30 s | 20 s | 27 s | 29 s |
| + file list written by Claw, compact cache | 14 s | **15 s** | **18 s** | **24 s** | **27 s** |
| **Final, after the accuracy fixes below** | 14 s | **15 s** | **20 s** | **30 s** | **29 s** |

In the final trial, all 9 requests were done correctly. That includes the invoice total (36 s), the fee on page 2 of a contract (41 s) and the two-step copy (72 s), all of which go through a plan again.

Talk replies now stream into the window as they are written. The first words appear in about 2 s instead of after the whole reply.

Other measurements:
- **Document question** ("Read invoice.pdf and tell me the total"): 17 s, correct (N37,500).
- **Two-step request** ("Find invoice.pdf, then copy it into a new folder called Backup"): 56–66 s with the planning call, correct in 2 of 3 runs. In the other run, S-CLAW's guard caught the Light brain claiming a copy it never made.
- **Reading a screenshot** (1920×1080) with the Light brain's vision file: 153 s before, 25 s now. It still read the heading and the card names.
- **Standard brain (4B) on the same machine**, all changes in: every request in the trial done correctly:
  - Talk: 15 s;
  - find PDFs: 29 s;
  - spreadsheet: 30 s;
  - flyer: 48 s;
  - follow-up: 59 s;
  - invoice total: 39 s;
  - fee on page 2 of a contract: 59 s;
  - two-step copy: 105 s.

  That is about twice the Light brain's time, which is why two-core laptops are offered Light.
- **Memory**: the engine with the Light brain went from 3.3 GB to 2.4 GB resident.

## What changed, and why it helps

1. **One brain thread per real core.** Before, a 2-core laptop got *one* thread, which halved the speed (llama-bench: reading 34 → 68 tokens/s, writing 6.9 → 13.4 tokens/s). Hyper-threads are no longer counted, because they slow llama.cpp down. The engine runs at below-normal priority, so the mouse and the window stay smooth while it works.
2. **Fixed instructions first, the per-request part last.** The rules, S-CLAW's identity and every tool's name (about 1,350 tokens) are the same in every request. They now come first, so llama-server reuses them from its prompt cache. The tools that fit the request, the limits and the memories come after.
3. **The engine is primed at start-up, and remembers it.** After priming, the cache is saved to disk (`models/engine-cache`, about 80 MB for Light) and restored in 0.03 s whenever the engine starts again, including after the idle unload. Measured: the first request after a restart took 27 s with the restore, where it would otherwise re-read about 1,350 tokens (about 21 s).
   **The engine is primed at start-up.** Once the brain is loaded, it reads the fixed instructions and the planning prompt in the background. The first request then finds them in the cache.
4. **No planning call for one plain job.** For "make a flyer for my shop", the plan was "make the flyer", and writing it took the brain 20–60 s. When the tools for a request are known and the request is a single job, S-CLAW writes the one-step plan itself. Requests with several jobs, or that send, pay or delete, are still planned by the brain. Plans are also shorter now: `expected_result` was written for every step and read by nothing.
5. **The first reply must call a fitting tool.** The grammar given to llama-server allows only a tool call to one of the fitting tools. Before, the Light brain often answered "I will create the flyer…" and lost a whole turn to being sent back.
6. **Claw writes the answer for one checked job.** When a single job's tool has made and checked its file, that tool's own report is the answer. For "find every PDF", Claw lists the files itself. This saves a whole brain turn, and the file names and dates can't be misquoted.
7. **Fewer wasted turns:**
   - When the brain refuses to start a job whose first step is obvious, Claw takes that step at the first refusal instead of after two pushbacks.
   - A date filter nobody asked for is dropped. It once hid one PDF out of three.
   - An unknown argument left empty is ignored instead of failing the step.
8. **Bounded memory:**
   - The prompt cache is capped (`--cache-ram` 512–2048 MB, by free memory) instead of llama.cpp's 8 GB default.
   - The brain's working memory is stored at 8 bits (`-ctk/-ctv q8_0` with flash attention). It runs at the same speed and saves 448 MB for Light. If the engine refuses it, the engine restarts without it.
9. **Long pages and documents are focused on the request.** A page, file or document the brain reads is cut to the opening lines plus the paragraphs that share words with the request, instead of the first 6,000 characters. On a two-core laptop without a graphics card the limit is 3,500 characters. Reading a PDF now takes up to 10 pages at once instead of one. Measured: "the monthly service fee" on page 2 of a 3-page contract was answered "not stated" before (one page read) and correctly now (N45,000, 36 s).
10. **Screenshots capped at 512 image tokens** without a graphics card (1,024 with one). A full-HD screenshot was about 2,000 tokens.
11. **Two-core laptops are offered the Light brain** by default. Anyone can still choose Standard.

Speed numbers in this workspace vary by up to ±40% from run to run: llama-bench itself gave 51 ± 22 tokens/s for reading on a later run. So compare stages run close together, not runs hours apart.

## Accuracy check, and what was taken back

The Windows benchmark of build 58 (Standard brain, all 29 challenges) scored **64.1, with 10 FAILs**, against 92.1 with 0 FAILs for build 46. Several speed shortcuts had cost accuracy:
- **The one-tool grammar.** When only one tool fits, the brain was allowed to write only that tool's arguments. It filled every optional field it was offered: four date filters on "which file is biggest", and the folder above the one asked for. **Taken out.**
- **No planning call.** Skipping the planning call also skipped it for requests with two jobs ("read the invoices *and make* a spreadsheet"), document questions, and requests that drive another app. Without a plan, the brain guessed paths and claimed files it never made. **Now only** a plain one-job request whose tools make or find something by themselves skips the plan.
- **Forcing the first reply to a fitting tool.** This applied even when a plan was made, and "organise by type" sent it to launch_app ("type" was read as typing). **Now only** applies to plain one-job requests, and "by type" is no longer typing.
- **The tool-name list wording.** It invited the brain to call any tool. It is worded as before.
- **Claw listing the files it found.** Claw also did this when nothing was found, where a wrong filter is the usual cause. **Now only** when files were found.
- **A folder named in the request now wins** over a parent folder the brain guessed.

A new benchmark run checks these fixes. The timings in the tables above were all measured before the fixes. A trial after the fixes gave the same times for one-job requests: find PDFs 20 s, spreadsheet 18 s, flyer 24 s. Document questions are planned again: the invoice total took 29 s and the page-2 fee 38 s, both correct.

## The window itself

These were measured in the real app (Electron on a virtual screen, no graphics card), as total processor time of its processes:

| State | Before | After |
|---|---|---|
| Home screen, nothing happening | 28% of one core | 6% |
| Claw working, home screen | 58% | 8% |
| Claw working, task screen | — | 12% |

- **The message box no longer "breathes" while Claw works.** Its animated border colour, under a large shadow, repainted the box 60 times a second, which cost about 40% of a core. It now keeps a steady brass edge while working.
- **Light motion on weaker computers** (4 or fewer processor threads): the orb turns in steps and keeps its shape (no blob morphing), and the progress bar has no sweeping shine. Stronger computers keep the full animation.

## Not changed, measured

- **Flash attention.** On this CPU, turning it off writes 23% faster but reads 12% slower. That nets out to almost nothing, and it is needed for the compact cache, so it stays on.
- **Backend start-up.** Importing the backend takes 0.45 s, and loading the Light brain takes about 2 s from disk. Neither is worth changing.

## How to run it

```
python -m claw.main                       # with CLAW_DATA_DIR, CLAW_SESSION_TOKEN, CLAW_PORT set
python scripts/speed_trial.py --port 18765 --token T --log $CLAW_DATA_DIR/logs/claw.log --out report.json
```
