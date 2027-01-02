"""Keep an agent's scientific paraphrase separate from inferred and measured facts."""

import re


def question(request):
    raw = request["prompt"].strip()
    text = request.get("comparison", raw)
    if not isinstance(text, str) or not raw or len(text.strip()) < 3:
        raise ValueError("Supply a study question")
    if "comparison" in request and (
        len(text) > 500
        or re.search(
            r"[\{\}\[\]\n]|(?:view|family|backend|图型|图形类型)\s*[:=]|^[A-Za-z0-9_]+$",
            text,
            re.I,
        )
    ):
        raise ValueError("Use a short scientific statement, never a routing directive")
    if __package__:
        from .study_contract import resolve
    else:
        from study_contract import resolve
    return resolve(raw, request.get("comparison"))[0]


def contract(request, q, d, o, files, k, candidates):
    roles = {}
    for role in (
        "id",
        "group",
        "x",
        "y",
        "unit",
        "total",
        "cutoff",
        "alpha",
        "maxgap",
        "window",
        "features",
        "box",
        "range",
        "child",
    ):
        if role not in o:
            continue
        value = o[role]
        entry = dict(
            value=value,
            origin="provided" if role in request.get("data", {}) else "inferred",
        )
        if d is not None and isinstance(value, str) and value in d:
            col = d[value]
            entry.update(
                unique=int(col.nunique()),
                missing=int(col.isna().sum()),
                dtype=str(col.dtype),
            )
        roles[role] = entry
    obs = {}
    if d is not None:
        obs = dict(rows=len(d), missing=int(d.isna().sum().sum()))
        if "id" in roles:
            ids = d[o["id"]].value_counts()
            obs.update(distinct_units=len(ids), repeated_units=int((ids > 1).sum()))
        if "group" in roles:
            obs["rows_per_group"] = [
                (str(a), int(b))
                for a, b in d[o["group"]].value_counts(sort=False).items()
            ]
        if k in ("paired", "change"):
            obs["direction"] = [o["x"], o["y"]]
        if k in ("availability", "trajectory", "dose") and "id" in roles:
            obs["absent_id_level_cells"] = int(
                d[o["id"]].nunique() * d[o["x"]].nunique()
                - len(d.drop_duplicates([o["id"], o["x"]]))
            )
    kind = (
        "structure"
        if "pdb" in files
        else (
            "registered measurements"
            if "image" in files and d is not None
            else (
                "image"
                if "image" in files
                else (
                    "events"
                    if "events" in files
                    else (
                        "analysis output"
                        if k
                        in (
                            "ma",
                            "multiplicity",
                            "volcano",
                            "ranking",
                            "identity",
                            "feature",
                            "markers",
                            "composition",
                        )
                        else "observations"
                    )
                )
            )
        )
    )
    return dict(
        material=kind,
        claim=q,
        interpretation="assistant" if "analysis" in request else "legacy",
        roles=roles,
        measured=obs,
        scope="descriptive only; IDs do not establish independent replication",
        purpose=candidates[0]["meaning"],
        alternatives=[
            dict(
                purpose=x["meaning"],
                reason=(
                    "ineligible on supplied material"
                    if not x["eligible"]
                    else "lower evidence for requested comparison"
                ),
                score=x["score"],
            )
            for x in candidates[1:]
        ],
    )
