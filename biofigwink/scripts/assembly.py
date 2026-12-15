"""Physical layout, repeatable rendering and source-locked figure revision."""

import hashlib, json, math
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import to_hex

if __package__:
    from .feature_check import audit_features
    from . import intent, panels, publication, visual_qc
else:
    from feature_check import audit_features
    import intent, panels, publication, visual_qc
need = intent.need


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def dump(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False), "utf8")


def local(root, path):
    f = (root / path).resolve(strict=True)
    need(
        not Path(path).is_absolute() and f.is_relative_to(root) and f.is_file(),
        "Require project relative files",
    )
    return f


def layout(width, items, space=0):
    # Wrap according to the minimum area needed by the data and the key.
    rows = []
    for i, (j, d, order, ref) in enumerate(items):
        goal = j["goal"]
        n = len(order)
        minimum = {
            "profiles": 86 + int(j.get("profile", False)) * 47,
            "expression": 49,
            "grid": 68,
            "markers": 74,
            "lanes": 64,
        }.get(goal, 56)
        if goal in ("endpoint", "spread", "summary"):
            minimum = max(minimum, min(146, 25 + n * 11))
        weight = j.get(
            "weight",
            {"course": 1.18, "response": 1.18, "expression": 1.15}.get(goal, 1),
        )
        need(0 < weight <= 6, "Check panel weight")
        need(width >= minimum, "Increase physical width or split panel " + str(i + 1))
        last = rows[-1] if rows else []
        options = last + [(i, weight, minimum)]
        total = sum(o[1] for o in options)
        if (
            not last
            or j.get("new_row")
            or any(
                (width - 3 * (len(options) - 1)) * r / total < m for _, r, m in options
            )
        ):
            rows.append([(i, weight, minimum)])
        else:
            rows[-1] = options
    rects = []
    y = 0
    for row in rows:
        x = 0
        h = 0
        w0 = width - 3 * (len(row) - 1)
        for i, weight, _ in row:
            j, d, order, ref = items[i]
            goal = j["goal"]
            w = w0 * weight / sum(q[1] for q in row)
            default = min(89, max(55, w * 0.73))
            if goal == "profiles":
                roi = j["roi"]
                default = 10 + len(j["fields"]) * (
                    (
                        w
                        - 22
                        - 47 * int(j.get("profile", False))
                        - len(j["channels"]) * 1.2
                    )
                    / (1 + len(j["channels"]))
                    * roi[3]
                    / roi[2]
                    + 1.2
                )
            if goal == "lanes":
                l, t, r, b = j["crop"]
                default = 23 + (w - 17) * (b - t) / (r - l)
            if goal == "grid":
                default = max(55, len(set(d["time"])) * 3.8 + 17)
            if goal == "markers":
                default = max(55, 23 + len(order) * 3.5)
            if goal == "identity":
                default = max(default, 70)
            h = max(h, float(j.get("height_mm", default)) + space)
            rects.append([x, y, w, None])
            x += w + 3
        for rec in rects[-len(row) :]:
            rec[3] = h
        y += h + 4
    need(20 <= y - 4 <= 400, "Check total height; split very tall figures")
    return y - 4, rects


def palette(j, order, ref, registry):
    if j["goal"] in ("profiles", "lanes"):
        return []
    namespace = j.get("key", j.get("roles", {}).get("group", j["design"]))
    override = j.get("palette", {})
    pool = ref["palette"][:]
    if len(pool) < len(order):
        pool = [
            "#D84A49",
            "#E79A13",
            "#159177",
            "#5164BD",
            "#BE4A96",
            "#68A923",
            "#8051A6",
            "#288CB9",
        ]
    out = []
    for i, q in enumerate(order):
        tag = (namespace, q)
        color = override.get(q, registry.get(tag, pool[i] if i < len(pool) else None))
        need(color is not None, "Provide a verified key for large categorical palettes")
        c = to_hex(color)
        need(
            c != "#ffffff" and registry.setdefault(tag, c) == c,
            "Invisible or inconsistent group colors",
        )
        out.append(c)
    need(len(set(out)) == len(out), "Group colors collide")
    return out


