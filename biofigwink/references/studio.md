# Studio 列映射与旧版项目复现

新项目从 [BioFigWink 5.0.0 工作流](v5.md)开始，使用 analysis 和 art_direction。下文的 comparison 输入和第 4 版命令供复现旧工程使用。

## 研究者输入

研究者只需给原始材料、实验设计、科学问题和想突出的意义。助手读取数据和已有分析。先区分受试者、样本、细胞和技术读数，再定估计量。若配对键、单位、分母、采样间隔或干预顺序会改变结论，且来源里没有答案，只就缺项提问。公开研究的样例字段不可移植到其他数据。

## 助手执行

先读[当前命令和实测边界](verification.md)。保留 prompt 原文，另填 comparison 归纳科学比较。输入问题中必要的单位、否定词、方向及限定条件须保留。

1. 运行 `python scripts/doctor.py`。可用 BFW_MATLAB、BFW_PRISM、BFW_SEURAT、BFW_PYMOL 说明本机可执行文件位置。发现路径只用于定位。
2. `python scripts/studio.py inspect measurements.csv` 读取列名、缺失和唯一值。按真实语义映射列。输入为相对路径。只在独立目录处理材料，拒绝外部脚本与未知工程的自动反序列化。
3. 助手在材料目录生成请求文件。保留研究者的原话。具体配对示例如下。

```json
{
  "version": 4,
  "files": {"table": "measurements.csv"},
  "data": {"id":"subject","x":"before","y":"after","xlabel":"Control","ylabel":"DEX","unit":"CPM"},
  "source": "Study accession and original assay",
  "prompt": "同一供体处理前后测量值和变化方向如何？",
  "facts": {"matched":true},
  "width_mm": 89
}
```

