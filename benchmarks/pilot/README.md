# BioFigWink development pilot

Eight real-data jobs exercise four rendering paths. Each job fixes the input, display settings and intended comparison. This is an engineering regression set. Its performance cannot establish first-attempt success on unseen studies or rank AI assistants.

## Initial results at [d9b1d2c](https://github.com/Helkooo-del/BioFigWink/tree/d9b1d2c)

The [original CSV profiler](results/baseline.jsonl) at [014c807](https://github.com/Helkooo-del/BioFigWink/tree/014c807) found four and ten complete pairs and flagged uneven sampling in both traces. Image inspection falls outside its scope. Timings cover only the named operation on one Windows host.

All eight [first renders](results/first.jsonl) passed structural checks. Visual inspection found a clipped zero marker in the sleep data. The raster check flagged the 256 px crop at 176.3 dpi in the 156 mm ImageJ layout. Adding space around zero and using an 85 mm image layout resolved those issues. The [revised renders](results/final.jsonl) passed the file checks without screening flags. The [85 mm](results/narrow.jsonl) and [174 mm](results/wide.jsonl) runs test size changes. At 174 mm both microscopy crops fell below the 300 dpi screening threshold. Review native pixels and layout before changing width.

| Job | Source and comparison | Revised width | Check |
| --- | --- | ---: | --- |
| paired-1 | [GSE52778](../../examples/geo/README.md), DEX versus control | 85 mm | 4 cell lines, 4 positive differences |
| paired-2 | [R sleep](https://stat.ethz.ch/R-manual/R-devel/library/datasets/html/sleep.html), second group reversed before matching | 85 mm | 10 IDs, 9 positive differences and 1 zero |
| trace-1 | [iglu](https://rdrr.io/cran/iglu/man/example_data_5_subject.html), three subjects | 114 mm | 772 readings, 39 breaks |
| trace-2 | [Hall et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC6057684/), three subjects | 114 mm | 864 readings, 3 breaks |
| embedding-1 | [PBMC3k](../../examples/atlas/README.md), provided UMAP | 160 mm | 2,638 cells, 8 groups |
| embedding-2 | [Scanpy reduced PBMC](https://scanpy.readthedocs.io/en/stable/api/generated/scanpy.datasets.pbmc68k_reduced.html), provided UMAP | 160 mm | 700 cells, 10 groups |
| field-1 | [BBBC014v1](https://bbbc.broadinstitute.org/BBBC014), Ilya Ravkin, CC BY 3.0, MCF7 well A01 | 114 mm | Same 452 × 340 px crop from both channels |
| field-2 | [ImageJ FluorescentCells](https://imagej.net/ij/images/FluorescentCells.zip), source planes | 85 mm | Same 256 × 256 px crop, no inferred stains |

Traces use the first three sorted IDs and the first 24 hours per subject, breaking intervals over 7.5 min. Cell counts describe the displayed subsets. Both fields use linear display ranges, grayscale channels and an additive merge. No calibration was assumed. See [the job definitions](prepare.py) for all ranges, colors and crop coordinates. Source terms apply to the data.

## Reproduce the original pilot

Start in the repository root with Python 3.12, Rscript on PATH, Arial and network access. Use fresh output directories. The atlas preparation fetches additional data for the original gallery.

```bash
python -m pip install -r examples/atlas/requirements.txt
mkdir work
cd work
python ../examples/atlas/fetch.py
python ../examples/atlas/prepare.py
python ../benchmarks/pilot/prepare.py jobs data
python ../benchmarks/pilot/run.py jobs results
python ../benchmarks/pilot/run.py jobs narrow --width 85
python ../benchmarks/pilot/run.py jobs wide --width 174
```

To probe the baseline, use `python ../benchmarks/pilot/baseline.py jobs PATH_TO_014c807/biofigwink`. The first drafts are historical records. The current renderer includes the zero-marker fix. Review figures and captions alongside the reported metrics. Keep machine-local QC files private.

## Portability

The Python path was exercised on Windows with Python 3.12 and Arial. A separate chat-only trial with the [Chinese Lite instructions](../../portable/BioFigWink-Lite.zh.md) and the shuffled sleep table returned code marked unexecuted. Running it locally reproduced 20 values and ten matched differences. Both trials used the same model family. Other AI providers and local models remain untested. Run `python tools/portable.py --check` from the repository root to check the standalone instructions against their sources.

## Adaptive layout experiment

The follow-up uses the same eight datasets at 85 and 174 mm. The widths are test settings. The engine chooses the chart family from specified column roles and rejects ambiguous designs. It uses a [small offline reference list](../../biofigwink/references/panels.json) with three journal figures and one software tutorial. Colors are adapted to the data. Three-channel RGB keeps its explicit order. The experiment does not test live literature search.

[Export audit](results/adaptive.jsonl) covers 16 renders. The independent script rereads the data, checks summary counts or ROI coordinates and source fingerprints, and reopens the output files. For microscopy it measures the original pixels and print boxes embedded in each PDF. In the two 174 mm layouts the lowest native resolution improved from 205.4 to 426.1 dpi and from 157.1 to 330.5 dpi. Full images sit beside their crops at the wider size. Image bounds and display ranges stay fixed.

The two automatic UMAP mappings triggered zero distance warnings in the simulated protan and deutan views. The original-view screen still flagged 6 and 11 pairs respectively for similar lightness or low color distance. The renderer exports separate black-on-gray panels for each group, retaining the original positions and highlighting the named group. These are internal checks. Independent human reviews, local-model execution and cross-provider tests remain open.

After preparing the jobs as above, run these commands from the work directory with the current checkout. Use an independent Python environment with PyMuPDF for the final audit if needed.

```bash
python ../benchmarks/pilot/adaptive.py jobs adaptive
python ../benchmarks/pilot/run.py adaptive single --width 85
python ../benchmarks/pilot/run.py adaptive double --width 174
python ../benchmarks/pilot/audit.py adaptive single double
```

### Caption retrieval check

The separate [Europe PMC helper](../../biofigwink/scripts/find_panels.py) ranks figure captions within up to ten open articles. The [example query](../../biofigwink/references/scale-color.md) uses the DOI of [Hall et al.](https://doi.org/10.1371/journal.pbio.2005143) and three local terms. Four figures matched, with Figure 2 ranked first. One live XML request timed out. Replaying the previously fetched article from a local cache returned the same four candidates as directly parsing its XML. This is a known-article retrieval check. Panel d was identified by reading the image. The helper cannot measure colors or verify an experimental match from the caption. Cache responses outside the repository and use only public search terms.

The [single](results/adaptive-85.jsonl) and [double](results/adaptive-174.jsonl) logs show rendering times and screen flags. See the separate audit for color warnings. Only reviewed public test inputs should be used with these development scripts.
