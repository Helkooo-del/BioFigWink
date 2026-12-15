# BioFigWink 3.0.0

## From a reader question to a figure

The assistant reads the study design, units, scientific comparison and analysis history. Pick the narrowest view that preserves the evidence. Ask only for missing facts that could reverse the interpretation. Choose a mature assay-specific workflow before the general library. For processed embeddings and microscopy see [experiments](alpha2.md) and [atlas tasks](atlas-alpha.md).

For other single panels, consult [the view index](view-index.json) or run `python scripts/library_policy.py`. Each family lists its admissibility rule, questions, two data mappings and the limits of any literature analogy. Reject a recipe if its preconditions fail. A mapping is an example of an input structure. Never transfer its assay names, units, normalization, limits, source or caption to an unrelated experiment.

1. Check the raw headers against the example. For independent designs identify independent units first. Aggregate only when the analysis already defines the summary. Inspect exclusions, non-detects, missing visits and true zeros. Record every transformation in the legend or methods.
2. Use version 3, design `library`, a family, the reader question, relative files, a data mapping, final width_mm, caption and source. Give question the exact wording from the index internally. Adaptive questions include paired/change, association/relationship, trajectory/growth, identity/annotation, feature/localization, field/location and survival/probability. Optional facts include missingness, overlap and risk_table. Pair identity and table sizes come from the observations. Use actual UMAP coordinates for library identity and feature jobs. For other projections use the atlas workflow.
3. For high-throughput summaries report the layer, denominator, effect direction and filtering rules. Exploratory PCA uses row-standardized log2(1 + normalized count) on the supplied subset only. Never claim independent replication from selected genes or cells. Supply already held-out scores for classifier summaries. Interpret thresholds and Wilson intervals descriptively. State any smoothing, binning and limits. Keep reference curves and control groups distinguishable independently of color.
4. Run `python scripts/render.py job.json fresh-output`. Read the PNG at final size and compare the PDF, SVG and caption. Inspect flags, transformed axes, raster density and traces in result.json. A raster layer remains raster even inside SVG. A successful render requires a separate review of scientific meaning. When an important condition is absent, narrow the comparison or obtain the missing evidence.

A minimal assistant-generated job for matched measurements follows. The input has one row per matched unit and three columns named animal, day0 and day7. The identifiers must be unique.

```json
{
  "version": 3, "design": "library", "family": "paired", "question": "change",
  "files": {"table":"observations.csv"}, "width_mm": 89,
  "data": {"id":"animal","x":"day0","y":"day7","xlabel":"Day 0","ylabel":"Day 7","unit":"g"},
  "source":"Study worksheet, matched body mass",
  "caption":"Body mass in grams for animals observed at both visits."
}
```

## 同源证据和跨工具组图

先读原始方法和结果。按论文问题决定最小证据集合。定量表与照片至少核对研究、样品组和测量对象。若泳道次序无法证实，标注到可确认的层级。直接从 PDF 提取内嵌图时核对页面中的旋转、镜像、掩膜和裁框。保留原始页与变换记录，禁止美化或移动条带。

- `matched_blot` 读取 files.values 指向的 CSV，列名为 region、group、sample、value、normalized。每个区域在 files 中有一张同名灰度图。regions 以区域为键，值为左、上、右、下像素坐标，右下不含。display 为统一的显示上下限。order 首项与 reference 一致。仅用于已证实除以区域内参考组均值的归一化。每组至少两个独立样本，画各样本与均值及样本 SD。图注说明样本与泳道的匹配程度。
- `structure_function` 读取两份 PDB 和 files.values 表。residues 依次登记两个变体与三字母残基代码，files 用相同变体键。表的 variant 列逐行对应，readouts 为正值或零值的效率列名。核实 protein、chain、整数 site 和 ylabel。仅适用同编号、同源链和已确认的测定数据。按共同 Cα 刚体叠合，局部显示序号前后六位内且距参考位点小于 9 Å 的已解析残基。图注注明结构与功能研究的对象关系。误差定义未知时不得补写误差类型。
- `composite` 需另装 PyMuPDF。files 按阅读顺序列 2 至 12 份单页静态文件。panels 使用相同键，各自指定 role 为 measurement、image、design 或 diagram。check 为原图必须出现的文字数组，测量图必须包括带单位的轴标题。文字来自最终 PDF 回读。优先接收嵌入字体的原生 PDF。只接收可信、独立的静态 SVG，复杂样式请先在原应用导出 PDF。图片只作等比排版。程序尝试不同列数，当前工作阈值为 6 pt 和 300 dpi。超出限制时拆图或重导。保留原始工程，核对透明、遮挡、字形、坐标和编号。合并 PDF 中可编辑文字为主，SVG 在目标编辑器复核字体替换。
- Prism 的 `--contract` 接受 JSON，包含 value_axis、ticks 字符串数组和可选 context 字符串数组。轴标题应含单位。核对导回表、图页、显示范围与模板残留。校验文本和刻度之后仍需核对其空间位置与图元。Origin 接口及交接文件见[工具指南](alpha2.md#origin)。只有在本机原生程序确实完成运行并验证导出物时，才报告原生执行。
- 多图用 `python scripts/project.py paper.json output`。外层 version 为 1，figures 是具名任务，frozen 列出冻结图名。entities 逐个登记 study、role、id、display 和 uses。每条用途给 figure 和 panel 或 key。role 取 condition、channel、population、outcome、statistic。定量身份增加 unit、denominator、normalization，并与各图 measures 中同一 ID 的定义核对。外部面板必须在 check 中包含 display。条件别名按实验分别确认。改稿例为 `python scripts/project.py edit.json next --previous output --allow Related.width_mm`。核对 lock.json 中受影响图名和文件哈希。变更单位、归一化、分母、外部图源或冻结图时新开项目。
- 没有代码环境时，按同样顺序给出图稿方案、待核事实、图注和执行代码。在用户明确要求并有环境时执行。不得把未运行的软件或未看到的图写成已通过。

## Limits of the examples

The example library covers visual tasks and alternative ways to read the same evidence. It does not implement upstream inference for cell communication, enrichment, segmentation, tracking or clinical decision making. Import validated outputs under a matching scientific contract. Record whether a reference supports the layout, encoding or only the boundary of applicability. Color samples alone never establish biological roles. Keep source scans and private review notes local.

