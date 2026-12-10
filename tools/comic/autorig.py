"""Automatic rig for a Gemini part sheet laid out like the standard prompt (heads on top; torso, hat, two upper arms,
two forearms+hands, two legs, then props: a folded letter and a pen).
usage: python autorig.py SHEET_NAME [PUPPET_KEY]   (reads assets/puppets/parts/, adds/overwrites PUPPET_KEY in tools/comic/rigs.json)
       python autorig.py --check SHEET_NAME HAND_KEY  (compare with a hand-made rig)
Joint pins come from the brass dots when they are found where expected; otherwise from the part's shape.
Exit code 0 = rigged, 1 = layout not recognised (message says why)."""
import json, os, sys, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PUP = os.path.join(ROOT, "assets", "puppets"); PARTS = os.path.join(PUP, "parts")
# expected pins in part-local pixels, measured on the hand-rigged sheets (the standard layout)
UP_A = ((139.3, 74.6), (69.5, 182.6)); UP_B = ((74.1, 73.2), (144.5, 182.9)); FORE = (75, 66.5); LEG_A = (0.665, 82.5); LEG_B = (0.34, 82.5)


def load(sheet):
    ix = json.load(open(os.path.join(PARTS, "index.json")))[sheet]
    pins = json.load(open(os.path.join(PARTS, "pins.json")))
    parts = []
    for p in ix["parts"]:
        q = dict(p); q["pins"] = [(x, y) for x, y, _ in pins[f"{sheet}_{p['id']}"]["pins"]]
        q["area"] = p["w"] * p["h"]; q["cx"] = p["x"] + p["w"] / 2; q["cy"] = p["y"] + p["h"] / 2; parts.append(q)
    return ix, parts


def near(pins, ex, tol=28):
    best = min(pins, key=lambda p: (p[0] - ex[0]) ** 2 + (p[1] - ex[1]) ** 2, default=None)
    return best if best and abs(best[0] - ex[0]) <= tol and abs(best[1] - ex[1]) <= tol else None


def mask_row(sheet, pid, y):
    a = np.asarray(Image.open(os.path.join(PARTS, f"{sheet}_{pid}.png")).convert("RGBA"))[..., 3] > 200
    row = np.nonzero(a[int(min(max(y, 0), a.shape[0] - 1))])[0]
    return (int(row.min()), int(row.max())) if len(row) else (0, a.shape[1] - 1)