def render_once(root, spec, w, items, space):
    height, boxes = layout(w, items, space)
    fig = plt.figure(figsize=(w / 25.4, height / 25.4), dpi=144)
    registry = {}
    meta = []
    design = []
    identity = {}
    pending = []
    for i, ((j, d, order, ref), rect) in enumerate(zip(items, boxes)):
        b = panels.Box(fig, *rect)
        if len(items) > 1:
            b.text(0.35, 2.1, chr(97 + i), ha="left", fontsize=9, weight="bold")
        goal = j["goal"]
        colors = palette(j, order, ref, registry)
        drawer = {
            "frequency": panels.frequency,
            "profiles": panels.profiles,
            "lanes": panels.lanes,
            "identity": panels.embedding,
            "expression": panels.embedding,
            "markers": panels.embedding,
        }.get(goal, panels.quantitative)
        if goal == "markers" and j.get("table") in identity:
            reference_panel = next(
                x
                for x, _, _, _ in items
                if x["goal"] == "identity" and x["table"] == j["table"]
            )
            need(
                all(
                    reference_panel["roles"][name] == j["roles"][name]
                    for name in ("id", "group")
                ),
                "Markers and identity must use the same IDs and annotations",
            )
        if goal == "expression":
            other = [
                p
                for p, _, _, _ in items
                if p["goal"] == "identity" and p["table"] == j["table"]
            ]
            need(
                len(other) == 1 and other[0]["roles"] == j["roles"],
                "Match a unique identity view, source and column roles",
            )
        if space and goal in ("spread", "endpoint"):
            j = dict(j, diameter=min(3, j.get("diameter", 3.6)))
        start_axis = len(fig.axes)
        stats = drawer(b, j, d, order, colors, root)
        if spec.get("version") == 3:
            if __package__:
                from . import experiments
            else:
                import experiments
            observed = experiments.audit(
                root, j, d, order, fig.axes[start_axis:], colors
            )

        if goal in ("endpoint", "spread"):
            need(
                "SD" in j["caption"] or "标准差" in j["caption"],
                "Define sample SD in caption",
            )
        if goal == "endpoint":
            need(str(j["at"]) in j["caption"], "Identify endpoint time in caption")
        tag = j.get("table")
        if "_identity" in stats:
            identity[tag] = stats.pop("_identity")
        if "_features" in stats:
            pending.append((stats, stats.pop("_features"), j, d))
        meta.append(stats)
        design.append(
            dict(
                goal=goal,
                reference=ref,
                colors=dict(zip(order, colors)),
                box_mm=rect,
                confidence="source checks plus visual review required",
                engine="Matplotlib",
            )
        )
        if spec.get("version") == 3:
            design[-1]["observed"] = observed
    for stats, features, j, d in pending:
        tag = j["table"]
        need(tag in identity, "Include identity from same table as expression maps")
        stats["audit"] = audit_features(
            d["id"],
            np.stack([d["x"], d["y"]], axis=1),
            identity[tag],
            features,
            unit=j["unit"],
            limits=j["limits"],
        )
    # Categorical labels must stay stable across panels.
    keys = {}
    for j, d, order, ref in items:
        if j["goal"] in ("profiles", "lanes"):
            continue
        for g, t in zip(order, panels.names(j, order)):
            need(
                keys.setdefault((j.get("key", j["design"]), g), t) == t,
                "Inconsistent displayed group name",
            )
    return fig, height, meta, design


def proof_key(stage, items, design):
    """Make an independent locator when hues alone may be ambiguous."""
    for i, ((j, d, order, _), report) in enumerate(zip(items, design)):
        if j["goal"] != "identity" or not report.get("color_advisories"):
            continue
        cols = min(4, len(order))
        rows = math.ceil(len(order) / cols)
        fig = plt.figure(
            figsize=(cols * 1.7, rows * 1.55), dpi=144, layout="constrained"
        )
        axes = fig.subplots(rows, cols, squeeze=False).ravel()
        for ax in axes:
            ax.axis("off")
        for ax, label, g in zip(axes, panels.names(j, order), order):
            selected = d["group"] == g
            ax.set_title(label, fontsize=8)
            ax.set_aspect("equal")
            ax.scatter(d["x"], d["y"], s=0.27, c="#DFE2E7", lw=0, rasterized=True)
            ax.scatter(
                d["x"][selected],
                d["y"][selected],
                s=0.6,
                c="#171923",
                lw=0,
                rasterized=True,
            )
        if j.get("version") == 3:
            if __package__:
                from .atlas_views import direction
            else:
                from atlas_views import direction
            # Extend lower margin and keep all panels intact.
            fig.get_layout_engine().set(
                rect=(
                    0,
                    16 / (fig.get_figheight() * 25.4),
                    1,
                    1 - 16 / (fig.get_figheight() * 25.4),
                )
            )
            direction(
                panels.Box(fig, 0, 0, 16, fig.get_figheight() * 25.4), j["projection"]
            )
        name = f"locator-{i + 1}.png"
        fig.savefig(stage / name, dpi=360)
        plt.close(fig)
        report["locator"] = {
            "file": name,
            "sha256": digest(stage / name),
            "meaning": "Black highlights one class against the same full embedding.",
        }


