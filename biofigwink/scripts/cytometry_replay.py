"""Replay user-provided workspaces via FlowKit. Never infer gates or open referenced file paths."""

import json, hashlib, sys, shutil, subprocess
from pathlib import Path
from importlib.metadata import version


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def extraction(folder):
    import flowkit as fk

    root = Path(folder)
    x = next(root.glob("*.fcs"))
    w = next(root.glob("*.wsp"))
    if any(tag in w.read_bytes().upper() for tag in [b"<!DOCTYPE", b"<!ENTITY"]):
        raise ValueError("Unsupported XML declarations")
    ws = fk.Workspace(str(w), fcs_samples=[str(x)], find_fcs_files_from_wsp=False)
    ids = ws.get_sample_ids()
    if len(ids) != 1:
        raise ValueError("WSP and FCS sample mismatch")
    i = ids[0]
    ws.analyze_samples(sample_id=i, use_mp=False)
    gates = ws.get_gate_ids(i)
    counts = {}
    masks = {}
    for name, ancestors in gates:
        key = "/".join((*ancestors, name))
        m = ws.get_gate_membership(i, name, gate_path=ancestors)
        masks[key] = m
        counts[key] = dict(
            events=int(m.sum()),
            membership=hashlib.sha256(m.tobytes()).hexdigest(),
            parent="/".join(ancestors),
        )
    for key, m in masks.items():
        parent = counts[key]["parent"]
        if parent not in masks and parent not in ("root", ""):
            raise ValueError("No parent path")
        if parent in masks and (m & ~masks[parent]).any():
            raise ValueError("Events outside parent")
        counts[key]["denominator"] = (
            counts[parent]["events"] if parent in masks else len(m)
        )
    if not counts:
        raise ValueError("No saved gates")
    return dict(
        sample=i,
        tool="FlowKit " + version("flowkit"),
        population=counts,
        fcs=digest(x),
        workspace=digest(w),
    )


def run(fcs, wsp, out):
    root = Path(out)
    root.mkdir(parents=True, exist_ok=False)
    for p in map(Path, (fcs, wsp)):
        shutil.copyfile(p, root / p.name)
    for name in ["first.json", "replay.json"]:
        subprocess.run(
            [sys.executable, __file__, "--worker", str(root / name)],
            check=True,
            timeout=400,
        )
    a, b = [(root / k).read_bytes() for k in ("first.json", "replay.json")]
    if a != b:
        raise ValueError("Replayed population mismatch")
    return json.loads(a)


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        p = Path(sys.argv[2])
        p.write_text(
            json.dumps(extraction(p.parent), sort_keys=True, indent=2), encoding="utf8"
        )
    else:
        print(len(run(*sys.argv[1:])["population"]))
