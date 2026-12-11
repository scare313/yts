#!/usr/bin/env python3
"""
Finishing run for a Comic History video: from the owner's recorded voice to a ready-to-upload MP4.

  python tools/comic_finish.py videos/<Topic_ID>                  every language that has audio
  python tools/comic_finish.py videos/<Topic_ID> --lang en        one language
  python tools/comic_finish.py videos/<Topic_ID> --needs          only report what is missing (writes comic/needs.md)
  python tools/comic_finish.py videos/<Topic_ID> --preview        Phase 1: stills of the plan with estimated timing and stand-in
                                                                  puppets, no voice needed (comic/_check/<lang>-preview/contact_sheet.jpg)
  python tools/comic_finish.py --scan                             every pack under videos/ with a comic/spec.json that is ready but not finished
  options: --format 9x16|16x9 (default 9x16) · --no-render (check + build only) · --force (re-render even if finished)

A pack is READY for a language when: comic/spec.json, <lang>/spec.json (captions), <lang>/audio.mp3|wav, the puppet
sheets named in comic/spec.json (assets/puppets/) and a rig entry for every puppet used (tools/comic/rigs.json).
Then it: aligns the voice (tools/align.py) → builds the page → score + foley + voice mix → renders every frame →
masters to -14 LUFS → writes <lang>/<id>-<lang>-comic-<fmt>.mp4 and a check report with stills.
Exit codes: 0 finished · 2 something is missing or needs a look (the report says what) · 1 error.
Needs: Node, ffmpeg, and the Lemo-Opuscar renderer folder (LEMO_OPUSCAR_HOME, default C:/Automation/lemo-opuscar).
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
LIB = os.path.abspath(os.environ.get("LEMO_OPUSCAR_HOME", "C:/Automation/lemo-opuscar"))
COMIC = os.path.join(ROOT, "tools", "comic")
PUPPETS = os.path.join(ROOT, "assets", "puppets")
VPY = os.path.join(LIB, ".venv", "Scripts", "python.exe") if os.name == "nt" else os.path.join(LIB, ".venv", "bin", "python")
LANGS = ("hi", "en")
PROBLEMS = {}


def out(s=""):
    sys.stdout.write(s + "\n"); sys.stdout.flush()


def jload(p):
    return json.load(open(p, encoding="utf-8-sig"))


def find_audio(d):
    for pat in (r"audio\.(mp3|wav)$", r"(narration|voice)\.(mp3|wav)$"):
        for n in sorted(os.listdir(d)):
            if re.match(pat, n, re.I):
                return os.path.join(d, n)
    return None


def run(cmd, cwd=None, log=None, env=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    if log:
        open(log, "a", encoding="utf-8").write(f"$ {' '.join(map(str, cmd))}\n{r.stdout}\n{r.stderr}\n")
    return r


def sh_exe():
    return shutil.which("sh") or next((p for p in (r"C:\Program Files\Git\bin\sh.exe", r"C:\Program Files\Git\usr\bin\sh.exe") if os.path.exists(p)), "sh")


def used_puppets(spec, rigs):
    keys = set()
    def walk(o):
        if isinstance(o, dict):
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
        elif isinstance(o, str) and o in rigs: keys.add(o)
    for sc in spec.get("scenes", []): walk(sc.get("params", {}))
    return keys


def prepare_puppets(folder, log=None):
    """For every new puppet whose sheet has arrived: register it, cut it, rig it (tools/comic/autorig.py). Returns {key: problem} for the ones that failed."""
    cs = os.path.join(folder, "comic", "spec.json"); problems = {}
    if not os.path.exists(cs): return problems
    spec = jload(cs); rp = os.path.join(COMIC, "rigs.json"); cfgp = os.path.join(PUPPETS, "sheets.json")
    for key, info in (spec.get("new_puppets") or {}).items():
        if key in jload(rp): continue
        sh = (info or {}).get("sheet", key); f = f"sheet-{sh}.png"
        if not os.path.exists(os.path.join(PUPPETS, f)): continue
        cfg = jload(cfgp)
        if sh not in cfg:
            cfg[sh] = {"file": f, "grow": 7}; json.dump(cfg, open(cfgp, "w", encoding="utf-8"), indent=1)
        ixp = os.path.join(PUPPETS, "parts", "index.json")
        if not os.path.exists(ixp) or sh not in jload(ixp):
            for tool in ("extract.py", "pins.py"):
                r = run([VPY, os.path.join(COMIC, tool)], log=log)
                if r.returncode != 0: problems[key] = f"cutting the sheet failed ({tool})"; break
            if key in problems: continue
        r = run([VPY, os.path.join(COMIC, "autorig.py"), sh, key], log=log)
        if r.returncode != 0:
            problems[key] = ((r.stdout + r.stderr).strip().splitlines() or ["rigging failed"])[-1]
        else:
            register_in_library(key, folder, info)
    return problems


def register_in_library(key, folder, info):
    """Add a freshly rigged puppet to assets/library (tools/library.py) so later packs can reuse it. Never stops a run."""
    try:
        sys.path.insert(0, os.path.join(ROOT, "tools")); import library
        library.register(key, os.path.basename(os.path.normpath(folder)), info); library.sync()
        out(f"   library: {key} added to assets/library/catalog.json")
    except Exception as ex:
        out(f"   library: could not register {key} ({ex}); run python tools/library.py sync later")


def needs_for(folder, lang):
    """List of (what, where, how) that is missing for this language."""
    miss = []
    cs = os.path.join(folder, "comic", "spec.json")
    if not os.path.exists(cs):
        return [("the comic scene plan", "comic/spec.json", "run the daily pack for a comic topic (prompts/auto/STAGE_3C_COMIC.md)")]
    spec = jload(cs); rigs = jload(os.path.join(COMIC, "rigs.json"))
    cfg = jload(os.path.join(PUPPETS, "sheets.json")) if os.path.exists(os.path.join(PUPPETS, "sheets.json")) else {}
    for key, info in sorted((spec.get("new_puppets") or {}).items()):
        if key in rigs: continue
        sh = (info or {}).get("sheet", key); f = (cfg.get(sh) or {}).get("file", f"sheet-{sh}.png")
        if not os.path.exists(os.path.join(PUPPETS, f)):
            miss.append((f"new puppet '{key}': sheet missing", f"assets/puppets/{f}", "make it in Gemini from the prompt in comic/needs.md"))
        else:
            miss.append((f"new puppet '{key}': the sheet is there but could not be rigged automatically: {(PROBLEMS.get(key) or 'not tried yet')}", f"assets/puppets/{f}", "regenerate the sheet with the standard layout (heads on top, then torso, hat, arms, legs, letter, pen) or ask Claude to rig it by hand"))
    for key in sorted(used_puppets(spec, rigs)):
        sh = rigs[key]["sh"]
        if sh not in cfg or not os.path.exists(os.path.join(PUPPETS, cfg[sh]["file"])):
            miss.append((f"puppet sheet '{sh}' (for {key})", f"assets/puppets/{cfg.get(sh, {}).get('file', 'sheet-' + sh + '.png')}", "make it in Gemini from the prompt in comic/needs.md, save it with that exact name"))
    for sh in spec.get("sheets", {}):
        if sh not in cfg:
            miss.append((f"sheet '{sh}' is not in assets/puppets/sheets.json", "assets/puppets/sheets.json", "add it, then add its rig to tools/comic/rigs.json"))
    lf = os.path.join(folder, lang)
    if not os.path.exists(os.path.join(lf, "spec.json")):
        miss.append((f"{lang} scene file (captions)", f"{lang}/spec.json", "run the daily pack"))
    elif len(jload(os.path.join(lf, "spec.json")).get("scenes", [])) != len(spec["scenes"]):
        miss.append((f"{lang}/spec.json has a different number of scenes than comic/spec.json", f"{lang}/spec.json", "make them match (one comic panel per script scene)"))
    if not os.path.isdir(lf) or not find_audio(lf):
        miss.append((f"{lang} voice recording", f"{lang}/audio.mp3", "paste voice_script.txt into ElevenLabs and save the result with this name"))
    return miss


def write_needs(folder):
    spec_p = os.path.join(folder, "comic", "spec.json")
    lines = [f"# What the finishing run needs ({os.path.basename(folder)})", ""]
    ok = True
    PROBLEMS.update(prepare_puppets(folder))
    for lang in LANGS:
        m = needs_for(folder, lang)
        lines.append(f"## {lang.upper()}: " + ("ready" if not m else "waiting"))
        for what, where, how in m:
            ok = False; lines.append(f"- **{what}** → save as `{where}` ({how})")
        lines.append("")
    if os.path.exists(spec_p):
        np_ = jload(spec_p).get("new_puppets") or {}
        lines += ["## Gemini prompts for new puppet sheets"]
        if not np_: lines += ["None needed."]
        for key, info in np_.items():
            lines += ["", f"### {key} → save as `assets/puppets/sheet-{(info or {}).get('sheet', key)}.png`", "", (info or {}).get("prompt", "(no prompt written)"), "",
                      "Add the sheet to `assets/puppets/sheets.json`, then ask Claude to add its rig."]
        lines += ["", "Prompts for the existing sheets are in `prompts/comic/GEMINI_PROMPTS.md`.", ""]
    os.makedirs(os.path.join(folder, "comic"), exist_ok=True)
    open(os.path.join(folder, "comic", "needs.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return ok


def ensure_parts(log):
    if os.path.exists(os.path.join(PUPPETS, "parts", "index.json")):
        return True
    r = run([VPY, os.path.join(COMIC, "extract.py")], log=log)
    return r.returncode == 0


def page_size(fmt, lang):
    return ("1080x1920" if fmt == "9x16" else "1920x1080"), f"v={1 if fmt == '9x16' else 0}&lang={lang}"


def check_tools():
    """None when the renderer, its Python, node and ffmpeg are all there, else what is missing (one line)."""
    for exe, name in ((os.path.join(LIB, "core", "render", "video.mjs"), "the Lemo-Opuscar renderer"), (VPY, "its Python environment (run its setup.sh deps)")):
        if not os.path.exists(exe): return f"{name} not found at {exe} (set LEMO_OPUSCAR_HOME, see docs/HANDOVER.md §3)"
    for tool in ("node", "ffmpeg"):
        if not shutil.which(tool): return f"{tool} not found on PATH"
    return None


def build_and_stills(folder, lang, fmt, tj, build, chk, log, standins=None):
    """Copy the page, plan, captions and timing into `build`, load the page once (events.json) and write check stills
    (1.4 s and three-quarters into every scene, plus the end) and a contact sheet into `chk`.
    `standins` = {missing puppet key: existing rig key}: the build's rigs.json draws the missing puppet with that rig.
    Returns (exit code, duration, scene starts)."""
    lf = os.path.join(folder, lang)
    timing = jload(tj); spec = jload(os.path.join(folder, "comic", "spec.json")); lspec = jload(os.path.join(lf, "spec.json"))
    if len(timing["scenes"]) != len(spec["scenes"]):
        out(f"[{lang}] ERROR: timing has {len(timing['scenes'])} scenes, the comic plan {len(spec['scenes'])}"); return 1, 0, []
    os.makedirs(build, exist_ok=True); os.makedirs(chk, exist_ok=True)
    shutil.copy2(os.path.join(COMIC, "index.html"), os.path.join(build, "index.html"))
    rigs = jload(os.path.join(COMIC, "rigs.json"))
    for key, base in (standins or {}).items(): rigs[key] = rigs[base]
    json.dump(rigs, open(os.path.join(build, "rigs.json"), "w", encoding="utf-8"), indent=1)
    fd = os.path.join(build, "fonts"); os.makedirs(fd, exist_ok=True)
    for n in glob.glob(os.path.join(COMIC, "*.ttf")): shutil.copy2(n, fd)
    shutil.copytree(os.path.join(PUPPETS, "parts"), os.path.join(build, "parts"), dirs_exist_ok=True)
    shutil.copy2(os.path.join(folder, "comic", "spec.json"), os.path.join(build, "spec.json")); shutil.copy2(tj, os.path.join(build, "timing.json"))
    json.dump({"scenes": [{"caption": s.get("caption") or s.get("narration"), "narration": s.get("narration")} for s in lspec["scenes"]]}, open(os.path.join(build, "lang.json"), "w", encoding="utf-8"), ensure_ascii=False)
    os.makedirs(os.path.join(build, "out"), exist_ok=True)
    size, qs = page_size(fmt, lang)
    r = run(["node", "core/render/events.mjs", build, "--q", qs, "--size", size, "--out", os.path.join(build, "out", "events.json")], cwd=LIB, log=log)
    if r.returncode != 0:
        out(f"[{lang}] ERROR: the page failed to load:\n" + (r.stdout + r.stderr)[-600:]); return 1, 0, []
    dur = jload(os.path.join(build, "out", "events.json"))["dur"]
    starts = [s["start"] for s in timing["scenes"]]; ends = starts[1:] + [dur]; times = sorted({round(min(dur - .2, x), 2) for s, e in zip(starts, ends) for x in (s + 1.4, s + .75 * (e - s))} | {round(dur - 1.0, 2)})
    sd = os.path.join(chk, "stills"); shutil.rmtree(sd, ignore_errors=True); os.makedirs(sd)
    run(["node", "core/render/still.mjs", build, *[f"{t:.2f}" for t in times], "--q", qs, "--size", size, "--out", sd], cwd=LIB, log=log)
    jpgs = sorted(glob.glob(os.path.join(sd, "t_*.jpg")), key=lambda p: float(re.search(r"t_([\d.]+)\.jpg", p).group(1)))
    if len(jpgs) < len(times):
        out(f"[{lang}] ERROR: only {len(jpgs)} of {len(times)} stills were written (see {log})"); return 1, dur, starts
    # sheet.py labels each frame with the text after the last '/': give it forward slashes so labels are file names, not whole paths
    run([VPY, os.path.join(LIB, "core", "render", "sheet.py"), os.path.join(chk, "contact_sheet.jpg").replace("\\", "/"), *[j.replace("\\", "/") for j in jpgs], "--cols", "6", "--w", "300"], log=log)
    return 0, dur, starts


# seconds per spoken word, measured on the owner's ElevenLabs recordings (2026-12: en 0.37–0.63, hi 0.31–0.57), and the
# breath between sentences; a preview only has to be close enough that every item fires inside its scene
SEC_PER_WORD = {"en": 0.44, "hi": 0.41}
SENTENCE_GAP = 0.35


def estimate_timing(lspec, lang):
    """A timing.json made from word counts, for a plan that has no recording yet (preview only, never used for a video)."""
    t, scenes = 0.0, []
    for i, s in enumerate(lspec["scenes"]):
        nar = s.get("narration") or ""
        sents = [x for x in re.split(r"(?<=[.?!…।])\s+", nar.strip()) if x.strip()] or [nar]
        sc = {"id": i + 1, "start": round(t, 2), "sentences": []}
        for x in sents:
            sc["sentences"].append(round(t, 2)); t += len(x.split()) * SEC_PER_WORD[lang] + SENTENCE_GAP
        scenes.append(sc); t += 0.3
    return {"duration": round(t, 2), "source": "estimate (comic_finish.py --preview)", "model": None, "voice": None, "scenes": scenes}


def preview(folder, lang, fmt):
    """Phase 1 look at a comic plan before any voice exists: estimated timing, stand-in puppets for sheets not made yet,
    stills + contact sheet in comic/_check/<lang>-preview/. Writes nothing outside comic/_build and comic/_check."""
    cs = os.path.join(folder, "comic", "spec.json"); lf = os.path.join(folder, lang)
    if not os.path.exists(cs) or not os.path.exists(os.path.join(lf, "spec.json")):
        out(f"[{lang}] PREVIEW NOT POSSIBLE: comic/spec.json and {lang}/spec.json are both needed"); return 2
    problem = check_tools()
    if problem:
        out(f"[{lang}] PREVIEW SKIPPED: {problem}"); return 3
    build = os.path.join(folder, "comic", "_build", f"{lang}-preview"); chk = os.path.join(folder, "comic", "_check", f"{lang}-preview")
    os.makedirs(build, exist_ok=True); os.makedirs(chk, exist_ok=True)
    log = os.path.join(chk, "log.txt"); open(log, "w", encoding="utf-8").write("")
    if not ensure_parts(log):
        out(f"[{lang}] ERROR: cutting the puppet sheets failed (see {log})"); return 1
    PROBLEMS.update(prepare_puppets(folder, log))
    spec = jload(cs); rigs = jload(os.path.join(COMIC, "rigs.json"))
    standins = {}
    for key, info in (spec.get("new_puppets") or {}).items():
        if key not in rigs:
            standins[key] = (info or {}).get("preview_as") if (info or {}).get("preview_as") in rigs else "gov"
    lspec = jload(os.path.join(lf, "spec.json"))
    tj = os.path.join(build, "timing.estimate.json"); json.dump(estimate_timing(lspec, lang), open(tj, "w", encoding="utf-8"), indent=1)
    code, dur, starts = build_and_stills(folder, lang, fmt, tj, build, chk, log, standins)
    if code: return code
    out(f"[{lang}] PREVIEW {os.path.join(chk, 'contact_sheet.jpg')} · estimated {dur:.0f} s, {len(starts)} scenes")
    out(f"   frames per scene: 1.4 s in and three-quarters through; the last frame is the end card")
    for key, base in standins.items():
        out(f"   stand-in: '{key}' has no sheet yet, drawn as '{base}' (judge its position and size, not its look)")
    return 0


def finish(folder, lang, fmt, force, no_render):
    tid = os.path.basename(folder.rstrip("\\/")); lf = os.path.join(folder, lang)
    build = os.path.join(folder, "comic", "_build", lang); chk = os.path.join(folder, "comic", "_check", lang)
    os.makedirs(build, exist_ok=True); os.makedirs(chk, exist_ok=True)
    log = os.path.join(chk, "log.txt"); open(log, "w", encoding="utf-8").write("")
    final = os.path.join(lf, f"{tid}-{lang}-comic-{fmt}.mp4")
    audio = find_audio(lf)
    if os.path.exists(final) and not force and os.path.getmtime(final) > os.path.getmtime(audio):
        out(f"[{lang}] already finished: {final}"); return 0
    PROBLEMS.update(prepare_puppets(folder, log))
    miss = needs_for(folder, lang)
    if miss:
        out(f"[{lang}] NOT READY:"); [out(f"   - {w}: {p}") for w, p, _ in miss]; return 2
    problem = check_tools()
    if problem:
        out(f"[{lang}] ERROR: {problem}"); return 1
    if not ensure_parts(log):
        out(f"[{lang}] ERROR: cutting the puppet sheets failed (see {log})"); return 1
    # 1. exact timing from the recording
    tj = os.path.join(lf, "timing.json")
    if not os.path.exists(tj) or os.path.getmtime(tj) < os.path.getmtime(audio):
        r = run([sys.executable, os.path.join(ROOT, "tools", "align.py"), lf], log=log)
        open(os.path.join(chk, "align.txt"), "w", encoding="utf-8").write(r.stdout + r.stderr)
        txt_ = r.stdout + r.stderr
        doubts = [l.strip()[2:] for l in txt_.splitlines() if l.strip().startswith("- ")]
        if r.returncode == 2 and doubts and all(d.startswith("an unexplained") for d in doubts) and "CHECK" not in txt_:
            # every scene start fits; only an extra pause inside a scene (a [pause] tag the speaker honoured): accept, and say so
            r = run([sys.executable, os.path.join(ROOT, "tools", "align.py"), lf, "--force"], log=log)
            open(os.path.join(chk, "align.txt"), "a", encoding="utf-8").write("\nACCEPTED with --force: " + "; ".join(doubts) + "\n")
            out(f"[{lang}] note: accepted an extra pause inside a scene ({'; '.join(doubts)})")
        if r.returncode != 0:
            out(f"[{lang}] NEEDS A LOOK: align.py could not match the recording to the script:\n" + "\n".join(("   " + l) for l in (r.stdout + r.stderr).strip().splitlines()[-8:])); return 2
    size, qs = page_size(fmt, lang)
    # 2. build folder + 3. events and stills (the first look, before the long render)
    code, dur, starts = build_and_stills(folder, lang, fmt, tj, build, chk, log)
    if code: return code
    r = run(["ffmpeg", "-v", "error", "-y", "-i", audio, "-ar", "48000", "-ac", "1", os.path.join(build, "narration.wav")], log=log)
    if r.returncode != 0:
        out(f"[{lang}] ERROR: could not decode {audio}"); return 1
    if no_render:
        out(f"[{lang}] build + stills ok → {chk}"); return 0
    # 4. sound, picture, master
    r = run([VPY, os.path.join(COMIC, "mix.py"), build], log=log)
    if r.returncode != 0:
        out(f"[{lang}] ERROR: sound mix failed:\n" + (r.stdout + r.stderr)[-600:]); return 1
    vid = os.path.join(build, "out", "video.mp4")
    r = run(["node", "core/render/video.mjs", build, "--fps", "24", "--workers", "3", "--size", size, "--q", qs, "--out", vid], cwd=LIB, log=log)
    if r.returncode != 0 or not os.path.exists(vid):
        out(f"[{lang}] ERROR: rendering failed (see {log})"); return 1
    if os.path.exists(final): os.remove(final)
    r = run([sh_exe(), "core/render/mux.sh", vid, os.path.join(build, "out", "mix.wav"), final, "24", "1"], cwd=LIB, log=log)
    if r.returncode != 0 or not os.path.exists(final):
        out(f"[{lang}] ERROR: mastering failed (see {log})"); return 1
    lufs = re.search(r"I:\s+(-?[\d.]+) LUFS", r.stdout + r.stderr); peak = re.search(r"Peak:\s+(-?[\d.]+) dBFS", r.stdout + r.stderr)
    pr = run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-show_entries", "format=duration", "-of", "json", final])
    info = json.loads(pr.stdout) if pr.returncode == 0 else {}
    rep = {"video": final, "lang": lang, "format": fmt, "duration": float(info.get("format", {}).get("duration", 0)), "loudness_lufs": float(lufs.group(1)) if lufs else None,
           "peak_dbfs": float(peak.group(1)) if peak else None, "scenes": len(starts), "contact_sheet": os.path.join(chk, "contact_sheet.jpg"), "finished_at": time.strftime("%Y-%m-%d %H:%M")}
    warn = []
    if rep["loudness_lufs"] is not None and abs(rep["loudness_lufs"] + 14) > 1.5: warn.append(f"loudness {rep['loudness_lufs']} LUFS (target -14)")
    if rep["duration"] and rep["duration"] > 60: warn.append(f"{rep['duration']:.0f} s long (Shorts: under 60 s)")
    rep["warnings"] = warn
    json.dump(rep, open(os.path.join(chk, "report.json"), "w", encoding="utf-8"), indent=1)
    out(f"[{lang}] FINISHED {final} · {rep['duration']:.1f} s · {rep['loudness_lufs']} LUFS" + ("".join(f"\n   WARNING {w}" for w in warn)))
    return 0


def main():
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
    ap = argparse.ArgumentParser(description="Finish a Comic History video from the owner's voice")
    ap.add_argument("folder", nargs="?"); ap.add_argument("--lang", nargs="+", choices=LANGS)
    ap.add_argument("--needs", action="store_true"); ap.add_argument("--scan", action="store_true")
    ap.add_argument("--preview", action="store_true", help="Phase 1: stills of the plan with estimated timing, before any voice exists")
    ap.add_argument("--format", default="9x16", choices=["9x16", "16x9"]); ap.add_argument("--no-render", action="store_true"); ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    folders = []
    if a.scan:
        for p in sorted(glob.glob(os.path.join(ROOT, "videos", "*", "comic", "spec.json"))): folders.append(os.path.dirname(os.path.dirname(p)))
    elif a.folder: folders = [os.path.abspath(a.folder)]
    else: ap.error("give a video folder or --scan")
    code = 0
    for f in folders:
        out(f"== {os.path.basename(f)}")
        write_needs(f)
        if a.needs: out(open(os.path.join(f, "comic", "needs.md"), encoding="utf-8").read()); continue
        if a.preview:
            for lang in (a.lang or LANGS): code = max(code, preview(f, lang, a.format))
            continue
        for lang in (a.lang or LANGS):
            if a.scan and not (os.path.isdir(os.path.join(f, lang)) and find_audio(os.path.join(f, lang))): continue
            c = finish(f, lang, a.format, a.force, a.no_render); code = max(code, c) if c != 1 else 1
    sys.exit(code)


if __name__ == "__main__":
    main()
