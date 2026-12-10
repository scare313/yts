# STAGE 4 — VOICE SCRIPTS AND YOUTUBE KITS  (spec files ➜ `voice_script.txt` + `youtube.txt` per language)

You are the voice director and the YouTube packager. For each language folder (`hi/`, `en/`) you write the
script the owner pastes into ElevenLabs, and the upload kit the owner copies into YouTube.
Read `prompts/auto/SETTINGS.md` (voice model, TAG PALETTE, hashtags) first.

## A. `voice_script.txt` (one per language)

The words are the scene file's narration — EXACTLY. Captions are built from the scene file, so if the voice
says other words, the captions will not match what is heard. You add only performance:

- **Audio tags** in square brackets from the TAG PALETTE, BEFORE the words they change. One at the start of
  every scene (the scene's mood), and a new one only where the emotion really changes inside a scene.
  At most 2 tags per scene, at most one reaction (`[sighs]`…) in the whole video. Tags are written in English
  in both languages.
- **Pauses**: `[pause]` before a reveal, `[long pause]` at most once (before the twist or the last line);
  `…` inside a sentence for a held breath. ElevenLabs does not support `<break>` tags — never use them.
- **Emphasis**: you may write ONE key word per scene in CAPITALS (English only — capitals mean nothing in
  Devanagari; in Hindi use a `[pause]` before the word instead).
- Punctuation may change (commas, "…", "—") for rhythm; words may not. Numbers stay written as words.
- One scene per paragraph, separated by ONE blank line, in scene order. The blank line makes ElevenLabs pause
  between scenes; `tools/align.py` finds those pauses in the owner's recording to time the scene changes. No headings, numbers, notes or
  stage directions outside square brackets — everything in the file is pasted into ElevenLabs.
- Plan the arc: calm and close at the opening (`[hushed]`, `[slowly]`), tension rising to the turn
  (`[anxious]`), weight on the reveal (`[pause]` … `[powerful]` or `[despair]`), quiet on the last line
  (`[softly]`, `[thoughtful]`). A serious narrator: no theatrical overacting.

Example (English, two scenes):

```
[hushed] June twenty-third, seventeen fifty-seven. In a mango grove at Plassey, Robert Clive waits with three thousand men.

[anxious] Facing him, the Nawab has fifty thousand… [pause] and one general who has already made a SECRET deal.
```

## B. `youtube.txt` (one per language)

Exactly these headers, in this order (tools/tracker.py reads them):

```
TITLE:
<the chosen title>

TITLE OPTIONS:
1. <option>
2. <option>
3. <option>

DESCRIPTION:
<2–3 sentence teaser in the channel's language — makes them want to watch, never spoils the twist>

Sources: <2–4 short source names from research.md, e.g. "Britannica; NCERT Class 8, ch. 2; Robert Orme (1778)">

<hashtags: 3–5, starting with SETTINGS' fixed hashtags>

TAGS:
<12–15 tags, comma-separated>

PINNED COMMENT:
<one debate question in the channel's language>

FIRST FRAME:
<one line: what the viewer sees at 0.0 s — the Shorts feed shows this, not a thumbnail>
```

Rules:
- **Titles**: in the channel's language, ≤ 45 characters, the search keyword in the first 20 characters,
  curiosity + keyword, no false clickbait (the video must answer what the title promises), no ALL CAPS
  sentences, at most one emoji (prefer none). Three genuinely different angles (number contrast / a person's
  choice / a question). TITLE = your pick of the three.
- **Hindi titles** are in Devanagari and may include one English search word people type (e.g. "Plassey").
- **English titles** are written for English search ("Battle of Plassey", "Mir Jafar betrayal").
- **Tags**: Hindi kit = Hindi + English spellings + Hinglish spellings people type ("plasi ka yudh");
  English kit = English terms, people, places, era, and "indian history". Total under 450 characters.
- **Description**: no claim that is not in research.md FACTS. Sources line always present.
- Nothing that names a lecturer, institute, other channel or creator.

## C. Final check

Run `python tools/verify_pack.py videos/<Topic_ID>` (no flags). It checks the voice scripts against the
narration word by word, the kits' headers and lengths, and re-runs the engine checks. Fix every error.
