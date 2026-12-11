#!/usr/bin/env python3
"""
History Video Studio — check a bilingual production pack before it is marked ready.

  python tools/verify_pack.py videos/<Topic_ID>                 everything (final gate, ends with RESULT: PASS/FAIL)
  python tools/verify_pack.py videos/<Topic_ID> --scenes-only   research + script + both spec.json (Stage 3)
  options: --no-engine (skip render.py --check)  --no-stills (engine check without scene stills)

Checks
  research.md   exists, VERDICT: GO, FACTS table with links
  script.md     scenes with HI/EN narration, caption, keyword
  hi/ en/       spec.json: valid, meta (id, lang, short, calm, captions), text identical to script.md,
                numbers written as words in narration, keywords present in captions, word counts;
                both files show the SAME pictures (everything except the text fields is identical);
                engine warnings and pacing checks (render.py --check) per language
  voice_script.txt  one paragraph per scene, same words as the narration (tags/punctuation aside), allowed tags
  youtube.txt   all headers, title/description/tag limits, Sources line, #shorts, right script for the language
Exit code 1 when there is any ERROR.
"""
import argparse, json, os, re, subprocess, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
LANGS = ("hi", "en")
WORDS = {"hi": (95, 120, 26), "en": (95, 120, 26)}      # total min, total max, per-scene warning limit
DEVANAGARI = re.compile(r"[ऀ-ॿ]")
BAD_TAGS = {"laughs", "laughs harder", "sarcastic", "mischievously", "giggles", "wheezing", "snorts"}
KIT_HEADERS = ["TITLE", "TITLE OPTIONS", "DESCRIPTION", "TAGS", "PINNED COMMENT", "FIRST FRAME"]


class Report:
    def __init__(self):
        self.errors, self.warns = [], []

    def err(self, where, msg):
        self.errors.append(f"ERROR  [{where}] {msg}")

    def warn(self, where, msg):
        self.warns.append(f"WARN   [{where}] {msg}")


# ------------------------------------------------------------------ text helpers
def words(text):
    """Words without surrounding punctuation, lower-case — for comparing what is spoken."""
    out = []
    for w in (text or "").split():
        while w and unicodedata.category(w[0])[0] in "PS":
            w = w[1:]
        while w and unicodedata.category(w[-1])[0] in "PS":
            w = w[:-1]
        if w:
            out.append(w.lower())
    return out


def norm_ws(t):
    return re.sub(r"\s+", " ", (t or "").strip())


def kw_list(k):
    if isinstance(k, list):
        return [str(x).strip() for x in k if str(x).strip()]
    return [x.strip() for x in str(k or "").split(" | ") if x.strip()]


def kw_in(caption, kw):
    cw, kwd = words(caption), [re.sub(r"['’]s$", "", w) for w in words(kw)]
    cw = [re.sub(r"['’]s$", "", w) for w in cw]
    return any(cw[i:i + len(kwd)] == kwd for i in range(len(cw) - len(kwd) + 1)) if kwd else False


# ------------------------------------------------------------------ files
def read(path):
    return open(path, encoding="utf-8-sig").read() if os.path.exists(path) else None


def parse_script(text):
    scenes, cur = [], None
    sec = text.split("## SCENES", 1)[1] if "## SCENES" in text else ""
    sec = re.split(r"^## (?!#)", sec, flags=re.M)[0]
    for line in sec.splitlines():
        m = re.match(r"^###\s*(\d+)", line.strip())
        if m:
            cur = {"n": int(m.group(1))}
            scenes.append(cur)
            continue
        m = re.match(r"^-\s*(HI|EN)\s+(narration|caption|keyword):\s*(.*)$", line.strip(), re.I)
        if m and cur is not None:
            cur[f"{m.group(1).lower()}_{m.group(2).lower()}"] = m.group(3).strip()
    return scenes


