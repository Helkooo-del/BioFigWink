# BioFigWink 2.0 使用与开发指南

研究者说清数据、实验设计和希望比较的现象即可。下面的文件由助手在项目目录生成。这个 Skill 不依赖网页服务。自然语言理解由宿主助手完成，脚本处理已确认的变量角色、真实测量、图面及文件检查。

## 最短路径

1. 查看文件结构与实验记录。CSV 可运行 `python scripts/assembly.py input.csv` 读取表头、行数、缺失计数和候选列。不要将候选列当作已确认的角色。先核查 ID 是动物、受试者、标本、孔还是细胞。配对与独立由实验决定。只有图片时不要虚构定量。长表中有技术重复时先核实处理口径。
2. 读图任务落到下面的配置。先锁定已有分析和颜色，再按同类论文分图取舍。由助手创建本地 job.json，运行 `python scripts/render.py job.json result`。输出目录须是新路径。需要诊断时先看最末条错误。不要删掉验证或改原始文件强行通过。
3. 检查 PNG 缩略图、原尺寸及最终栏宽。查看 result.json、figure.qc.json、caption.txt。复核实际使用的图型、软件、图注和科学解释，注明纯工程检查与人工审阅的区别。项目批处理见下文。
4. 不支持的输入先选原生工作流或既有代码。用相同的科学与版式要求审查导出，不要把原生结果强制改成通用表格。只有对话能力时给出方案和可执行代码，在实际执行前保留待核状态。

## 示例与配置

[配置示例](examples/Growth.json)只含参数，数据另备。项目批处理将检查信息写入 result.json 和项目锁，单图另存 figure.qc.json。下列模板使用示例列名。time 的单位为天，day 21 必须有实际记录。用外部已核实的实验记录解释参数，不要求用户填写。

```json
{
  "version":2, "width_mm":178,
  "source":"Study and file description", "caption":"Day 21 mean and sample SD. Specify actual n for each group.",
  "files":{"long":"observations.csv"}, "table":"long",
  "roles":{"id":"animal","group":"diet","time":"day","value":"weight"},
  "design":"longitudinal","at":21,"endpoint_label":"Day 21","max_gap":2,
  "xlabel":"Age (days)","ylabel":"Body mass (g)","unit":"g"
}
```

给定终点时默认组合趋势与该时间的个体分布。只需终点时设 goal 为 endpoint 并将 xlabel 改为终点名称。只需趋势时设 course。若还要交代失访和个体变化，可指定如下 panels 数组，各面板继承根字段。任何单独复制的配置都需同步更新图注。

```json
[
  {"goal":"course","weight":1.18},
  {"goal":"endpoint","at":21,"xlabel":"Day 21"},
  {"goal":"grid","new_row":true}
]
```

### 可执行路径与边界

| design | goal | 数据和输出 |
| --- | --- | --- |
| independent | spread | id、group、value。每个 ID 一行，每组至少两个独立单位。显示均值、样本 SD 和双侧避让的实心观察点。图注明确 SD 与 n。 |
| summary | summary | group、value，每组一条已计算统计量，注明 statistic。可添加 low、high 和 interval，界限是绝对值。竖柱不补造个体。若零基线没有意义，改用领域方法。 |
| paired | paired | id、condition、value，order 明确两个条件的先后。核对白名单和同一单位两次读数。稠密差值分布使用 v1 的 paired.change。 |
| longitudinal | course、endpoint、grid | id、time、value，分组时加 group。course 连接同组各实际时刻的可用观察均值，不跨越 max_gap 或缺失的公共时点。grid 的行表示实际采样日，等距显示，灰色为缺测。endpoint 和 grid 需 group。 |
| dose | response | id、dose、value，可加 group。sampling 取 repeated 或 independent；在真实浓度上连接均值，不自动拟合。 |
| embedding | identity、expression、markers | id、x、y、group。给定 features、limits 及 unit 时，默认组合已有投影与表达图。再给 detected_above 时添加白底标志基因矩阵。单独的 markers 只需要 id、group 及表达列。保留作者坐标，在图注写明表达层、截断和检出阈值。只有同一变换才共用色标。类别难以靠颜色识别时自动输出 locator。 |
| microscopy | profiles | fields 列出 sample、condition、planes 文件键。channels 按相同顺序给 label、color、range，灰度图需已配准，registered 为 true。roi 为 x、y、宽、高，像素从零开始。profile 为 true 时，输出原始窗口每列均值，line 指定对应深色曲线。不能据此宣称细胞核转位显著。 |
| immunoblot | lanes | image 指向文件键，target 标明蛋白。crop 为左上右下原始像素，右下边界不含。lanes 按原顺序给 x 和 label，可选 kda 数组，每项为分子量和原图 y。连续裁切，不拼接、不生成条带。定量来自已有匹配数据时可另配 spread 或 summary。 |
| cytometry | frequency | sample、parent、count，为每个样本提供父群总数和阳性数，ylabel 写明群体与百分比。事件和门已核实则使用 v1 的 flow 原门工作流。 |