def build(config, dest):
    config = Path(config).resolve(strict=True)
    dest = Path(dest).resolve()
    spec = json.loads(config.read_text("utf-8-sig"))
    root = config.parent
    files = spec["files"]
    need(files and not dest.exists(), "Use a fresh output folder and nonempty sources")
    paths = [local(root, f) for f in files.values()]
    hashes = {p: digest(p) for p in paths}
    if spec.get("version") == 3:
        if __package__:
            from . import atlas_views, visual_plan
        else:
            import atlas_views, visual_plan
        if spec.get("design") == "embedding":
            w, items = visual_plan.plan(spec, root)
            draw = atlas_views.render
        elif spec.get("design") == "graphical_abstract":
            if __package__:
                from . import paper_overview as overview
            else:
                import paper_overview as overview
            w, items = overview.plan(spec, root)
            draw = overview.render
        elif spec.get("design") == "visual_summary":
            if __package__:
                from . import abstract_view as ga
            else:
                import abstract_view as ga
            w, items = ga.plan(spec, root)
            draw = ga.render
        else:
            if __package__:
                from . import experiments
            else:
                import experiments
            w, items = experiments.plan(spec, root)
            draw = render_once
    else:
        w, items = intent.plan(spec, root)
        draw = render_once
    dest.parent.mkdir(exist_ok=True, parents=True)
    initial = set(plt.get_fignums())
    with TemporaryDirectory(dir=dest.parent) as tmp, mpl.rc_context():
        stage = Path(tmp) / "result"
        stage.mkdir()
        publication.apply_style(chinese=bool(spec.get("chinese")))
        mpl.rcParams.update(
            {
                "svg.hashsalt": "biofigwink2",
                "axes.labelpad": 2,
                "xtick.major.pad": 2,
                "ytick.major.pad": 2,
                "scatter.edgecolors": "none",
            }
        )
        attempts = []
        try:
            for extra in [0, 9]:
                try:
                    fig, height, meta, design = draw(root, spec, w, items, extra)
                    qc = publication.export_figure(
                        fig,
                        stage / "figure",
                        (w, height),
                        sources=[config] + paths,
                        review={"min_pt": 6, "min_dpi": 300},
                    )
                except ValueError as err:
                    if extra or "Widen the panel" not in str(err):
                        raise
                    attempts.append(["marker_density"])
                    continue
                except RuntimeError:
                    report = stage / "figure.qc.json"
                    if extra or not report.exists():
                        raise
                    failures = [
                        x["name"]
                        for x in json.loads(report.read_bytes())["checks"]
                        if not x["passed"]
                    ]
                    if failures != ["visible_text_inside_canvas"]:
                        raise
                    attempts.append(failures)
                    continue
                flags = qc["screening"]["flags"]
                issues = sorted(set(x["code"] for x in flags))
                attempts.append(issues)
                if extra or not set(issues) & {"outside", "text_collision"}:
                    break
                plt.close(fig)
            need(
                not set(issues) & {"text_collision", "outside", "data_overlap"},
                "Labels overlap. Reflow the panel or shorten confirmed labels.",
            )
            need(
                all(digest(p) == v for p, v in hashes.items()),
                "Input changed during render",
            )
            for r in qc["sources"]:
                r["path"] = str(Path(r["path"]).relative_to(root))
            if spec["version"] == 3:
                for t in qc.get("text_fonts", []):
                    if "font_path" in t:
                        t["font_path"] = Path(t["font_path"]).name
                for export in qc["files"].values():
                    export["path"] = Path(export["path"]).name
            dump(stage / "figure.qc.json", qc)
            for rec in design:
                if rec["colors"]:
                    rec["color_advisories"] = visual_qc.palette_check(rec["colors"])
            proof_key(stage, items, design)
            report = dict(
                version=spec["version"],
                kind="composite",
                inputs={k: digest(p) for k, p in zip(files.values(), paths)},
                metrics=dict(panels=meta),
                design=dict(panels=design),
                attempts=attempts,
                flags=flags,
                size_mm=[w, height],
                structure=qc["structural_status"],
                outputs={k: v["sha256"] for k, v in qc["files"].items()},
                visual_review="pending",
                scientific_review="pending",
            )
            if spec["version"] == 3 and "origin" in spec:
                if __package__:
                    from . import origin_bridge
                else:
                    import origin_bridge
                report["origin"] = origin_bridge.from_series(
                    stage, items, meta, design, spec["origin"], report["inputs"]
                )
            if spec.get("design") == "graphical_abstract":
                proof = stage / "thumbnail.png"
                fig.savefig(proof, dpi=360 / fig.get_figwidth(), facecolor="white")
                report["thumbnail"] = {"file": proof.name, "sha256": digest(proof)}
            dump(stage / "result.json", report)
            (stage / "caption.txt").write_text(
                spec["caption"] + "\n\n" + spec["source"] + "\n", "utf8"
            )
            stage.rename(dest)
            return report
        finally:
            for n in set(plt.get_fignums()) - initial:
                plt.close(n)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    print(json.dumps(intent.inspect_csv(parser.parse_args().file), indent=2))
