# RUN TOPICS — refill the tracker with Short topics (weekly, or when the backlog is low)

You are running unattended in the repository folder. Goal: at least BACKLOG_MIN unused Short topics in the
tracker (see `prompts/auto/SETTINGS.md`), each one a single strong moment both the Hindi and the English
channel can tell.

## 0. What do we have?

```
python tools/tracker.py summary
python tools/tracker.py used > _topics_used.txt
```

`_topics_used.txt` lists every title already in the tracker (avoid repeating them). Delete it at the end.

## 1. Sources of topics — use both

**A. Lectures not mined yet.** For every `lectures/<Lecture_ID>_transcript.txt` whose Lecture_ID is not yet in
the Content sheet (check the IDs in `python tools/tracker.py summary`), follow
`prompts/PROMPT_1_LECTURE_MINER.md` as your method, with these changes:
- Shorts only (no long videos), at most 10 per lecture, Parent_ID empty.
- Skip its output steps 1–2; produce only the CSV rows.
- Working_Title and Hook_Angle in Hindi (as the prompt says); Story_Beats may be in English.

**B. Trends.** Follow `prompts/PROMPT_3_TREND_SCOUT.md` as your method (use web search; check today's date),
with these changes:
- Produce 5–10 ideas, not a fixed 10. Prefer evergreen ideas; a timely idea must put its last publish date in
  Story_Beats.
- Both channels speak to the same young Indian audience, so one idea serves both. Score search interest
  for the Hindi AND the English title (what people type in each language). Note in Story_Beats:
  `EN: <the English search keyword>`.
- Keep its DROP rules exactly (no current political or religious disputes, no recent tragedies, no unverified
  claims).

## 2. Write the CSV

Write the rows to `topics_inbox.csv` (UTF-8) with exactly this header:

```
Topic_ID,Lecture_ID,Type,Parent_ID,Working_Title,Hook_Angle,Story_Beats,Era,Key_People,Places,Transcript_Location,Est_Length,Score,Duplicate_Of
```

- Every field in double quotes ("" for a quote inside a field), no line breaks inside fields — a comma in an
  unquoted Hindi hook shifts every column after it (tracker.py rejects such rows).
- Type is always `Short`. Est_Length `50`.
- Topic_ID: lectures `L03-S01`…; trends `T-YYMMDD-01`… (today's date).
- Story_Beats: `SPINE: X wanted Y, but Z | setup | turn | payoff | MONEY SHOT: <frame-one image> | EN: <English search keyword>`
- Series: add `| SERIES: comic` at the end of Story_Beats for map-and-decision stories (a person's choice under orders, land changing hands, a paper that travels; see STAGE_3C_COMIC.md). Never for massacres, persecution or partition. At most 1 in 3 topics.
- Score 1–10 = story strength × visual fit (only assets in the ASSET LIBRARY of
  `prompts/SCENE_FILE_REFERENCE.md`) × search interest in BOTH languages.
- Never a topic that repeats one in `_topics_used.txt`; put the overlapping title in Duplicate_Of if close.

## 3. Load and clean up

```
python tools/tracker.py add-topics topics_inbox.csv
```

It skips duplicates and reports what it added. Then delete `topics_inbox.csv` and `_topics_used.txt`.

## 4. Report

How many topics were added (lecture / trend), the top 3 by Score, and any timely topic with its last
publish date.
