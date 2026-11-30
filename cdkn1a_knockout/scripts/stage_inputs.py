#!/usr/bin/env python3
"""Stage one week's Opera Phenix z-stacks as single 2D images for CellProfiler, and write the LoadData CSVs.

Each site (well x field) is a 15-plane stack. CellProfiler gets one 16-bit TIFF per stain:
  - DNA (Hoechst, ch2): the site's sharpest plane (largest variance of the Laplacian, searched over p01-p15).
  - every other stain: max projection over 5 planes (+-2) centred on the Hoechst plane plus that stain's own offset
    (MIP_CENTERS below; ER sits ~3 planes above the nuclei, actin ~2 below). At the stack edges the window slides
    back inside p01-p15, so every site projects 5 planes.
  - bright debris (fibres, lint) in the Hoechst image is detected first, and its pixels (dilated 15 px) are set to
    the median before the plane is picked, so a fibre cannot win the focus pick. Sites without debris are unaffected.
No illumination correction here: the CellProfiler pipelines do their own per-image background correction.

    python scripts/stage_inputs.py --acquisition-dir /path/to/ANL_CellPaiting_Week9 --week 9 --out staged/week09 --workers 16

--acquisition-dir is the extracted week folder that holds the three plate acquisition folders (Control or PlateCtl,
Plate3, Plate8; each with Images/). Sites whose files are incomplete (not acquired) are skipped and listed.
Output in --out:
  <plate>/<panel>/<plate>_<well_rc>_fNN_<Stain>.tiff
  loaddata_<plate>_<panel>.csv     one row per site; run with pipelines/<panel>.cppipe
  staging_log.csv                  per site: Hoechst plane, focus score, debris area, or why it was skipped
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import tifffile
from scipy.ndimage import laplace
from skimage.filters import gaussian, threshold_otsu
from skimage.measure import label, regionprops
from skimage.morphology import dilation, disk

HERE = Path(__file__).resolve().parents[1]

PLATES = ("Control", "Plate3", "Plate8")
PLATE_FOLDER_ALIASES = {"Control": ("Control", "PlateCtl")}  # week 5 renamed the Control plate "PlateCtl"
FIELDS = range(1, 10)
PLANES = range(1, 16)
HOECHST = 2
PANEL_CHANNELS = {
    "original_cp": {2: "DNA", 3: "ER", 4: "RNA", 5: "AGP", 6: "Actin", 8: "Mito"},
    "caspase": {2: "DNA", 3: "Caspase", 5: "AGP", 6: "Actin", 8: "Mito"},
}

# z and debris settings, frozen after the week 1 pilot (see README).
SETTINGS = {
    "z_mode": "mip",
    "mip_half_width": 2,
    # Offset of each stain's projection window from the Hoechst plane, per panel and channel.
    "mip_centers": {
        "original_cp": {3: 3, 4: -1, 5: -1, 6: -2, 8: 0},
        "caspase": {3: 0, 5: 0, 6: -1, 8: 1},
    },
    "focus_search_planes": [1, 15],
    "fixed_hoechst_plane": None,
    "nucleus_diameter_px": [12, 80],
    "debris_saturation_level": 60000,
    "debris_min_elongation": 3.0,
    "debris_min_brightness_ratio": 2.0,
    "debris_dilate_px": 15,
}


def image_name(row: int, col: int, field: int, plane: int, channel: int) -> str:
    return f"r{row:02d}c{col:02d}f{field:02d}p{plane:02d}-ch{channel}sk1fk1fl1.tiff"


def image_path(images_dir: Path, row: int, col: int, field: int, plane: int, channel: int) -> Path:
    return Path(images_dir) / image_name(row, col, field, plane, channel)


def _prop(region, new: str, old: str):
    """regionprops property under its scikit-image >= 0.19 name, or the older name (CellProfiler 4.2 ships 0.18)."""
    try:
        return getattr(region, new)
    except AttributeError:
        return getattr(region, old)


# ---- copied from the original analysis (focus.py, measure.py, common.py); keep in step ----

def focus_score(image: np.ndarray) -> float:
    lap = laplace(image.astype(np.float32))
    return float(lap.var())


def search_planes(cfg: dict) -> list[int]:
    low, high = (int(value) for value in cfg["focus_search_planes"])
    return [plane for plane in PLANES if low <= plane <= high]


def best_hoechst_plane(
    images_dir, row: int, col: int, field: int, cfg: dict, ignore: np.ndarray | None = None
) -> tuple[int, dict[int, float]]:
    """Sharpest Hoechst plane at one site, or the fixed plane when one is set.

    ignore: pixels (debris) set to the image median before scoring.
    """
    fixed = cfg.get("fixed_hoechst_plane")
    if fixed:
        return int(fixed), {}
    scores = {}
    for plane in search_planes(cfg):
        image = tifffile.imread(image_path(images_dir, row, col, field, plane, HOECHST))
        if ignore is not None:
            image = image.astype(np.float32)
            image[ignore] = np.median(image[~ignore])
        scores[plane] = focus_score(image)
    return max(scores, key=scores.get), scores


def find_debris(hoechst: np.ndarray, settings: dict) -> np.ndarray | None:
    """Mask of bright debris (fibres, lint) in a Hoechst image, or None."""
    smooth = gaussian(hoechst.astype(np.float32), sigma=1.0, preserve_range=True)
    if float(np.percentile(smooth, 99.5) - np.percentile(smooth, 50)) < 30:
        return None
    threshold = threshold_otsu(np.minimum(smooth, np.percentile(smooth, 99.5)))
    regions = regionprops(label(smooth > threshold), intensity_image=smooth)
    max_area = np.pi * (settings["nucleus_diameter_px"][1] / 2) ** 2
    nucleus_sized = [_prop(r, "intensity_mean", "mean_intensity") for r in regions if 50 <= r.area <= max_area]
    reference = float(np.median(nucleus_sized)) if nucleus_sized else None
    debris = np.zeros(hoechst.shape, dtype=bool)
    for region in regions:
        if region.area <= max_area:
            continue
        saturated = _prop(region, "intensity_max", "max_intensity") >= settings["debris_saturation_level"]
        elongation = _prop(region, "axis_major_length", "major_axis_length") / max(
            _prop(region, "axis_minor_length", "minor_axis_length"), 1.0)
        bright = reference is None or _prop(region, "intensity_mean", "mean_intensity") > settings["debris_min_brightness_ratio"] * reference
        if saturated or (bright and elongation >= settings["debris_min_elongation"]):
            minr, minc, maxr, maxc = region.bbox
            debris[minr:maxr, minc:maxc] |= region.image
    if not debris.any():
        return None
    return dilation(debris, disk(int(settings["debris_dilate_px"])))


def mip_planes(hoechst_plane: int, cfg: dict, panel: str, channel: int) -> list[int]:
    """Planes max-projected for one channel at one site. Hoechst uses its own plane only.

    The window slides back inside p01-p15 instead of being cut at the stack
    edge, so every site projects the same number of planes.
    """
    if channel == HOECHST or cfg.get("z_mode") == "plane":
        return [int(hoechst_plane)]
    half = int(cfg["mip_half_width"])
    centre = int(hoechst_plane) + int(cfg["mip_centers"][panel][channel])
    first, last = min(PLANES), max(PLANES)
    centre = min(max(centre, first + half), last - half)
    return list(range(centre - half, centre + half + 1))


def load_channel(images_dir, row: int, col: int, field: int, channel: int, hoechst_plane: int, cfg: dict, panel: str) -> np.ndarray:
    """Hoechst at its plane. Other channels max-projected over that channel's window."""
    planes = mip_planes(hoechst_plane, cfg, panel, channel)
    stack = [tifffile.imread(image_path(images_dir, row, col, field, plane, channel)) for plane in planes]
    return np.max(np.stack(stack, axis=0), axis=0)


