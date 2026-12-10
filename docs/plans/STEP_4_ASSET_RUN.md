# Step 4 — the asset run (plan)

Status: planned, not built. Build after step 3 (scheduling), once 5–10 Shorts have been approved and the
Asset Requests sheet shows which gaps repeat.

## Goal

Turn the `missing_assets` that daily runs log into real engine assets, automatically, without ever risking the
videos that already work. Claude builds; the owner approves what it looks like; nothing reaches the live engine
without both a passing regression test and that approval.

The daily run keeps its rule: it never edits `studio_engine.html`. Asset work is a separate, weekly job.

## Where an asset lives (what a change touches)

| Kind | Engine code | Risk | Examples |
|---|---|---|---|
| A — data | `flagTexture()` styles · `CHAR_TYPES` presets · `FACTIONS` · `NAMED` colours | low | Portuguese/Dutch flags, 1961 khaki officer, WWII uniforms, police |
| B — new model | `building()` or `prop()` (3D) **and** the matching drawer in `class Flat` (painting/shadowplay) **and** the `PROPS` / `BUILDINGS` lists | medium | steam liner, warship, jeep, tank, train, radio, binoculars, a recognisable monument |
| C — core | `person()` body, new `SETTINGS` world, new camera or action | high | new setting types, animal bodies, new actions |

Every kind also updates the ASSET LIBRARY in `prompts/SCENE_FILE_REFERENCE.md` and its two copies in Prompts
2 and 4, and gets a demo scene. Kind C is never done unattended: the run proposes it and stops.

## The weekly run (`prompts/auto/RUN_ASSETS.md`, to write)

1. **Preconditions.** Clean git tree. No earlier asset branch still waiting for review (asset branches never
   stack up). Tracker not open in Excel.
2. **Pick.** `python tools/tracker.py asset-queue` groups the Asset Requests by asset (similar wording counts
   as one), with how many topics asked for it and whether any of them is Selected or waiting for voice.
   Take up to ASSETS_PER_RUN (default 3) kind A/B assets, highest count first; an asset that blocks a
   Selected topic jumps the queue. Mark them `Building`.
3. **Branch.** `git checkout -b assets/<YYMMDD>` from the current working branch. Never on `main`.
4. **Research the look.** Period-correct shape, colours and markings, described in words in the commit
   message (a 1961 Portuguese colonial uniform: light khaki, peaked cap…). No copying of photos, logos or
   brand marks; no real faces (the engine is faceless by design).
5. **Build.** Kind A: add the entries. Kind B: the 3D model, the flat drawer, the list entry — in the engine's
   existing low-poly style, sized against a person (scale 1 = one person-height ≈ 1.8 units).
6. **Register.** Add each asset to the ASSET LIBRARY (master), then `python tools/sync_reference.py` copies
   the master into Prompts 2 and 4 so the three never drift. Remove it from "NOT AVAILABLE YET".
7. **Demo.** `videos/DEMO-ASSETS-<YYMMDD>/spec.json`: each new asset in its natural scene, in diorama,
   painting and shadowplay (and ink for kind B), plus one scene of the story that asked for it.
8. **Prove nothing broke.** `python tools/regress.py --base <working branch>` renders every existing video
   (all of `videos/`, both languages) with the old and the new engine and compares frames every 0.5 s.
   Any difference above invisible noise (more than 8/255 in any pixel) fails the run: fix or drop that asset.
   `render.py --check` on the demo must show no warnings.
9. **Hand over.** Commit on the asset branch. Asset Requests → `Ready for review`, Notes = branch name and the
   path of the demo's contact sheet. Report: what was built, what was dropped and why.

## Owner review (a few minutes, weekly)

Open `videos/DEMO-ASSETS-<YYMMDD>/_check/contact_sheet.jpg` (or the demo folder in the engine).
- **Approve:** tell Claude "merge assets/<YYMMDD>". It merges into the working branch and sets the requests to
  `Added`.
- **Reject or tweak:** reply with what is wrong ("liner needs two funnels"); next week's run revises it first.
- An asset left unreviewed blocks the next asset run, never the daily run.

## Upgrade waiting packs (after a merge)

For packs still at `Ready for voice`, replace the stand-in with the new asset (the Scene Doctor already has
this rule: an entry in missing_assets that the library now covers gets swapped back in). Only visual fields
change; `verify_pack.py` must still pass, and it already guarantees the words did not change, so no voice is
re-recorded. Packs already voiced or rendered are left alone unless the owner asks.

## Tooling to build

| Tool | What |
|---|---|
| `prompts/auto/RUN_ASSETS.md` | the run above |
| `tools/regress.py` | the frame-by-frame old-vs-new engine comparison used for step 1, made into a tool (`--base <git ref>`, report per video and time) |
| `tools/sync_reference.py` | copies the SCENE FILE REFERENCE master into Prompts 2 and 4 (replaces the manual three-way sync) |
| `tracker.py asset-queue` / `asset-set` | grouped queue of requests; status updates |
| Asset Requests sheet | Status list gains `Building` and `Ready for review` |
| SETTINGS.md | ASSETS_PER_RUN (3), MIN_REQUESTS (2 topics before an asset is built, unless it blocks a Selected topic) |

## Schedule

Weekly, after RUN_TOPICS (e.g. Sunday). Skipped automatically while a previous asset branch awaits review.

## First candidates (from the Goa pack)

| Request | Kind | Note |
|---|---|---|
| Portuguese flag | A | a new `flagTexture` style |
| 1961 Portuguese uniform | A | `CHAR_TYPES` preset: light khaki, peaked cap, European skin |
| Steam passenger liner | B | hull + funnels + no sails; needs a Flat drawer |
| Aircraft and warships of 1961 | B | `aircraft` exists (transport plane); a grey warship is new |

## Open decisions (for the owner, before building)

- Cadence: weekly, or only when an asset has been requested by 2+ topics?
- Upgrade voiced-but-unrendered packs too, or only packs waiting for voice?
