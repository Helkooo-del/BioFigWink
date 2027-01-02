"""Resolve experimental roles and scoped requests before choosing a renderer."""

import re
import unicodedata
import pandas as pd
import numpy as np


def need(test, message):
    if not test:
        raise ValueError(message)


# Never strip threshold modifiers, negative classes, missingness or baseline values.
EXCLUDE = re.compile(
    r"(?:不要再?|不需要?|不用|无需|(?<![\u3400-\u9fff])别再?|(?<=请)别再?|避免|禁止|不必|不换算|不算(?=百分|比例|平均|中位)|不(?:要)?(?:画|展示|显示|比较|报告|使用|采用|连|合并|标注|计算|看|绘制|汇总))"
    r"|(?:\b(?:without|omit|exclude|do not|don't|no|not|instead of|rather than)\b)",
    re.I,
)
BREAK = re.compile(
    r"([,，。；;!?！？\n]|(?<!\d)\.(?!\d)|但(?:是)?|而要|而是|(?<!或)改(?:为|用|看)|只(?:要|需|画|看|比较|显示)|\b(?:but|instead(?! of)|only)\b)",
    re.I,
)
CONCEPTS = {
    "mean": r"均值|均数|平均|\bmean(s)?\b|average",
    "median": r"中位|median",
    "sd": r"标准差|\bsd\b|standard deviation",
    "sem": r"标准误|\bsem?\b|standard error",
    "range": r"极差|全距|最(?:低|小|轻|短).*最(?:高|大|重|长)|\brange\b|min.?max",
    "quartile": r"四分位|箱线|箱形|[Qq][13]|quartile|box.?plot|iqr",
    "interval": r"置信区间|confidence interval|\bci\b",
    "paired": r"配对|匹配|同一(?:个体|受试|患者|样本)|paired|matched|within.subject",
    "separate": r"各组|分组|每组|分别.*组|按组|by (?:group|treatment|arm)|separate(?:ly)?|per.group|each group|stratified by|stratify by",
    "pooled": r"合并(?:全部|所有|各组|组别|组|处理)?|不分组|总体一条|pooled|pool all|ignore (?:arm|group)",
    "trajectory": r"纵向|随时间|随日龄|轨迹|逐时点|时序|trajectory|time.course|over time|longitudinal",
    "baseline": r"基线|起点|初始|首次|第一次|baseline|first (?:visit|measurement|observation)",
    "count": r"计数|数量|多少个|多少只|绝对数|counts?|how many",
    "share": r"占比|比例|百分|percentage|proportion|fraction|relative abundance",
    "censor": r"删失|censor",
    "risk": r"在险|风险集|at.risk",
    "threshold": r"阈值|至少|不小于|不超过|小于|大于|[<>≤≥]|cutoff|threshold",
    "density": r"分布形态|密度|峰形|density|violin",
    "direction": r"减去|扣除|之差|minus|subtract",
    "dots": r"散点|个体点|原始点|逐个点|individual (?:dots|points)|scatter",
    "bars": r"柱状|柱形|bar ?(?:plot|chart)s?\b",
}


def split(text):
    pos, neg = [], []
    for chunk in BREAK.split(unicodedata.normalize("NFKC", text)):
        found = EXCLUDE.search(chunk)
        if found:
            pos.append(chunk[: found.start()])
            neg.append(chunk[found.start() :].strip())
        else:
            pos.append(chunk)
    return " ".join(x.strip() for x in pos if x.strip()), neg


def concepts(q):
    return {k for k, p in CONCEPTS.items() if re.search(p, q, re.I)}


