#!/usr/bin/env python3
"""
History Video Studio — exact scene and caption timing for a voice you recorded yourself (e.g. ElevenLabs website).

  python tools/align.py videos/<Topic_ID>/hi          → writes timing.json next to spec.json
  python tools/align.py videos/<Topic_ID>/hi --force  → write it even when some scene changes are uncertain

Reads audio.mp3 (or audio.wav / narration.* / voice.*), spec.json and, if present, voice_script.txt.
Finds the pauses in the recording, matches them to the scene changes and sentence ends in the script, and writes
timing.json — the same file tts.py writes, so the engine and render.py use it automatically.

When the pauses don't fit the script (a missing scene, words changed in ElevenLabs, a long stumble), it prints
which scene changes it is unsure of and writes nothing (exit code 2), so you never render a drifting video.

Decoding: .wav needs nothing; other formats use ffmpeg if installed, otherwise your Chrome/Edge (via playwright).
"""
import argparse, array, base64, json, math, os, re, shutil, subprocess, sys, wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tts  # noqa: E402  (load_spec, split_sentences, write_outputs)

RATE = 16000          # analysis sample rate
HOP = 0.01            # envelope step, seconds
MIN_GAP = 0.12        # shortest silence that can separate two sentences, seconds


# ------------------------------------------------------------------ audio
def find_audio(folder):
    names = sorted(os.listdir(folder))
    for pat in (r"audio\.(mp3|wav|m4a|ogg|aac)$", r"(narration|voice)\.(mp3|wav|m4a|ogg|aac)$"):
        for n in names:
            if re.match(pat, n, re.I):
                return os.path.join(folder, n)
    return None


def decode_wav(path):
    with wave.open(path, "rb") as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        if sw != 2:
            return None
        raw = array.array("h", w.readframes(n))
    if sys.byteorder == "big":
        raw.byteswap()
    mono = raw[::ch] if ch > 1 else raw
    return [x / 32768.0 for x in mono], sr


def decode_ffmpeg(path):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = array.array("h", out)
    if sys.byteorder == "big":
        a.byteswap()
    return [x / 32768.0 for x in a], RATE


DECODE_JS = """async ([b64, rate]) => {
  const bin = atob(b64), buf = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
  const ctx = new OfflineAudioContext(1, 1, rate), au = await ctx.decodeAudioData(buf.buffer);
  const n = au.length, out = new Int16Array(n);
  for (let c = 0; c < au.numberOfChannels; c++) { const d = au.getChannelData(c); for (let i = 0; i < n; i++) out[i] += Math.round(Math.max(-1, Math.min(1, d[i])) * 32767 / au.numberOfChannels); }
  let s = ''; const u8 = new Uint8Array(out.buffer); for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
  return btoa(s);
}"""


def decode_browser(path):
    import asyncio
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        sys.exit("ERROR: to read this file, install ffmpeg (winget install Gyan.FFmpeg) or playwright (pip install playwright).")

    async def run():
        async with async_playwright() as p:
            br = None
            for ch in ("chrome", "msedge", "chromium"):
                try:
                    br = await p.chromium.launch(headless=True, **({} if ch == "chromium" else {"channel": ch}))
                    break
                except Exception:
                    continue
            if br is None:
                sys.exit("ERROR: could not start Chrome/Edge to decode the audio — install ffmpeg instead.")
            page = await br.new_page()
            b64 = base64.b64encode(open(path, "rb").read()).decode()
            res = await page.evaluate(DECODE_JS, [b64, RATE])
            await br.close()
            return res
    a = array.array("h", base64.b64decode(asyncio.run(run())))
    if sys.byteorder == "big":
        a.byteswap()
    return [x / 32768.0 for x in a], RATE


def decode(path):
    if path.lower().endswith(".wav"):
        r = decode_wav(path)
        if r:
            return r
    if shutil.which("ffmpeg"):
        return decode_ffmpeg(path)
    return decode_browser(path)


# ------------------------------------------------------------------ pauses
def envelope_db(samples, sr):
    hop = max(1, int(sr * HOP))
    out = []
    for i in range(0, len(samples) - hop + 1, hop):
        seg = samples[i:i + hop]
        e = sum(x * x for x in seg) / hop
        out.append(10 * math.log10(e + 1e-12))
    return out


