"""BioFigWink v5. Infer intent within the capabilities of the actual source."""

from pathlib import Path
import argparse
import hashlib
import json
import re
import tempfile
import shutil
import numpy as np
import pandas as pd

if __package__:
    from . import library_views as views, paper_rules, plates, study_contract as study
else:
    import study_contract as study
    import library_views as views
    import paper_rules
    import plates


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(p, x):
    p.write_text(
        json.dumps(x, ensure_ascii=False, allow_nan=False, indent=2), encoding="utf8"
    )


def local(base, files):
    out = {}
    for k, v in files.items():
        p = (base / v).resolve(strict=True)
        require(
            not Path(v).anchor and p.is_relative_to(base) and p.is_file(),
            "Use project-relative files",
        )
        out[k] = p
    return out


def inspect(p):
    p = Path(p)
    item = dict(
        file=p.name, sha256=sha(p), size=p.stat().st_size, status="metadata only"
    )
    ext = p.suffix.lower()
    if ext in (".csv", ".tsv"):
        d = pd.read_csv(p, sep="\t" if ext == ".tsv" else ",")
        item.update(
            rows=len(d),
            columns={
                c: dict(
                    type=str(d[c].dtype),
                    unique=int(d[c].nunique()),
                    missing=int(d[c].isna().sum()),
                )
                for c in d
            },
        )
    elif ext in (".tif", ".tiff", ".png", ".jpg", ".jpeg"):
        from PIL import Image

        with Image.open(p) as im:
            item.update(shape=im.size, mode=im.mode, frames=im.n_frames)
    elif ext == ".npz":
        with np.load(p, allow_pickle=False) as z:
            item.update(arrays={k: list(z[k].shape) for k in z.files})
    elif ext == ".pdb":
        item.update(
            chains=sorted(
                set(
                    l[21]
                    for l in p.read_text().splitlines()
                    if l.startswith("ATOM  ") and len(l) > 21
                )
            )
        )
    elif ext in (
        ".opju",
        ".prism",
        ".pzfx",
        ".fig",
        ".mat",
        ".rds",
        ".pse",
        ".h5ad",
        ".fcs",
        ".wsp",
    ):
        item.update(
            status="external project, read-only fingerprint, no deserialization"
        )
    return item


def infer(d, o):
    if d is None:
        return
    for k, names in dict(
        x=["x", "time", "before", "baseline", "dose", "day"],
        y=["y", "response", "after", "value", "measurement", "outcome"],
        id=["id", "subject", "animal", "donor", "barcode", "patient"],
        group=["group", "condition", "treatment", "arm"],
    ).items():
        hits = [c for c in d if c.casefold() in names]
        if k not in o and len(hits) == 1 and not (k == "id" and "maxgap" in o):
            o[k] = hits[0]
    for k in ["x", "y"]:
        if o.get(k):
            o.setdefault(k + "label", o[k])
    if o.get("y") and o.get("unit") and not o.get("x"):
        o["ylabel"] = o["ylabel"].split(" (")[0] + " (" + o["unit"] + ")"


