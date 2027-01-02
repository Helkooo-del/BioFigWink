# 从读图目的到成图

## 先画出比较关系

在工作记录里用两句短话说明读者第一眼要比什么、第二眼要检查什么。先用铅笔草图的思路决定哪两样东西应贴近、哪条轴要共用、何处必须留白。再看能否用现有操作准确实现。把原始要求和助手的判断分开存放。用户只需描述研究。

同一张表能回答许多问题。沿时间追踪个体时保留对象标识、缺口与时间间距。读者关心某一时间点的组间差距时，共同基线和可见的个体差异更重要。若关注变化量，先确认基线、配对和符号。换图型不得悄悄替换统计量。

## 用论文找构图依据

从技能根目录运行 `python scripts/cns_atlas.py trajectory --encoding categorical --structure overlay`。读图目的可选 comparison、trajectory、distribution、association、composition、matrix、localization、mechanism。结构可选 aligned、overlay、facets、context、paired、direct。它们是检索标签，不能代替科学判断。

[主刊分图记录](cns_atlas.json)收录 41 篇不同论文的分图或分图组。按读图目的优先，先找接近的画法，再找另一种结构。analogy 表示跨任务类比。读 method、observed、apply、avoid，打开原分图和图注核对。选图时写明借用哪项设计、舍弃什么、为什么。未看过原图须如实说明。若缺少直接先例，另查同类数据或明确写出方法依据。不要用相似度推断研究质量。

- 曲线重叠少、同一时刻的差距最重要时可叠放。参看 C-10403364。在相同事件窗中比较多组响应且线条交叉时，参看 N-12527942 的统一分面。需要核对个体与汇总的对应关系时，参看 S-7612951 的时间对齐。刺激窗、置信带和个体范围含义各异。
- 判断单个位置和总体趋势时，参看 C-11429458。每一列保持相同生物位置，汇总与明细上下对齐。两种测量共用坐标时参看 N-12460168，分别标清单位和色标。把有符号效应与无符号强度分开处理。
- 比较组成先明确分母。C-9240327 将不同母群分开，N-12507675 把主要成分贴近共同基线。若每个成分都同等重要，堆叠图的浮动基线可能妨碍比较。检查各部分是否互斥、完整。
- 远端观察值拉长量程时，N-12804087 在保留全域的前提下局部放大。观测严重重合且重点是密度时可参考 S-9990141 的二维分箱。读者需要逐个追踪样本时保留身份，分箱需说明边界和量纲。
- 空间图参看 N-12675280，固定视野和方向。对照膜、结构或通道先核对原片、裁切和定位。局部放大有实际指向才添加。S-10786121 将遮挡侧链的两个状态分开，用可比视角保留空间关系。

## 设计一张有层次的图

先设最终印刷宽度。用实际文字测量最长刻度、组名和图例，给比较对象留出足够的横向距离。可比面板对齐基线或零点，不同量纲分别标轴。调整组内间距和组间留白，避免把所有分图机械等分。主结果获得更大的可辨面积。文字优先标对象、单位、方向和不可省略的条件。图注解释方法、样本量、重复层级、不确定性和统计检验。图外留存来源和计算明细。

先在灰度下看位置、形状和线条，再加具有明确含义的颜色。一个主变量用单向明度。偏离有意义的参照值时才用双向色标。类别共享颜色和顺序，必要时辅以形状、线型、位置或短标签。连续色标有范围，裁切或非线性变换要说明。显微图按信号与背景对比度标注通道，单通道与合并图的对应关系清楚时省去重复色块。

window 是分图区域占整幅图的百分比坐标。region.aspect 是取样框比例。region.sample 可能混入文字、背景和装饰。仅 data_inks 经单独辨认为类别数据颜色，可供参考。每个项目还要检查明度、色觉可辨性和跨图色义。锁定颜色优先。直方图、堆叠柱和其他柱形见[边框规则](bar-outlines.md)。期刊规范查[作者指南索引](journal-specs.md)及目标刊现行要求。参见 [Nature 制图说明](https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications/)。

## 实现与比较

常规图按 [v5 输入](v5.md)执行。助手可加以下字段，按真实任务填写。reader 写可观察的比较，不预先指定结论。

