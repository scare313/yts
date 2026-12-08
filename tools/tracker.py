#!/usr/bin/env python3
"""
History Video Studio — safe edits to History_Studio_Tracker.xlsx (used by the automated pipeline and by hand).

  python tools/tracker.py summary [--wait SECONDS]     counts, buffer, lectures mined, videos waiting for voice
  python tools/tracker.py next                         the next Short topic to make, as JSON (nothing if none)
  python tools/tracker.py set TOPIC_ID Field=Value …   change cells of a topic in the Content sheet
  python tools/tracker.py used                         every title already in the tracker, one per line
  python tools/tracker.py add-topics FILE.csv          append topic rows (skips duplicates)
  python tools/tracker.py add-video videos/ID/hi       add/refresh a row in the Videos sheet from spec.json + youtube.txt
  python tools/tracker.py add-asset TOPIC_ID "asset" "substitute"   add a row to Asset Requests
  python tools/tracker.py init                         add the Videos sheet and the automated-workflow notes (once)

Every write: refuses while the workbook is open in Excel (~$ lock file; --wait SECONDS to wait for it),
keeps a backup in backups/tracker/ (last 30), and saves atomically. Formulas and dropdowns are kept.
Needs: pip install openpyxl
"""
import argparse, copy, csv, datetime, glob, json, os, re, shutil, sys, tempfile, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BOOK = os.path.join(ROOT, "History_Studio_Tracker.xlsx")
BACKUPS = os.path.join(ROOT, "backups", "tracker")
OPEN_STATUSES = {"", "backlog", "selected"}
VIDEO_COLS = ["Video_ID", "Topic_ID", "Lang", "Folder", "Status", "Title", "Title_Options", "Description", "Tags",
              "Pinned_Comment", "First_Frame", "Facts_Verified", "Voice_Done", "Render_Done", "Upload_Date", "Video_URL", "Notes"]
VIDEO_AUTO = set(VIDEO_COLS[:4] + VIDEO_COLS[5:11])          # filled by the pipeline (navy header)
VIDEO_FORMULA = {"Facts_Verified"}                             # grey header
VIDEO_WIDTH = {"Video_ID": 14, "Topic_ID": 11, "Lang": 6, "Folder": 20, "Status": 15, "Title": 40, "Title_Options": 40,
               "Description": 60, "Tags": 40, "Pinned_Comment": 34, "First_Frame": 34, "Facts_Verified": 9,
               "Voice_Done": 8, "Render_Done": 9, "Upload_Date": 12, "Video_URL": 26, "Notes": 24}
VIDEO_STATUSES = "Ready for voice,Voiced,Rendered,Uploaded,Dropped"
KIT_HEADERS = ["TITLE", "TITLE OPTIONS", "DESCRIPTION", "TAGS", "PINNED COMMENT", "FIRST FRAME"]


def out(s=""):
    sys.stdout.write(s + "\n")


# ------------------------------------------------------------------ workbook access
def lock_path(book):
    return os.path.join(os.path.dirname(book), "~$" + os.path.basename(book))


def wait_unlocked(book, wait):
    end = time.time() + (wait or 0)
    while os.path.exists(lock_path(book)):
        if time.time() >= end:
            sys.exit("LOCKED: the tracker is open in Excel. Close it (save first) and run again.")
        time.sleep(15)


def load(book, wait=0):
    import openpyxl
    if not os.path.exists(book):
        sys.exit(f"ERROR: tracker not found: {book}")
    wait_unlocked(book, wait)
    return openpyxl.load_workbook(book)


