# BioFigWink v2.0.0

[Editable figures / 下载可编辑组图](https://github.com/Helkooo-del/BioFigWink/releases/download/v2.0.0/BioFigWink-2.0.0-Figures.zip)

Three Matplotlib exports at 178 mm, with 600 dpi PNG, SVG, PDF, captions and job specifications. Text and linework remain editable. Dense point layers and image data may be rasterized. Source measurements are available from the studies linked below. The archive contains rendered results and configurations only. The MIT license applies to code. Original data and images retain their source terms.

三张图均按 178 mm 宽度导出。下载包包含成图、图注和绘图配置。原始数据请从下方来源取得，按配置准备输入。[运行指南](../../biofigwink/references/pipeline.md)

## Kidney

![Kidney](Kidney.png)

Adult human kidney, single-nucleus RNA sequencing. a, Published UMAP and subclass.l1 annotations of 172,847 nuclei. b, The same projection colored by expression. Higher values are drawn last. The shared scale saturates at 5. c, Per-class mean of log-normalized nuclear expression (color) and percentage of nuclei with positive counts (area). All views use ln(1 + 10,000 × counts / total nuclear counts). Descriptive summaries, without donor-level inference. Anonymous row indices preserve the source order.

Lake et al., Nature (2023), doi:10.1038/s41586-023-05769-3. Single-nucleus RNA-seq of the Adult Human Kidney v1.0. CZ CELLxGENE Discover. https://datasets.cellxgene.cziscience.com/5dc03d39-ac5f-49e1-8630-a64d2e6e293b.h5ad

[Job JSON](../../biofigwink/references/examples/Kidney.json)

[Class key](locator.png)

## Growth

![Growth](Growth.png)

Growth under four diets. a, Mean mass of the chicks observed at each age. b, Individual chicks measured at day 21 with mean and sample SD (16, 10, 10 and 9 chicks, respectively). c, Each column represents a chick, grouped by diet. Rows show sampled ages at equal display intervals. Grey indicates no recorded weight. Means use available observations only. Repeated measurements do not increase the number of chicks.

R datasets, ChickWeight, 578 observations on 50 chicks. https://stat.ethz.ch/R-manual/R-devel/library/datasets/html/ChickWeight.html

[Job JSON](../../biofigwink/references/examples/Growth.json)

## Imaging

![Imaging](Imaging.png)

NF-κB immunofluorescence in MCF7 and A549 cells under control and TNF-α (100 ng/mL) conditions. DAPI, blue. NF-κB, green. Rows show wells A12, A01, E12 and E01, respectively. Matched 480 × 480 px windows at x = 440, y = 272. Display ranges are 6–215 and 9–177 for DAPI and NF-κB. Traces show the vertical mean of unscaled pixel intensities at each horizontal position for each channel. These profiles describe the fields, not nuclear localization scores or biological replicates. No physical calibration was assumed.

BBBC014v1, Ilya Ravkin, Broad Bioimage Benchmark Collection, https://bbbc.broadinstitute.org/BBBC014. Cropped, pseudocolored, merged and profiled under CC BY 3.0 https://creativecommons.org/licenses/by/3.0/

[Job JSON](../../biofigwink/references/examples/Imaging.json)
