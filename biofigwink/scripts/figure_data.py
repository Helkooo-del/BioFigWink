"""Read-only audit for tidy CSV. Never choose a statistical test or alter inputs."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import numpy as np

MISSING = {"", "na", "n/a", "nan", "null"}


def number(cell):
    if cell.strip().lower() in MISSING:
        return "missing", None
    try:
        value = float(cell)
    except ValueError:
        return "invalid", None
    return ("valid", value) if math.isfinite(value) else ("nonfinite", None)


def describe(v):
    if not v:
        return {"valid": 0}
    a = np.asarray(v, dtype=float)
    lo, q1, med, q3, hi = np.percentile(a, [0, 25, 50, 75, 100])
    iqr = q3 - q1
    positive = a[a > 0]
    return dict(valid=len(v), unique=len(set(v)), zeros=v.count(0),
                negative=int(sum(a < 0)), min=lo, q1=q1, median=med, q3=q3, max=hi,
                quartile_asymmetry=float((q3 + q1 - 2*med)/iqr) if iqr else None,
                outside_iqr_fences=int(sum((a < q1-1.5*iqr) | (a > q3+1.5*iqr))),
                positive_decades=float(np.log10(max(positive))-np.log10(min(positive)))
                if len(positive) else None)


def profile(path, y, group=None, unit=None, x=None, design="unknown"):
    if design not in ("unknown", "independent", "paired", "longitudinal", "calibration"):
        raise ValueError("Unknown design")
    if design == "paired" and not (group and unit):
        raise ValueError("Paired design requires condition and unit ID")
    if design == "longitudinal" and not (x and unit):
        raise ValueError("Longitudinal design requires x and unit ID")
    if design == "calibration" and not x:
        raise ValueError("Calibration requires x")
    cols = [s for s in (y, group, unit, x) if s]
    if len(cols) != len(set(cols)):
        raise ValueError("Use distinct input columns for each role")
    counts, values, units = defaultdict(Counter), defaultdict(list), defaultdict(set)
    keys, coords, xs = Counter(), Counter(), defaultdict(set)
    warnings = []
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        names = reader.fieldnames or []
        if not set(cols) <= set(names) or len(names) != len(set(names)):
            raise ValueError("Missing or duplicate columns")
        rows = 0
        for rows, row in enumerate(reader, 1):
            if None in row or None in row.values():
                raise ValueError("Malformed CSV record %d" % rows)
            g = row[group].strip() if group else "all"
            u = row[unit].strip() if unit else None
            if g.lower() in MISSING or (unit and u.lower() in MISSING):
                raise ValueError("Missing group or unit ID at record %d" % rows)
            state, value = number(row[y])
            xstate, xv = number(row[x]) if x else ("valid", None)
            counts[g]["rows"] += 1
            counts[g]["y_" + state] += 1
            if x:
                counts[g]["x_" + xstate] += 1
            if state != "valid" or xstate != "valid":
                continue
            values[g].append(value)
            if unit:
                units[g].add(u)
                keys[g, u, xv] += 1
            if x:
                xs[g].add(xv)
            coords[g, xv, value] += 1
    if not rows:
        raise ValueError("Empty input")
    groups = {g: dict(counts[g], **describe(values[g]),
                      unique_ids=len(units[g]) if unit else None,
                      distinct_x=len(xs[g]) if x else None) for g in counts}
    if any(len(values[g]) < counts[g]["rows"] for g in counts):
        warnings.append("Missing, invalid or nonfinite coordinates. Reconcile before plotting.")
    if any(not values[g] for g in counts):
        warnings.append("At least one condition has no valid observations.")
    if not unit:
        warnings.append("Independence unknown. Row counts are not biological n.")
    repeats = sum(n-1 for n in keys.values())
    if repeats:
        warnings.append("Repeated unit-condition keys. Review replicate hierarchy.")
    shared = set.intersection(*(units[g] for g in counts)) if unit else set()
    union = set.union(*(units[g] for g in counts)) if unit else set()
    if design == "paired":
        if len(counts) < 2:
            raise ValueError("Need at least two paired conditions")
        if shared != union or x:
            warnings.append("Check incomplete pairs or match by time as well as ID.")
    if design == "independent" and sum(map(len, units.values())) > len(union):
        warnings.append("Unit IDs recur across independent groups. Check ID scope.")
    if x and all(len(xs[g]) < 2 for g in counts):
        warnings.append("No within-group x variation. Do not infer a trend.")
    routes = dict(paired="Identify the reader goal first: absolute levels, signed changes, or links between endpoints. Keep the pair key in source records.",
                  longitudinal="Unit trajectories; compare facets with validated summaries.",
                  calibration="Observed responses plus validated fit; inspect residuals and range.",
                  independent="Show independent observations; consider ECDF for dense overlap.",
                  unknown="Verify design and unit before selecting an inferential display.")
    candidates = [routes[design]]
    repeats_xy = sum(n-1 for n in coords.values())
    if repeats_xy:
        candidates.append("Check overplotting. Show multiplicity with counts or ECDF; preserve ties.")
    if any(g["valid"] and (g["positive_decades"] or 0) >= 3 for g in groups.values()):
        if any(g["valid"] and g["min"] <= 0 for g in groups.values()):
            candidates.append("Wide range with nonpositive values. Keep zero and negative observations visible.")
        else:
            candidates.append("Compare linear and log views if ratios have a physical meaning.")
    if x and len(counts)>1:
        candidates.append("Compare aligned facets if curves or intervals obscure one another.")
    if design == "independent" and unit and not repeats and all(len(units[g])<=10 for g in counts):
        candidates.append("Sparse groups: show each unit; avoid suggesting smooth distributions.")
    if design == "longitudinal" and unit:
        coverage = defaultdict(set)
        for g,u,t in keys:
            coverage[g,u].add(t)
        if any(len(ts)!=len(xs[g]) for (g,u),ts in coverage.items()):
            warnings.append("Unequal sampling times. Verify visit schedules before drawing connected lines.")
    return dict(sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(), rows=rows,
                roles=dict(y=y, group=group, unit=unit, x=x), design=design, groups=groups,
                repeated_keys=repeats if unit else None,
                ids_in_all_conditions=len(shared) if unit else None,
                coincident_coordinates=sum(n-1 for n in coords.values()),
                warnings=warnings, candidates=candidates)


def verify_points(artist, expected_xy, atol=0.0):
    """Compare actual scatter/line coordinates to independent, ordered source pairs."""
    actual = (artist.get_offsets() if hasattr(artist, "get_offsets")
              else artist.get_xydata())
    expected = np.ma.asarray(expected_xy, dtype=float)
    actual = np.ma.asarray(actual, dtype=float)
    if (expected.shape != actual.shape or actual.ndim != 2 or actual.shape[1] != 2
            or not len(actual) or np.ma.is_masked(actual) or np.ma.is_masked(expected)
            or not np.all(np.isfinite(actual)) or not np.all(np.isfinite(expected))
            or not np.allclose(actual, expected, rtol=0, atol=atol)):
        raise ValueError("Plotted coordinates differ from source or contain invalid values")
    return len(actual)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--y", required=True)
    for option in ("group", "unit", "x"):
        parser.add_argument("--" + option)
    parser.add_argument("--design", default="unknown")
    print(json.dumps(profile(**vars(parser.parse_args())), ensure_ascii=False,
                     indent=2, allow_nan=False))
