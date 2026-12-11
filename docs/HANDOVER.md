# HANDOVER — read this first

For a Claude session (another account / another PC) that continues this project. Everything here was learned by doing; **do not
re-research it, build on it.** Last updated 2026-12-10, branch `bilingual-pipeline` (it contains `engine-english-check` too).

The owner's words for the stages: **"Phase 1" = the daily pack run** (research → scripts → scene files → voice scripts → YouTube
kits, in Hindi and English), **"Phase 2" = the night finishing run** (owner's recorded voice → finished video). The owner
records voices (ElevenLabs), approves facts and uploads by hand.

---------------------------------------------------------------------------------------------------------------------------------
## 1. What this project is

"Time Taped": a history YouTube **Shorts** channel (9:16, 45–58 s), one Short a day, in **Hindi and English** (same brand, same
young Indian audience). Long videos come later. A custom engine draws the videos from JSON scene files; Claude does the research,
scripts and scene files; the owner records the voice and uploads.

Two looks exist:
1. **Diorama / engine look** (`studio_engine.html`): low-poly 3D, JSON scene files (`hi/spec.json`, `en/spec.json`). The default.
2. **Comic History Cartoon series** (`tools/comic/`): paper puppets on a printed-map comic page. Used for map-and-decision stories.
   Built on the technique of the Lemo-Opuscar Claude plugin (credit in `CREDITS.md`). This is where most recent work went.

### Status snapshot (2026-12-10)
| Topic | Pack | Comic | State |
|---|---|---|---|
| `T-261208-01` Goa 1961 (Salazar's order, the governor who surrendered) | complete, voices hi+en recorded | yes | comic videos re-rendered portrait full-bleed 2026-12-10, ready to upload |
| `T-261208-12` Delhi Durbar 1911 | complete (diorama pack) + comic plan | yes | comic videos re-rendered portrait full-bleed 2026-12-10; puppets `king`, `viceroy` rigged |
| `T-261208-13` Delhi 1912 bomb on the Viceroy's elephant | complete | yes (written + tested by hand as a Phase 1 trial) | **finished hi+en in portrait**; puppets `lady`, `servant`, `revolutionary` are the first the library registered |
| `T-261208-15` East India Company charter 1600 | complete, comic plan written by the daily run | yes | **waiting for the owner's voice files** (`hi/audio.mp3`, `en/audio.mp3`); puppets `queen`, `merchant`, `cgov` rigged |
| `T-261208-02` Kakori, `-05` Port Blair | complete diorama packs | no | waiting for voice |
| 14 more topics | tracker backlog (`History_Studio_Tracker.xlsx`, Content sheet) | — | not started |

---------------------------------------------------------------------------------------------------------------------------------
## 2. Repository map

```
CLAUDE.md                       entry points for any Claude session in this folder
README.md                       user-facing overview
CREDITS.md                      Lemo-Opuscar credit (required), fonts, Gemini sheets
studio_engine.html              the diorama engine (3D scene-file renderer; Hindi + English aware)
History_Studio_Tracker.xlsx     the tracker (Excel; edited ONLY through tools/tracker.py)
prompts/
  PROMPT_1..4, SCENE_FILE_REFERENCE.md   the older manual copy-paste prompts + the scene-file vocabulary (engine)
  auto/    SETTINGS.md, RUN_DAILY.md (Phase 1), RUN_FINISH.md (Phase 2), RUN_TOPICS.md (weekly topics),
           STAGE_1_RESEARCH, STAGE_2_SCRIPT, STAGE_3_SCENES, STAGE_3C_COMIC, STAGE_4_VOICE_YOUTUBE
  comic/   GEMINI_PROMPTS.md      the prompts that made the first three puppet sheets
tools/
  tracker.py        safe Excel edits (summary/next/set/set-video/add-topics/add-video/add-asset/used/repair/init)
  verify_pack.py    THE GATE for a pack: `python tools/verify_pack.py videos/<Topic_ID>` must end RESULT: PASS
  render.py, tts.py, tts_sarvam.py   engine render + TTS (render.py --check prints engine warnings and writes stills)
  align.py          exact scene/caption timing from the owner's ElevenLabs MP3 (writes timing.json)
  comic_finish.py   Phase 2 for comic packs (align → rig new puppets → build → mix → render → master → report)
  comic/            index.html (the comic page), rigs.json, extract.py, pins.py, autorig.py, mix.py, fonts (*.ttf)
assets/puppets/     Gemini part sheets (sheet-*.png), sheets.json; parts/ is generated (gitignored)
videos/<Topic_ID>/  research.md, script.md, hi/ en/ (spec.json, voice_script.txt, youtube.txt, audio.mp3, timing.json), comic/ (spec.json, needs.md)
docs/plans/STEP_4_ASSET_RUN.md   planned (not built) weekly job that adds missing engine assets
docs/scheduled-tasks/           the exact prompts of the three scheduled tasks (recreate them on a new PC, see §3)
```
`.gitignore` keeps out: MP4s (large), `_check/`, `_build/`, `assets/puppets/parts/`, `backups/`, `review/`, thumbnails.

---------------------------------------------------------------------------------------------------------------------------------
## 3. Setting up on a new PC (do once)

1. Windows, PowerShell. Install: **Python 3.10+**, **Node 20+**, **Chrome**, **git**, **ffmpeg** (add its `bin` to the user PATH;
   here it lives in `%LOCALAPPDATA%\Programs\ffmpeg\bin`).
2. `pip install openpyxl playwright` (tracker + engine render). Python needs `python tools/...` to work from the repo folder.
3. **Lemo-Opuscar renderer** (the comic page is rendered with its tools; it is NOT copied into this repo, see CREDITS.md):
   ```
   git clone --depth 1 https://github.com/lemomo-ai/lemo-opuscar.git C:/Automation/lemo-opuscar     # or run its plugin/skills/lemo-opuscar/scripts/setup.sh
   cd C:/Automation/lemo-opuscar ; sh plugin/skills/lemo-opuscar/scripts/setup.sh deps          # npm packages, headless Chrome, .venv (numpy scipy soundfile soxr pillow fonttools)
   ```
   Another location: set env `LEMO_OPUSCAR_HOME`. `tools/comic_finish.py` expects `core/render/*.mjs` and `.venv` there.
   **The plugin's own `setup.sh` runs from a Git Bash `sh`; install Git for Windows.**
4. Clone this repo to `C:\Automation\yts` (paths in the scheduled-task prompts assume it) and check out `bilingual-pipeline`.
5. Cut the puppet sheets once: `C:\Automation\lemo-opuscar\.venv\Scripts\python.exe tools\comic\extract.py` then `...pins.py`
   (`comic_finish.py` also does this automatically when parts are missing).
6. **Close Excel** whenever an automated run is due: an open workbook locks the tracker (the tools wait, then stop).
7. **Recreate the three scheduled tasks** (Claude desktop app → Scheduled; they run only while the app is open and the PC awake).
   Prompts are in `docs/scheduled-tasks/*.md`; crons are local time:
   - `time-taped-weekly-topics` — Sundays ~05:07 — `RUN_TOPICS.md`
   - `time-taped-daily-pack`    — daily  ~06:33 — `RUN_DAILY.md` (Phase 1)
   - `time-taped-night-finish`  — daily  ~23:06 — `RUN_FINISH.md` (Phase 2)
   Never run two machines' scheduled tasks against the same tracker: pick ONE machine to run automation, the other develops.

---------------------------------------------------------------------------------------------------------------------------------
## 4. How one video gets made (the real workflow)

**Phase 1 (daily run, ~12 min, automatic):** `tracker.py next` picks a topic (all topics are "Selected"; it orders by Score, then row;
topics are never offered twice because their `videos/<id>/` folder exists) → STAGE_1 research (`research.md`, facts with links,
VERDICT GO/DROP) → STAGE_2 one story told twice, natively Hindi and English, cut into the same scenes (`script.md`) → STAGE_3
engine scene files `hi/spec.json` + `en/spec.json` (verified with `render.py --check`, contact sheets looked at) → STAGE_3C only if the
topic's Story_Beats contain `SERIES: comic`: `comic/spec.json` + `comic/needs.md` → STAGE_4 `voice_script.txt` (ElevenLabs v4 tags) and
`youtube.txt` (title/description/tags/pinned comment) per language → `verify_pack.py` must PASS → tracker updated (topic "Scene file",
two rows in the **Videos** sheet "Ready for voice").

**Owner, by hand:** read `research.md` (OWNER CHECK list) → set Facts_Verified → paste each `voice_script.txt` into ElevenLabs (model
**Eleven v4**), save as `videos/<id>/<lang>/audio.mp3` → make any Gemini puppet sheet that `comic/needs.md` asks for, save it in
`assets/puppets/` with the exact name → (diorama look) `python tools/align.py videos/<id>/<lang>` then preview in
`studio_engine.html` and `python tools/render.py videos/<id>/<lang>` → upload using the Videos sheet (title, description, tags).

**Phase 1, comic topics:** after writing `comic/spec.json` the run previews it (`comic_finish.py --preview`), looks at both contact sheets and fixes the plan.

**Phase 2 (night run / `python tools/comic_finish.py --scan`):** for every pack with `comic/spec.json` and audio present: registers + cuts + **auto-rigs**
any new puppet sheet → `align.py` (writes `timing.json`; accepts a harmless extra in-scene pause, otherwise stops with a reason) →
builds the page → mixes voice + foley + synthesised score → renders all frames → masters to −14 LUFS → writes
`videos/<id>/<lang>/<id>-<lang>-comic-9x16.mp4` + `comic/_check/<lang>/contact_sheet.jpg` + `report.json` → tracker. Exit code 2 = not ready
or needs a look; the output says exactly which file is missing. `python tools/comic_finish.py videos/<id> --needs` writes `comic/needs.md`.

---------------------------------------------------------------------------------------------------------------------------------
## 5. Decisions already made (and why) — don't reopen without a reason

- **One story, two languages.** Never translate; each language is written natively from the same research and cut into the SAME
  scenes, so one set of pictures serves both. The Hindi and English `spec.json` differ only in text; `verify_pack.py` enforces it.
- **Narration has numbers as words; captions have digits.** ElevenLabs misreads digits. Caption and narration must end sentences
  at the same places (`.`/`?`/`!`/`…` English, `।` Hindi) or captions lose sync (the engine checks it).
- **ElevenLabs v4 voice scripts:** the words equal the narration exactly; only add bracket tags BEFORE the words they change
  (`[hushed] [slowly] [softly] [quietly] [thoughtful] [anxious] [powerful] [pause] [long pause]`, free text like `[slow and suspenseful]`
  works), one tag per clause, max 2 per scene, ≤1 reaction tag per video, never `<break>` (unsupported), never `[laughs]`/`[sarcastic]`.
  Palette lives in `prompts/auto/SETTINGS.md`. Official guidance: elevenlabs.io/docs/best-practices/prompting/eleven-v3 and the tags blog.
- **Facts:** every claim has a link; popular-but-unverified claims go under DISPUTED AND MYTHS and are kept out. The owner's
  fact approval is a human step. Dates/numbers get two sources.
- **Timing comes from the owner's audio** (not API timestamps, since the owner records in the ElevenLabs web app): `align.py`
  finds pauses and matches them to the script; it refuses (exit 2) when the recording does not fit.
- **Tracker is edited only via `tools/tracker.py`.** It keeps ≤1 backup/hour in `backups/tracker/`. **openpyxl writes cell notes in a form
  Excel cannot open**; tracker.py moves notes to Start Here → COLUMN NOTES before saving (`tracker.py repair` re-saves an old file).
- **The comic style is a series** for map-and-decision stories (a person's choice under orders, land changing hands, a paper that
  travels). Never for massacres, persecution or partition. Puppets personify a side, never a real person.
- **Portrait is native.** Shorts are 9:16; the comic page now draws **full-bleed 1080×1920 panels** (one panel per frame; the next one
  only slides in during a transition). Do not go back to horizontal panels cropped to vertical. Horizontal exists for the later long videos.

---------------------------------------------------------------------------------------------------------------------------------
## 6. The comic system in detail

- **Plan file:** `videos/<id>/comic/spec.json` (one entry per script scene). Format and vocabulary: `prompts/auto/STAGE_3C_COMIC.md`
  (read it; it also lists the params you MUST set so a named panel does not show the wrong flag/place/era).
  Seven named panels (`map_desk hand_slip map_patch quay_ship choice sign_stamp map_pin_title`, written for the Goa story) and a
  flexible **`stage`** panel (background + timed items: puppet, crowd, prop, throne, crown, desk, slipcard, patch, pin, flag, label,
  tag, stamp, title). **If nothing fits, use `stage`; a plan is always possible.**
- **Timing:** items appear at a fraction `f` of the scene or at `sec` seconds; the scene length comes from `timing.json` (audio).
  `s` on an item is its SCALE, never seconds.
- **Page:** `tools/comic/index.html` (query `?v=1&lang=hi|en`). Portrait = full-bleed panels with a 1000×1300 content box inset (40,230):
  top 12% and bottom 20% stay clear of the app's buttons; captions sit just above the bottom zone. `PORTRAIT.*` holds the tall versions of
  every panel; `stage` items written for a wide panel are auto-re-laid (override an item with `"v": {x,y,s,...}`).
  Maps: `goa` (detailed coast) and `india` (coarse outline; fine only when ≥12° of latitude is shown); `params.focus={lat,lon,span}` zooms;
  named areas `surat bengal madras bombay`.
- **Puppets:** Gemini sheets in `assets/puppets/` (flat green #00B140). Layout the prompts MUST follow so auto-rigging works: top row four
  heads (calm, angry, smug, worried); then torso, hat/crown, two upper arms, two forearms+hands, two legs, then a folded letter and a pen.
  Existing: `gov` (colonial officer, 1961), `gen` (Indian Army general 1961), `wife`, `girl`, `king`, `viceroy` (1911), `queen`, `merchant`,
  `cgov` (Company governor 1700s). `autorig.py` rigs a new sheet automatically (validated to 0.2 px against the hand rigs); a missing prop
  (Gemini sometimes omits the pen) is drawn as a stand-in. **Era check:** every puppet in a scene must belong to the story's century.
- **Sound:** all synthesised in `tools/comic/mix.py` from `spec.music` (wind, clock, pluck, drone, arp, tabla, timp, melody, silence)
  plus foley from the page's event list; the voice is the owner's recording; music sits ~8 dB under the voice, mastered −14 LUFS.
- **Cell of known limits:** diary/charter text types in live (a still can show half a line); crowds are one puppet repeated; the India
  outline is crude when zoomed; no panel for ceremonies beyond `stage`; maps exist only for Goa and India.

## 6b. The asset library (reuse before you create)

`assets/library/catalog.json` (data) and `assets/library/CATALOG.md` (generated, what Phase 1 reads) list every puppet, map and panel kind:
who it is, era `[from,to]`, region, side it personifies, look, sheet/rig, Gemini prompt, and the packs that used it. Tool: `tools/library.py`
(`find --era 1912 --region Delhi --text servant`, `list`, `sync`, `register`). **Phase 1 searches it before declaring a `new_puppets` entry**
(Stage 3C); `verify_pack.py` warns when a plan re-declares a catalogued puppet or omits `who/era/region/side/look`. **Phase 2 files every newly
rigged puppet into it** (`comic_finish.py` → `library.register`) and re-syncs "used in"; new sheets are re-saved losslessly smaller.
`catalog.json` also has a `wanted` list (things plans needed that do not exist yet: elephant item, street background, Indian crowd).
Entries for the first nine puppets were written by hand; edit their descriptions in `catalog.json` if they are wrong, then `sync`.

---------------------------------------------------------------------------------------------------------------------------------
## 7. Bugs and traps already hit (so you do not repeat them)

1. A scene's *end time* was passed as its *length* in the comic page: every fraction-timed item after scene 1 fired too late or never.
   Fixed (`d=END(i)-s`). The check stills now sample three-quarters through each scene to catch that class of bug.
2. Named comic panels hard-coded Goa/India things (tricolour on the Company's patch, Goa outline, Panaji pin, India map for London).
   Now parameters (`flag`, `patchColor`, `area`, `bg`, `ghost`, `scraps`, `pinFlag`).
3. The texture overlay was applied after the content offset (faint offset rectangle). Panel drawing is wrapped in `save/restore`.
4. `comic_finish.py` skips a finished video (newer than its audio): use `--force` to rebuild after changing the plan.
5. Gemini sheets carry a sparkle watermark (bottom-right, masked in `extract.py`) and crowned cap badges (repainted via `badge` in `sheets.json`).
6. Windows: Python run from Git Bash cannot open `/c/...` paths written inside code; use `C:/...`. `rm -f $VAR/*` is blocked by Claude Code's
   safety check; use fresh output folders. Pass `PYTHONIOENCODING=utf-8` when printing Hindi in a console.
7. The scheduled tasks run in the app's own folder, not the repo; every prompt says `cd C:\Automation\yts` first.
8. Excel open = tracker locked = runs wait 15 min then stop (`LOCKED`). Not an error.
9. The comic page printed `ARABIAN SEA` at a fixed screen spot (on land in portrait Goa, over the Bay of Bengal on the Charter map), always in
   English unless the plan set `text.sea`; place names were English on Hindi videos; the scale bar always said `50 km`. Now: `MAPS.*.seas`
   anchors (a label is drawn only where the whole label is on water, inside the safe zones), built-in Hindi place/sea names, a true scale bar.
10. Portrait shows only `span × 0.56 / cos(lat)` degrees of longitude: an area or pin chosen for the old wide panels falls off the frame (Goa's
   end pin on Panaji was at x −0.03; Charter's Bengal sat under the incoming patch). `verify_pack.py` now checks map panels' area/pin positions.
11. In the Claude desktop app, `%APPDATA%` is private to the app: a Python installed there (uv's default) is invisible to the owner's own terminal.
   On the 2026-12-10 PC Python lives in `C:\Automation\python` (installed with `UV_PYTHON_INSTALL_DIR=C:/Automation/python uv python install 3.12 --default`)
   and the renderer's `.venv` was built on it.

---------------------------------------------------------------------------------------------------------------------------------
## 8. Open work, in the order I would do it

1. ~~Re-render Goa and Durbar in portrait~~ — done 2026-12-10: all four videos re-rendered portrait full-bleed (Goa hi 51.2 s / en 56.2 s, Durbar hi 51.2 s / en 48.8 s, all −14 LUFS ±0.1);
   Goa's end pin refocused on Panaji (`focus` lat 15.2, lon 74.05, span 1.2). Tracker: Goa hi/en → Rendered. Durbar still has no end title card (its plan never had one).
2. **Charter `-15`:** scene 5 refocused on Bengal (`focus` lat 22.5, lon 90, span 12), now clear of the Company patch; the preview stills look
   right in both languages. Waiting only for the owner's voices, then Phase 2 finishes it.
3. ~~Phase 1 previews its own comic plan~~ — built: `python tools/comic_finish.py videos/<id> --preview` (estimated timing from word counts,
   stand-in puppets via `new_puppets.<key>.preview_as`, stills in `comic/_check/<lang>-preview/`); `verify_pack.py` runs it and lists the
   sheets under `LOOK`; STAGE_3C tells the daily run to look and fix (≤3 rounds).
4. Commit/push hygiene: MP4s are not in git (>100 MB); voice `audio.mp3` files are.
5. Diary/typing text timing, a second crowd sheet, Indian princes for 1911, a better India outline.
6. `docs/plans/STEP_4_ASSET_RUN.md`: the weekly job that builds missing engine assets (flags, uniforms, ships) on a git branch with a regression test. Not built.
7. Long videos (horizontal, later): the comic page has `?v=0` horizontal panels (1600×900); layouts there were never tuned after the portrait rework.

---------------------------------------------------------------------------------------------------------------------------------
## 9. Working agreements with the owner

- Show, don't claim: look at contact sheets/stills yourself before saying a video is fine; say what you did NOT check (sound is never heard).
- Ask before anything outward-facing (publishing, pushing, scheduling, deleting); never upload or push from an automated run.
- Keep answers short, plain, in the owner's terms ("Phase 1/2", "the daily run"). Report weak points honestly.
- Credit "Lemo-Opuscar by Lemomo (LemoLab)" (see CREDITS.md). The Lemo-Opuscar docs are CC BY-NC; the code is MIT; films you make are yours.
- Voices are the owner's ElevenLabs recordings; never invent facts or quotes; never put invented speech in a real person's mouth.
