# 视觉设计与色彩

先看位置与形状能否完成比较。小样本同轴对照可以只用黑色。类别重叠时加有限的组色和形状，关键对象与背景拉开明度。区间线、事件窗、模型拟合和截断都需各自可辨。没有含义的底纹、逐组数字副标题和标题卡删掉。细胞、病人、轨迹和技术孔分别判断，避免把重复结构藏在美观的图形下面。

## 按图型试排

先在目标栏宽摆放主比较和最长标签。再分配数据区域、图例和标尺。保留真实纵横比的组织图、嵌入及结构视图优先调整行列。共用时间轴的轨迹可上下分层。检查最密点、最短误差帽、最浅体素和最长基因名。图例拥挤先移至共同边缘。单栏读不清时先拆视图或换栏宽。对比印刷尺寸、灰度及红绿色觉模拟。提交前确认上游组名与下游图例逐项一致。

[逐图笔记](readings.json)用 id 对应 [窗口记录](regions.json)。报告中的 M 加数字是本地文章段落索引，非原文编号。文中软件名只作核对线索。没有分图归属时不指认作图软件。未说明的数量、变换、检验或误差保持未知。review_flags 记录需核清的冲突，第二次复读记录在 second_read。窗口只采样左上局部，尝试按下个分图字母截短。坐标以原始像素计，窗口可能跨界或漏掉图例。rgb 为局部彩色像素样本，未取到样本不能推断原图为黑白。ink_pct 为亮度代理低于 230 的比例。颜色作用以 style 及来源为准。文章内软件线索、抽样像素和新图配色彼此独立。

## 23 个读图目标

以下方案是对两篇文献的适配。按目标借鉴一个具体特征，例如保留配对对应，或沿用同一模块的颜色。对应色值是试排建议。输入通道、既有项目色与核实的专业惯例优先。例图不支持的改编不得归于原作者。

### paired.change

零线分开增减，密集时改累计分布，保留方向和单位。 Keep zero visible. Use one ink for signed differences. Direction comes from position. Stack ties without changing values.