def resolve(raw, host=None):
    q, blocked = split(raw)
    yes, no = concepts(q), concepts(" ".join(blocked))
    no -= yes
    note = {
        "verbatim": raw,
        "affirmed": q,
        "excluded": blocked,
        "requested": sorted(yes),
        "forbidden": sorted(no),
    }
    if not q.strip(" ,;。?？"):
        raise ValueError("Which comparison should remain after the exclusions?")
    if host is not None:
        h, _ = split(host)
        extra = concepts(h)
        clash = extra & no
        for mutually_exclusive in (
            {"mean", "median"},
            {"sem", "sd", "interval"},
            {"range", "quartile"},
            {"separate", "pooled"},
        ):
            if (yes & mutually_exclusive) and (extra - yes) & mutually_exclusive:
                clash |= (extra - yes) & mutually_exclusive
        note.update(
            paraphrase=host, conflicts=sorted(clash), omissions=sorted(yes - extra)
        )
        # The original is authoritative. A paraphrase cannot introduce quantities or constraints.
        note["resolution"] = (
            "original retained" if clash else "supporting interpretation only"
        )
    return q, note


def read(path, o):
    string_keys = {
        "id",
        "barcode",
        "sample",
        "arm",
        "group",
        *(o.get(x) for x in ("id", "donor", "group", "unit_id")),
    } - {"", None}
    sep = "\t" if path.suffix.lower() == ".tsv" else ","
    cols = list(pd.read_csv(path, sep=sep, nrows=0))
    rename = o.get("fields", {})
    need(
        set(rename.values()) <= set(cols) and len(set(rename.values())) == len(rename),
        "Resolve source columns before rendering",
    )
    dtype = {rename.get(k, k): str for k in string_keys}
    d = pd.read_csv(
        path,
        sep=sep,
        dtype=dtype,
        keep_default_na=False,
        na_values=["", "NaN", "NA", "N/A", "NULL"],
    ).rename(columns={name: key for key, name in rename.items()})
    need(d.columns.is_unique, "Ambiguous field mapping")
    if "subset" in o:
        for col, values in o["subset"].items():
            if not isinstance(values, list):
                values = [values]
            need(
                col in d and all(str(a) in set(d[col].astype(str)) for a in values),
                "Requested level absent",
            )
            d = d.loc[d[col].astype(str).isin(map(str, values))].reset_index(drop=True)
    if o.get("reshape"):
        o = o["reshape"]
    if o.get("paired_levels") and o.get("group"):
        i, g, y = o["id"], o["group"], o["y"]
        levels = list(map(str, o["paired_levels"]))
        need(
            len(set(levels)) == len(levels) == 2
            and set(d[g].astype(str)) == set(levels),
            "Provide two ordered paired conditions",
        )
        need(
            not d.duplicated([i, g]).any() and d[i].notna().all(),
            "Ambiguous within-unit replicates",
        )
        d = (
            d.assign(**{g: d[g].astype(str)})
            .pivot(index=i, columns=g, values=y)[levels]
            .reset_index()
        )
        need(d.notna().all().all(), "Resolve incomplete pairs explicitly")
    return d


def normalize(path, o):
    d = read(path, o)
    if o.get("paired_levels"):
        o["reshape"] = dict(o)
        x, y = map(str, o["paired_levels"])
        o.update(
            x=x, y=y, xlabel=o.get("before_label", x), ylabel=o.get("after_label", y)
        )
        o.pop("group")
        o.pop("paired_levels")
    return d


def order(values, supplied=None):
    levels = list(map(str, pd.unique(values)))
    if supplied is not None:
        seq = list(map(str, supplied))
        need(
            len(seq) == len(levels) and set(seq) == set(levels),
            "Category order must match the displayed groups",
        )
        return seq

    # Identity, and therefore colour, must survive input permutations.
    def natural(name):
        return [
            (0, int(x)) if x.isdigit() else (1, x.casefold())
            for x in re.split(r"(\d+)", name)
        ] + [(2, name)]

    return sorted(levels, key=natural)


