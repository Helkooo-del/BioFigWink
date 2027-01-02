"""Run from this directory with the v5 scripts directory on PYTHONPATH."""

from pathlib import Path as P
import json, os, sys
import studio, native_bridge

here = P(__file__).resolve().parent
q = dict(
    version=5,
    source="nlme::BodyWeight. Hand and Crowder (1996), Practical Longitudinal Data Analysis. Repeated weights for 16 rats.",
    files={"table": "body.csv"},
    backend="r",
    prompt="How does body weight change during observation for individual rats on each diet? Retain the actual measurement days.",
    data=dict(
        id="Rat",
        x="Time",
        y="weight",
        group="Diet",
        group_label="Diet",
        xlabel="Day",
        ylabel="Body weight (g)",
        visits=[1, 8, 15, 22, 29, 36, 43, 44, 50, 57, 64],
    ),
    width_mm=146,
    height_mm=64,
    analysis=dict(
        operation="trajectory.individual",
        purpose="Compare within-rat trajectories across diets on observed days.",
    ),
    art_direction=dict(
        intent="trajectory",
        unit="rat",
        comparison="same-unit observations over time by diet",
        reader="Track trajectories and compare their levels using the same time scale.",
        structure="facets",
        encoding="categorical",
        references=["N-12527942"],
        transfer="Preserve shared axes across groups. The study has no stimulation window.",
    ),
)
p = here / sys.argv[1]
print(studio.run_request(q, here / "data", p)["objects"]["science"])
print(native_bridge.reopen(p)["science"])