- [Cell Metabolism 2023, Fig. 6 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC10028225/#fig6)　灰和浅棕窄柱叠黑色配对线，短比较线与星号。
- [Cell Metabolism 2024, Fig. 2 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC12010431/#F2)　左黑实圆右空心圆，深色细线逐对连接，纵轴从10000起，顶部括号星号。

### paired.levels

两次读数同尺，以位置区分条件，细灰线只连接真实配对。 Keep both observations on one scale. Use shape or position for condition and thin neutral links for identity.

- [Cell Metabolism 2024, Fig. 2 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC12010431/#F2)　左黑实圆右空心圆，深色细线逐对连接，纵轴从10000起，顶部括号星号。
- [Cell Metabolism 2023, Fig. 6 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC10028225/#fig6)　灰和浅棕窄柱叠黑色配对线，短比较线与星号。

### paired.levels_and_change

两端读数和变化量按对象对齐。宽度不足先拆视图，保留同一顺序。 Align endpoint and signed-change views by subject. At high density split the views before adding hue.

- [Cell Metabolism 2023, Fig. 6 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC10028225/#fig6)　灰和浅棕窄柱叠黑色配对线，短比较线与星号。
- [Cell Metabolism 2024, Fig. 2 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC12010431/#F2)　左黑实圆右空心圆，深色细线逐对连接，纵轴从10000起，顶部括号星号。

### independent.spread

对照用深灰，重点组可用莓红。实心点分列居中均值及样本SD两侧，偏态改分位数。 Reserve dark ink for the reference and one berry accent for the focus. Center caps and mean. Dodge solid points on both sides.

- [Nature Communications 2025, Fig. 5 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC12827274/#Fig5)　并排两坐标，黑与玫红空柱配同色实点，短括号标比较。
- [Nature Cell Biology 2025, Fig. 5 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC11735399/#Fig5)　左灰红竖柱黑点，右细小提琴红均线，配灰阶实图白尺。

### trace.course

用圆与方冗余区分组别，保留真实间隔和缺口。轨迹最醒目，误差带次之，事件窗最淡。 Carry identity with solid circles and squares on uninterrupted observed runs. Keep line stronger than uncertainty and event bands.

- [Cell 2022, Fig. 4 A,B](https://pmc.ncbi.nlm.nih.gov/articles/PMC9240327/#fig4)　黑圆粉方细折线，按日同步，端帽及星号，双图异量程。
- [Nature Cell Biology 2024, Fig. 4 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC10791580/#Fig4)　灰浅橙为普通、黑红棕为高脂，圆点细线端帽，色键靠右，分周P竖排，纵轴始于20。

### sensor.response

时间响应和浓度校准分开，异量纲上下对时，拟合与原始读数分层。 Use one ink per measured signal. Split different units into aligned strips. Keep the calibration fit distinct from the sampled trace.

- [Nature Biomedical Engineering 2023, Fig. 3 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC10589098/#Fig3)　黑圆实测点和红拟合直线，横轴mM，纵轴μA负值向上，红字R²=0.99置空处。
- [Nature Plants 2023, Fig. 3 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC9873566/#Fig3)　红黑两线和方点，蓝个体点，恢复箭头，双纵轴。

### embedding.identity

分类键按细胞身份排序，坐标等比固定。稀有群另开同坐标灰背景高亮图。 Use one compact key in cell-type order. Keep the same projection and aspect. Fade context to grey in a paired inset for rare groups.

- [Nature Cancer 2023, Fig. 2 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC10212768/#Fig2)　橙浆、浅蓝单核、紫T、绿其他，细点满幅，左下箭轴右下圆键。
- [Nature Neuroscience 2024, Fig. 6 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC10774144/#Fig6)　左右同一UMAP，当前群用红橙蓝绿等点标号，另一群浅灰，角落嵌原始彩色投影。

### markers.expression

白底斜列基因名，点面积表示检出率，明度表示表达。两套键分开，行多按模块分块。 Use a white matrix with oblique genes. Draw area for detection and luminance for expression. Reserve a second key for area.

- [Nature Neuroscience 2024, Fig. 6 b](https://pmc.ncbi.nlm.nih.gov/articles/PMC10774144/#Fig6)　两模块共用细胞类型行，白底蓝色深浅对应平均表达，面积表示表达细胞比例，右侧双键。
- [Nature Biomedical Engineering 2021, Fig. 1 D](https://pmc.ncbi.nlm.nih.gov/articles/PMC9894531/#F1)　白底稀疏矩阵，行列分别为基因和细胞亚群，颜色随亚群列变化。图注未说明点径的精确定义。

### spatial.location

底片和遮罩同向同框。组织分类共用类别键，丰度用连续色尺，共富集直接画交叠。 Hold the tissue frame, aspect and masks fixed. Map classes with a shared key. Separate abundance from overlap.

- [Science Advances 2025, Fig. 2 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC12674124/#F2)　左多色密点，右低饱和蓝绿粉区块，细引线连同色区名，方向一致。
- [Nature Biomedical Engineering 2026, Fig. 5 a,b](https://pmc.ncbi.nlm.nih.gov/articles/PMC13279266/#Fig5)　组织底图叠彩色规则点，中央数字圆键，表皮沿边标，下接同色比例饼。

### field.localization

行写条件，列写通道。原始单通道不重着色，独立合并图一次交代通道颜色。 Align channels by column and conditions by row. Preserve original display ranges. For a standalone merge identify each colour once.

- [Molecular Cell 2021, Fig. 6 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC8260207/#fig6)　行按条件，列蓝核、绿目标、红参照及合并，黑底细白隙，10 µm。
- [Nature Cell Biology 2024, Fig. 5 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC10940163/#Fig5)　黑底三行，左品红黄蓝叠图，中青色复染，右蓝通道，白角框和100 µm尺。

### histology.architecture

保留染色本色，概览框选真实区域，各倍率分别标尺。细线只描必要边界。 Keep stain colours. Box the actual crop once and pair overview with detail. Give each scale its own calibrated bar.

- [Nature Plants 2023, Fig. 1 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC10119023/#Fig1)　紫染横切四格，黑虚线示最近分裂、红虚线示外界，v点名导管，50 µm。
- [Nature 2026, Fig. 4 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC12893920/#Fig4)　左粉紫H&E引线标解剖，右同向点阵深蓝低红高，独立竖尺，500 µm。

### field.tracking

同视野同范围，标实际时间。共享事件作零点，缺帧留缺口，通道显示范围固定。 Use registered frames with a common crop and actual elapsed time. Anchor one shared event and keep channel contrast constant.

- [Nature Communications 2025, Fig. 2 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC12830778/#Fig2)　绿LifeAct、品红Dextran，双列按分钟读，10 µm。
- [Science 2023, Fig. 2 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC10328556/#F2)　黑底紫边缘绿局部，白字相对时刻，行左标基因型，白尺。

### blot.abundance

原始灰阶与真实泳道对齐，同组跨列短标题，蛋白名贴行。定量沿用泳道顺序。 Keep the image achromatic when acquired in grayscale. Align real lanes, span matched groups once and place target names beside bands.

- [Science Advances 2025, Fig. 6 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC12680055/#F6)　黑白四行膜，组名下横线跨两泳道，Left和Right重复，β-actin垫底。
- [Cell Metabolism 2022, Fig. 6 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC10068808/#F6)　两列共用顶端组名，黑带灰底，细黑框分行，右侧大字直接标蛋白。

### survival.course

阶梯和删失刻线优先，区间淡化。需要在险人数时按时间刻度正下方对齐。 Use distinct steps and censor ticks. Keep intervals light. If needed align the risk table to time ticks underneath.

- [Cell Reports Medicine 2025, Fig. 5 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC12432364/#fig5)　同高双阶梯细红蓝线，短删失刻线，横轴下对齐风险人数。
- [Nature Methods 2025, Fig. 5 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC12446070/#Fig5)　多面板共年轴，珊瑚青阶梯加同色淡带，删失短划，半数虚线。

### genome.alignment

共享基因组坐标，叠轨用填充和轮廓区分，比值单列灰轨，每轨标量程。 One coordinate frame. Use fill and outline for overlays, grey for ratios on separate tracks, guides only at loci of interest.

- [Molecular Cell 2022, Fig. 6 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC9380774/#fig6)　浅紫面积叠洋红轮廓，灰色差值另轨，黑箭头示方向。
- [Nature Genetics 2024, Fig. 2 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC11176074/#Fig2)　53.2 kb共享横轴，上蓝点，下灰黑峰，两侧浅米竖带贯穿显著窗，独立纵标。

### flow.frequency

保留原门及变换，交代父群。事件密度和样本身份分开编码。只有频率时用竖柱及可用个体点。 Retain the verified transform and gate. Label the parent. Keep event density separate from sample identity. Summaries alone use columns.

- [Science Advances 2025, Fig. 5 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC12700205/#F5)　深灰对照与紫、浅灰、蓝、橙样本分格叠峰，门线配区间百分数，横轴对数，纵轴计数。
- [Immunity 2020, Fig. 1 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC7445430/#fig1)　左蓝点黑门，虚箭接右tSNE，红蓝紫橙簇，灰余点，斜体基因名。

### differential.contrast

非重点点云浅灰，方向和阈值分开编码。标出分母，只标必要基因，重复比较共用范围。 Mute the background cloud. Distinguish signed effects from threshold status. Use sparse labels and define the reference.

- [Nature Immunology 2025, Fig. 7 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC12208919/#Fig7)　灰点衬红升391、蓝降622，零虚线和同色引线，右上下列总数。
- [Nature Biomedical Engineering 2021, Fig. 1 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC9894531/#F1)　上下火山图横log2FC纵负log10 P，虚线示零与阈值，红绿点分层，黑字标部分基因。

### dose.response

实测剂量定位，圆方兼区组线。零剂量单独处理，区分均值连线和经验证拟合。 Place observed summaries on the actual dose scale. Use circle and square keys. Distinguish empirical connections from validated fits.

- [Nature Structural & Molecular Biology 2023, Fig. 3 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC10643123/#Fig3)　横轴对数μM，纵轴百分数，黑圆下降曲线与粉点近水平线，左下点线键。
- [Nature Immunology 2020, Fig. 7 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC8081071/#F7)　红圆蓝方细实线，键置左上，误差帽，原图倍增剂量等距。

### mechanism.relation

相同结构同位，背景低饱和，变化部位单一重点色。线型区分观测与推断。 Anchor repeated structures in the same position. Desaturate context. Give changed elements one accent and distinguish evidence by line type.

- [Nature Microbiology 2022, Fig. 2 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC9519441/#Fig2)　灰黑弧箭成环，关键名称粗体，红框与红字局部聚焦。
- [Science Advances 2025, Fig. 1 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC13097791/#F1)　上虚框内紫细胞与黄肌肉分行，细黑箭汇合，粉绿器件，下红色组织背景。

### structure.geometry

参照用灰，链色从整体延续到局部。视角固定，接触与残基标注放局部。 Keep the global reference grey. Retain chain identity in a magnified inset. Label contacts only in the close-up.

- [Nature 2026, Fig. 5 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727532/#Fig5)　粉蓝渐变带与灰带黑细边重叠，标题字色对应，紧下标RMSD 1.1 Å。
- [Nature Structural & Molecular Biology 2023, Fig. 1 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC10352132/#Fig1)　黑色主体，蓝粉链，黑虚框引出局部棒状结构，短虚线标接触。

### forest.effects

同类效应按行对齐，区间清楚，差值零线和比值一线分别处理。超界端用箭头。 Align estimates, intervals and the correct null. Keep the same scale within estimands. Distinguish clipped limits explicitly.

- [Nature Genetics 2024, Fig. 4 无字母主图](https://pmc.ncbi.nlm.nih.gov/articles/PMC11525176/#Fig4)　双列森林图，竖虚线0，绿有利红不利，深色显著，灰距零≤1SE，余浅色。
- [Nature Communications 2025, Fig. 3 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC12830646/#Fig3)　粗体分结局，蓝方点黑横线、灰线HR=1，右列精确HR及区间，超界箭头。

### correlation.association

低密度实点配有依据的黑拟合线，高重叠改六边形计数，保留低密度尾部和计数键。 Keep raw marks quiet and any justified fit black. When marks saturate use hexagonal counts with a labelled luminance scale.

- [Nature Medicine 2025, Fig. 3 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC12092275/#Fig3)　并列同年龄轴，深蓝小点叠黑平滑线与浅灰区间，纵轴分别标两比值。
- [Science 2023, Fig. 4 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC9990141/#F4)　六边形按计数紫绿黄渐变，右置Count，横纵零虚线，右上PCC −0.22及P。

### composite.evidence

原图和定量按相同组序。图像保留通道色，定量共用组色。单栏上下，双栏可左右。 Pair source and quantification in the same order. Keep native channels in images. Assign a single group key to quantitative panels.

- [Cell Metabolism 2020, Fig. 5 A](https://pmc.ncbi.nlm.nih.gov/articles/PMC7272126/#fig5)　上灰阶两行印迹，横线归组，下黑红实柱带同色端帽，倍数从零起，顶部双星。
- [Nature Communications 2025, Fig. 5 a](https://pmc.ncbi.nlm.nih.gov/articles/PMC12847955/#Fig5)　绿蓝合并，白框细线接绿局部，红通道独列，顶部通道名直接着色。