def rig(sheet, note):
    ix, parts = load(sheet); W, H = ix["w"], ix["h"]
    heads = sorted([p for p in parts if p["y"] + p["h"] < .45 * H and p["w"] > .15 * W], key=lambda p: p["x"])
    rest = [p for p in parts if p not in heads]
    if len(heads) < 3: raise SystemExit(f"layout not recognised: found {len(heads)} heads on the top row (need 3-4)")
    torso = max((p for p in rest if .3 * W < p["cx"] < .7 * W and .3 * H < p["cy"] < .6 * H), key=lambda p: p["area"], default=None)
    if not torso: raise SystemExit("layout not recognised: no torso in the middle of the sheet")
    rest = [p for p in rest if p is not torso]
    legs = sorted([p for p in rest if p["h"] > 1.6 * p["w"] and p["h"] > .24 * H], key=lambda p: p["x"])
    rest = [p for p in rest if p not in legs]
    fores = sorted([p for p in rest if p["h"] > 1.8 * p["w"]], key=lambda p: p["x"])
    rest = [p for p in rest if p not in fores]
    ups = sorted([p for p in rest if p["w"] < 260 and p["h"] < 300 and .38 * H < p["cy"] < .66 * H and .25 * W < p["cx"] < .75 * W], key=lambda p: p["x"])
    rest = [p for p in rest if p not in ups]
    if len(legs) != 2 or len(fores) != 2 or len(ups) != 2:
        raise SystemExit(f"layout not recognised: {len(ups)} upper arms, {len(fores)} forearms, {len(legs)} legs (need 2 each)")
    hat = max((p for p in rest if p["cx"] < .4 * W), key=lambda p: p["area"], default=None)
    props = sorted([p for p in rest if p is not hat and p["cx"] > .6 * W], key=lambda p: -p["area"])
    # heads: chin pin
    chin = [(p["pins"][-1] if p["pins"] else (p["w"] / 2, p["h"] - 40)) for p in heads]
    chinp = [float(np.median([c[0] for c in chin])), float(np.median([c[1] for c in chin]))]
    # torso joints
    w, h = torso["w"], torso["h"]; pins = torso["pins"]
    neck = min((p for p in pins if abs(p[0] - w / 2) < .15 * w and p[1] < .2 * h), key=lambda p: p[1], default=(w / 2, 65))
    sh = None
    cands = [p for p in pins if .15 * h < p[1] < .45 * h]
    for a in cands:
        for b in cands:
            if a[0] < neck[0] < b[0] and b[0] - a[0] > .5 * w and abs((neck[0] - a[0]) - (b[0] - neck[0])) < .12 * w and abs(a[1] - b[1]) < 14:
                if sh is None or b[0] - a[0] > sh[1][0] - sh[0][0]: sh = (a, b); note.append("shoulders: pins")
    if sh is None:
        yy = .317 * h; xl, xr = mask_row(sheet, torso["id"], yy); wd = xr - xl; sh = ((xl + .11 * wd, yy), (xr - .11 * wd, yy)); note.append("shoulders: from the shape")
    hp = None
    low = sorted([p for p in pins if p[1] > .78 * h], key=lambda p: -p[1])
    for a in low:
        for b in low:
            if a[0] + .25 * w < b[0] and abs(a[1] - b[1]) < 14: hp = (a, b); break
        if hp: break
    if hp is None:
        yy = .868 * h; xl, xr = mask_row(sheet, torso["id"], yy); wd = xr - xl; hp = ((xl + .22 * wd, yy), (xr - .22 * wd, yy)); note.append("hips: from the shape")
    O = [(hp[0][0] + hp[1][0]) / 2, (hp[0][1] + hp[1][1]) / 2]
    # limbs: expected pins, replaced by a detected one when it is where it should be
    def up_pin(part, exp):
        s = near(part["pins"], exp[0], 30) or exp[0]; e = near(part["pins"], exp[1], 30) or exp[1]; return [list(s), list(e)]
    upPin = [up_pin(ups[0], UP_A), up_pin(ups[1], UP_B)]
    forePin = [list(near(f["pins"], FORE, 25) or FORE) for f in fores]
    legPin = [list(near(legs[0]["pins"], (LEG_A[0] * legs[0]["w"], LEG_A[1]), 30) or (LEG_A[0] * legs[0]["w"], LEG_A[1])),
              list(near(legs[1]["pins"], (LEG_B[0] * legs[1]["w"], LEG_B[1]), 30) or (LEG_B[0] * legs[1]["w"], LEG_B[1]))]
    hw = float(np.median([p["w"] for p in heads]))
    R = {"sh": sheet, "heads": [p["id"] for p in heads], "chin": [round(chinp[0], 1), round(chinp[1], 1)], "torso": torso["id"], "O": [round(O[0], 1), round(O[1], 1)],
         "neck": [round(neck[0], 1), round(neck[1], 1)], "shoulder": [[round(sh[0][0], 1), round(sh[0][1], 1)], [round(sh[1][0], 1), round(sh[1][1], 1)]],
         "hips": [[round(hp[0][0], 1), round(hp[0][1], 1)], [round(hp[1][0], 1), round(hp[1][1], 1)]], "upper": [p["id"] for p in ups], "upPin": upPin,
         "fore": [p["id"] for p in fores], "forePin": forePin, "legs": [p["id"] for p in legs], "legPin": legPin, "grip": [[58, 235], [88, 235]]}
    if hat: R["hat"] = {"id": hat["id"], "x": R["chin"][0], "y": round(.235 * R["chin"][1], 1), "s": round(min(.85, .8 * hw / hat["w"] * (1.0 if hat["w"] < 1.15 * hw else 1.0)), 3)}
    if props: R["props"] = {"slip": props[0]["id"], **({"pen": props[1]["id"]} if len(props) > 1 else {})}
    return R


def main():
    a = sys.argv[1:]
    if a and a[0] == "--check":
        note = []; R = rig(a[1], note); H = json.load(open(os.path.join(HERE, "rigs.json")))[a[2]]; worst = 0
        for k in ("chin", "O", "neck"): worst = max(worst, max(abs(x - y) for x, y in zip(R[k], H[k])))
        for k in ("shoulder", "hips", "upPin", "forePin", "legPin"):
            flat = lambda v: [c for e in v for c in (flat(e) if isinstance(e[0], list) else e)]
            worst = max(worst, max(abs(x - y) for x, y in zip(flat(R[k]), flat(H[k]))))
        same = all(R[k] == H[k] for k in ("heads", "torso", "upper", "fore", "legs"))
        print(f"{a[1]} vs hand rig {a[2]}: same part ids = {same}; largest joint difference = {worst:.1f} px; {note}"); return
    sheet = a[0]; key = a[1] if len(a) > 1 else sheet; note = []
    R = rig(sheet, note); p = os.path.join(HERE, "rigs.json"); d = json.load(open(p, encoding="utf-8")); d[key] = R
    json.dump(d, open(p, "w", encoding="utf-8"), indent=1)
    print(f"rigged '{key}' from sheet '{sheet}' ({'; '.join(note) or 'all joints from pins'})")


if __name__ == "__main__":
    main()
