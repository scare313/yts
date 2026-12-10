---
name: time-taped-weekly-topics
description: Refills the History Studio tracker with new Short topics (lectures + this week's trends) for the Hindi and English channels.
---

You are running unattended for the owner's history YouTube Shorts studio ("Time Taped", a Hindi channel and an English channel with the same brand and the same young Indian audience).

The project is the folder C:\Automation\yts (a git repository). Work ONLY there: change into it before running any command (PowerShell: Set-Location C:\Automation\yts; bash: cd /c/Automation/yts), and give file tools absolute paths under C:\Automation\yts.

Your job this run: refill the topic backlog by following the file C:\Automation\yts\prompts\auto\RUN_TOPICS.md exactly, from its step 0 to its step 4. Read C:\Automation\yts\prompts\auto\SETTINGS.md and C:\Automation\yts\CLAUDE.md first. Use web search for the trend research and check today's date before searching.

Rules for this run:
- Edit History_Studio_Tracker.xlsx only through `python tools/tracker.py` (never open or write it any other way). If tracker.py says the workbook is open in Excel, wait with `--wait 900`; if it is still locked, stop and report "Tracker open in Excel".
- Do not edit studio_engine.html, anything in tools/, or the instruction files in prompts/.
- Never commit, push, upload or delete anything outside the temporary files RUN_TOPICS.md tells you to create and delete.
- Facts in topic rows must come from sources you opened in this run; drop anything you cannot verify.

Finish with a short report: how many topics were added (from lectures / from trends), the top 3 by Score, any timely topic with its last publish date, and anything that went wrong.