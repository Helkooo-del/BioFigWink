# BioFigWink

[中文](README.zh-CN.md)   [Figure gallery](examples/README.md)   [MIT license](LICENSE)

**Scientific figures from the data up.** A Codex skill and standalone Python tools for choosing a plot, arranging panels and checking the exported files. Designed for researchers who want to keep control of the evidence and edit the result.

![UMAP, detection fractions, marker expression and four feature maps of simulated blood cells](examples/singlecell.png)

**Single-cell RNA-seq.** A 3,600-cell simulation. A count matrix drives the embedding, dot plot and four expression maps. Labels come from the simulation. [Reproduce this figure](examples/README.md#single-cell-rna-seq)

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

Try this prompt with the included [paired dataset](examples/synthetic.csv).

> $biofigwink Plot examples/synthetic.csv. Match each unit by id. Show the original levels and direction of change. Compare layouts at 85 mm, check every coordinate, and return the best figure with source code.

## Run without an agent

From the repository root, use a fresh Python 3.12 environment. Use empty output directories.

```bash
python -m unittest discover -s biofigwink/tests -v
python biofigwink/scripts/demo.py demo-pairs
python examples/gallery.py demo-output/gallery
python -m pip install -r examples/requirements.txt
python examples/biology.py demo-output/biology
```

The last two commands add the biology examples. The first UMAP run may take longer while Numba compiles. Examples fall back to DejaVu Sans when Arial is unavailable.

## More examples

All figures and data below are synthetic. [Code, denominators and generation details](examples/README.md)

### Flow cytometry
![Two CD4 CD8 quadrant plots and a matched comparison of eight synthetic samples](examples/flow.png)

### Cell imaging
![Procedurally simulated reporter redistribution and paired field medians](examples/imaging.png)

### Sensor characterization
![Simulated time courses, plateau responses, deviations and paired differences](examples/sensor.png)

### Two questions, one dataset
<img src="examples/paired.png" width="47%" alt="Paired levels"><img src="examples/changes.png" width="47%" alt="Signed changes">

The left view retains each starting value. The right view makes the one decrease easy to find.

## Scope and privacy

Python tools run offline after installation. Literature lookup by an agent requires access to the selected sources. QC reports may contain paths and labels. Inspect them before sharing. Automated checks cannot establish biological validity, select a statistical test or guarantee publication.

[Skill instructions](biofigwink/SKILL.md)  [Python interfaces](biofigwink/references/tools.md)  [Dependency notes](DEPENDENCIES.md)  [Contributing](CONTRIBUTING.md)