def pick_plane(images_dir, row: int, col: int, field: int, settings: dict) -> tuple[int, float, int]:
    """Hoechst plane for one site, with the debris re-pick (as in measure.py). Returns plane, focus score, debris px."""
    plane, scores = best_hoechst_plane(images_dir, row, col, field, settings)
    debris = find_debris(tifffile.imread(image_path(images_dir, row, col, field, plane, HOECHST)), settings)
    if debris is not None:
        plane, scores = best_hoechst_plane(images_dir, row, col, field, settings, ignore=debris)
        again = find_debris(tifffile.imread(image_path(images_dir, row, col, field, plane, HOECHST)), settings)
        if again is not None:
            debris |= again
    return plane, scores.get(plane, np.nan), int(debris.sum()) if debris is not None else 0

# ---- end of copied code ----


def discover_plates(acq_dir: Path) -> dict[str, Path]:
    found = {}
    for path in sorted(p for p in acq_dir.iterdir() if p.is_dir()):
        for plate in PLATES:
            if any(f"_{alias}_" in path.name for alias in PLATE_FOLDER_ALIASES.get(plate, (plate,))):
                if plate in found:
                    raise SystemExit(f"Two folders for {plate}: {found[plate].parent.name} and {path.name}")
                found[plate] = path / "Images"
    missing = [p for p in PLATES if p not in found]
    if missing:
        raise SystemExit(f"No acquisition folder for {', '.join(missing)} in {acq_dir}")
    return found


