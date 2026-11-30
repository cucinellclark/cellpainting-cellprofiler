#!/usr/bin/env python3
"""Join the per-chunk CellProfiler tables of one run into one table per object.

A run is the folder common/submit.sh writes for one LoadData CSV: <run>/chunk_NNN/{Image,Nuclei,...}.csv.
ImageNumber counts rows of the whole LoadData CSV, so (ImageNumber, ObjectNumber) stays unique after the join.
Experiment.csv is the same in every chunk, so only the first is kept.

    python common/merge_chunks.py <run dir> [<run dir> ...]
Writes <run dir>/merged/<Table>.csv.gz and reports chunks that have no DONE marker (failed or still running).
"""
import argparse
import sys
from pathlib import Path

import pandas as pd


def merge(run: Path) -> bool:
    chunks = sorted(p for p in run.glob("chunk_*") if p.is_dir())
    if not chunks:
        print(f"{run}: no chunk_* folders", file=sys.stderr)
        return False
    unfinished = [c.name for c in chunks if not (c / "DONE").exists()]
    if unfinished:
        print(f"{run}: {len(unfinished)} of {len(chunks)} chunks have no DONE marker: {', '.join(unfinished)}", file=sys.stderr)
    done = [c for c in chunks if (c / "DONE").exists()]
    out = run / "merged"
    out.mkdir(exist_ok=True)
    tables = sorted({p.name for c in done for p in c.glob("*.csv")})
    for name in tables:
        if name == "Experiment.csv":
            parts = [pd.read_csv(done[0] / name)]
        else:
            parts = [pd.read_csv(c / name) for c in done if (c / name).exists()]
        df = pd.concat(parts, ignore_index=True)
        df.to_csv(out / f"{Path(name).stem}.csv.gz", index=False)
        print(f"{run.name}/{name}: {len(df)} rows from {len(parts)} chunks")
    return not unfinished


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", type=Path)
    ok = all([merge(r) for r in ap.parse_args().runs])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