def find_gaps(db):
    """Silent stretches between speech: [(start_s, end_s)], plus first speech onset and last offset."""
    s = sorted(db)
    floor, loud = s[int(len(s) * 0.10)], s[int(len(s) * 0.95)]
    thr = max(floor + 0.35 * (loud - floor), loud - 38)
    silent = [x < thr for x in db]
    # bridge 1-frame blips so a click inside a pause does not split it
    for i in range(1, len(silent) - 1):
        if not silent[i] and silent[i - 1] and silent[i + 1]:
            silent[i] = True
    speech = [i for i, q in enumerate(silent) if not q]
    if not speech:
        sys.exit("ERROR: the recording seems to be silent.")
    onset, offset = speech[0] * HOP, (speech[-1] + 1) * HOP
    gaps, i = [], speech[0]
    while i <= speech[-1]:
        if silent[i]:
            j = i
            while j <= speech[-1] and silent[j]:
                j += 1
            if (j - i) * HOP >= MIN_GAP:
                gaps.append((i * HOP, j * HOP))
            i = j
        else:
            i += 1
    return gaps, onset, offset


# ------------------------------------------------------------------ expected pauses from the text
TAG_PAUSE = {"pause": 0.5, "pauses": 0.5, "short pause": 0.3, "long pause": 1.1}
SKIP_EVENT = {"scene": 40.0, "caption": 3.0, "tag": 2.5, "sentence": 1.0, "dash": 0.5, "comma": 0.3}
SCENE_GAP = 0.55


def is_word(tok):
    return any(c.isalnum() for c in tok)


def punct_pause(tok):
    t = tok.rstrip("\"'”’)")
    if t.endswith(("…", "...")):
        return 0.3, "sentence"
    if t.endswith(("।", ".", "?", "!")):
        return 0.35, "sentence"
    if t.endswith(("—", ":", ";")):
        return 0.18, "dash"
    if t.endswith(","):
        return 0.1, "comma"
    return 0.0, None


def build_events(folder, scenes, lang):
    """Every place the voice may pause, in order: {chars before it, estimated pause, kind, scene, caption}."""
    narr = [(s.get("narration") or s.get("caption") or "").strip() for s in scenes]
    vs = os.path.join(folder, "voice_script.txt")
    blocks, src_name = None, "narration"
    if os.path.exists(vs):
        b = [x.strip() for x in re.split(r"\n\s*\n", open(vs, encoding="utf-8-sig").read().strip()) if x.strip()]
        same = len(b) == len(scenes) and all(
            sum(is_word(t) for t in re.sub(r"\[[^\]]*\]", " ", bb).split()) == sum(is_word(t) for t in nn.split())
            for bb, nn in zip(b, narr))
        if same:
            blocks, src_name = b, "voice_script.txt"
    events, chars = [], 0
    for k, n in enumerate(narr):
        cuts, acc = set(), 0
        for snt in tts.split_sentences(n, lang)[:-1]:
            acc += sum(is_word(t) for t in snt.split())
            cuts.add(acc)                      # caption sentence ends after this many words
        words, after = [], []                  # word, extra pause from tags after it
        for it in re.findall(r"\[[^\]]*\]|[^\s\[]+", blocks[k] if blocks else n):
            if it.startswith("["):
                if words:
                    after[-1] += TAG_PAUSE.get(it[1:-1].strip().lower(), 0.0)
            elif is_word(it):
                words.append(it)
                after.append(0.0)
            elif words:                        # a standalone dash or ellipsis belongs to the word before
                words[-1] += it
        for w, (tok, tag) in enumerate(zip(words, after)):
            chars += len(tok) + 1
            p, kind = punct_pause(tok)
            last = w == len(words) - 1
            if last:
                if k < len(narr) - 1:
                    events.append({"chars": chars, "pause": p + tag + SCENE_GAP, "kind": "scene", "scene": k})
                continue
            cap = (w + 1) in cuts
            if tag:
                kind = "tag"
            if cap:
                kind = "caption"
            if kind:
                events.append({"chars": chars, "pause": p + tag, "kind": kind, "scene": k, "cap": cap})
    return events, chars, src_name


