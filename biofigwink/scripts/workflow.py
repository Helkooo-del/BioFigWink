"""Route by scientific purpose first. Software availability is checked by the host."""
from pathlib import Path


# These are candidate workflows, not dependencies or assertions of software use.
METHODS = {
    "flow": ("FlowJo, FlowKit", "保留父群分母、通道变换和原门。门与事件同坐标。逐级核对存档与重算；仅有计数时只显示比例。"),
    "field": ("Fiji/ImageJ, Bio-Formats", "单一处理与对照按名称标组，固定剂量放图注。剂量比较需保留数值。定位图默认单通道与合并图同色，按通道跨条件共用显示范围，核对配准和空间方向。无标定不推算比例尺。"),
    "histology": ("QuPath, Fiji/ImageJ", "切片全景定位局部，核对染色、方向和物理标定。分析面积来自有效组织区域。"),
    "blot": ("Image Lab, Fiji/ImageJ", "先匹配具体胶与泳道图，检查条带中心和对照。展示连续原始区域、目标及条件。没有独立重复不加推断统计。"),
    "embedding": ("Seurat, Scanpy", "复用已验证的嵌入、细胞 ID 与注释，保持坐标比例。不给投影追加实验因果。"),
    "markers": ("Seurat DotPlot, Scanpy dotplot", "先核对表达层、零值、基因缩放和检出分母。双读数用面积和颜色双键，白底、斜基因名，细胞数入图注。"),
    "spatial": ("Loupe Browser, SpatialExperiment, Squidpy", "核对切片、坐标变换、点径、组织掩膜及色域。空间位置不可用降维坐标替代。"),
    "differential": ("DESeq2, edgeR, limma", "沿用已验证的对比方向和调整后统计量。效应与显著性、基因表达模式分别选图。"),
    "genome": ("IGV, Gviz", "坐标版本、区间、链方向、轨道顺序和信号归一化一致后再对齐。"),
    "structure": ("ChimeraX, PyMOL", "复用结构坐标、视角、链、残基与比例。已有渲染只作排版，不能从静态图推断运动。"),
    "survival": ("R survival, Prism", "核实起点、事件、竞争风险与删失。核对逐时点风险集。分组与删失用键，查数表默认另附。"),
    "forest": ("R metafor, forestplot", "效应量与区间按行对齐。检查参照、权重、区间定义及无效线。"),
    "dose": ("Prism, R drc", "保留实际剂量与单位、零剂量及重复。比较连续趋势时按组画线。可连接各浓度汇总值，拟合曲线需要模型和可识别参数。"),
    "paired": ("Prism, R", "按对象键匹配，区分绝对水平与个体差值。变化方向用组内有序零基线柱，避免把独立观测连线。"),
    "independent": ("Prism, R", "按独立实验单位比较。分布问题保留离散度。均值问题可用竖柱、独立观测及定义清楚的误差。"),
    "trace": ("采集软件, Prism, R", "按真实时间轴，保留缺测间隔。纵向个体轨迹与组级概括分开，展示趋势用折线，可标实测点，不跨缺测段连线。"),
    "sensor": ("仪器原生软件, Origin, Prism", "区分时序响应和校准曲线，保留单位、参考和采样间隔。不从图像重建原始信号。"),
    "correlation": ("Prism, R", "检查独立单位、重复点及尺度。拟合和区间要有分析依据。"),
    "mechanism": ("矢量编辑器", "保留区室、物种、方向和实验证据边界，区分观察与假说。"),
    "composite": ("各面板原生工作流与矢量排版", "逐面板独立选择方法，最后统一比较方向、色义、字号与标签。"),
}
PROJECTS = {".wsp", ".prism", ".pzfx", ".pzf", ".czi", ".lif", ".qpproj",
            ".pse", ".cxs", ".rds", ".h5ad", ".cloupe", ".nd2", ".opju"}


def workflow(design, files=(), *, verified=False, export_only=False):
    """Use host-inspected evidence. A filename alone cannot authorize replay."""
    kind = "independent" if design == "distribution" else design
    if kind not in METHODS:
        return {"mode": "inspect_literature", "check": "Find a matched method and panel first."}
    names, check = METHODS[kind]
    ext = {Path(p).suffix.lower() for p in files}
    if export_only:
        mode = "layout_only"
    elif ext & PROJECTS:
        mode = "inspect_native"
    elif kind == "flow" and ".fcs" in ext and not verified:
        mode = "need_gate_definition"
    elif verified:
        mode = "matched_render"
    else:
        mode = "inspect_inputs"
    return {"mode": mode, "candidates": names, "check": check,
            "executed": False, "record": "source, method, software actually run, verification and limits"}
