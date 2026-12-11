#!/usr/bin/env python3
"""
The Comic asset library: one catalog of every puppet (and map / panel kind) the comic series has, so a new Short reuses what exists.

  python tools/library.py list                       the catalog as a table
  python tools/library.py find --era 1912 --region Delhi --text servant    ranked matches for what a story needs
  python tools/library.py sync                       rebuild "used in" from every pack, add missing entries, rewrite assets/library/CATALOG.md
  python tools/library.py register <key> --topic T-… add / update one puppet from the pack that declared it (Phase 2 does this by itself)

Files:  assets/library/catalog.json   the data (edited by this tool, and by hand for descriptions)
        assets/library/CATALOG.md     the readable version Phase 1 reads (generated: do not edit)
A puppet is an entry keyed like tools/comic/rigs.json (e.g. "viceroy"): who it is, the era and region it fits, the side it
personifies, its look, its sheet, its Gemini prompt, and the packs that used it. Era is a [from, to] year range.
"""
import argparse, glob, json, os, sys, datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
LIBDIR = os.path.join(ROOT, "assets", "library")
CAT = os.path.join(LIBDIR, "catalog.json")
MD = os.path.join(LIBDIR, "CATALOG.md")
RIGS = os.path.join(ROOT, "tools", "comic", "rigs.json")
SHEETS = os.path.join(ROOT, "assets", "puppets", "sheets.json")
PUP = os.path.join(ROOT, "assets", "puppets")


def jload(p, default=None):
    if not os.path.exists(p): return default
    with open(p, encoding="utf-8") as f: return json.load(f)


