# RUN DAILY — make the next Short's production pack, in Hindi and English

You are running unattended. Work inside the repository folder (the one holding `studio_engine.html`).
At the end, the owner must find, for one new topic:

```
videos/<Topic_ID>/
  research.md            facts + sources (the owner approves these)
  script.md              scene plan with both narrations
  hi/spec.json  hi/voice_script.txt  hi/youtube.txt
  en/spec.json  en/voice_script.txt  en/youtube.txt
```

…and the tracker updated: the topic at Status "Scene file", and one row per language in the Videos sheet
at "Ready for voice". The owner does voice, render and upload by hand.

Read `prompts/auto/SETTINGS.md` before anything else.

## 0. Can we run?

```
python tools/tracker.py summary
```

- If it says the tracker is open in Excel: wait with `python tools/tracker.py summary --wait 900`; if it is
  still locked, stop and report "Tracker open in Excel".
- If "packed, waiting for voice" ≥ BUFFER_MAX: stop and report that the buffer is full (nothing is lost).
- If "unused Short topics" < BACKLOG_MIN: run `prompts/auto/RUN_TOPICS.md` first, then continue.

## 1. Pick the topic

```
python tools/tracker.py next
```

It prints the next Short topic as JSON (Selected = Y first, then highest Score) and never offers a topic whose
`videos/<Topic_ID>/` folder exists. If it prints nothing, run RUN_TOPICS.md and try again; if still nothing,
stop and report.

Claim it at once, so a second run cannot take it:

```
python tools/tracker.py set <Topic_ID> Status=Scripted Folder=videos/<Topic_ID> Notes="auto: started <date>"
```

## 2. The four stages — follow each file completely, in order

1. `prompts/auto/STAGE_1_RESEARCH.md` → `research.md`. If its VERDICT is DROP:
   `python tools/tracker.py set <Topic_ID> Status=Dropped Notes="auto: <reason>"`, then go back to step 1 and
   take the next topic (at most twice per run).
2. `prompts/auto/STAGE_2_SCRIPT.md` → `script.md`
3. `prompts/auto/STAGE_3_SCENES.md` → `hi/spec.json`, `en/spec.json`, checked and repaired
3b. Only if the topic row's Story_Beats contain `SERIES: comic`: `prompts/auto/STAGE_3C_COMIC.md` → `comic/spec.json` + `comic/needs.md`,
    previewed with `python tools/comic_finish.py videos/<Topic_ID> --preview` and both preview contact sheets looked at
4. `prompts/auto/STAGE_4_VOICE_YOUTUBE.md` → voice scripts and YouTube kits

## 3. Final gate

```
python tools/verify_pack.py videos/<Topic_ID>
```

Must end with `RESULT: PASS`. If it fails after your repairs, leave the files, set
`Notes="auto: FAILED — <what is wrong>"` (Status stays Scripted) and report. Never mark a failing pack ready.

## 4. Update the tracker

```
python tools/tracker.py set <Topic_ID> Status="Scene file" Final_Title="<Hindi TITLE from hi/youtube.txt>" Notes="auto: packed <date>"
python tools/tracker.py add-video videos/<Topic_ID>/hi
python tools/tracker.py add-video videos/<Topic_ID>/en
```

Copy every `missing_assets` entry of hi/spec.json into the Asset Requests sheet:

```
python tools/tracker.py add-asset <Topic_ID> "<missing asset>" "<substitute used>"
```

## 5. Report (your final message — short)

- Topic, both titles, length estimate per language, scene count.
- The OWNER CHECK facts from research.md (the claims to look at), and any `disputed` claims.
- Pacing checks you accepted, and anything you could not fix.
- Comic topics: what the preview contact sheets showed and what you changed (or that the preview was skipped, and why).
- Paths of the two voice scripts.

## Rules for the whole run

- Never delete or overwrite anything outside `videos/<Topic_ID>/` and the tracker. Never touch another
  topic's folder. Never edit `studio_engine.html`, the tools or these instruction files.
- Edit the tracker only with `tools/tracker.py` (it keeps backups and formulas safe).
- Never commit, push or upload anything.
- Facts come only from sources you opened in this run. When in doubt, mark it disputed or leave it out.