def intent(q, files, o, d):
    """Partition by observed schema before matching language. Order is local to each schema."""

    def has(t):
        return re.search(t, q, re.I)

    def pick(default, *pairs):
        return next((v for r, v in pairs if has(r)), default)

    cols = set(d) if d is not None else set()
    if "pdb" in files:
        if has("残基对|两两|每个残基.*(多少|个数)|contact map|任意两个残基|非相邻接触"):
            return "contact"
        if has("夹角|虚拟角|bond angle"):
            return "geometry"
        if has("[A-Za-z]{3}[0-9]+|距.*最近|多远"):
            return "residue"
        return pick(
            "backbone",
            (
                "扭|弯曲|几何|键角|相邻|步长|二面角|torsion|bend|geometry|相继|连续残基",
                "geometry",
            ),
            ("接触|全链.*距离|残基对|成对距离|互相靠近|contact|两两", "contact"),
            ("位点|邻域|附近|周围|邻居|邻近|指定|中心残基|site|neighbo", "residue"),
        )
    if "events" in files:
        if has("双通道|两个通道|joint.*marginal|共同出现"):
            return "cytometry"
        return pick(
            "cytometry",
            (
                "各强度区间|信号区间|通道.*频数|单个|单一|单通道|一个通道|哪个强度|峰|累积|累计|边际分布|只看|一维|第一通道|single.channel|univariat|first channel",
                "channel",
            ),
        )
    if "other" in files:
        return "registration"
    if "image" in files and d is None:
        return pick(
            "field",
            ("蛋白印迹|条带|泳道|胶图|blot|电泳|免疫印迹|条纹", "blot"),
            (
                "剖面|沿|横向|纵向|从上到下|行均|列均|位置变化|profile|随位置|左右|从左|逐列|逐行",
                "profile",
            ),
            (
                "像素|灰度分布|亮度分布|强度分布|强度范围|过曝|饱和|pixel|dynamic range",
                "pixels",
            ),
        )
    if "image" in files:
        return pick(
            "spatial",
            (
                "同时检出|共表达|共现|同一捕获点|相关|联[合动]|相对更强|减后|平衡|相对优势|coexpress|co.exist|balance|关系",
                "coexpression",
            ),
        )
    if {"count", "parent"} <= cols or "child" in o:
        return "parent"
    if "features" in o:
        return pick(
            "identity",
            (
                "占全部|组成|占比|构成|规模|丰度|比例是否|分别有多少|多少细胞|数量|各群.*比例|composition|abundance",
                "composition",
            ),
            (
                "标记|标志|阳性率|检出率|检出比例|特异|各群.*表达|细胞类.*表达|marker|detection",
                "markers",
            ),
            ("表达|基因|信号|阳性|检出|expression|transcript|feature", "feature"),
        )
    if {"pvalue", "padj", "log2FoldChange"} <= cols:
        if has("双阈值|效应阈值|effect cutoff"):
            return "volcano"
        return pick(
            "volcano",
            (
                "各排前|最小的|排序|排名|排在|最强|最大|极端|前[几十百0-9]|两端|名次|top |rank|strongest",
                "ranking",
            ),
            (
                "平均|基线|丰度|表达量|计数|低表达|高表达|abundance|mean expression",
                "ma",
            ),
            (
                "多重|原始|校正前|调整前|校正后.*数量|阈值.*(多少|数量|变化)|零假设|均匀|发现数|假设检验|p值分布|raw p|multiplicity|adjustment",
                "multiplicity",
            ),
        )
    if {"event", "days", "arm"} <= cols:
        if has("生存|存活|在险|风险集|survival"):
            return "survival"
        if has("结束观察|时段.*删失"):
            return "followup"
        return pick(
            "survival",
            ("随访|观察期|跟踪|退出|删失时间|follow.up|observation length", "followup"),
        )
    if {"score", "y", "group"} <= cols:
        if has("四种组合|阳性门槛|分类错误|分类结果.*分数分布|按实际类别"):
            return "classification"
        return pick(
            "roc",
            (
                "亚组|分层|各组|组别|不同组|组间|分别.*发生|组.*区间|subgroup|wilson",
                "forest",
            ),
            (
                "真正患病|覆盖全部|找全|被选为|覆盖人群|真实阳性|精确率|查准|查全|阳性预测|召回|命中|富集|前.*%|precision|recall|lift|gain",
                "precision",
            ),
            (
                "校准|校正|可靠|一致|预测.*实际|实际.*预测|高估|低估|calibrat",
                "calibration",
            ),
            (
                "错分|误判|误分|混淆|分对|分类结果|给定|固定|0[.][0-9]|错判|confusion|misclass|分类表现",
                "classification",
            ),
        )
    if "id" in cols and not o.get("y") and len(cols) >= 4:
        if has("相对表达模式|聚类|归类|同步升高|各自相对自身|按变化模式"):
            return "cluster"
        return pick(
            "cluster",
            (
                "交集|并集|共有|独有|共同|重叠|特有|集合|阈值|overlap|intersect",
                "intersection",
            ),
            (
                "主成分|主要变异|变异来源|主轴|降维|投影|解释率|方差|分离|pca|principal",
                "pca",
            ),
            ("相似|距离|远近|相关|接近|相近|亲疏|similarity|correlat", "similarity"),
        )
    if "maxgap" in o or "window" in o:
        return pick(
            "response",
            (
                "下一次|前后两次|变异|波动|局部.*(幅度|离散)|稳定|噪声|相邻|增量|滞后|自相关|variability|fluctuation|noise|lag",
                "variability",
            ),
        )
    if has("循环伏安|扫描|回扫|回环|回线|电位|正扫|往返|cyclic|voltam|hysteresis|反扫"):
        return "cycle"
    if "ratio" in o or has(
        "标定|标准曲线|标准品|校准|灵敏度|标准液|standard curve|calibrat"
    ):
        return "standard"
    if (
        o.get("id")
        and o.get("x")
        and (
            not d[o["id"]].is_unique
            or not o.get("group")
            or has("配对|匹配|paired|matched|前后|before.*after")
        )
    ):
        if d[o["id"]].is_unique and has(
            "变化.*平均|平均.*变化量|增减量.*关系|相对.*起始值|基线.*(增加量|减少量|增量)"
        ):
            return "change"
        if (
            not o.get("unit")
            and has("浓度|梯度|dose")
            and not has("峰|药代|血药|最高.*浓度|暴露|auc")
        ):
            return "dose"
        if has("缺测.*(留|断)|随.*龄.*变|日龄变化|纵向轨迹|逐时点|随时间变化"):
            return "trajectory"
        if has("药代|暴露|达峰|峰值|峰浓度|最大浓度|血药|峰时间|auc|peak|exposure"):
            return "kinetics"
        if has(
            "缺失|缺测|覆盖|可用|遗漏|完整性|失访|连续完成|留存|掉队|脱落|随访|多少.*测|哪些.*测|missing|coverage|retention|available|attrition"
        ):
            return "availability"
        if has(
            "剂量|底物|浓度依赖|浓度梯度|随着?浓度|不同浓度|各浓度|递增|浓度.*反应|dose|concentration.response|浓度.*响应"
        ):
            return "dose"
        if has(
            "相对变化|百分比|基线.*(变化|变化量|改变|差|效应)|起点.*(改变|差|变化)|初始.*(变化|差)|变化.*(起点|基线|初始)|差值.*(平均|基线)|change.*baseline|percent change|初值|基线依赖"
        ):
            return "change"
        if (
            has(
                "配对|前后|匹配|两次|一一对应|paired|matched|before.*after|处理前|对照.*处理"
            )
            or o.get("unit")
            and d[o["id"]].is_unique
        ):
            return "paired"
        return "trajectory"
    if o.get("group"):
        if o.get("x") and o.get("y") and has("条件中位|conditional median"):
            return "association"
        if has("中位.*(极差|最小|最大)"):
            return "column"
        if has("分布.*峰|核密度|多峰"):
            return "violin"
        if has("排名|排得|名次|秩次"):
            return "association"
        if has("百分位|累计分布"):
            return "ecdf"
        return pick(
            "column",
            (
                "累计|累积|分位数曲线|达到|不超过|低于|超过.*(比例|概率)|分布函数|cumulative|ecdf",
                "ecdf",
            ),
            (
                "频数|频率|分箱|区间.*(数|频|占比)|分段|每.*区间|直方|histogram|binned|各区间",
                "histogram",
            ),
            ("四分|箱|中位|异常值|离群|中间一半|分位|quartile|outlier|boxplot", "box"),
            (
                "密度|形状|多峰|双峰|分布形态|偏态|分布轮廓|峰形|density|modal|violin",
                "violin",
            ),
            (
                "双因|两因|组合|交互|条件.*因素|因素|剂量|处理.*浓度|浓度.*处理|交叉|factorial|interaction|two.factor",
                "grouped",
            ),
            (
                "关系|联系|关联|相关|协变|对应|相关性|随.*变化|association|relat|correlat|预测",
                "association",
            ),
        )
    if o.get("x") and o.get("y"):
        return "association"
    raise ValueError("Specify the observational unit, measured columns and comparison")


