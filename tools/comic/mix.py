"""Voice + foley + score for a Comic History film. All sounds are synthesised here (numpy); the voice is the owner's recording.
usage: python mix.py BUILD_DIR    (needs BUILD_DIR/spec.json, timing.json, narration.wav (48 kHz mono), out/events.json; writes out/mix.wav)
The score comes from spec.music: bpm and a list of layers (wind, clock, pluck, drone, arp, tabla, timp, melody, silence) placed by scene."""
import json, os, sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
D = os.path.abspath(sys.argv[1]); SR = 48000
spec = json.load(open(os.path.join(D, 'spec.json'), encoding='utf-8')); timing = json.load(open(os.path.join(D, 'timing.json'), encoding='utf-8'))
evj = json.load(open(os.path.join(D, 'out', 'events.json'), encoding='utf-8')); ev = evj['ev']; DUR = float(evj['dur']); N = int(DUR * SR)
SC = [s['start'] for s in timing['scenes']]; END = lambda i: SC[i + 1] if i + 1 < len(SC) else DUR
rng = np.random.default_rng(3)
def T(d): return np.arange(int(d * SR)) / SR
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)
def env(d, tau): return np.exp(-T(d) / tau)
def noise(d): return rng.standard_normal(int(d * SR))
buf = {k: np.zeros(N) for k in ('fx', 'mus', 'voc')}
def put(k, x, t, g=1.0):
    i = int(t * SR)
    if i >= N or i < 0: return
    x = x[:N - i] * g; buf[k][i:i + len(x)] += x
NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def hz(n):
    k = NOTE[n[0]]; i = 1
    while i < len(n) and n[i] in '#b': k += 1 if n[i] == '#' else -1; i += 1
    return 440.0 * 2 ** ((k + 12 * (int(n[i:]) + 1) - 69) / 12)
# ---- foley
def slide(): d = .38; return bp(noise(d), 1500, 6500) * np.sin(np.pi * T(d) / d) ** 2 * .5
def land(): d = .22; return lp(noise(d), 900) * env(d, .03) * 1.4 + np.sin(2 * np.pi * 90 * T(d)) * env(d, .05) * .6
def hop(): d = .3; f = 300 + 500 * T(d) / d; return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(d, .09) * .25
def thud(): d = 1.2; return (np.sin(2 * np.pi * 52 * T(d)) * env(d, .35) + lp(noise(d), 300) * env(d, .1)) * .9
def whip(): d = .6; return bp(noise(d), 800, 7000) * np.sin(np.pi * T(d) / d) ** 1.5 * .55
def horn(): d = 1.5; t = T(d); return (np.sin(2 * np.pi * 110 * t) + .5 * np.sin(2 * np.pi * 165 * t) + .3 * np.sin(2 * np.pi * 220 * t)) * np.sin(np.pi * t / d) ** .6 * .3
def pen(): d = 1.7; return hp(noise(d), 3500) * (np.sin(2 * np.pi * 7 * T(d)) > -.2) * .12 * np.sin(np.pi * T(d) / d) ** .5
def stamp(): d = .8; return lp(noise(d), 700) * env(d, .05) * 1.6 + np.sin(2 * np.pi * 70 * T(d)) * env(d, .16) + hp(noise(d), 2000) * env(d, .008) * .4
def pin(): d = .3; t = T(d); return np.sin(2 * np.pi * 1800 * t) * env(d, .04) * .35 + hp(noise(d), 3000) * env(d, .006) * .4
def slap(): d = .6; return lp(noise(d), 1500) * env(d, .04) * 1.6 + np.sin(2 * np.pi * 110 * T(d)) * env(d, .1) * .8
FX = dict(slide=slide, land=land, hop=hop, thud=thud, whip=whip, horn=horn, pen=pen, stamp=stamp, pin=pin, slap=slap)
for e in ev:
    if e['type'] in FX: put('fx', FX[e['type']](), e['t'])
# ---- instruments
def pluck(f, d=1.6):
    n = int(d * SR); p = max(2, int(SR / f)); b = rng.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n): out[i] = b[i % p]; b[i % p] = .5 * (b[i % p] + b[(i + 1) % p]) * .996
    return lp(out, 2800) * np.linspace(1, 0, n) ** 1.3