def strip_text(spec):
    """The spec without its language-dependent text, to compare the two languages' visuals."""
    s = json.loads(json.dumps(spec))
    for k in ("id", "lang", "title", "channel", "end_card"):
        s.get("meta", {}).pop(k, None)
    for c in (s.get("characters") or {}).values():
        if isinstance(c, dict):
            c.pop("label", None)
    for k in ("text", "sub"):
        (s.get("thumbnail") or {}).pop(k, None)
    s.pop("missing_assets", None)
    for sc in s.get("scenes", []):
        for k in ("narration", "caption", "keyword", "title", "chapter"):
            sc.pop(k, None)
        if isinstance(sc.get("name_card"), dict):
            sc["name_card"] = {"years": sc["name_card"].get("years")}
        if isinstance(sc.get("freeze"), dict):
            sc["freeze"].pop("label", None)
        card = sc.get("card")
        if isinstance(card, dict):
            card.pop("sub", None)
            card.pop("vs_labels", None)
            if isinstance(card.get("text"), str) and re.search(r"[^\W\d_]", card["text"]):
                card.pop("text")
        mp = sc.get("map")
        if isinstance(mp, dict):
            for key, field in (("places", "name"), ("rivers", "name"), ("routes", "label"), ("areas", "label")):
                for x in mp.get(key, []) or []:
                    if isinstance(x, dict):
                        x.pop(field, None)
        tl = sc.get("timeline")
        if isinstance(tl, dict):
            for e in tl.get("events", []) or []:
                if isinstance(e, dict):
                    e.pop("label", None)
        for e in sc.get("elements", []) or []:
            if isinstance(e, dict):
                e.pop("label", None)
    return s