v2 定量用 UTF-8 CSV，坐标和单位由助手核实。组 ID 按字符串处理，order 应覆盖全部类别。相同语义用相同 key、labels 与 palette。固定剂量或时间用 group_details 按原始组键提供 name、dose、time，compare 指定真正比较的因素。移出的参数必须出现在图注。表达层若已中心化，零通常无法代表未检出，应从合适的表达层得到检出率再画。避免把标准化后的零当原始零。图像模式若用彩色 RGB、复杂染色或专有文件，先用可信软件导出原始通道及元数据。

### 输出设计

- 多面板按现有数据和读图顺序用 weight、new_row、height_mm 调整，先试自动换行。图例或最长标签过长时先收紧词语、重排或换栏。不要放大低像素来源。固定画布默认白底、英文 Arial，chinese 为 true 时同时使用宋体。
- 在成图的 design.panels 中记录参考分图、转用条件、色彩角色、实际引擎和区域尺寸。terms 提供领域关键词。review_flags 记录不直接作为自动推荐的依据。大类群必须保留有依据的项目色键，颜色不能满足全部区分需求时结合分面。先试图解决重叠，仍有关键冲突则中止。
- 图注由助手据原始材料写明对象、分组、时间、真实 n、分母、估计量和不确定性、选择规则、软件与来源。程序只检查部分必填字段，不能推断标题或单位是否真实。检查单独的图与最终组图，分别核查行列对应和结论。
- 修改前保存原始项目锁。使用 `{"version":1,"figures":{"Fig1":单图配置}}` 的项目外壳，单图内部支持 version 1 或 2。执行 `python scripts/project.py paper.json initial`，再执行 `python scripts/project.py changed.json revised --previous initial --allow Fig1.width_mm`。每项修改独立授权。只改第二个分图的纵轴名可用 --allow Fig1.panels.1.ylabel。分图序号从零开始，允许单独修改 xlabel、ylabel、weight、height_mm、new_row。v2 支持顶层 labels、palette 以及常规文字和宽度。未改图原样复制，受影响的整张图重新渲染，核对输入与结果指标。更换源文件、面板或分析属于新稿，保留原版本并建立新锁。
- v1 的 [14 类配置](tools.md) 仍可运行。对已明确文件角色和关键字段的配置可用 kind=auto。按设计选择 flow、sensor、survival、markers、spatial、histology、structure、differential 等方法。专有工程、预处理和分析不由扩展名自动执行。

## 专业软件

仅在安装并获授权的 Windows 环境运行 Prism。用 `scripts/prism.py --independent` 加现有的 exe、project、source、dest 参数读入等长独立列。默认仍是两列完整配对。输入为带独立 ASCII 表头的 TSV。重复使用软件自带模板时需逐项检查图页绑定、旧统计表、固定刻度、单位和注释。回读一致只能确认数据表。图形警告为 hold_for_template_review 时先处理模板；无警告仍需目检。禁止把 Matplotlib 绘制的 Prism 风格图当作原生导出。