def bow(f, d, g=1.0):
    t = T(d); x = sum(a * np.sin(2 * np.pi * f * k * t + k) for k, a in [(1, 1), (2, .5), (3, .35), (4, .2), (5, .12)])
    return lp(x, 1800) * np.minimum(1, np.minimum(t / 1.2, np.maximum(0, (d - t)) / 1.6)) * g
def shehnai(f, d, g=1.0):
    t = T(d); v = 1 + .007 * np.sin(2 * np.pi * 5.4 * t); ph = 2 * np.pi * np.cumsum(f * v) / SR
    x = sum(a * np.sin(k * ph) for k, a in [(1, 1), (2, .8), (3, .7), (4, .5), (5, .45), (6, .3), (7, .25)])
    return bp(x, 300, 4200) * np.minimum(1, np.minimum(t / .12, np.maximum(0, (d - t)) / .25)) * g * .35
def dhol(): d = .5; t = T(d); f = 80 + 70 * np.exp(-t / .05); return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(d, .14) * .9
def tabla(): d = .25; t = T(d); return (np.sin(2 * np.pi * 330 * t) * env(d, .05) + lp(noise(d), 2000) * env(d, .01) * .5) * .5
# ---- the score
B = 60.0 / spec['music']['bpm']; silences = []
for L in spec['music']['layers']:
    k = L['k']; g = L.get('g', 1.0)
    if k == 'silence':
        s = SC[L['scene']]; d = END(L['scene']) - s; silences.append((s + L['from'] * d, s + L['to'] * d)); continue
    if k == 'pluck':
        s = SC[L['scene']] + L['at']; put('mus', pluck(hz(L['note']), 2.5), s, g); continue
    a, b = L['scenes']; t0 = SC[a] + L.get('lead', 0) + L.get('from', 0) * (END(b) - SC[a]); t1 = END(b) - (0 if 'until' not in L else (1 - L['until']) * (END(b) - SC[a]))
    if k == 'wind': buf['mus'] += lp(noise(DUR), 700) * .045 * np.minimum(1, T(DUR) / 3) * ((T(DUR) >= SC[a]) & (T(DUR) < END(b)))
    elif k == 'clock':
        for s in np.arange(SC[a] + 1, END(b) - .5, 1.0): put('mus', hp(noise(.03), 2000) * env(.03, .005), s, .5)
    elif k == 'drone':
        for n in L['notes']: put('mus', bow(hz(n), max(1.0, t1 - t0 + 1.5), g), t0)
    elif k == 'arp':
        ch = L['chords']; span = (t1 - t0) / len(ch)
        for i, s in enumerate(np.arange(t0, t1, B)): put('mus', pluck(hz(ch[min(len(ch) - 1, int((s - t0) / span))][i % 4]), 1.2), s, g)
    elif k == 'tabla':
        for s in np.arange(t0, t1, B * L.get('every', 2)): put('mus', tabla(), s, g)
    elif k == 'timp':
        for s in np.arange(t0, t1, B * L.get('every', 2)): put('mus', dhol(), s, g)
    elif k == 'melody':
        for off, n, d in L['phrase']: put('mus', shehnai(hz(n), d), SC[a] + off, g)
# ---- voice and balance
v, sr = sf.read(os.path.join(D, 'narration.wav')); v = v if v.ndim == 1 else v.mean(1); assert sr == SR, 'narration.wav must be 48 kHz'
buf['voc'][:min(N, len(v))] = v[:N]
sm = lp(np.abs(buf['voc']), 4); sm = np.clip(sm / (sm.max() * .15 + 1e-9), 0, 1)
spk = sm > .5; vr = np.sqrt(np.mean(buf['voc'][spk] ** 2)) + 1e-9; mr = np.sqrt(np.mean(buf['mus'][spk] ** 2)) + 1e-9
music = buf['mus'] * (vr * 10 ** (-17 / 20) / mr) * (1 - .45 * sm) * (1 + .9 * (1 - sm)); fx = buf['fx'] * .38 * (1 - .3 * sm)
for a, b in silences: music[int(a * SR):int(b * SR)] *= .05
vo = buf['voc'] / (np.abs(buf['voc']).max() + 1e-9) * .85
mix = np.tanh((vo + music + fx) * 1.1) / np.tanh(1.1)
sf.write(os.path.join(D, 'out', 'mix.wav'), np.stack([mix * .97, mix * .97], 1).astype(np.float32), SR)
print('mix', round(len(mix) / SR, 2), 's, peak', round(float(np.abs(mix).max()), 3))
