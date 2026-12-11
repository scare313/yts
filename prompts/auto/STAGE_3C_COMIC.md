# STAGE 3C — COMIC PLAN  (only for topics tagged `SERIES: comic`; adds `comic/spec.json` next to the normal Stage 3 output)

Comic History Cartoon is a series for **map-and-decision stories**: one person's choice under pressure, land changing hands,
a paper that travels. Not for massacres, persecution or partition: those never get this style (the topic run does not tag them).
Run Stage 3 first (both `hi/spec.json` and `en/spec.json` stay as the engine fallback and give the captions), then this stage.

## The picture you are planning (portrait, native)
Shorts are 9:16. Every scene is ONE full-bleed **1080×1920** panel; the next one only slides in during the transition.
The panel's content box is **1000×1300, inset at (40, 230)**: the top 12% and the bottom 20% stay clear of the app's buttons,
and the caption sits just above the bottom zone (about 72–77% down the frame). Nothing important goes in those zones.
Never plan horizontal panels cropped to vertical (the `?v=0` horizontal page exists only for later long videos).

## What you write
`videos/<Topic_ID>/comic/spec.json` — one entry per script scene, in order, same count as the script.
Worked examples: `videos/T-261208-01/comic/spec.json` (Goa 1961, named panels), `videos/T-261208-12/comic/spec.json`
(Durbar 1911, all `stage` panels), `videos/T-261208-15/comic/spec.json` (Charter 1600, named panels on the india map). Fields:

- `sheets`: how many cut parts each puppet sheet has (read `assets/puppets/parts/index.json`).
- `map`: the map region: `goa` (a detailed coast of Goa) or `india` (a coarse subcontinent outline with Surat, Bombay, Calcutta, Madras, Delhi, Goa; named areas `surat bengal madras bombay`). A scene may zoom with `params.focus = {lat, lon, span}` (span = degrees of latitude shown); on `india` keep span ≥ 12, closer than that the outline is crude. A region outside these (Europe, the Atlantic) needs a new region in the page: use `india` for now and note "New map region needed: <name>" in `comic/needs.md`.
  - The portrait frame is narrow: it shows only `span × 0.56 / cos(lat)` degrees of longitude (span 12 at lat 22 ≈ 7.3°). Aim `focus` so the subject is where the panel needs it: on `map_patch` the area must sit in the **left 45%** (the big patch slides in from the right to 54%); on `map_pin_title` the pin must sit in the **upper third** (the title card lands in the middle). `verify_pack.py` checks both.
  - Sea names (`ARABIAN SEA`, `BAY OF BENGAL`), place names and the scale bar are drawn by the page in the right language, only where they really are; override a sea name with `text.sea` / `text.bay` only if you must.
- `text`: labels shared by the whole film (`{"en": …, "hi": …}` for every word that appears on screen).
- `title`: `{en:{main,sub}, hi:{main,sub}}` — the end title card, ≤ 4 words in `main`.
- `scenes[]`: `{panel, slot, params, text}`
  - `panel` is one of the **panel kinds** below. `slot`: `A0 A1 A2 …` for a wide kind, `B0 B1 B2 …` for a narrow kind (numbered
    with the story, each used once). In portrait every panel is full-bleed; the letter still matters: it picks the panel's
    variant and tells `stage` how to re-lay items written in wide (1600×900) or narrow (700×900) coordinates.
  - `params.puppet` / `general` / `wife` / `girl`: keys of `tools/comic/rigs.json` (the existing puppets) **or** keys you declare in `new_puppets`.
- **Library first.** Before planning, read `assets/library/CATALOG.md` (the generated catalog of every puppet, map and panel kind the series has) and run
  `python tools/library.py find --era <year> --region <place> --text "<who you need>"`. Reuse an entry whose era AND region honestly fit; the list below is a shortcut, the catalog is the truth.
