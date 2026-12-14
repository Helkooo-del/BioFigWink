"""Evidence selection, source checks and final-view checks for internal use."""
from functools import lru_cache
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "references"


@lru_cache(maxsize=6)
def read(name):
    return json.loads((BASE / (name + ".json")).read_bytes())


def retrieve(*, doi=None, terms=(), shape=None, design=None, limit=5):
    """Find inspected regions, never infer a paper's analysis from a matching word."""
    db = read("regions")
    if not isinstance(limit, int) or not 1 <= limit <= 1100:
        raise ValueError("Limit out of range")
    if not doi and not terms and not shape and not design:
        raise ValueError("Specify DOI, search terms or a visual form")
    if isinstance(terms, str):
        terms = terms.split()
    found = []
    panels = read("readings")
    for row in db["records"]:
        if doi and row["doi"].casefold() != doi.strip().casefold():
            continue
        detail = panels[row["id"]]
        template = db["forms"][detail["form_code"]]
        if shape and shape not in (detail["form_code"], template["form"]):
            continue
        if design and design not in row["candidate_designs"] and design not in template["leads"]:
            continue
        content = " ".join(row["terms"] + sum(row["cues"].values(), []) +
                           [template["form"], row.get("additional", {}).get("observation", "")])
        observed = " ".join([detail[k] for k in ("question","style","report","unit","transfer","avoid")]
                            + detail["visual_terms"] + [detail.get("other_panel",{}).get("style","")]).casefold()
        score = sum(4 if term.casefold() in observed else int(term.casefold() in content.casefold())
                    for term in terms)
        if terms and not score:
            continue
        if design and row["window_scope"] == "candidate":
            score += .5
        if detail["review_flags"] and not doi:
            score -= 20
        found.append((score, {**row, **template, **detail,
            "url": "https://pmc.ncbi.nlm.nih.gov/articles/" + row["accession"] + "/#" + row["anchor"]}))
    return [x for _, x in sorted(found, key=lambda pair: -pair[0])[:limit]]


def contract(design, goal):
    return read("contracts")[design + "." + goal]


def match_panels(*, task, terms, shape=None, limit=3):
    """Select contextual comparisons from the full library. Return no weak substitutes."""
    if not terms:
        return []
    design, goal = task.split(".")
    anchors = {s["id"] for s in contract(design, goal)["examples"]}
    matches = retrieve(terms=terms, shape=shape, limit=1100)
    eligible = [r for r in matches if not r["review_flags"] and
                (r["id"] in anchors or design in r["leads"])]
    eligible.sort(key=lambda r: r["id"] not in anchors)
    chosen, seen, reused = [], set(), set()
    for row in eligible:
        if len(chosen) >= limit:
            break
        if row["doi"] in seen or reused.intersection(row["cohort_cues"]):
            continue
        seen.add(row["doi"])
        reused.update(row["cohort_cues"])
        chosen.append(row)
    return chosen


def art_direction(design, goal, facts=None):
    """Adapt the role of colour to the task. Never assign JPEG samples to groups."""
    facts = facts or {}
    rule = read("styles")[design + "." + goal]
    sources = contract(design, goal)["examples"]
    mode, colours = rule["mode"], rule["adapted"][:]
    checks = [rule["check"]]
    width = facts.get("width_mm")
    count = facts.get("groups")
    if width is not None and not (0 < width < 10000):
        raise ValueError("Expected a positive physical width")
    if count is not None and (type(count) is not int or count < 1):
        raise ValueError("Expected a positive group count")
    layout = "trial_narrow_and_wide" if width is None else (
        "stack_aligned" if width < 120 else "side_by_side_if_legible")
    if facts.get("pitch_mm", 1) < .6:
        layout = "split_or_summarize"
    if design == "flow" and facts.get("parent_counts") and not facts.get("membership_verified"):
        mode, colours = "mono", ["#242424"]
        checks.append("frequency_only")
    if design == "spatial":
        if facts.get("joint_enrichment"):
            mode, colours = "overlap", ["#793A6C", "#41919F", "#D39B31"]
            checks += ["four_states", "missing_separate"]
        elif facts.get("abundance"):
            mode, colours = "sequential", ["#F4F1E7","#D3B05A","#B05046","#502776"]
            checks.append("scale_units")
        elif facts.get("classes"):
            mode, colours = "categorical", read("styles")["embedding.identity"]["adapted"][:]
    if design == "correlation" and facts.get("saturated"):
        mode, colours = "sequential", ["#492360","#237A8D","#71B971","#F3DA58"]
        checks.append("count_key")
    if design == "differential" and facts.get("time_course"):
        mode, colours = "diverging", ["#525E95","#FAFAFA","#9D3D62"]
        checks += ["zero_defined", "repeat_order"]
    if design == "markers" and facts.get("signed_center"):
        mode, colours = "diverging", ["#525E95","#FAFAFA","#9D3D62"]
        checks.append("zero_defined")
    if design == "dose" and facts.get("fixed_treatment"):
        mode, colours = "accent", ["#313131","#A53272"]
        checks = ["categorical_spacing"]
    if mode in ("series","accent") and count == 1 and design not in ("mechanism","sensor"):
        mode, colours = "mono", ["#242424"]
    if mode in ("series","accent","categorical") and count and count > len(colours):
        if count <= 5:
            colours = read("styles")["embedding.identity"]["adapted"][:count]
            checks.append("redundant_key")
        else:
            mode, colours = "facet_or_review_key", []
            checks.append("distinct_group_mapping")
    if mode == "categorical" and count:
        colours = colours[:count]
    if facts.get("project_key"):
        mode, colours = "retain_verified_key", []
        checks.append("project_mapping")
    if facts.get("text_overflow") or facts.get("key_overflow"):
        layout = "reflow_before_scaling"
    if design == "independent" and facts.get("skewed"):
        checks.append("quantile_key")
    roles = {
        "mono": "Direct position or shape. One ink.",
        "native": "Retain source channels, stain or intensity. Verify scale and registration.",
        "series": "One stable key per series. Repeat shape or line style at print size.",
        "accent": "Context first, then focus. Use one focus hue.",
        "overlap": "A only, B only, both. Leave neither neutral. Mask missing separately.",
        "diverging": "Lower, meaningful centre, higher. Label the transformation.",
        "direction": "Negative, context, positive. State reference and thresholds.",
        "sequential": "Ordered low to high. Supply a labelled scale.",
        "tracks": "Layer by identity. Separate original quantities and ratios.",
        "structural": "Reference followed by selected chains. Retain native element keys.",
        "categorical": "Map once in the verified identity order. Carry across panels.",
        "facet_or_review_key": "Split comparison sets or validate a larger project key. Never cycle hues.",
        "retain_verified_key": "Keep source identity, order and mapping."
    }
    return {"mode": mode, "role": roles[mode], "adapted_colours": colours, "layout_trial": layout,
            "en": rule["en"], "zh": rule["zh"], "checks": checks,
            "evidence": sources,
            "comparisons": match_panels(task=design+"."+goal, terms=facts.get("terms"),
                                         shape=facts.get("shape"), limit=2), "key_policy": "separate identity, intensity and area",
            "print": {"text":"#000000", "font":"Arial", "white_marker_edge":False},
            "scope":"Adaptations for trials. Keep verified project colours. Verify grey and colour vision."}


