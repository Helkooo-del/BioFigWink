# Reproducing the figures

The [GEO reanalysis](geo/README.md) uses real measurements. The remaining examples below use simulated data. Run the commands from the repository root with the dependencies installed.

## Biology gallery

The following three biological plots, fluorescent fields and event records are computer simulations. No observations come from human subjects or laboratory experiments. File names below refer to generated outputs. To regenerate these examples, install the optional dependencies and run the following commands from the repository root.

```bash
python -m pip install -r examples/requirements.txt
python examples/biology.py demo-output/biology
```

Add `--only singlecell`, `--only flow` or `--only imaging` to render just one example. [Generator](biology.py). The optional stack includes SciPy, scikit-learn and umap-learn. For reproducibility the UMAP API is pinned. Numerical libraries and hardware may affect coordinates. If coordinates change, recheck label positions. Colors and symbols are specific to these examples.

### Single-cell RNA-seq

![Simulated single-cell figures](singlecell.png)

**A.** Seed 78 generates gamma–Poisson counts for 3,600 profiles and 120 genes, including 12 named markers. Simulated identities in order are CD4 T, CD8 T, NK, B, monocytes and platelets. Only counts enter the embedding. Each row is normalized to 10,000 counts and transformed by natural log of one plus normalized count. PCA uses 18 components. UMAP uses cosine distance, 22 neighbors and minimum distance 0.56. Direct labels are known simulation classes, not inferred clusters.

**B.** Dot area represents the fraction of cells with positive raw counts. Color represents the mean transformed value across all cells in that class, including zeros. **C.** A shared expression scale and fixed embedding allow comparison across genes. The marker patterns are imposed for illustration. Files include counts.csv, cells.csv and markers.csv. The 0-based row links counts and cells. Marker summaries follow the population order above.

### Immunology

![Simulated flow cytometry](flow.png)

**A.** The first synthetic pair of CD3+ parent samples. Each panel has 6,500 events. Both axes are already log10 transformed. A threshold of 2.5 on each axis divides the quadrants in this simulation. Each percentage uses the entire parent population as denominator. Pseudocolor indicates smoothed local event density, increasing from light blue to yellow. **B.** The upper-left frequency is shown for all eight pairs. Circles and squares designate A and B. Horizontal offsets separate individual units. Seed 44. events.csv records quadrant 0 for double negatives, 1 for CD4 only, 2 for CD8 only and 3 for double positives. pairs.csv reports percentages.

### Cell biology

![Simulated fluorescence fields](imaging.png)

**A.** Procedurally generated fields from pair 1, with blurred shapes, texture and simulated photon noise. The DNA and reporter channels use fixed display ranges across conditions. In the merged view DNA is cyan and the reporter is red. White bars are 125 simulation pixels at 0.08 μm per pixel, equivalent to 10 μm in the model. **B.** Each point is a median of 12 cell ratios in one field. Lines connect matched synthetic units, not individual cells. For each cell, divide the mean nuclear reporter intensity by the mean cytoplasmic intensity after subtracting the known background of 3 from both. Six matched pairs, seed 204. The NPZ files retain both raw arrays and per-cell masks. Odd labels denote nuclei, even labels the corresponding cytoplasms. cell_ratios.csv and field_medians.csv retain both levels of quantification.

Visual context and conventions: [Seurat PBMC tutorial](https://satijalab.org/seurat/articles/pbmc3k_tutorial.html), [CD4/CD8 cytometry, Fig. 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC6850126/), [fluorescent translocation reporters](https://pmc.ncbi.nlm.nih.gov/articles/PMC10529872/). No paper assets are included.

## Six sensors, four views

![Synthetic sensor experiment](sensor.png)

```bash
python examples/gallery.py demo-output/gallery
```

- **A** Six simulated current traces sampled once per second. S1 is highlighted to help follow a single sensor. The six nominal concentrations are 0, 5, 10, 20, 30 and 40 μM. A new step starts every 30 seconds.
- **B** Each open circle is a sensor's average from seconds 20 through 29 of a step. Some values overlap. The line joins the six-sensor arithmetic means at the observed concentrations. No calibration model was fitted.
- **C** Each cell shows one sensor's plateau current minus the mean at the same concentration. Zero is neutral. The columns use equal spacing for the six discrete conditions. Blue indicates a negative deviation and vermilion a positive one.
- **D** Paired difference for each sensor, 40 μM minus 0 μM. The vertical dashed line marks the mean difference across sensors.

[Generator](gallery.py) and [reference CSV](signals.csv). The generator checks coordinates against the reloaded CSV, writes fixed-size PNG, SVG and PDF files, and creates soft proofs. The 200 dpi preview is for the README. The example uses the blue and vermilion pair from the [Okabe–Ito color design guide](https://jfly.uni-koeln.de/color/), also discussed in [Wong, Nature Methods, 2011](https://doi.org/10.1038/nmeth.1618). It is an example choice for this dataset.

## Six matched pairs

<img src="paired.png" width="47%" alt="Measurements before and after"><img src="changes.png" width="47%" alt="Individual changes">

```bash
python biofigwink/scripts/demo.py demo-pairs
python biofigwink/scripts/selection.py biofigwink/tests/candidates.json
```

Each line connects the same synthetic unit across conditions. Unit 3 is the only decrease. The change plot shows the direction and magnitude of each difference but omits the starting values. See [source values](synthetic.csv). The candidate comparison illustrates a reviewer prioritizing absolute levels and direction. Its ratings are entered by a reviewer, not inferred from image pixels.

Use an empty destination for each run. QC files may contain local paths and label text. Inspect them before sharing.
