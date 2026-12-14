"""Place confirmed experimental conditions on a panel or in its caption.

Use one record per distinct condition in display order. Never deduce control
identity, equivalence of doses, or matched samples from raw strings.
"""


def condition_labels(groups, *, compare=()):
    """Each dict has a verified name and optional display-ready dose and time."""
    fields = ("dose", "time")
    if not isinstance(groups, (list, tuple)) or not groups:
        raise ValueError("Provide one record per distinct condition")
    if not isinstance(compare, (list, tuple)) or not set(compare) <= set(fields):
        raise ValueError("Use dose or time as the comparison")
    clean = []
    for row in groups:
        if (
            not isinstance(row, dict)
            or "name" not in row
            or set(row) - {"name", *fields}
        ):
            raise ValueError("Supply name and optional dose and time only")
        if any(not isinstance(x, str) or not x.strip() for x in row.values()):
            raise ValueError("Use nonempty labels with verified units")
        clean.append({k: v.strip() for k, v in row.items()})
    # A comparison remains visible even if conditions have different names.
    for field in compare:
        if any(field not in r for r in clean):
            raise ValueError(f"Missing {field} for an explicit comparison")
    labels = []
    details = []
    for row in clean:
        name = row["name"]
        peers = [r for r in clean if r["name"].casefold() == name.casefold()]
        visible = []
        deferred = {}
        for field in fields:
            values = {r.get(field) for r in peers}
            if len(values) > 1 and None in values:
                raise ValueError(f"Incomplete {field} for repeated condition")
            if field in compare or len(values) > 1:
                visible.append(row[field])
            elif field in row:
                deferred[field] = row[field]
        labels.append(" ".join([name, *visible]))
        details.append(deferred)
    if len({s.casefold() for s in labels}) != len(labels):
        raise ValueError("Ambiguous conditions. Supply distinct verified labels")
    return {"labels": labels, "caption_details": details}
