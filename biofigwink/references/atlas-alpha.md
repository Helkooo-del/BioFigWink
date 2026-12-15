# BioFigWink 3.0.0-alpha.2　已注释嵌入图

助手负责把自然语言转换为下面的内部配置。先核实原始表、已有坐标、类型注释和表达层。保留原来的细胞或细胞核 ID、科学单位和分析，不重新聚类。仅有清晰定量依据才讨论富集或差异。图示的核或细胞数量不能替代供者样本量。

## 如何选择问题

- 只看已注释类群时用 populations。
- 指定少数类群或稀有群时用 rare，使用已确认的 highlight 列表或者 rare_below 比例。后者以整份表的行数为分母，严格小于阈值。没有通用稀有群阈值。不能自行把出现较少解释成生物学差异。
- 询问基因分布时用 localization 加 genes，保留身份参照，表达量大者后画。共用同一单位、变换和线性色阶。未锁定 limits 时范围为零到所选基因的实际最大值。指定截断时必须在图注说明。输入点颜色和表达图色标分别核查。
- 需要核对支持类群的标志物时用 support 加 markers 和 detected_above。气泡颜色表示组内所有观测的算术均值，面积表示严格大于阈值的观测比例，含零值。请核实这正是所需的表达层和估计量。需要供者层次的比较时转到相应统计工作流。
- 明确需要身份、定位与矩阵共同呈现时用 atlas，同时提供上述两组基因。输入为同一非负表达层，所有视图使用同一组已知注释。最多同时展示 12 个定位基因、8 个高亮群，超限时按生物学模块拆页。必要时提交独立的窄栏分图。若数据为带正负号的残差、图像空间点位或未对齐的多表，本入口不适用。

## 内部任务示例

保存在输入 CSV 同目录。从 Skill 根目录运行 python scripts/render.py 输入配置路径 新输出目录。按项目处理多图仍用 scripts/project.py，外层 version 为 1，单图内为 3。

```json
{
  "version": 3,
  "design": "embedding",
  "projection": "UMAP",
  "files": {"obs": "observations.csv"},
  "table": "obs",
  "roles": {"id":"barcode","group":"type","x":"x","y":"y"},
  "question": "localization",
  "genes": ["IL7R","NKG7","MS4A1","CD14"],
  "unit": "UMI per cell",
  "source": "Replace with verified study and layer",
  "caption": "Replace with the verified description and limits"
}
```

可选 width_mm、order、labels、palette 和 scales。若有项目锁，沿用真实身份及颜色对应关系。scales 的 expression、markers 使用从浅至深的有序色阶。实际调用与验收信息在 result.json 的 design.panels 中。阅读 observed、reference 和 color_advisories。定位图、标志矩阵不参与类别色检查。投影标签优先靠近类群，用短引线避让其他文字，拥挤时回退到类别图例。类别颜色可能难以区分时另交 locator。每次交付都查看最终文件。

自动色阶使用库内已查验的文献设计经验。颜色的具体 RGB、按点密度和类群数选择候选的条件均为本地设计决策。它们不能作为期刊规则或复制原论文调色板的证据。见 atlas-choices.json 中的分图、样式与来源图指纹。可在本地运行 python scripts/source_inventory.py 原图目录 清单目录，核对文件哈希、像素尺寸、关联和待核状态。清单中的 linked 仅代表 v3 单细胞路径已关联，index 是候选，hold 暂不直接采用。脚本不上传任何数据。

从原始分析记录确定 projection。支持 UMAP、t-SNE、PC、PHATE 和未命名轴 Dim。只画标志物矩阵时可省略。左下方向箭头随主图和定位附图保留，检查文字、方向和细胞遮挡。复跑 Alpha 1 投影任务时先在副本中补齐此字段。