def choose(k, q, o, n):
    opts = views.catalog()[k]["views"]
    # Decision cues refer to estimands, never to the filename, source study or job ID.
    cues = {
        "column": ["", "中位|极差|median"],
        "grouped": ["", "交互|水平.*趋势|interaction", "差值|contrast"],
        "box": ["", "尾部分位|letter"],
        "violin": ["", "原始|观测点|个体|raw", "山脊|叠放|ridge"],
        "association": [
            "",
            "密集|拥挤|遮挡|密度|dense|crowd",
            "秩|排名|rank",
            "条件中位|分箱.*中位|conditional",
        ],
        "paired": [
            "",
            "差值.*排序|按差|rank",
            "累积|累计|cumulative",
            "差值.*分布|变化.*分布|hist",
        ],
        "change": [
            "",
            "平均.*差|均值.*差|差.*均值|mean.diff",
            "%|百分|相对|percent|relative",
        ],
        "trajectory": [
            "",
            "平均|群体|均值|mean",
            "相邻.*变化|逐次|increment",
            "矩阵|matrix",
        ],
        "availability": [
            "",
            "多少|覆盖|可用率|比例|coverage",
            "保留|留存|持续|retention",
        ],
        "dose": ["", "平均|总体|均值|mean", "增量|相邻|increment"],
        "histogram": ["", "比例|频率|占比|百分比|fraction", "合并|pooled"],
        "ecdf": ["", "超过|高于|above", "分位|quantile"],
        "cytometry": ["", "平滑|等高|轮廓|contour", "边缘|边际|margin"],
        "channel": ["", "累计|累积|cumul", "峰|peak"],
        "parent": ["", "嵌套|层级|nested", "绝对|事件数|计数|负荷|load"],
        "identity": ["", "分开|分面|分别|facet|separate", "聚焦|突出|高亮|focus"],
        "feature": [
            "",
            "非零|阳性|positive",
            "两个|两种|两基因|并排|two|both",
            "共现|同时阳性|coincident",
        ],
        "markers": [
            "",
            "特异|specific",
            "只.*检出|仅.*阳性|能检测到.*占多少|detection only",
        ],
        "composition": ["", "绝对|多少|数量|计数|counts", "优势|dominance"],
        "spatial": ["", "坐标|位置分布|location", "分别|并列|两种|split"],
        "coexpression": ["", "比值|平衡|差值|偏向|balance", "关系|相关|relationship"],
        "volcano": [
            "",
            "双阈值|至少.*倍|倍数阈值|效应阈值|同时.*阈值|effect cutoff",
            "密度|拥挤|density",
        ],
        "ma": ["", "分层|区间|分箱|bands", "离散|波动|dispersion"],
        "multiplicity": [
            "",
            "前后|调整|对比|校正.*影响|adjustment",
            "发现|数量|多少|阈值|discoveries",
        ],
        "ranking": ["", "全部|整体|全体|waterfall", "两端|双尾|tails"],
        "pca": ["", "方差|贡献率|解释|variance", "载荷|驱动|loading"],
        "cluster": ["", "列聚|样本聚|column", "量级差异|原始读数|原始表达|raw"],
        "similarity": ["", "距离|distance", "树|tree"],
        "intersection": ["", "共有|包含|inclusive", "相似|jaccard"],
        "survival": [
            "",
            "风险集|在险|at risk",
            "累计发生|失败概率|loss",
            "累积风险|hazard",
        ],
        "followup": ["", "逐个|个体|rug", "退出|exit"],
        "roc": ["", "随阈值|阈值变化|调高.*阈值|threshold", "约登|youden"],
        "calibration": ["", "偏差|误差|error", "累计|累积|cumulative"],
        "classification": ["", "比率|百分|比例|rates", "分数分布|scores"],
        "forest": ["", "预测.*实际|预测.*观察|observed", "残差|residual"],
        "precision": ["", "提升|富集|lift", "增益|gain"],
        "field": [
            "",
            "局部|裁剪|细节|detail",
            "原图.*局部|定位|上下文|全景.*放大|context",
        ],
        "profile": ["", "纵|上下|垂直|vertical", "范围|包络|envelope"],
        "pixels": ["", "空间|位置|spatial", "尾部|饱和|超过阈值|tails"],
        "blot": ["", "原膜|原图|定位|全图|完整.*膜|linked", "投影|projection"],
        "registration": ["", "叠加|合并|重叠|融合|merge|overlay", "相关|联合|joint"],
        "backbone": ["", "视角|多面|views", "端点|两端|ends"],
        "residue": ["", "距离|distances", "最近|nearest"],
        "contact": ["", "阈值|二值|binary", "数目|多少|数量|度数|degree"],
        "geometry": ["", "角度|弯|夹角|bend", "扭|二面角|torsion"],
        "response": ["", "相对起点|基线|change", "速率|导数|斜率|slope"],
        "standard": ["", "灵敏|斜率|sensitivity", "残差|偏离|residual"],
        "cycle": ["", "分支|分开|branch", "顺序.*变化|采集序号|采样顺序|history"],
        "variability": ["", "自相关|滞后|lag", "相邻|增量|increment"],
        "kinetics": ["", "时间|何时|time of peak", "暴露|面积|auc|exposure"],
    }
    refinements = {
        "cluster": [("columns", "样本.*聚类|聚类.*样本(?!顺序)")],
        "residue": [("distances", "多远|分别.*距离"), ("nearest", "最近|nearest")],
        "volcano": [("effect", "倍.*(上调|下调)|倍数|倍变化|fold change cutoff")],
        "intersection": [
            ("jaccard", "并集.*比例|jaccard"),
            ("exclusive", "独有|只计|exclusive"),
        ],
        "availability": [("retention", "连续完成|连续.*此前")],
        "roc": [("threshold", "阈值.*(移动|低到高|改变)")],
        "multiplicity": [("qq", "均匀|零假设|预期分布|uniform")],
        "spatial": [("split", "形态.*(位置|表达)|完整组织|并排")],
        "ranking": [("tails", "上调.*下调|两端|两侧")],
        "ecdf": [("below", "不超过|上限|at most"), ("quantile", "百分位|分位范围")],
        "pca": [("scores", "前两.*方向|投影")],
        "backbone": [("views", "垂直|正交|多个方向"), ("ends", "首尾|两端")],
        "parent": [
            ("nested", "剩下|未进入|没有进入|剩余"),
            ("fraction", "百分|占比|比例"),
        ],
        "cycle": [("branch", "扫描方向|回扫.*区别")],
        "paired": [("difference", "变化大小|排列")],
        "variability": [("lag", "下一次|前后两次")],
        "registration": [
            ("joint", "强度组合|联合分布|多频繁"),
            ("merge", "同一位置|同时看到|重合"),
        ],
        "calibration": [("error", "高或低|相差|偏离多少")],
        "forest": [("observed", "平均预测|实测.*预测|实际.*预测")],
        "identity": [("focus", "相对其余|其余细胞|突出")],
        "contact": [("degree", "多少|计数|数目"), ("binary", "小于|低于|阈值")],
        "pixels": [("spatial", "每一行|各行|位置.*分布")],
        "followup": [("exit", "结束观察|退出")],
        "precision": [("gain", "累计|覆盖人群|累积")],
        "markers": [("detection", "比例.*检出|检出.*比例")],
        "grouped": [("interaction", "趋势|随.*变化")],
        "box": [("letter", "80%|百分之八十")],
        "field": [("context", "完整视野|找到.*区域|标出.*位置")],
        "profile": [("vertical", "从上到下|每一行")],
        "association": [("rank", "名次|排得|平均秩")],
        "coexpression": [("balance", "相对更强|减后者|差值")],
        "change": [("mean_delta", "平均|均值")],
        "cytometry": [("margins", "各自|单独.*分布")],
        "dose": [("increment", "下一个|每增加|逐级变化")],
    }
    target = next(
        (v for v, pattern in refinements.get(k, []) if re.search(pattern, q, re.I)),
        None,
    )
    if k == "markers" and re.search("平均|mean", q, re.I):
        target = "dots"
    ranked = []
    for i, (v, meaning) in enumerate(opts.items()):
        cue = cues[k][i]
        score = 8 + i / 10 if cue and re.search(cue, q, re.I) else (2 if not i else 0)
        if k == "association" and v == "hex" and n >= 1200:
            score += 3
        if k == "trajectory" and v == "matrix" and n >= 3000:
            score += 2.2
        if v == target:
            score += 20
        deny = {
            "hex": n < 80,
            "focus": not o.get("focus"),
            "paired_maps": len(o.get("features", [])) < 2,
            "coincident": len(o.get("features", [])) < 2,
        }.get(v, False)
        require(not (deny and score >= 8), f"Insufficient data for {meaning}")
        ranked.append(
            dict(
                view=v,
                meaning=meaning,
                score=score,
                eligible=not deny,
                match=cue if score >= 8 else None,
            )
        )
    return sorted(ranked, key=lambda x: (x["eligible"], x["score"]), reverse=True)


