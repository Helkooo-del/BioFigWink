"""Plan v3 experimental figures by comparison and audit the drawn encodings."""

import numpy as np
from matplotlib import colors as mc
from PIL import Image

if __package__:
    from . import evidence, intent, panels, visual_plan
else:
    import evidence
    import intent
    import panels
    import visual_plan
need = intent.need

QUESTIONS = {
    "independent": {"variation": ["spread"]},
    "summary": {"estimates": ["summary"]},
    "paired": {"change": ["paired"]},
    "longitudinal": {
        "trend": ["course"],
        "endpoint": ["endpoint"],
        "coverage": ["grid"],
        "growth": ["course", "endpoint"],
        "trajectory_and_coverage": ["course", "endpoint", "grid"],
    },
    "dose": {"response": ["response"]},
    "microscopy": {"localization": ["profiles"], "intensity_profile": ["profiles"]},
    "immunoblot": {"bands": ["lanes"]},
    "cytometry": {"frequency": ["frequency"]},
}
RAMP = ["#FCF4DE", "#FAC568", "#F17C50", "#BE2C5A", "#601A54", "#26173D"]


def plan(spec, root):
    kind, q = spec.get("design"), spec.get("question")
    goals = QUESTIONS.get(kind, {}).get(q)
    need(
        spec.get("version") == 3 and goals,
        "Unsupported experimental question or evidence. Do not infer gates, replicate counts or densitometry",
    )
    need(
        not set(spec)
        & {"goal", "panels", "height_mm", "new_row", "weight", "profile", "features"},
        "Use a comparison instead of manual layout",
    )
    spec = dict(spec)
    jobs = []
    for goal in goals:
        j = {"goal": goal}
        if goal == "endpoint":
            need(
                spec.get("endpoint_label") and "at" in spec,
                "Identify the endpoint and its time unit",
            )
            j.update(xlabel="", ylabel=spec["endpoint_label"])
        if goal == "grid":
            j["new_row"] = True
        if goal == "profiles":
            j["profile"] = q == "intensity_profile"
            labels = [ch["label"] for ch in spec["channels"]]
            need(len(set(labels)) == len(labels), "Duplicate channel labels")
            for ch in spec["channels"]:
                name = ch["label"].casefold()
                if "color" not in ch:
                    if name == "dapi":
                        ch = dict(ch, color="#386FFF", line="#215BEC")
                    elif len(labels) == 2 and any(
                        x.casefold() == "dapi" for x in labels
                    ):
                        ch = dict(ch, color="#00EF7A", line="#00834B")
                    else:
                        raise ValueError(
                            "Confirm display colours for unrecognised channels"
                        )
                spec["channels"] = [
                    ch if u["label"] == ch["label"] else u for u in spec["channels"]
                ]
            need(
                len({mc.to_hex(u["color"]) for u in spec["channels"]}) == len(labels),
                "Channels need distinct colours",
            )
            planes = [p for row in spec["fields"] for p in row["planes"]]
            need(
                len({spec["files"][p] for p in planes}) == len(planes),
                "Raw fields reused. Verify conditions and planes",
            )
            need(
                not any("ng/ml" in row["condition"].lower() for row in spec["fields"])
                or "dose" in spec.get("compare", []),
                "Move fixed concentration to caption",
            )
        jobs.append(j)
    default = (
        178
        if len(goals) > 1
        else 153
        if kind == "microscopy"
        else 80
        if kind == "immunoblot"
        else 89
    )
    if kind == "microscopy":
        m = len(spec["channels"])
        default = min(
            178,
            int(
                22
                + 47 * jobs[0]["profile"]
                + 1.2 * m
                + (m + 1) * spec["roi"][2] * 25.4 / 300
            ),
        )
    spec.setdefault("width_mm", default)
    width, items = intent.plan(dict(spec, version=2, panels=jobs), root)
    for j, d, order, ref in items:
        j["version"] = 3
        g = j["goal"]
        if g == "course":
            times = np.unique(d["time"])
            if (
                len(times) <= 15
                and np.diff(times).min() * min(width, 85) / np.ptp(times) > 5.5
            ):
                j["xticks"] = times.tolist()
            elif len(times) > 8:
                stride = int(np.ceil((len(times) - 1) / 6))
                ticks = times[::stride].tolist()
                if times[-1] - ticks[-1] < np.ptp(times) * 0.085:
                    ticks.pop()
                j["xticks"] = [*ticks, float(times[-1])]
        if g in ("course", "response", "grid"):
            need(
                "mean" in j["caption"].lower() or "均值" in j["caption"] or g == "grid",
                "Define means in caption",
            )
        if g == "grid":
            j["_ramp"] = RAMP
            need(
                "missing" in j["caption"].lower()
                or "缺" in j["caption"]
                or "no recorded" in j["caption"].lower(),
                "Describe missing values",
            )
        if g == "summary":
            need(
                j["statistic"].casefold() in j["caption"].casefold(),
                "Define statistic in caption",
            )
        if g == "paired":
            need(len(set(d["id"])) >= 2, "At least two pairs for a change comparison")
        n = len(order)
        if g in ("profiles", "lanes"):
            ref["encoding"] = "channel" if g == "profiles" else "native grey"
            continue
        labels = panels.names(j, order)
        need(
            set(j.get("labels", {})) <= set(order) and len(set(labels)) == n,
            "Verify labels",
        )
        facts = {
            "groups": n,
            "width_mm": width,
            "terms": j.get("terms", []),
            "pitch_mm": width / max(1, len(d.get("value", []))),
            "parent_counts": g == "frequency",
        }
        art = evidence.art_direction(*ref["task"].split("."), facts)
        palette = art["adapted_colours"][:n]
        if n == 1:
            palette = ["#31333A"]
        if n > len(palette):
            points = np.arange(n)
            palette = list(
                visual_plan.categorical(
                    {"x": points, "y": points, "group": np.array(order)}, order
                ).values()
            )
        if spec.get("palette"):
            need(
                set(spec["palette"]) == set(order), "Project key must cover all groups"
            )
        ref.update(
            palette=palette,
            conditions=facts,
            encoding="group strip and continuous values"
            if g == "grid"
            else art["mode"],
        )
    # One experimental entity has one key throughout the comparison.
    if len(items) > 1:
        for j, d, o, r in items[1:]:
            need(o == items[0][2], "Conflicting group order")
            r["palette"] = items[0][3]["palette"].copy()
    return width, items


