# H2AX / 53BP1 etoposide dose plates

Three 96-well plates of RPE-1 cells, imaged September 2026, to quantify DNA-damage foci (γH2AX and 53BP1) across
an etoposide dose series and to check the antibody dilutions. The pipeline segments nuclei on Hoechst, finds foci
of each marker inside them, and measures every nucleus.

## Data

One ZIP (`20260912_ANL_Week1_3DosePlates.zip`, about 102 GB) holds three Opera Phenix acquisitions, one per plate:

```text
20260912_ANL_Week1_3DosePlates/
  20260911_20x_ANL_CellPainting_RPE-1_DosePlates_P1_H2Ax__2026-09-11T16_40_58-Measurement 1/Images/
  20260911_20x_ANL_CellPainting_RPE-1_DosePlates_P2_53BP1__2026-09-11T18_29_42-Measurement 1/Images/
  20260911_20x_ANL_CellPainting_RPE-1_DosePlates_P3_Both__2026-09-11T20_18_34-Measurement 1/Images/
```

Folder names contain a space (`Measurement 1`); the scripts quote every path. Each plate has 24,192 TIFFs:
96 wells × 4 fields (`f01`–`f04`). Fluorescent channels 4–9 have 10 planes (`p01`–`p10`); channel 1 is `p10` only
and channels 2–3 are `p01` only. File names: `r01c02f03p07-ch9sk1fk1fl1.tiff`.

## Plate design

All three plates share the well geometry. The stain is constant across a row pair:

| Rows | P1 | P2 | P3 |
|---|---|---|---|
| A–B | Nuclear stain only | Nuclear stain only | Nuclear stain only |
| C–D | H2AX 488, 1:50 | 53BP1 641, 1:50 | H2AX 488 + 53BP1 641, 1:50 |
| E–F | H2AX 488, 1:100 | 53BP1 641, 1:100 | H2AX 488 + 53BP1 641, 1:100 |
| G–H | H2AX 488, 1:500 | 53BP1 641, 1:500 | H2AX 488 + 53BP1 641, 1:500 |

Inside every row pair, three columns per condition:

| Columns | 1–3 | 4–6 | 7–9 | 10–12 |
|---|---|---|---|---|
| Odd row (A, C, E, G) | 0 µM negative control (`Neg C 0uM`) | 0.1% DMSO | 1.5% DMSO | etoposide 0.1 µM |
| Even row (B, D, F, H) | etoposide 1 µM | 10 µM | 50 µM | 100 µM |

So each condition has 3 wells per stain block. Labels follow the plate map spreadsheet (`H2Ax 53BP1.xlsx`), which
overrides the instrument's assay XML in two places: the DMSO wells in columns 4–9 are percent DMSO vehicle, not a
µM series, and column 9 of the odd rows is 1.5% DMSO although the XML calls it etoposide.

