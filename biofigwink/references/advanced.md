# 专项绘图与整篇论文

先运行 `python scripts/doctor.py`。需要中文时加 `--chinese` 检查宋体。使用已准备的数据与原图，明确各列角色、坐标变换、统计量来源、图注和单位。基础四类见[工具说明](tools.md)。以下类型须明确指定 kind。共同字段为 version（1）、kind、width_mm、source、caption 和 files。files 是角色到相对文件名的映射。配置文件所在目录是数据根目录。

| kind | files 所需键 | 数据与其他参数 |
|---|---|---|
| survival | data | CSV 含 id、days、event、arm。每人一行，事件 1，右删失 0。指定 arms、palette、time_origin。主分支的 risk_table 默认 supplement，将各组各刻度事件前的在险人数导出至 risk.csv，图注附索引。临床报告或需在图中判断随访支持度时显式选择 inline，与时间轴对齐。两种方式都保留完整在险计数记录。仅支持统一起点的单终点右删失。禁止把延迟入组、多状态或竞争风险数据直接套用。 |
| markers | data | CSV 每行一个 barcode，含 group 和非负表达列。指定 genes、groups、units，可用 labels 映射显示名，donors 记录供者数。面积表示大于零的比例，均值含零。 |
| spatial | data、image | CSV 含 barcode、x、y、total 和两个基因的非负计数。按左上角像素原点提供已经配准的坐标。指定 genes、image_size、stain、diameter_px。展示 log1p 每万计数，两个基因共享色标。 |
| histology | image | roi 依次为左上角 x、y、宽、高。标尺需要 um_per_pixel、bar_um、calibration_source。无可靠标定时保留无标尺版并说明。 |
| flow | counts、events | CSV 含 sample、parent、count。NPZ 的 xy 为代表样本全部父群事件，vertices 为同坐标门多边形，无可靠门线时留空数组。指定 sample、parent、population、transform、bounds、xlabel、ylabel。检查分母与范围外事件，图注注明。 |
| differential | data、heat、samples | 结果表含 id、log2FoldChange、padj，可有 symbol。heat 为 id 与各样本的非负归一化计数，samples 含 Run、dex，可有配对键 cell。指定 conditions、labels、gene、alpha。第二条件相对第一条件，方向必须先从原分析核实。零 P 值需明确处理，禁止静默替换。 |
| distribution | data | CSV 指定 group、x、y、xlabel、ylabel、palette。每组相同位置的点面积按重数显示。核对未展示的缺失行。 |
| blot | image | 输入连续原片，orientation 为 as supplied，image_size 为宽高像素。lanes 为从左到右的 id、x、label 记录。label 使用可读条件名，默认逐道标在下方。确认记录完整且相邻条目就是相邻泳道、同名重复可合并时，设 group_runs 为 true。仅连续的同名泳道共用组标，空道、未列出的泳道或需逐样本核对时保持默认值。可选 kda 为由上到下的分子量、像素 y 对。禁止推测条带、改动信号或隐去拼接。 |
| structure | coordinates、overview、detail | PDB 文本及两张已核验的结构渲染图。该适配器检查 pdb、chain 和单个血红素铁。其他结构保留原生脚本，按配体及链验证。 |
| sensor | 每个读出一个 CSV | 每表含 x、y。readouts 逐表提供 mode（points 或 trace）、xlabel、ylabel。轨迹另需 max_gap 和 color。技术重复、独立器件和独立实验分别说明。 |

荧光 field 的 single_channel_mode 默认为 matched，单通道按合并图的颜色展示。明确要求灰度时设为 grayscale，合并图及定量不变。已知通道颜色在 channels 中逐项指定。自定义多组图用 conditions.condition_labels 决定组名，按比较目的传入 compare，再用 fluorescence.channel_views 生成同色单通道和合并图。

荧光 field 可设 roi_profile 为 true，显示同一裁切区内每列像素的平均原始强度。不要将显示阈值或伪彩混入定量，不以像素数作为样本数。缺字时修复字体或采用合适的科学排版，再检查三种导出。

## 多图修订

以项目清单中的 figures 字典为准，每个键是图号，每个值是一份完整绘图配置。文件相对于项目清单。shared 数组可声明必须相同的 attribute 和生效的 figures 名单。主图和补图采用相同的颜色语义。

    python scripts/project.py paper.json draft
    python scripts/project.py revised.json revision --previous draft --allow Fig2.width_mm
    python scripts/journal.py revision

只授权实际要求修改的字段，可重复使用 --allow。支持 width_mm、caption、xlabel、ylabel、change_label、risk_table。核对文字中的单位与统计事实。更改结果、门限、组序或分析方法需要另立经批准的输入版本。程序比较输入字节、关键指标和颜色，复用未改图，核对输出哈希。检查失败会停止该次项目导出。lock.json 含相对文件名、源信息和配置，交接前脱敏并另行提供获准输入。

journal.py 输出技术检查范围和人工待查项。只对工具能测量的文件与图元负责，不能替代投稿前逐项核查。