def needed_files(images_dir, row, col, field, panel) -> list[Path]:
    files = [image_path(images_dir, row, col, field, p, HOECHST) for p in PLANES]
    files += [image_path(images_dir, row, col, field, p, ch) for ch in PANEL_CHANNELS[panel] if ch != HOECHST for p in PLANES]
    return files


def stage(task: dict) -> dict:
    images_dir, row, col, field, panel = task["images_dir"], task["row"], task["col"], task["field"], task["panel"]
    log = dict(plate=task["plate"], well_rc=task["well_rc"], well=task["well"], field=field, panel=panel)
    missing = [p for p in needed_files(images_dir, row, col, field, panel) if not p.exists()]
    if missing:
        return dict(log, status=f"skipped: {len(missing)} files missing, e.g. {missing[0].name}")
    try:
        plane, score, debris_px = pick_plane(images_dir, row, col, field, SETTINGS)
        out = Path(task["out"])
        ld = dict(Metadata_Week=task["week"], Metadata_Plate=task["plate"], Metadata_WellRC=task["well_rc"],
                  Metadata_Well=task["well"], Metadata_Field=field, Metadata_Panel=panel, Metadata_HoechstPlane=plane)
        for ch, stain in PANEL_CHANNELS[panel].items():
            img = load_channel(images_dir, row, col, field, ch, plane, SETTINGS, panel)
            fn = f"{task['plate']}_{task['well_rc']}_f{field:02d}_{stain}.tiff"
            tifffile.imwrite(out / fn, img.astype(np.uint16))
            ld[f"FileName_Orig{stain}"] = fn
            ld[f"PathName_Orig{stain}"] = str(out)
        return dict(log, status="ok", hoechst_plane=plane, focus_score=score, debris_area_px=debris_px,
                    plane_at_stack_edge=int(plane in (min(PLANES), max(PLANES))), loaddata=ld)
    except Exception as exc:  # one bad site should not stop the week
        return dict(log, status=f"error: {type(exc).__name__}: {exc}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--acquisition-dir", type=Path, required=True)
    ap.add_argument("--week", type=int, required=True, help="week number, written to Metadata_Week")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--layout", type=Path, default=HERE / "layouts/well_layout.csv")
    ap.add_argument("--plate", action="append", choices=PLATES, help="only this plate (repeatable)")
    ap.add_argument("--max-sites", type=int, default=0, help="first N sites per plate x panel, for a quick test")
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()

    plates = discover_plates(a.acquisition_dir)
    layout = pd.read_csv(a.layout)
    out_root = a.out.resolve()
    logs = []
    for plate in a.plate or PLATES:
        wells = layout[layout.plate == plate]
        for panel, block in wells.groupby("stain_panel"):
            out = out_root / plate / panel
            out.mkdir(parents=True, exist_ok=True)
            tasks = [dict(plate=plate, well_rc=w.well_id, well=w.well, row=int(w.well_id[1:3]), col=int(w.well_id[4:6]),
                          field=f, panel=panel, week=a.week, images_dir=plates[plate], out=str(out))
                     for w in block.itertuples() for f in FIELDS]
            if a.max_sites:
                tasks = tasks[: a.max_sites]
            with ProcessPoolExecutor(max_workers=max(1, a.workers)) as pool:
                results = list(pool.map(stage, tasks, chunksize=2))
            rows = [r.pop("loaddata") for r in results if "loaddata" in r]
            pd.DataFrame(rows).to_csv(out_root / f"loaddata_{plate}_{panel}.csv", index=False)
            logs += results
            bad = [r for r in results if r["status"] != "ok"]
            print(f"week {a.week} {plate} {panel}: {len(rows)} sites staged, {len(bad)} skipped or failed", flush=True)
    pd.DataFrame(logs).to_csv(out_root / "staging_log.csv", index=False)
    print(f"Wrote {out_root}/loaddata_*.csv and staging_log.csv")


if __name__ == "__main__":
    main()
