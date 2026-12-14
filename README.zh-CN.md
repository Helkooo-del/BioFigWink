# BioFigWink

[English](README.md)　[1.0.0 正式版](https://github.com/Helkooo-del/BioFigWink/releases/tag/v1.0.0)　[真实数据图集](examples/atlas/图注.md)　[MIT 许可证](LICENSE)

用真实生物数据绘制论文插图。BioFigWink 根据实验设计选择图型，参考同类文献确定配色和比例，按最终栏宽检查成图，导出高清 PNG、可编辑 SVG 和 PDF。

![外周血免疫细胞的 UMAP 分群和 16 个标志基因的表达点图](examples/atlas/pbmc.png)

**单细胞免疫学**　同一位供者的 2,638 个细胞。左图沿用 Scanpy 的八类注释，右图按细胞条形码匹配 16 个标志基因的计数。圆面积表示检出比例，颜色表示平均对数表达量。[10x Genomics PBMC3k](https://www.10xgenomics.com/datasets/3-k-pbm-cs-from-a-healthy-donor-1-standard-1-0-0)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[处理方法与图注](examples/atlas/图注.md)

**从科学问题开始**　只需说明数据结构、变量含义和读者需要看懂什么。助手按[选图流程](biofigwink/references/decision-guide.md)查找[相近文献分图](biofigwink/references/decisions.json)，核实原图并比较方案。主分支配对渲染器可分别展示两次测量的水平分布、个体增减或配对原值。

**主分支已收录 500 篇原始研究**　[文献索引](biofigwink/references/atlas.md)覆盖 26 本期刊的 600 张图。[选图表](biofigwink/references/decisions.json)按 23 个读图问题给出候选和限制。配对变化、显微定位和生存分析可[内部比较两版](biofigwink/scripts/drafts.py)，复核数据和图注后交付一版。

**源表复核**　主分支的渲染器会[对照 SVG 文字和 CSV 数据](biofigwink/references/brief.md)，提示复核单一剂量、成组列出的估计值与区间、样本编号。绘图助手还需判断哪些编号用于追踪同一样本。工具在本机运行，保留原图。

**主分支开发版**　[任务书预检](biofigwink/references/brief.md)将核对清单和绘图任务分开，减少模型擅自添加的版式要求。[图上该留什么](biofigwink/references/information-placement.md)用九篇论文的实例区分图内标注、图注、方法和源记录。单一处理与对照优先标组名，浓度和时长随比较目的取舍。配对图默认隐藏内部编号，免疫印迹可合并连续同组的标签。生存图默认另存 risk.csv，临床图可将 risk_table 设为 inline。使用这些更新请取主分支源码。1.0.0 下载包保持原版。

## 选择使用方式

- **Codex**　[下载技能包](https://github.com/Helkooo-del/BioFigWink/releases/download/v1.0.0/BioFigWink-1.0.0-skill.zip)，将解压出的 `biofigwink` 文件夹放入技能目录，按下文安装绘图依赖。输入 `$biofigwink` 调用。
- **其他 AI 助手**　[下载中英文通用包](https://github.com/Helkooo-del/BioFigWink/releases/download/v1.0.0/BioFigWink-1.0.0-portable.zip)，或直接粘贴[精简版](portable/BioFigWink-Lite.zh.md)。按[当前环境的能力](portable/README.md)选择生成脚本或直接执行绘图。
- **Python**　[下载完整源码](https://github.com/Helkooo-del/BioFigWink/archive/refs/tags/v1.0.0.zip)，进入解压后的仓库目录。安装 Arial 后，可用自带的 GEO 数据生成第一张图。重复运行时换一个输出目录。

```bash
python -m pip install -r biofigwink/requirements.txt
python biofigwink/scripts/doctor.py
python biofigwink/scripts/render.py examples/geo/paired.json geo-output
```

打开 `geo-output/figure.pdf`，核对四个细胞系的配对关系和三个相近的对照值。[14 种绘图配置](examples/jobs/README.md)中，配对、时间序列、细胞嵌入和荧光通道图在指定列含义后可用 `kind=auto`。其他十类需[明确指定图型](biofigwink/references/advanced.md)。

## 真实数据实例

### 用 Prism 和 Python 绘制同一组配对数据

![GEO 配对数据对照](examples/geo.png)

GSE52778 中 4 个气道平滑肌细胞系的 8 个样本。左图由 Prism 10.6 原生导出，右图用 Python 独立绘制。两者使用相同 CPM 和纵轴范围，保留三个接近的对照值。查看[基因计数与复现说明](examples/geo/README.md)以及 [Prism 调用说明](biofigwink/references/prism.md)。Prism 需另行安装并使用合适的项目模板。

### 细胞荧光显微成像

![细胞荧光显微成像](examples/atlas/microscopy.png)

MCF7 与 A549 的 NF-κB 免疫荧光。首行白框对应下方两个单通道和合并图。原片由 Ilya Ravkin 提供，来自 [BBBC014v1](https://bbbc.broadinstitute.org/BBBC014)，按 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) 裁切、伪彩合并和标注。

### 空间转录组

![空间转录组](examples/atlas/spatial.png)

同一张小鼠脑冠状切片的 H&E 组织图与 2,702 个测点的空间表达。根据 [10x Genomics](https://www.10xgenomics.com/datasets/mouse-brain-section-coronal-1-standard-1-1-0) 原图裁切和计数重绘，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。

## 1.0 验证记录

- **绘图与换栏**　[12 个领域的 29 个案例](benchmarks/real/README.md)各绘制 85 mm 和 174 mm 两版，共 58 张图。部分案例共用同一研究的数据。
- **整篇改稿**　[三套测试稿件](benchmarks/real/results/papers.jsonl)各含两张主图和一张补图。单改 Fig2 后，其他六张图的导出文件逐字节一致。整组改为 89 mm 后核对了输入、关键指标和颜色映射。
- **软件测试**　[正式版的 6 组测试](https://github.com/Helkooo-del/BioFigWink/actions/runs/49209524548)全部通过，覆盖 Windows、macOS、Linux 和 Python 3.11、3.12。真实数据批量绘图另在 Windows 上完成。
- **跨模型**　提供 Qwen 和 DeepSeek 的使用指引与[四道离线核对题](portable/README.md)。两款模型的实际推理表现尚未验证。

### 匿名读图评测

同一组数据和提示词，固定模型、时间和工具权限，只更换绘图技能。每题随机排列两张匿名首稿，先由读者选择，再核对数据。第一眼偏好和科学准确性分开记录。目前已提供[单人评测方法](benchmarks/reader/README.zh-CN.md)与[空白评分表](benchmarks/reader/ballot.csv)，尚无评测结果。

### 试一次局部改稿

[专项绘图与整篇改稿](biofigwink/references/advanced.md)支持显微、组织、流式、单细胞、空间转录组、生存曲线等任务。可用下列命令体验局部换栏及[期刊检查](biofigwink/references/journal-specs.md)。Nature 部分尺寸可自动检查，Science 提供清单，Cell 具体要求需核对当前指南。

```bash
python biofigwink/scripts/doctor.py --chinese
python biofigwink/scripts/project.py examples/geo/paper.json draft
python biofigwink/scripts/project.py examples/geo/single.json revision --previous draft --allow Fig1.width_mm
python biofigwink/scripts/journal.py revision
```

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