def diff(a, b, path=""):
    if type(a) is not type(b):
        return [path or "(root)"]
    if isinstance(a, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            out += [f"{path}.{k}".lstrip(".")] if (k in a) != (k in b) else diff(a[k], b[k], f"{path}.{k}".lstrip("."))
        return out
    if isinstance(a, list):
        if len(a) != len(b):
            return [f"{path} (length {len(a)} vs {len(b)})"]
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += diff(x, y, f"{path}[{i}]")
        return out
    return [] if a == b else [path]


def parse_kit(text):
    kit, cur, buf = {}, None, []
    for line in text.splitlines():
        m = re.match(r"^(TITLE OPTIONS|TITLE|DESCRIPTION|TAGS|PINNED COMMENT|FIRST FRAME):\s*(.*)$", line)
        if m:
            if cur:
                kit[cur] = "\n".join(buf).strip()
            cur, buf = m.group(1), ([m.group(2)] if m.group(2) else [])
        elif cur:
            buf.append(line)
    if cur:
        kit[cur] = "\n".join(buf).strip()
    return kit


# ------------------------------------------------------------------ checks
def check_research(folder, R):
    t = read(os.path.join(folder, "research.md"))
    if t is None:
        return R.err("research.md", "missing")
    if not re.search(r"^VERDICT:\s*GO", t, re.M):
        R.err("research.md", "VERDICT is not GO")
    facts = t.split("## FACTS", 1)[1] if "## FACTS" in t else ""
    facts = re.split(r"^## ", facts, flags=re.M)[0] if facts else ""
    rows = [l for l in facts.splitlines() if l.strip().startswith("|") and not re.match(r"^\|\s*[-#]", l.strip())]
    if not rows:
        R.err("research.md", "no FACTS table")
    for l in rows:
        if "http" not in l:
            R.err("research.md", f"fact without a link: {l.strip()[:90]}")
    if "## OWNER CHECK" not in t:
        R.warn("research.md", "no OWNER CHECK section")


def check_spec(folder, topic, lang, script, R):
    where = f"{lang}/spec.json"
    p = os.path.join(folder, lang, "spec.json")
    if not os.path.exists(p):
        R.err(where, "missing")
        return None
    try:
        spec = json.load(open(p, encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        R.err(where, f"invalid JSON (line {e.lineno}, col {e.colno}): {e.msg}")
        return None
    m = spec.get("meta", {})
    for k, want in (("id", f"{topic}-{lang}"), ("lang", lang), ("format", "short"), ("pace", "calm"), ("captions", True)):
        if m.get(k) != want:
            R.err(where, f"meta.{k} is {m.get(k)!r}, expected {want!r}")
    if m.get("end_card"):
        R.warn(where, "meta.end_card is set (off by default)")
    sc = spec.get("scenes", [])
    if not 5 <= len(sc) <= 7:
        R.warn(where, f"{len(sc)} scenes (aim for 5–7)")
    if script is not None and len(script) != len(sc):
        R.err(where, f"{len(sc)} scenes but script.md has {len(script)}")
    total, lo_hi = 0, WORDS[lang]
    for i, s in enumerate(sc):
        n = i + 1
        nar, cap = s.get("narration") or "", s.get("caption") or s.get("narration") or ""
        nw = len(nar.split())
        total += nw
        if re.search(r"\d", nar):
            R.err(where, f"scene {n}: narration has digits — write numbers as words: {nar[:60]}")
        if nw > lo_hi[2]:
            R.warn(where, f"scene {n}: {nw} words (limit about {lo_hi[2] - 2})")
        kws = kw_list(s.get("keyword"))
        if not kws:
            R.err(where, f"scene {n}: no keyword")
        for k in kws:
            if not kw_in(cap, k):
                R.err(where, f"scene {n}: keyword {k!r} is not a whole word/phrase of the caption — it will not light up")
        if script is not None and i < len(script):
            ss = script[i]
            for f in ("narration", "caption"):
                want = ss.get(f"{lang}_{f}")
                have = s.get(f) or (s.get("narration") if f == "caption" else "")
                if want is None:
                    R.err("script.md", f"scene {n}: no {lang.upper()} {f}")
                elif norm_ws(want) != norm_ws(have):
                    R.err(where, f"scene {n}: {f} differs from script.md")
            want_k = ss.get(f"{lang}_keyword")
            if want_k is not None and kw_list(want_k) != kws:
                R.err(where, f"scene {n}: keyword {kws} differs from script.md {kw_list(want_k)}")
    if not lo_hi[0] <= total <= lo_hi[1]:
        R.warn(where, f"narration is {total} words (aim for {lo_hi[0]}–{lo_hi[1]})")
    if lang != "hi":
        bad = []
        def walk(o, path):
            if isinstance(o, str):
                if DEVANAGARI.search(o):
                    bad.append(path)
            elif isinstance(o, list):
                for k, v in enumerate(o):
                    walk(v, f"{path}[{k}]")
            elif isinstance(o, dict):
                for k, v in o.items():
                    walk(v, f"{path}.{k}".lstrip("."))
        walk(spec, "")
        if bad:
            R.err(where, f"Hindi text left in: {', '.join(bad[:8])}")
    return spec


def check_engine(folder, lang, stills, R):
    where = f"{lang} engine"
    cmd = [sys.executable, os.path.join(HERE, "render.py"), os.path.join(folder, lang), "--check"] + ([] if stills else ["--no-stills"])
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    rp = os.path.join(folder, lang, "_check", "report.json")
    if res.returncode != 0 or not os.path.exists(rp):
        return R.err(where, "render.py --check failed: " + (res.stderr or res.stdout).strip()[-400:])
    rep = json.load(open(rp, encoding="utf-8"))
    for w in rep.get("warnings", []):
        R.err(where, w)
    for c in rep.get("checks", []):
        R.warn(where, c)
    L = rep.get("length_s") or 0
    if not 40 <= L <= 60:
        R.warn(where, f"estimated length {L} s (aim for 45–58 s; the real voice decides)")


def check_voice(folder, lang, spec, R):
    where = f"{lang}/voice_script.txt"
    t = read(os.path.join(folder, lang, "voice_script.txt"))
    if t is None:
        return R.err(where, "missing")
    if "<break" in t:
        R.err(where, "<break> tags are not supported by Eleven v3/v4 — use [pause] or …")
    blocks = [b.strip() for b in re.split(r"\n\s*\n", t.strip()) if b.strip()]
    sc = spec.get("scenes", []) if spec else []
    if len(blocks) != len(sc):
        R.err(where, f"{len(blocks)} paragraphs but {len(sc)} scenes — one paragraph per scene, blank line between")
    reactions = 0
    for i, (b, s) in enumerate(zip(blocks, sc)):
        n = i + 1
        tags = [x.strip().lower() for x in re.findall(r"\[([^\]]*)\]", b)]
        spoken = re.sub(r"\[[^\]]*\]", " ", b)
        a, w = words(spoken), words(s.get("narration"))
        if a != w:
            k = next((j for j, (x, y) in enumerate(zip(a, w)) if x != y), min(len(a), len(w)))
            R.err(where, f"scene {n}: words differ from the narration at word {k + 1}: "
                         f"voice {' '.join(a[k:k + 4])!r} vs narration {' '.join(w[k:k + 4])!r}")
        if len([x for x in tags if x not in ("pause", "long pause")]) > 2:
            R.warn(where, f"scene {n}: more than 2 delivery tags")
        if not tags:
            R.warn(where, f"scene {n}: no audio tag")
        for x in tags:
            if x in BAD_TAGS:
                R.err(where, f"scene {n}: tag [{x}] is not for this narrator")
            if x in ("sighs", "exhales", "gasps", "exhales sharply", "inhales deeply"):
                reactions += 1
        if re.search(r"\(\s*[a-z ]+\s*\)", spoken):
            R.warn(where, f"scene {n}: words in round brackets will be read aloud — tags need square brackets")
        if re.search(r"\d", spoken):
            R.warn(where, f"scene {n}: digits — write numbers as words")
    if reactions > 1:
        R.warn(where, f"{reactions} reaction tags (at most one per video)")


def check_kit(folder, lang, R):
    where = f"{lang}/youtube.txt"
    t = read(os.path.join(folder, lang, "youtube.txt"))
    if t is None:
        return R.err(where, "missing")
    kit = parse_kit(t)
    for h in KIT_HEADERS:
        if not kit.get(h):
            R.err(where, f"no {h}: section")
    title = kit.get("TITLE", "")
    if len(title) > 100:
        R.err(where, f"title is {len(title)} characters (YouTube maximum 100)")
    elif len(title) > 45:
        R.warn(where, f"title is {len(title)} characters (aim for ≤ 45)")
    opts = [l for l in kit.get("TITLE OPTIONS", "").splitlines() if re.match(r"^\s*\d+[.)]", l)]
    if len(opts) != 3:
        R.warn(where, f"{len(opts)} title options (expected 3)")
    d = kit.get("DESCRIPTION", "")
    if len(d) > 5000:
        R.err(where, f"description is {len(d)} characters (YouTube maximum 5000)")
    if not re.search(r"^Sources:", d, re.M):
        R.err(where, "description has no 'Sources:' line")
    if "#shorts" not in d.lower():
        R.warn(where, "description has no #shorts")
    tags = [x.strip() for x in kit.get("TAGS", "").replace("\n", ",").split(",") if x.strip()]
    tl = sum(len(x) + (2 if " " in x else 0) for x in tags) + max(0, len(tags) - 1)
    if tl > 500:
        R.err(where, f"tags are {tl} characters (YouTube maximum 500)")
    if not 10 <= len(tags) <= 20:
        R.warn(where, f"{len(tags)} tags (aim for 12–15)")
    if lang == "en" and DEVANAGARI.search(title + d + kit.get("PINNED COMMENT", "")):
        R.err(where, "Devanagari in the English kit")
    if lang == "hi" and not DEVANAGARI.search(title):
        R.warn(where, "Hindi title has no Devanagari")


COMIC_KINDS = {"map_desk": ("wide", ["year", "sub", "desk"]), "hand_slip": ("narrow", ["place", "date"]), "map_patch": ("wide", ["year", "sub", "label"]),
               "quay_ship": ("narrow", ["quay"]), "choice": ("wide", []), "sign_stamp": ("narrow", ["header", "year", "doc", "stamp"]), "map_pin_title": ("wide", []), "stage": ("any", [])}
STAGE_ITEMS = {"puppet", "crowd", "prop", "desk", "throne", "crown", "tag", "label", "slipcard", "patch", "flag", "ship", "pin", "stamp", "title"}
STAGE_BG = {"map", "dark", "quay", "hall", "color"}
COMIC_LAYERS = {"wind", "clock", "pluck", "drone", "arp", "tabla", "timp", "melody", "silence"}


# Map views of the portrait page (tools/comic/index.html: MAPS, setFocus, areas). Keep in step with the page if a map is added.
COMIC_MAPS = {"goa": {"b": (15.95, 14.75, 73.1, 75.3), "center": (15.4, 74.0), "areas": {}},
              "india": {"b": (34, 6, 55, 109), "center": (21.2, 72.8),
                        "areas": {"surat": (21.2, 72.8), "bengal": (24.0, 87.8), "madras": (13.0, 80.1), "bombay": (19.0, 73.0)}}}
PORTRAIT_ASPECT = 1080 / 1920


def comic_view(mp, focus):
    """(lat_top, lat_bottom, lon_left, lon_right) the portrait page shows for this map and params.focus."""
    import math
    lat0, lat1, lon0, lon1 = COMIC_MAPS[mp]["b"]
    if focus and all(k in focus for k in ("lat", "lon", "span")):
        ls, lc, cx = float(focus["span"]), float(focus["lat"]), float(focus["lon"])
        return lc + ls / 2, lc - ls / 2, cx - ls * PORTRAIT_ASPECT / math.cos(math.radians(lc)) / 2, cx + ls * PORTRAIT_ASPECT / math.cos(math.radians(lc)) / 2
    lc, ls, cx = (lat0 + lat1) / 2, lat0 - lat1, (lon0 + lon1) / 2
    lo = ls * PORTRAIT_ASPECT / math.cos(math.radians(lc))
    return lat0, lat1, cx - lo / 2, cx + lo / 2


def check_comic_view(cs, s, n, where, R):
    """Is what a map panel is about actually on screen, and not where the incoming patch will cover it?"""
    mp = cs.get("map") or "goa"
    if mp not in COMIC_MAPS or s.get("panel") not in ("map_patch", "map_pin_title", "map_desk"):
        return
    p = s.get("params") or {}
    if s["panel"] == "map_desk" and p.get("bg") == "hall":
        return
    focus = p.get("focus")
    if mp == "india" and focus and float(focus.get("span", 99)) < 12:
        R.warn(where, f"panel {n}: focus span {focus.get('span')} < 12 on the india map: the outline looks crude that close")
    t, b, l, r = comic_view(mp, focus)
    def at(lat, lon):
        return (lon - l) / (r - l), (t - lat) / (t - b)
    if s["panel"] == "map_patch":
        area = p.get("area")
        if area and area not in COMIC_MAPS[mp]["areas"]:
            R.err(where, f"panel {n}: area {area!r} is not a named area of the {mp} map ({', '.join(COMIC_MAPS[mp]['areas']) or 'none'})"); return
        x, y = at(*(COMIC_MAPS[mp]["areas"].get(area) or COMIC_MAPS[mp]["center"]))
        if not (0 <= x <= 1 and 0 <= y <= 1):
            R.err(where, f"panel {n}: the area {area or mp!r} is outside the picture (x {x:.2f}, y {y:.2f} of the frame): set params.focus on it")
        elif x > 0.45 or not (0.15 <= y <= 0.7):
            R.warn(where, f"panel {n}: the area {area or mp!r} sits at x {x:.2f}, y {y:.2f} of the frame; the big patch slides in from the right to x 0.54 "
                          f"and captions sit below 0.7: move params.focus so the area is left of 0.45 (e.g. focus.lon a few degrees east)")
    if s["panel"] == "map_pin_title" and p.get("pinAt"):
        x, y = at(*p["pinAt"])
        if not (0.05 <= x <= 0.95 and 0.1 <= y <= 0.85):
            R.err(where, f"panel {n}: pinAt {p['pinAt']} is outside the picture (x {x:.2f}, y {y:.2f}): set params.focus or fix pinAt")


def check_comic_preview(folder, R):
    """Phase 1 look at the comic plan: stills with estimated timing (tools/comic_finish.py --preview)."""
    r = subprocess.run([sys.executable, os.path.join(HERE, "comic_finish.py"), folder, "--preview"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    outp = (r.stdout + r.stderr).strip()
    if r.returncode == 3:
        R.warn("comic preview", "skipped, the renderer is not installed here: " + outp.splitlines()[-1].split("SKIPPED: ", 1)[-1])
        return []
    if r.returncode != 0:
        R.err("comic preview", "the comic page could not draw this plan:\n         " + "\n         ".join(outp.splitlines()[-6:]))
        return []
    for line in outp.splitlines():
        if "stand-in:" in line: R.warn("comic preview", line.strip())
    return [os.path.join(folder, "comic", "_check", f"{lang}-preview", "contact_sheet.jpg") for lang in LANGS]


def check_comic(folder, nscenes, R):
    p = os.path.join(folder, "comic", "spec.json")
    if not os.path.exists(p):
        return
    where = "comic/spec.json"
    try:
        cs = json.load(open(p, encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        return R.err(where, f"invalid JSON (line {e.lineno}): {e.msg}")
    rigs = json.load(open(os.path.join(HERE, "comic", "rigs.json"), encoding="utf-8"))
    sc = cs.get("scenes", [])
    if len(sc) != nscenes:
        R.err(where, f"{len(sc)} panels but {nscenes} script scenes")
    used = {"A": set(), "B": set()}
    def walk_text(o, path):
        if isinstance(o, dict) and ("en" in o or "hi" in o) and not isinstance(o.get("en", o.get("hi")), dict):
            for l in ("en", "hi"):
                if not o.get(l): R.err(where, f"{path}: missing {l} text")
            if DEVANAGARI.search(o.get("en", "")): R.err(where, f"{path}: Devanagari in the English text")
        elif isinstance(o, dict):
            for k, v in o.items():
                if k == "en" and isinstance(v, dict) and any(DEVANAGARI.search(str(x)) for x in v.values()): R.err(where, f"{path}.en: Devanagari in the English text")
                walk_text(v, f"{path}.{k}")
    walk_text(cs.get("text", {}), "text"); walk_text(cs.get("title", {}), "title")
    lib = {}
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "library", "catalog.json"), encoding="utf-8") as fh: lib = (json.load(fh).get("puppets") or {})
    except Exception: pass
    for nk, ni in (cs.get("new_puppets") or {}).items():
        if nk in lib and nk in rigs and not str(where).endswith("library"):
            R.warn(where, f"new_puppets {nk!r} is already in the library (assets/library/CATALOG.md): reuse it instead of declaring it again")
        elif nk not in rigs:
            missing = [f for f in ("who", "era", "region", "side", "look") if not (ni or {}).get(f)]
            if missing: R.warn(where, f"new_puppets {nk!r}: add {', '.join(missing)} so the library can catalogue it for later Shorts")
    for i, s in enumerate(sc):
        n = i + 1; kind = COMIC_KINDS.get(s.get("panel"))
        if not kind:
            R.err(where, f"panel {n}: unknown panel kind {s.get('panel')!r} (allowed: {', '.join(COMIC_KINDS)})"); continue
        slot = s.get("slot", "")
        if not re.fullmatch(r"[AB]\d", slot) or (kind[0] != "any" and (slot[0] == "A") != (kind[0] == "wide")):
            R.err(where, f"panel {n}: slot {slot!r} does not fit a {kind[0]} panel (wide = A0.., narrow = B0..)")
        elif slot in used[slot[0]]:
            R.err(where, f"panel {n}: slot {slot} is used twice")
        else:
            used[slot[0]].add(slot)
        for k, v in (s.get("params") or {}).items():
            if isinstance(v, str) and k in ("puppet", "general", "wife", "girl") and v not in rigs:
                if v in (cs.get("new_puppets") or {}) and (cs["new_puppets"][v] or {}).get("prompt"):
                    R.warn(where, f"panel {n}: puppet {v!r} is new: the owner must make its sheet before the finishing run")
                else:
                    R.err(where, f"panel {n}: puppet {v!r} is neither in tools/comic/rigs.json nor declared (with a prompt) in new_puppets")
        if s.get("panel") == "stage":
            bg = (s.get("params") or {}).get("bg") or {}
            if bg and bg.get("type") not in STAGE_BG: R.err(where, f"panel {n}: stage background {bg.get('type')!r} unknown (allowed: {', '.join(sorted(STAGE_BG))})")
            for j, it in enumerate((s.get("params") or {}).get("items", []), 1):
                if it.get("type") not in STAGE_ITEMS: R.err(where, f"panel {n} item {j}: unknown type {it.get('type')!r} (allowed: {', '.join(sorted(STAGE_ITEMS))})")
                for k2 in ([it.get("key")] if it.get("type") in ("puppet", "prop") else it.get("keys", [])):
                    if k2 and k2 not in rigs and k2 not in (cs.get("new_puppets") or {}): R.err(where, f"panel {n} item {j}: puppet {k2!r} is not in rigs.json or new_puppets")
        for key in kind[1]:
            if key not in (s.get("text") or {}): R.err(where, f"panel {n} ({s['panel']}): missing text '{key}'")
        walk_text(s.get("text", {}), f"panel {n}")
        check_comic_view(cs, s, n, where, R)
    for L in (cs.get("music") or {}).get("layers", []):
        if L.get("k") not in COMIC_LAYERS: R.err(where, f"music layer {L.get('k')!r} unknown (allowed: {', '.join(sorted(COMIC_LAYERS))})")
        else:
            need = ["scene"] if L["k"] in ("silence", "pluck") else ["scenes"]
            if L["k"] == "silence": need += ["from", "to"]
            if L["k"] == "pluck": need += ["at", "note"]
            if L["k"] in ("drone",): need += ["notes"]
            if L["k"] == "arp": need += ["chords"]
            if L["k"] == "melody": need += ["phrase"]
            for f in need:
                if f not in L: R.err(where, f"music layer {L['k']!r} needs {f!r} (the finishing run's mixer stops without it)")
            if "scenes" in need and isinstance(L.get("scenes"), list) and (len(L["scenes"]) != 2 or max(L["scenes"]) >= len(sc)):
                R.err(where, f"music layer {L['k']!r}: scenes must be [first, last] scene index (0-based, below {len(sc)})")
    if not (cs.get("music") or {}).get("bpm"): R.err(where, "music.bpm missing")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="Check a bilingual production pack")
    ap.add_argument("folder", help="videos/<Topic_ID>")
    ap.add_argument("--scenes-only", action="store_true", help="skip voice scripts and YouTube kits (Stage 3)")
    ap.add_argument("--no-engine", action="store_true", help="skip render.py --check")
    ap.add_argument("--no-stills", action="store_true", help="engine check without scene stills")
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    topic = os.path.basename(folder.rstrip("\\/"))
    R = Report()
    check_research(folder, R)
    st = read(os.path.join(folder, "script.md"))
    script = parse_script(st) if st is not None else None
    if st is None:
        R.err("script.md", "missing")
    elif not script:
        R.err("script.md", "no '## SCENES' with '### 1' … blocks")
    specs = {lang: check_spec(folder, topic, lang, script, R) for lang in LANGS}
    if specs["hi"] and specs["en"]:
        d = diff(strip_text(specs["hi"]), strip_text(specs["en"]))
        if d:
            R.err("hi vs en", f"visuals differ ({len(d)}): {', '.join(d[:10])}{' …' if len(d) > 10 else ''}")
    if script:
        check_comic(folder, len(script), R)
    comic_look = []
    if not a.no_engine and not a.no_stills and os.path.exists(os.path.join(folder, "comic", "spec.json")):
        comic_look = check_comic_preview(folder, R)
    if not a.no_engine:
        for lang in LANGS:
            if specs[lang]:
                check_engine(folder, lang, not a.no_stills, R)
    if not a.scenes_only:
        for lang in LANGS:
            check_voice(folder, lang, specs[lang], R)
            check_kit(folder, lang, R)
    for line in R.errors + R.warns:
        print(line)
    if not a.no_engine and not a.no_stills:
        print(f"LOOK   {os.path.join(folder, 'hi', '_check', 'contact_sheet.jpg')}")
        print(f"LOOK   {os.path.join(folder, 'en', '_check', 'contact_sheet.jpg')}")
    for p in comic_look:
        print(f"LOOK   {p}   (comic plan, estimated timing)")
    print(f"RESULT: {'PASS' if not R.errors else 'FAIL'} ({len(R.errors)} errors, {len(R.warns)} warnings)")
    sys.exit(1 if R.errors else 0)


if __name__ == "__main__":
    main()
