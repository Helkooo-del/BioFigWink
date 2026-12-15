<p align="center">
  <img src="assets/brand/header-green-wink.png" width="392" alt="BioFigWink">
</p>
<p align="center">
  <a href="README.zh-CN.md">简体中文</a>&nbsp;&nbsp;
  <a href="#quick-start">Quick start</a>&nbsp;&nbsp;
  <a href="examples/atlas/README.md">Figure gallery</a>&nbsp;&nbsp;
  <a href="biofigwink/references/art-direction.md">Design guide</a>&nbsp;&nbsp;
  <a href="assets/brand/README.md">Brand</a>&nbsp;&nbsp;
  <a href="LICENSE">MIT license</a>
</p>
<p align="center">
  <a href="https://github.com/Helkooo-del/BioFigWink/stargazers"><img src="https://img.shields.io/github/stars/Helkooo-del/BioFigWink?style=flat&amp;color=efba39&amp;label=stars" alt="GitHub stars"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/releases"><img src="https://img.shields.io/github/downloads/Helkooo-del/BioFigWink/total?style=flat&amp;color=56c68e&amp;label=downloads" alt="Release asset downloads across all versions"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/releases/latest"><img src="https://img.shields.io/github/v/release/Helkooo-del/BioFigWink?style=flat&amp;color=5d62ef&amp;label=release" alt="Latest release"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/blob/main/LICENSE"><img src="https://img.shields.io/github/license/Helkooo-del/BioFigWink?style=flat&amp;color=78ad32&amp;label=license" alt="License"></a>
</p>

Give your assistant the data, the experimental design and the comparison that matters. BioFigWink guides it through choosing a plot, consulting published figures, checking the data and exporting editable SVG and PDF files at manuscript size.

