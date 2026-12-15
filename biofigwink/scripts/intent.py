"""Translate confirmed roles + a reader goal into a concrete multi-panel plan."""

import csv
from pathlib import Path
import numpy as np

if __package__:
    from . import evidence, workflow
else:
    import evidence, workflow

# Each item is an evidence requirement, not a file-name heuristic.
ROUTES = {
    "summary": ("independent.spread", {"group", "value"}),
    "course": ("trace.course", {"id", "time", "value"}),
    "endpoint": ("independent.spread", {"id", "time", "value", "group"}),
    "spread": ("independent.spread", {"id", "value", "group"}),
    "response": ("dose.response", {"id", "dose", "value"}),
    "paired": ("paired.levels_and_change", {"id", "condition", "value"}),
    "profiles": ("field.localization", set()),
    "lanes": ("blot.abundance", set()),
    "identity": ("embedding.identity", {"id", "group", "x", "y"}),
    "expression": ("embedding.identity", {"id", "group", "x", "y"}),
    "markers": ("markers.expression", {"id", "group"}),
    "frequency": ("flow.frequency", {"sample", "parent", "count"}),
    "grid": ("trace.course", {"id", "time", "value", "group"}),
}
ALIASES = {
    "id": ["id", "subject", "animal", "barcode", "cell_id", "unit_id"],
    "time": ["time", "day", "hour"],
    "value": ["value", "response", "weight", "reading"],
    "group": ["group", "arm", "diet", "celltype", "cell_type"],
    "dose": ["dose", "concentration"],
    "condition": ["condition", "visit"],
    "x": ["x", "umap_1"],
    "y": ["y", "umap_2"],
}


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def inspect_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f)
        head = next(rows, [])
        need(
            head and len(set(head)) == len(head) and all(x.strip() for x in head),
            "Require unique named columns",
        )
        n = 0
        miss = [0] * len(head)
        for row in rows:
            need(len(row) == len(head), "Inconsistent row width")
            n += 1
            for i, x in enumerate(row):
                miss[i] += x.strip().lower() in ("", "na", "nan", "null")
    need(n, "No observations")
    return dict(
        rows=n,
        columns=head,
        missing=dict(zip(head, miss)),
        candidates={
            k: [x for x in head if x.lower() in opts] for k, opts in ALIASES.items()
        },
        next_step="Verify roles, biological units and pairing from the experiment. Do not infer design from headers.",
    )


