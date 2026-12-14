"""Compare editable SVG labels with source tables. Local, read-only, advisory.

Only field roles and counts are reported. Matches are not proof of redundancy.
"""

import argparse
import csv
import json
import math
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

IDS = {
    "barcode",
    "id",
    "mouse",
    "sample",
    "donor",
    "patient",
    "subject",
    "replicate",
    "well",
    "lane",
    "plot",
    "animal",
    "pair",
    "participant",
}
GROUPS = {
    "group",
    "arm",
    "condition",
    "genotype",
    "treatment",
    "strain",
    "variety",
    "cohort",
}
CENTER = {
    "estimate",
    "mean",
    "median",
    "surv",
    "survival",
    "proportion",
    "rate",
    "effect",
}
LOWER = {"lower", "lcl", "cilow", "lowerci", "low", "cilower"}
UPPER = {"upper", "ucl", "cihigh", "upperci", "high", "ciupper"}
UNITS = ("pg/ml", "ng/ml", "mg/ml", "μg/ml", "ng/l", "mg/l", "μg/l", "μm", "nm", "mm")
SKIP = {
    "defs",
    "clipPath",
    "mask",
    "metadata",
    "title",
    "desc",
    "script",
    "style",
    "symbol",
}


def norm(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def field(s):
    return re.sub(r"[\s_\-/().]", "", norm(s))


def labels_in(svg):
    # Omit known axes, hidden groups and non-rendering definitions. Do not execute SVG.
    root = ET.parse(svg).getroot()
    if root.tag.split("}")[-1] != "svg":
        raise ValueError("Expected SVG")
    labels = []
    stack = [root]
    editable = False
    while stack:
        node = stack.pop()
        tag = node.tag.split("}")[-1]
        style = node.get("style", "").replace(" ", "").lower()
        if (
            tag in SKIP
            or node.get("display") == "none"
            or node.get("visibility") == "hidden"
            or "display:none" in style
            or "visibility:hidden" in style
        ):
            continue
        if tag == "text":
            text = norm("".join(node.itertext()))
            if text:
                labels.append(text)
                editable = True
        elif re.match(r"^(?:matplotlib\.axis_|[xy]tick_)", node.get("id", "")):
            continue
        else:
            stack.extend(node)
    return set(labels), editable


def parse_number(s):
    try:
        v = float(s)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def interval_match(numbers, triple):
    for scale in (1, 100) if all(0 <= v <= 1 for v in triple) else (1,):
        for precision in (1, 2, 3, 4):
            values = {f"{scale * v:.{precision}f}" for v in triple}
            if len(values) == 3 and values <= numbers:
                return True
    return False


def change_columns(keys):
    """Only use unambiguous, wide before/after data. Never join separate rows."""
    before = [i for i, k in enumerate(keys) if k in {"baseline", "before", "pre"}]
    after = [
        i
        for i, k in enumerate(keys)
        if k in {"after", "post", "followup", "oneyear", "year1", "endpoint"}
    ]
    if len(before) == len(after) == 1:
        return before[0], after[0]
    return None


def check_table(path, labels):
    """Read relevant columns only. Never infer identities or exposure groups."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        headings = next(reader, [])
        keys = [field(v) for v in headings]
        if not keys or len(keys) != len(set(keys)):
            raise ValueError("Invalid header")
        ids = {
            i: set()
            for i, k in enumerate(keys)
            if k in IDS or (k.endswith("id") and k[:-2] in IDS)
        }
        group_columns = [i for i, k in enumerate(keys) if k in GROUPS]
        by_id = {i: {} for i in ids}
        units = {}
        for i, header in enumerate(headings):
            h = norm(header)
            for unit in UNITS:
                if re.search(r"(?:^|[\s_(])" + unit.replace("/", "[/_]") + r"\)?$", h):
                    units[i] = unit
                    break
        levels = {i: set() for i in units}
        idx = [
            [i for i, k in enumerate(keys) if k in group]
            for group in (CENTER, LOWER, UPPER)
        ]
        intervals = all(len(part) == 1 for part in idx)
        pair = change_columns(keys)
        if not ids and not units and not intervals and not pair:
            return [], False
        signed = {
            round(v, 8)
            for s in labels
            if s.startswith(("+", "-", "−"))
            and (v := parse_number(s.replace("−", "-"))) is not None
        }
        # Numeric matching is advisory. Require a common display scale for all hits.
        changes = {scale: set() for scale in (1, 100)}
        check_changes = pair and len(signed) >= 3
        hits = set()
        numbers = set(
            re.findall(
                r"(?<![\w.+-])[-+]?\d+\.\d+(?![\w.])",
                "\n".join(labels).replace("−", "-").replace("–", " "),
            )
        )
        if not intervals or len(numbers) < 3:
            intervals = False
        for row in reader:
            if not row:
                continue
            if len(row) != len(keys):
                raise ValueError("Invalid row width")
            if check_changes:
                start, end = (parse_number(row[i]) for i in pair)
                if start is not None and end is not None:
                    for scale, found in changes.items():
                        value = round((end - start) * scale, 8)
                        if value in signed:
                            found.add(value)
            for i, matches in ids.items():
                v = norm(row[i])
                if v and v in labels:
                    matches.add(v)
                    group = tuple(norm(row[j]) for j in group_columns)
                    if group and all(x not in ("", "na", "null", "nan") for x in group):
                        by_id[i].setdefault(v, set()).add(group)
            for i, values in levels.items():
                if len(values) > 2:
                    continue
                val = parse_number(row[i])
                if val is None or val < 0:
                    values.add(None)
                else:
                    values.add(val)
            if intervals:
                vals = tuple(parse_number(row[part[0]]) for part in idx)
                if (
                    None not in vals
                    and vals[1] <= vals[0] <= vals[2]
                    and interval_match(numbers, vals)
                ):
                    hits.add(vals)
    results = []
    n_changes = max(map(len, changes.values()))
    if n_changes >= 3:
        results.append({"rule": "printed_changes", "distinct": n_changes})
    for i, matches in ids.items():
        role = keys[i]
        has_header = any(field(s) in {role, role + "id"} for s in labels)
        if len(matches) >= 3 and (
            has_header or any(not s.isdecimal() for s in matches)
        ):
            # A second ID column alone does not prove these labels are dispensable.
            # Repeated measures may also require tracing one subject across groups.
            groups = by_id[i]
            separate = len(groups) == len(matches) and all(
                len(g) == 1 for g in groups.values()
            )
            count = len(set().union(*groups.values()))
            review = separate and 1 < count < len(matches)
            results.append(
                {
                    "rule": "source_ids" if review else "check_identity_link",
                    "column": i + 1,
                    "distinct": len(matches),
                }
            )
    for i, values in levels.items():
        if None in values or len(values - {0}) != 1:
            continue
        unit = units[i]
        # A bare length or time unit is ambiguous. Require a concentration field for molarity.
        if "/" not in unit and not any(
            t in keys[i] for t in ("dose", "conc", "treatment")
        ):
            continue
        target = next(iter(values - {0}))
        rx = re.compile(
            r"(?<![\w.+−-])(\d+(?:\.\d+)?)\s*" + re.escape(unit) + r"(?!\w)"
        )
        inline = any(float(m[1]) == target for s in labels for m in rx.finditer(s))
        shared = any("(" + unit + ")" in s or s == unit for s in labels) and any(
            parse_number(s) == target for s in labels
        )
        if inline or shared:
            results.append({"rule": "single_dose", "column": i + 1})
    if len(hits) >= 2:
        results.append({"rule": "printed_intervals", "distinct": len(hits)})
    return results, True


def audit(svg, tables):
    labels, editable = labels_in(Path(svg))
    report = {
        "state": "no_labels" if not editable else "no_supported_columns",
        "tables_checked": 0,
        "findings": [],
        "identity_links": [],
        "unreadable": [],
    }
    if not editable:
        return report
    for index, table in enumerate(tables, 1):
        try:
            findings, checked = check_table(Path(table), labels)
        except (OSError, UnicodeError, csv.Error, ValueError):
            report["unreadable"].append(index)
            continue
        if checked:
            report["tables_checked"] += 1
            for item in findings:
                key = (
                    "identity_links"
                    if item["rule"] == "check_identity_link"
                    else "findings"
                )
                report[key].append({"table": index, **item})
    if report["tables_checked"]:
        report["state"] = (
            "review"
            if report["findings"]
            else ("check_identity" if report["identity_links"] else "no_matches")
        )
    if report["unreadable"]:
        report["state"] = "incomplete"
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", type=Path)
    parser.add_argument("tables", nargs="+", type=Path)
    args = parser.parse_args(argv)
    try:
        result = audit(args.svg, args.tables)
    except (OSError, ET.ParseError, ValueError):
        print("Cannot read SVG. Inspect the rendered figure.", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    if result["state"] in ("incomplete", "no_labels", "no_supported_columns"):
        return 2
    return int(bool(result["findings"] or result["identity_links"]))


if __name__ == "__main__":
    sys.exit(main())
