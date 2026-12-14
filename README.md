# BioFigWink

[中文](README.zh-CN.md)　[Release 1.0.0](https://github.com/Helkooo-del/BioFigWink/releases/tag/v1.0.0)　[Public data gallery](examples/atlas/README.md)　[MIT license](LICENSE)

Create publication figures from biological data. BioFigWink uses the experimental design to choose a plot, draws on comparable papers for color and scale, and checks the result at its final print width. Export high-resolution PNG, editable SVG and PDF.

![UMAP of peripheral blood immune cells beside a dot plot of 16 marker genes](examples/atlas/pbmc.png)

**Single-cell immunology** — 2,638 cells from one donor. The UMAP retains eight Scanpy annotations. The dot plot matches the same barcodes to counts for 16 markers. Dot area shows the fraction of cells expressing each gene and color shows mean log expression. [10x Genomics PBMC3k](https://www.10xgenomics.com/datasets/3-k-pbm-cs-from-a-healthy-donor-1-standard-1-0-0), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Methods and legends](examples/atlas/README.md)

**Start with the scientific question** — Describe the structure of the data, the measurements and what the reader needs to learn. The [decision guide](biofigwink/references/decision-guide.md) matches these to [published panels](biofigwink/references/decisions.json) and compares alternatives. On main, the paired renderer supports absolute distributions, signed changes and linked observations. The assistant interprets the question and checks the references.

**On main, 200 research papers**　[Search the evidence index](biofigwink/references/atlas.md) covering 300 figures in 26 journals. The [decision table](biofigwink/references/decisions.json) covers 23 reader questions. [Compare internal drafts](biofigwink/scripts/drafts.py) for paired changes, microscopy and survival. Inspect each figure and caption before borrowing a design.

**Source-aware review on main** — [Compare editable SVG labels with CSV columns](biofigwink/references/brief.md). The renderer flags fixed doses, repeated interval summaries and sample identifiers for review. Check which identifiers readers need to follow a sample. The audit runs locally and leaves the artwork intact.

**On main** — [Check a draft brief](biofigwink/scripts/brief.py) before handoff to keep internal checks out of the drawing instructions. The [label placement guide](biofigwink/references/information-placement.md) compares panels from nine papers to decide what belongs in the artwork, caption, methods and source records. Use short group names when they identify a single treatment. Keep dose and time in the caption unless the comparison depends on them. Paired plots hide internal IDs by default. Blots can share a label across confirmed adjacent lanes. Survival plots export risk.csv by default. Set risk_table to inline for aligned on-figure counts. Use the main branch for these changes. The 1.0.0 downloads are unchanged.

## Choose your workflow

- **Codex** — [Download the skill](https://github.com/Helkooo-del/BioFigWink/releases/download/v1.0.0/BioFigWink-1.0.0-skill.zip), extract the `biofigwink` folder into your skills directory and install the Python requirements below. Invoke it with `$biofigwink`.
- **Other AI assistants** — [Download portable instructions](https://github.com/Helkooo-del/BioFigWink/releases/download/v1.0.0/BioFigWink-1.0.0-portable.zip) or paste [Lite](portable/BioFigWink-Lite.en.md). Choose a [workflow for your environment](portable/README.md) based on file, image and execution access.
- **Python** — [Download the full source](https://github.com/Helkooo-del/BioFigWink/archive/refs/tags/v1.0.0.zip) and open the extracted repository. With Arial installed, run the included GEO example. Use a fresh output folder for each run.

```bash
python -m pip install -r biofigwink/requirements.txt
python biofigwink/scripts/doctor.py
python biofigwink/scripts/render.py examples/geo/paired.json geo-output
```

Open `geo-output/figure.pdf` to check the four pairs and three closely spaced control values. Browse [14 example configurations](examples/jobs/README.md). Once you assign column roles, `kind=auto` can select pairs, traces, embeddings or fluorescence fields. The [ten specialized plots](biofigwink/references/advanced.md) use explicit types.

## Figures from public data

### Paired RNA sequencing in Prism and Python

![Paired RNA-seq data in Prism and Matplotlib](examples/geo.png)

**Four airway smooth muscle cell lines, eight libraries.** Native Prism export on the left, independent Matplotlib rendering on the right. Both use identical CPM values and axis limits. Three control values overlap. [Data, scripts and methods](examples/geo/README.md)

Prism is optional and requires a licensed Windows installation. The [Prism bridge](biofigwink/references/prism.md) reopens a saved paired project and checks both condition labels and every value. Bring your own project template.

### Fluorescence microscopy

![Fluorescence microscopy](examples/atlas/microscopy.png)

MCF7 and A549 cells at two TNF-α concentrations. Full fields, boxed details and single channels. Images by Ilya Ravkin, [BBBC014v1](https://bbbc.broadinstitute.org/BBBC014), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Cropped, pseudocolored and annotated.

### Spatial transcriptomics

![Spatial transcriptomics](examples/atlas/spatial.png)

One coronal mouse brain section and 2,702 spots. Cropped H&E and expression maps from [10x Genomics](https://www.10xgenomics.com/datasets/mouse-brain-section-coronal-1-standard-1-1-0), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Release evidence

- **Rendering** — [29 cases across 12 areas](benchmarks/real/README.md) produced 58 figures at 85 and 174 mm. Some tasks share study data.
- **Revisions** — [Three manuscript exercises](benchmarks/real/results/papers.jsonl) each used two main figures and a supplement. Changing only Fig2 left the six other figures byte-identical. We then verified inputs, key metrics and color mappings after reflowing all three sets at 89 mm.
- **Software** — [Six release jobs passed](https://github.com/Helkooo-del/BioFigWink/actions/runs/49209524548) on Windows, macOS and Linux with Python 3.11 and 3.12. The public-data batch ran separately on Windows.
- **AI environments** — Qwen and DeepSeek have setup guidance and [four offline exercises](portable/README.md). Inference with these models remains untested.

### Blinded reader comparison

Hold the data, user prompt, model, time budget and tool permissions constant. Vary only the active skill. Show the first drafts in random order and record the reader's choice before reviewing the data. Report preference and scientific accuracy separately. A [single-reader protocol](benchmarks/reader/README.md) and [blank ballot](benchmarks/reader/ballot.csv) are available. No reader results have been collected.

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

[Try a manuscript revision](CHANGELOG.md) and review the [scope of journal checks](biofigwink/references/journal-specs.md).

## More figures

### Structural biology

![Structural biology](examples/atlas/hemoglobin.png)

The deoxyhemoglobin tetramer and a heme pocket from [PDB 4HHB](https://www.rcsb.org/structure/4HHB).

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
