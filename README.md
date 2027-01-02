<p align="center">
  <img src="assets/brand/header-green-wink.png" width="320" alt="BioFigWink">
</p>

<p align="center"><strong>Turn biological data and experimental designs into editable figures you can verify.</strong></p>

<p align="center">
  <a href="README.zh-CN.md">简体中文</a>&nbsp;&nbsp;
  <a href="#quick-start">Quick start</a>&nbsp;&nbsp;
  <a href="examples/v5/README.md">Gallery</a>&nbsp;&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/releases/latest">Latest release</a>
</p>

<p align="center">
  <a href="https://github.com/Helkooo-del/BioFigWink/stargazers"><img src="https://img.shields.io/github/stars/Helkooo-del/BioFigWink?style=flat&amp;color=efba39&amp;label=stars" alt="GitHub stars"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/releases"><img src="https://img.shields.io/github/downloads/Helkooo-del/BioFigWink/total?style=flat&amp;color=56c68e&amp;label=downloads" alt="Release asset downloads across all versions"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/releases/latest"><img src="https://img.shields.io/github/v/release/Helkooo-del/BioFigWink?style=flat&amp;color=5d62ef&amp;label=release&amp;logo=github" alt="Latest release"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/blob/main/LICENSE"><img src="https://img.shields.io/github/license/Helkooo-del/BioFigWink?style=flat&amp;color=78ad32&amp;label=license" alt="License"></a>
</p>

An average can hide a paired response. A tidy grid can make the most important comparison hard to see. Give **BioFigWink** your measurements, study design and question. The skill guides an AI assistant through the choice of evidence, layout and export.

- **Start with the experiment.** Keep subject IDs, repeated measures, missing visits and denominators explicit.
- **Choose the layout at print size.** Compare alternative arrangements without changing the analysis.
- **Use Python or R.** Create original layouts in Python or reopen native ggplot2 objects for 24 supported operations.
- **Learn from published figures.** Explore [41 annotated panel studies](biofigwink/references/cns_atlas.json) from Cell, Nature and Science.
- **Check the final files.** Compare supported marks with the source table, then review scientific meaning, visual clarity and production quality separately.

**[Get v5.0.0](https://github.com/Helkooo-del/BioFigWink/releases/tag/v5.0.0)** / [Skill](https://github.com/Helkooo-del/BioFigWink/releases/download/v5.0.0/BioFigWink-5.0.0-skill.zip) / [Portable prompts](https://github.com/Helkooo-del/BioFigWink/releases/download/v5.0.0/BioFigWink-5.0.0-portable.zip) / [Editable figures](https://github.com/Helkooo-del/BioFigWink/releases/download/v5.0.0/BioFigWink-5.0.0-Figures.zip) / [Source](https://github.com/Helkooo-del/BioFigWink/releases/download/v5.0.0/BioFigWink-5.0.0-source.zip)

## One dataset, two ways to read it

> We measured rear width and carapace width in 200 rock crabs. How do absolute size and relative width vary by sex and colour morph?

[![Two scatter plots and a distribution of individual width ratios](examples/v5/Crabs.png)](examples/v5/Crabs.svg)

The first two panels share the same scales. The third shows the ratio for each animal. Circles and triangles distinguish the colour morphs even in grayscale. [Data and code](examples/v5/README.md) / [Editable SVG](examples/v5/Crabs.svg) / [PDF](examples/v5/Crabs.pdf)

## Quick start

**Codex.** Extract the skill ZIP and place the inner `biofigwink` folder in `~/.codex/skills/`. Keep any customized copy separately. Start a new session, attach [expression.csv](examples/v5/expression.csv) and try this prompt.

> $biofigwink We measured CRISPLD2 expression in four airway smooth muscle cell lines with and without dexamethasone. Show the change in each line. Did all four respond in the same direction?

**Other assistants.** Paste [Lite](portable/BioFigWink-Lite.en.md) or attach [Universal](portable/BioFigWink-Universal.en.md). The [portable guide](portable/README.md) explains which steps require code execution or image inspection.

**Run the example locally.** Use Python 3.11 or 3.12 with Arial installed. The repository contains the [request](examples/v5/request.json) and the table.

```bash
git clone --branch v5.0.0 --depth 1 https://github.com/Helkooo-del/BioFigWink.git
cd BioFigWink
python -m pip install -r biofigwink/requirements.txt
python biofigwink/scripts/studio.py render examples/v5/request.json airway-output
```

<a href="examples/v5/Airway.svg"><img src="examples/v5/Airway.png" width="340" alt="Four matched cell lines with higher expression under dexamethasone"></a>

Expression increased in every line. The renderer checks all eight endpoints in the exported SVG against the GSE52778 table. Open `airway-output/figure.pdf` to inspect the result. Use a fresh output directory for each run. [Source study](https://doi.org/10.1371/journal.pone.0099625)

## More examples

**Plant gas exchange.** Thin lines follow individual plants. The mean curves show a wider treatment gap in the Mississippi population at higher concentrations.

[![Plant responses with shared axes for the two populations](examples/v5/Uptake.png)](examples/v5/Uptake.svg)

**Longitudinal measurements in R.** The three panels preserve the actual observation days and a common weight scale. The example reopens the R object to check 176 records.

[![Weights of 16 rats across eleven dates](examples/v5/Growth.png)](examples/v5/Growth.svg)

[Rebuild the gallery](examples/v5/README.md) / [Earlier single-cell examples](examples/v3/README.md#kidney-cell-atlas) / [Graphical abstracts](biofigwink/references/ga-review.md) / [Earlier lab figures](examples/v4/README.md)

## How it works

The [view index](biofigwink/references/view-index.json) covers 153 views across 50 tasks. When a comparison calls for a different structure, the [custom layout API](biofigwink/scripts/figure_book.py) compares measurements supplied independently with the actual plotted objects. The [literature index](biofigwink/references/atlas.md) covers 1,000 papers. The 41 focal studies come from that library.

For a multi-panel paper, keep group identity consistent and freeze approved panels during revision. R and specialist applications require separate installations. Check the supported operations in the [R bridge](biofigwink/scripts/native_bridge.py), [native adapters](biofigwink/references/adapter.md) and [dependency notes](DEPENDENCIES.md).

## Checks and limits

[![Figure checks](https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml)

This release passed 296 tests locally. Coverage depends on the operation and the marks bound to source values. Inspect the actual files and confirm the interpretation and target journal requirements. Check reports for paths and sample IDs before sharing.

[Workflow](biofigwink/SKILL.md) / [Design and review](biofigwink/references/visual-reasoning.md) / [Journal checks](biofigwink/references/journal-specs.md) / [Changes](CHANGELOG.md) / [Contributing](CONTRIBUTING.md) / [Brand](assets/brand/README.md) / [MIT license](LICENSE)
