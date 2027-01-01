#!/usr/bin/env python3
"""
check_event_log.py - compare our event log with the one in the lecture sheet.

The "Event_Log" tab of sheet3.xlsx lists the calls of the lecture program as
"start square", "end square" and so on. It was recorded with 10 rounds in each
of the first two loops of main (the code tab has 99 and 49), so this script:
  1. makes a temporary copy of tests/doctor_program.c with 10 rounds there
  2. builds it with the profiler and runs it
  3. compares the CALL / RETURN lines of event_log.txt with the sheet, in order

Usage (from the repository root):
    python scripts/check_event_log.py path/to/sheet3.xlsx
The sheet is course material, so it is not in the repository.
Requires gcc on PATH and Python 3 (standard library only).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = ".exe" if os.name == "nt" else ""
# gcc not on PATH: try the default MSYS2 folder
MSYS2 = r"C:\msys64\ucrt64\bin"
if os.name == "nt" and shutil.which("gcc") is None and os.path.isdir(MSYS2):
    os.environ["PATH"] = MSYS2 + os.pathsep + os.environ["PATH"]
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def sheet_events(path):
    """Column A of the Event_Log tab, top to bottom."""
    with zipfile.ZipFile(path) as z:
        strings = ["".join(t.text or "" for t in si.iter(NS + "t"))
                   for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        rid = next(s.get(RID) for s in ET.fromstring(z.read("xl/workbook.xml")).iter(NS + "sheet")
                   if s.get("name") == "Event_Log")
        target = next(r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
                      if r.get("Id") == rid)
        name = target.lstrip("/") if target.startswith("/") else "xl/" + target
        events = []
        for c in ET.fromstring(z.read(name)).iter(NS + "c"):
            v = c.find(NS + "v")
            if re.fullmatch(r"A\d+", c.get("r")) and c.get("t") == "s" and v is not None:
                events.append(strings[int(v.text)].strip())
    return events


def our_events(tmp):
    with open(os.path.join(ROOT, "tests", "doctor_program.c")) as f:
        code = f.read()
    for old in ("i < 100;", "i < 50;"):
        if code.count(old) != 1:
            sys.exit("doctor_program.c has changed: expected one '%s'" % old)
        code = code.replace(old, "i <= 10;")
    src = os.path.join(tmp, "short.c")
    exe = os.path.join(tmp, "short" + EXE)
    with open(src, "w") as f:
        f.write(code)
    subprocess.run(["gcc", "-std=c99", "-O2", "-I" + os.path.join(ROOT, "src"), "-o", exe, src,
                    os.path.join(ROOT, "src", "profiler.c")], check=True)
    subprocess.run([exe], cwd=tmp, stdout=subprocess.DEVNULL, check=True)
    events = []
    with open(os.path.join(tmp, "event_log.txt")) as f:
        for line in f:
            m = re.match(r"\[.*?us\] (CALL|RETURN)\s+\S+\s+(?:->|<-) (\S+)", line)
            if m:
                events.append(("start " if m.group(1) == "CALL" else "end ") + m.group(2))
    return events


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python scripts/check_event_log.py path/to/sheet3.xlsx")
    sheet = sheet_events(sys.argv[1])
    with tempfile.TemporaryDirectory() as tmp:
        ours = our_events(tmp)
    print("events in the sheet: %d, events in our log: %d" % (len(sheet), len(ours)))
    for i, (a, b) in enumerate(zip(sheet, ours), 1):
        if a != b:
            sys.exit("first difference at event %d: sheet '%s', ours '%s'" % (i, a, b))
    if len(sheet) != len(ours):
        sys.exit("the logs have different lengths")
    print("SAME EVENTS IN THE SAME ORDER")


if __name__ == "__main__":
    main()