def route(j):
    roles = set(j.get("roles", {}))
    design = j.get("design")
    goal = j.get("goal", "auto")
    need(
        not (
            roles
            & {"time", "condition", "dose"}
            - set(
                {"longitudinal": "time", "paired": "condition", "dose": "dose"}.get(
                    design, ""
                ).split()
            )
        ),
        "Design does not explain all assigned axes",
    )
    if goal == "auto":
        choices = {
            "summary": "summary",
            "independent": "spread",
            "paired": "paired",
            "longitudinal": "course",
            "dose": "response",
            "microscopy": "profiles",
            "immunoblot": "lanes",
            "cytometry": "frequency",
            "embedding": "identity",
        }
        need(design in choices, "Confirm experimental design and reader question")
        goal = choices[design]
    need(goal in ROUTES, "Unsupported question")
    key, required = ROUTES[goal]
    need(
        required <= roles,
        "Confirm required column meanings: " + str(sorted(required - roles)),
    )
    allowed = {
        "summary": ["summary"],
        "independent": ["spread"],
        "longitudinal": ["course", "endpoint", "grid"],
        "paired": ["paired"],
        "dose": ["response"],
        "microscopy": ["profiles"],
        "immunoblot": ["lanes"],
        "embedding": ["identity", "expression", "markers"],
        "cytometry": ["frequency"],
    }
    need(goal in allowed.get(design, []), "Goal conflicts with experimental design")
    if goal == "summary":
        need(
            j.get("statistic") and j.get("unit") and j.get("ylabel"),
            "Label the supplied statistic and unit",
        )
        need(("low" in roles) == ("high" in roles), "Supply both interval bounds")
        if "low" in roles:
            need(j.get("interval"), "Name the supplied interval")
    if goal == "endpoint":
        need("at" in j, "Specify the time defining the endpoint")
    if goal in ("course", "response", "grid"):
        need(j.get("xlabel"), "Name and units of the numeric axis required")
    if goal == "course":
        need(j.get("max_gap", 0) > 0, "Confirm maximum connecting interval")
    if goal == "response":
        need(
            j.get("sampling") in ("repeated", "independent"),
            "Confirm whether dose levels share units",
        )
    if goal in ["expression", "markers"]:
        need(
            j.get("features") and j.get("unit"),
            "Specify features and expression layer/units",
        )
    if goal == "expression":
        limits = j.get("limits", [])
        need(
            len(limits) == 2 and np.isfinite(limits).all() and limits[1] > limits[0],
            "Confirm shared scale bounds",
        )
    if goal == "markers":
        need("detected_above" in j, "Confirm detection threshold in this layer")
    if goal == "profiles":
        need(
            len(j.get("roi", [])) == 4
            and all(type(i) == int for i in j["roi"])
            and min(j["roi"][2:]) > 0,
            "Specify common pixel window",
        )
        need(j.get("channels") and j.get("fields"), "Need named channels and fields")
    if goal == "frequency":
        need(j.get("ylabel"), "Identify numerator, parent and percentage")
    if goal == "profiles":
        need(j.get("registered") is True, "Verify channel registration first")
    if goal in ["course", "response", "spread", "endpoint", "paired"]:
        need(j.get("ylabel") and j.get("unit"), "Specify measurement and unit")
    return goal, key


def reference(key, count, terms=()):
    design, goal = key.split(".")
    contract = evidence.contract(design, goal)
    # Validation of the source is done by the selected renderer, never by retrieval.
    art = evidence.art_direction(design, goal, dict(groups=count, terms=terms))
    records = evidence.read("readings")
    refs = [x for x in contract["examples"] if not records[x["id"]]["review_flags"]]
    if terms:
        for hit in art["comparisons"]:
            if hit["doi"] not in [x["doi"] for x in refs]:
                refs.append(
                    {k: hit[k] for k in ("id", "doi", "url", "style") if k in hit}
                )
    return dict(
        task=key,
        requires=contract["requires"],
        avoid=contract["avoid"],
        check=contract["verify"],
        references=refs,
        palette=art["adapted_colours"] if refs else [],
        mode=art["mode"],
        guidance=art["en"],
        software=workflow.workflow(design)["candidates"],
    )


def read(j, root):
    roles = j["roles"]
    features = j.get("features", [])
    need(not set(features) & set(roles), "Feature name would replace a data role")
    cols = list(roles.values()) + features
    need(len(cols) == len(set(cols)), "Duplicated feature or column role")
    with (root / j["files"][j["table"]]).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        head = next(reader, [])
        need(
            len(head) == len(set(head)) and set(cols) <= set(head),
            "Missing or duplicate input columns",
        )
        idx = [head.index(x) for x in cols]
        values = []
        for row in reader:
            need(len(row) == len(head), "Malformed row")
            values.append([row[i].strip() for i in idx])
    need(len(values) > 0, "No measured rows")
    out = {}
    for k, col in zip(list(roles) + features, zip(*values)):
        if (
            k in ("low", "high", "value", "x", "y", "dose", "time", "parent", "count")
            or k in features
        ):
            arr = np.asarray(col, dtype=float)
            need(
                np.isfinite(arr).all(),
                "Non-finite value in " + k + "; resolve explicitly before plotting",
            )
        else:
            need(
                all(v.lower() not in ("", "na", "null", "nan") for v in col),
                "Missing identifiers or group labels",
            )
            arr = np.array(col)
        out[k] = arr
    return out


def categories(j, d):
    key = "condition" if j["goal"] == "paired" else "group"
    if key not in d:
        return ["all"]
    labels = set(d[key])
    order = j.get("order", sorted(labels))
    need(
        set(order) == labels and len(order) == len(labels),
        "Incorrect group order or missing category",
    )
    return order


