# BioFigWink 3.0.0-alpha.2

## 实验选择

研究者用自然语言描述设计。助手核实来源、测量单位、条件、重复层级、时间与缺测。沿用 [pipeline.md](pipeline.md) 的 files、table、roles、order、labels、source、caption 和单位。将任务的 version 设为 3，以下为 design 和 question 配对。禁止预写 panels 和高度。width_mm 可按最终版面提供。

- independent 用 variation。每个独立单位一个实心点，围绕均值和样本 SD 横向避让。只有汇总表时用 summary 和 estimates，保留 statistic，若有区间则给出 low、high 和 interval 的定义。
- paired 用 change。两条件每个 ID 各一行。横向避让保留配对。禁止以组均值补齐缺失配对。
- longitudinal 根据问题选择 trend、endpoint、coverage、growth 或 trajectory_and_coverage。最后两种分别显示趋势加终点，以及再加个体矩阵。时间轴带单位，连线需要 max_gap，终点需 at 和含单位的 endpoint_label。每时点按实测值算均值。按需报告可用 n、失访和缺测，严禁把缺测变成零。
- dose 用 response。核实 sampling 为 repeated 或 independent，剂量为数值横轴，按组计算观测均值。
- microscopy 用 localization 或 intensity_profile。核实原始通道、配准、范围、ROI 和条件。DAPI 双通道任务可自动匹配蓝绿显示色。通道仅标一次名称，单通道与合并保持一致。固定浓度入图注，实际比较剂量时明确 compare 含 dose。剖面来自原始像素列均值。没有标定就不添加比例尺。
- immunoblot 用 bands。保留连续裁切、边框、泳道下方处理组和可核对的分子量。cytometry 用 frequency。核对计数、父群与百分比。没有门控数据时不重建门。

## Origin

Python 主环境不强制安装商业软件。只在具备有效 Origin 桌面安装的 Windows 上，用独立外部 Python 和官方 originpro、OriginExt，运行前阅读 [OriginLab 文档](https://docs.originlab.com/externalpython/)。勿在用户打开的工程或内置 Python 中调用，勿自动修改注册表。

1. 运行 python scripts/origin_bridge.py probe。探测不启动桌面软件。
2. v3 时间或剂量均值图的内部任务加入 origin 对象。沿用主图同一份数据、组序、样本量和颜色。时间轴已有 max_gap 时可用空对象。剂量轴需说明可连接的最大间隔。数学标签可将下标 2 和负指数转换为等义 Unicode。任务目录自动包含 worksheet.csv 和 origin.json。
3. 普通对齐 XY 表也可用 python scripts/origin_bridge.py prepare xy.json handoff。指定 file、columns（第一列为 X）、kind（line、line_symbol 或 scatter）、xlabel、ylabel、colors、source 和 caption。连线需要 max_gap，缺测或不适于连接时拆段。交接后核对来源与数值。
4. 图页需要原生输出时运行 python scripts/origin_bridge.py run handoff fresh_native。使用自动生成的材料时以图目录代替 handoff。仅在工作表、重开后的系列、颜色、轴标题、范围、PNG 和 PDF 读回成功时返回 native_reopened。复看字号、图例和页边距。Matplotlib 的 figure.png 保留在原目录。Origin 的 OPJU、PNG、PDF 和状态另存。无 Origin 环境只能报告 prepared。仅有 Python 模块、模拟调用或 CSV 不可声称完成原生验证。

## Paper overview

图形摘要用于论文开头。先看题目、摘要、主要结果和对应分图。用一句话提炼全文贡献，画面保留研究对象与理解机制所需的空间关系。实验流程只保留解释结论所需的部分。通读一遍确认图像独立可读，不堆图表和数字。参考 [Cell Press 总览指引](https://crosstalk.cell.com/hubfs/Files/GA_guide.pdf)，以目标期刊当次要求为准。

任务使用 design 为 graphical_abstract、question 为 paper_overview、format 为 square 或 wide，files.evidence 指向同目录证据 JSON。context_confirmed 仅在确认插图与研究对象对应后置为 true。caption、source 含来源和比较基准。参考 [任务](overview-example/job.json) 和 [证据](overview-example/evidence.json)。

证据对象包含 study、context、illustrations、takeaway、support 和 claims。每项独立比较记录 id、condition、comparator、outcome、readout、direction、evidence、locator、observation、symbol。方向为 higher、lower 或 unchanged。已观察的比较用 measured，明确提出的模型用 proposed，后者给虚线和文字。不要把方向性观察解释为直接结合。图中的比较、预测和标题逐一核查原文，软件只验证结构与文件一致性。

当前自动布局支持同一语境下 1–3 个并列比较。预置 airway、smooth_muscle、kidney、nuclei、cell，结果符号有 rna、protein 和 rna_protein。自绘插图可在 vectors 下按名称给出路径数组，每条用 points 指定 0–100 局部坐标的起点及三次贝塞尔控制点、终点三元组，配 fill 与 stroke。保留原始标本边界与真实比例。复杂空间机制或多层反馈需单独构图并逐条核实。缩到目标宽度复看焦点、留白、文字、箭头方向与比较基准，黑白条件下也要读得懂。

对照单个结果时另用 visual_summary 的 paired_readout 或 class_markers。前者检查指定方向与每一对实际数值，后者按全部类别计算含零均值，核实每个标记的最高均值类别。此路径只供局部结果解读。
