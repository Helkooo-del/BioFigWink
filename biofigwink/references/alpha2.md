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

按[图形摘要设计与证据规则](overview-design.md)做论文开篇图。研究者只提供文章或主要发现即可，内部任务见 [job.json](overview-example/job.json) 和 [evidence.json](overview-example/evidence.json)。入口仍为 scripts/render.py。用 scripts/overview_examples.py 检索同类构图。图内只保留一个主发现，其他实验留在依据文件和必要的图注里。

对照单个结果时另用 visual_summary 的 paired_readout 或 class_markers。前者检查指定方向与每一对实际数值，后者按全部类别计算含零均值，核实每个标记的最高均值类别。此路径只供局部结果解读。
