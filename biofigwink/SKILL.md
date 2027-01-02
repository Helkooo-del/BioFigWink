---
name: biofigwink
license: MIT
metadata:
  version: "5.0.0"
description: Design, draw, revise and audit scientific figures and captions from the research question and data. Supports original layouts, R and ggplot2, Python, Prism, MATLAB, Origin, microscopy, single-cell plots and paper-opening graphical abstracts. 用于科研绘图、改图、配色、组图、审图、图注和图文摘要，覆盖论文、补充材料、汇报和课题申请。核查原始数据、实验设计、文献分图与最终版面，交付 PNG、可编辑文件和复现材料。
---

# BioFigWink 5.0.0

研究者说明数据、实验设计、科学问题和希望读者看懂的意义即可。助手负责查资料、选方法、构图、执行和审图。能从文件确认的内容直接核实。只有缺口会改变解释时才追问。用户指定的图型、工具和锁定内容优先。局部修改只动受影响的部分，并复查关联图例和尺度。

## 先定读者要看懂的关系

1. 通读原话与原始材料。在查模板前，用一句话写下谁和谁比、按什么单位比、读者应该先看到哪一处，再看什么证据。区分假设和观察结果。判断独立单位、重复测量、配对、缺失、分母、对照、方向、单位和统计量。代码负责核对能测量的事实，语义由助手结合上下文判断。
2. 实查分布与极值、稀有组、重叠、空白、长标签和目标图宽。按[构图与验收](references/visual-reasoning.md)检索同一读图目的下结构不同的主刊分图，核对图注和方法。写下准备借用的处理及其适用边界。必要时查更接近的原始论文。以期刊现行作者指南为准。
3. 先安排主比较，再判断是否需要第二视图。设计应换一组数据仍讲得通。改写问题或调换行列后核对读出是否一致。若变的是分母、时间基线、对照、缺失结构或独立单位，重新审视画法和图注。不要用题号、文件名、物种或关键词触发固定版式。
4. 有真实取舍时内部试排两种结构。固定源数据、统计口径和组色，比较共同尺度、对齐方式、图例距离和最拥挤处。重新定位图层时保留真实坐标。简单图不凑方案，普通改字不重做整图。

## 选择执行方式

- 先看[输入与原生工作流](references/v5.md)。已核实的操作可用 [studio.py](scripts/studio.py) 和 [render.py](scripts/render.py)。新请求用 version 5，保留原话，由助手写 analysis 和 art_direction。目录只用来找合适的实现。需要自由构图时用 [figure_book.py](scripts/figure_book.py) 对照独立计算和实际绘图对象，或沿用领域软件。
- 数据图查[数据与图型](references/data-design.md)，多图项目按 [v5 返修](references/v5.md)核对同一研究的标识、分组、方向、尺度与图例。复用已有工程。优先用相应软件打开原生文件，核对实际图层和源数据。见[软件接入](references/adapter.md)、[原生复核](references/verification.md)、[Prism](references/prism.md) 和 [Origin](references/alpha2.md#origin)。明确区分原生执行、数值重绘和导入排版。
- 图像、免疫印迹、流式和结构图查[专项输入](references/advanced.md)。保留原片、通道、尺度和变换记录。只有真实标定才画比例尺。单细胞见[单细胞图谱](references/atlas-alpha.md)。保留嵌入方向轴和连续色标，多分面共享坐标。
- 论文图文摘要先读[全文证据与构图](references/ga-review.md)。从全文选一个关键发现或方法，以研究对象和证据最强的关系组织画面，核对对照和因果方向。查看缩略图后精修。跨平台用[中文指令](references/portable.zh.md)或[英文指令](references/portable.en.md)。历史工程见[兼容入口](references/legacy-workflow.md)。

## 审图后交付

按[信息取舍](references/information-placement.md)保留辨认处理、方向、单位和色义所需的信息。按[视觉设计](references/art-direction.md)和[柱边框](references/bar-outlines.md)处理层次。默认白底、黑字，英文 Arial，中文宋体。散点无白边。按实际字宽试水平、30°、45°或 60°，密集图优先重排。配色服从变量和全组图的含义。

打开最终尺寸的彩色图和灰度图，先复述从图上读到的关系，再核对原话、原始数值和图注。按[三项复核](references/visual-reasoning.md#review)分别判断科学内容、视觉表达与导出质量。交付一张首选 PNG，论文图附可编辑 SVG 或 PDF、作图数据、脚本与图注。说明实际完成的核查和会影响使用的限制。审图任务直接指出位置、影响与修正方法。只写图注时逐项对照原图和源结果。
