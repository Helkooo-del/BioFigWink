# BioFigWink 公开文献索引

[数据文件](atlas.json)包含 1,000 篇原始研究的 1,100 张整图。2026 年 12 月整理，覆盖 2020 至 2026 年的 26 本期刊。Nature 37 篇，Science 39 篇，Cell 55 篇。按论文 DOI 去重，按来源图文件校验和去重。独立论文可能复用同一队列，不将其视为独立科学验证。原有[任务索引](decisions.json)还保留了早期案例，不将两个来源数直接相加。

第四轮[逐图笔记](readings.json)覆盖 1,100 张入库整图，每张核对一个或一组指定分图，另选 100 个 DOI 交叉复读。按 [画法与色彩](art-direction.md) 匹配适用条件。原始[窗口索引](regions.json)供定位及追溯。

## 如何查

在 biofigwink 目录运行以下命令。助手按任务读取少量候选。只读通用提示的环境应自行检索同类原图。

    python scripts/decide.py flow frequency
    python scripts/atlas.py blot --limit 4
    python scripts/atlas.py survival --journal "Nature Medicine"

先看任务索引中指定的分图及替代方案，再核对相关论文。候选按观察证据优先，同等证据优先分散期刊，默认每篇只取一个例子。无匹配时补查，复杂任务可分解为多个读图问题。只查到近邻场景时，保留证据缺口。

## 证据边界

- 从 [PMC](https://pmc.ncbi.nlm.nih.gov/tools/cloud/) 获取第一版全文 XML 与图像，核对 [PubMed](https://pubmed.ncbi.nlm.nih.gov/) 记录、DOI、文章类型和关联通知。要求研究正文、摘要、参考文献及多张有实质图注的图。筛掉综述、病例报告、撤稿、关注声明、勘误和更新关联。入选依据是可追溯性与绘图价值，未评价每项临床或实验结论。使用时复查当前更正。
- 早期 atlas.json 中 93 个 detail 是历史子集。新笔记按 DOI 和图号与其关联。未核清的来源差异保留在 review_flags。只分发索引和自行撰写的观察，不附原图和全文。
- 新记录的 cues 为整段图注的正则线索，scale 为比例尺，unit 为重复或个体，uncertainty 为误差或区间，key 为色标或点大小等，paired 含基线等宽松匹配。缺少命中不等于图中缺失。purpose 来自指定分图核对，可独立于自动标签。sha256 指 PMC 源图字节。
- overview 记录整张图中可见的粗略形式。caption 为图注关键词分类，可能命中其他分图。crosscheck 表示图注类别与整图中至少一种形式相容。二者未必位于同一分图。只有明确映射到所查任务的 detail 才按 panel_observation 返回，其余 figure_lead 供定位。未匹配时不会以关键词单独推荐。pixels 为源文件宽高，不可用作轴内长宽比或物理尺寸。
- 每次使用前，对照原图、图注和方法记录实验单位、统计量、分母、变换、独立重复、点线密度、颜色语义和轴内尺寸。原文未给出的信息留空。先在实际数据上试排，记录改编理由和一条不能照搬的条件。没有实测时不要补写字号、色号或精确比值。

## 颜色线索

每张整图等比缩至最长边不超过 360 像素。保留 RGB 极差至少 42、最大通道大于 65 的像素。各通道按 32 分箱，按频数从高至低取箱内中位色。每箱至少 15 像素且占全图至少 0.2%，与已取颜色的 RGB 欧氏距离大于 65，最多四种。ink 为空表示没有达到阈值的色块。检索返回 whole_figure_samples。其来源可能是染色、结构、插图或压缩混色。按[实际分图](finish.md)核对角色，不能据此判断组别或还原作者配色。

## 实施范围

[决策表](decisions.json)覆盖 20 类数据情景和 23 个读图问题。内置 Python 渲染器有配对、轨迹、嵌入、显微、差异表达、二维分组分布、免疫印迹、结构图像、传感器、生存、流式、标志物、空间表达、组织学 14 类入口。各入口只处理已说明的数据结构。差异表达使用已有分析结果，结构图组合已有视图。剂量、基因组轨迹、森林图、机制图、相关性和多面板任务可按指南定制。两个类别可以共用渲染手段。

- 原生 Prism 需要 Windows 程序和匹配的工程模板。当前验证覆盖两列配对表回读与图形导出。R 可以用相同的任务与源表独立作图。跨引擎核对配对、单位与变换，分别记录软件与版本。
- 对已知格式的任务，先用 [render.py](../scripts/render.py) 生成首稿。有实质分歧时，用 [drafts.py](../scripts/drafts.py) 比较配对变化、显微定位或生存支持度。其他场景由助手按任务索引制作第二版。统一检查文件摘要、观测、方向、重复、坐标、标注、灰度、色觉差异及最终栏宽。图像检查和定量核验分开记录。无运行环境时只声明完成了设计或代码。
- 本轮 12 项开发回放及 29 项公开任务的 89 mm 与 180 mm 压力测试用于发现工程缺陷。回放包含同一数据的不同栏宽，不能据此推算首次交付可用率。盲评方法见[评测说明](https://github.com/Helkooo-del/BioFigWink/blob/main/benchmarks/reader/README.zh-CN.md)。

## English summary

The atlas links 1,100 figures from 1,000 papers in 26 journals. readings.json adds a focused panel reading to every figure. A separate review covers 100 papers. Match DOI, figure and panel before comparing methods, marks and colour roles. The historical detail field is a smaller subset. Image samples describe local JPEG pixels. Authored palettes and journal font sizes cannot be recovered from them.
