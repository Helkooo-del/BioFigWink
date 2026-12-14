# BioFigWink

[中文](README.zh-CN.md)   [Figure gallery](examples/README.md)   [MIT license](LICENSE)

**Scientific figures from the data up.** Portable AI instructions, a Codex skill and standalone Python tools for choosing a plot, arranging panels and checking the exported files. Designed for researchers who want to keep control of the evidence and edit the result.

[Download 1.0.0](https://github.com/Helkooo-del/BioFigWink/releases/tag/v1.0.0)　[Quick start and revisions](CHANGELOG.md)　[14 plot configurations](examples/jobs/README.md)　[AI setup by environment](portable/README.md)

[Seven figures from public data](examples/atlas/README.md) with sources, processing steps and full legends.

## Use BioFigWink in your environment

- **Chat** — paste [Lite](portable/BioFigWink-Lite.en.md) or attach [Universal](portable/BioFigWink-Universal.en.md) with your task. Without execution, ask for runnable code and a caption. File access and rendering depend on your host.
- **Codex** — install the [skill](biofigwink/) below. Use `$biofigwink` to invoke it.
- **Python** — with dependencies and Arial installed, run the paired example below from the repository root. Choose a fresh output folder.

```bash
python biofigwink/scripts/render.py examples/geo/paired.json geo-output
```

Set `kind` to `auto` after assigning column roles. The renderer can choose a layout, adapt colors from the [reference list](biofigwink/references/panels.json) and reflow microscopy panels to preserve native resolution.

## What has been tested

[29 public-data cases in 12 areas](benchmarks/real/README.md) produced 58 figures at 85 and 174 mm. In three manuscript projects we changed only Fig2, checked untouched exports byte for byte and reflowed each set at 89 mm. [Earlier pilot](benchmarks/pilot/README.md) and [software checks](https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml).

The [project tool](biofigwink/references/advanced.md) locks input hashes, units encoded in the configuration, group colors and captions across revisions. [Journal checks](biofigwink/references/journal-specs.md) are partial. The portable prompts include Qwen and DeepSeek workflows. Model inference and independent blind evaluation remain untested.

### Fluorescence microscopy

![Fluorescence microscopy](examples/atlas/microscopy.png)

MCF7 and A549 cells at two TNF-α concentrations. Full fields, boxed details and single channels. Images by Ilya Ravkin, [BBBC014v1](https://bbbc.broadinstitute.org/BBBC014), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Cropped, pseudocolored and annotated.

### Spatial transcriptomics

![Spatial transcriptomics](examples/atlas/spatial.png)

One coronal mouse brain section and 2,702 spots. Cropped H&E and expression maps from [10x Genomics](https://www.10xgenomics.com/datasets/mouse-brain-section-coronal-1-standard-1-1-0), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Real data from GEO

![Paired RNA-seq data in Prism and Matplotlib](examples/geo.png)

**Four airway smooth muscle cell lines, eight libraries.** Native Prism export on the left, independent Matplotlib rendering on the right. Both use identical CPM values and axis limits. Three control values overlap. [Data, scripts and methods](examples/geo/README.md)

Prism is optional and requires a licensed Windows installation. The [Prism bridge](biofigwink/references/prism.md) reopens a saved paired project and checks both condition labels and every value. Bring your own project template.

## What it checks

- **Observations** — missing values, repeated IDs, incomplete pairing, overplotting and discrepancies between source coordinates and plotted points.
- **Design** — choose the biological unit, compare layouts, and review annotations at the final physical size. The skill guides these decisions. The Python functions provide measurements and warnings.
- **Export** — fixed-size PNG, SVG and PDF, embedded PDF font streams, editable text, grayscale and color-vision previews, and JSON review records.

## Install the skill

Clone the repository and copy the inner [biofigwink](biofigwink/) directory into your Codex skills folder. Keep existing customizations separate. Install Python dependencies in the environment used for plotting. The instructions inside the skill are in Chinese. Ask for responses in your preferred language.

```bash
git clone https://github.com/Helkooo-del/BioFigWink.git
cd BioFigWink
python -m pip install -r biofigwink/requirements.txt
```

For the default skill location on macOS or Linux, run `mkdir -p ~/.codex/skills && cp -R biofigwink ~/.codex/skills/`. In Windows PowerShell, run `New-Item -ItemType Directory -Force "$HOME/.codex/skills" | Out-Null` then `Copy-Item -Recurse biofigwink "$HOME/.codex/skills/"`. Restart Codex if needed.

Try this prompt with the included [real paired data](examples/geo/GSE52778.csv).

> $biofigwink Plot CRISPLD2 CPM from examples/geo/GSE52778.csv. Match samples by cell and show both dex conditions. Check the overlapping controls at single-column size.

## More figures

### Structural biology

![Structural biology](examples/atlas/hemoglobin.png)

The deoxyhemoglobin tetramer and a heme pocket from [PDB 4HHB](https://www.rcsb.org/structure/4HHB).

### Single-cell immunology

![Single-cell immunology](examples/atlas/pbmc.png)

2,638 cells from one donor, matched by barcode to raw UMI counts for 16 markers. [10x Genomics PBMC3k](https://www.10xgenomics.com/datasets/3-k-pbm-cs-from-a-healthy-donor-1-standard-1-0-0), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with Scanpy annotations.

### Paired RNA sequencing

![Paired RNA sequencing](examples/atlas/airway.png)

Dexamethasone response in four paired cell lines from GSE52778.

### Ecology

![Ecology](examples/atlas/penguins.png)

Bill and flipper measurements with species-specific distributions for 342 Palmer penguins.

### Plant physiology

![Plant physiology](examples/atlas/grass.png)

Twelve plants at seven ambient carbon dioxide concentrations.

## Reproduce the examples

[Public data, full legends and commands](examples/atlas/README.md)　[Offline software tests](examples/README.md)

## Scope and privacy

Python tools run offline after installation. Literature lookup by an agent requires access to the selected sources. QC reports may contain paths and labels. Inspect them before sharing. Automated checks cannot establish biological validity, select a statistical test or guarantee publication.

[Skill instructions](biofigwink/SKILL.md)  [Python interfaces](biofigwink/references/tools.md)  [Dependency notes](DEPENDENCIES.md)  [Contributing](CONTRIBUTING.md)