def validate(k, v, o, d, files, info):
    if d is not None:
        require(len(d) > 1, "No observations")
        for role in ("id", "group", "x", "y", "total"):
            c = o.get(role)
            if not c:
                continue
            require(
                c in d and not d[c].isna().any(),
                f"Missing {role}. Resolve missing rows explicitly.",
            )
            if role in ("x", "y", "total"):
                require(np.isfinite(d[c].to_numpy(float)).all(), "Nonfinite numbers")
        for c in ("id", "sample", "barcode"):
            if c in d and c != o.get("id"):
                require(
                    d[c].is_unique and d[c].notna().all(), "Invalid independent IDs"
                )
        if o.get("id"):
            keys = [o["id"]] + (
                [o["x"]]
                if k in ("dose", "trajectory", "availability", "kinetics", "grouped")
                else []
            )
            require(not d.duplicated(keys).any(), "Repeated unit or ambiguous pairing")
        if o.get("features"):
            features = o["features"]
            require(
                len(features) == len(set(features))
                and features
                and set(features) <= set(d),
                "Measured feature missing or repeated",
            )
            m = d[features].to_numpy(float)
            require(
                np.isfinite(m).all() and m.min() >= 0,
                "Check layer and missing expression",
            )
            if o.get("total"):
                require(
                    (d[o["total"]] > 0).all()
                    and np.all(m.sum(1) <= d[o["total"]].to_numpy() + 1e-6),
                    "Expression exceeds library total",
                )
        if k == "grouped" and o.get("id"):
            require(
                d.groupby(o["id"])[o["group"]].nunique().max() == 1,
                "Check whether the same subject crosses experimental groups",
            )
        if k in ("calibration", "roc", "classification", "precision", "forest"):
            require(
                set(d.y) == {0, 1}
                and d.score.between(0, 1).all()
                and (k != "forest" or d.group.notna().all()),
                "Verify both classes and probability scores. Stratum estimates also require group labels",
            )
            if "cutoff" in o:
                require(0 < o["cutoff"] < 1, "Check decision threshold")
        if k in ("ma", "ranking", "volcano", "multiplicity"):
            for col in ("padj", "pvalue"):
                z = d[col].dropna()
                require(len(z) and ((z > 0) & (z <= 1)).all(), "Invalid probability")
            if k not in ("multiplicity", "ranking"):
                require("alpha" in o, "Supply approved adjusted P threshold")
        if k in ("survival", "followup"):
            require(
                d.days.ge(0).all()
                and set(d.event) == {0, 1}
                and not d.arm.isna().any(),
                "Check follow-up time and censoring",
            )
        if k in ("response", "variability", "standard", "cycle"):
            dx = np.diff(d[o["x"]].to_numpy(float))
            require(
                (dx.min() < 0 < dx.max()) if k == "cycle" else dx.min() > 0,
                "Preserve acquisition order",
            )
            if "maxgap" in o:
                require(
                    o["maxgap"] >= np.median(dx) * 0.9999,
                    "Gap would remove normal sampling intervals",
                )
            if "window" in o:
                require(2 <= o["window"] < len(d), "Invalid window")
        if k in ("paired", "change", "association"):
            require(o["x"] != o["y"], "Two distinct measurements required")
        if k in ("dose", "kinetics", "availability", "trajectory"):
            require(
                d[o["id"]].nunique() >= 2 and d[o["x"]].nunique() >= 2,
                "Check unit ID and observation index",
            )
        if k in ("pca", "cluster", "similarity", "intersection"):
            require(
                d.columns[0] == "id" and d.id.is_unique,
                "Expected unique feature IDs in the first column",
            )
            mat = d.iloc[:, 1:].to_numpy(float)
            require(
                np.isfinite(mat).all() and mat.min() >= 0,
                "Normalized counts must be finite and nonnegative",
            )
            require(
                k == "intersection" or (np.ptp(mat, axis=1) > 0).all(),
                "Constant feature cannot be standardized. Review filtering.",
            )
        if k == "ma":
            require(d["baseMean"].dropna().ge(0).all(), "Negative mean abundance")
        if k == "box":
            require(
                d.groupby(o["group"]).size().min() > 1,
                "Need multiple observations for within-group quantiles",
            )
        if k == "grouped":
            n = d.groupby([o["group"], o["x"]]).size().unstack(fill_value=0)
            require(
                n.min().min() >= 2,
                "Missing factor combination or insufficient observations for SD",
            )
        if k == "parent":
            require(
                d["count"].between(0, d["parent"]).all() and (d.parent > 0).all(),
                "Check recorded parent",
            )
    if k == "violin":
        require(
            (d.groupby(o["group"])[o["y"]].nunique() > 1).all(),
            "Constant group cannot support a density estimate",
        )
    if "events" in files:
        with np.load(files["events"], allow_pickle=False) as z:
            xy = z["xy"]
        l, r, b, t = o["bounds"]
        require(
            xy.ndim == 2
            and xy.shape[1] == 2
            and np.isfinite(xy).all()
            and l < r
            and b < t
            and (
                (xy[:, 0] >= l) & (xy[:, 0] <= r) & (xy[:, 1] >= b) & (xy[:, 1] <= t)
            ).any(),
            "Check event coordinates and transformation",
        )
    if "image" in files:
        w, h = info["image"]["shape"]
        if "table" in files:
            require([w, h] == o["shape"], "Wrong registration dimensions")
            x, y = d[o["x"]], d[o["y"]]
            require(
                ((x >= 0) & (x < w) & (y >= 0) & (y < h)).all(),
                "Registered spot outside tissue image. Check pixel origin and scaling.",
            )
        else:
            lo, hi = o["range"]
            require(hi > lo, "Invalid display range")
            a, b, c, e = o.get("box", [0, 0, w, h])
            require(0 <= a < c <= w and 0 <= b < e <= h, "Crop outside field")
            if k == "blot":
                require(
                    "box" in o and o.get("contiguous", True),
                    "Specify a continuous source crop",
                )
        if "other" in files:
            require(
                o.get("registered") is True and list(info["other"]["shape"]) == [w, h],
                "Verify registration",
            )
            require(
                files["other"] != files["image"]
                or o.get("plane") != o.get("other_plane"),
                "Duplicate channels",
            )
            o.setdefault(
                "rgb",
                (
                    [[1, 0, 0], [0, 1, 0]]
                    if o.get("xlabel") == "Red"
                    else [[0.09, 0.28, 1], [1, 0.64, 0]]
                ),
            )
    if "pdb" in files:
        require(
            o["chain"] in info["pdb"]["chains"] and 0 < o["radius"] < 100,
            "Invalid chain or radius",
        )
        m = plates.chain(files["pdb"], o["chain"])
        require(
            o["site"] in m and m[o["site"]][0] == o["residue"],
            "Mismatched residue assignment",
        )


