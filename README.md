# History Video Studio — engine v1.1 (Time Taped)

## Automated Shorts, Hindi + English (Claude does research → scene files → upload kits)
- `prompts/auto/RUN_DAILY.md` — Claude picks the next topic from the tracker and writes `videos/<Topic_ID>/`:
  `research.md` (facts + sources to approve), `script.md`, and `hi/` + `en/`, each with `spec.json`,
  `voice_script.txt` (paste into ElevenLabs v4, tags included) and `youtube.txt` (title, description, tags, pinned comment).
  The tracker gets the topic at "Scene file" and one row per language in the **Videos** sheet ("Ready for voice").
- `prompts/auto/RUN_TOPICS.md` — refills the tracker with Short topics (lectures in `lectures/` + this week's trends).
- **Comic History Cartoon series** (`SERIES: comic` topics): the daily run also writes `comic/spec.json` (`STAGE_3C_COMIC.md`). After you record the voices,
  `python tools/comic_finish.py videos/<Topic_ID>` (or the scheduled `RUN_FINISH.md`) aligns the voice, builds the comic page, mixes sound and renders
  `<lang>/<Topic_ID>-<lang>-comic-9x16.mp4`. `--needs` lists what is missing. Needs Node, ffmpeg and the Lemo-Opuscar renderer (see CREDITS.md).
- `prompts/auto/SETTINGS.md` — channel names, audiences, lengths, voice tags.
- You: approve facts (Facts_Verified = Y) → record both voices (save as `audio.mp3` in `hi/` and `en/`) → `python tools/align.py videos/<Topic_ID>/hi` (and `/en`) for exact scene + caption timing → preview in the engine → `python tools/render.py videos/<Topic_ID>/hi` (and `/en`) → upload from the Videos sheet.
- `tools/align.py` finds the pauses in your recording and matches them to the script. If the recording doesn't fit (a scene missing, words changed), it says where and writes nothing; `--force` writes anyway.
- Tools: `python tools/tracker.py summary|next|set|add-topics|add-video|add-asset` (safe Excel edits, backups in `backups/`), `python tools/verify_pack.py videos/<Topic_ID>` (the gate: RESULT: PASS).

## Manual workflow (copy-paste prompts)

New in v1.1: cuts inside scenes, sound effects & ambience, sentence-synced captions with red keywords,
Time Taped tape titles / REC year counter / name cards, VS cards, freeze-frames, battlefield arrows,
evidence-board maps, loop endings, a 12 s end screen for long videos, and pacing checks. See the guide.

Full guide: https://claude.ai/artifact/4you5yLs39hNaX8VEk5q5M

Quick start
1. Open `studio_engine.html` in Chrome/Edge → **Open video folder** → pick `videos/L01-S01` → Space to play.
2. Mine a lecture: `prompts/PROMPT_1_LECTURE_MINER.md` → paste the CSV into `History_Studio_Tracker.xlsx` (Content sheet).
3. Make a video: `prompts/PROMPT_2_PRODUCTION_PACK.md` (new chat per video) → save the JSON files into `videos/<Topic_ID>/`.
4. Voice (Sarvam): `python tools/tts.py videos/<Topic_ID> --provider sarvam --speaker <voice>`   (needs env var SARVAM_API_KEY)
   Pick a voice first: `python tools/tts.py videos/L01-S01 --provider sarvam --audition male`
   ElevenLabs instead: `python tools/tts.py videos/<Topic_ID> --voice YOUR_VOICE_ID` (env var ELEVENLABS_API_KEY)
5. Preview in the engine, fix anything under **Checks**. Warnings, or a scene that feels flat or cluttered? Paste the spec + the Checks text into `prompts/PROMPT_4_SCENE_DOCTOR.md` (new chat) and it returns a repaired file with a changelog.
6. Render: `python tools/render.py videos/<Topic_ID>`  → `<Topic_ID>.mp4` + thumbnail.

Checks without the browser: `python tools/render.py videos/<Topic_ID> --check` prints the same warnings and pacing checks as the Checks panel (no render, no ffmpeg needed) and saves a still of every scene plus `contact_sheet.jpg` in `videos/<Topic_ID>/_check/` (`report.txt` / `report.json`). The engine, tts.py and render.py ignore that folder.

English videos: set `"lang": "en"` in `meta`. Captions then also split at full stops (not after Mr., Dr., St., c., a.m. or an initial), keywords highlight as whole words or phrases in any case, and the tagline, first chapter name and Sarvam language (`en-IN`) switch to English. Checks warn about any Hindi text left in an English file. Every other text field (labels, name cards, map names and route labels, vs labels) must be written in English in the scene file.

Art styles: add `"look"` to `meta` (or to a single scene) — same scene file, different art. `painting` (flat illustrated storybook) and `shadowplay` (black silhouettes on a lit screen) are true 2.5D flat art drawn by a second renderer; `ink`, `miniature` and `puppet` are quick filters on the 3D look. `DEMO-PAINTING` is the Plassey short in painting with shadowplay on the hook and the betrayal; `DEMO-STYLES` mixes the filter looks. Guidance on when to use each is in ART STYLES in `prompts/SCENE_FILE_REFERENCE.md`.
Shorts-first: scripts default to 35–45 s with a seamless loop (last line flows into the first). The vocabulary reference lives in `prompts/SCENE_FILE_REFERENCE.md` — the master copy; Prompt 2 and Prompt 4 embed an identical copy, so after editing the master, paste the same change into both.

Setup once: Chrome or Edge · Python 3.10+ · ffmpeg (`winget install Gyan.FFmpeg`) · `pip install playwright`.

Examples: `L01-S01` Plassey Short · `L02-S04` Panipat Short · `DEMO-LONG` every scene type in 16:9 · `DEMO-ASSETS` the newest assets (snow ridge, trench, airfield, PLA, frozen soldiers).
What the engine can draw today is listed in the ASSET LIBRARY section of `prompts/SCENE_FILE_REFERENCE.md` (and the copies inside Prompts 2 and 4). When you add a new asset to the engine, add it to that list too, so the AI uses it instead of reporting it as missing.
Try the voice pipeline for free: `python tools/tts.py videos/L01-S01 --provider sarvam --mock` (silent placeholder audio at speaking pace).
The full guide is also in this folder: History_Video_Studio_Guide.pdf
