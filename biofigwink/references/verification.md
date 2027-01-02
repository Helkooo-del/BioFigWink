# 历史复核记录与软件接入

以下实测记录来自 v4.0.0，保留供旧工程复现。新任务请读 [v5 工作流](v5.md)和[三项复核](visual-reasoning.md#review)。

## 研究者只提供问题和材料

助手保留 prompt 原文，另写一句 comparison，说明比较对象、方向和目标统计量。对照原句检查否定条件和计量单位。示例为“按受试者匹配两次读数，比较每人随访减基线的变化与起始水平的关系”。不要在这句话中填写图型、软件、参考答案、分图编号或内部键。原始输入缺失关键列时保留缺项。plan 根据实际数据核验，逐列记录推断和输入事实。原句和归纳发生冲突时重新确认，切勿把模型的解释当作测得的事实。

参考 [Studio](studio.md) 运行 inspect、plan 和 render。先查 decision.json 中的 evidence、candidates 和 _v4，再读 result.json 中的 metrics.print、objects.crosscheck 和 flags。图外文本按源数据复核。对于独立组均值、独立组中位数和逐对连接图，objects.numeric 将 SVG 点、中心、区间或配对端点的纵坐标与原表比较，允许 0.02 pt 的渲染舍入误差。其他画法仅检查支持的对象、标签、分辨率和跨格式一致性。复杂图像、视觉层次、统计解释和因果方向需审阅。

## 已实测的独立程序

从技能目录执行，使用独立的新目录。软件、许可和用户自己的可信模板需另备。

- `python scripts/prism_native.py EXE TEMPLATE INPUT.tsv pairs "Response (ms)" OUT`。Windows Prism 10.6 的 Spaghetti plot 模板用于完整配对和时间曲线。配对每行两个同单位测量，顺序即方向。占位的前八个模板位置留空以保留全部真实图例。S1 等只标明原表行序。time 模式第一列时间严格递增，其余列为完整序列，最多 20 条。限定非负值。缺测、配对身份和入选个体须在准备原表时复核，不自动填补。
- columns 模式仅用于研究问题明确要求几何均值和对数尺度 t 区间的两个独立正值组，使用 Geometric mean 模板。每列一个组，可在短列末尾留空，结局写在图注，单位随短组名。普通算术均值和 SD 用常规独立组路径。三个模式均校验模板哈希、重开工程及导出表和 SVG，点或轨迹与源数值偏差上限 0.24 pt。时间示例仅使用各研究前八条完整序列，禁止将这一展示选择当作完整队列推断。
- `python scripts/imagej_batch.py JVM_DLL IJ_JAR PLANE SPEC.json OUT`。单通道无损平面。SPEC 是 source_bridge 显微图交接 crop.json 的 details 对象。实测 ImageJ 1.54g、Java 8 和 JPype1 1.5.2。独立进程运行两次，每次用源区域检验 TIFF 的位深、形状与每个像素。多维堆栈另行校验序列、通道及光学标定。此路径不调用 Fiji。
- `python scripts/bioformats_plane.py JVM_DLL JAR PLANE OUT` 使用另行下载的 [Bio-Formats 8.3.0](https://downloads.openmicroscopy.org/bio-formats/8.3.0/artifacts/) bioformats_package.jar，按发布方 SHA256 校验。独立进程两次读取测得的单平面数据后，与 Pillow 解码结果逐像素比较。实测两份 8 位灰度 PNG。无物理标定时保留空值，不绘制比例尺。16 位 TIFF 路径仍需真实数据验证。
- MATLAB 验证范围、Seurat、FlowKit、Scanpy、PyMOL 和 Origin 见 [软件说明](studio.md)。Origin 在缺少授权应用时仅交接，不标记为原生运行。

## 稿件和投稿

- `python scripts/revision.py SNAPSHOT PANEL PROPOSED.svg NEW`。在通过 lock 校验的旧稿之外保留两份原始字节和 review.json，区分用词、数字、字型、几何及未知变更。拒绝活动内容。外部修改不自动写回。核对可疑差异后更新源请求，再重建新快照。dependencies.json 和 response.csv 关联图元、数据列、正文引用、图注和受影响的整图。正文位置由项目 citations 按面板 ID 提供。
- `python scripts/submission.py PANEL OUT nature production`。研究论文支持 nature、science、cell 及 initial、revision、production。修回另传 `--previous PRIOR_PANEL`。review 放置候选稿件，local-only 留存源材料，不得直接上传整个目录。核对署名、许可、隐私、审稿回复和期刊当期要求。
- 截至 2026-12-17，[Nature](https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications/) 定稿检查部分字体要求。嵌入、标签、成图尺寸、文件完整性为工程检查。[Science](https://www.science.org/content/page/instructions-preparing-initial-manuscript) 和 [Cell](https://www.cell.com/figureguidelines) 最新正文未完整取得。缺少当期可核实的细则时，保持人工复核状态。成图分辨率不能替代原始照片的有效分辨率。
- [图文摘要](ga-review.md) 以研究结论和验证对照为起点。269 个构图记录均索引文中图注和原文线索。构图分布用于提示版面复核。6 个库内案例和 2 个外部案例有详细证据图，其余 263 个不自动推断箭头含义。

## 评测范围

2026-12-17 本地记录。初期题库为 42/100，复测 100/100。第一套独立新题首次运行时中文输入触发错误拦截，2/100，修复后 98/100。最终独立题库共 100 题，50 类各两题。宿主在读取答案前依据程序规则人工归纳 100 句比较目标。首轮 96 题选中允许画法，另有两题触发标签重叠筛查。直接输入原句命中 48 题。修正后同题重跑 100/100。三套题都复用既有研究材料。题目独立于选图实现，归纳者知道程序实现。结果衡量本次宿主辅助流程，不外推到新研究、读者满意度或其他模型。

## English summary

Retain the original request. The host supplies a concise natural-language estimand in comparison before planning. For 100 frozen questions on reused research materials, the host-assisted first run matched 96 allowed views. Two additional layout alerts left 94 automatic passes. Raw text alone matched 48. Earlier failures and repeat runs are reported separately above. Use the journal packet as a local review aid. Only the review directory is intended for possible sharing after permission checks.