```json
{
  "art_direction": {
    "reader": "看清同一时间点的处理差异，并辨认每组的变化。",
    "unit": "独立个体",
    "comparison": "各访视的组均值与样本标准差",
    "intent": "trajectory",
    "encoding": "categorical",
    "references": ["N-12527942", "C-10403364"],
    "transfer": "保留共同时间轴和组色。本研究没有刺激窗。"
  },
  "alternatives": [
    {"name": "shared", "rationale": "在同一坐标比较组间差值", "layout": {"structure": "overlay"}},
    {"name": "separate", "rationale": "减少误差棒遮挡", "layout": {"structure": "facets"}}
  ]
}
```

将上面的字段合并到支持该结构的请求中，用 `python scripts/studio.py explore request.json book`。单图用 render 时去掉 alternatives。每个备选只能更改布局。Python 的多组均值轨迹、剂量响应支持 overlay 和 facets。适用的单轴图可选 legend 为 top 或 right。组合图用 canvas 的 row 或 stack。不同参数得到相同像素时只保留一次评审。book.json 记录可读版本、相同版本和放不下的版本。检查最终实际布局。需要其他结构时自由绘制。axis_labels 只改单轴图的文字，须保留单位。palette_from 仅可引用有足够类别色的已核实分图。原生 R 通过 data 和 colors 指定标签和组色，重开工程核对。

### 自由组合图层

先审查本地绘图脚本。将技能的 scripts 目录加入 Python 搜索路径，脚本从 figure_book 导入 Option 和 compose。下面的函数约定支持自定义画布、多轴、跨图对齐与嵌套视图。脚本只在可信的本地环境运行，数据文件不得携带可执行回调。

```python
from figure_book import Option, compose

# 由当前绘图脚本实现 read_source、draw_shared、draw_facets。
# read_source(files) 独立计算每个证据键对应的数值数组。
# draw(fig, files, design) 返回相同键对应的实际图层与坐标类型。
# 例如 {"donor/group": (points, "xy")}，points 是 ax.scatter 的返回值。
options = [
    Option("shared", "同轴读取差值", 58, draw_shared),
    Option("facets", "分面核对每一组观测", 82, draw_facets),
]
compose(request, input_dir, output_dir, measure=read_source, options=options,
        recipe=__file__, legend=caption, alt=alt_text)
```

request 包含原话 prompt、来源 source、相对路径字典 files、width_mm 和 art_direction 中的 reader、unit、comparison、intent。数值检查先独立计算，再从实际图层读取。线和散点可取 xy、x 或 y，横向避让时另查类目位置。柱形可取 values 或 bounds，图像、网格和带色值的散点可取 values，线段集合可取 segments。按明确的生物标识排序。检查均值之外的误差定义、裁切、映射和覆盖情况。

程序只能检查明确绑定的数值。对特殊图层、比例、方向、类别归属和实验限制补充 validate(fig, files)，失败直接报错，成功返回实际完成的检查名称列表。原始文件和主脚本随图存档，额外依赖另附。原生软件保留工程、版本、导出文件和读回结果。

<a id="review"></a>
## 三项复核

先打开实际导出图，遮住图注复述关系，再检查彩色图、灰度图、最终尺寸和可编辑文件。不能看图时保留待审。检查程序只报告问题，不能替人下审美结论。

1. 科学内容。将读出的结论与原话、实验设计、独立计算、坐标及图注对照。指出最可能发生的误读。遇到不一致先查原始材料。
2. 视觉表达。检查第一眼的视觉重点、最密处和最淡的有效信号，逐组追踪图例、位置和形状。若有多版，记录哪一处更容易比较，以及代价是什么。
3. 交付质量。核对实际宽高、有效分辨率、文字可编辑性、字体和符号、重叠、裁切、文件与来源。按目标期刊的要求分别处理。

用 `python scripts/editorial_review.py inspect 输出目录` 查图像指纹、检查内容和待核问题。助手在输出目录外写一份 JSON。role 填 assistant 或 researcher，reader 写读图者，png_sha256 取 files 中 figure.png 的值。readback 写图上读到的结果，evidence 写核对依据，ambiguity 写可能的误读，layout 和 colour 写构图及灰度检查，physical 写成品检查，tradeoff 写取舍。science、design、production 分别填 accept、revise 或 hold。缺少数值核对时须提供 independent_check，有技术提示时用 resolution 说明处理结果。

用 `python scripts/editorial_review.py record 输出目录 记录.json` 保存。逐一检查可行方案后运行 `python scripts/editorial_review.py choose book 方案名 --reason "说明取舍"`。最后用 `python scripts/editorial_review.py status 输出目录或方案集` 检查记录是否仍对应当前文件。不要覆盖已审稿，修订后在新目录重新检查。未接入此命令的专项软件按相同三项复核并保留记录。
