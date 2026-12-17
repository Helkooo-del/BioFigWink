"""Isolated native adapters. Reopen only outputs of the immediately preceding process."""

from pathlib import Path
import json, hashlib, shutil, subprocess, argparse
import numpy as np
import pandas as pd


def require(q, msg):
    if not q:
        raise ValueError(msg)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def save(p, x):
    Path(p).write_text(json.dumps(x, ensure_ascii=False, indent=2), encoding="utf8")


def execute(engine, path, settings, dest, exe):
    root = Path(dest).resolve()
    path = Path(path).resolve(strict=True)
    spec = read(settings)
    require(spec["source"].strip(), "Document input origin")
    root.mkdir(parents=True, exist_ok=False)
    exe = str(Path(exe).resolve(strict=True))
    fname, script, cmd, project = {
        "seurat": ("data.csv", "bfw_seurat.R", ["--vanilla"], "map.rds"),
        "pymol": ("input.pdb", "bfw_pymol.py", [], "structure.pse"),
    }[engine]
    save(root / "settings.json", spec)
    inp = sha(path)
    shutil.copyfile(path, root / fname)
    shutil.copyfile(Path(__file__).with_name(script), root / script)
    generated = None
    argv = [exe, *cmd, script]
    with (root / "session.log").open("wb") as h:
        for stage in ["build", "check"]:
            if stage == "check":
                require(sha(root / project) == generated, "Project replaced")
            subprocess.run(
                argv + [stage],
                cwd=root,
                stdout=h,
                stderr=h,
                check=True,
                timeout=450,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if stage == "build":
                generated = sha(root / project)
    require(inp == sha(path) == sha(root / fname), "Source changed")
    result = verify_seurat(root) if engine == "seurat" else verify_structure(root)
    result.update(
        engine=engine,
        state="native_reopened",
        arguments=[Path(exe).name, *argv[1:]],
        visual_review="pending",
        hashes={f.name: sha(f) for f in root.iterdir() if f.is_file()},
    )
    save(root / "audit.json", result)
    return result


def verify_seurat(root):
    root = Path(root)
    s = read(root / "settings.json")
    d = pd.read_csv(root / "data.csv", dtype={s["id"]: str})
    e = pd.read_csv(root / "embedding.csv", dtype={"id": str})
    require(
        list(d[s["id"]]) == list(e.id)
        and e.id.is_unique
        and list(d[s["group"]].astype(str)) == list(e.group.astype(str)),
        "Cell identity mismatch",
    )
    np.testing.assert_allclose(d[[s["x"], s["y"]]], e[["x", "y"]], rtol=1e-9, atol=1e-9)
    m = d[s["features"]]
    if s["layer"] == "umi":
        z = m.div(d[s["total"]], axis=0) * 1e4
    else:
        z = np.expm1(m)
    u = pd.read_csv(root / "summaries.csv")
    np.testing.assert_allclose(
        pd.read_csv(root / "areas.csv").area, u["pct.exp"] / 100, atol=1e-8
    )
    u = u.set_index(["id", "features.plot"])
    for c, a in [("avg.exp", z), ("pct.exp", (z > 0) * 100)]:
        want = a.groupby(d[s["group"]]).mean().stack()
        require(
            u.index.is_unique and set(u.index) == set(want.index),
            "Missing identity or feature",
        )
        np.testing.assert_allclose(u.loc[want.index, c], want, atol=1e-7, rtol=1e-7)
    return dict(
        cells=len(d),
        combinations=len(u),
        denominators=e.group.value_counts().to_dict(),
        scope="Cell-level display only. No donor-level inference.",
    )


def verify_structure(root):
    if __package__:
        from .plates import chain
    else:
        from plates import chain
    s = read(root / "settings.json")
    ref = chain(root / "input.pdb", s["chain"])
    observed = read(root / "atoms.json")
    require(
        len(ref) == len(observed)
        and all(int(a[0]) == i and a[1] == ref[i][0] for a, i in zip(observed, ref)),
        "Wrong structure or chain",
    )
    np.testing.assert_allclose(
        [a[2] for a in observed], [a[1] for a in ref.values()], atol=1e-4
    )
    return dict(atoms=len(ref), chain=s["chain"], details=read(root / "session.json"))


if __name__ == "__main__":
    c = argparse.ArgumentParser(description=__doc__)
    c.add_argument("engine", choices=["seurat", "pymol"])
    for x in ["path", "settings", "dest", "exe"]:
        c.add_argument(x)
    print(execute(**vars(c.parse_args())))
