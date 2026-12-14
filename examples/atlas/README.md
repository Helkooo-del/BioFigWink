# Seven figures from public biological data

[中文图注](图注.md)　[Source URLs and SHA-256](sources.json)　[Rendering code](render.py)

Each image is a new rendering of measured data or deposited coordinates. The original data and imagery retain the terms of their respective providers. MIT covers our code. These examples use Arial and individual layouts from 144 to 174 mm wide.

## Fluorescence microscopy

![Full fields and corresponding nuclear and NF-kappa B channels](microscopy-control-tnf.png)

**NF-κB localization in MCF7 and A549 cells.** Image set [BBBC014v1](https://bbbc.broadinstitute.org/BBBC014) by Ilya Ravkin, Broad Bioimage Benchmark Collection, Ljosa et al., *Nature Methods* (2012), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The 10× images were cropped, linearly displayed, pseudocolored, merged and annotated. Columns show wells A12, A01, E12 and E01 in that order. The first replicate row of each line is shown at the untreated and highest TNF-α conditions. The plate map explicitly codes zero as −13, and −7 log₁₀ g/mL corresponds to 100 ng/mL. Each column shows one field, without a statistical comparison. The bright streak in A01 is present in the acquisition. Control means no added TNF-α. The TNF-α group received 100 ng/mL. DAPI is blue and NF-κB is green in the individual channels and in both composite rows.

- The first row contains the entire 1360 × 1024 field. Three subsequent rows show exactly the same 452 × 340 region within each boxed area. There is no pixel calibration in the downloaded plate map or the dataset description. No physical scale bar was inferred from objective magnification.
- To keep the choice independent of the NF-κB readout, count DAPI pixels above 25 in nine candidate windows with upper-left x = 72, 454, 836 and y = 56, 342, 628. Use the median count, breaking ties by x then y. Zero-based origins in column order are (836,342), (72,628), (72,342), (836,628). Regions are recorded in regions.csv.
- Channel 2 is DAPI and channel 1 is FITC for NF-κB. See [channel key](https://datatorch.io/datatorch/translocation-bbbc014). Display limits on the 8-bit scale are 6–215 and 9–177 respectively for all fields. Values outside those ranges saturate in the display. For normalized channels D and F, the display uses blue DAPI (#285AFF) and green FITC (#00FF00). Merge as RGB = (40D/255, min(1, 90D/255 + F), D). Original intensities are retained in the source files.

## Spatial transcriptomics

![H&E and three spatial expression maps of mouse brain](spatial.png)

**One mouse brain section, 2,702 tissue spots.** [10x Genomics Mouse Brain Section (Coronal), Space Ranger 1.1.0](https://www.10xgenomics.com/datasets/mouse-brain-section-coronal-1-standard-1-1-0), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The H&E image is cropped to the plotted extent. Match filtered barcodes to in-tissue coordinates, map full-resolution pixels with the supplied high-resolution scale and retain the original orientation. Each circle identifies a spot. Its display diameter is schematic. All panels use the same region, and the three genes share a scale of ln(1 + 10,000 × gene UMIs / total spot UMIs).

## Structural biology

![Deoxyhemoglobin tetramer and proximal and distal histidines](hemoglobin.png)

**Human deoxyhemoglobin, [PDB 4HHB](https://www.rcsb.org/structure/4HHB), Fermi et al., 1984.** A shows chains A, B, C and D as α1, β1, α2 and β2. B shows heme and selected side chains in chain A. His87 NE2 coordinates iron at 2.14 Å according to the deposited LINK record. His58 is distal. PyMOL renders from deposited coordinates without refinement. The close-up uses a different viewpoint.

## Immunology and single-cell RNA sequencing

![PBMC UMAP and 16-marker matrix](pbmc.png)

**One donor, 2,638 profiles.** [10x Genomics PBMC3k](https://www.10xgenomics.com/datasets/3-k-pbm-cs-from-a-healthy-donor-1-standard-1-0-0), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). A retains [Scanpy's published UMAP and Louvain annotations](https://scanpy.readthedocs.io/en/1.10.x/generated/scanpy.datasets.pbmc3k_processed.html) via the cellxgene example. The eight rows of B contain 1,144, 316, 154, 342, 480, 150, 37 and 15 cells. Match all retained barcodes to the original 2,700-cell filtered matrix. Dot area encodes the fraction with positive counts. Color is the mean of ln(1 + 10,000 × gene UMIs / total cell UMIs), including zeros. No new clustering, cell calling or donor-level tests.

## Paired RNA sequencing

![DEX response and matched libraries](airway.png)

**Dexamethasone versus untreated, four cell lines.** The [Bioconductor airway](https://bioconductor.org/packages/airway/) subset of [GSE52778](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE52778) contains eight samples without albuterol. Reanalysis with DESeq2 1.48.1, design ~ cell + dex, Wald test, Benjamini–Hochberg adjustment and independent filtering at 0.05. A shows 16,782 genes with available adjusted P values out of 63,677 rows. The dashed line marks adjusted P = 0.05. Red indicates 2,211 positive effects below that threshold, blue 1,817 negative ones. No effect-size cutoff or shrinkage. Four gene names provide orientation. B uses the first 16 genes by adjusted P, ties sorted by ID. Transform DESeq2 normalized counts by log₂(1 + count), center each row and divide by its population SD across all eight libraries. IDs 1–4 are N61311, N052611, N080611, N061011 in both conditions. See also [the single-gene Prism example](../geo/README.md).

## Ecology

![Penguin bill measurements, flipper length and body mass](penguins.png)

**Palmer Archipelago penguins.** [Gorman, Williams and Fraser, 2014](https://doi.org/10.1371/journal.pone.0090081), via [palmerpenguins](https://allisonhorst.github.io/palmerpenguins/), CC0. Two of 344 records lack morphology. Each panel uses the same 151 Adélie, 68 Chinstrap and 123 Gentoo penguins. The marginal curves are species-specific univariate Gaussian kernel density estimates with Scott bandwidth. Mass is converted from grams to kilograms.

## Plant physiology

![CO2 uptake in chilled and nonchilled grass](grass.png)

**Carbon uptake in Echinochloa crus-galli.** [Potvin, Lechowicz and Tardif, 1990](https://biology.mcgill.ca/faculty/potvin/articles/PotvinLech_90.pdf), via [R datasets](https://stat.ethz.ch/R-manual/R-patched/library/datasets/html/zCO2.html). The original table and the R object's units attribute give µL/L for ambient CO₂. The online help has a conflicting mL/L label. Twelve plants measured at seven concentrations. Small open symbols are observations, some overlapping. Larger symbols join arithmetic means of three plants per treatment and origin. No response model fitted.

## Reproduction

From a new working directory under the repository root, with Arial installed, Python 3.12, R with DESeq2 and a separate Python interpreter with PyMOL available, run the following. Replace the PyMOL interpreter path for your environment.

```bash
python -m pip install -r ../examples/atlas/requirements.txt
python ../examples/atlas/fetch.py
python ../examples/atlas/prepare.py
Rscript ../examples/atlas/prepare.R
/path/to/pymol-python ../examples/atlas/structure.py
python ../examples/atlas/render.py
python ../examples/atlas/verify.py
```

The downloader checks 16 input hashes and eight ZIP member CRCs on new downloads. Use a clean project folder and leave input files unchanged. For BBBC014, the server must support HTTP byte ranges or return the complete ZIP. If a source changes, inspect the upstream revision before changing a hash. The cached offline bundle can be drawn directly from its data folder using render.py. The additional verification step requires the corresponding original inputs. With PyMOL versions other than 2.6.0a0, check orientation and labels after rendering. The command produces 600 dpi PNG canvases, PDF, SVG, a preview and local QC records. Source pixel resolution is unchanged. Keep QC records private until paths have been removed.
