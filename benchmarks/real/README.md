# Real-data development suite

These are public development cases. The release checks independent inputs and reflows. They do not measure blind reader preference, unseen task success or model quality.

[29 paired-width checks](results/verification.jsonl) cover 58 primary figures. [Manuscript exercises](results/papers.jsonl) compare three sets of two main figures and one supplement. Inspect the [85 mm](results/85.jsonl) and [174 mm](results/174.jsonl) runs for each case. Times measure rendering on one Windows host. Widths are experimental settings.

## Coverage and boundaries

| Task | Observations and provenance | Limits and corrections |
|---|---|---|
| Paired observations | [Airway GSE52778](../../examples/geo/README.md) and [sleep](https://stat.ethz.ch/R-manual/R-devel/library/datasets/html/sleep.html) matched by ID | Native Prism 10.6 was exercised on the four airway pairs. The sleep comparison ran in Python. Long treatment labels initially overflowed, now covered by a real export test. |
| Fluorescence | [Ilya Ravkin, BBBC014v1](https://bbbc.broadinstitute.org/BBBC014), CC BY 3.0 and [ImageJ sample](https://imagej.net/ij/images/FluorescentCells.zip) | Profiles are raw per-column means in one ROI before display scaling. They are descriptive. No cell count, biological n or scale inferred. |
| Immunoblots | [Licausi, Fig. 1f](https://doi.org/10.5281/zenodo.18074079) and [Vlaming et al., Fig. 3B](https://doi.org/10.5281/zenodo.15330521), CC BY 4.0 | Native image streams from source PDFs. Three contiguous PDF strips reassembled for the first. Lanes manually mapped to the source labels. For ZC3H4, use the lower gel only with its own lane centers. The historical export checks predate this correction and do not validate label placement on the lower gel. Only the first has kDa labels. No quantified band intensities supplied. |
| Tissue | Mouse brain and human lymph node, same source sections as spatial cases | Both lack microscope calibration in the prepared inputs. Overview and matched detail only. Fixed half-width crops failed the wide print check. Both now exceed 300 dpi via measured widths. Calibrated bars tested on a numeric fixture. |
| Cytometry | [FlowKit ICS](https://github.com/whitews/FlowKit/tree/f2159043b6a56e527d4baacf97490caf8354618e/data/8_color_data_set) and [RGLab A2004](https://github.com/RGLab/flowWorkspaceData/tree/cb0c7218b7259df031ba570621f2f3dca030a494/inst/extdata) | CD4+ events in the CD3+ parent match individually. Legacy Live replay gave 49,484 and 34,431 versus archived 49,542 and 34,469. Report archived counts. Omit unverified polygon. The full denominator includes 35 events outside the displayed A01 axes. |
| Single-cell | [PBMC3k](../../examples/atlas/README.md) and [Scanpy reduced PBMC](https://scanpy.readthedocs.io/en/stable/api/generated/scanpy.datasets.pbmc68k_reduced.html) | UMAP and marker summaries use matched barcodes. PBMC3k uses UMI counts and CD14. The reduced matrix uses stored raw.X values and LYZ. No borrowed genes, donor comparisons or common expression scale. |
| Spatial | [Mouse brain](https://www.10xgenomics.com/datasets/mouse-brain-section-coronal-1-standard-1-1-0) and [human lymph node](https://www.10xgenomics.com/datasets/human-lymph-node-1-standard-1-1-0), 10x Genomics CC BY 4.0 | Spot barcodes joined to tissue coordinates with the published hires scale, top-left origin. Both expression maps share a scale within each section. |
| Differential expression | Airway and [pasilla example](https://bioconductor.org/packages/release/bioc/vignettes/DESeq2/inst/doc/DESeq2.html) | Design adjusts for cell line or sequencing layout. Adjusted P and effect direction are imported. Heatmap and highlighted gene use the same libraries. Gene view is descriptive. |
| Protein structure | [4HHB](https://www.rcsb.org/structure/4HHB) and [1HHO](https://www.rcsb.org/structure/1HHO) | Coordinate-based PyMOL views of chain A and heme. These are separate views of deposited structures, with no inference of a transition or mechanism. |
| Sensors | Two [iglu glucose studies](../pilot/README.md) plus [Rębiś et al.](https://doi.org/10.5281/zenodo.22942809), CC BY 4.0 | Three electrochemical panels use distinct measurements from figures 6A, 5B and 7. No curve fit, assignment of individual interferents or independent-device repeatability inferred. |
| Clinical | [NCCTG lung](https://stat.ethz.ch/R-manual/R-devel/library/survival/html/lung.html) and [Veterans trial](https://stat.ethz.ch/R-manual/R-devel/library/survival/html/veteran.html) | R survival::survfit supplies independent reference values. Python checks each time, risk set, event count, censoring and survival. Descriptive curves only. |
| Plants and ecology | R CO2, Orange, iris and [Palmer penguins](../../examples/atlas/README.md) | Plant ID separates repeated measurements. Species plots report incomplete observations and encode within-species multiplicity. |

## Reproduce

The command sequence assumes a repository checkout, Python 3.12, Arial and R with survival and DESeq2. Use dedicated interpreters where indicated. Additional downloads are pinned in [sources.json](sources.json). The upstream data terms apply. Keep downloaded files and workspaces outside the release.

From the repository root, first prepare the original gallery and the pilot inputs. Replace the three optional program paths below with local installations. The development run used FlowKit 1.3.2, FlowUtils 1.2.2 and a separate PyMuPDF interpreter. No external model or API key is needed.

```bash
python -m pip install -r examples/atlas/requirements.txt
mkdir work
cd work
mkdir atlas
cd atlas
python ../../examples/atlas/fetch.py
python ../../examples/atlas/prepare.py
Rscript ../../examples/atlas/prepare.R
cd ..
python ../benchmarks/pilot/prepare.py pilot atlas/data
python ../benchmarks/real/fetch.py raw
python ../benchmarks/real/prepare.py atlas pilot raw data
Rscript ../benchmarks/real/prepare.R data
/path/to/flowkit-python ../benchmarks/real/flow.py raw data
/path/to/pymupdf-python ../benchmarks/real/blots.py raw data
/path/to/pymol-python ../benchmarks/real/structure.py atlas raw data
python ../benchmarks/real/run.py data small --width 85
python ../benchmarks/real/run.py data large --width 174
python ../benchmarks/real/verify.py data small large
python ../benchmarks/real/papers.py data manuscripts
python ../biofigwink/scripts/journal.py manuscripts/airway-single
```

For a smaller run use `--only survival` after preparing the corresponding tables. Full verification needs both complete batches. The manuscript tests change only Fig2 from 145 to 122 mm, verify identical bytes for the two untouched figures and then reflow all three at 89 mm. The [journal reports](results/) are partial technical checks. Check the current article requirements separately.

The two recording collections for microscopy and spatial analysis overlap with the tissue or single-cell work where stated. A view, a revision, a second size and an output format do not add independent studies. The development suite contains no held-out evaluation or external reader scores.