def decide(k, q, o, d, note):
    """Apply generic comparisons before linguistic ranking, across all datasets."""

    def has(p):
        return bool(re.search(p, q, re.I))

    if __package__:
        from .questions import meaning
    else:
        from questions import meaning
    directed = meaning(k, q, o, d)
    if directed:
        return directed
    yes = set(note["requested"])
    features = o.get("features")
    if d is None:
        if (
            k in ("cytometry", "channel")
            and has("各自|边缘|边际|marginal")
            and has("两|双|联合|joint|both|each")
        ):
            return "cytometry", "margins"
        if k == "registration" and has("频率|联合|组合|joint|distribution"):
            return k, "joint"
        return k, None
    if features and k in ("composition", "feature", "identity", "markers"):
        if has(
            "标志|标记|marker|检出率|表达.*比例|fraction.*express|express.*fraction"
        ) and not has("投影|embedding|umap"):
            if has("特异|相对表达|相对.*突出|specific|z.score"):
                return "markers", "specificity"
            if "mean" in yes or has("点面积|气泡|dot ?plot"):
                return "markers", "dots"
            return "markers", None
        if has(
            "组成|构成|丰度|所占|多少个|多少细胞|composition|abundance|cell counts?|share|占比|占全部|proportion"
        ):
            return "composition", (
                "dominance"
                if has("累计|累积|合起来|cumulative|dominance")
                else (
                    "counts"
                    if ("count" in yes and not "share" in yes) or has("absolute|绝对")
                    else "share"
                )
            )
        if has("同时检出|共同检出|共表达|共现|co.?express|coincident"):
            return "feature", "coincident"
        if has("检出|阳性|detect|positive") and not has("强度|intensity|level"):
            return "feature", "positive"
    if k in ("ma", "ranking", "multiplicity", "volcano") and has(
        "fold.change|log.?2.?fc|倍数|效应|上调|下调|effect"
    ):
        if (
            has("阈值|至少|绝对值|cut.?off|threshold|[≥≤<>]")
            and "effect" in o
            and not has("排名|最小|排序|top [0-9]")
        ):
            return "volcano", "effect"
    if k in ("classification", "roc", "forest", "precision", "calibration"):
        if has("真实|实际|阳性.*阴性|true|actual|ground.truth") and has(
            "重叠|分布|overlap|distribution"
        ):
            return "classification", "scores"
        if has("灵敏度.*特异度.*减|youden|约登"):
            return "roc", "youden"
        if has("置信区间|confidence interval|wilson"):
            return "forest", "wilson"
    if k in ("survival", "followup"):
        if has("累积危险|累计危险|cumulative hazard|nelson.aa?len"):
            return "survival", "hazard"
        if has("累计.*概率|累积.*概率|failure probability|1 ?- ?survival"):
            return "survival", "loss"
        if "risk" in yes:
            return "survival", "risk"
    if (
        k in ("trajectory", "change", "dose", "availability", "kinetics", "paired")
        and o.get("id")
        and not d[o["id"]].is_unique
    ):
        if (
            "baseline" in yes
            and has("变化|增|减|改变|差|change|delta|relative")
            and k != "dose"
        ):
            return "trajectory", "delta"
        if (
            has("轨迹|随时间|每个时间点|纵向|time.course|trajectory|over time")
            and k != "dose"
        ):
            return "trajectory", "mean" if "mean" in yes else None
        if k == "paired" and not o.get("paired_levels"):
            raise ValueError("Supply ordered paired levels or a visit key")
        if k == "trajectory" and "mean" in yes:
            return k, "mean"
    if (
        k in ("paired", "change")
        and has("差值|增量|变化量|difference|increase|change")
        and has("排序|从小到大|逐对|rank|sort|per pair|每对")
    ):
        return "paired", "difference"
    if k in ("column", "box", "violin", "ecdf", "histogram", "association", "grouped"):
        if (
            o.get("x")
            and "median" in yes
            and has("分箱|分档|几档|各档|区间内|条件中位|binn?|conditional|stratified")
        ):
            return "association", "conditional"
        if (
            o.get("x")
            and o.get("group")
            and has(
                "双因|交互|组合.*(均值|标准差)|两因素|剂量|浓度|每档|各水平|交叉|factorial|interaction|each level|by dose"
            )
            and (yes & {"mean", "sd", "bars"} or k == "grouped")
        ):
            return "grouped", (
                "contrast"
                if has("减去|相减|之差|差值|contrast|minus|subtract")
                else "interaction" if has("交互|趋势|interaction|trend") else "bars"
            )
        if o.get("group") and "median" in yes and "range" in yes:
            return "column", "median_range"
        if (
            o.get("group")
            and "mean" in yes
            and k in ("column", "box", "violin")
            and not yes & {"quartile", "density"}
        ):
            return "column", "mean_sd"
        if (
            o.get("group")
            and has("分段|分箱|binned|histogram|各区间")
            and has("合在一起|合并|总数|pooled|stack")
        ):
            return "histogram", "pooled"
    return k, None


