import json, os, colorsys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
import sys
HERE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets', 'puppets')
ix = json.load(open(os.path.join(HERE, 'parts/index.json')))
out = {}
tiles = []
for sh, v in ix.items():
    for p in v['parts']:
        fn = os.path.join(HERE, f"parts/{sh}_{p['id']}.png")
        im = Image.open(fn).convert('RGBA'); a = np.asarray(im).astype(np.float32) / 255
        r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
        mx, mn = a[..., :3].max(-1), a[..., :3].min(-1)
        sat = (mx - mn) / (mx + 1e-6)
        hue = np.zeros_like(mx)
        d = mx - mn + 1e-6
        hue = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
        m = (al > 0.9) & (sat > 0.44) & (hue > 37) & (hue < 50) & (mx > 0.40)
        m = ndi.binary_opening(m, iterations=2)
        lab, n = ndi.label(ndi.binary_closing(m, iterations=3))
        pins = []
        for i in range(1, n + 1):
            ys, xs = np.nonzero(lab == i)
            if len(ys) < 250 or len(ys) > 1600: continue
            h, w = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
            if max(h, w) > 2.0 * min(h, w): continue
            pins.append([round(float(xs.mean()), 1), round(float(ys.mean()), 1), len(ys)])
        out[f"{sh}_{p['id']}"] = {'w': im.width, 'h': im.height, 'pins': pins}
        d2 = Image.new('RGB', im.size, (30, 80, 70)); d2.paste(im, mask=im.split()[3]); dr = ImageDraw.Draw(d2)
        for x, y, _ in pins: dr.ellipse([x - 9, y - 9, x + 9, y + 9], outline=(255, 0, 255), width=3)
        dr.text((4, 4), f"{sh}_{p['id']}", fill=(255, 255, 0))
        tiles.append(d2)
json.dump(out, open(os.path.join(HERE, 'parts/pins.json'), 'w'), indent=0)
for k, v in out.items(): print(k, v['w'], v['h'], [(x, y) for x, y, _ in v['pins']])
