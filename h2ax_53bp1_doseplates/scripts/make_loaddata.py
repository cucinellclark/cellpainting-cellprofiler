#!/usr/bin/env python3
"""Write CellProfiler LoadData CSVs that point straight at the raw Opera Phenix TIFFs at the frozen plane (p03).

No staging or copying. One row per field: OrigDNA = ch4 (Hoechst), OrigCh5 = ch5, OrigCh9 = ch9, plus Metadata_* from
layouts/well_layout.csv (labels follow the plate map in H2Ax 53BP1.xlsx). Every referenced file is checked to exist.

    python scripts/make_loaddata.py --images-root /path/to/20260912_ANL_Week1_3DosePlates --out loaddata/

--images-root is the extracted ZIP folder that holds the three "...Measurement 1" acquisition folders.
Output: loaddata_{P1,P2,P3}.csv and loaddata_pilot.csv in --out.
Pilot fields: per plate and stain block (rows A/B, C/D, E/F, G/H): Neg C 0 uM (odd row, col 1),
10 uM etoposide (even row, col 4), 100 uM etoposide (even row, col 12); fields 1 and 2. 24 fields per plate.
"""
import argparse
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
PLANE = 3
FIELDS = (1, 2, 3, 4)
CH = {"OrigDNA": 4, "OrigCh5": 5, "OrigCh9": 9}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--images-root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--layout", type=Path, default=HERE / "layouts/well_layout.csv")
    a = ap.parse_args()
    lay = pd.read_csv(a.layout)
    a.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for w in lay.itertuples():
        img = (a.images_root / w.acquisition_relpath / "Images").resolve()
        for f in FIELDS:
            r = dict(Metadata_Plate=w.plate_id, Metadata_WellRC=w.well_rc, Metadata_Well=w.well_name,
                     Metadata_Row=w.row, Metadata_Col=w.col, Metadata_Field=f, Metadata_Plane=PLANE,
                     Metadata_Stain=w.stain, Metadata_Compound=w.compound, Metadata_Concentration=w.concentration,
                     Metadata_Treatment=w.treatment_label)
            for name, ch in CH.items():
                fn = f"{w.well_rc}f{f:02d}p{PLANE:02d}-ch{ch}sk1fk1fl1.tiff"
                if not (img / fn).is_file():
                    raise SystemExit(f"missing {img / fn}")
                r[f"FileName_{name}"] = fn
                r[f"PathName_{name}"] = str(img)
            rows.append(r)
    ld = pd.DataFrame(rows)
    for pid, d in ld.groupby("Metadata_Plate"):
        d.to_csv(a.out / f"loaddata_{pid}.csv", index=False)
        print(pid, len(d), "fields")
    pick = set()
    for odd in (1, 3, 5, 7):
        pick |= {(odd, 1), (odd + 1, 4), (odd + 1, 12)}
    inpick = pd.Series([(r, c) in pick for r, c in zip(ld.Metadata_Row, ld.Metadata_Col)], index=ld.index)
    pilot = ld[inpick & ld.Metadata_Field.isin([1, 2])]
    pilot.to_csv(a.out / "loaddata_pilot.csv", index=False)
    print("pilot", len(pilot), "fields:", pilot.groupby(["Metadata_Plate", "Metadata_Treatment"]).size().to_dict())


if __name__ == "__main__":
    main()
