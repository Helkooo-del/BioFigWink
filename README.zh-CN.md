# BioFigWink

[English](README.md)　[示例与复现说明](examples/README.md)　[MIT 许可证](LICENSE)

面向生命科学研究者的通用 AI 绘图指令、Codex 技能和 Python 工具。从原始观测与实验设计出发，选择图型、排列证据、检查成图，导出可编辑的 PDF、SVG 和高清 PNG。

[下载 1.0.0](https://github.com/Helkooo-del/BioFigWink/releases/tag/v1.0.0)　[快速上手与改稿](CHANGELOG.md)　[14 种绘图配置](examples/jobs/README.md)　[不同 AI 的用法](portable/README.md)

[七组真实数据的完整图注](examples/atlas/图注.md)　[数据来源与复现步骤](examples/atlas/README.md)

## 选择使用方式

- **普通 AI 对话**　粘贴[精简版](portable/BioFigWink-Lite.zh.md)，或随任务附上[完整版](portable/BioFigWink-Universal.zh.md)。仅支持对话的平台可以生成绘图代码和图注，执行与看图能力取决于平台。
- **Codex**　按下文安装[技能](biofigwink/)，用 `$biofigwink` 调用。
- **Python**　安装依赖和 Arial 后，在仓库根目录执行以下命令即可用真实 GEO 数据出图。每次指定新的输出目录。

```bash
python biofigwink/scripts/render.py examples/geo/paired.json geo-output
```

确认各列含义后可将 `kind` 设为 `auto`。程序按实验结构选择图型，结合[分图记录](biofigwink/references/panels.json)调整配色，并根据显微图原始像素重新排版。

## 1.0 验证范围

用 [12 个领域的 29 个真实数据案例](benchmarks/real/README.md)分别绘制 85 mm 和 174 mm 两版，共 58 张主图。另用三套稿件验证改稿流程。单改 Fig2 时，其他六张图的文件逐字节一致。整组改为 89 mm 后，再核对输入、关键指标和颜色映射。[早期试验记录](benchmarks/pilot/README.md)与[跨系统测试](https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml)可查。

[专项绘图与整篇改稿](biofigwink/references/advanced.md)支持显微、组织、流式、单细胞、空间转录组、生存曲线等任务。可用下列命令体验局部换栏及[期刊检查](biofigwink/references/journal-specs.md)。Nature 部分尺寸可自动检查，Science 提供清单，Cell 具体要求需核对当前指南。

```bash
python biofigwink/scripts/doctor.py --chinese
python biofigwink/scripts/project.py examples/geo/paper.json draft
python biofigwink/scripts/project.py examples/geo/single.json revision --previous draft --allow Fig1.width_mm
python biofigwink/scripts/journal.py revision
```

Qwen 和 DeepSeek 已有使用指引与离线核对题，本版未实测模型推理，未组织独立人工盲评。

### 细胞荧光显微成像

![细胞荧光显微成像](examples/atlas/microscopy.png)

MCF7 与 A549 的 NF-κB 免疫荧光。首行白框对应下方两个单通道和合并图。原片由 Ilya Ravkin 提供，来自 [BBBC014v1](https://bbbc.broadinstitute.org/BBBC014)，按 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) 裁切、伪彩合并和标注。

### 空间转录组

![空间转录组](examples/atlas/spatial.png)

同一张小鼠脑冠状切片的 H&E 组织图与 2,702 个测点的空间表达。根据 [10x Genomics](https://www.10xgenomics.com/datasets/mouse-brain-section-coronal-1-standard-1-1-0) 原图裁切和计数重绘，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。

## 真实数据实例

![GEO 配对数据对照](examples/geo.png)

GSE52778 中 4 个气道平滑肌细胞系的 8 个样本。左图由 Prism 10.6 原生导出，右图用 Python 独立绘制。两者使用相同 CPM 和纵轴范围，保留三个接近的对照值。查看[基因计数与复现说明](examples/geo/README.md)以及 [Prism 调用说明](biofigwink/references/prism.md)。Prism 需另行安装并使用合适的项目模板。

## 安装

在独立 Python 环境中运行，推荐 Python 3.12。

```bash
git clone https://github.com/Helkooo-del/BioFigWink.git
cd BioFigWink
python -m pip install -r biofigwink/requirements.txt
```

将内层 biofigwink 文件夹复制到本地 Codex 技能目录。Windows PowerShell 默认位置如下。已有同名自定义版本时先单独备份。

```powershell
New-Item -ItemType Directory -Force "$HOME/.codex/skills" | Out-Null
Copy-Item -Recurse biofigwink "$HOME/.codex/skills/"
```

macOS 和 Linux 可用 `mkdir -p ~/.codex/skills && cp -R biofigwink ~/.codex/skills/`。需要时重新启动 Codex。尝试以下指令。

> $biofigwink 请用 examples/geo/GSE52778.csv 中的 CPM 绘图，按 cell 配对两种 dex 条件。保留各细胞系的表达值与变化方向，检查单栏尺寸下的重合点。

## 更多真实数据图例

### 结构生物学

![结构生物学](examples/atlas/hemoglobin.png)

根据 [PDB 4HHB](https://www.rcsb.org/structure/4HHB) 晶体坐标呈现人脱氧血红蛋白四聚体与血红素口袋。

### 单细胞免疫学

![单细胞免疫学](examples/atlas/pbmc.png)

按条形码将 2,638 个细胞的 Scanpy 注释与 16 个标志基因的原始计数匹配。数据来自 [10x Genomics PBMC3k](https://www.10xgenomics.com/datasets/3-k-pbm-cs-from-a-healthy-donor-1-standard-1-0-0)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。

### 配对转录组

![配对转录组](examples/atlas/airway.png)

GSE52778 的四个细胞系，按细胞系配对比较地塞米松处理和对照。

### 生态学

![生态学](examples/atlas/penguins.png)

342 只南极企鹅的形态实测值与各物种的边缘分布。

### 植物生理学

![植物生理学](examples/atlas/grass.png)

12 株稗草在七个二氧化碳浓度下的光合响应。

[完整图注](examples/atlas/图注.md)　[复现命令](examples/atlas/README.md)　[离线测试](examples/README.md)

[工具接口](biofigwink/references/tools.md)　[选图方法](biofigwink/references/data-design.md)　[视觉复核](biofigwink/references/review.md)

数值脚本可以独立运行。由助手查阅文献时需要相应访问权限。自动检测提供疑点，实验单位、证据强度和最终版面仍需复核。公开质检记录前请移除本地路径和敏感标签。