def align_events(events, total_chars, gaps, onset, offset):
    """Monotonic alignment of expected pauses to detected pauses, judged by the spacing between them."""
    pauses = sum(e["pause"] for e in events)
    rate = max(0.02, (offset - onset - pauses) / max(1, total_chars))
    t, used = onset, 0.0
    for e in events:
        e["t"] = onset + e["chars"] * rate + used
        used += e["pause"]
    E, D = len(events), len(gaps)
    skipE = [SKIP_EVENT[e["kind"]] for e in events]
    skipD = [0.3 + 3.0 * max(0.0, (b - a) - 0.15) for a, b in gaps]
    pE, pD = [0.0], [0.0]
    for x in skipE:
        pE.append(pE[-1] + x)
    for x in skipD:
        pD.append(pD[-1] + x)

    def step(te0, td0, i, j):
        de, dd = events[i]["t"] - te0, gaps[j][0] - td0
        if dd <= 0 or de <= 0:
            return None
        L, p = gaps[j][1] - gaps[j][0], events[i]["pause"]
        return ((dd - de) / (0.2 * de + 0.35)) ** 2 + 0.6 * math.log((L + 0.05) / (p + 0.05)) ** 2

    INF, W = float("inf"), 8
    best = {}
    for i in range(min(E, W)):                         # from the start anchor
        for j in range(min(D, W)):
            c = step(onset, onset, i, j)
            if c is not None:
                best[(i, j)] = (pE[i] + pD[j] + c, None)
    for i in range(E):
        for j in range(D):
            if (i, j) not in best:
                continue
            base = best[(i, j)][0]
            for i2 in range(i + 1, min(E, i + W + 1)):
                for j2 in range(j + 1, min(D, j + W + 1)):
                    c = step(events[i]["t"], gaps[j][0], i2, j2)
                    if c is None:
                        continue
                    tot = base + (pE[i2] - pE[i + 1]) + (pD[j2] - pD[j + 1]) + c
                    if tot < best.get((i2, j2), (INF,))[0]:
                        best[(i2, j2)] = (tot, (i, j))
    end_t = onset + total_chars * rate + pauses
    final, fin = INF, None
    for (i, j), (c, _) in best.items():
        de, dd = end_t - events[i]["t"], offset - gaps[j][0]
        tail = ((dd - de) / (0.2 * max(de, 0.1) + 0.35)) ** 2 if dd > 0 else INF
        tot = c + (pE[E] - pE[i + 1]) + (pD[D] - pD[j + 1]) + tail
        if tot < final:
            final, fin = tot, (i, j)
    match = {}
    while fin:
        match[fin[0]] = fin[1]
        fin = best[fin][1]
    return match, rate


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="Exact scene/caption timing from a recorded voice")
    ap.add_argument("folder", help="language folder, e.g. videos/<Topic_ID>/hi (spec.json + audio.mp3)")
    ap.add_argument("--audio", help="audio file (default: audio.mp3 / audio.wav in the folder)")
    ap.add_argument("--force", action="store_true", help="write timing.json even if some scene changes are uncertain")
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    spec = tts.load_spec(folder)
    scenes, lang = spec["scenes"], spec.get("meta", {}).get("lang") or "hi"
    n = len(scenes)
    audio = os.path.abspath(a.audio) if a.audio else find_audio(folder)
    if not audio or not os.path.exists(audio):
        sys.exit(f"ERROR: no audio.mp3 / audio.wav in {folder}")

    samples, sr = decode(audio)
    duration = len(samples) / sr
    gaps, onset, offset = find_gaps(envelope_db(samples, sr))
    events, total_chars, src_name = build_events(folder, scenes, lang)
    match, rate = align_events(events, total_chars, gaps, onset, offset)
    print(f"{os.path.basename(audio)}: {duration:.1f} s · speech {onset:.1f}–{offset:.1f} s · {len(gaps)} pauses · "
          f"{n} scenes · pauses expected from {src_name}")

    scene_ev = [i for i, e in enumerate(events) if e["kind"] == "scene"]
    doubt, starts, gstart = [], [0.0], [onset]
    exp_end = [events[i]["t"] for i in scene_ev] + [offset]
    for k, i in enumerate(scene_ev):
        if i not in match:
            doubt.append(f"scene {k + 2}: no pause found where it should start")
            g = None
        else:
            g = gaps[match[i]]
        starts.append(max(g[0], g[1] - 0.12) if g else starts[-1] + 0.5)
        gstart.append(g[0] if g else gstart[-1] + 0.5)
    print(" scene  start   pause   length  expected  check")
    for k in range(n):
        seg_start = onset if k == 0 else gstart[k] + (gaps[match[scene_ev[k - 1]]][1] - gstart[k] if scene_ev[k - 1] in match else 0)
        seg_end = gstart[k + 1] if k + 1 < n else offset
        exp_start = onset if k == 0 else events[scene_ev[k - 1]]["t"] + events[scene_ev[k - 1]]["pause"]
        actual, expected = seg_end - seg_start, exp_end[k] - exp_start
        odd = expected > 0 and not 0.6 <= actual / expected <= 1.65
        if odd:
            doubt.append(f"scene {k + 1} lasts {actual:.1f} s of speech, the text predicts {expected:.1f} s")
        glen = "  —  " if k == 0 or scene_ev[k - 1] not in match else f"{gaps[match[scene_ev[k - 1]]][1] - gaps[match[scene_ev[k - 1]]][0]:.2f}s"
        print(f"  {k + 1:>3}   {starts[k]:6.2f}   {glen}  {actual:5.1f}s   {expected:5.1f}s   {'CHECK' if odd else 'ok'}")
    for k in range(1, n):
        if starts[k] <= starts[k - 1]:
            doubt.append(f"scene {k + 1} would start before scene {k}")
    # 1) a stretch where the spacing of the pauses stops fitting the script (missing or extra words/scenes)
    prev, worst = None, (0.0, 0.0)
    for i in sorted(match):
        j = match[i]
        if prev is not None:
            de, dd = events[i]["t"] - events[prev[0]]["t"], gaps[j][0] - gaps[prev[1]][0]
            r = abs(dd - de) / (0.2 * de + 0.35)
            if r > worst[0]:
                worst = (r, gaps[j][0])
        prev = (i, j)
    if worst[0] > 1.3:
        doubt.append(f"around {worst[1]:.1f} s the pauses stop fitting the script (words or a scene missing, added or re-ordered?)")
    # 2) a silence as long as a scene change that the script does not explain
    scene_gaps = sorted(gaps[match[i]][1] - gaps[match[i]][0] for i in scene_ev if i in match)
    if scene_gaps:
        lim = max(0.6, 0.9 * scene_gaps[len(scene_gaps) // 2])
        for j, g in enumerate(gaps):
            if j not in match.values() and g[1] - g[0] >= lim:
                doubt.append(f"an unexplained {g[1] - g[0]:.2f} s silence at {g[0]:.1f} s (as long as a scene change)")

    sentences = []
    for k in range(n):
        caps = [i for i, e in enumerate(events) if e["scene"] == k and e.get("cap")]
        if not caps:
            sentences.append(None)
            continue
        if all(i in match for i in caps):
            sentences.append([round(starts[k], 3)] + [round(max(gaps[match[i]][0], gaps[match[i]][1] - 0.08), 3) for i in caps])
        else:
            sentences.append(None)              # engine spreads this scene's captions evenly

    if doubt:
        print("\nUNSURE about the timing:")
        for d in doubt:
            print("  - " + d)
        if not a.force:
            print("\nNothing written. Check that the recording has every scene, in order, with the script's words;\n"
                  "re-record the odd part, or run again with --force to write the timing anyway.")
            sys.exit(2)
    texts = [(s.get("narration") or "").strip() for s in scenes]
    tts.write_outputs(folder, scenes, texts, starts, duration, "align", None, os.path.basename(audio), sentences, lang)
    missing = sum(1 for k in range(n) if sentences[k] is None and len(tts.split_sentences(texts[k], lang)) > 1)
    if missing:
        print(f"({missing} scene(s) without clear sentence pauses: their captions are spread evenly instead)")


if __name__ == "__main__":
    main()
