<p align="center">
  <img src="assets/brand/header-green-wink.png" width="392" alt="BioFigWink">
</p>
<p align="center">
  <a href="README.md">English</a>&nbsp;&nbsp;
  <a href="#快速开始">快速开始</a>&nbsp;&nbsp;
  <a href="examples/atlas/图注.md">真实数据图例</a>&nbsp;&nbsp;
  <a href="biofigwink/references/art-direction.md">绘图指南</a>&nbsp;&nbsp;
  <a href="assets/brand/README.zh-CN.md">品牌规范</a>&nbsp;&nbsp;
  <a href="LICENSE">MIT 许可</a>
</p>
<p align="center">
  <a href="https://github.com/Helkooo-del/BioFigWink/stargazers"><img src="https://img.shields.io/github/stars/Helkooo-del/BioFigWink?style=flat&amp;color=efba39&amp;label=stars" alt="GitHub 星标数"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/releases"><img src="https://img.shields.io/github/downloads/Helkooo-del/BioFigWink/total?style=flat&amp;color=56c68e&amp;label=downloads" alt="所有版本发布附件累计下载量"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/releases/latest"><img src="https://img.shields.io/github/v/release/Helkooo-del/BioFigWink?style=flat&amp;color=5d62ef&amp;label=release" alt="最新正式版本"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/blob/main/LICENSE"><img src="https://img.shields.io/github/license/Helkooo-del/BioFigWink?style=flat&amp;color=78ad32&amp;label=license" alt="开源许可证"></a>
</p>

告诉 AI 数据结构、实验设计和想让读者看懂的科学问题。BioFigWink 会引导它参考同类论文，选择合适的图型，核对数据，并按论文栏宽导出可编辑的 SVG 和 PDF。

