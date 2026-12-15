# BioFigWink v3.0.0

[Download 15 editable figures](https://github.com/Helkooo-del/BioFigWink/releases/download/v3.0.0/BioFigWink-3.0.0-Figures.zip)　[Home](../../README.md)　[中文首页](../../README.zh-CN.md)

Ten study figures, a companion figure, a supplement and three visual summaries. Each folder in the download includes a PNG, an SVG, a PDF, a caption and a job description. Source data and original instrument files remain with their providers. Raster layers stay raster. See [rendering guidance](../../biofigwink/references/release.md) for the software requirements.

下载包包含 10 套综合组图、2 张配套及补充图和 3 张图形摘要。每张图都附配置与图注。原始数据按图注中的来源另取。显微图和密集点层保留为位图。各项数据与图像遵循原作者许可，MIT 许可适用于项目代码。

[Graphical abstract](#graphical-abstract)　[Structure](#ck1δ-structure-and-activity)　[Development](#developmental-genetics)　[Previous gallery](../atlas/README.md)

## Kidney cell atlas

肾脏单核图谱

![Kidney cell atlas](KidneyAtlas.png)

Adult human kidney. Published UMAP of 172,847 nuclei, subclass.l1 annotation. The same projection shows ln(1 + counts per 10,000). Higher values drawn last. The shared display range saturates at 5. Color shows the class mean including zeros (ln(1 + counts per 10,000)). Area shows the proportion above zero in each class.

[Lake et al., Nature](https://doi.org/10.1038/s41586-023-05769-3)

## Longitudinal growth

动物生长轨迹

![Longitudinal growth](Growth.png)

Growth under four diets. a, Mean mass of the chicks observed at each age. b, Individual chicks measured at day 21 with mean and sample SD (16, 10, 10 and 9 chicks, respectively). c, Each column represents a chick, grouped by diet. Rows show sampled ages at equal display intervals. Grey indicates no recorded weight. Means use available observations only. Repeated measurements do not increase the number of chicks.

[ChickWeight, R datasets](https://stat.ethz.ch/R-manual/R-devel/library/datasets/html/ChickWeight.html)

## Fluorescence microscopy

免疫荧光

![Fluorescence microscopy](Imaging.png)

NF-κB immunofluorescence in MCF7 and A549 cells under control and TNF-α (100 ng/mL) conditions. DAPI, blue. NF-κB, green. Rows show wells A12, A01, E12 and E01, respectively. Matched 480 × 480 px windows at x = 440, y = 272. Display ranges are 6–215 and 9–177 for DAPI and NF-κB. Traces show the vertical mean of unscaled pixel intensities at each horizontal position for each channel. These profiles describe the fields, not nuclear localization scores or biological replicates. No physical calibration was assumed.

[Ilya Ravkin, BBBC014v1](https://bbbc.broadinstitute.org/BBBC014) under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)

## GFAP immunoblots

GFAP 印迹与定量

![GFAP immunoblots](Glia.png)

Contiguous GFAP strips by region with unchanged lane order. Each point is one workbook sample, three per group per region. Mean and sample SD. Values divided by the region-specific saline mean. Strip and measurements are linked by region, individual lane identities are not inferred. The brainstem strip follows the orientation displayed in the source PDF.

[Barnes et al.](https://doi.org/10.5281/zenodo.15748124) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Flow cytometry

流式细胞术

![Flow cytometry](Cytometry.png)

CD4-positive events as a percentage of the CD3-positive parent gate. Event density is log-scaled per bin. The representative polygon uses the stored workspace transformation and was checked against event membership. Files are not assumed to be independent donors. The gate is reproduced from the archived workspace.

[White et al., FlowKit](https://github.com/whitews/FlowKit)

## Matched airway transcriptomes

配对转录组

![Matched airway transcriptomes](Transcriptome.png)

trt versus untrt. Adjusted P below 0.05 highlighted by direction. Missing adjusted P or effects excluded from the volcano plot only. Top 16 genes by adjusted P. Within-gene sample z scores of log2(normalized count + 1). The target panel uses the same libraries, without independent validation. Lines connect matched cell lines. The target shown is SPARCL1.

[GSE52778](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE52778)

## Spatial gene expression

空间转录组

![Spatial gene expression](Visium.png)

One section with a common spatial frame and expression scale. Counts divided by total spot counts, multiplied by 10,000 and transformed by log1p. Display only.

[10x Genomics, Visium mouse brain](https://www.10xgenomics.com/datasets/mouse-brain-section-coronal-1-standard-1-1-0) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Electrochemical sensing

电化学生物传感

![Electrochemical sensing](Current.png)

Separate source measurements. Chronoamperometry (Fig. 6A), background-corrected anodic peak response from cyclic voltammetry (Fig. 5B), and interference trace (Fig. 7). Current converted from A to µA. Leading placeholders omitted. No calibration fit, replicate assignment or identification of individual interferents.

[Rębiś et al.](https://doi.org/10.5281/zenodo.22942809) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## CK1δ structure and activity

CK1δ 结构与功能

![CK1δ structure and activity](Kinase.png)

Wild-type CK1δ Cα trace with position 178 highlighted. Local view shows aligned Cα positions within six residues and 9 Å of the wild-type site, chain A. Blue, wild type. Vermilion, tau. Bars show the reported CK1δ ΔC efficiency estimates only. No uncertainty or statistical contrast inferred from the coordinates.

[Philpott et al., eLife](https://doi.org/10.7554/eLife.52343)

## Developmental genetics

发育遗传学

![Developmental genetics](Development.png)

Development of C. elegans in separate assays. S6A, contiguous crops of LIN-28 and ACT-1 from original TIFFs at 3 and 6 h. Uniform inverted linear display limits 900–3600 and 550–1700, respectively. WT\*, del-a\* and del-b\* carry tags. Null denotes lin-28(0). Large denotes the large-tag allele. S6B, reported log2 relative abundance normalized to sn2841 (let-7) or actin (lin-46), then to wild type at 12 h. No inferred biological replicates. Fig. 2B, bursting at 48 h across three technical replicates of 80 animals per genotype. Genotypes in the phenotype panel denote loss alleles. Triple denotes lin-28(0), lin-46(0) and let-7(-). Asterisks in the workbook denote non-burst animals. No linking across animals or assays.

[Brunner et al.](https://doi.org/10.5281/zenodo.20787133) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Companion figure

配套图

![Companion figure](Related.png)

S6B, reported log2 relative abundance normalized to sn2841 (let-7) or actin (lin-46), then to wild type at 12 h. No inferred biological replicates. Developmental time in hours.

[Brunner et al.](https://doi.org/10.5281/zenodo.20787133) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Supplementary figure

补充图

![Supplementary figure](Supplement.png)

Fig. 2B, bursting at 48 h across three technical replicates of 80 animals per genotype. Genotypes in the phenotype panel denote loss alleles. Triple denotes lin-28(0), lin-46(0) and let-7(-). Asterisks in the workbook denote non-burst animals. No linking across animals or assays. Same measurements, pooled percentage and individual wells.

[Brunner et al.](https://doi.org/10.5281/zenodo.20787133) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Graphical abstract

论文图文摘要

![Graphical abstract](Overview.png)

Human airway smooth muscle cells. With IL-1β stimulation, CRISPLD2 knockdown increased IL6 and IL8 mRNA induction relative to the non-targeting control. Comparison based on Fig. 4B and Fig. S6. Illustrations encode direction only. The separate dexamethasone experiment in Fig. 3 is retained in the evidence file. [Reproduce this example](../../biofigwink/references/overview-example/job.json).

[Himes et al., PLOS ONE](https://doi.org/10.1371/journal.pone.0099625)

## Airway visual summary

气道研究摘要

![Airway visual summary](Airway.png)

CRISPLD2 expression in four paired human airway smooth muscle cell lines. Control and dexamethasone (DEX) readings from the same line are connected. Counts per million (CPM) use each library total. The airway section and smooth muscle cells are schematic. The paired readings show CRISPLD2 RNA in the same four primary lines under both conditions. All four lines had higher CPM with dexamethasone.

[GSE52778](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE52778)

## Kidney visual summary

肾脏研究摘要

![Kidney visual summary](Renal.png)

Adult human kidney. Organ and nuclei are schematic. The published UMAP includes 172,847 nuclei. For each selected transcript, the highlighted class has the highest arithmetic mean of ln(1 + counts per 10,000) among 16 subclass.l1 groups, including zeros. Color encodes class identity. Other classes are grey. Cell-level description only.

[Lake et al., Nature](https://doi.org/10.1038/s41586-023-05769-3)
