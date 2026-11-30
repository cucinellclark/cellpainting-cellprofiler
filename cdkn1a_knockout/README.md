# RPE-1 CDKN1A knockout Cell Painting, weeks 1–9

RPE-1 wild type (WT) and CDKN1A (p21) knockout (KO) cells under chronic low-dose-rate radiation, plus an
unirradiated compound plate. The same three plates are imaged once a week (weeks 1–9). The pipelines segment
nuclei, cells and cytoplasm and extract a full Cell Painting feature set.

## Data

One acquisition folder per week, each holding three Opera Phenix plate folders (`..._Control_...` (week 5:
`..._PlateCtl_...`), `..._Plate3_...`, `..._Plate8_...`), each with `Images/`. Per site (well × field): channels 2–8
at 15 planes `p01`–`p15` (0.5 µm steps, about 7 µm), plus channel 1 at `p15` only, so 106 TIFFs. 9 fields per well.
File names: `r01c02f05p08-ch2sk1fk1fl1.tiff`.

| Week | Acquisition folder | Notes |
|---:|---|---|
| 1 | `20260531_Exp1` | 10 Control sites never acquired (skipped automatically). |
| 2 | `20260609_ANL_Week2` | |
| 3 | `20260610_ANL_Week3` | |
| 4 | `20260716_ANL_Week4` | ZIP is named `20260616_ANL_Week4`. |
| 5 | `20260705_ANL_Week5` | Control plate folder says `PlateCtl`. |
| 6 | `20260705_ANL_Week6` | **Not a new timepoint**: the week 5 plates imaged again the same evening. |
| 7 | `20260710_ANL_Week7` | Plate3 very sparse (about 25 cells per field). |
| 8 | `20260715_ANL_Week8` | |
| 9 | `ANL_CellPaiting_Week9` | ZIP is named `20260728_ANL_Week9`. |

## Plate layout

Source: the plate schematic (`RPE1 KO WT Cell Painting plate Week 9.pptx`), the same for every week.
[`layouts/make_well_layout.py`](layouts/make_well_layout.py) encodes it and writes
[`layouts/well_layout.csv`](layouts/well_layout.csv) (88 wells). Change the layout by editing the script and
re-running it, not by editing the CSV. Columns: `plate, well, well_id, row, col, genotype, stain_panel, protocol,
treatment, compound_number, compound, detail, dose_mGy_per_h, replicate`. `well_id` matches the file names
(`r03c02`); `protocol` is the schematic's "Original"/"New" *well layout* label for the radiation plates, not a
staining protocol.

Every well gets one of two staining panels:

- `original_cp`: original Cell Painting
- `caspase`: caspase / mitochondria / Hoechst / WGA / phalloidin

**Control plate** (unirradiated): WT in columns 1–3, KO mirrored in columns 10–12. `original_cp`: 18 reference
compounds (DMSO and 17 others) in single wells, plus untreated C03/D03 (KO: C12/D12). `caspase`: untreated
E03/F03, DMSO G03, etoposide 100 µM for 48 h in H03 as a caspase positive control (KO: E12/F12, G12, H12).

**Radiation plates**: Plate3 is WT, Plate8 is KO. 5 dose rates × 2 panels × 2 replicate wells = 20 wells per plate.

| Schematic label (mGy/h) | Dose code, measured rate | original_cp | caspase |
|---:|---|---|---|
| 2 | dJ, 8.23 mGy/h | G02, H01 | G04, H03 |
| 1 | dI, 3.92 | A02, B01 | C02, D01 |
| 0.1 | dH, 0.90 | A07, B06 | C07, D06 |
| 0.01 | dG, 0.43 | Plate3 G10, H09 / Plate8 G09, H10 | Plate3 G12, H11 / Plate8 G11, H12 |
| 0.001 | dF, 0.53 | A12, B11 | C12, D11 |

### Corrections to the layout (not in `well_layout.csv`)

`well_layout.csv` is the schematic as drawn. Apply these when interpreting results:

1. **Dose rates.** The schematic's mGy/h labels belong to a different dose set. The wells are dose codes dF–dJ
   with the measured rates above (mapping by label order; awaiting confirmation). dF and dG are both about 0.5 mGy/h.
   There is no unirradiated well on the radiation plates.
