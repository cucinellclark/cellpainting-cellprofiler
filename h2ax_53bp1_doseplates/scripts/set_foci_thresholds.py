#!/usr/bin/env python3
"""Set the manual foci thresholds (FociCh5, FociCh9) in a .cppipe, editing only those two lines.

    python scripts/set_foci_thresholds.py pipelines/doseplates.cppipe --ch5 0.00539 --ch9 0.00241
With no --ch5/--ch9, prints the current values.
"""
import argparse
import re
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pipeline", type=Path)
    ap.add_argument("--ch5", type=float)
    ap.add_argument("--ch9", type=float)
    a = ap.parse_args()
    new = {"FociCh5": a.ch5, "FociCh9": a.ch9}
    lines = a.pipeline.read_text().splitlines(keepends=True)
    current, found = None, {}
    for i, line in enumerate(lines):
        if not line.startswith((" ", "\t")):  # a new module starts
            current = None
        m = re.match(r"\s+Name the primary objects to be identified:(\S+)", line)
        if m:
            current = m.group(1)
        if current in new and re.match(r"\s+Manual threshold:", line):
            found[current] = line.split(":", 1)[1].strip()
            if new[current] is not None:
                lines[i] = re.sub(r"(Manual threshold:).*", rf"\g<1>{new[current]}", line.rstrip("\n")) + "\n"
    missing = set(new) - set(found)
    if missing:
        raise SystemExit(f"{a.pipeline}: no manual threshold found for {', '.join(sorted(missing))}")
    for obj, old in found.items():
        print(f"{obj}: {old}" + (f" -> {new[obj]}" if new[obj] is not None else ""))
    if a.ch5 is not None or a.ch9 is not None:
        a.pipeline.write_text("".join(lines))


if __name__ == "__main__":
    main()
