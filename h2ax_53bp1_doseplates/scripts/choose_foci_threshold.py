#!/usr/bin/env python3
"""Suggest ONE manual foci threshold per marker channel from the pilot run of pipelines/pilot_pass1.cppipe.

pilot_pass1 saves CellProfiler's in-nucleus speckle-enhanced images (enhanced/*_NucEnhCh5/Ch9.tiff) and nucleus labels
(masks/*_NucleiLabels.tiff). Rule:
  base = 99.9th percentile of in-nucleus enhanced values in wells WITHOUT that antibody and below 100 uM etoposide
  (nuclear-stain-only rows, all plates; plus the plate that never had that antibody: P2 for ch5, P1 for ch9).
  So <=0.1% of no-antibody nuclear pixels pass; anything above is antibody signal.
Then simulates CellProfiler's foci call (connected pixels >= threshold inside each nucleus) at 0.5, 0.75, 1, 1.5, 2
and 3 x base and prints mean foci per nucleus by plate, stain block and dose, so the choice can be checked by eye.

The September 2026 run used 0.75 x base for ch5 (0.00539) and 2 x base for ch9 (0.00241), picked from that grid.

    python scripts/choose_foci_threshold.py --run <output dir>/loaddata_pilot --loaddata loaddata/loaddata_pilot.csv
Writes threshold_choice.{csv,json} in --run. Put the chosen values into the pipeline with set_foci_thresholds.py.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import tifffile
from skimage.measure import label

NO_AB_PLATE = {"Ch5": "P2", "Ch9": "P1"}
HAS_AB = {"Ch5": {"P1", "P3"}, "Ch9": {"P2", "P3"}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, required=True, help="run folder holding chunk_*/ from pilot_pass1")
    ap.add_argument("--loaddata", type=Path, required=True, help="the LoadData CSV the pilot ran on")
    a = ap.parse_args()
    ld = pd.read_csv(a.loaddata)
    fields = []
    for r in ld.itertuples():
        stem = f"{r.Metadata_Plate}_{r.Metadata_WellRC}_f{r.Metadata_Field}"
        hits = list(a.run.glob(f"chunk_*/masks/{stem}_NucleiLabels.tiff"))
        if not hits:
            print("missing", stem)
            continue
        d = hits[0].parents[1]
        nuc = tifffile.imread(hits[0])
        enh = {mk: tifffile.imread(d / f"enhanced/{stem}_NucEnh{mk}.tiff") for mk in ("Ch5", "Ch9")}
        fields.append((r, nuc, enh))
    print(len(fields), "fields loaded")

    choice = {}
    for mk in ("Ch5", "Ch9"):
        neg = [e[mk][nuc > 0] for r, nuc, e in fields
               if r.Metadata_Concentration < 100 and (r.Metadata_Stain == "NucStainOnly" or r.Metadata_Plate == NO_AB_PLATE[mk])]
        neg = np.concatenate(neg)
        choice[mk] = float(np.percentile(neg, 99.9))
        print(f"{mk}: no-antibody in-nucleus pixels n={neg.size}, p99={np.percentile(neg, 99):.5f}, "
              f"p99.9={choice[mk]:.5f}, p99.99={np.percentile(neg, 99.99):.5f}")

    rows = []
    for mk in ("Ch5", "Ch9"):
        grid = sorted({round(choice[mk] * f, 6) for f in (0.5, 0.75, 1, 1.5, 2, 3)})
        for r, nuc, e in fields:
            n = int(nuc.max())
            if n == 0:
                continue
            for t in grid:
                lab = label((e[mk] >= t) & (nuc > 0))
                # each focus counted once, assigned to the nucleus under its first pixel
                idx = np.flatnonzero(lab.ravel())
                _, first = np.unique(lab.ravel()[idx], return_index=True)
                per_nuc = np.bincount(nuc.ravel()[idx[first]], minlength=n + 1)[1:]
                ids = np.unique(nuc[nuc > 0])
                per_nuc = per_nuc[ids - 1]
                rows.append(dict(channel=mk, threshold=t, rel=round(t / choice[mk], 2), plate=r.Metadata_Plate,
                                 stain=r.Metadata_Stain, conc=r.Metadata_Concentration, well=r.Metadata_Well,
                                 field=r.Metadata_Field, antibody=r.Metadata_Plate in HAS_AB[mk] and r.Metadata_Stain != "NucStainOnly",
                                 n_nuclei=len(ids), mean_foci=per_nuc.mean(), median_foci=np.median(per_nuc),
                                 frac_ge5=(per_nuc >= 5).mean()))
    df = pd.DataFrame(rows)
    df.to_csv(a.run / "threshold_choice.csv", index=False)
    json.dump({"rule": "p99.9 of in-nucleus enhanced values, no-antibody wells, conc < 100", "threshold": choice},
              open(a.run / "threshold_choice.json", "w"), indent=1)
    pd.set_option("display.width", 200)
    for mk in ("Ch5", "Ch9"):
        d = df[df.channel == mk]
        print(f"\n== {mk}: mean foci per nucleus (rows: plate/stain, cols: relative threshold x conc)")
        print(d.pivot_table(index=["plate", "stain"], columns=["rel", "conc"], values="mean_foci", aggfunc="mean").round(1).to_string())


if __name__ == "__main__":
    main()