def plan(request, base):
    if (
        isinstance(request.get("analysis"), dict)
        and request["analysis"].get("companion") is not None
    ):
        if __package__:
            from .story import plan_pair
        else:
            from story import plan_pair
        return plan_pair(request, base)
    if "alternatives" in request:
        raise ValueError("Use studio.py explore for multiple deliberate layouts")
    base = Path(base).resolve()
    if __package__:
        from .question_contract import question, contract
    else:
        from question_contract import question, contract
    from_model = "analysis" in request or (
        request.get("version") == 5 and request.get("interpretation") != "legacy"
    )
    if from_model:
        require(
            isinstance(request.get("prompt"), str) and request["prompt"].strip(),
            "Supply the original question",
        )
        if __package__:
            from . import prerequisites
        else:
            import prerequisites
        k, preferred, note, candidates = prerequisites.resolve(request)
        q = request["prompt"].strip()
    else:
        q = question(request)
    require(
        not set(request) & {"family", "view", "question", "caption", "_v4"},
        "Use observations and prompt, or use v3 explicit recipes",
    )
    require(
        q and request.get("source", "").strip(), "Provide the study question and source"
    )
    files = local(base, request["files"])
    if "signal" in files:
        if __package__:
            from .source_bridge import signal_mode
        else:
            from source_bridge import signal_mode
        mode = signal_mode(q)
        return dict(
            mode=mode,
            backend=request.get("backend", "matlab"),
            state="pending input and software verification",
            input=inspect(files["signal"]),
        )
    if request.get("backend") == "fiji" or "h5ad" in files:
        return dict(
            backend="scanpy" if "h5ad" in files else "fiji",
            state="pending verification",
            input=[inspect(f) for f in files.values()],
        )
    require(
        not {"request.json", "_bfw_plan.json"}
        & {str(x).casefold() for x in request["files"].values()},
        "Reserved file name",
    )
    info = {k: inspect(p) for k, p in files.items()}
    for role, want in request.get("source_hashes", {}).items():
        require(
            role in info and info[role]["sha256"] == want,
            "Changed source or channel mapping: " + role,
        )
    o = dict(request.get("data", {}))
    if not from_model:
        _, note = study.resolve(request["prompt"], request.get("comparison"))
        note["interpretation"] = "legacy"
    d = study.normalize(files["table"], o) if "table" in files else None
    if (
        d is not None
        and not o.get("y")
        and not o.get("features")
        and not set(d).intersection({"pvalue", "score", "days", "event", "parent"})
        and o.get("unit_id")
    ):
        o.setdefault("id", o["unit_id"])
    if from_model:
        prerequisites.check(
            k, preferred, note["analysis"], files, d, o, request.get("facts", {})
        )
        for axis in ("x", "y"):
            if o.get(axis):
                o.setdefault(axis + "label", o[axis])
    else:
        infer(d, o)
        k = intent(q, files, o, d)
        k, preferred = study.decide(k, q, o, d, note)
        if request.get("comparison") and not note.get("conflicts"):
            # Only use a compatible paraphrase to refine a default within the same design.
            host = study.split(request["comparison"])[0]
            try:
                hk = intent(host, files, o, d)
                if hk == k and not preferred:
                    raw_options = choose(k, q, o, len(d) if d is not None else 0)
                    hint = choose(k, host, o, len(d) if d is not None else 0)
                    if (
                        raw_options[0]["score"] < 8
                        and hint[0]["score"] >= 8
                        and not note["omissions"]
                        and not set(note["forbidden"])
                        and study.concepts(host) <= study.concepts(q)
                    ):
                        preferred = hint[0]["view"]
                        note["resolution"] = "compatible within-design clarification"
            except (ValueError, KeyError):
                note["resolution"] = "unverified paraphrase ignored"
    require(from_model or len(q) > 2, "Specify a scientific comparison")
    if "maxgap" in o and d is not None:
        for c in ("subject", "Subject", "donor", "patient"):
            if c in d:
                require(d[c].nunique() == 1, "Split independent recordings first")
    if k in ("paired", "change"):
        require(o.get("id") and o.get("unit"), "Specify matching key and common unit")
    if (
        not from_model
        and "features" in o
        and o.get("features")
        and "image" not in files
    ):
        selected = [
            a
            for a in o["features"]
            if re.search(
                r"(?<![a-zA-Z0-9])" + re.escape(a) + r"(?![a-zA-Z0-9])", q, re.I
            )
        ]
        if selected and k in ("feature", "spatial"):
            o["features"] = selected
    if k in ("identity", "feature") and o.get("embedding"):
        o.update(axis_x=o["embedding"] + " 1", axis_y=o["embedding"] + " 2")
    if k == "column" and not o.get("y"):
        raise ValueError("Identify the independent outcome")
    n = len(d) if d is not None else 0
    if not from_model:
        candidates = choose(k, q, o, n)
    if preferred and not from_model:
        choices = [
            item
            for item in candidates
            if item["view"] == preferred and item["eligible"]
        ]
        require(choices, "Requested comparison lacks necessary data")
        choices[0]["reason"] = "explicit estimand and design"
        candidates.sort(key=lambda item: item["view"] != preferred)
    v = candidates[0]["view"]
    for role in ("id", "x", "y", "group", "unit_id", "donor"):
        if d is not None and o.get(role):
            require(o[role] in d, "Missing column for " + role)
    study.guard(k, v, "" if from_model else q, d, o, note, request.get("facts", {}))
    if k == "survival" or k == "followup":
        o["order"] = study.order(d.arm, o.get("order"))
    validate(k, v, o, d, files, info)
    groups = (
        o.get("order") or [str(i) for i in d[o["group"]].unique()]
        if d is not None and o.get("group")
        else []
    )
    if k in ("survival", "followup"):
        groups = o["order"]
    if k in ("paired", "change"):
        groups = [o["xlabel"], o["ylabel"]]
    width = float(
        request.get(
            "width_mm",
            (
                145
                if len(groups) > 5 or k in ("spatial", "cluster", "markers", "identity")
                else 55 if k in ("field", "registration", "blot") else 110
            ),
        )
    )
    if (
        "width_mm" not in request
        and k in ("field", "blot", "registration")
        and v in ("full", "framed", "detail", "merge", "separate")
    ):
        px = info["image"]["shape"][0]
        if v != "full" and "box" in o:
            px = o["box"][2] - o["box"][0]
        width = max(
            38, min(width, int(px * 25.4 / 300) * (2 if v == "separate" else 1))
        )
    require(38 <= width <= 210, "Final width outside supported range")
    facts = {
        **request.get("facts", {}),
        **{a: b for a, b in o.items() if type(b) == bool},
        "groups": groups or 1,
        "terms": "" if from_model else q,
        "density": "high" if n > 800 else "low" if n < 50 else "medium",
        "width_mm": width,
    }
    locked = request.get("colors", {})
    if locked:
        facts["palette_locked"] = True
    if __package__:
        from .bar_edges import validate as validate_outline
    else:
        from bar_edges import validate as validate_outline
    design = paper_rules.select(k, v, facts)
    design["bar_outline"] = validate_outline(request.get("bar_outline", "auto"))
    require(not design["conflicts"], str(design["conflicts"]))
    if locked:
        require(
            groups
            and set(groups) <= set(locked)
            and len(set(locked.values())) == len(locked)
            and all(re.fullmatch("#[a-fA-F0-9]{6}", s) for s in locked.values()),
            "Complete, distinct project colors needed",
        )
        design["palette"] = [locked[t] for t in groups]
    if __package__:
        from . import native_bridge
        from .v5_style import refine
    else:
        import native_bridge
        from v5_style import refine
    engine, why = native_bridge.select(request, k, v)
    design["engine_reason"] = why
    refine(design, k, v, width, groups, d, o, facts, locked)
    if from_model:
        if __package__:
            from .measurement_profile import profile, style
        else:
            from measurement_profile import profile, style
        vp = profile(k, v, d, o, width, info, facts)
        design["visual"] = vp
        if engine != "r":
            style(design, vp, k, v, groups, width)
        if __package__:
            from .cns_atlas import bind
        else:
            from cns_atlas import bind
        bind(
            design,
            request.get("art_direction"),
            k,
            v,
            groups,
            width,
            locked,
            facts.get("monochrome"),
            engine,
        )
    spec = views.catalog()[k]
    notes = []
    if k in ("cluster", "similarity", "pca", "intersection"):
        notes.append("Descriptive of supplied features only.")
    if k in ("identity", "feature", "composition", "markers"):
        notes.append("Cells or nuclei are display units, not donor replicates.")
    if k in ("trajectory", "response", "variability"):
        notes.append("No interpolation over missing observations.")
    if k == "variability" and v == "moving":
        notes.append(
            f"Rolling windows contain {o['window']} consecutive readings, reset after gaps."
        )
    if k == "change":
        notes.append(
            "Descriptive association. The change shares terms with its reference."
        )
    if k == "kinetics":
        notes.append(
            "Observed samples only. Areas use trapezoids on the actual time scale."
        )
    if k in ("paired", "change"):
        notes.append("Within-unit matching by " + o["id"] + ".")
    if k == "survival":
        notes.append("Right censoring. Time in " + o.get("time_unit", "days") + ".")
    if k in ("trajectory", "dose", "grouped") and v in (
        "mean",
        "response",
        "bars",
        "interaction",
    ):
        notes.append("Mean and sample SD where error bars are shown.")
    if k == "markers":
        notes.append(
            "Detection is the fraction above zero within each class. Means include measured zeros. Scale: "
            + o["ylabel"]
            + "."
        )
    if k == "composition":
        notes.append(
            "Denominator: "
            + (
                "cells within each " + o["donor"]
                if o.get("donor")
                else "all supplied cells"
            )
            + "."
        )
    if k == "roc":
        notes.append(
            "Positive class "
            + str(o.get("positive", 1))
            + ". Positive scores are "
            + o.get("direction", "higher")
            + "."
        )
    if k == "volcano" and v == "effect":
        notes.append(
            f"Adjusted P {'≤' if o.get('alpha_inclusive') else '<'} {o['alpha']:g} and absolute log2 fold change {'≥' if o.get('effect_inclusive', True) else '>'} {o['effect']:g}."
        )
    if k == "grouped" and v == "contrast":
        notes.append(groups[1] + " minus " + groups[0] + ".")
    if k == "association" and v == "conditional":
        notes.append(
            "Median and interquartile range per quantile bin. Shared boundaries enter the higher bin."
        )
    if o.get("subset"):
        notes.append(
            "Subset: "
            + ", ".join(f"{key} = {val}" for key, val in o["subset"].items())
            + "."
        )
    if k in ("field", "registration", "blot"):
        notes.append("Display range " + str(o["range"]) + ".")
        if k == "registration":
            notes.append("Channel order: " + o["xlabel"] + ", " + o["ylabel"] + ".")
    return dict(
        version=5,
        constraints=note,
        prompt=request["prompt"].strip(),
        evidence=contract(request, q, d, o, files, k, candidates),
        design="library",
        family=k,
        view=v,
        files=request["files"],
        data=o,
        width_mm=width,
        source=request["source"],
        caption=spec["views"][v][:1].upper()
        + spec["views"][v][1:]
        + ". "
        + spec["requires"].rstrip(".")
        + ". "
        + " ".join(notes),
        _v4=design,
        candidates=candidates,
        observations=info,
        groups=groups,
        backend=engine,
        declarations=request.get("facts", {}),
    )


