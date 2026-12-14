"""Extract existing public gate definitions and memberships without refitting."""

import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import flowkit as fk
import numpy as np
from flowutils.gating import points_in_polygon

raw, out = map(Path, sys.argv[1:])
out.mkdir(exist_ok=True, parents=True)


def save(key, rows, xy, vertices):
    with (out / f"{key}.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["sample", "parent", "count"])
        w.writerows(rows)
    np.savez_compressed(out / f"{key}.npz", xy=xy, vertices=vertices)
    print(key, rows)


def old_workspace():
    doc = ET.parse(raw / "A2004Analysis.xml")
    nodes = list(doc.iter("SampleNode"))
    names = {
        s.get("sampleID"): s.find(".//Keyword[@name='$FIL']").get("value")
        for s in doc.iter("Sample")
    }
    rows = []
    for p in sorted(raw.glob("a2004*.fcs")):
        s = fk.Sample(str(p))
        [node] = [n for n in nodes if names[n.get("sampleID")] == p.name]
        assert int(node.get("count")) == s.event_count
        pop = node.find(".//Population[@name='Live']")
        gate = pop.find("PolygonGate/Polygon")
        axes = [gate.get(k) for k in ("xAxisName", "yAxisName")]
        assert axes == ["FSC-A", "SSC-A"]
        xy = np.ascontiguousarray(
            s.get_events("raw")[:, [s.pnn_labels.index(k) for k in axes]]
        )
        v = np.array(
            [[float(pt.get("x")), float(pt.get("y"))] for pt in gate.iter("Vertex")]
        )
        hit = points_in_polygon(v, xy)
        print("Live", p.name, int(hit.sum()), pop.get("count"))
        # This older workspace has different counts on replay. Keep the recorded
        # numerator, suppress the overlay and report the mismatch independently.
        recorded = int(pop.get("count"))
        if not rows:
            first = xy, np.empty((0, 2))
        rows.append([p.stem.split("_")[-1], s.event_count, recorded])
    assert len(rows) == 2
    save("flow-a", rows, *first)


def current_workspace():
    w = fk.Workspace(
        str(raw / "8_color_ICS.wsp"),
        fcs_samples=[str(f) for f in sorted(raw.glob("101*.fcs"))],
    )
    w.analyze_samples(use_mp=False)
    rows = []
    for sid in sorted(w.get_sample_ids()):
        gate = w.get_gate(sid, "CD4+")
        names = [d.id for d in gate.dimensions]
        frame = w.get_gate_events(sid, "CD3+", source="xform")
        if isinstance(frame.columns[0], tuple):
            frame.columns = frame.columns.get_level_values(0)
        xy = np.ascontiguousarray(frame[names].to_numpy(), dtype=float)
        v = np.array(gate.vertices)
        hit = points_in_polygon(v, xy)
        parent = w.get_gate_membership(sid, "CD3+")
        positive = w.get_gate_membership(sid, "CD4+")
        assert (
            len(xy) == parent.sum()
            and np.array_equal(hit, positive[parent])
            and not positive[~parent].any()
        )
        if not rows:
            first = xy, v
        rows.append([sid.split("_")[3], len(hit), int(hit.sum())])
    assert len(rows) == 3
    save("flow-b", rows, *first)


old_workspace()
current_workspace()