def proportion_hint(q):
    return re.search("百分之|本组.{0,5}占|within.group (?:fraction|percent)", q, re.I)


def guard(k, v, q, d, o, note, facts):
    wanted, ban = set(note["requested"]), set(note["forbidden"])

    def has(p):
        return bool(re.search(p, q, re.I))

    label = f"{k}.{v}"
    encoding = {
        "column.mean_sd": {"dots", "mean", "sd"},
        "column.median_range": {"dots", "median", "range"},
        "box.quartiles": {"median", "quartile"},
        "trajectory.mean": {"mean", "sd"},
        "dose.response": {"mean", "sd"},
        "grouped.bars": {"bars", "mean", "sd"},
        "survival.risk": {"risk"},
        "composition.counts": {"count"},
        "composition.share": {"share"},
    }
    if ban & encoding.get(label, set()):
        raise ValueError("Selected representation conflicts with an explicit exclusion")
    if label in encoding and "sd" in encoding[label]:
        need(
            not wanted & {"sem", "interval"},
            "Requested uncertainty differs from sample SD. Supply the requested estimate and interval.",
        )
        need(
            not {"mean", "median"} <= wanted, "Separate the mean and median comparisons"
        )
    if k in ("column", "box", "violin", "ecdf", "histogram", "grouped"):
        need(
            o.get("group") and o.get("y"),
            "Identify the measured outcome and grouping factor",
        )
    if k in ("feature", "markers", "composition", "identity"):
        need(
            o.get("id") and o.get("group"),
            "Identify the observation key and class labels",
        )
        if k in ("identity", "feature"):
            need(
                o.get("x") and o.get("y"), "Supply both original embedding coordinates"
            )
    if k == "change" and v == "percent":
        need((d[o["x"]] > 0).all(), "Percent change requires a positive baseline")
    if k == "multiplicity":
        need(
            not facts.get("filtered")
            and facts.get("complete_test_set", True) is not False,
            "Supply the complete set of tested hypotheses",
        )
    if k == "variability" and v == "moving":
        need(o.get("window"), "Specify a window in observations")
    if k in ("spatial", "coexpression"):
        need(
            o.get("shape") and o.get("features") and o.get("total"),
            "Coordinates, features and library denominator required",
        )
        need(
            facts.get("registered", True) is not False,
            "Verify image registration and coordinate transform",
        )
        need(
            o.get("transform", "identity") == "identity",
            "Apply and document coordinate transforms before overlay",
        )
        if o.get("landmarks"):
            for mark in o["landmarks"]:
                match = d.loc[
                    d["barcode"].astype(str) == str(mark["barcode"]), [o["x"], o["y"]]
                ]
                need(
                    len(match) == 1
                    and np.allclose(
                        match.to_numpy()[0], mark["pixel"], atol=0.35, rtol=0
                    ),
                    "Spot landmarks disagree with the image frame",
                )
    if k in ("field", "blot", "registration"):
        if has("比例尺|scale bar|micromet"):
            raise ValueError(
                "Use a calibrated microscopy plate with verified pixel size"
            )
        if k == "registration":
            need(
                o.get("second_range") and o.get("xlabel") and o.get("ylabel"),
                "Require both channel labels and fixed display ranges",
            )
            need(
                o["xlabel"] != o["ylabel"], "Two channel names must be distinguishable"
            )
            if o.get("alignment_error_px") is not None:
                need(
                    float(o["alignment_error_px"]) <= 0.5,
                    "Check channel registration before merging",
                )
            if has("共定位|colocali[sz]ation"):
                raise ValueError(
                    "Provide registered channel analysis and the colocalization statistic"
                )
    if k in ("trajectory", "dose", "kinetics", "availability"):
        need(
            o.get("id") and o.get("x") and o.get("y"),
            "Specify subject, visit and measurement",
        )
    if q and k == "histogram" and proportion_hint(q) and v == "count":
        raise ValueError("Group-normalized frequency and raw counts are distinct")
    if k == "trajectory" and v == "delta":
        need(
            not has("百分|%|percent|relative change"),
            "Specify a percentage-change analysis before plotting",
        )
    if k in (
        "trajectory",
        "dose",
        "grouped",
        "column",
        "box",
        "paired",
        "change",
        "violin",
    ):
        need(
            facts.get("independent", True) is not False
            or k in ("paired", "change", "trajectory", "dose"),
            "Identify the independent unit",
        )
        if o.get("unit_id"):
            key = [o["unit_id"]] + (
                [o["x"]] if k in ("trajectory", "dose", "grouped") else []
            )
            need(
                not d.duplicated(key).any(),
                "Resolve technical replicates within the independent unit",
            )
        need(
            not facts.get("technical_replicates") or facts.get("aggregated") is True,
            "Provide one measurement per independent unit and condition",
        )
    if k in ("trajectory", "dose", "availability", "kinetics"):
        if "pooled" in wanted and "separate" in wanted:
            raise ValueError("Resolve pooled versus stratified estimation")
        if "pooled" in wanted:
            if o.get("group"):
                note["pooled_over"] = o.pop("group")
        if "separate" in wanted or "pooled" in ban:
            need(
                o.get("group"),
                "Identify the grouping factor before calculating separate series",
            )
        if o.get("group"):
            need(
                k in ("trajectory", "dose") and v != "matrix",
                "This design requires separate strata. Supply one panel per group.",
            )
            need(
                d.groupby(o["id"])[o["group"]].nunique().max() == 1,
                "Unit changes group. Confirm crossover or nested identifiers.",
            )
        if o.get("visits"):
            levels = np.array(o["visits"], float)
            need(
                np.all(np.diff(levels) > 0) and set(d[o["x"]]) <= set(levels),
                "Incorrect or unordered visit schedule",
            )
    if k in ("identity", "markers", "feature", "composition"):
        if k in ("feature", "markers"):
            need(
                o.get("ylabel")
                and (
                    o.get("layer")
                    or re.search(
                        "UMI|count|CPM|log|normalized|normalised|CP10K",
                        o["ylabel"],
                        re.I,
                    )
                ),
                "Identify the measured expression layer and transform",
            )
            if o.get("layer") in ("counts", "raw", "umi") or re.fullmatch(
                r"(?:raw )?UMI counts?", o["ylabel"], re.I
            ):
                need(
                    (d[o["features"]].to_numpy(float) % 1 == 0).all(),
                    "Fractional values declared as raw molecular counts",
                )
            if o.get("layer") not in (None, "raw", "counts", "umi"):
                need(
                    not re.fullmatch(r"(?:raw )?UMI counts?", o["ylabel"], re.I),
                    "Expression layer conflicts with the raw-count label",
                )
        if (
            k == "composition"
            and has("供体|患者|donor|patient")
            and has("分别|每|各|per|each|by")
        ):
            need(
                o.get("donor") and o["donor"] in d and d[o["donor"]].notna().all(),
                "Identify donor for the within-donor denominator",
            )
    if k == "volcano" and v == "effect":
        for name, token in (
            []
            if not q
            else [
                ("alpha", r"(?:padj|adjusted\s*p|fdr|校正后\s*p值?)"),
                ("effect", r"(?:绝对值|\|log2fc\|)"),
            ]
        ):
            op = re.search(
                token + r"\s*(<=|>=|≤|≥|>|<|不超过|低于|小于|至少|大于|超过)", q, re.I
            )
            if op:
                inclusive = op[1] in ("<=", ">=", "≤", "≥", "不超过", "至少")
                need(
                    o.get(name + "_inclusive", inclusive) == inclusive,
                    "Threshold boundary contradicts the original request",
                )
                o[name + "_inclusive"] = inclusive
        need(
            0 < o.get("alpha", 0) < 1 and o.get("effect", 0) > 0,
            "Supply adjusted P and absolute effect bounds",
        )
        for role, pattern in (
            []
            if not q
            else [
                (
                    "alpha",
                    r"(?:padj|adjusted\s*p|fdr|校正后\s*p值?)\s*(?:不超过|小于|低于|<=|≤|<)\s*([0-9]*\.?[0-9]+)",
                ),
                (
                    "effect",
                    r"(?:绝对值|\|log2fc\|)\s*(?:≥|>=|>|超过|大于|至少为?)\s*(\d+\.?\d*)",
                ),
            ]
        ):
            hit = re.search(pattern, q, re.I)
            if hit:
                need(
                    np.isclose(float(hit[1]), o[role]),
                    "Original threshold differs from supplied analysis settings",
                )
    if k in ("cytometry", "channel") and has(
        r"画门|设门|门内|门控|gating|draw (?:a )?gate"
    ):
        raise ValueError(
            "Use original gate definitions and transforms in the cytometry replay workflow"
        )
    if k == "blot" and has(
        "定量|显著|处理效应|fold.change|normaliz|quantif|treatment effect"
    ):
        raise ValueError(
            "Use matched blot workflow with lane map, loading control and measured intensities"
        )
    if k == "classification" and v != "scores":
        need("cutoff" in o, "Specify a decision threshold")
    if k in ("roc", "precision", "classification", "calibration", "forest"):
        need(
            o.get("positive", 1) in (0, 1)
            and o.get("direction", "higher") in ("higher", "lower"),
            "Specify positive class and score direction",
        )
        need(
            label == "roc.curve"
            or (o.get("positive", 1) == 1 and o.get("direction", "higher") == "higher"),
            "This analysis assumes higher scores predict class 1",
        )
    if k == "survival" and has("竞争风险|competing risk"):
        raise ValueError("Use a competing-risk analysis and event definitions")
    if k == "association" and o.get("group") and "separate" in wanted:
        need(
            v in ("scatter", "rank"),
            "Require one conditional or density panel per group",
        )
    if k in ("trajectory", "dose", "availability", "kinetics") and not o.get("id"):
        raise ValueError("Specify an experimental unit")
    if k == "grouped" and v == "contrast":
        if not o.get("order") and not o.get("contrast"):
            labels = list(map(str, d[o["group"]].unique()))
            if len(labels) == 2:
                for num, ref in (labels, labels[::-1]):
                    if re.search(
                        r"(?<!\w)"
                        + re.escape(num)
                        + r"\s*(?:minus|−|-|减去)\s*"
                        + re.escape(ref)
                        + r"(?!\w)",
                        q,
                        re.I,
                    ):
                        o["contrast"] = [num, ref]
        need(o.get("order") or o.get("contrast"), "Provide explicit subtraction order")
        if o.get("contrast"):
            need(
                isinstance(o["contrast"], list) and len(o["contrast"]) == 2,
                "Supply numerator and reference labels",
            )
            o["order"] = list(reversed(o["contrast"]))
    if (
        d is not None
        and k
        in (
            "column",
            "grouped",
            "box",
            "violin",
            "trajectory",
            "dose",
            "ecdf",
            "histogram",
            "feature",
            "identity",
            "composition",
            "markers",
            "association",
            "survival",
            "followup",
        )
        and o.get("group")
    ):
        o["order"] = order(d[o["group"]], o.get("order"))
    note["unit"] = (
        o.get("unit_id")
        or o.get("id")
        or facts.get("experimental_unit")
        or "row (independence not inferred)"
    )
    note["grouping"] = o.get("group")
    note["denominator"] = (
        o.get("donor")
        or o.get("total")
        or ("detected among all cells in class" if k == "markers" else "observed units")
    )
    note["endpoint"] = o.get("subset", {})
    note["direction"] = o.get("contrast") or (
        [o["y"], o["x"]] if k in ("change", "paired") else None
    )
    note["source_roles"] = {
        key: {"value": val, "origin": "resolved mapping"}
        for key, val in o.items()
        if key not in ("rgb", "features", "visits")
    }
    return note