def jsave(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f: json.dump(o, f, ensure_ascii=False, indent=1)


def load():
    c = jload(CAT, {}) or {}
    c.setdefault("puppets", {}); c.setdefault("maps", {}); c.setdefault("panels", {})
    return c


def pack_specs():
    for p in sorted(glob.glob(os.path.join(ROOT, "videos", "*", "comic", "spec.json"))):
        yield os.path.basename(os.path.dirname(os.path.dirname(p))), jload(p, {})


def keys_in(o, rigs, out):
    if isinstance(o, dict):
        for v in o.values(): keys_in(v, rigs, out)
    elif isinstance(o, list):
        for v in o: keys_in(v, rigs, out)
    elif isinstance(o, str) and o in rigs: out.add(o)


def optimize_sheet(path):
    """Lossless re-save (smaller file, identical pixels). Silent when Pillow is missing."""
    try:
        from PIL import Image
        before = os.path.getsize(path); im = Image.open(path); im.load()
        tmp = path + ".tmp.png"; im.save(tmp, optimize=True)
        if os.path.getsize(tmp) < before * 0.95: os.replace(tmp, path)
        else: os.remove(tmp)
    except Exception:
        pass


def register(key, topic=None, info=None, optimize=True):
    """Add or update the catalog entry of a puppet that has a rig. info = the new_puppets entry of the pack that declared it."""
    rigs = jload(RIGS, {}); cat = load(); sheets = jload(SHEETS, {})
    if key not in rigs: return None
    info = info or {}
    e = cat["puppets"].setdefault(key, {})
    sh = info.get("sheet") or e.get("sheet") or rigs[key].get("sh", key)
    e["sheet"] = sh
    e["file"] = (sheets.get(sh) or {}).get("file", f"sheet-{sh}.png")
    for f in ("who", "side", "region", "look"):
        if info.get(f): e[f] = info[f]
    if info.get("era"): e["era"] = info["era"]
    if info.get("tags"): e["tags"] = sorted(set(e.get("tags", [])) | set(info["tags"]))
    if info.get("prompt"): e["prompt"] = info["prompt"]
    e.setdefault("who", key); e.setdefault("era", [None, None]); e.setdefault("region", ""); e.setdefault("side", ""); e.setdefault("look", "")
    e["props"] = sorted((rigs[key].get("props") or {}).keys())
    e["status"] = "rigged"
    if topic:
        e.setdefault("first_used", topic)
        e.setdefault("added", datetime.date.today().isoformat())
    if optimize:
        p = os.path.join(PUP, e["file"])
        if os.path.exists(p): optimize_sheet(p)
    jsave(CAT, cat)
    return e


def sync(write_md=True):
    rigs = jload(RIGS, {}); cat = load()
    for k in rigs:
        if k.startswith("_"): continue
        if k not in cat["puppets"]: register(k, optimize=False); cat = load()
    used = {k: [] for k in cat["puppets"]}
    for tid, spec in pack_specs():
        if tid.startswith("T-test"): continue
        ks = set(); known = set(cat["puppets"]) | set(rigs)
        keys_in(spec.get("scenes", []), known, ks); ks |= set(spec.get("new_puppets") or {}) & known
        for k in ks:
            if k in used: used[k].append(tid)
    for k, e in cat["puppets"].items():
        e["used_in"] = sorted(set(used.get(k, [])))
        e["status"] = "rigged" if k in rigs else "sheet only"
    jsave(CAT, cat)
    if write_md: write_markdown(cat)
    return cat


def era_txt(e):
    a, b = (e.get("era") or [None, None])[:2]
    return "?" if a is None else (f"{a}–{b}" if b and b != a else str(a))


def write_markdown(cat):
    L = ["# Comic asset library (generated by `python tools/library.py sync`; edit `catalog.json` for descriptions)", "",
         "Phase 1 reads this before declaring any new puppet: **reuse an entry whose era AND region fit the story; declare a new puppet only if nothing honestly fits.**",
         "A puppet personifies a side, never a real person. Era is the range of years the look is right for.", "",
         "## Puppets", "", "| key | who | era | region | side | look | used in |", "|---|---|---|---|---|---|---|"]
    for k, e in sorted(cat["puppets"].items(), key=lambda kv: (kv[1].get("era") or [9999])[0] or 9999):
        L.append(f"| `{k}` | {e.get('who','')} | {era_txt(e)} | {e.get('region','')} | {e.get('side','')} | {e.get('look','')} | {', '.join(e.get('used_in', [])) or '—'} |")
    L += ["", "## Maps", "", "| key | what it shows | note |", "|---|---|---|"]
    for k, m in cat["maps"].items(): L.append(f"| `{k}` | {m.get('what','')} | {m.get('note','')} |")
    L += ["", "## Panel kinds (see prompts/auto/STAGE_3C_COMIC.md for parameters)", "", "| panel | what it is |", "|---|---|"]
    for k, m in cat["panels"].items(): L.append(f"| `{k}` | {m.get('what','')} |")
    gaps = cat.get("wanted", [])
    if gaps:
        L += ["", "## Wanted (asked for by a plan, not built yet)", ""] + [f"- {g}" for g in gaps]
    open(MD, "w", encoding="utf-8").write("\n".join(L) + "\n")


def score(e, era, region, text):
    s = 0.0; a, b = (e.get("era") or [None, None])[:2]
    if era is not None and a is not None:
        if a <= era <= (b or a): s += 5
        else: s += max(0, 3 - min(abs(era - a), abs(era - (b or a))) / 10)
    hay = " ".join(str(e.get(f, "")) for f in ("who", "side", "region", "look")).lower() + " " + " ".join(e.get("tags", []))
    if region and region.lower() in hay: s += 3
    for w in (text or "").lower().split():
        if w in hay: s += 1.5
    return s


def cmd_find(a):
    cat = sync(write_md=False); rows = []
    for k, e in cat["puppets"].items():
        sc = score(e, a.era, a.region, a.text)
        if sc > 0: rows.append((sc, k, e))
    rows.sort(reverse=True)
    if not rows: print("nothing in the library fits: declare a new puppet (with who/era/region/side/look and a Gemini prompt)"); return
    for sc, k, e in rows[:8]:
        print(f"{sc:4.1f}  {k:14} {era_txt(e):10} {e.get('region','')[:22]:22} {e.get('who','')}")


def cmd_list(_):
    cat = sync(write_md=False)
    for k, e in cat["puppets"].items():
        print(f"{k:14} {era_txt(e):10} {e.get('region','')[:22]:22} {e.get('who','')[:60]:60} used in: {', '.join(e.get('used_in', [])) or '-'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list"); sub.add_parser("sync")
    f = sub.add_parser("find"); f.add_argument("--era", type=int); f.add_argument("--region", default=""); f.add_argument("--text", default="")
    r = sub.add_parser("register"); r.add_argument("key"); r.add_argument("--topic")
    a = ap.parse_args()
    if a.cmd == "list": cmd_list(a)
    elif a.cmd == "sync": sync(); print("catalog.json and CATALOG.md updated")
    elif a.cmd == "find": cmd_find(a)
    elif a.cmd == "register":
        info = None
        if a.topic:
            spec = jload(os.path.join(ROOT, "videos", a.topic, "comic", "spec.json"), {})
            info = (spec.get("new_puppets") or {}).get(a.key)
        e = register(a.key, a.topic, info); sync()
        print("registered" if e else f"{a.key} has no rig yet (rig it first)")


if __name__ == "__main__":
    main()