2. **Plate3 top-dose wells hold KO cells from week 4 on.** A02, B01, C02, D01, G02, H01, G04, H03 (dI and dJ) carry
   the KO line from week 4. Leave them out of the WT dose series from week 4.
3. **No etoposide positive control in weeks 1 and 2.** Control H03 and H12 received no etoposide those weeks.
4. **Week 1 KO compound columns may be swapped** (column 10 ↔ 11) relative to the schematic. The images suggest
   it, but it is not confirmed. Weeks 2 onward match the schematic.

### Design caveats

- On the radiation plates, genotype is confounded with plate: WT is only on Plate3 and KO only on Plate8. Plate3 was
  also imaged with shorter exposures for ch3 (0.04 s vs 0.4 s) and ch8 (0.08 s vs 0.18 s). The Control plate is the
  only place WT and KO share a plate.
- WT is always on the left and KO always on the right of the Control plate, so a left/right plate effect looks the
  same as a genotype effect.
- Features are comparable only within a staining panel, because the panels put different stains in channel 3.

## Channel map

Hoechst is channel 2 here, not channel 4 as on the dose plates. Every well was imaged in all channels, whatever its
panel.

| Ch | Instrument name | Exposure (s) | original_cp | caspase |
|---:|---|---|---|---|
| 1 | Digital Phase Contrast | 0.3 | not used (`p15` only) | not used |
| 2 | PhenoVue Hoechst 33342 | 0.16 | **DNA** | **DNA** |
| 3 | PhenoVue Fluor 488 | 0.4 (Plate3 0.04) | **ER** (ConA-488) | **Caspase** (505 nm dye) |
| 4 | PhenoVue 512 nucleic acid | 0.2 | **RNA** | unstained, not measured |
| 5 | PhenoVue Fluor 555 | 0.2 | **AGP** (WGA-555) | **AGP** (WGA) |
| 6 | PhenoVue Fluor 568 | 0.4 | **Actin** (phalloidin) | **Actin** |
| 7 | Brightfield | 0.3 | not used | not used |
| 8 | PhenoVue 641 Mito | 0.18 (Plate3 0.08) | **Mito** | **Mito** |

Channels 5 and 6 are both excited at 561 nm with adjacent emission windows, so expect bleed-through between them.

## From z-stacks to CellProfiler input (`scripts/stage_inputs.py`)

CellProfiler gets one 2D image per stain per site, made by `stage_inputs.py`:

1. **Nuclear plane**: for each site, the Hoechst plane with the largest variance of the Laplacian, searched over all
   15 planes. DNA is that single plane.
2. **Debris**: a bright fibre or lint in the Hoechst image can win the focus pick and hide dim nuclei. A
   thresholded object larger than the largest nucleus (80 px diameter) that is saturated (≥ 60,000) or elongated
   (≥ 3:1) and over 2× brighter than nucleus-sized objects counts as debris. Its pixels (dilated 15 px) are set to
   the median and the plane is picked again. Sites without debris are not affected.
3. **Other stains**: max projection over 5 planes (±2) centred on the nuclear plane plus a per-stain offset, because
   the stains are not sharpest at the same height. The window slides back inside `p01`–`p15` at the stack edges.

   | Panel | ch3 ER / Caspase | ch4 RNA | ch5 AGP | ch6 Actin | ch8 Mito |
   |---|---:|---:|---:|---:|---:|
   | original_cp | +3 | −1 | −1 | −2 | 0 |
   | caspase | 0 | — | 0 | −1 | +1 |

   The offsets are the median sharpest plane of each stain relative to Hoechst on the 83 week-1 pilot sites. With one
   shared window, ER's sharpest plane fell inside it at only 22% of sites; with per-stain windows, 65–83%.
   Trade-off: correlation features between two stains compare projections taken up to about 2.5 µm apart.
4. No illumination correction here: the pipelines correct each image themselves.

Output: `<plate>/<panel>/<plate>_<well_rc>_fNN_<Stain>.tiff` (16-bit), `loaddata_<plate>_<panel>.csv` with
`Metadata_Week, Metadata_Plate, Metadata_WellRC, Metadata_Well, Metadata_Field, Metadata_Panel,
Metadata_HoechstPlane`, and `staging_log.csv` (per site: plane, focus score, debris area, sites at the stack edge,
and sites skipped because files are missing).