def save(wb, book):
    wait_unlocked(book, 0)
    os.makedirs(BACKUPS, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(book, os.path.join(BACKUPS, f"{os.path.splitext(os.path.basename(book))[0]}_{stamp}.xlsx"))
    for old in sorted(glob.glob(os.path.join(BACKUPS, "*.xlsx")))[:-30]:
        os.remove(old)
    fd, tmp = tempfile.mkstemp(suffix=".xlsx", dir=os.path.dirname(book))
    os.close(fd)
    try:
        wb.save(tmp)
        os.replace(tmp, book)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def headers(ws):
    return {str(c.value).strip(): c.column for c in ws[1] if c.value not in (None, "")}


def rows(ws):
    """[(row_number, {header: value})] for rows with a first-column value or any data in the key columns."""
    h = headers(ws)
    res = []
    for r in range(2, ws.max_row + 1):
        d = {k: ws.cell(r, c).value for k, c in h.items()}
        res.append((r, d))
    return res


def find_topic(ws, topic_id):
    col = headers(ws)["Topic_ID"]
    for r in range(2, ws.max_row + 1):
        if str(ws.cell(r, col).value or "").strip() == topic_id:
            return r
    return None


def first_empty(ws, key_cols):
    for r in range(2, ws.max_row + 2):
        if all(ws.cell(r, c).value in (None, "") for c in key_cols):
            return r
    return ws.max_row + 1


def fill_formulas(ws, r):
    """Rows beyond the pre-filled range: copy formulas down from row 2 (e.g. Content's Parent_URL)."""
    from openpyxl.formula.translate import Translator
    for c in range(1, ws.max_column + 1):
        src = ws.cell(2, c).value
        if isinstance(src, str) and src.startswith("=") and ws.cell(r, c).value in (None, ""):
            ws.cell(r, c).value = Translator(src, origin=ws.cell(2, c).coordinate).translate_formula(ws.cell(r, c).coordinate)


def coerce(v):
    if isinstance(v, str) and re.fullmatch(r"-?\d+", v.strip()):
        return int(v)
    if isinstance(v, str) and re.fullmatch(r"-?\d+\.\d+", v.strip()):
        return float(v)
    return v


def s(v):
    return "" if v is None else str(v).strip()


# ------------------------------------------------------------------ Videos sheet
def ensure_videos(wb):
    from openpyxl.worksheet.datavalidation import DataValidation
    if "Videos" in wb.sheetnames:
        return wb["Videos"], False
    content = wb["Content"]
    navy, orange, grey = content["A1"], content["O1"], content["X1"]
    ws = wb.create_sheet("Videos", index=wb.sheetnames.index("Content") + 1)
    for i, name in enumerate(VIDEO_COLS, 1):
        c = ws.cell(1, i, name)
        src = grey if name in VIDEO_FORMULA else navy if name in VIDEO_AUTO else orange
        c.font, c.fill, c.alignment, c.border = copy.copy(src.font), copy.copy(src.fill), copy.copy(src.alignment), copy.copy(src.border)
        ws.column_dimensions[c.column_letter].width = VIDEO_WIDTH.get(name, 14)
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{ws.cell(1, len(VIDEO_COLS)).column_letter}1000"
    col = {n: ws.cell(1, i).column_letter for i, n in enumerate(VIDEO_COLS, 1)}
    dv = DataValidation(type="list", formula1=f'"{VIDEO_STATUSES}"', allow_blank=True)
    dv.add(f"{col['Status']}2:{col['Status']}1000")
    yn = DataValidation(type="list", formula1='"Y,N"', allow_blank=True)
    yn.add(f"{col['Voice_Done']}2:{col['Render_Done']}1000")
    ws.add_data_validation(dv)
    ws.add_data_validation(yn)
    return ws, True


def add_start_here_notes(wb):
    ws = wb["Start Here"]
    if any(s(ws.cell(r, 2).value).startswith("AUTOMATED") for r in range(1, ws.max_row + 1)):
        return False
    head = next((ws.cell(r, 2) for r in range(1, ws.max_row + 1) if s(ws.cell(r, 2).value) == "WORKFLOW"), ws["B2"])
    lab = next((ws.cell(r, 2) for r in range(1, ws.max_row + 1) if s(ws.cell(r, 2).value).startswith("1.")), ws["B2"])
    txt = ws.cell(lab.row, 3)
    lines = [
        ("AUTOMATED (Hindi + English)", None),
        ("What Claude does", "prompts/auto/RUN_TOPICS.md keeps Content stocked with Short topics. prompts/auto/RUN_DAILY.md picks the next one and writes videos/<Topic_ID>/: research.md, script.md, and hi/ + en/ each with spec.json, voice_script.txt, youtube.txt. Topic → Status 'Scene file'; one row per language in the Videos sheet → 'Ready for voice'."),
        ("1. Approve facts", "Read videos/<Topic_ID>/research.md (OWNER CHECK lists the claims to look at). Content: Facts_Verified = Y."),
        ("2. Voice", "Paste hi/voice_script.txt and en/voice_script.txt into ElevenLabs (Eleven v4). Save each as audio.mp3 in its folder. Videos: Voice_Done = Y, Status = Voiced."),
        ("3. Preview + render", "studio_engine.html → Open video folder → videos/<Topic_ID>/hi (then en). Render with tools/render.py. Videos: Render_Done = Y, Status = Rendered."),
        ("4. Upload", "Copy Title, Description, Tags and Pinned_Comment from the Videos sheet (or from youtube.txt). Fill Upload_Date + Video_URL, Status = Uploaded."),
        ("Tracker edits", "The automation edits this file only with tools/tracker.py: close Excel before a run, or the run waits. Backups: backups/tracker/."),
    ]
    r = ws.max_row + 2
    for a, b in lines:
        ca = ws.cell(r, 2, a)
        src = head if b is None else lab
        ca.font, ca.fill, ca.alignment = copy.copy(src.font), copy.copy(src.fill), copy.copy(src.alignment)
        if b is not None:
            cb = ws.cell(r, 3, b)
            cb.font, cb.fill, cb.alignment = copy.copy(txt.font), copy.copy(txt.fill), copy.copy(txt.alignment)
        r += 1
    return True


def parse_kit(path):
    kit = {h: "" for h in KIT_HEADERS}
    if not os.path.exists(path):
        return None
    cur, buf = None, []
    for line in open(path, encoding="utf-8-sig").read().splitlines():
        m = re.match(r"^(TITLE OPTIONS|TITLE|DESCRIPTION|TAGS|PINNED COMMENT|FIRST FRAME):\s*(.*)$", line.strip())
        if m and line == line.lstrip():
            if cur:
                kit[cur] = "\n".join(buf).strip()
            cur, buf = m.group(1), ([m.group(2)] if m.group(2) else [])
        elif cur:
            buf.append(line)
    if cur:
        kit[cur] = "\n".join(buf).strip()
    return kit


# ------------------------------------------------------------------ commands
def topic_is_open(d):
    return s(d.get("Type")).lower() == "short" and s(d.get("Status")).lower() in OPEN_STATUSES \
        and not s(d.get("Duplicate_Of")) and not os.path.isdir(os.path.join(ROOT, "videos", s(d.get("Topic_ID"))))


def cmd_summary(a):
    wb = load(a.book, a.wait)
    content = wb["Content"]
    stat, lectures, unused = {}, set(), 0
    for _, d in rows(content):
        if not s(d.get("Topic_ID")):
            continue
        key = f"{s(d.get('Type')) or '?'} · {s(d.get('Status')) or 'Backlog'}"
        stat[key] = stat.get(key, 0) + 1
        if s(d.get("Lecture_ID")) and s(d.get("Lecture_ID")).upper() != "TREND":
            lectures.add(s(d.get("Lecture_ID")))
        unused += topic_is_open(d)
    waiting, ready = set(), []
    if "Videos" in wb.sheetnames:
        for _, d in rows(wb["Videos"]):
            if s(d.get("Status")) == "Ready for voice":
                waiting.add(s(d.get("Topic_ID")))
                ready.append(f"{s(d.get('Video_ID'))}  {s(d.get('Title'))}")
    out(f"tracker: {a.book}")
    out(f"open in Excel: {'YES' if os.path.exists(lock_path(a.book)) else 'no'}")
    out("topics by type · status: " + (", ".join(f"{k} {v}" for k, v in sorted(stat.items())) or "none"))
    out(f"unused Short topics: {unused}")
    out(f"packed, waiting for voice: {len(waiting)} topic(s)")
    out("lecture IDs in Content: " + (", ".join(sorted(lectures)) or "none"))
    for x in ready:
        out(f"  ready for voice: {x}")
    if "Videos" not in wb.sheetnames:
        out("Videos sheet: missing (run: python tools/tracker.py init)")


def cmd_next(a):
    wb = load(a.book, a.wait)
    cand = []
    for r, d in rows(wb["Content"]):
        if s(d.get("Topic_ID")) and topic_is_open(d):
            sel = s(d.get("Selected")).upper() == "Y" or s(d.get("Status")).lower() == "selected"
            score = d.get("Score") if isinstance(d.get("Score"), (int, float)) else 0
            cand.append((0 if sel else 1, -score, r, d))
    if not cand:
        return
    _, _, r, d = sorted(cand, key=lambda x: x[:3])[0]
    d = {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in d.items() if v not in (None, "") and not (isinstance(v, str) and v.startswith("="))}
    d["_row"] = r
    out(json.dumps(d, ensure_ascii=False, indent=1))


def cmd_set(a):
    wb = load(a.book, a.wait)
    ws = wb["Content"]
    h = headers(ws)
    r = find_topic(ws, a.topic)
    if not r:
        sys.exit(f"ERROR: Topic_ID {a.topic} not found in Content")
    for kv in a.pairs:
        if "=" not in kv:
            sys.exit(f"ERROR: expected Field=Value, got {kv!r}")
        k, v = kv.split("=", 1)
        if k not in h:
            sys.exit(f"ERROR: no column {k!r} in Content (columns: {', '.join(h)})")
        cell = ws.cell(r, h[k])
        if isinstance(cell.value, str) and cell.value.startswith("="):
            sys.exit(f"ERROR: {k} is a formula column")
        cell.value = coerce(v) if v != "" else None
    save(wb, a.book)
    out(f"{a.topic}: " + ", ".join(a.pairs))


def cmd_used(a):
    wb = load(a.book, a.wait)
    seen = []
    for _, d in rows(wb["Content"]):
        for k in ("Working_Title", "Final_Title"):
            if s(d.get(k)) and s(d.get(k)) not in seen:
                seen.append(s(d.get(k)))
    if "Videos" in wb.sheetnames:
        for _, d in rows(wb["Videos"]):
            if s(d.get("Title")) and s(d.get("Title")) not in seen:
                seen.append(s(d.get("Title")))
    for t in seen:
        out(t)


def cmd_add_topics(a):
    need = ["Topic_ID", "Lecture_ID", "Type", "Parent_ID", "Working_Title", "Hook_Angle", "Story_Beats", "Era", "Key_People",
            "Places", "Transcript_Location", "Est_Length", "Score", "Duplicate_Of"]
    with open(a.csv, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        missing = [n for n in need if n not in (rd.fieldnames or [])]
        if missing:
            sys.exit(f"ERROR: CSV header lacks {', '.join(missing)}")
        new, bad = [], []
        for row in rd:
            tid = (row.get("Topic_ID") or "").strip() or f"line {rd.line_num}"
            if row.get(None) or any(row.get(k) is None for k in need):
                bad.append(f"{tid}: wrong number of fields (a comma inside an unquoted field?)")
                continue
            t = {k: (v or "").strip() for k, v in row.items() if k}
            if t["Type"] not in ("Long", "Short"):
                bad.append(f"{tid}: Type must be Long or Short, got {t['Type']!r}")
            elif not re.fullmatch(r"(10|[1-9])(\.\d+)?", t["Score"]):
                bad.append(f"{tid}: Score must be 1–10, got {t['Score']!r}")
            else:
                new.append(t)
        for b in bad:
            out(f"REJECTED {b}")
    wb = load(a.book, a.wait)
    ws = wb["Content"]
    h = headers(ws)
    ids = {s(d.get("Topic_ID")) for _, d in rows(ws)}
    titles = {s(d.get("Working_Title")).lower() for _, d in rows(ws)}
    added, skipped = [], []
    for t in new:
        if not t["Topic_ID"] or t["Topic_ID"] in ids or t["Working_Title"].lower() in titles:
            skipped.append(t["Topic_ID"] or "(no id)")
            continue
        r = first_empty(ws, [h["Topic_ID"], h["Working_Title"]])
        for k in need:
            ws.cell(r, h[k]).value = coerce(t[k]) if t[k] != "" else None
        if not s(ws.cell(r, h["Status"]).value):
            ws.cell(r, h["Status"]).value = "Backlog"
        fill_formulas(ws, r)
        ids.add(t["Topic_ID"])
        titles.add(t["Working_Title"].lower())
        added.append(t["Topic_ID"])
    if added:
        save(wb, a.book)
    out(f"added {len(added)}: {', '.join(added) or '-'}")
    if skipped:
        out(f"skipped {len(skipped)} (duplicate id/title or no id): {', '.join(skipped)}")


def cmd_add_video(a):
    folder = os.path.abspath(a.folder)
    spec_p = os.path.join(folder, "spec.json")
    if not os.path.exists(spec_p):
        sys.exit(f"ERROR: no spec.json in {folder}")
    meta = json.load(open(spec_p, encoding="utf-8-sig")).get("meta", {})
    lang = meta.get("lang") or "hi"
    topic = os.path.basename(os.path.dirname(folder))
    kit = parse_kit(os.path.join(folder, "youtube.txt"))
    if kit is None:
        sys.exit(f"ERROR: no youtube.txt in {folder}")
    rel = os.path.relpath(folder, ROOT).replace("\\", "/")
    wb = load(a.book, a.wait)
    ws, _ = ensure_videos(wb)
    h = headers(ws)
    vid = meta.get("id") or f"{topic}-{lang}"
    r = next((rr for rr, d in rows(ws) if s(d.get("Video_ID")) == vid), None) or first_empty(ws, [h["Video_ID"]])
    vals = {"Video_ID": vid, "Topic_ID": topic, "Lang": lang, "Folder": rel, "Title": kit["TITLE"] or meta.get("title"),
            "Title_Options": kit["TITLE OPTIONS"], "Description": kit["DESCRIPTION"], "Tags": kit["TAGS"],
            "Pinned_Comment": kit["PINNED COMMENT"], "First_Frame": kit["FIRST FRAME"],
            "Facts_Verified": f'=IFERROR(INDEX(Content!$S:$S,MATCH($B{r},Content!$A:$A,0))&"","")'}
    from openpyxl.styles import Alignment
    for k, v in vals.items():
        c = ws.cell(r, h[k], v)
        if k in ("Title_Options", "Description", "Tags", "Pinned_Comment", "First_Frame"):
            c.alignment = Alignment(wrap_text=True, vertical="top")
    if not s(ws.cell(r, h["Status"]).value):
        ws.cell(r, h["Status"]).value = "Ready for voice"
    save(wb, a.book)
    out(f"Videos: {vid} ({lang}) → row {r} · {vals['Title']}")


def cmd_add_asset(a):
    wb = load(a.book, a.wait)
    ws = wb["Asset Requests"]
    h = headers(ws)
    for _, d in rows(ws):
        if s(d.get("Topic_ID")) == a.topic and s(d.get("Missing_Asset")).lower() == a.asset.lower():
            out("already listed")
            return
    r = first_empty(ws, [h["Topic_ID"], h["Missing_Asset"]])
    for k, v in {"Date": datetime.date.today(), "Topic_ID": a.topic, "Missing_Asset": a.asset, "Substitute_Used": a.substitute,
                 "Priority": "Medium", "Status": "Requested"}.items():
        ws.cell(r, h[k]).value = v
    ws.cell(r, h["Date"]).number_format = "yyyy-mm-dd"
    save(wb, a.book)
    out(f"Asset Requests row {r}: {a.asset}")


def cmd_init(a):
    wb = load(a.book, a.wait)
    _, made = ensure_videos(wb)
    noted = add_start_here_notes(wb)
    if made or noted:
        save(wb, a.book)
    out(f"Videos sheet: {'added' if made else 'already there'} · Start Here notes: {'added' if noted else 'already there'}")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="Safe edits to the History Studio tracker")
    ap.add_argument("--book", default=BOOK, help="path to the tracker .xlsx")
    ap.add_argument("--wait", type=int, default=0, help="seconds to wait while the workbook is open in Excel")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("summary", "next", "used", "init"):
        sub.add_parser(name)
    p = sub.add_parser("set"); p.add_argument("topic"); p.add_argument("pairs", nargs="+")
    p = sub.add_parser("add-topics"); p.add_argument("csv")
    p = sub.add_parser("add-video"); p.add_argument("folder")
    p = sub.add_parser("add-asset"); p.add_argument("topic"); p.add_argument("asset"); p.add_argument("substitute", nargs="?", default="")
    # let --wait / --book also come after the sub-command
    argv = sys.argv[1:]
    glob_args = []
    for flag in ("--wait", "--book"):
        if flag in argv:
            i = argv.index(flag)
            glob_args += argv[i:i + 2]
            del argv[i:i + 2]
    a = ap.parse_args(glob_args + argv)
    {"summary": cmd_summary, "next": cmd_next, "set": cmd_set, "used": cmd_used, "add-topics": cmd_add_topics,
     "add-video": cmd_add_video, "add-asset": cmd_add_asset, "init": cmd_init}[a.cmd](a)


if __name__ == "__main__":
    main()