def readback(folder, j, r):
    import xml.etree.ElementTree as ET

    svg = ET.parse(folder / "figure.svg").getroot()
    if __package__:
        from .printproof import crosscheck
    else:
        from printproof import crosscheck
    tags = ["".join(x.itertext()) for x in svg.findall(".//{*}text")]
    palette = j["_v4"]["palette"]
    raw = (folder / "figure.svg").read_text(encoding="utf8").lower()
    from PIL import Image, ImageOps

    with Image.open(folder / "figure.png") as im:
        im.thumbnail((700, 700))
        im.convert("RGB").save(folder / "proof.png")
        ImageOps.grayscale(im).save(folder / "grayscale.png")
        require(np.unique(np.asarray(im.convert("L"))).size > 3, "Empty export")
    if j["family"] in ("identity", "feature"):
        require(
            all(
                j["data"].get("embedding", "UMAP") + idx in tags for idx in (" 1", " 2")
            ),
            "UMAP axes missing from export",
        )
    return dict(
        svg_labels=tags,
        crosscheck=crosscheck(svg, folder, r["metrics"]),
        vector_colors=[c for c in palette if c.lower() in raw],
        raster_layers=len(svg.findall(".//{*}image")),
        width_mm=j["width_mm"],
        metrics=r["metrics"],
        review="inspect proof and grayscale at intended size",
    )