## Pipelines

`pipelines/original_cp.cppipe` (32 modules) and `pipelines/caspase.cppipe` (30 modules) differ only in their stains:
`original_cp` = DNA, ER, RNA, AGP, Actin, Mito; `caspase` = DNA, Caspase, AGP, Actin, Mito.

- **Input**: `LoadData` (`loaddata_<plate>_<panel>.csv`).
- **Illumination**: per-image background subtraction on every stain (see the top-level README).
- **Nuclei**: `IdentifyPrimaryObjects` on `CorrDNA`, minimum cross-entropy, 15–90 px, clumps split by shape, border
  nuclei discarded.
- **Cells**: `IdentifySecondaryObjects` from nuclei on `CorrAGP` (WGA), watershed on the image, three-class Otsu on
  log intensity (middle class = foreground), threshold correction 0.7, holes filled. Cells touching the border kept.
- **Cytoplasm**: `IdentifyTertiaryObjects`, cells minus nuclei.
- **Measurements** on nuclei, cells and cytoplasm for every stain: intensity, size/shape (Zernike), texture (3 and
  5 px), granularity, colocalization within objects, radial distribution (4 bins; cells and cytoplasm centred on
  their nucleus), neighbours (cells adjacent; nuclei within 40 and 80 px), area occupied (cells, nuclei), image
  quality.
- **Output**: `Image.csv`, `Nuclei.csv`, `Cells.csv`, `Cytoplasm.csv`, `Experiment.csv` (about 2,850 profile features
  per cell); label masks `masks/<DNA file name>_{Nuclei,Cells}Labels.tiff`.

## Running one week

From the repo root, with the env active and `config.sh` in place:

```bash
# 1. Stage the week on a compute node (reads about 84,000 TIFFs; the job asks for 16 CPUs and 4 h):
sbatch --output=staged/week09/stage_%j.out cdkn1a_knockout/scripts/stage_week.sbatch \
    /path/to/ANL_CellPaiting_Week9 9 staged/week09
#    quick test first:  python cdkn1a_knockout/scripts/stage_inputs.py --acquisition-dir ... --week 9 \
#                         --out staged/test --plate Plate8 --max-sites 4

# 2. CellProfiler, one pipeline per panel. CHUNK=8 gives about 100 tasks of ~30 min for a full week.
CHUNK=8 bash common/submit.sh cdkn1a_knockout/pipelines/original_cp.cppipe runs/week09 staged/week09/loaddata_*_original_cp.csv
CHUNK=8 bash common/submit.sh cdkn1a_knockout/pipelines/caspase.cppipe     runs/week09 staged/week09/loaddata_*_caspase.csv

# 3. Join the chunks.
python common/merge_chunks.py runs/week09/loaddata_*
```

About 3.5 min per field (texture is about 60% of it); a full week is about 790 fields. Staging time for a full
week has not been measured with this script: it picks each site's plane itself (15 Hoechst reads per site), where
the earlier runs reused planes chosen upstream.

## Known data issues by week

Recorded while running weeks 1–9:

- **Caspase signal is weak.** Plate3 caspase is unusable in every week (ch3 exposure 0.04 s). The etoposide
  positive control worked fully only in weeks 3–4. In weeks 5 and 7 it was near zero, and in weeks 8–9 it was
  about 100% in KO but 4–17% in WT. That may be biology (p21 loss removing the arrest that protects WT).
- **Mito saturates in weeks 2–4** at the same 0.18 s exposure (about 28% of pixels at the camera maximum in a typical
  week 2 Plate8 image); week 5 is near normal again. Check saturation before using Mito features.
- **Stain brightness drifts from week to week** at fixed exposures (Hoechst p99 about 9,900 in week 3, 3,500 in
  week 5; ER clips in about a third of week 8 images).
- **Week 8 caspase wells** on Plate8 (except G11/H12), Plate3 rows C–D and Control E12 show an ER-like (ConA)
  stain in ch3 instead of caspase. In week 9, Control F12 and G12 show the same.
- **Edge and corner wells** (row H, columns 1 and 12) lose cells more often.
- **Out-of-focus fields** come from the microscope's autofocus. A low median nucleus solidity (below about 0.85)
  marks them well: sharp fields score at least 0.88.
