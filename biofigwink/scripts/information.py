"""Semantic prompts for the pre-draw review. No inference from raw column names."""

import re

if __package__:
    from .conditions import condition_labels
else:
    from conditions import condition_labels

# These are review questions, never claims about the contents of the data.
# Each row specifies information to decode on sight, interpret and reproduce.
CHECKS = {
    "paired": (
        "condition key, units and signed change",
        "pairing unit and number of complete pairs",
        "matching and missingness",
    ),
    "trace": (
        "time and response units, series and breaks",
        "intervention and replication",
        "sampling interval and gap rule",
    ),
    "embedding": (
        "population key and coordinate identity",
        "cells versus donors and annotation basis",
        "embedding and filtering",
    ),
    "field": (
        "verified treatment names, matched channel colors by default, ROI link and calibrated scale if available",
        "specimen, field selection and calibration status",
        "display limits and registration",
    ),
    "survival": (
        "time unit, endpoint, group and censoring",
        "time origin, events and uncertainty",
        "censoring rules and model",
    ),
    "flow": (
        "markers, gates, population and percentage denominator",
        "parent population and independent samples",
        "transform, controls and gate definitions",
    ),
    "markers": (
        "groups, genes, size key and color scale",
        "fraction denominator and expression summary",
        "expression layer and scaling",
    ),
    "spatial": (
        "section, orientation, feature key and calibrated scale if available",
        "specimen and sampling",
        "coordinate transform and registration",
    ),
    "histology": (
        "stain, condition, ROI link and calibrated scale if available",
        "specimen and sampling",
        "crop and acquisition",
    ),
    "differential": (
        "contrast direction, axes, selected features and threshold keys",
        "selection criteria and adjustment",
        "model, filtering and transformations",
    ),
    "distribution": (
        "groups, axes with units and point area key",
        "sampling scope and exclusions",
        "coordinate units and coincident point counts",
    ),
    "blot": (
        "lane conditions, targets and documented mass markers",
        "material, normalization and biological replicates",
        "exposure and densitometry",
    ),
    "structure": (
        "chain, ligand and detail link",
        "structure identity and evidence",
        "selection and view parameters",
    ),
    "sensor": (
        "analyte, axes with units and intervention times",
        "device count, matrix and summary",
        "calibration range and fitting",
    ),
}


def risk_placement(job):
    placement = job.get("risk_table", "supplement")
    if placement not in ("inline", "supplement"):
        raise ValueError("risk_table must be inline or supplement")
    return placement


def plan(kind, job):
    for key, target in (
        ("show_counts", "embedding"),
        ("detail_channels", "field"),
        ("show_ids", "paired"),
        ("group_runs", "blot"),
    ):
        if key in job and (kind != target or type(job[key]) is not bool):
            raise ValueError(f"{key} requires a boolean for {target} only")
    canvas, caption, methods = CHECKS[kind]
    review = {
        "canvas": canvas,
        "caption": caption,
        "methods": methods,
        "records": "source mapping, internal keys and QC history",
        "conditions": "Use verified group names. Keep dose or time visible if compared or needed to distinguish groups. Account for deferred details in the caption.",
        "numbers": "Keep exact values in the data. Print a value only if the reader needs it here or the brief requires it.",
    }
    if kind == "survival":
        review["risk_table"] = risk_placement(job)
        if review["risk_table"] == "inline":
            review["canvas"] += ", aligned numbers at risk"
        else:
            review["records"] += ", numbers at risk in risk.csv"
    elif "risk_table" in job:
        raise ValueError("risk_table applies only to survival")
    if "label_factors" in job and (kind != "paired" or not job.get("group_details")):
        raise ValueError("label_factors requires paired group_details")
    if "group_details" in job:
        if kind != "paired" or "labels" in job:
            raise ValueError("Use paired group_details in place of labels")
        result = condition_labels(
            job["group_details"], compare=job.get("label_factors", [])
        )
        if len(result["labels"]) != 2:
            raise ValueError("Provide exactly two ordered paired conditions")
        for details in result["caption_details"]:
            for value in details.values():
                if not re.search(
                    r"(?<![\w.])" + re.escape(value) + r"(?!\w)",
                    job.get("caption") or "",
                ):
                    raise ValueError(f"Include deferred condition in caption: {value}")
        review["group_plan"] = result
    if kind != "paired" and "change_view" in job:
        raise ValueError("change_view applies only to paired change")
    if kind == "paired":
        focus = job.get("reader_goal", "levels_and_change")
        if "change_view" in job and focus != "change":
            raise ValueError("change_view applies only to paired change")
        if focus not in ("levels_and_change", "change", "levels"):
            raise ValueError("Unknown paired reader_goal")
        if focus in ("change", "levels"):
            if job.get("show_ids"):
                raise ValueError("Use a linked view if readers need sample IDs")
        if focus == "levels":
            review["canvas"] = (
                "measurement units, condition names and distribution scale"
            )
            review["caption"] = (
                "paired sampling, marginal distributions and denominator"
            )
        if focus == "change":
            review["canvas"] = "signed change with units, zero and observational unit"
            review["caption"] = (
                "second condition minus first, one bar per pair, descending order"
            )
            review["records"] += ", both original values and pair key"
        review["paired_focus"] = focus
        review["row_ids"] = "visible" if job.get("show_ids") else "records only"
    if kind == "blot":
        review["lane_labels"] = (
            "confirmed adjacent runs" if job.get("group_runs") else "individual lanes"
        )
    return review


def lane_labels(lanes, combine):
    """Only the submitter can confirm that adjacent records are adjacent lanes."""
    runs = []
    for item in lanes:
        x, label = item["x"], item["label"].strip()
        if combine and runs and runs[-1][2] == label:
            runs[-1] = (runs[-1][0], x, label)
        else:
            runs.append((x, x, label))
    return runs
