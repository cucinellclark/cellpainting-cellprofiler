# CellProfiler pipelines for RPE-1 Cell Painting

CellProfiler 4.2 pipelines and the scripts that feed them and run them on a SLURM cluster, for two RPE-1 imaging
studies on an Opera Phenix (20x water, 2x binning, 1080 x 1080 px, 0.593 µm/px):

| Folder | Study | Pipelines |
|---|---|---|
| [`h2ax_53bp1_doseplates/`](h2ax_53bp1_doseplates/) | DNA-damage dose plates P1–P3: etoposide series, H2AX and 53BP1 foci | `pilot_pass1.cppipe`, `doseplates.cppipe` |
| [`cdkn1a_knockout/`](cdkn1a_knockout/) | CDKN1A (p21) knockout vs wild type, full Cell Painting, weeks 1–9 of chronic low-dose radiation plus a compound plate | `original_cp.cppipe`, `caspase.cppipe` |

Each study folder has its own README: the assay, the channel map, what the pipeline does, and how to run it.

The `.cppipe` files are the source of truth. Open them in the CellProfiler GUI (4.2.x) to inspect or change a
module, and save them back in place.

## Repository layout

```text
environment.yml          conda env: CellProfiler 4.2.8.1 + pandas, tifffile, imagecodecs
config.example.sh        copy to config.sh: conda location, env name, extra sbatch options
common/
  submit.sh              run a pipeline over LoadData CSVs as chained SLURM arrays
  run_chunk.sbatch       one array task = CellProfiler on N consecutive fields
  merge_chunks.py        join per-chunk CellProfiler CSVs into one table per object
h2ax_53bp1_doseplates/   pipelines/, layouts/, scripts/, README.md
cdkn1a_knockout/         pipelines/, layouts/, scripts/, README.md
```

## Setup

```bash
conda env create -f environment.yml          # env "cellprofiler"
cp config.example.sh config.sh               # then edit: CONDA_SH, CONDA_ENV, SBATCH_EXTRA (account/partition)
```

`config.sh` is git-ignored, so cluster-specific settings stay out of the repo.

## How a run works

1. A study script writes **LoadData CSVs**: one row per field (image site), with `FileName_Orig<Stain>` /
   `PathName_Orig<Stain>` columns and `Metadata_*` columns (plate, well, field, treatment …). The paths in them are
   absolute, so the CSVs work from anywhere but belong to the machine they were written on.
2. `common/submit.sh` runs a pipeline on those CSVs. Each CSV becomes one SLURM array; each task runs CellProfiler
   headless on `CHUNK` consecutive rows (`cellprofiler -c -r -p <pipeline> --data-file=<csv> -f <first> -l <last>`).
   Arrays run one after another, and at most `MAXRUN` tasks run at once.
   ```bash
   CHUNK=24 MAXRUN=5 bash common/submit.sh <pipeline.cppipe> <output dir> <loaddata.csv> [more.csv ...]
   ```
   Output: `<output dir>/<csv name>/chunk_NNN/` with CellProfiler's `Image.csv`, one CSV per object
   (`Nuclei.csv`, `Cells.csv`, …), label masks in `masks/`, and a `DONE` file when the task succeeded.
   SLURM logs go to `<output dir>/logs/`.
3. Join the chunks:
   ```bash
   python common/merge_chunks.py <output dir>/<csv name>
   ```
   Writes `merged/<Table>.csv.gz` and lists any chunk without `DONE`. Resubmit only those
   (`sbatch --array=<ids> …`, or rerun `submit.sh` into a fresh folder). `ImageNumber` counts rows of the whole
   LoadData CSV, so `(ImageNumber, ObjectNumber)` stays unique after the join.

Speed: about 20 s per field for the dose-plate pipeline, about 3.5 min per field for the full Cell Painting
pipeline (texture is most of it). Memory: 2 GB Java heap, 8 GB per task is plenty.

## Common to both studies

- Illumination: per-image background correction (`CorrectIlluminationCalculate` "Background", each image, block
  size 30, Gaussian smoothing 50; `CorrectIlluminationApply` "Subtract"), the same for every stain.
- Nuclei: `IdentifyPrimaryObjects` on the corrected Hoechst image, minimum cross-entropy threshold, 15–90 px
  diameter, nuclei touching the border discarded.
- Measurements: intensity, size/shape (with Zernike), texture (Haralick at 3 and 5 px, 256 grey levels),
  granularity (16 scales, radius 10, subsampling 0.5), correlation/Manders/overlap within objects, radial
  distribution (4 scaled bins), neighbours (nuclei within 40 and 80 px), area occupied, image quality, and 16-bit
  label masks; everything to CSV via `ExportToSpreadsheet` (image metadata added to every object table).

Developed and run with CellProfiler 4.2.8.1 (headless, conda), Python 3.9, numpy 1.24.
