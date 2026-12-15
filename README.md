<p align="center">
  <img src="assets/brand/header-green-wink.png" width="392" alt="BioFigWink">
</p>
<p align="center">
  <a href="README.zh-CN.md">简体中文</a>&nbsp;&nbsp;
  <a href="#quick-start">Quick start</a>&nbsp;&nbsp;
  <a href="examples/v3/README.md">Figure gallery</a>&nbsp;&nbsp;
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

Give your AI assistant the data, the experimental design and the question your figure should answer. BioFigWink helps it choose a view, check the units of observation and export PNG, SVG and PDF files with a caption at manuscript size.

[**v3.0.0**](https://github.com/Helkooo-del/BioFigWink/releases/tag/v3.0.0)　[Skill ZIP](https://github.com/Helkooo-del/BioFigWink/releases/download/v3.0.0/BioFigWink-3.0.0-skill.zip)　[Portable prompts](https://github.com/Helkooo-del/BioFigWink/releases/download/v3.0.0/BioFigWink-3.0.0-portable.zip)　[Editable figures](https://github.com/Helkooo-del/BioFigWink/releases/download/v3.0.0/BioFigWink-3.0.0-Figures.zip)　[Checksums](https://github.com/Helkooo-del/BioFigWink/releases/download/v3.0.0/SHA256SUMS.txt)

**Which kidney cell types express these four genes?**

[![Kidney cell identities, matched expression maps and marker matrix](examples/v3/KidneyAtlas.png)](examples/v3/README.md#kidney-cell-atlas)

The same 172,847 nuclei from [Lake et al., Nature (2023)](https://doi.org/10.1038/s41586-023-05769-3) appear across 16 classes. The four expression maps share UMAP coordinates. Dot area shows the fraction detected. Color shows mean expression including zeros.

**One finding in a graphical abstract**

<img src="examples/v3/Overview.png" width="615" alt="CRISPLD2 knockdown and IL6 and IL8 induction in airway smooth muscle cells">

In IL-1β-stimulated airway smooth muscle cells, CRISPLD2 knockdown increased IL6 and IL8 mRNA induction relative to the non-targeting control. [Himes et al.](https://doi.org/10.1371/journal.pone.0099625)　[Evidence and runnable job](biofigwink/references/overview-example)

[Browse all 15 figures](examples/v3/README.md)　[Choose a view](biofigwink/references/release.md)　[Explore the view index](biofigwink/references/view-index.json)

## Quick start

Choose from 50 reading tasks and 153 views. Assemble imported panels, verify labels at print size and freeze completed figures. The [original workflow](biofigwink/references/pipeline.md) remains available for archived projects.

[Skill folder](biofigwink/SKILL.md)　[Portable prompts](portable/README.md)　[Dependencies](DEPENDENCIES.md)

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
python biofigwink/scripts/render.py examples/geo/paired-v3.json geo-output
python biofigwink/scripts/render.py biofigwink/references/overview-example/job.json abstract-output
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

Paired measurements can show the original levels or the change for each unit. For longitudinal data, check the observation times, experimental units and missing visits before choosing individual paths, group means or an availability matrix. The [view index](biofigwink/references/view-index.json) lists each question and the data it requires. All 153 views ran locally with two different inputs each, for 306 renders.

The [literature index](biofigwink/references/atlas.md) spans 1,000 papers in 26 journals. Of the [1,100 figure readings](biofigwink/references/readings.json), 14 have explicit links to rendering rules, 1,044 serve as design comparisons and 42 await clarification. The public index includes observations and source identifiers only.

## From one figure to a manuscript

![A developmental timeline with immunoblots, R-generated expression curves and phenotype measurements](examples/v3/Development.png)

The blot strips, R plots and phenotype measurements come from one study. Resizing the companion figure left the main figure and the frozen supplement unchanged. [Brunner et al.](https://doi.org/10.5281/zenodo.20787133) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Companion and supplement](examples/v3/README.md#companion-figure)

- [Panel assembly and revision](biofigwink/references/release.md) supports PDFs with embedded fonts, standalone static SVGs and raster images. Imported plate assembly requires a separate PyMuPDF installation.
- [Prism](biofigwink/references/prism.md) checks table values, axis labels and template leftovers. In the v3 test, four pairs matched but stale graph labels triggered a hold.
- [Origin](biofigwink/references/alpha2.md#origin) handoff checks covered 62 means in two worksheets. Native project execution requires a licensed installation and was not tested for this release.

## Checks and limits

<a href="https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml"><img src="https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml/badge.svg?branch=main" alt="Figure checks"></a>

- **Development checks.** The current update passed 205 local Python tests and four offline instruction checks. [CI runs](https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml) report platform-specific results. [Earlier real-data exercises](benchmarks/real/README.md) document export and revision checks.
- **Literature review.** A second AI session rechecked each of 100 sampled papers. The library flags 42 readings from 39 papers for source discrepancies or unclear definitions. Check the original panel before borrowing its design.
- **First drafts.** A three-task pilot with one reader identified redundant colour keys in fluorescence panels. Review channel labels at final size. The pilot provides no general ranking. [Reader protocol](benchmarks/reader/README.md)
- **Privacy.** Python rendering runs locally after setup. Inspect reports for paths and identifiers before sharing. Scientific interpretation and final visual approval remain with the researcher.

[Example configurations](examples/jobs/README.md)　[Python tools](biofigwink/references/tools.md)　[Journal checks](biofigwink/references/journal-specs.md)　[Dependencies](DEPENDENCIES.md)　[Changes](CHANGELOG.md)　[Contributing](CONTRIBUTING.md)
