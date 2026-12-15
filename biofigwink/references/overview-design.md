# 论文开篇图形摘要

## 先选一项贡献

从摘要、主图、图注和讨论中找出最能改变读者理解的那一项发现。用一句话说清对象、比较或创新、变化和适用条件。对每个候选检查三件事。它能代表论文的新意吗？有对应的直接依据吗？用图形表现能否让读者更快理解？保留最符合三项的一个。若核心是方法，突出它让原先看不见的关系变得可见的那一步。只有两个解释会改变主旨，且文章本身无法解决时才问作者。

先在内部写下核心句。图中优先显示生物对象和变化。遮住底部总结和论文标题后，读者仍应能回答“什么对象、什么条件、发生哪种改变”。次要发现、重复结论、具体数值、无关剂量、实验操作和引用留在图注或证据表。保持从左向右或从上向下的阅读顺序。尽量共用上下文，避免不同实验被读成同一条连续通路。

## 按证据选画法

运行 python scripts/overview_examples.py "matched views" --journal Immunity。选择两张与用户问题相近的原图，检查实际图形和图注。检索优先考虑构图、期刊、是否有放大核查记录以及与目标比例的接近程度。仅有缩略图分类的结果供查找原图。不能从构图推断实验事实或直接复用图标。

- matched views 适合明确改变一个条件的比较。固定方向、形态、尺度和共用刺激，直接标两组，只让发生变化的对象获得强调。参考 [Immunity](https://doi.org/10.1016/j.immuni.2022.12.014) 的位置对应与 [Molecular Cell](https://doi.org/10.1016/j.molcel.2024.05.016) 的上下对齐。若条件同时改变多个因素，不用视觉对齐暗示单因素归因。
- single scene 适合一个生物对象内的单一响应。用轮廓提供空间关系，减少分框和图例。参考 [Cell Metabolism](https://doi.org/10.1016/j.cmet.2023.02.005)。证据只到组织层时不要画出未经证实的亚细胞定位。
- context and detail 适合组织与局部关系。选择一个明确位置，用引线或放大框连接，区分放大与因果。参考 [Cell Metabolism](https://doi.org/10.1016/j.cmet.2023.10.017)。示意放大不声称显微校准。
- ordered path 适合方法创新或有证据的先后关系。只保留理解创新所需的输入、关键变化和输出。回路须有直接证据。没有方向依据时用并列对照，不能擅加箭头。
- multiple modules 是检索多模块构图的入口。只有共同回答同一个主问题才并置。更适合整篇结果概览时改为正文 Figure，避免把结果面板拼成图形摘要。

前两类有自动布局，第三类可叠加在主体上。后两类提供文献检索与人工构图指导，复杂方法和反馈图使用单独的矢量绘图流程。保留原创图元，按授权记录素材来源。

## 内部配置

从 [示例](overview-example/job.json) 开始。design 为 graphical_abstract，question 为 paper_overview，files.evidence 指向[依据文件](overview-example/evidence.json)。从论文确认图形与研究对象对应后设置 context_confirmed。format 可用 square 或 wide。可指定 width_mm、target_journal。图内使用 Arial，优先保留主体和读数名。两到三个主色系通常足够，强调色与方向标记共同表示差异。项目固定色和实验通道色优先。

study 需能对应任务的 source。context、illustrations 和 takeaway 描述对象与结论。support 按顺序列出全部 claims 的 id。每条记录填写 condition、comparator、outcome、readout、direction、evidence、locator、observation、symbol。direction 选 higher、lower 或 unchanged，未检出显著性不能直接记成 unchanged。记录一到三项相关依据。用 focus 指定其中一条已测量的主发现，只有一项时可省略。其他发现进入记录并按需写入图注。程序验证字段与引用关系，助手仍需核对原文语义和方向。

对照型任务用 relation 为 contrast，shared 是两组都具备的条件，condition 和 comparator 分别为实验组与参照组的短名。单响应使用 response，参照组在图注明确。只有需要复现早期并列版时才显式设置 legacy_parallel 为 true。旧并列布局支持 measured 及标有 Model 的 proposed 关系。新主图按直接观测选焦点，推测性机制另行构图并明确标注。

可用 airway、smooth_muscle、kidney、nuclei、cell 和 rna、protein、rna_protein 等示意符号。vectors 支持按名称定义原创图元，每条路径用 points 给出 0–100 坐标中的起点及三次贝塞尔控制点和终点三元组，可配 fill 和 stroke。方向符号不表示具体倍数。插图中的 RNA 图标仅标识读数，不能解读成分子计数或定位证据。

## 交付与检查

打开 thumbnail.png，按原大小查看 360 像素宽的缩略图。检查主对象、变化方向、比较基准是否仍能辨认。再检查原尺寸 PNG、SVG 和 PDF。换画幅时重排组件，避免横向拉伸。程序记录标签边界框面积占比、最小字号在缩略图的名义像素数、所选依据和未上图的观察。边界框占比 30% 和名义 6 px 为本地重排警戒值，不能作为可读性认证。用户提供的 20% 文字占比、14–16 pt 等建议作为设计起点，投稿规格优先核查具体期刊当期指南。

## 来源和边界

- [Jambor 与 Dürr，Nature Methods](https://www.nature.com/articles/s41592-026-03207-6) 支持围绕核心叙事设计、缩略图可读性、跨场景复用与可编辑交付。该文是设计讨论，不代表期刊要求提交摘要图。
- [科通指南](https://www.kotoon.com/blog/sci-graphical-abstract-guide.html) 用于安排构图、阅读方向和导出检查。两篇知乎文章的[第一篇](https://zhuanlan.zhihu.com/p/680779720)和[第二篇](https://zhuanlan.zhihu.com/p/528449172)依据用户提供的正文提炼单重点、图文互补和读者导向原则。投稿格式与素材授权分别核实。
- [结构索引](overview-index.csv) 包含本地 1,000 个 DOI 中取得独立图形摘要的 269 篇。逐张缩略图按主要视觉结构归为一类，12 张另做放大观察，见[样例与统计](overview-patterns.json)。另有一条图形摘要记录未获得图片。正文图和结构化摘要不计入。样本集中于 Cell Press，不能把频率当作跨期刊规则。
- aspect 为缩略图宽高比。缩至最长边不超过 256 像素，RGB 归一化后，以最小分量低于 0.88 估计非浅白像素占比 ink，以最大分量与最小分量差大于 0.24 计算有明显色差的像素比例 saturated，extent 为非浅白区域外接框占比。各数组为四分位数、中位数、上四分位数。指标受底色影响，不等于实际文字比例、实验色义或版面质量。图像原件不随包发布。