def audit_art(design, goal, facts, observed):
    """Use independent observations of the exported page. Missing evidence fails."""
    art = art_direction(design, goal, facts)
    if observed.get("mode") != art["mode"]:
        raise ValueError("Colour role differs from the selected plan")
    for k in art["checks"] + ["final_size", "readable_key", "no_white_edges", "contrast"]:
        if observed.get(k) is not True:
            raise ValueError("Check rendered output: " + k)
    return True


def recommend(design, goal, facts):
    """Facts come from data inspection, never a researcher-facing form."""
    r = contract(design, goal)
    if facts.get(r["requires"]) is not True:
        return {"status": "resolve_source", "missing": r["requires"]}
    view = r["view"]
    if design == "trace" and facts.get("trend") and facts.get("line") is False:
        raise ValueError("An ordered trajectory must preserve connections and gaps")
    if design == "spatial" and facts.get("joint_enrichment"):
        view = "registered_joint_masks"
    if design == "differential" and facts.get("time_course"):
        view = "replicate_time_matrix"
    if design == "dose":
        if facts.get("fixed_treatment"):
            view = "individual_summary" if facts.get("individual_units") else "columns"
        elif facts.get("model_validated"):
            view = "fit_with_observations"
    if design == "paired" and goal == "change" and facts.get("pitch_mm", 1) < .6:
        view = "change_ecdf"
    if design == "flow" and not facts.get("membership_verified"):
        view = "frequency_only"
    if design == "independent" and facts.get("skewed"):
        view = "quantiles_with_points"
    return {**r, "view": view, "status": "inspect_output",
            "art": art_direction(design, goal, facts)}


def audit(design, goal, facts, observed):
    selected = recommend(design, goal, facts)
    if selected["status"] == "resolve_source":
        raise ValueError(selected["missing"])
    if observed.get("view") != selected["view"]:
        raise ValueError(selected["avoid"])
    if selected["view"] == "registered_joint_masks":
        if not all(observed.get(k) is True for k in ("threshold_sensitivity", "common_frame")):
            raise ValueError("Check mask registration and threshold sensitivity")
    if selected["view"] == "replicate_time_matrix":
        if not all(observed.get(k) is True for k in ("replicates_visible", "baseline_defined")):
            raise ValueError("Confirm replicates and reference definition")
    if observed.get(selected["check"]) is not True:
        raise ValueError(selected["verify"])
    return True


def ordered_summary(x, y, *, log=False):
    """One series. Keep raw repeats and their counts, never interpolate missing doses."""
    import numpy as np
    x, y = np.asarray(x, float), np.asarray(y, float)
    if x.shape != y.shape or x.ndim != 1 or not len(x) or not np.isfinite(x).all():
        raise ValueError("Require aligned readings and finite positions")
    if log and np.any(x <= 0):
        raise ValueError("Log axis requires positive positions")
    if np.isinf(y).any():
        raise ValueError("Check infinite readings")
    positions = np.unique(x)
    groups = [y[(x == value) & np.isfinite(y)] for value in positions]
    return positions, np.array([v.mean() if len(v) else np.nan for v in groups]), [len(v) for v in groups]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--doi")
    parser.add_argument("--terms", nargs="+")
    parser.add_argument("--shape")
    parser.add_argument("--design")
    parser.add_argument("--limit", type=int, default=5)
    print(json.dumps(retrieve(**vars(parser.parse_args())), ensure_ascii=False, indent=2))