4. `python scripts/studio.py plan request.json` 检查列、分组、估计量和候选方案。规则为中英文有限词汇。助手要复核首选、排除条件与真实主张是否相符。输入可用已确认的同义表达，禁止把标准答案、图型键或固定图注塞入请求。一般 CSV 映射 x、y、group、id 和实际轴单位。结构用 pdb，流式事件用 events，图片用 image，配准通道加 other。特殊数据契约沿用 [图型库](release.md)。对低置信或不支持的问题使用专业入口并说明限制。
5. `python scripts/render.py request.json OUT`。先查 decision.json 的输入指纹、组序、候选、文献来源与实际对象，再核对 result.json 和图上刻度、单位、分组、缺测。看最终宽度下的 PNG、proof.png 和 grayscale.png。描述自动校验范围，补全图注里的生物学重复、统计定义、配对和来源。alt.txt 为初稿。对人类或临床结论复核实验系统。
6. 修改数据或主张后在新目录重建。单图材料位于 OUT/source。传入稿件信息可增加 journal、stage、article，支持提交阶段 initial、revision、production。独立复核用 `python scripts/figure_check.py OUT --journal nature --stage production`。[Nature](https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications/)检查可解析字号和物理大小。[Science](https://www.science.org/content/page/instructions-preparing-initial-manuscript)初投稿核对图注文件，正文图号与位置仍需查稿。[Cell](https://www.cell.com/figureguidelines)本轮未获取当前页面，保留待核状态。色觉模拟的阈值只用于定位可能难分辨的相邻色。

## 依据与画面

[文献规则](paper-rules.md)在绘图前运行。50 种画法有同型参考，95 种仅借鉴有条件的视觉属性，其余 8 种采用工程默认或方法规范。项目中用 colors 指定按身份索引的颜色，禁止给不相同的细胞群硬套同一颜色。核对 point_area_pt2、cmap 和实际宽高比，密集投影允许进一步缩点。区分剂量轴、单一处理、独立组、配对、个体内轨迹及构成分母。发表前人工复核字距、图例与重叠。

[图文摘要](ga-review.md)先核实题目、对照、关键发现、因果方向和结论边界，先核对图注证据，再看 360 px 缩览。无独立证据时使用关联线或并列，不补机制。六份已编排的案例可以离线复现。新研究的自动输出需按具体生物对象继续精绘。

## 原生接口与复核

所有命令使用新的工作目录。商业软件单独安装，禁止将桌面会话当作批处理目标。依赖按各后端单独安装。保留原图及原始工程。只有明确请求执行原生软件时才启用该软件。需要开发者新增连接时参考[适配器说明](adapter.md)。

- MATLAB 信号由 files.signal 输入。prompt 决定时间信号、功率谱、时频、标定、循环伏安或电极坐标。data 提供 names、xlabel、ylabel、采集间隔上限 gap、事件时刻 event_times。谱估计还需 fs、window、reference、unit、time_unit。无列名数值 CSV 以时间为第一列。带标题的文件需 header_rows 为 1 和 index，严格核对通道顺序。MAT 支持到 v7.2 的实数矩阵，需指定 variable。先用 studio 准备。若指定本机 MATLAB，运行 `python scripts/source_bridge.py request.json NEW --execute`。批处理将在新进程重开本次生成的 FIG。独立验证使用 `python scripts/matlab_bridge.py verify NEW`。Base MATLAB 两个 Linux 版本已测试。Windows、Engine 和电极空间图未原生验收。
- Prism 使用 `scripts/prism.py`。保留命令、原项目、数据回读和原生导出。固定组名、未知统计注释或刻度不全则阻止直接交付。针对已识别的 Before-after 模板，`python scripts/prism_pairs.py ORIGINAL OUT "Response (ms)"` 核对每条配对线与 TSV，再单独生成带标签层的 SVG 和 PNG，需要 resvg-py。原生工程仍保留模板限制。不同模板须重验。
- R/Seurat、PyMOL 由 `python scripts/native_tools.py seurat matrix.csv settings.json OUT Rscript完整路径` 和 `python scripts/native_tools.py pymol input.pdb settings.json OUT PyMOL环境的python完整路径` 调用。Seurat 指定 source、id、group、x、y、features 和 layer。umi 要给 total 列，必须用全库总量。ln1p_cp10k 使用已处理层。R 端需要 Seurat、Matrix、ggplot2、jsonlite。避免从标志物子集估计全库深度。PyMOL 指定 source、chain，首模型核对 Cα 序列与坐标。
- FlowKit 用 `python scripts/cytometry_replay.py INPUT.fcs SAVED.wsp OUT`，两次独立读取保留门树、成员指纹和父群计数。结果限于兼容的工作区。未调用 FlowJo。Scanpy 读取 files.h5ad，data 指定 group、features、embedding 和 layer，保留条码、原坐标与表达层。
- Origin 和 Fiji 先交接再核验。Origin 以 backend 为 origin 搭配时间序列或标定数据，调用已有 origin_bridge 生成表格，真实 OPJU 需在有许可机器重开。Fiji 只交接声明通道的单平面无损图，使用 data.box 的左上、右下像素边界与 channel。宏目录参数须带末尾分隔符。调用 source_bridge.check_crop 对照原始像素。多通道栈先用 Bio-Formats 核实系列与 C、Z、T 索引。

## 项目返修

`python scripts/manuscript.py project.json OUT --previous PRIOR`。新项目省略 previous。项目格式包含 study、panels、sheets、colors、frozen。panels 中每个键对应独立请求，可用 shared_colors 关联项目配色。导入已核验的 Seurat 面板提供 audit、files.table 和 source。sheets 形如 {"Main":[["Map"],["Markers"]]}。拼版依赖独立安装的 PyMuPDF。验收时核对锁文件、变更差异图、各层的原始统计量和正文图注。先独立记录解冻理由，再进行内容修改。快照源材料和软件工程须留在同一项目根目录。分发前单独排除未获授权的数据、作者路径和受许可约束的原生模板。

## 柱状图的边框

柱边框按最终尺寸决定。浅色或空心柱、带误差棒或叠加个体点的分组柱优先用细轮廓。对比清楚的独立色块、密集窄柱和直方图通常不描边。堆叠柱只在分界不清时加细边。图例同步，散点不加白边。默认使用 [auto](bar-outlines.md)。仅当作者明确要求时，助手在请求中填写 bar_outline 为 on、off 或 preserve。SVG 回读和判断理由见 result.json 中的 metrics.bar_outlines。原生软件按项目样式执行，保留原始工程。

## 分类横轴的终稿检查

对计数柱、分组比较、箱线图、小提琴图和配对图等，计划中的 `tick_angle: null` 表示需要排版后测量。在 `result.json` 的 `metrics.print.category_ticks` 查看实际角度、标签和最小间隔。横排居中，斜排右端锚定。以实际字形外框沿局部坐标轴的投影检查间隔，依次尝试 0°、30°、45°、60°。默认间隔下限取字号的三分之一与 1.5 pt 中的较大值，属于本工具的排版选择。组图时检查相同类别在不同分图中的顺序和对齐方式。

受限布局先在原宽度内增加高度。仍无可读方案时，在目标期刊栏宽允许范围内拓宽，或按科学问题分面后再渲染，复核完整组名和顺序。不得为消除重叠而缩小至不可读、截断名称或自动转为竖排。保留连续数值轴和专用矩阵的独立规则。检查最终 PNG、PDF 和 SVG，尤其是第一组与纵轴零刻度的距离及末组右边界。
