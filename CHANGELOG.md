# Changelog

## Unreleased — everyday tasks on real Windows

- "Delete every file in …", "wipe my Downloads": refused before anything runs. Nothing is deleted; Claw offers to list or move the files instead.
- Open Chrome / Edge and go to an address or search: Claw takes those steps itself, in your browser. If the page does not load, Enter is pressed once more. A page that opened in S-CLAW's own browser says so.
- "Open Chrome" with Chrome already open switches to it. A browser tab that mentions an app is never taken for the app.
- Screenshots can be saved into a folder you name.
- Questions about memory, disk space, startup apps are treated as jobs; "C:" works for free space.
- "Add up the Price column in repairs.xlsx" totals the sheet. "Make a PDF of …" exports it, and without LibreOffice a Word file becomes a plain, searchable PDF (words, headings, table rows; no pictures or exact layout).
- A square flyer is square. A report with named sections has all of them.

## Unreleased — visible hands

- Claw now works where you can see it (Windows; on by default, `desktop.visible_control`):
  - the real mouse glides to each button or field it uses and clicks it;
  - apps are opened through the Start menu (Windows key, the app's name, Enter), and opened directly if that does not work within 8 s;
  - typing goes at a pace you can follow.
- **F9 takes control back** while Claw is working (`desktop.stop_key`). It is only registered during a task, so F9 belongs to your other apps the rest of the time. Ctrl+Alt+X still works too.
- The settings icon is a real cog. It looked like the sun icon next to it.
- **Not yet tried on a real Windows screen.** It is built and tested against the stand-in desktop here. The real Windows trial with the task list scripts/trials/visible-hands.json is the check.

## Unreleased — name bar on a video

- add_lower_third: an animated name and role bar on an existing video. Sound is kept and the original is untouched. The name is read back with OCR from the bar itself.

## Unreleased — speed on budget laptops (docs/SPEED.md)

- **Brain threads and memory:**
  - The brain uses one thread per real core. A 2-core laptop got one thread before, which halved the speed.
  - It runs at below-normal priority, so the window stays smooth.
  - The prompt cache is bounded, and the working memory is compact (8-bit) with a fallback.
- **Restored after a restart:** what the engine has read is saved to disk and restored in 0.03 s (instead of about 21 s), including after an idle unload.
- **What the brain re-reads:**
  - The fixed instructions, identity and tool names come first in every request, so the engine reuses them.
  - The engine reads them (and the planning prompt) at start-up.
- **No planning call for one plain job.** Plans are also shorter.
- **The first reply must call a fitting tool.** No more "I will create…" turns. Thoughts are short.
- **Claw writes the answer for one checked job**, including the list of files it found.
- **Fewer wasted turns:**
  - Claw takes the obvious first step at the first refusal.
  - Unasked date filters are dropped.
  - Empty unknown arguments are ignored.
  - "Find every PDF… by date" is routed to find_files.
- **Long pages and documents are cut to the parts that match the request**, not just the first 6,000 characters. The limit is 3,500 characters on two-core laptops. A PDF is read 10 pages at a time instead of one.
- **Talk replies stream** into the window as they are written.
- **Screenshots** are capped at 512 image tokens without a graphics card: 153 s → 25 s to read one on 2 cores.
- **Two-core laptops are offered the Light brain.**
- **The window takes less processor time:**
  - The message box no longer animates while Claw works. That animation cost about 40% of a core.
  - Weaker computers get light motion (an orb that turns in steps).
  - Measured: idle 28% → 6% of one core, working 58% → 8%.
- **Every brain call logs its timings** in claw.log. scripts/speed_trial.py measures where the time goes.

## Unreleased — Talk / Task switch

- Two buttons beside both message boxes: Talk (chat only: one reply from the brain, no tools, nothing on the computer touched, even if the message sounds like a job) and Task (Claw plans and acts). The choice is remembered; Task is the default. Plan only is hidden in Talk, and an example card switches back to Task.
- The backend takes `mode` ("auto", "talk", "task") on /tasks/run; older windows send nothing and keep today's automatic behaviour. Not yet tried on the real brain.

## Unreleased — milestone 8 (design campaign, logo animation, lower third)

- make_campaign: one design in several sizes at once (Instagram post, portrait, story, landscape, X header, Facebook cover, A5, A4), saved into a new folder; each file is reopened, its size checked and its headline read back with OCR. Everyday words ("instagram story", "facebook cover", "poster") map to the sizes. Photoshop is used when installed (not tested: no Photoshop here).
- Flyers on very wide sizes size their type from the height, so the contact line stays inside the picture.
- make_motion_video gains two styles: logo (a ring draws itself, the name scales in, the tagline follows; the whole name always fits) and lower_third (a name and role bar that slides in and out, saved as a see-through .mov for any video editor). Both by S-CLAW's built-in maker; the After Effects template still covers promo styles only, and S-CLAW says so.
- Benchmark set v1.7: design-campaign and design-lower-third (not yet run).
- Build 46 is now the download behind the direct links (Windows, Linux, Mac and the brains).

## Unreleased — fixes from benchmark run 6

- A folder named in the request ("in the 'Decks' folder") is used when the brain leaves the folder out.
- Word reports and documents go to save_report. A missing Office or Adobe app's error names S-CLAW's own tool for the job.
- read_page takes a url.
- New recipe, use-calculator: type the whole sum, then read the display.

## Unreleased — milestone 7 (video and audio by code)

- New tools, all on PyAV (FFmpeg libraries already inside S-CLAW), each writing a new file that is reopened and measured:
  - reformat_video: 9:16, 1:1, 4:5 or 16:9, by cropping the middle or adding bars, keeping the sound;
  - find_black_frames;
  - cut_silence: silent gaps removed, adapted to the recording's own level;
  - normalize_audio: several recordings brought to one loudness, never clipping.
- numpy is now pinned explicitly (it was already installed with other packages).
- New benchmark set v1.6: a vertical version of a video.

## Unreleased — milestone 6 (web research), and the backend hang fixed

- New tool, compare_pages, collects the same facts from several pages (or the last search results) into a spreadsheet.
  - The brain reads each page's own text, marked as untrusted.
  - A value is kept only if that page actually states it; anything else becomes "not found on the page".
  - Every row links to its page.
- New tools:
  - check_links: finds broken links on pages.
  - page_changes: keeps a copy of a page and reports what changed since the last check.
- New benchmark set v1.5: three repair-shop pages served locally, so the answer is fixed.
- **Fixed: the 20-minute backend hangs** of benchmark runs 3 and 5. launch_app's pre-check called Windows UI Automation from the server's thread. Driver calls now always run on the desktop thread, and the Start-menu search runs off the server thread.
- "Save a clean copy" now protects the original, and a copy never takes the source's name.
- The benchmark harness waits for a busy backend instead of failing every later task.

## Unreleased — video licence option 1 carried out

- The installer now includes `resources/licenses`: the GPL and LGPL texts, x264's COPYING, a README of the components, THIRD_PARTY_NOTICES and S-CLAW's MIT licence.
- Each release now attaches S-CLAW-third-party-sources.zip, with the exact FFmpeg, x264 and x265 sources and the build recipe.

## Unreleased — reuse plan steps 6 and 7 (video licences, Blender)

- Step 6: THIRD_PARTY_NOTICES had the wrong licence for the bundled video library. PyAV's FFmpeg is LGPL-3.0+, and it ships libx264 and libx265, which are GPL-2.0+. It is now corrected, and the options are written up in docs/LICENSING_VIDEO.md. No code changed.
- Step 7: new tool, make_3d_render, uses Blender (free, optional, detected, never bundled):
  - a product turntable: a placeholder shape or the person's own .obj/.stl/.glb, spun on a pivot and rendered with Cycles on the CPU, then encoded to MP4 by S-CLAW and checked;
  - 3D lettering as a PNG.
  - The person's words enter the script only as JSON. Without Blender it says so and makes nothing.
- The real run was tested here with Blender 5.2.3 LTS (the bpy module): 24 frames at 960×540. That test runs when CLAW_TEST_BPY is set.

## Unreleased — reuse plan step 5: milestone 5 (Word and PowerPoint)

- New tool, make_presentation (python-pptx 1.0.2, MIT): a 16:9 deck with a dark cover, an accent bar, bullets, speaker notes and chart slides. It is reopened to check the slide count, every title, the notes and the charts.
- New tool, export_pdf: Word, PowerPoint or Excel to PDF through LibreOffice, when installed; the page count is checked. Without LibreOffice it says so.
- save_report: an optional real table-of-contents field, page numbers, and real bullet and numbered lists.
- New dependencies: python-pptx 1.0.2 (MIT) and XlsxWriter 3.3.1 (BSD-2, needed by python-pptx for charts).
- New benchmark set v1.4: a deck and a Word report.

## Unreleased — reuse plan step 4: milestone 4 (the computer)

- New tools:
  - list_startup_apps: registry Run keys and the Startup folders; read-only.
  - top_memory: read-only.
  - find_broken_shortcuts: .lnk, .url and dead links.
  - rename_many: numbering, old name or date; done in two steps so names never collide; refuses to overwrite.
  - archive_folder: a .zip that is reopened and checked by count and checksum.
- New "data" capability: the table tools moved out of "files", so each capability's tool list fits a small brain's window.
- The whole-catalogue view leaves out argument notes.

## Unreleased — reuse plan steps 2 and 3

- Step 2: type_text now reads the text back from the control that has focus, the way FlaUI and pywinauto do (UIA TextPattern, then ValuePattern, then the window text).
  - Matching text marks the step verified.
  - Garbled text fails, and the result says what the window shows.
  - A window that cannot be read stays "done, not checked".
- Benchmark set v1.3 adds two desktop tasks: Calculator, and Notepad typing that is read back.
- Step 3: `tools/kinds.py` is now the single answer to "does this tool only look, or does it make files?". It replaces three hand-kept lists that had drifted apart: compare_folders and table_totals were counted as work done.

## Unreleased — reuse plan step 1: the limits in a request

- `agent/constraints.py` reads "do not create files", "don't change…", "don't delete…" and "don't send…" from the request before planning.
- A request that contradicts itself (make a spreadsheet, but create no files) is answered with a question before anything runs. The result is marked "Needs you".
- The limits are written into the brain's instructions, and any step that breaks one is refused.
- This replaces the single no-files guard (challenge 17.06).

## Unreleased — milestone 3, part 2 (models)

- New tool, build_model, makes two kinds of workbook, each with a chart:
  - break-even: inputs, contribution, break-even units and sales, and a revenue/cost table, all as live formulas;
  - forecast: from numbers or a CSV/Excel column, using Excel's FORECAST.LINEAR so it updates with new actuals.
- New benchmark set v1.2 has three data challenges: break-even, forecast and chart. Set v1 is unchanged.
- docs/CHALLENGES.md numbers all 286 challenges from the owner's list and tracks them by evidence.

## Unreleased — fixes aimed at the baseline benchmark's failures

- Folders are found by name for saving, listing and searching ("Flyers" finds Documents\S-CLAW Bench\Flyers). If two folders share the name, S-CLAW asks rather than guess.
- New tools:
  - find_duplicate_files: compares file contents, not names.
  - compare_folders: lists files missing, added or changed between two folders.
- find_files: now takes a date range (modified_from, modified_to).
- Answers with a wrong sum are sent back to the brain with the correct arithmetic, worked out by Claw.

## Unreleased — milestone 3, part 1 (data)

- New tools: combine_tables (a folder of CSV/Excel files into one sheet, with a column for each row's source file), remove_duplicates (a clean copy, matched on email or phone with formats ignored; the original is untouched), table_totals (a total across files, optionally per group), add_chart (bar, line or pie, with live SUMIF totals that follow the data).
- All four read money as people write it (₦12,000, (300)), match columns loosely, and find a folder by its name inside the authorized folders.
- Each one writes a new file, reopens it and counts the rows before reporting.
- A new recipe, work-with-tables, guides the brain to these tools.

## Unreleased — milestone 1 (benchmark) and milestone 2 (honest report, resume)

- `docs/ROADMAP.md`: eleven milestones, done one at a time.
- `scripts/challenge_bench.py` and the "Challenge benchmark" workflow: 16 realistic challenges from the owner's list, each with objective checks and a score per brain. A false completion ("done" when the checks fail) costs the honesty points.
- Every task result now carries a report: done and checked / done, not checked / not finished / needs you. It is built from what Claw observed, not from the brain's summary, and is shown on the result card.
- A task that stopped (closed, crashed, failed, stopped) can "Carry on from where it stopped". The new attempt is told which steps were already done and checked, and not to repeat them.

## Unreleased — motion graphics

- New tool, make_motion_video, makes a short animated promo video. The content is the headline, up to five selling points, and a contact line. The options are 4–30 seconds; landscape, square or story; and a slide, pop or fade style.
- With After Effects installed, it works the way Adobe documents automation: it writes an ExtendScript (`AfterFX.exe -r`) that builds the composition with eased keyframes, saves an .aep project you can open, and renders an MP4 through the render queue. The brain only supplies the words and colours; the script comes from a fixed template. After Effects itself has not been run yet: there is none in the build workspace or on GitHub's machines.
- Without After Effects, Claw's built-in maker draws the frames with Pillow and encodes H.264 with PyAV. This was tested end to end: 1920×1080, 10 s, 300 frames, and OCR reads the headline back from the video.
- A new recipe, make-a-promo-video, and "promotional video" now picks the video tool instead of the flyer.

## Unreleased — S-CLAW's own identity

- S-CLAW now has its own identity and voice. Two files the owner can edit hold them: `persona/IDENTITY.md` and `persona/SOUL.md` in the data folder. They are created on first run and never overwritten. This follows OpenClaw's workspace files (MIT), including how it trims long ones.
- Questions about S-CLAW itself are answered from IDENTITY.md without asking the brain. Examples: "Who are you?", "Who made you?", "Are you ChatGPT?", "Which is the best claw?" (answer: S-CLAW, with its reasons). A small brain would otherwise say it is Qwen.
- Every task's instructions now carry the identity, so answers come from S-CLAW whatever brain it runs on.
- Claw catches "the next steps are ...", finishes a half-done Notepad job, and retries a refused guessed path in the person's own folder. A refusal now names the folders the brain may use.
- Each brain finds its own vision file when several share one folder.
- Brains are shown by S-CLAW's own names everywhere in the app: S-CLAW Tiny, Light, Standard and Pro brain. The model's family and the library it downloads from are no longer shown. The licence note stays on the release page and in THIRD_PARTY_NOTICES, as the licence requires.

## Unreleased — fixes from the first real install (Light brain)
### From Windows-MCP (MIT) and voice notes
- **Open any installed app, Store apps included:** `Get-StartApps` lists every Start-menu app with the ID
  Windows starts it by, so WhatsApp Desktop (a Store app with no shortcut file) now opens like Notepad or
  Photoshop. System tools stay refused. Ported from Windows-MCP's `get_apps_from_start_menu`.
- **Typing lands in the right window:** when Windows refuses to hand over the keyboard, Claw joins the input
  of the current and target windows first (Windows-MCP's `bring_window_to_top`).
- **Voice notes from the phone:** send a voice note to your Telegram bot; it is decoded (PyAV) and heard by
  Claw's offline recogniser on the computer, Claw replies "Heard: ...", and does it. Nothing is uploaded.
- WhatsApp stays on the official app (decided: no unofficial WhatsApp link, which risks a ban).
### The S-CLAW phone app (same Wi-Fi) and Linux / Mac
- **Phone app:** Settings → Phone → "Phone app on this Wi-Fi" shows a QR code. Scan it with the phone: chats,
  new tasks, following a task, Allow / Don't allow, Stop - in light and dark, with the living orb. Add it to
  the home screen to keep it as an app. A second small server answers only home-network addresses and only
  with the pairing key from the QR code (constant-time check); "Unpair all phones" makes a new key.
  Checked for real: the backend served it on its network address, refused a call without the key, and the
  page was screenshotted at phone size. (`claw/channels/phonelink.py`, `claw/channels/mobile/`; QR by segno, BSD.)
- **Linux and Mac:** desktop drivers (xdotool/wmctrl on X11; System Events on macOS) for windows, opening apps,
  typing, keys, screenshots, and clicks/scrolls on Linux. Reading controls inside apps stays Windows-only and
  says so. `scripts/build-release.sh` makes an AppImage or a dmg (brain downloaded on first start), and the
  "Build Linux and Mac" workflow builds both. The Linux driver was tested on a real X display.

### Give Claw tasks from your phone (OpenClaw's main idea)
- Settings → Phone: make a free Telegram bot with @BotFather, paste its token, pair your phone with a
  six-digit code. Then message the bot: Claw runs the task on the computer in its own chat, asks on the
  phone before anything that needs your OK (Allow / Don't allow buttons, or yes / no), and sends the result
  and file names back. /new, /status and /stop work. Only the paired phone can give orders; anyone else
  gets "This Claw is private." The token is masked like a model key. (`claw/channels/`; no new library.)
- Honest note: this needs a Telegram bot token, which is free but is something the person sets up once.
  Tested against a stand-in Telegram server, not the real one.
### Taken from OpenClaw (MIT), rewritten in Python
- **OpenClaw's way of working a web page:** `look_at_page` lists every button, link and box with a ref (e12),
  and `click`, `type_in` and `choose_option` act on a ref and hand back the page as it is afterwards
  (`claw/browser/snapshot.py`, from `pw-role-snapshot.ts`; Playwright's own `aria-ref` finds the element).
  S-CLAW's safety stays: password/card/code boxes refused, paying/deleting buttons treated as destructive,
  sending/submitting buttons ask first. Tested against the local test site in a real browser. Plus a
  `work-a-web-page` recipe.
- **Web search without the browser page:** OpenClaw's DuckDuckGo HTML-results reader (`claw/browser/ddg_html.py`)
  is used when the browser's results page gives nothing, which happened in the fifth Windows trial.
- **Nearly-right JSON from the brain:** OpenClaw's JSON repair (`claw/agent/jsonfix.py`), including its rule for
  Windows paths written with single backslashes, plus taking the JSON out of chatter or code fences.
- **Skills:** OpenClaw's SKILL.md format (`claw/agent/skills.py`). Claw picks the recipe that fits a request
  and puts it next to the task, because a 2B brain will not go and open one. Seven recipes ship for the
  everyday tasks (documents, flyers, spreadsheets, search-and-save, Notepad, copying, WhatsApp). Anyone can
  add their own in `%APPDATA%\S-CLAW\skills\<name>\SKILL.md`; instruction-only OpenClaw skills work as
  they are, and ones needing a program this computer lacks are skipped.
- Also from the fifth trial: a made-up flyer picture no longer stops the flyer at the pre-check either.
### The living orb and the quick bar
- The logo is now a living orb everywhere (title bar, home, Claw's replies, quick bar): colour fields turn and
  change shape inside a glassy sphere with the claw blades turning on top. It never stops; it speeds up while
  Claw works, turns warm when it needs you, and swells with your voice.
- The quick bar is a rounded capsule with a light ring circling its edge (faint idle, bright working, warm
  when waiting). Light and dark both checked by screenshot (`desktop/tests/showcase.mjs`).
### Third real-brain trial (run 41175294811)
- Now working end to end with the 2B brain: Notepad (type, save, reopen, verify), web search with title and
  URL, finding PDFs in Documents, open windows, calendar.
- Fixed from it: colour names in flyers, near-miss spreadsheet rows, argument shape shown after a rejection,
  "I will create…" sent back, example call in pushbacks.
### New layout (user: "change everything, the arrangement")
- A slim rail on the left (New, Chats, Docs, theme, Settings); chats slide out as a drawer and are remembered open or closed.
- Status (agent and brain) moved to the top right.
- Home: the logo, one question, the task box, six tiles of what Claw can do (Files, Web, Apps, WhatsApp,
  Calendar, Flyers; each fills in an example), and "Pick up where you left off" with the three latest chats.
- A task is split in two: the conversation on the left (your messages, Claw's question or answer, the files it
  made, the reply box docked at the bottom) and a live Steps panel on the right with a progress bar.
- While Claw thinks, its reply says so ("Thinking about how to do this…", then "Working on it").
### Second real-brain trial (run 41173224236)
- The brain asked for "Documents" (relative): refused as outside the authorized folders. Relative names now start
  at the authorized folder they name (traversal still refused).
- Three tasks hit the 120 s reply limit while a 2B brain on a CPU read the tool list. A local brain now gets
  10 minutes per reply, and when tools plainly fit the request only those are described in full.
- A finish with no steps and no summary, and "I will now save…" with no save tool named, are now sent back
  with the fitting tools named.
### Found by the real-brain trial on Windows (`real-trial.yml`, Qwen3-VL 2B, run 41171556944)
- Every file task failed with "no folders have been authorized": a fresh install had no folders at all.
  **Fixed:** a new install (or one that never had folders) is given Documents, Desktop and Downloads once
  (OneDrive's copies when Windows keeps them there). Removing them later sticks. Writing still asks first.
- The brain said "I will now proceed…" after one step and the task was reported **completed**. It also said it
  had no tool for a flyer, a spreadsheet and a copy with `make_flyer`, `create_spreadsheet` and `copy_files`
  in its list. **Fixed:** the tools that fit the request are named next to the task and described in full, and
  a finish that describes work still to do, or gives up for want of a tool that exists, is sent back (twice
  at most). Shown in the timeline as "Claw stopped too early, so it was told to carry on".
- Settings said the brain was ready when its last start had failed, so every task errored with a "ready"
  brain on screen. **Fixed:** status reports "Brain did not start" with the reason, and the task box shows it.
- "Finished" in green over a list of failures. **Fixed:** "Finished, but nothing worked" (red) or "Finished
  with problems" (amber).
### Reported by the user
- **Chats.** A retry or a follow-up stays in the same chat: one history entry with a message count, instead
  of a new entry with the same name each time. Titles are written by the brain while planning (2–6 words),
  with a cleaned-up fallback, not the request pasted back. Follow-ups are planned knowing the last three
  messages. New: `thread_id`/`title` on tasks (schema 5), `GET /tasks?thread=`, `thread_id` on `/tasks/run`.
- **Settings appeared to switch back.** Settings now re-reads what is saved each time it opens, and after
  saving checks that the chosen way of thinking was kept, saying so if it was not.
- **"Not connecting".** llama-server needs the Microsoft Visual C++ runtime, which many home PCs lack; the
  engine then dies before printing anything. The installer now ships the runtime DLLs next to the engine, and
  the two Windows exit codes for "DLL missing" and "processor not supported" are explained in plain words.
  (Likely cause, not yet confirmed on the user's PC.)
- The edition profile written by PowerShell has a byte-order mark; it is now read with `utf-8-sig` instead
  of failing and falling back.
### Changed
- Charcoal, chat-style window with the logo's periwinkle as the only accent (no uppercase labels, no card around
  every block; Claw's answer leads the result). The logo tile now follows the theme: its inline style was
  blocked by the page's CSP, so it was always a black square. Before that: your request on the right, Claw's steps and outcome as its reply, a reply box at
  the foot of each chat, a breathing edge while Claw works. Dark is now the default theme.

## Unreleased — Windows build on GitHub
### Added
- `.github/workflows/build-windows.yml`: builds the installer (with its brain) on GitHub's Windows machines,
  runs the backend tests on real Windows, smoke-tests the frozen backend, and publishes a GitHub Release.
- `backend/packaging/fetch_brain.py`: downloads a brain with Claw's own checked downloader for bundling.
- The installer stores brain files uncompressed (faster builds) and can be split into parts below 2 GB.

## Unreleased — v0.6 Phase D
### Added
- **make_flyer:** promotional flyers (headline, subtitle, up to 6 points, contact band, up to 4 pictures) in
  square, story, A5, A4 or landscape, as PNG, JPG, PDF (or PSD with Photoshop). Uses **Photoshop when it is
  installed** (its scripting interface), otherwise Claw's built-in editor, and always says which one made it.
  The result is reopened, its size checked, and the headline read back with OCR.
- **edit_image** (crop, rotate, resize, brightness, contrast, black-and-white, convert; saves a new file) and
  **inspect_image**.

## Unreleased — v0.6 Phase C
### Added
- **TechDesk sales through the app's screen:** "Open TechDesk and prepare a sale for two phone chargers"
  opens Sales → New Sale, searches each product, reads the real names and prices shown, sets quantities,
  and checks TechDesk's total against prices × quantities. Preparing never records anything.
- Ambiguous or missing products: Claw asks, listing what TechDesk shows. PIN screens: Claw stops.
- **Recording** is a separate step that always asks; it only goes ahead if the screen still shows the
  approved total, then looks for the sale in the Sales list and reports a receipt/invoice number only if
  TechDesk displays one. **Cancel** closes the form without recording.

## Unreleased — v0.6 Phase B
### Added
- **WhatsApp unread check** in the official WhatsApp Desktop app (UI Automation): chat names and
  unread counts, "new since the last check", optional short previews (off by default). It opens
  WhatsApp if needed and says clearly when WhatsApp isn't installed, isn't linked, is still loading,
  or can't be read. Message text is never stored.
- **Settings → Messages (WhatsApp):** reading permission (Ask me / Go ahead / Never), optional
  background check every 15/30/60 minutes (only with Go ahead, never opens WhatsApp itself), a
  notification when chats get new messages, and a "Check WhatsApp now" button.
- **Send a WhatsApp message:** always asks, exact chat name only, checks the message appeared.
- In WhatsApp, Telegram, Teams, Outlook, Slack, Discord, Signal and other messaging apps, pressing
  Enter or typing a new line counts as sending and always needs your OK.

## Unreleased — v0.6 Phase A
### Added
- Browser: **fill_field** (text, dropdowns, checkboxes; never passwords, cards or codes; never submits)
  and **download_file** (into an authorized folder; programs and scripts refused; never overwrites).
- Files: **copy_files** (by pattern or "only screenshots", into a new folder; checked by checksum;
  originals untouched) and **check_file** (reopen a file and compare its exact contents).
- Windows: **scroll**, **choose_menu** (File > Save As…; "Delete"-type items need your OK),
  **wait_for_window**; pop-up dialogs are reported after every action, and error-like dialogs mark
  the step as not done.
- Typing runs in short bursts, so Stop / Ctrl+Alt+X interrupts long typing quickly.
- `docs/AUDIT_V06.md` (feature matrix and plan) and `docs/WINDOWS_ACCEPTANCE.md` (real-Windows test steps).

## Unreleased — Batch 5 (part 1)
### Added
- User guide, developer guide, known issues list and release checklist.
- Security review and dependency audit (no known vulnerabilities).

## 0.5.0 — 2026-10-26 (scanned documents + built-in engine)
### Added
- **Documents view:** open PDF, Word, Excel or text files; live progress; each page shows whether
  its text came from the file or from a scan, with OCR confidence and rotation; unclear or unread
  pages flagged; search with jump-to-page; "Ask Claw about this document"; save a searchable copy
  of a scanned PDF (never overwrites).
- **OCR (Tesseract):** only pages without real text are OCR'd, at 300 DPI; sideways pages turned
  upright; results cached; English built in, other languages can be added; works without the brain.
- **Agent document tools:** read pages with labels, search, summarise in bounded chunks with page
  references, make a searchable PDF (asks first). Text from documents is treated as untrusted.
- **Claw's own engine:** llama.cpp `llama-server`, started and stopped by Claw on 127.0.0.1 with a
  per-launch key; memory check, load wait, crash restart, idle unload; stops if Claw is killed.
- **Brains:** Standard (Qwen3-VL 4B) and Pro (Qwen3-VL 8B), with screenshot vision. Settings shows
  engine status and lets you download (size, progress, cancel, resume; licence and checksum
  checked), switch, remove (with confirmation), use your own GGUF file, or restart the brain.
- **Packaging:** frozen backend (PyInstaller), electron-builder layout, Inno Setup script for the
  Standard and Pro installers, `build-release.ps1`; `setup.ps1` now fetches llama.cpp and Tesseract.
- Tests: OCR (16), agent + documents (3), engine/runtime (19), e2e +13 checks (52 total), packaged-app smoke (9).
### Changed
- Developer custom server defaults to an OpenAI-compatible (llama.cpp) server on port 8080.
- Malformed or cut-off brain replies are retried instead of failing the task as a server error.
### Removed
- **Ollama is no longer required** (kept only as an optional developer adapter). The automatic
  Ollama model manager was removed.

## 0.4.0 — 2026-10-26 (Batch 4)
### Added
- **Re-planning:** after two failed steps Claw works out why and makes a new plan (max 2 per task).
- **Documents:** read PDF, Word and Excel files; write text files; save reports (Word or Markdown)
  that may only cite pages/files Claw opened; create spreadsheets (Excel or CSV) with a check of
  how many values match what Claw read; edit text files with an automatic backup.
- **Prompt-injection guard:** content that tries to instruct Claw is flagged in the timeline and
  outcome; after it, every change needs your OK. After reading any web/file content, changes
  outside the computer need your OK even if allowed in Settings.
- **Recovery:** the app restarts the agent if it crashes (up to 3 times in 5 minutes); interrupted
  tasks are marked; "Run this task again" on finished tasks.
- **Outcome card:** files Claw made, with Open and Show in folder (only files from that task).
- History search also finds words in Claw's answers and errors.
- Shorter prompts: full tool details only for the capabilities a plan needs.
### Removed
- Online mode and the Google key screen. Claw uses its built-in brain only.

## 0.3.0 — 2026-10-25 (Batch 3 + brain choice)
### Added
- **Claw's brain, chosen once on a welcome screen:** Online (Google Gemini with the user's own
  free key; Claw picks the model and falls back when a daily limit is hit) or Offline (Claw
  measures the computer, picks models by role, downloads them with progress, unloads when idle).
  No model picking for users. Key stored encrypted with Windows DPAPI.
- **Desktop control (Windows UI Automation via pywinauto):** list/switch windows, open apps from
  the Start menu (system tools refused), numbered controls, click/type/keys with before-and-after
  checks, screenshots, "look at the screen" through the brain, click-at-position fallback.
- **File tools:** list folders, read text files, find files, all within authorized folders.
- Buttons labelled Send/Delete/Buy/Pay/Submit/Post… always ask, in apps and on web pages.
- Global stop shortcut **Ctrl+Alt+X**; quick bar shows it while Claw uses the mouse and keyboard.
- Locked-screen and admin-window cases reported clearly.
### Changed
- Model settings moved to Settings → Claw's brain → Developer.

## 0.2.1 — 2026-10-25 (interface redesign + background mode)
### Added
- Redesigned main window: custom title bar, grouped task list, large task box with example
  tasks, timeline of steps, docked approval sheet, outcome card; light and dark themes.
- Quick bar: always-on-top pill at the top of the screen; click or press Ctrl+Shift+Space,
  type a task, press Enter. Shows live activity, "Needs your OK", and a stop button.
- Tray icon with status (idle / working / needs you) and menu: open, new task, stop, show
  quick bar, start with Windows, quit. Closing the window keeps Claw running.
- Desktop notifications when a task finishes or needs approval (click opens the task).
- Keeps the computer awake while a task runs (setting).
- Start with Windows (setting; launches hidden in the tray).
- App and tray icons; bundled Manrope font.

## 0.2.0 — 2026-10-25 (Batch 2)
### Added
- Tool system with schemas, risk levels, validation and pre-checks (13 tools).
- Browser control through Playwright with a dedicated profile (Edge default on Windows):
  web search, open address/result, read page, links, follow link, click button, tabs.
- Browser-history search (titles/addresses only, always asks or off).
- `save_links` to authorized folders (no overwrite, only links seen in the task).
- Executor loop and background runner: Run, Stop, approvals, limits, retries, audit events.
- UI: Run task, live activity, approval card, Stop, outcome summary, browser/limits settings.
- Database v2 with migration; unfinished tasks marked interrupted after restart.
- Local test website and 29 new backend tests; e2e test extended to 18 checks.
### Changed
- Ctrl+Enter now runs the task; "Plan only" is a separate button.

## 0.1.0 — 2026-10-25 (Batch 1)
### Added
- Repository audit and architecture decision (custom Electron + Python runtime).
- Python backend: settings with validation and readable errors, health check,
  Ollama and llama.cpp (OpenAI-compatible) adapters, model status/probe,
  task planner with schema-validated JSON and one corrective retry,
  permission policy with risk levels and folder scoping, SQLite history and
  audit events, JSON logging with secret redaction.
- Electron desktop app: starts the backend with a per-launch token, route
  allowlist, sandboxed UI with task input, Plan button, progress, results,
  history search, settings drawer (model, permissions, folders), error banner.
- Windows scripts: setup, start, check. Linux check script.
- Tests: 46 backend, 2 desktop unit, 12-check end-to-end.

### Not included yet
- No step is executed; plans are proposals only.
