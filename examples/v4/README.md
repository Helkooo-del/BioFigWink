# Archive of the BioFigWink 4.0.0 gallery

[Current paired example](../v5/README.md)　[中文说明](../../README.zh-CN.md)　[15 earlier examples](../v3/README.md)

## Does expression change in the same direction in each line?

[![Paired CRISPLD2 levels](Airway.png)](Airway.svg)

All four human airway smooth muscle cell lines have higher CRISPLD2 counts per million under dexamethasone (DEX). Each segment joins measurements from one line. These are descriptive comparisons. [Himes et al.](https://doi.org/10.1371/journal.pone.0099625), [GSE52778](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE52778).

The [input table](expression.csv) pivots [the original table](../geo/GSE52778.csv) by cell line, preserving each CPM value. The [request](request.json) states the question and comparison. Run from the repository root with the dependencies installed.

```bash
python biofigwink/scripts/studio.py render examples/v4/request.json geo-output
```

Inspect the chosen view in `decision.json` and the exported coordinates in `result.json` under `objects.numeric`. [SVG](Airway.svg)　[PDF](Airway.pdf)

## How many observations were sampled per cell type?

[![PBMC cell counts](PBMC.png)](PBMC.svg)

2,638 cells across eight types. Long labels fit at 30°. Derived from [PBMC3k](https://scanpy.readthedocs.io/en/stable/generated/scanpy.datasets.pbmc3k_processed.html), 10x Genomics, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [SVG](PBMC.svg)　[PDF](PBMC.pdf)

[![Kidney nucleus counts](Kidney.png)](Kidney.svg)

172,847 nuclei across 16 classes. The shorter labels fit horizontally. The counts describe the samples and do not estimate population prevalence. [Lake et al.](https://doi.org/10.1038/s41586-023-05769-3), [kidney data and processing](../kidney/README.md). [SVG](Kidney.svg)　[PDF](Kidney.pdf)

The two count panels use separate datasets and category keys. Color assignments are local to each study. For all three figures, keep the data attribution when reusing the artwork.
