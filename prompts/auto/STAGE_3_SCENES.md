# STAGE 3 — SCENE FILES  (script.md ➜ `hi/spec.json` + `en/spec.json`, checked and repaired)

You are the animation director. You turn the scene plan in `script.md` into the engine's scene file — once —
and then make the second language's file by changing only the words. Then you check both with the engine and
repair them until they are clean. The vocabulary, asset library and rules are in
`prompts/SCENE_FILE_REFERENCE.md`: read ALL of it before you design anything. Only words listed there are
understood. Read `prompts/auto/SETTINGS.md` for look, loop and end-card defaults.

## Step A — build `videos/<Topic_ID>/hi/spec.json`

1. **meta**: `id` = `<Topic_ID>-hi`, `title` = a working title (Stage 4 picks the final one), `format` "short",
   `lang` "hi", `channel` = Hindi channel name, `captions` true, `look` = SETTINGS look, `pace` "calm",
   `loop` true only if script.md says LOOP yes, no `end_card`.
2. **characters**: every recurring person ONCE, with a type + colour overrides that make them recognisable
   (a signature colour, beard, plume, hat) + a `label`. Same look in every scene.
3. **scenes**: one per scene in script.md, same order. `narration`, `caption`, `keyword` are copied
   byte-for-byte from the HI lines of script.md (one keyword → a string; "a | b" → `["a", "b"]`). Choose setting, time, camera, focus, elements, fx so the
   picture shows what the words say at that moment (the scene's Visual line).
   - Opening scene: the exact moment the narration opens in, readable with the sound off, red title
     (`title_style` "red"), a little life from frame one.
   - Rules, not suggestions: troop movement → an `arrow`; a numeric contrast → a `vs` card; the one decision
     that changed everything → exactly one `freeze` on that person; a person's first appearance → `name_card`
     (only in a scene where they are on screen AND named); a date that matters → `year`.
   - One steady shot per scene; a second, closer `static` shot only in a scene over 7 s; never a shot under 3 s.
   - Sound: follow SOUND DIRECTION — 2–4 deliberate `sfx` moments where nothing fires automatically,
     `ambience` where the automatic one is wrong.
   - Variety: never the same setting + camera twice in a row; at most one map scene; no timeline unless the
     dates ARE the story.
   - Accuracy of visuals: period-correct factions and costumes, real coordinates on maps.
   - Build from the ASSET LIBRARY and STORY KITS. Something in the library is never "missing".
4. **thumbnail**: the scene that carries the money shot, text ≤ 4 words, sub ≤ 5 words, year.
5. **missing_assets**: only things truly absent from the library that matter, each with the substitute used.
6. Run the PRE-FLIGHT CHECKLIST from the reference on your scene list and fix every violation before saving.
   Valid JSON: double quotes, no comments, no trailing commas.

## Step B — make `videos/<Topic_ID>/en/spec.json`

Copy the Hindi file and change ONLY these text fields — every other value (settings, cameras, positions,
elements, colours, timings fractions, sfx, look) stays identical, so both videos share one set of pictures:

- `meta.id` → `<Topic_ID>-en`, `meta.lang` → "en", `meta.title`, `meta.channel` → English channel name
- `characters.<key>.label`
- each scene: `narration`, `caption`, `keyword` (byte-for-byte from the EN lines of script.md), `title`,
  `chapter`, `name_card.name` and `name_card.role` (keep `years`), `freeze.label`
- `card`: `sub`, `vs_labels`, and `text` only if it is words (numbers stay)
- `map`: `places[].name`, `rivers[].name`, `routes[].label`, `areas[].label`
- `timeline.events[].label`
- `elements[].label` (arrow labels)
- `thumbnail.text`, `thumbnail.sub`
- `missing_assets` may stay in English in both files

English labels follow the same length limits as Hindi (titles ≤ 5 words, name-card role short). Use the
English spellings chosen in script.md. No Devanagari may remain anywhere in the English file.

## Step C — check, repair, repeat

Run:

```
python tools/verify_pack.py videos/<Topic_ID> --scenes-only
```

It runs the engine's checks on both files (warnings, pacing checks, caption/narration sentence breaks, Hindi
left in the English file), compares the two files' visuals and their text against script.md, and saves a
still of every scene plus `_check/contact_sheet.jpg` in each language folder.

1. Fix every ERROR and every engine WARNING/CHECK it lists, using only the reference's vocabulary. A
   visual fix goes into BOTH files. If a check forces a change of words (a scene over the word limit), change
   script.md first, then both files, and say so in your report.
2. LOOK at both contact sheets (open the images). For every scene ask: is the subject clear and inside the
   frame? Does anyone stand cut off at the edge, behind a pillar, or with their back to us? Does the caption
   cover the subject? Is anything important in the bottom 20% or right 15% (YouTube's buttons)? Does the
   picture show what the narration says at that moment? Is frame one readable with the sound off? Fix
   what fails, in both files.
3. Re-run verify_pack. Repeat until there are no errors and no engine warnings, at most 4 rounds. Pacing
   checks you consciously accept must be listed with a reason in your report.

Then score both files 1–10 on: frame one, hook speed, mute-first, visual rhythm, staging, sound design.
Anything below 7: rewrite that scene's blocking (use the GOLDEN SCENES as the model) and re-check.

## Lessons from reviewed runs (check these before the first verify)

- `room` and `tent` are lit like candle-lit interiors even at `day`: people in them read as dark silhouettes.
  For an office or a reading/signing scene that must be clear, prefer `palace`, `court` or another outdoor
  setting with a table; keep `room` for secret night meetings.
- A `ship` flies the East India Company flag unless you give it `"flag"`. Always set it for any other ship.
- Character types follow their era: `portuguese`, `british_soldier`, `sepoy` … are 16th–19th century.
  For the 20th century use `modern_soldier`, `officer_suit`, `leader`, `freedom_fighter` with colour
  overrides (khaki coat + `hat: "cap"` for a uniformed officer), and list the substitute in missing_assets.
- Put the person a freeze circles in FRONT of their own army (e.g. `[-3, 8]`), or the army hides them.
- People at the default distance on `coast` and other wide outdoor scenes are tiny: bring them near the
  camera (z ≈ 4–5) and set `zoom` 0.6–0.75.
- A map `token` puts soldiers ON a place: only use one where that army really stands.
- Scenes longer than about 9 s need a second, closer `static` shot (`"shots"`), or the pacing check fires.
