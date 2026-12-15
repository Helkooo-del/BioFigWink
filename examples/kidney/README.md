# Adult human kidney

![Identity and expression](kidney.png)

[Lake et al., Nature 2023](https://doi.org/10.1038/s41586-023-05769-3). New visualization using [Single-nucleus RNA-seq of the Adult Human Kidney v1.0](https://cellxgene.cziscience.com/collections/bcb61471-2a44-4d00-a0af-ff085512674c), curated and distributed by CZ CELLxGENE Discover. The data remain under the source terms. Download the [versioned H5AD](https://datasets.cellxgene.cziscience.com/5dc03d39-ac5f-49e1-8630-a64d2e6e293b.h5ad) as kidney.h5ad and run from this directory with Arial installed.

```sh
python -m pip install -r ../../biofigwink/requirements.txt pandas scipy h5py
python render.py kidney.h5ad
```

All 172,847 nuclei use the published X_umap and subclass.l1 annotations. PT denotes proximal tubule, POD podocytes. Each point shows ln(1 + 10,000 × gene counts / total nuclear counts) from raw/X, with higher values drawn last. The common scale saturates at 5. The script reports the number above range per gene and exports PNG and SVG with raster point layers. These are descriptive maps. Nuclear counts do not measure donor replication.

## 中文说明

从上方下载指定版本的 H5AD，按命令运行。左图沿用原作者分群，右图保留同一坐标，按每个细胞核的总计数归一到一万，加一后取自然对数。六图使用相同色标，超过 5 的值以最深色显示。绘图前保留原始行号作为本文件内的唯一标识，核对重排后各点的位置和表达量。跨文件合并时请使用带样本前缀的唯一条码。
