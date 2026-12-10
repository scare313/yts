"""Key and cut the Gemini part sheets (src/sheet-*.png) into parts/. Own version for this film.
Masks Gemini's corner sparkle and repaints the cap badges as plain brass buttons before keying."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

# usage: python extract.py [PUPPET_DIR]   (default: <repo>/assets/puppets; reads sheets.json + the sheet PNGs, writes parts/)
HERE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets', 'puppets')
CFG = json.load(open(os.path.join(HERE, 'sheets.json'), encoding='utf-8'))
SRC, OUT = HERE, os.path.join(HERE, 'parts')
os.makedirs(OUT, exist_ok=True)
SHEETS = {k: v['file'] for k, v in CFG.items() if not k.startswith('_')}
GROW = {k: v.get('grow', 6) for k, v in CFG.items() if not k.startswith('_')}
BADGE = {k: tuple(v['badge']) for k, v in CFG.items() if not k.startswith('_') and 'badge' in v}
MIN_AREA = 2500
GREEN = (0, 177, 64)

def clean(img, name):
    d = ImageDraw.Draw(img)
    w, h = img.size
    d.rectangle([w - 190, h - 190, w, h], fill=GREEN)          # Gemini sparkle
    if name in BADGE:                                          # plain brass button instead of a crowned badge
        x, y = BADGE[name]
        d.ellipse([x - 56, y - 46, x + 56, y + 46], fill=(160, 120, 40))
        d.ellipse([x - 48, y - 38, x + 48, y + 38], fill=(214, 172, 74))
        d.ellipse([x - 22, y - 26, x + 6, y - 8], fill=(240, 214, 130))
    return img

def key(img):
    a = np.asarray(img).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    d = g - np.maximum(r, b)
    t = np.clip((d - 28.0) / 42.0, 0, 1)
    alpha = 1 - t * t * (3 - 2 * t)
    spill = np.clip((d - 4) / 40.0, 0, 1)
    g2 = g - spill * np.maximum(d - 4, 0)
    return np.dstack([r, g2, b, alpha * 255]).clip(0, 255).astype(np.uint8), alpha

def paper_edge(crop, px=6):
    a = crop[..., 3].astype(np.float32) / 255
    core = a > 0.5
    rim = ndi.binary_closing(ndi.binary_dilation(core, iterations=px), iterations=4)
    rimf = ndi.gaussian_filter(rim.astype(np.float32), 0.9)
    h, w = a.shape
    n = ndi.gaussian_filter(np.random.default_rng(h * 7 + w).standard_normal((h, w)), 1.2) * 10
    card = np.dstack([241 + n, 233 + n, 214 + n * 0.9]).clip(0, 255)
    rgb = crop[..., :3].astype(np.float32)
    edge = np.clip(ndi.gaussian_filter(core.astype(np.float32), 1.5) - a, 0, 1)[..., None]
    o = (rgb * a[..., None] + card * (1 - a[..., None])) * (1 - 0.25 * edge)
    return np.dstack([o, np.maximum(a, rimf) * 255]).clip(0, 255).astype(np.uint8)

def main():
    index = {}
    for name, fn in SHEETS.items():
        img = clean(Image.open(os.path.join(SRC, fn)).convert('RGB'), name)
        rgba, alpha = key(img)
        solid = ndi.binary_opening(alpha > 0.5, iterations=1)
        lab, n = ndi.label(ndi.binary_dilation(solid, iterations=GROW[name]))
        dbg = Image.fromarray(rgba).convert('RGB')
        dr = ImageDraw.Draw(dbg)
        parts = []
        for i, sl in enumerate(ndi.find_objects(lab)):
            ys, xs = sl
            if int((lab[sl] == i + 1).sum()) < MIN_AREA:
                continue
            pad = 14
            y0, y1 = max(ys.start - pad, 0), min(ys.stop + pad, img.height)
            x0, x1 = max(xs.start - pad, 0), min(xs.stop + pad, img.width)
            m = lab[y0:y1, x0:x1] == i + 1
            crop = rgba[y0:y1, x0:x1].copy()
            crop[..., 3] = (crop[..., 3] * m).astype(np.uint8)
            k = len(parts)
            Image.fromarray(paper_edge(crop)).save(os.path.join(OUT, f'{name}_{k}.png'))
            parts.append({'id': k, 'x': x0, 'y': y0, 'w': x1 - x0, 'h': y1 - y0})
            dr.rectangle([x0, y0, x1, y1], outline=(255, 0, 255), width=3)
            dr.text((x0 + 6, y0 + 4), str(k), fill=(255, 0, 255))
        dbg.resize((img.width // 2, img.height // 2)).save(os.path.join(OUT, f'{name}_debug.jpg'), quality=88)
        index[name] = {'scale': 1, 'w': img.width, 'h': img.height, 'parts': parts}
        print(name, len(parts), 'parts')
    json.dump(index, open(os.path.join(OUT, 'index.json'), 'w'), indent=1)

main()