def check_units(d, goal, j):
    ids = d["id"]
    group = d.get("group", np.repeat("all", len(ids)))
    axis = {
        "course": "time",
        "grid": "time",
        "endpoint": "time",
        "response": "dose",
        "paired": "condition",
    }.get(goal)
    if axis:
        need(
            len(set(zip(ids, d[axis]))) == len(ids),
            "Repeated unit at one level. Resolve technical repeats.",
        )
    if (
        goal in ("spread", "identity", "markers", "expression")
        or j.get("sampling") == "independent"
    ):
        need(len(set(ids)) == len(ids), "Expected one row per unique unit")
    if goal == "paired":
        need(
            len(j.get("order", [])) == 2 and len(ids) == 2 * len(set(ids)),
            "Two ordered complete observations per pair required",
        )
    if goal in ("course", "grid", "endpoint", "response"):
        need(
            len(set(zip(ids, group))) == len(set(ids)),
            "Unit changes group. Confirm crossover design or globally unique IDs.",
        )
    if goal == "endpoint":
        keep = d["time"] == j["at"]
        need(
            keep.any() and set(group[keep]) == set(group),
            "No endpoint for at least one group",
        )
        return {k: a[keep] for k, a in d.items()}
    return d


def plan(spec, root):
    need(
        spec.get("version") == 2
        and spec.get("source", "").strip()
        and spec.get("caption", "").strip(),
        "Require v2 inputs, caption and source",
    )
    width = float(spec.get("width_mm", 178))
    need(70 <= width <= 240, "Check final width")
    panels = []
    tables = {}
    requested = spec.get("panels")
    if requested is None:
        requested = [{}]
        if (
            spec.get("design") == "longitudinal"
            and spec.get("goal", "auto") == "auto"
            and "at" in spec
        ):
            need(spec.get("endpoint_label"), "Name the chosen endpoint")
            requested = [
                dict(goal="course"),
                dict(goal="endpoint", xlabel=spec["endpoint_label"]),
            ]
        if (
            spec.get("design") == "embedding"
            and spec.get("goal", "auto") == "auto"
            and spec.get("features")
        ):
            requested = [dict(goal="identity", features=[]), dict(goal="expression")]
            if "detected_above" in spec:
                requested.append(dict(goal="markers", new_row=True))
    for p in requested:
        j = {**spec, **p}
        need(
            not ({"files", "source", "version", "panels", "width_mm"} & p.keys()),
            "Keep files and canvas in project",
        )
        goal, key = route(j)
        j["goal"] = goal
        if goal in ("profiles", "lanes"):
            d = {}
        elif not j.get("table") or j["table"] not in j["files"]:
            raise ValueError("Choose a declared input table")
        else:
            tag = (j["table"], tuple(j["roles"].items()), tuple(j.get("features", [])))
            if tag not in tables:
                tables[tag] = read(j, root)
            d = tables[tag]
        if "id" in d:
            d = check_units(d, goal, j)
            order_idx = np.argsort(d["id"], kind="stable")
            d = {k: a[order_idx] for k, a in d.items()}
        if goal == "paired":
            need(
                "group" not in j["roles"],
                "Split paired data by verified study arm first",
            )
        if goal == "summary":
            need(
                len(set(d["group"])) == len(d["group"]),
                "Summary must have exactly one estimate per group",
            )
        if goal in ("course", "grid"):
            need(
                len(set(d["id"])) < len(d["id"]),
                "Longitudinal data require repeated unit IDs; confirm design",
            )
        if goal == "response" and j["sampling"] == "repeated":
            need(len(set(d["id"])) < len(d["id"]), "No repeated dose IDs")
        order = categories(j, d)
        ref = reference(key, len(order), j.get("terms", []))
        panels.append((j, d, order, ref))
    need(0 < len(panels) <= 26, "Need 1 to 26 panels")
    return width, panels
