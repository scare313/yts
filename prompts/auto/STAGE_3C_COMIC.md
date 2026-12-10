# STAGE 3C — COMIC PLAN  (only for topics tagged `SERIES: comic`; adds `comic/spec.json` next to the normal Stage 3 output)

Comic History Cartoon is a series for **map-and-decision stories**: one person's choice under pressure, land changing hands,
a paper that travels. Not for massacres, persecution or partition: those never get this style (the topic run does not tag them).
Run Stage 3 first (both `hi/spec.json` and `en/spec.json` stay as the engine fallback and give the captions), then this stage.

## What you write
`videos/<Topic_ID>/comic/spec.json` — one entry per script scene, in order, same count as the script.
Look at `videos/T-261208-01/comic/spec.json` (Goa) as the worked example. Fields:

- `sheets`: how many cut parts each puppet sheet has (read `assets/puppets/parts/index.json`).
- `map`: the map region: `goa` (a detailed coast of Goa) or `india` (a coarse subcontinent outline with Surat, Bombay, Calcutta, Madras, Delhi, Goa). A scene may zoom with `params.focus = {lat, lon, span}` (span = degrees of latitude shown); on `india` keep span ≥ 12, closer than that the outline is crude. A region outside these (Europe, the Atlantic) needs a new region in the page: use `india` for now and note "New map region needed: <name>" in `comic/needs.md`.
- `text`: labels shared by the whole film (`{"en": …, "hi": …}` for every word that appears on screen).
- `title`: `{en:{main,sub}, hi:{main,sub}}` — the end title card, ≤ 4 words in `main`.
- `scenes[]`: `{panel, slot, params, text}`
  - `panel` is one of the **panel kinds** below. `slot` is the page cell: wide panels `A0 A1 A2 …`, narrow panels `B0 B1 B2 …`
    (a wide panel must use column A, a narrow one column B; rows go top to bottom with the story).
  - `params.puppet` / `general` / `wife` / `girl`: keys of `tools/comic/rigs.json` (the existing puppets) **or** keys you declare in `new_puppets`.
- `new_puppets`: for every side the story needs that has no puppet yet (a queen, a merchant, a Mughal officer …):
  `{"queen": {"sheet": "eng", "prompt": "<full Gemini prompt, same format as prompts/comic/GEMINI_PROMPTS.md: flat green #00B140, separated pieces, head + 3 expression heads, cap/hat piece, one prop, brass pin dots, no text>"}}`.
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
`params.items[]`, drawn in order; every item may have `f` (fraction of the scene when it appears) or `sec` (seconds; `s` is always the scale), `until` (fraction), `in` (`pop rise drop slide_l slide_r fade`), `x`,`y` (panel pixels; wide panels are 1600×900, narrow 700×900):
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

## Check
`python tools/verify_pack.py videos/<Topic_ID>` validates `comic/spec.json` too.