**[BioFigWink v2.0.0](https://github.com/Helkooo-del/BioFigWink/releases/tag/v2.0.0)**　[下载三套可编辑组图](https://github.com/Helkooo-del/BioFigWink/releases/download/v2.0.0/BioFigWink-2.0.0-Figures.zip)　[查看图注和配置](examples/v2/README.md)

**成人肾脏中，四个标志基因分别在哪些细胞群表达？**

![肾脏单核转录组分群、四张同坐标表达图和十八个基因的标志物矩阵](examples/v2/Kidney.png)

同一批 172,847 个细胞核按 16 个类群展示。气泡面积表示检出比例，颜色表示平均表达。数据来自 [Lake 等，Nature，2023](https://doi.org/10.1038/s41586-023-05769-3)。[黑白分群对照](examples/v2/locator.png)　[另一个六基因示例及数据来源](examples/kidney/README.md)

[![动物生长轨迹、终点及个体差异](examples/v2/Growth.png)](examples/v2/README.md)

四种日粮下的 50 只鸡共有 578 次称重。曲线展示各日均值，散点保留第 21 天的个体差异，热图中灰色为缺测。[ChickWeight 数据](https://stat.ethz.ch/R-manual/R-devel/library/datasets/html/ChickWeight.html)

![两种细胞系的免疫荧光及强度剖面](examples/v2/Imaging.png)

MCF7 与 A549 的 DAPI 和 NF-κB 通道沿用各自统一的显示范围。右侧为每列原始像素的均值。图像来自 [Ilya Ravkin，BBBC014](https://bbbc.broadinstitute.org/BBBC014)，经裁切、伪彩和合并，[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)。

> 在哪些底物浓度下，处理组和未处理组的反应初速差距最大？

![六个实测浓度的反应初速，以及处理组与未处理组的均值差](examples/kinetics/kinetics-180.png)

在已测浓度中，**0.56 ppm** 处的差距最大。左图保留 23 个原始读数和实际浓度间距，右图直接展示两组均值差。[复现两种版式](examples/kinetics/README.md#中文说明)　[查看单栏图](examples/kinetics/kinetics-89.png)

## 快速开始

v2.0.0 支持[九种实验设计和十三种视图](biofigwink/references/pipeline.md)。改稿时可单独指定分图轴名和尺寸，程序会核对源文件与计算结果。

**[下载 v2.0.0](https://github.com/Helkooo-del/BioFigWink/releases/tag/v2.0.0)**　[技能安装包](https://github.com/Helkooo-del/BioFigWink/releases/download/v2.0.0/BioFigWink-2.0.0-skill.zip)　[通用指令包](https://github.com/Helkooo-del/BioFigWink/releases/download/v2.0.0/BioFigWink-2.0.0-portable.zip)　[含示例的完整源码](https://github.com/Helkooo-del/BioFigWink/archive/refs/tags/v2.0.0.zip)

| 使用环境 | 使用方式 |
| --- | --- |
| Codex | 将仓库内的 [biofigwink](biofigwink/) 文件夹安装到技能目录。用 `$biofigwink` 调用，附上数据和问题。 |
| 其他 AI 助手 | 粘贴[精简版](portable/BioFigWink-Lite.zh.md)或上传[完整版](portable/BioFigWink-Universal.zh.md)。按助手的文件读取、看图和运行代码能力[选择用法](portable/README.md)。 |
| Python | 安装 Arial 字体后运行下方示例。输入数据和配置已包含在仓库中。 |

```bash
git clone https://github.com/Helkooo-del/BioFigWink.git
cd BioFigWink
python -m pip install -r biofigwink/requirements.txt
python biofigwink/scripts/doctor.py
python biofigwink/scripts/render.py examples/geo/paired.json geo-output
```

打开 `geo-output/figure.pdf`，核对四组配对数据。输出目录还包含 PNG、可编辑 SVG、图注和检查报告。再次运行时请使用新的输出目录。

<details>
<summary>在 Codex 中安装技能</summary>

在仓库根目录运行适用于当前系统的命令。已有本地修改时先备份。

**macOS 或 Linux**

```bash
mkdir -p ~/.codex/skills
cp -R biofigwink ~/.codex/skills/
```

**Windows PowerShell**

```powershell
New-Item -ItemType Directory -Force "$HOME/.codex/skills" | Out-Null
Copy-Item -Recurse biofigwink "$HOME/.codex/skills/"
```

必要时重启 Codex。可用仓库中的[真实数据](examples/geo/GSE52778.csv)试试这条指令。

> $biofigwink 四个气道平滑肌细胞系分别在对照和地塞米松处理条件下测量了基因表达。请用 examples/geo/GSE52778.csv 展示各细胞系的 CRISPLD2 表达如何变化。

</details>

## 如何选择画法

[绘图决策指南](biofigwink/references/routing.md)覆盖 **20 类实验设计和 23 个读图问题**。例如，同一批配对数据可以关注两次测量的绝对水平、每个对象的变化量，或两者之间的对应关系。时间序列需要保留真实间距与缺测位置，显微图则需要核对视野配准和通道显示范围。

[文献索引](biofigwink/references/atlas.md)覆盖 **26 本期刊的 1,000 篇论文**。入库的 1,100 张整图各有一条[分图阅读记录](biofigwink/references/readings.json)，说明颜色含义、布局、实验单位、值得借鉴的设计和适用边界。仓库不附期刊原图和完整图注。

```bash
python biofigwink/scripts/decide.py dose response --width-mm 89
python biofigwink/scripts/evidence.py --design spatial --terms Visium --limit 2
```

第一条命令给出浓度响应图的选择依据、参考分图和检查项。第二条检索相关的空间转录组分图记录。使用时仍需核对原文与实际实验设计。[查看各类画法与出处](biofigwink/references/art-direction.md)

## 真实数据实例

### 单细胞免疫学

![外周血免疫细胞 UMAP 分群和 16 个标志基因的表达点图](examples/atlas/pbmc.png)

两幅图对应同一名供者的 2,638 个细胞。左图沿用 Scanpy 的八类注释。右图以点面积表示基因检出率，以颜色表示包含零值的平均对数归一化表达量。数据来自 [10x Genomics PBMC3k](https://www.10xgenomics.com/datasets/3-k-pbm-cs-from-a-healthy-donor-1-standard-1-0-0)，遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[完整图注](examples/atlas/图注.md)

### 免疫荧光显微成像

![MCF7 和 A549 细胞的完整视野、DAPI、NF-κB 和对应合并图](examples/atlas/microscopy-control-tnf.png)

MCF7 和 A549 两种细胞各设未加 TNF-α 的对照组和 100 ng/mL TNF-α 处理组。白框标出下方放大区域。DAPI 为蓝色，NF-κB 为绿色。每个条件展示一个视野，原始资料未提供物理尺度校准。图像由 Ilya Ravkin 提供，来自 [BBBC014v1](https://bbbc.broadinstitute.org/BBBC014)，遵循 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)。[选区、显示范围与伪彩处理](examples/atlas/README.md#fluorescence-microscopy)

### 用 Prism 和 Python 绘制同一组配对数据

![Prism 与 Matplotlib 分别绘制四个细胞系的配对表达数据](examples/geo.png)

GSE52778 的四个气道平滑肌细胞系共八个文库。两幅图使用相同的 CPM 数值和坐标范围，其中三个对照值非常接近。[数据和脚本](examples/geo/README.md)　[Prism 接口](biofigwink/references/prism.md)

Prism 为可选工具。原生自动化需使用已授权的 Windows 版 Prism 和兼容的项目模板。

### 空间转录组

![小鼠脑切片 H&E 图像和同方向的三个基因表达图](examples/atlas/spatial.png)

同一张小鼠脑冠状切片的 2,702 个捕获点。组织染色图和空间表达数据来自 [10x Genomics](https://www.10xgenomics.com/datasets/mouse-brain-section-coronal-1-standard-1-1-0)，遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。

[结构生物学](examples/atlas/hemoglobin.png)　[生态学](examples/atlas/penguins.png)　[植物生理学](examples/atlas/grass.png)　[完整图注与复现代码](examples/atlas/README.md)

## 验证与适用范围

<a href="https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml"><img src="https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml/badge.svg?branch=main" alt="绘图检查"></a>

- **开发验证**　本次更新通过 163 项本地 Python 测试和 4 项离线指令检查。各平台结果见[持续集成记录](https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml)。[历次真实数据回放](benchmarks/real/README.md)记录了导出和改稿检查。
- **文献复核**　从不同期刊和图型中抽取 100 篇，由其他 AI 会话交叉复读。39 篇论文的 42 条记录有来源冲突或关键定义待核，已单独标记。采用前请核对原始分图。
- **首稿表现**　一次单人三题盲评发现，免疫荧光图仍可能出现多余的通道色块。交付前需按最终尺寸检查通道标注。该评测仅用于发现具体问题。[盲评方法](benchmarks/reader/README.zh-CN.md)
- **隐私与科研判断**　Python 绘图工具安装后可在本地运行。分享检查报告前请检查文件路径和样本标识。科学解释及最终审图由研究者确认。

[配置示例](examples/jobs/README.md)　[Python 工具](biofigwink/references/tools.md)　[期刊规范核对](biofigwink/references/journal-specs.md)　[依赖说明](DEPENDENCIES.md)　[更新记录](CHANGELOG.md)　[参与贡献](CONTRIBUTING.md)
