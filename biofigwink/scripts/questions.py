"""Resolve ambiguous reader tasks using joint evidence from schema and estimand.

Only positive clauses enter these predicates. Return None for underdetermined
views so normal ranking and eligibility still apply. Do not consult a dataset
identifier or cue from a previous run.
"""

import re


def meaning(k, q, o, d):
    def has(pattern):
        return bool(re.search(pattern, q, re.I))

    def both(a, b):
        return has(a) and has(b)

    mean = has("均值|平均|算术平均|mean|average")
    count = has("数量|多少|几个|数目|计数|counts?|number|how many")
    proportion = has("比例|占|百分|份额|百分之|率|percent|share|fraction|proportion")
    joint = has(
        "联合|双通道|两个通道|二维|一对|双变量|共同|joint|both|bivariat|two.channel"
    )
    interval = has(
        "区间|分箱|分段|分档|各档|几档|[倍等]分|bins?|binned|strata|intervals?|bands?"
    )
    increment = has("增量|相邻|下一|逐次|每一步|successive|stepwise|increment|adjacent")
    delta = has(
        "差距|变化量|改变量|增重|变轻|增幅|之差|相差|减去|差值|相减|增减|偏差|difference|delta|bias|subtract|minus|change"
    )
    if k in ("channel", "cytometry"):
        if (
            (joint or k == "cytometry")
            and has("轮廓|等高|等值|等密|平滑|contour|isoline")
            and not has("边际|边缘|marginal")
        ):
            return "cytometry", "contours"
        if joint:
            if has("边缘|边际|各自|各通道|投影|margin|each|individually"):
                return "cytometry", "margins"
            if has("等高|等密度|轮廓|contour|isodens"):
                return "cytometry", "contours"
            return "cytometry", "bins"
        if has("上限|累计|累积|以下|低于|以内|cumul|below|at most|less than"):
            return "channel", "cumulative"
        if (
            has("单通道|单一|一维|一个通道|第一通道|single|one.channel|univariate")
            and count
        ):
            return "channel", "frequency"
    if k == "parent":
        if has(
            "剩余|门外|未进入|父群.*其余|剩下|未选|内外|outside|remainder|complement|nested"
        ):
            return k, "nested"
        if proportion and not count:
            return k, "fraction"
    if k in ("residue", "backbone", "geometry", "contact"):
        if has("接触|残基对|两两|contact|pairwise"):
            if count or has("度数|degree|coordination number"):
                return "contact", "degree"
            if has("距离矩阵|多远|距.{0,5}分布|distance matrix|separation"):
                return "contact", "matrix"
            if has("阈值|以内|小于|低于|binary|threshold|within|closer"):
                return "contact", "binary"
        if has("末端|首尾|端点|两端|端残基|[NC]端|termin(us|i|al)|endpoints"):
            return "backbone", "ends"
    if k in ("field", "profile", "blot", "pixels", "registration"):
        if k == "blot":
            if has("投影|灰度.*列|逐列|profile|projection") or mean:
                return k, "projection"
            if has(
                "裁剪.*位置|原片|整张|原膜|未裁|原图|uncropped|context|full membrane"
            ):
                return k, "linked"
        if k == "profile":
            if has("行|竖向|自上|纵向|上下|vertical|rows?|top.to.bottom"):
                return k, "vertical"
            if has("四分位|中间一半|quartile|iqr"):
                return k, "envelope"
        if k == "field":
            detail = has("局部|框内|选区|裁剪|裁切|放大|细节|roi|crop|detail|zoom")
            full = has(
                "全景|原图|整幅|全图|整张|整体|原视野|全视野|完整|context|full|whole|overview"
            )
            if detail and (full or has("定位|在哪里|哪一块|where|location")):
                return k, "context"
            if full and not detail:
                return k, "full"
        if k == "registration":
            if has("叠加|合并|复合|merge|overlay|composite"):
                return k, "merge"
            if has("各自|各通道|并排|分开|separate|side.by.side"):
                return k, "separate"
    if k in ("spatial", "coexpression"):
        if delta or has("偏向|平衡|相对更强|balance|relative dominance"):
            return "coexpression", "balance"
        if has("散点|相关|共变|correlat|covary|relationship"):
            return "coexpression", "relationship"
        if has("同时表达|共表达|同时检出|co.?detect|co.?express"):
            return "coexpression", "joint"
        if has("并排|并列|分开|side.by.side|separate"):
            return "spatial", "split"
    if k in ("identity", "composition", "markers", "feature"):
        if has(
            "构成|组成|各群.*占|数量|丰度|composition|abundance|how many|counts? of cells"
        ) and has("累积|累计|合起来|dominance|cumulative"):
            return "composition", "dominance"
        if (
            k == "identity"
            and o.get("focus")
            and has("特定|某一|聚焦|一群|相对其余|突出|高亮|highlight|focus|one class")
        ):
            return k, "focus"
        if has("基因|标志|marker|genes?") and has(
            "标准化.*群|相对表达|特异性|参照|specificity|relative expression|z.score"
        ):
            return "markers", "specificity"
    if k in ("multiplicity", "ma", "volcano", "ranking"):
        if has("影响|相差|对照|区别|比较|对比|difference|compare|versus| vs ") and both(
            "原始|未校正|校正前|raw|unadjusted", "校正后|调整后|corrected|adjusted"
        ):
            return "multiplicity", "adjustment"
        if has("排序|排名|最小|最显著|top[ -]?[0-9]|smallest|strongest") and has(
            "校正|显著性|adj|fdr|p.value"
        ):
            return "ranking", "strongest"
        if both(
            "最大|最高|最强|极端|largest|highest|top",
            "最小|最低|两端|最低|lowest|smallest|bottom|tails",
        ):
            return "ranking", "tails"
        if (
            has("平均表达|丰度|表达水平|abundance|base.?mean|mean expression")
            and interval
        ):
            return "ma", "dispersion" if has(
                "离散|波动|dispersion|variability"
            ) else "bands"
        if (
            has("原始|校正|多重|adjustment|fdr|adjusted")
            and count
            and has("变化|不同|多个|vary|across|sweep|cutoffs|thresholds")
        ):
            return "multiplicity", "discoveries"
    if k in ("pca", "cluster", "similarity", "intersection"):
        if has(
            "集合|达标|阈值|交集|并集|至少|threshold|intersect|overlap|sets?\b"
        ) or both("任意两|两两|任取|both samples", "不低于|以上|高于|同时|both"):
            if has("jaccard|并集.*比|交并比"):
                return "intersection", "jaccard"
            if has("只计|仅一次|唯一|互斥|独有|exclusive|unique|only once"):
                return "intersection", "exclusive"
            if has("共有|任意两|两两|任取|同时|都|inclusive|both|shared"):
                return "intersection", "inclusive"
        if has("主成分|pca|principal component"):
            if has("贡献.*基因|驱动|载荷|loading|driv"):
                return "pca", "loadings"
            if has("解释率|解释.*变异|方差|variance|scree"):
                return "pca", "variance"
            return "pca", "scores"
        if both(
            "水平|量级|原始|高低|magnitude|level|unscaled",
            "表达量|对数|整体|未经标准化|absolute|log|expression",
        ):
            return "cluster", "raw"
        if both(
            "样本|列|samples?|columns?", "聚类|聚到|聚在|聚成|cluster|group together"
        ):
            return "cluster", "columns"
    if k in ("roc", "calibration", "classification", "precision", "forest"):
        measured = has("实际|观察|测得|observed|empirical|actual")
        predicted = has("预测|估计|模型|predicted|prediction|model")
        if has("倍|提升|富集|lift|fold|enrichment") and has(
            "总体|基线|全部|baseline|population|overall|prevalence"
        ):
            return "precision", "lift"
        if (
            measured
            and predicted
            and (mean or has("各组|亚组|分层|分组|subgroup|stratified|group.mean"))
            and not interval
        ):
            return "forest", "residual" if delta else "observed"
        if (
            measured
            and predicted
            and interval
            and has("高出|高估|低于|偏差|相差|bias|discrepancy|gap|error")
        ):
            return "calibration", "error"
        if has("混淆|分类错误|confusion|misclass|false pos|false neg"):
            return "classification", "rates" if proportion else "confusion"
        if has(
            "受试者工作|灵敏度.*特异度|roc|sensitivity|false.positive rate"
        ) and not has("约登|youden|减一|minus one"):
            return "roc", "threshold" if has(
                "随阈值|改变阈值|versus threshold|by threshold"
            ) else "curve"
    if k in ("response", "variability", "cycle", "standard"):
        if k == "cycle":
            if has("采集顺序|时序|采样顺序|先后|history|sequence|acquisition order"):
                return k, "history"
            if has(
                "回扫|升.*降|正向.*反|去程|回程|forward.*reverse|branches|hysteresis at"
            ):
                return k, "branch"
        if k == "standard" and has("残差|偏离|偏高|偏低|拟合.*差|residual|deviat"):
            return k, "residual"
        if k in ("response", "variability") and has(
            "速率|最快|斜率|导数|每秒|derivative|rate of change|slope|fastest"
        ):
            return "response", "slope"
    if k in (
        "change",
        "trajectory",
        "paired",
        "kinetics",
        "dose",
        "availability",
    ) and o.get("id"):
        repeated = not d[o["id"]].is_unique
        if repeated:
            if has(
                "药代|峰浓度|最高.*浓度|暴露量|峰值|药物暴露|auc|peak|maximum concentration|cmax|tmax|exposure"
            ):
                if has("累计|暴露|面积|积分|auc|exposure|integral"):
                    return "kinetics", "exposure"
                return "kinetics", "peak_time" if has(
                    "时间|何时|多久|时刻|time|when|tmax"
                ) else "peak"
            if has(
                "缺测|漏测|缺失|缺访|失访|中断|遗漏|缺口|missing|incomplete|dropout"
            ) and not has(
                "保留.*缺|断开|留空|轨迹|连线|曲线|trajectory|leave gaps|do not connect|break at"
            ):
                return "availability", "retention" if has(
                    "持续|留存|连续|retention|consecutive"
                ) else "coverage" if count or proportion else "observed"
            if k == "dose" and increment and not mean:
                return k, "increment"
            if (
                has("时间|日龄|随访|龄期|历时|time|visit|longitudinal|age")
                and k == "change"
            ):
                if has("相对|基线|第一次|baseline|first"):
                    return "trajectory", "delta"
                return "trajectory", "mean" if mean else "individual"
        elif mean and delta and not has("均值差|mean difference|mean change"):
            return "change", "mean_delta"
    if k in ("violin", "association", "box", "column", "histogram", "ecdf", "grouped"):
        if o.get("x") and both(
            "联合|组合|两者|同时|joint|co.occurr|bivariate",
            "最常见|频率|密集|density|frequency|frequent|densest",
        ):
            return "association", "hex"
        if both("10|十分位|decile", "90|九十|outer") and has(
            "百分位|分位数|percentile|quantile|decile"
        ):
            return "box", "letter"
        if (
            (interval or k == "histogram")
            and proportion
            and not mean
            and k in ("column", "histogram", "ecdf")
        ):
            return "histogram", "probability"
        if proportion and has("上限|不超过|以内|at most|no greater|at or below|up to"):
            return "ecdf", "below"
        if proportion and has("最低|下限|不低于|至少|at least|at or above|no less"):
            return "ecdf", "above"
    return None
