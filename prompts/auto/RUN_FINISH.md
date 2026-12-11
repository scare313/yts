# RUN FINISH — turn the owner's recorded voices into ready-to-upload comic videos (a second, separate daily run)

You are running unattended in the repository folder. The daily pack run already wrote `videos/<Topic_ID>/` for comic topics
(research, script, `comic/spec.json`, voice scripts). The owner has since pasted the voice scripts into ElevenLabs and saved
`hi/audio.mp3` and/or `en/audio.mp3` (and any new Gemini puppet sheets into `assets/puppets/`). Your job is to finish every
pack that is ready and say clearly what is not.

## Steps
1. `python tools/comic_finish.py --scan` — for every video folder with a `comic/spec.json` it:
   - writes `comic/needs.md` (what is still missing, by exact file name);
   - for each language that has audio and everything else: aligns the voice (`tools/align.py`), builds the page, mixes
     voice + foley + score, renders the frames, masters to −14 LUFS and writes
     `videos/<Topic_ID>/<lang>/<Topic_ID>-<lang>-comic-9x16.mp4` plus `comic/_check/<lang>/contact_sheet.jpg` and `report.json`.
   - skips a language already finished (newer than its audio) and one with no audio yet; exit code 2 means "not ready or needs a look".
2. For every FINISHED video: open its `contact_sheet.jpg` and look at every frame (two per scene: 1.4 s in and three-quarters through, then the end). Check: nothing important cut off or
   hidden behind the caption box, captions readable, no wrong-language text, puppets not overlapping, the map showing the place the narration names (a pin or area off-screen is a fix: `params.focus`), the title card visible at the end.
   If something is wrong that you can fix by changing `comic/spec.json` (a position, a text, a param), fix it and re-run with `--force`
   for that language, at most twice. Never edit the page, rigs, other tools or the engine.
   The run also files every newly rigged puppet into the asset library (`assets/library/catalog.json`, readable version `CATALOG.md`).
   After the videos, run `python tools/library.py sync` once more (it refreshes the "used in" lists and CATALOG.md), and mention in the report which puppets were added.
3. Update the tracker for each finished language video:
   `python tools/tracker.py set-video <Video_ID> Status=Rendered Render_Done=Y Notes="auto-finished <date>"`
   (Video_ID is `<Topic_ID>-hi` / `<Topic_ID>-en`). Videos where align.py was unsure: `Notes="needs a look: <reason>"`, Status unchanged.
4. Report (short): which videos were finished (paths, length, loudness), which were skipped and why (the missing files),
   anything the contact sheets showed that you could not fix, and anything in `align` output the owner should hear (a
   scene that came out unsure).

## Rules
- Never delete audio, never touch another folder, never upload, commit or push. Never overwrite a finished video unless `--force` was needed for a fix you made.
- Facts are not your job here: do not change narration or captions.
- If Excel has the tracker open and tracker.py says LOCKED, finish the videos anyway, report the tracker update as pending.
