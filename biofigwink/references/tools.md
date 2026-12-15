# 可复现工具

2.0 新任务优先查[组图与改稿指南](pipeline.md)。下文的 v1 任务保持兼容。

在能使用所需依赖的 Python 环境运行。依赖见 [requirements.txt](../requirements.txt)。以下命令以技能目录为参照，替换为项目实际路径。运行项目脚本时把本技能的 scripts 目录加入 Python 搜索路径。输出始终落到项目目录。图形引擎使用 Matplotlib，批处理推荐 Agg。原生 R 或 Prism 任务继续用原绘图栈，按相同项目验收，勿声称已运行 Matplotlib 检查。

## 处理条件的短标签

用 [conditions.py](../scripts/conditions.py) 的 condition_labels 处理已核实的生物学组名和参数。每组一项，保持显示顺序。返回 labels 和同序的 caption_details，后者逐组交代在图注和相应正文里。只用 Python 标准库，适用于显微图、印迹、定量图和自定义脚本。函数不推断对照身份、剂量单位或等效性。

    from conditions import condition_labels
    groups = [{"name": "Control"}, {"name": "TNF-α", "dose": "100 ng/mL"}]
    result = condition_labels(groups)
    assert result["labels"] == ["Control", "TNF-α"]
    assert result["caption_details"][1]["dose"] == "100 ng/mL"

同名组间变化的 dose 或 time 自动保留。比较剂量本身时给每组提供带单位的值并传 compare=["dose"]，比较时间用 compare=["time"]。复杂组合、不同对照和必须保留的参数优先用明确的组名。出图后核对标注与原表的一一对应。

paired 配置可用 group_details 数组替代 labels，顺序对应 conditions。可选 label_factors 对应 compare。result.json 中的 information_review.group_plan 记录结果。图注需逐字包含移出的参数值。脚本只能检查值是否出现，仍需对照图注核实归属及单位。

## 按读图问题决定配对视图

[内部决策](decision-guide.md)由助手完成。paired 的 reader_goal 可选 change、levels 和 levels_and_change。change 使用 change_label（带单位）和 unit_label（如 Participants），计算第二条件减第一条件，按差值降序显示。零差值用短横标记。只在原单位相减有意义且无需按个体查阅两次原值时使用。levels 使用 ylabel（含单位）和两个条件名，以经验累积分布保留水平和重合值。上述两种视图均与 show_ids=true 冲突。两次原始值需逐项对应时使用 levels_and_change，旧配置未给出目标时沿用这个视图。以下 paired 示例描述这个兼容视图。result.json 的 design.decision 记录候选来源、备选和风险，仍需实际查看原图。

## 按配置复现

    python scripts/render.py path/to/job.json new-output

使用 UTF-8 JSON，填写 version 为 1、kind、width_mm、source 和 caption。试用范围为 70 到 240 mm，按目标刊物和数据选宽。中文用 chinese 设为 true。数据文件相对于配置文件，须位于同目录或其子目录。以下 CSV 配置使用 file 指定数据文件，id 指定标识列。

所有 14 类任务在绘制前生成 [信息放置检查项](information-placement.md)，保存在 result.json 的 information_review。它提示审图人该核对什么，不能证明图注完整或已完成视觉审查。额外字段只能用于对应图型，必须是 JSON 布尔值。

- paired 按 id 与 condition 两列匹配，value 为定量列。conditions 是两个原始条件名字符串，labels 是两个显示名。右侧显示后者减前者，零差值为空心圆。ylabel、change_label 均含单位，accent 指定差值颜色。默认隐藏配对编号，仍按 id 排行并保留完整配对。图注明确每行的实验单位。需要按行跨图追踪时核实编号可公开，再设 show_ids 为 true。
- trace 需要 time、value、xlabel、ylabel、accent。max_gap 与时间列单位一致。间隔严格大于该值时断开，每个 id 单独成行。
- embedding 需要 x、y、group 列名与 xlabel、ylabel。palette 字典须覆盖全部且仅限出现的类别。每个细胞一行，使用已有坐标与分组。
- field 的 channels 是 2 或 3 个已配准的单通道来源，分别指定 file、label、range 和 color。range 是线性显示下限与上限，frame 从 0 开始。仅在确认调色板索引编码强度时启用 indexed_intensity。roi 按左上角 x、y、宽、高填写整数像素，禁止超界。核实配准和原始标定，工具不推测比例尺。

### 自动适配

kind 可设为 auto。按明确的列角色选择以上四类之一，混合设计或缺少关键角色会停止。不能从列名猜测统计设计。已指定的颜色保持不变。省略 accent、完整的 palette 或两个通道的全部 color 时，程序从[分图记录](panels.json)中按类型取参考，保留改编说明。三通道必须明确指定映射。离线配色记录范围有限，使用前核对匹配程度，优先采用本项目同类论文的真实颜色。

单细胞未锁定色板时支持最多十类，按标签稳定分配，采用原视图和两种色觉模拟下的颜色距离调整明度。跨图类别集合变化时传入项目内固定的对应色。design.color_checks 记录相似色与近似明度提示。十类以内出现提示时，另存 groups 文件，逐群黑色高亮，其余细胞浅灰，坐标不变。密集分面仅栅格化点层。