**[BioFigWink v2.0.0](https://github.com/Helkooo-del/BioFigWink/releases/tag/v2.0.0)**　[Download three editable figures](https://github.com/Helkooo-del/BioFigWink/releases/download/v2.0.0/BioFigWink-2.0.0-Figures.zip)　[Captions and configurations](examples/v2/README.md)

**Where do four markers appear in the adult human kidney?**

![Kidney UMAP, four aligned expression maps and an 18-gene marker matrix](examples/v2/Kidney.png)

The same 172,847 nuclei appear across 16 classes. Dot area shows detection frequency and color shows mean expression. [Lake et al., Nature (2023)](https://doi.org/10.1038/s41586-023-05769-3). [Monochrome class key](examples/v2/locator.png)　[Separate six-gene example and data source](examples/kidney/README.md)

![Growth trajectories, individual endpoints and missing measurements](examples/v2/Growth.png)

The [ChickWeight study](https://stat.ethz.ch/R-manual/R-devel/library/datasets/html/ChickWeight.html) records 578 weights from 50 chicks on four diets. Compare the daily means with individual masses at day 21. Grey cells indicate missing measurements.

![Fluorescence microscopy with raw intensity profiles](examples/v2/Imaging.png)

Each channel uses the same display limits across MCF7 and A549 conditions. Profiles show mean raw intensity per pixel column. Cropped, pseudocolored and merged from [BBBC014, Ilya Ravkin](https://bbbc.broadinstitute.org/BBBC014), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).

> At which substrate concentration do the treated and untreated reaction rates differ most?

![Two panels show reaction rates and the difference between condition means at six substrate concentrations](examples/kinetics/kinetics-180.png)

The gap peaks at **0.56 ppm** among the measured concentrations. The first panel keeps all 23 readings and the true concentration spacing. The second shows the difference directly. [Reproduce both widths](examples/kinetics/README.md) or [view the single-column figure](examples/kinetics/kinetics-89.png).

## Quick start

v2.0.0 supports [nine experimental designs and 13 views](biofigwink/references/pipeline.md). Revise a panel label or layout while checking the source files and numerical results.

**[Download v2.0.0](https://github.com/Helkooo-del/BioFigWink/releases/tag/v2.0.0)**　[Skill ZIP](https://github.com/Helkooo-del/BioFigWink/releases/download/v2.0.0/BioFigWink-2.0.0-skill.zip)　[Portable ZIP](https://github.com/Helkooo-del/BioFigWink/releases/download/v2.0.0/BioFigWink-2.0.0-portable.zip)　[Full source with examples](https://github.com/Helkooo-del/BioFigWink/archive/refs/tags/v2.0.0.zip)

| Environment | How to start |
| --- | --- |
| Codex | Install the inner [biofigwink](biofigwink/) folder in your skills directory. Invoke `$biofigwink` with your data and question. |
| Other assistants | Paste [Lite](portable/BioFigWink-Lite.en.md) or attach [Universal](portable/BioFigWink-Universal.en.md). [Choose by tool access](portable/README.md). |
| Python | Run the example below with Arial installed. The repository includes the input table and configuration. |

```bash
git clone https://github.com/Helkooo-del/BioFigWink.git
cd BioFigWink
python -m pip install -r biofigwink/requirements.txt
python biofigwink/scripts/doctor.py
python biofigwink/scripts/render.py examples/geo/paired.json geo-output
```

Open `geo-output/figure.pdf` to check the four matched cell lines. The folder also contains a PNG, an editable SVG, a caption and check reports. Use a fresh output folder for a second run.

<details>
<summary>Install the skill in Codex</summary>

From the repository root, copy the folder with the command for your system. Back up any local customizations first.

**macOS or Linux**

```bash
mkdir -p ~/.codex/skills
cp -R biofigwink ~/.codex/skills/
```

**Windows PowerShell**

```powershell
New-Item -ItemType Directory -Force "$HOME/.codex/skills" | Out-Null
Copy-Item -Recurse biofigwink "$HOME/.codex/skills/"
```

Restart Codex if needed. Try this with the [included table](examples/geo/GSE52778.csv).

> $biofigwink Each of four airway cell lines was measured under control and dexamethasone treatment. Use examples/geo/GSE52778.csv to show how CRISPLD2 expression changes within each line.

</details>

## How the assistant chooses a figure

The current [decision guide](biofigwink/references/routing.md) covers **23 reader questions across 20 experimental designs**. For example, paired measurements can show absolute levels, within-subject changes or both. A time course needs meaningful connections and visible gaps. A microscopy panel needs aligned fields and consistent channel ranges.

The [literature index](biofigwink/references/atlas.md) covers **1,000 papers in 26 journals**. Each of the 1,100 indexed figures has a [focused reading](biofigwink/references/readings.json) of a panel or panel group. Notes cover colour roles, layout, experimental units and limits on reuse. The reference library contains no journal images or full captions.

```bash
python biofigwink/scripts/decide.py dose response --width-mm 89
python biofigwink/scripts/evidence.py --design spatial --terms Visium --limit 2
```

The first command returns a design recommendation, examples and checks. The second retrieves observations for related panels. The assistant still needs to check the source and choose a suitable analysis. [See the design rules and their sources](biofigwink/references/art-direction.md).

## Figures from public data

### Single-cell immunology

![UMAP of peripheral blood immune cells and expression of 16 markers in eight cell populations](examples/atlas/pbmc.png)

The two panels use the same 2,638 cells from one donor. The UMAP preserves eight Scanpy annotations. Dot area encodes the fraction of cells expressing a gene. Colour encodes mean log-normalized expression, including zeros. [10x Genomics PBMC3k](https://www.10xgenomics.com/datasets/3-k-pbm-cs-from-a-healthy-donor-1-standard-1-0-0), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Methods](examples/atlas/README.md)

### Fluorescence microscopy

![MCF7 and A549 fields with matched DAPI, NF-κB and merged crops](examples/atlas/microscopy-control-tnf.png)

Each cell line is shown without TNF-α (Control) and with 100 ng/mL TNF-α. White boxes identify the regions enlarged below. DAPI is blue and NF-κB is green throughout. Each condition shows one field. No physical calibration was provided. Images by Ilya Ravkin, [BBBC014v1](https://bbbc.broadinstitute.org/BBBC014), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). [Cropping, display ranges and pseudocolouring](examples/atlas/README.md#fluorescence-microscopy)

### Paired RNA sequencing in Prism and Python

![Native Prism and Matplotlib renderings of the same four paired airway cell lines](examples/geo.png)

Eight libraries from four matched cell lines in GSE52778. Native Prism and Matplotlib use the same CPM values and axis limits. Three controls nearly overlap. [Data and scripts](examples/geo/README.md)　[Prism bridge](biofigwink/references/prism.md)

Prism is optional. Native automation requires a licensed Windows installation and a compatible project template.

### Spatial transcriptomics

![Mouse brain histology and three expression maps sharing the same tissue orientation](examples/atlas/spatial.png)

One coronal mouse brain section and 2,702 spots. Cropped H&E and expression maps from [10x Genomics](https://www.10xgenomics.com/datasets/mouse-brain-section-coronal-1-standard-1-1-0), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

[Structural biology](examples/atlas/hemoglobin.png)　[Ecology](examples/atlas/penguins.png)　[Plant physiology](examples/atlas/grass.png)　[Full legends and code](examples/atlas/README.md)

## Checks and limits

<a href="https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml"><img src="https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml/badge.svg?branch=main" alt="Figure checks"></a>

- **Development checks.** The current update passed 163 local Python tests and four offline instruction checks. [CI runs](https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml) report platform-specific results. [Earlier real-data exercises](benchmarks/real/README.md) document export and revision checks.
- **Literature review.** A second AI session rechecked each of 100 sampled papers. The library flags 42 readings from 39 papers for source discrepancies or unclear definitions. Check the original panel before borrowing its design.
- **First drafts.** A three-task pilot with one reader identified redundant colour keys in fluorescence panels. Review channel labels at final size. The pilot provides no general ranking. [Reader protocol](benchmarks/reader/README.md)
- **Privacy.** Python rendering runs locally after setup. Inspect reports for paths and identifiers before sharing. Scientific interpretation and final visual approval remain with the researcher.

[Example configurations](examples/jobs/README.md)　[Python tools](biofigwink/references/tools.md)　[Journal checks](biofigwink/references/journal-specs.md)　[Dependencies](DEPENDENCIES.md)　[Changes](CHANGELOG.md)　[Contributing](CONTRIBUTING.md)
