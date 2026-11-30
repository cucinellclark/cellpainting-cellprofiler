"""Build well_layout.csv from the plate schematic.

Source: RPE1 KO WT Cell Painting plate Week 9.pptx (study root). The same map
applies to every week of the series, so the layout has no week column; week
comes from the acquisition folder at manifest time.

Run: python make_well_layout.py  (writes well_layout.csv next to this file)
"""
import csv
from pathlib import Path

ORIGINAL = "original_cp"  # orange: Original Cell Painting
CASPASE = "caspase"  # green: Caspase/Mitochondria/Hoechst/WGA/Phalloidin

COMPOUNDS = {
    1: "DMSO",
    2: "AMG-900",
    3: "Daporinad (FK-866)",
    4: "CA-074 methyl ester",
    5: "TC-S 7004",
    6: "LY2109761",
    7: "Quinidine",
    8: "Dexamethasone",
    9: "NVS-PAK1-1",
    10: "Fenbendazole",
    11: "Tetrandrine",
    12: "Etoposide",
    13: "Cytochalasin D",
    14: "Olaparib",
    15: "(S)-(+)-Camptothecin",
    16: "Pyridostatin hydrochloride",
    17: "Berberine chloride",
    18: "Aloxistatin",
}

# Radiation plates: (row, col) -> (panel, dose mGy/h). Rows 1-4 are shared.
RAD_SHARED = {
    ("A", 2): (ORIGINAL, 1), ("B", 1): (ORIGINAL, 1),
    ("A", 7): (ORIGINAL, 0.1), ("B", 6): (ORIGINAL, 0.1),
    ("A", 12): (ORIGINAL, 0.001), ("B", 11): (ORIGINAL, 0.001),
    ("C", 2): (CASPASE, 1), ("D", 1): (CASPASE, 1),
    ("C", 7): (CASPASE, 0.1), ("D", 6): (CASPASE, 0.1),
    ("C", 12): (CASPASE, 0.001), ("D", 11): (CASPASE, 0.001),
    ("G", 2): (ORIGINAL, 2), ("H", 1): (ORIGINAL, 2),
    ("G", 4): (CASPASE, 2), ("H", 3): (CASPASE, 2),
}
RAD_PLATES = {
    # plate token: (genotype, slide's well-layout label, 0.01 mGy/h wells).
    # "original"/"new" names the well layout, not the staining (stain_panel).
    "Plate3": ("WT", "original", {("G", 10): ORIGINAL, ("H", 9): ORIGINAL,
                                  ("G", 12): CASPASE, ("H", 11): CASPASE}),
    "Plate8": ("KO", "new", {("G", 9): ORIGINAL, ("H", 10): ORIGINAL,
                             ("G", 11): CASPASE, ("H", 12): CASPASE}),
}

# Control plate, WT block (columns 1-3); KO mirrors it in columns 10-12.
# Values: (panel, treatment, compound number or None, detail)
CONTROL_WT = {}
for i, row in enumerate("ABCDEFGH"):
    n = 1 + i  # column 1: compounds 1 (DMSO) to 8
    CONTROL_WT[(row, 1)] = (ORIGINAL, "compound", n, "")
    CONTROL_WT[(row, 2)] = (ORIGINAL, "compound", n + 8, "")
CONTROL_WT[("A", 3)] = (ORIGINAL, "compound", 17, "")
CONTROL_WT[("B", 3)] = (ORIGINAL, "compound", 18, "")
CONTROL_WT[("C", 3)] = (ORIGINAL, "untreated", None, "labelled 0 on schematic")
CONTROL_WT[("D", 3)] = (ORIGINAL, "untreated", None, "labelled 0 on schematic")
CONTROL_WT[("E", 3)] = (CASPASE, "untreated", None, "labelled 0 on schematic")
CONTROL_WT[("F", 3)] = (CASPASE, "untreated", None, "labelled 0 on schematic")
CONTROL_WT[("G", 3)] = (CASPASE, "compound", 1, "")
CONTROL_WT[("H", 3)] = (CASPASE, "compound", 12, "100 uM, 48 h; caspase positive control")

FIELDS = ["plate", "well", "well_id", "row", "col", "genotype", "stain_panel",
          "protocol", "treatment", "compound_number", "compound", "detail",
          "dose_mGy_per_h", "replicate"]


def well_row(plate, row, col):
    return {"plate": plate, "well": f"{row}{col:02d}",
            "well_id": f"r{'ABCDEFGH'.index(row) + 1:02d}c{col:02d}",
            "row": row, "col": col}


def build():
    rows = []
    for plate, (genotype, protocol, low_dose) in RAD_PLATES.items():
        wells = dict(RAD_SHARED)
        wells.update({k: (panel, 0.01) for k, panel in low_dose.items()})
        for (row, col), (panel, dose) in wells.items():
            rows.append({**well_row(plate, row, col), "genotype": genotype,
                         "stain_panel": panel, "protocol": protocol,
                         "treatment": "radiation", "dose_mGy_per_h": dose})
    for genotype, offset in (("WT", 0), ("KO", 9)):
        for (row, col), (panel, treatment, n, detail) in CONTROL_WT.items():
            rows.append({**well_row("Control", row, col + offset),
                         "genotype": genotype, "stain_panel": panel,
                         "protocol": "", "treatment": treatment,
                         "compound_number": n if n else "",
                         "compound": COMPOUNDS[n] if n else "",
                         "detail": detail, "dose_mGy_per_h": ""})

    # Replicate index within plate x genotype x panel x condition, in well order.
    rows.sort(key=lambda r: (r["plate"], r["well_id"]))
    seen = {}
    for r in rows:
        key = (r["plate"], r["genotype"], r["stain_panel"], r["treatment"],
               r.get("compound_number", ""), r["dose_mGy_per_h"])
        seen[key] = seen.get(key, 0) + 1
        r["replicate"] = seen[key]
    return rows


def write(rows, out):
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, restval="")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    out = Path(__file__).with_name("well_layout.csv")
    rows = build()
    write(rows, out)
    print(f"wrote {len(rows)} wells to {out}")