显微图依据原生像素和 min_native_dpi（默认 300）比较上下、左右排布，保留目标宽度和全部像素。输入图注避免写死上下左右，检查程序追加的阅读顺序。像素不足仍会提示 check_raster。图中标注、文字方向、图注、配色和原片还需逐项复查。

新目录包含 PNG、SVG、PDF、caption.txt 和 result.json。图注沿用输入原文，逐项核对后交付。复查 flags，尤其是局部放大的有效分辨率。figure.qc.json 含本机路径，公开前移除。结构通过后仍需检查图像、意图和科学内容。

## 数据

    python scripts/figure_data.py data.csv --y response --group condition --unit donor --design paired

读取带表头 UTF-8 CSV。design 可选 unknown、independent、paired、longitudinal、calibration。时间或剂量用数值列 --x。配对要求真实 ID 和条件。纵向要求 ID 与时间。校准要求 x。不自动把长表观测数当 n。适配数据时在工作副本记录转换规则，保留原编号与单位。缺失符号为留空、NA、N/A、NaN、null，若这些字符串是有效组名需先明确映射。无效坐标不进入描述统计，按组列出计数，必须追溯原因。缺条件或 ID 直接报错。脚本不修改数据、不选检验、不做推断。

输出分组摘要、可用 ID、重复键、重合坐标、多条件共有 ID 数与候选建议。共有 ID 不等于完整配对，需核对时间、重复和全缺失记录。四分位围栏仅作提示。跨三个数量级和小组观测阈值只触发视图比较。嵌套、加权、生存或多因素任务另按真实结构核查。

对 Matplotlib 的线或散点，按独立源结果的绘制顺序调用 verify_points(artist, expected_xy, atol=0)。它按行检查原始绘图坐标，拒绝掩码、空集、非有限值和错序。仅对有明确精度的情况调节绝对容差。分组映射、抖动、坐标变换、误差和置信区间单独核实。

## 布局、质检和导出

    from publication import apply_style, new_figure, export_figure
    from layout import panel_grid, place_labels
    from visual_qc import inspect_figure, proofs
    style = apply_style(palette=group_colors)
    fig = new_figure(174, 82, constrained_layout=False)
    grid = panel_grid(fig, [1], [3, 2], gap=(14, 8))
    a, b = [fig.add_subplot(grid[0,i]) for i in range(2)]
    # 在此从已核对的源结果绘图，显式使用 group_colors[group]
    placed, retry = place_labels(a, anchors, avoid_xy=other_points)
    # 检查 retry，改布局或另行标注，不能漏掉必要标签
    options = dict(min_pt=6, min_dpi=300, aligned=[("y0",[0,1])], palette=group_colors)
    screen = inspect_figure(fig, **options)
    # 修正后再导出
    result = export_figure(fig, stem, (174,82), sources=files, config=style, review=options)
    previews = proofs(str(stem)+".png", proof_prefix)

上述为接入片段。完整运行示例见 [demo.py](../scripts/demo.py)。group_colors 是已核实的组名到色值字典。未指定时仅还原 Matplotlib 基础循环用于草稿。正式图按名称明确给色，防止缺组换色。示例中的中性配色仅供离线测试。panel_grid 按内容需要分配比例，边距和间隔以 mm 计。place_labels 在稀疏点图对 (x,y,标签) 尝试八个偏移，返回已放置和未放置列表。固定布局和坐标范围后使用，仍须检查引线与歧义。

旧调用可继续使用。传入 review={} 启用额外检查。每次输出结构质检 JSON。structural_status 仅表示文件结构，screening 为启发式提示，分别记录科学和视觉复核。PDF 读取需要 pypdf。SVG 保留文本但查看电脑仍需字体。输入清单和质检含绝对路径，外发前脱敏。

- 文字检查包括可见文字边界框、字号、画布和背景估计，图例与线、散点中心相交。透明叠层、复杂注释、图片上的文字、非常规变换、色条、误差棒和标记边缘可能误报或漏报。高密度任务避免逐点标文字。
- axes_bounds 和 text_box_area_fraction 用于比较布局，后者会重复计入交叠区域。aligned 只检查明确要求对齐的边缘，偏差超过 1 pt 提示。原图分辨率仅估算 Matplotlib AxesImage 的原生像素对当前放置尺寸，需另查插图和旋转裁切。
- 软打样按 sRGB 生成灰度和 colorspacious 的 protanomaly、deuteranomaly 100 级预览。颜色在白底合成，CIELAB 色差小于 12、原色明度差小于 8 或文字背景比小于 3 时提示复查。以上均为工作阈值，不能作为期刊合格线或色觉可访问性证明。缺少依赖时另做检查并记录。
- 彩色原图、灰度、模拟、PDF 和 SVG 渲染后需分别查看。稿件提交前重新核对实际刊登尺寸和字体。

## 候选比较

    python scripts/selection.py candidates.json

JSON 是数组，每个元素包含唯一 name、四个布尔值 science、complete、honest、readable，以及 reason 和 scores。评分键为 message、data_fit、legibility、economy、layout、color，逐项 0 至 5。权重见[复核说明](review.md)。程序只整理有证据的人工或代理评审，不从像素推断科学有效性。完整示例见 [candidates.json](../tests/candidates.json)，对应离线配对示例的指定问题。