[`layouts/well_layout.csv`](layouts/well_layout.csv) has one row per plate and well (288 rows): `plate_id`,
`well_rc` (as in file names, `r03c04`), `well_name` (`C04`), `row`, `col`, `stain`, `compound`, `concentration`,
`concentration_unit`, `treatment_label` (e.g. `Neg C 0uM`, `10uM E`, `0.1% DMSO`), `cell_type`,
`dmso_nonzero_concentration`, `layout_override`, and `acquisition_relpath` (the plate's folder inside the extract).

## Channel map

| Ch | Instrument name | Role | In the pipeline |
|---:|---|---|---|
| 1 | Digital Phase Contrast | label-free, `p10` only | not used |
| 2, 3 | Brightfield (AI) lower / upper | label-free, `p01` only | not used |
| 4 | PhenoVue Hoechst 33342 | nuclear DNA | `OrigDNA` → nuclei |
| 5 | PhenoVue Fluor 488 | γH2AX on P1 and P3 | `OrigCh5` |
| 6, 7, 8 | 512 nucleic acid, Fluor 568, Fluor 555 | imaged, not stained for this assay | not used |
| 9 | PhenoVue 641 "Mito" preset | 53BP1 on P2 and P3 (the instrument name is only a preset) | `OrigCh9` |

Images are named by channel (`Ch5`, `Ch9`), not antibody, because channel 5 carries H2AX only on P1/P3 and channel 9
carries 53BP1 only on P2/P3. On the other plate the channel is measured anyway and serves as a no-antibody control.

## Pipeline (`pipelines/doseplates.cppipe`, 35 modules)

- **Input**: `LoadData`, one row per field, all channels at one plane: **`p03`**. Plane 3 was chosen on 48 review
  sites (the median Hoechst focus peak; sites split across planes 2–4). No max projection.
- **Illumination**: per-image background subtraction (see the top-level README) on DNA, Ch5 and Ch9.
- **Nuclei**: `IdentifyPrimaryObjects` on `CorrDNA`, minimum cross-entropy, 15–90 px, border nuclei discarded.
- **Foci**, separately for Ch5 and Ch9: `EnhanceOrSuppressFeatures` (Speckles, feature size 5 px) →
  `MaskImage` (inside nuclei) → `IdentifyPrimaryObjects` `FociCh5` / `FociCh9`, 1–12 px, **one manual threshold for
  the whole experiment** (ch5 **0.00539**, ch9 **0.00241**, on the enhanced image, 0–1 scale), declumped by
  intensity → `RelateObjects` to nuclei (foci count per nucleus plus per-nucleus means of foci measurements).
- **Colocalization**: `MaskObjects` keeps the Ch5 foci that overlap a Ch9 focus (`FociColoc`), related to nuclei;
  `MeasureColocalization` Ch5 vs Ch9 inside nuclei. Meaningful on P3 only.
- **Measurements** on nuclei (and intensity/shape on foci): see the top-level README.
- **Output**: `Image.csv`, `Nuclei.csv`, `FociCh5.csv`, `FociCh9.csv`, `FociColoc.csv`, `Experiment.csv`; label masks
  `masks/<Plate>_<WellRC>_f<Field>_{Nuclei,FociCh5,FociCh9}Labels.tiff`.

`pipelines/pilot_pass1.cppipe` is the same pipeline plus `SaveImages` of the in-nucleus enhanced images
(`enhanced/*_NucEnhCh5.tiff`, `*_NucEnhCh9.tiff`, 32-bit). It is used once, to choose the foci thresholds; its own
threshold values (0.01) are placeholders.

### How the foci thresholds were chosen

`scripts/choose_foci_threshold.py`, on the pilot run of `pilot_pass1.cppipe` (72 fields): the base value is the 99.9th
percentile of in-nucleus enhanced pixels in wells without that antibody (nuclear-stain-only rows on all plates, plus
P2 for ch5 and P1 for ch9; etoposide below 100 µM), so at most 0.1% of no-antibody nuclear pixels pass. That gave
0.00719 (ch5) and 0.00121 (ch9). The script then simulates the foci call at 0.5–3× the base value and prints
mean foci per nucleus by plate, stain block and dose. From that grid, **0.75× base for ch5 (0.00539)** and
**2× base for ch9 (0.00241)** were kept.

## Running it

From the repo root, with the env active and `config.sh` in place:

```bash
# 1. LoadData CSVs straight from the raw TIFFs (nothing is copied). Checks that every file exists.
python h2ax_53bp1_doseplates/scripts/make_loaddata.py \
    --images-root /path/to/20260912_ANL_Week1_3DosePlates --out loaddata/doseplates
#    -> loaddata_P1.csv, loaddata_P2.csv, loaddata_P3.csv (384 fields each), loaddata_pilot.csv (72 fields)

# 2. Optional: redo the threshold choice.
CHUNK=8 bash common/submit.sh h2ax_53bp1_doseplates/pipelines/pilot_pass1.cppipe runs/doseplates_pilot \
    loaddata/doseplates/loaddata_pilot.csv
python h2ax_53bp1_doseplates/scripts/choose_foci_threshold.py \
    --run runs/doseplates_pilot/loaddata_pilot --loaddata loaddata/doseplates/loaddata_pilot.csv
python h2ax_53bp1_doseplates/scripts/set_foci_thresholds.py \
    h2ax_53bp1_doseplates/pipelines/doseplates.cppipe --ch5 <value> --ch9 <value>

# 3. Full run: 3 arrays x 16 tasks of 24 fields, about 8 min per task.
bash common/submit.sh h2ax_53bp1_doseplates/pipelines/doseplates.cppipe runs/doseplates \
    loaddata/doseplates/loaddata_P{1,2,3}.csv
python common/merge_chunks.py runs/doseplates/loaddata_P{1,2,3}
```

`set_foci_thresholds.py` with no `--ch5/--ch9` prints the current values.

## Reading the output

Per nucleus, in `Nuclei.csv`:

- foci count: `Children_FociCh5_Count`, `Children_FociCh9_Count`, `Children_FociColoc_Count`
- foci area fraction: `Mean_FociCh5_AreaShape_Area × Children_FociCh5_Count / AreaShape_Area`
- nuclear intensity: `Intensity_MeanIntensity_CorrCh5`, `Intensity_IntegratedIntensity_CorrCh5` (same for Ch9)

Rules used for the September 2026 summaries:

- **Dose endpoint**: foci per nucleus; well value = median over its nuclei. Nucleus-level calls, not brightness.
- **Positive nucleus**: foci count > max(1, 95th percentile of foci counts in the nuclear-stain-only, 0 µM nuclei of
  the same plate). P1 `r02c12` (etoposide 100 µM in a nuclear-stain-only row) is bright in ch5 and is not part of
  that reference.
- **Pan-nuclear H2AX**: at high etoposide doses H2AX fills the whole nucleus and the foci call breaks it into
  fragments, so foci counts can fall while damage rises. A nucleus with `Intensity_MedianIntensity_CorrCh5 ≥ 0.03`
  is flagged pan-nuclear. 53BP1 never fills the nucleus, so it has no such rule.
- **Antibody naming**: ch5 is H2AX only on P1/P3 and ch9 is 53BP1 only on P2/P3. On the other plate those channels
  are no-antibody controls.
- **Normalization**: within plate and antibody dilution, to the 0 µM wells (median / MAD). The percent-DMSO wells and
  the nuclear-stain-only wells are not in that reference. No batch correction across P1–P3: they carry different
  antibodies.