def audit(root, j, d, order, axes, colors):
    """Read measured marks independently of labels and output statistics."""
    a = axes[0]
    g = j["goal"]

    def same(x, y):
        need(
            np.shape(x) == np.shape(y) and np.allclose(x, y, equal_nan=True),
            "Drawn values disagree with measured data for " + g,
        )

    def ink(artist, c):
        same(mc.to_rgba(artist.get_color()), mc.to_rgba(c))

    result = {"verified": g}
    if g in (
        "course",
        "response",
        "endpoint",
        "paired",
        "spread",
        "summary",
        "frequency",
    ):
        need(a.get_ylabel() == j["ylabel"], "Wrong outcome label")
    if g in ("course", "response", "endpoint", "spread", "grid", "summary"):
        group = d.get("group", np.repeat("all", len(d["value"])))
        y = d["value"]
    if g in ("course", "response"):
        x = d["time" if g == "course" else "dose"]
        t = np.unique(x)
        for k, line in enumerate(a.lines):
            idx = k // (1 + int(np.sum(np.diff(t) > j.get("max_gap", np.inf))))
            mask = group == order[idx]
            ink(line, colors[idx])
            same(
                line.get_ydata(),
                [
                    y[mask & (x == v)].mean() if (mask & (x == v)).any() else np.nan
                    for v in line.get_xdata()
                ],
            )
        need(
            sum(len(l.get_xdata()) for l in a.lines) == len(t) * len(order),
            "Dropped time or dose level",
        )
        if len(order) > 1:
            need(
                [x.get_text() for x in a.legend_.texts] == panels.names(j, order),
                "Curve key changed",
            )
        result["points"] = len(t)
    elif g in ("spread", "endpoint"):
        marks = [m for m in a.collections if hasattr(m, "get_sizes")]
        need(len(marks) == len(order), "Missing point series")
        for m, k, c in zip(marks, order, colors):
            same(m.get_offsets()[:, 1], y[group == k])
            same(m.get_facecolors()[0], mc.to_rgba(c))
            need(
                not len(m.get_edgecolors()) or np.max(m.get_linewidths()) == 0,
                "Outlined data",
            )
        result["units"] = len(y)
    elif g == "paired":
        ids = sorted(set(d["id"]))
        need(len(a.lines) == len(ids), "Dropped pair")
        for k, l in zip(ids, a.lines):
            same(
                l.get_ydata(),
                [d["value"][(d["id"] == k) & (d["condition"] == q)][0] for q in order],
            )
        result["pairs"] = len(ids)
    elif g == "grid":
        z = np.ma.asarray(a.collections[0].get_array())
        ids = [
            q
            for k in order
            for q in sorted(set(d["id"][group == k]), key=lambda x: (len(x), x))
        ]
        t = np.unique(d["time"])
        true = np.full((len(t), len(ids)), np.nan)
        for k, v, x in zip(d["id"], y, d["time"]):
            true[np.searchsorted(t, x), ids.index(k)] = v
        same(z.filled(np.nan).reshape(true.shape), true)
        same(a.collections[0].cmap.get_bad(), mc.to_rgba("#D6D9DF"))
        result.update(missing=int(np.isnan(true).sum()), ramp=j["_ramp"])
    elif g in ("frequency", "summary"):
        values = (
            100 * d["count"] / d["parent"]
            if g == "frequency"
            else [y[group == k][0] for k in order]
        )
        same([p.get_height() for p in a.patches], values)
        result["bars"] = len(values)
    elif g == "lanes":
        l, t, r, b = j["crop"]
        with Image.open(root / j["files"][j["image"]]) as im:
            same(a.images[0].get_array(), np.asarray(im)[t:b, l:r])
        need(all(s.get_visible() for s in a.spines.values()), "Lost blot frame")
        same(a.get_xticks(), [u["x"] - l for u in j["lanes"]])
        result.update(continuous_crop=True)
    elif g == "profiles":
        n = len(j["channels"])
        for i, row in enumerate(j["fields"]):
            x, y, w, h = row.get("roi", j["roi"])
            offset = i * (n + 1 + int(j["profile"]))
            merged = np.zeros((h, w, 3))
            for k, (key, c) in enumerate(zip(row["planes"], j["channels"])):
                with Image.open(root / j["files"][key]) as im:
                    raw = np.asarray(im, dtype=float)[y : y + h, x : x + w]
                lo, hi = c["range"]
                rgb = np.clip((raw - lo) / (hi - lo), 0, 1)[:, :, None] * mc.to_rgb(
                    c["color"]
                )
                same(axes[offset + k].images[0].get_array(), rgb)
                merged += rgb
                if j["profile"]:
                    same(axes[offset + n + 1].lines[k].get_ydata(), raw.mean(0))
            same(axes[offset + n].images[0].get_array(), np.clip(merged, 0, 1))
        result["fields"] = len(j["fields"])
    return result
