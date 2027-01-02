"""Validate operations, not language. The assistant owns the scientific interpretation."""

from math import isfinite

if __package__:
    from .library_views import catalog
else:
    from library_views import catalog


class Clarify(ValueError):
    def __init__(self, role, message):
        self.role = role
        self.question = message
        super().__init__(f"[{role}] {message}")


def need(ok, role, message):
    if not ok:
        raise Clarify(role, message)


def resolve(request):
    a = request.get("analysis")
    need(
        isinstance(a, dict),
        "analysis",
        "Read the question and attach an operation and purpose, or ask for the missing evidence.",
    )
    allowed = {
        "operation",
        "purpose",
        "clarify",
        "requires",
        "constraints",
        "exclude",
        "bounds",
        "direction",
        "denominator",
    }
    need(set(a) <= allowed, "analysis", "Unknown analysis field.")
    if "clarify" in a:
        question = a["clarify"]
        need(
            isinstance(question, str) and question.strip(),
            "clarify",
            "Describe the missing evidence.",
        )
        raise Clarify("clarify", question)
    operation, purpose = a.get("operation"), a.get("purpose")
    need(
        isinstance(purpose, str) and purpose.strip(),
        "purpose",
        "Record the scientific comparison.",
    )
    need(
        isinstance(operation, str),
        "operation",
        "Select an operation that answers the comparison.",
    )
    k, _, v = operation.partition(".")
    c = catalog().get(k, {}).get("views", {})
    need(
        v in c,
        "operation",
        "Unsupported operation. Use a verified specialist or custom workflow.",
    )
    for key in ("requires", "constraints", "exclude"):
        val = a.get(key, [])
        need(
            isinstance(val, list) and all(isinstance(z, str) and z for z in val),
            key,
            "Expected a list of roles or statistic names.",
        )
    need(
        not set(a.get("constraints", [])) & set(a.get("exclude", [])),
        "constraints",
        "Resolve incompatible requirements.",
    )
    note = dict(
        verbatim=request["prompt"],
        interpretation="assistant",
        analysis=a,
        requested=a.get("constraints", []),
        forbidden=a.get("exclude", []),
    )
    return (
        k,
        v,
        note,
        [
            dict(
                view=v,
                meaning=c[v],
                eligible=True,
                score=None,
                match=None,
                reason="assistant-selected scientific comparison",
            )
        ],
    )


def check(k, v, a, files, d, o, facts):
    required = {"table"}
    if k in {"residue", "backbone", "geometry", "contact"}:
        required = {"pdb"}
    elif k in {"channel", "cytometry"}:
        required = {"events"}
    elif k in {"blot", "profile", "field", "pixels"}:
        required = {"image"}
    elif k == "registration":
        required = {"image", "other"}
    elif k in {"spatial", "coexpression"}:
        required = {"image", "table"}
    need(
        set(files) == required,
        "inputs",
        "Confirm the role of every file. Required inputs: "
        + ", ".join(sorted(required)),
    )
    roles = set(a.get("requires", []))
    if k in {"paired", "change", "trajectory", "dose", "kinetics", "availability"}:
        roles.update(("id", "x", "y"))
    if k in {"column", "box", "ecdf", "histogram", "violin", "grouped"}:
        roles.update(("group", "y"))
    if k in {"grouped", "association", "response", "variability", "cycle", "standard"}:
        roles.update(("x", "y"))
    if k in {"identity", "composition", "feature", "markers"}:
        roles.update(("group", "id"))
    if k in {"identity", "feature", "spatial", "coexpression"}:
        roles.update(("x", "y"))
    if k in {"feature", "markers", "spatial", "coexpression"}:
        roles.add("features")
    if k in {"spatial", "coexpression"}:
        roles.update(("total", "shape"))
    if "pdb" in files:
        roles.update(("chain", "radius", "site", "residue"))
    if "image" in files and d is None:
        roles.add("range")
    if k == "intersection":
        roles.add("threshold")
        need(
            len(d.columns) == 4,
            "sets",
            "This renderer compares exactly three mapped sample sets.",
        )
    if k == "registration":
        need(
            o.get("registered") is True,
            "registration",
            "Verify the common field and registration.",
        )
    for role in sorted(roles):
        val = o.get(role, facts.get(role))
        need(
            val is not None and val != "" and val is not False,
            role,
            "Provide the evidence for " + role,
        )
        if (
            role in ("id", "x", "y", "group", "total", "donor", "unit_id")
            and d is not None
        ):
            need(
                isinstance(val, str) and val in d,
                role,
                "Identify the column for " + role,
            )
    if "features" in roles:
        z = o["features"]
        need(
            isinstance(z, list) and z and len(z) == len(set(z)) and set(z) <= set(d),
            "features",
            "Identify each measured feature exactly once.",
        )
        if k == "feature" or k == "coexpression":
            n = 2 if k == "coexpression" or v in {"paired_maps", "coincident"} else 1
            need(
                len(z) == n,
                "features",
                f"Map exactly {n} measured features for this operation.",
            )
    columns = set()
    if k in {"survival", "followup"}:
        columns = {"arm", "days", "event"}
    if k in {"classification", "calibration", "forest", "precision", "roc"}:
        columns = {"y", "score"}
        if k == "forest":
            columns.add("group")
    if k == "parent":
        columns = {"parent", "count"}
    if k in {"ranking", "multiplicity", "ma", "volcano"}:
        columns = {"pvalue", "padj", "log2FoldChange"}
        if k == "ma":
            columns.add("baseMean")
    if columns:
        absent = columns - set(d)
        need(
            not absent,
            "columns",
            "Supply the corresponding source columns: " + ", ".join(sorted(absent)),
        )
    if "direction" in a:
        need(
            k in {"change", "paired"} and a["direction"] == [o["y"], o["x"]],
            "direction",
            "Check the order of subtraction against the two mapped measurements.",
        )
    if "denominator" in a:
        expected = (
            o.get("total") or o.get("donor") or ("parent" if k == "parent" else None)
        )
        need(
            expected and expected == a["denominator"],
            "denominator",
            "Check the mapped denominator.",
        )
    if v == "focus":
        need(o.get("focus"), "focus", "Identify the focal class.")
    if v == "hex":
        need(len(d) >= 80, "density", "Too few units for density bins.")
    if k == "association":
        need(
            not o.get("group")
            or (v in ("scatter", "rank") and "separate" in a.get("constraints", []))
            or "pooled" in a.get("constraints", []),
            "group",
            "Use a grouped display to keep the strata visible.",
        )
    limits = a.get("bounds", {})
    need(isinstance(limits, dict), "bounds", "Supply the approved numeric bounds.")
    for role, bound in limits.items():
        need(
            role in {"effect", "alpha", "cutoff", "threshold", "radius"}
            and isinstance(bound, list)
            and len(bound) == 2,
            "bounds",
            "Each bound must give the comparison operator and value.",
        )
        op, num = bound
        need(
            op in {"<", ">", "<=", ">="}
            and type(num) in (int, float)
            and isfinite(num)
            and o.get(role) == num,
            role,
            "Check threshold value.",
        )
        operators = {
            "alpha": {"<", "<="},
            "effect": {">", ">="},
            "cutoff": {">="},
            "radius": {"<"},
            "threshold": {">="},
        }
        need(
            op in operators[role],
            role,
            "Requested boundary is unsupported by this operation.",
        )
        if role in ("alpha", "effect"):
            name = role + "_inclusive"
            inc = op.endswith("=")
            need(o.get(name, inc) == inc, role, "Check boundary inclusion.")
            o[name] = inc