- Puppets that exist (each personifies a side; match the era):
  | key | who | era |
  |---|---|---|
  | `gov` | a colonial governor/officer, khaki (Portugal's governor in Goa) | 1950s–60s |
  | `gen` | an Indian Army general | 1947–1970s |
  | `wife`, `girl` | an officer's wife and daughter | 1950s–60s |
  | `king` | a crowned King-Emperor in robes | 1900s–1930s |
  | `viceroy` | a British viceroy/official in dark court uniform (also the Durbar crowd) | 1900s–1930s |
  | `queen` | an Elizabethan queen with crown and ruff | 1550s–1600s |
  | `merchant` | a London merchant in a tall hat | 1600s |
  | `cgov` | an East India Company governor, red coat, tricorne | 1700s |
- `new_puppets` (only after the library has nothing that fits; each entry also carries `who`, `era` [from,to], `region`, `side`, `look`: the finishing run files them into the library for later Shorts): for every side the story needs that has no puppet yet (a Mughal officer, a Maratha chief …):
  `{"mughal": {"sheet": "mughal", "preview_as": "cgov", "prompt": "<full Gemini prompt, same format as prompts/comic/GEMINI_PROMPTS.md: flat green #00B140, separated pieces; top row four heads (calm, angry, smug, worried); then torso, hat/crown, two upper arms, two forearms+hands, two legs, a folded letter and a pen; brass pin dots; no text>"}}`.
  The piece order matters: `tools/comic/autorig.py` rigs a sheet automatically only when it follows it. `preview_as` (optional)
  is the existing puppet the preview draws in its place until the sheet exists (default `gov`): pick the nearest in size and pose.
  Use these keys in `params` where that character appears. The pack is still complete without the sheet: only the finishing run waits for it.
  Reuse an existing puppet whenever it honestly fits (a generic officer, a woman, a child); never use one to stand for a different named side.
  - `text`: the strings for that panel (names listed per kind), each `{en,hi}` or a plain string for numbers.
- `music`: bpm and layers (see the Goa spec): `wind clock pluck drone arp tabla timp melody silence`, placed by scene index.

## Panel kinds (the vocabulary; anything else is rejected by verify_pack)
| panel | shape | what it shows | text keys | params |
|---|---|---|---|---|
| `map_desk` | wide | printed map, a desk, a paper that slides in and lands, a puppet rising behind it | year, sub, desk | puppet, rise, worry |
| `hand_slip` | narrow | dark panel: Lisbon's faceless paper hand holds the order; ink burst on the last line | place, date | puppet, burst |
| `map_patch` | wide | the old patch on the map, a bigger one creeping in with its general | year, sub, label | general |
| `quay_ship` | narrow | a card ship, a family walking toward it, the puppet waving them aboard | quay | puppet, wife, girl |
| `choice` | wide | the other side advances; the puppet holds the order, lays it down, it will not lie flat | — | puppet |
| `sign_stamp` | narrow | the puppet signs; a stamp from the other authority lands | header, year, doc, stamp | puppet |
| `map_pin_title` | wide | the place after it all; a pin drops; the title card slaps in | — | pin (s), title (s), pinAt [lat,lon] |
| `stage` | any (A or B) | **anything else**: a background plus timed parts. Use it whenever no named panel fits, so a comic plan is ALWAYS possible | per item | `bg`, `items[]`, `cues` |

### Named panels carry story-specific looks: always set these params (a wrong flag or place is a factual error on screen)
- `flag`: `none` (default) | `tricolour` (only for India after 1947) | `eic` | `union` | a colour, on `map_patch` and `choice`; `patchColor` / `areaColor` for the two patches (use the side's own colour, never India's saffron for the Company).
- `bg: "hall"` on `map_desk` for any scene that is not on the map (London, a palace); the default draws the map.
- `map_pin_title`: `pinAt [lat,lon]`; `ghost` (dashed outline of the old patch's area), `scraps` (a torn scrap of it) and `pinFlag: "tricolour"` are Goa-specific, leave them off unless the story is about that patch.
- A prop your puppet's sheet lacks (the pen, the letter) is drawn as a plain stand-in; fine, but mention it in `comic/needs.md`.
- **Before you finish the plan, imagine each panel as a still: right country, right century, right flag, right place on the map.** If a named panel would show the wrong thing, use the `stage` panel instead.

### The `stage` panel (use it freely)
`params.bg`: `{type: map|dark|quay|hall|color, color?}` (a map uses the scene's `focus`).
`params.items[]`, drawn in order; every item may have `f` (fraction of the scene when it appears) or `sec` (seconds; `s` is always the scale), `until` (fraction), `in` (`pop rise drop slide_l slide_r fade`), `x`,`y` (written in wide 1600×900 or narrow 700×900 panel pixels; the page re-lays them into the portrait content box). When the preview shows an item badly placed, add `"v": {"x": …, "y": …, "s": …}` to it: its exact place in the 1000×1300 content box.
- `puppet`: `key`, `s` (scale ~.35–.5), `flip`, `head`, `headAt: [[f, headIndex]…]`, `pose`/`poseAt` (`shA shB elA elB neck hipA hipB`), `idle`, `walk: {from:[x,y], to:[x,y], a, b}`, `hold: {prop: "slip", k: 0|1, s, x, y, rot}`
- `crowd`: `keys[]`, `n`, `cols`, `s`, `dx`, `dy`, `x`, `y` (many small puppets in rows)
- `prop`: `key` (a puppet's sheet), `prop` (slip, pen, scroll, suitcase), `s`, `rot`, `shadow`
- `throne`, `crown` (glitters), `desk` (`label`), `ship`, `flag`, `patch` (`area` | `rect:[x,y,w,h]` | `poly`, `color`, `slide:[dx0,dx1,f0,f1]`)
- `tag` (year tag: `text`, `sub`), `label` (`text`, `size`, `color`), `slipcard` (a paper with `lines[]` that write themselves in), `stamp`, `title` (the end card)
- `pin`: `from:[lat,lon]`, `to:[lat,lon]`, `travel:{a,b}`, `route:true` (a pin that travels along a map route)
**Era check:** every puppet in a scene must belong to the story's century (a 1911 crowd is not made of 1961 army officers). If no existing puppet fits the era, declare a new puppet instead of borrowing a wrong one.
Strings in items may be `{"en":…,"hi":…}` or `"$key"` (a key of the scene's `text`). `params.cues`: `{ev:[{f|s, type}], sh:[{f|s, amp}]}` (in cues, `s` = seconds) for sounds
(`slide land hop thud whip horn pen stamp pin slap`) and screen shakes.

Rules: puppets personify a side, never a real person (no portraits; name the real parties in the narration); at most one
dark/serious panel carries no jokes; every `text` word exists in both languages; Hindi strings are Devanagari.
If the story needs a move none of these panels has, choose the nearest panel kinds and add a line to `comic/needs.md` under "New panel needed: <what>" so the owner can decide; **never stop the pack because of this, and never write "no fit": build the scene with the `stage` panel and always deliver a complete `comic/spec.json`**: research, script, scene files, voice scripts and YouTube kits are always delivered.

## Also write `videos/<Topic_ID>/comic/needs.md`
Run `python tools/comic_finish.py videos/<Topic_ID> --needs`: it lists what the owner still has to supply (voice files, puppet
sheets). For each missing puppet sheet, add its Gemini prompt below the generated text, in the style of
`prompts/comic/GEMINI_PROMPTS.md` (flat green #00B140, no text, separated pieces, four heads, brass pin dots).

## Look at your plan (required, before Stage 4)
```
python tools/comic_finish.py videos/<Topic_ID> --preview
```
draws the real comic page with timing estimated from the word counts (no voice needed) and stand-ins for puppets whose sheet
does not exist yet, then writes `comic/_check/hi-preview/contact_sheet.jpg` and `comic/_check/en-preview/contact_sheet.jpg`
(two frames per scene: 1.4 s in and three-quarters through, then the end card). **Open both images and look at every frame:**
- right country, century, flag and place on the map; the map shows the place the narration is talking about;
- every label, tag, pin and puppet fully inside the frame, none in the top 12% or behind the caption;
- the Hindi sheet has no English words on screen (and the English sheet no Devanagari);
- puppets of the story's era only, not overlapping each other; the end card readable.
Fix what you see in `comic/spec.json` (`focus`, positions, `v` overrides, texts, panel choice) and preview again, at most three
rounds. Timing is approximate: an item that fires a little early or late is fine; one that never shows is not.
If it prints `PREVIEW SKIPPED` (the renderer is not installed on this machine), say so in the report; the pack is still delivered.

## Check
`python tools/verify_pack.py videos/<Topic_ID>` validates `comic/spec.json` (vocabulary, puppets, whether each map panel's
area or pin is in view) and runs the preview again; its `LOOK` lines name the contact sheets.