def run_request(request, base, destination):
    if (
        isinstance(request.get("analysis"), dict)
        and request["analysis"].get("companion") is not None
    ):
        if __package__:
            from .story import render_pair
        else:
            from story import render_pair
        return render_pair(request, base, destination)
    base = Path(base).resolve()
    if set(request["files"]) & {"signal", "h5ad"} or request.get("backend") == "fiji":
        if __package__:
            from .source_bridge import dispatch
        else:
            from source_bridge import dispatch
        return dispatch(request, base, destination)
    j = plan(request, base)
    if j["backend"] == "r":
        if __package__:
            from .native_bridge import render
        else:
            from native_bridge import render
        result = render(j, request, base, destination)
        if "visual" in j["_v4"]:
            if __package__:
                from .proof_review import prepare
            else:
                from proof_review import prepare
            prepare(Path(destination), request, j, result)
        return result
    dest = Path(destination).resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    require(not dest.exists(), "Use a fresh destination")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        tmp = Path(tmp)
        src = tmp / "source"
        src.mkdir()
        files = local(base, j["files"])
        for k, p in files.items():
            new = src / j["files"][k]
            require(new.resolve().is_relative_to(src), "Unsafe path")
            new.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, new)
            require(
                sha(new) == j["observations"][k]["sha256"],
                "Input changed during planning",
            )
        save(src / "_bfw_plan.json", j)
        folder = tmp / "panel"
        r = plates.build(src / "_bfw_plan.json", folder)
        r.update(version=5, objects=readback(folder, j, r))
        if "axis_y_pt" in r["metrics"]["print"]:
            if __package__:
                from .printproof import numeric
            else:
                from printproof import numeric
            r["objects"]["numeric"] = numeric(
                folder / "figure.svg",
                study.read(src / j["files"]["table"], j["data"]),
                j,
                r["metrics"]["print"]["axis_y_pt"],
            )
        save(folder / "result.json", r)
        save(folder / "decision.json", j)
        if __package__:
            from .figure_check import audit
        else:
            from figure_check import audit
        if request.get("journal"):
            save(
                folder / "journal.json",
                audit(
                    folder,
                    request["journal"],
                    request.get("stage", "initial"),
                    request.get("article", "research"),
                ),
            )
        save(
            src / "request.json",
            dict(request, version=5, interpretation=j["constraints"]["interpretation"]),
        )
        (src / "_bfw_plan.json").unlink()
        src.rename(folder / "source")
        m = r["metrics"]
        details = " ".join(
            f"{key} = {m[key]}."
            for key in (
                "n",
                "sizes",
                "excluded",
                "units",
                "observed",
                "events",
                "outside",
                "highlighted",
                "saturation",
            )
            if key in m
        )
        if "series" in m:
            details = (
                "Observed units per visit ("
                + ", ".join(f"{x:g}" for x in m["time_or_dose"])
                + "). "
                + " ".join(
                    f"{x['group']} (n = {', '.join(map(str, x['observed']))})."
                    for x in m["series"]
                )
            )
        if j["family"] == "column":
            counts = ", ".join(
                f"{g} (n = {n})" for g, n in zip(j["groups"], m["sizes"])
            )
            details = (
                counts
                + ". "
                + (
                    "Centre and bars show the arithmetic mean and sample SD."
                    if j["view"] == "mean_sd"
                    else "Centre and bars show the median and observed range."
                )
            )
        (folder / "alt.txt").write_text(
            " ".join([m["meaning"], ", ".join(j["groups"]), details]), encoding="utf8"
        )
        with (folder / "caption.txt").open("a", encoding="utf8") as f:
            f.write(details + "\n")
            for message in m.get("display_notes", []):
                f.write(message + "\n")
        if "matrix_order" in m:
            save(folder / "order.json", m["matrix_order"])
        if "visual" in j["_v4"]:
            if __package__:
                from .proof_review import prepare
            else:
                from proof_review import prepare
            prepare(folder, request, j, r)
        require(
            all(sha(p) == j["observations"][k]["sha256"] for k, p in files.items()),
            "Input changed",
        )
        folder.rename(dest)
        return r


def run(config, destination):
    config = Path(config).resolve()
    return run_request(
        json.loads(config.read_text(encoding="utf-8-sig")), config.parent, destination
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "action", choices=["catalog", "inspect", "plan", "render", "explore"]
    )
    cli.add_argument("input", type=Path, nargs="?")
    cli.add_argument("output", type=Path, nargs="?")
    a = cli.parse_args()
    if a.action == "catalog":
        result = views.catalog()
    elif not a.input:
        cli.error("Supply an input path")
    elif a.action == "inspect":
        result = inspect(a.input)
    elif a.action == "plan":
        result = plan(
            json.loads(a.input.read_text(encoding="utf-8-sig")),
            a.input.resolve().parent,
        )
    else:
        if not a.output:
            cli.error("Supply new output directory")
        if a.action == "explore":
            if __package__:
                from .figure_book import explore
            else:
                from figure_book import explore
            config = json.loads(a.input.read_text(encoding="utf-8-sig"))
            result = explore(config, a.input.resolve().parent, a.output)
        else:
            result = run(a.input, a.output)
    print(json.dumps(result, ensure_ascii=False, indent=2))
