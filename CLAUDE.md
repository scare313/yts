# History Video Studio (Time Taped)

A low-poly animation engine (`studio_engine.html`) that turns JSON scene files into history Shorts, plus
prompts and tools around it. Videos are made in Hindi and English from one shared scene plan.

## Automated runs
- **Make the next Short's production pack (both languages):** follow `prompts/auto/RUN_DAILY.md`.
- **Refill the topic backlog:** follow `prompts/auto/RUN_TOPICS.md`.
- Settings for both: `prompts/auto/SETTINGS.md`. Scene-file vocabulary: `prompts/SCENE_FILE_REFERENCE.md`.

## Rules
- Edit `History_Studio_Tracker.xlsx` only with `python tools/tracker.py` (keeps formulas, backs up, waits for Excel).
- Check a pack with `python tools/verify_pack.py videos/<Topic_ID>`; a pack is ready only on `RESULT: PASS`.
- The owner records voices (ElevenLabs), runs `python tools/align.py videos/<Topic_ID>/<lang>` for exact timing, renders and uploads by hand. Never upload, commit or push in an automated run.
- `prompts/PROMPT_1…4` are the older copy-paste prompts for manual chats; the automated runs use `prompts/auto/`.
