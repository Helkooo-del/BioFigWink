"""Optional external Origin 1.x adapter. Run in a dedicated Python process."""

import argparse
import csv
import hashlib
import importlib.util
import io
import json
import platform
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

if __package__:
    from .intent import need
else:
    from intent import need


def probe():
    windows = sys.platform == "win32"
    found = []
    if windows:
        import winreg

        for name in ["Origin.Application", "Origin.ApplicationSI"]:
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, name + r"\CLSID") as k:
                    if winreg.QueryValue(k, None):
                        found.append(name)
            except OSError:
                pass
    packages = {
        p: importlib.util.find_spec(p) is not None for p in ("originpro", "OriginExt")
    }
    return {
        "system": platform.system(),
        "registrations": found,
        "packages": packages,
        "state": "available_to_try"
        if windows and found and all(packages.values())
        else "unavailable",
        "native_tested": False,
    }


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(p, value):
    p.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf8",
    )


def validate(spec, mat):
    need(
        spec["kind"] in ("line", "scatter", "line_symbol"),
        "Choose one supported XY series type",
    )
    need(
        mat.ndim == 2
        and 2 <= mat.shape[1] <= 13
        and mat.shape[0] >= 2
        and np.isfinite(mat).all(),
        "Use aligned finite numeric XY columns without missing values",
    )
    names = spec["columns"]
    need(len(names) == len(set(names)) == mat.shape[1], "One distinct name per column")
    for s in names + [spec["xlabel"], spec["ylabel"]]:
        need(
            isinstance(s, str)
            and s.strip() == s
            and 1 <= len(s) <= 75
            and re.fullmatch(r"[\w .(),/°%+−⁻²³-]+", s),
            "Use plain worksheet and axis labels",
        )
    need(
        spec["source"].strip() and spec["caption"].strip(),
        "Include the source and statistic definition",
    )
    if spec["kind"] != "scatter":
        need(
            (np.diff(mat[:, 0]) > 0).all(),
            "Connected readings need strictly increasing X without duplicates",
        )
        maxgap = spec.get("max_gap")
        need(
            maxgap and 0 < maxgap < np.inf and np.diff(mat[:, 0]).max() <= maxgap,
            "Do not bridge a gap. Confirm max_gap or split runs",
        )
    need(
        len(spec["colors"]) == mat.shape[1] - 1
        and len({c.lower() for c in spec["colors"]}) == len(spec["colors"])
        and all(
            re.fullmatch("#[a-fA-F0-9]{6}", c) and c.lower() != "#ffffff"
            for c in spec["colors"]
        ),
        "Require visible distinct series colors",
    )


def table(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = csv.reader(fh)
        head = next(rows, [])
        need(
            len(set(head)) == len(head) and set(columns) <= set(head),
            "Missing or duplicate columns",
        )
        idx = [head.index(c) for c in columns]
        data = []
        for row in rows:
            need(len(row) == len(head), "Ragged input")
            data.append([float(row[i]) for i in idx])
    return np.asarray(data)


def prepare(config, out):
    job = json.loads(config.read_text("utf-8-sig"))
    data = (config.parent / job["file"]).resolve(strict=True)
    need(data.is_relative_to(config.parent.resolve()), "Keep input with this job")
    before = sha(data)
    mat = table(data, job["columns"])
    validate(job, mat)
    need(sha(data) == before, "Source changed")
    out.mkdir(parents=True, exist_ok=False)
    return write_package(job, mat, out, before)


def write_package(job, mat, out, before):
    validate(job, mat)
    buf = io.StringIO(newline="")
    writer = csv.writer(buf)
    writer.writerow(job["columns"])
    writer.writerows(mat.tolist())
    target = out / "worksheet.csv"
    target.write_bytes(buf.getvalue().encode("utf-8-sig"))
    job.update(
        file=target.name,
        source_sha256=before,
        worksheet_sha256=sha(target),
        rows=len(mat),
    )
    write_json(out / "origin.json", job)
    return {
        "state": "prepared",
        "native_tested": False,
        "rows": len(mat),
        "series": mat.shape[1] - 1,
    }


def from_series(stage, items, meta, design, config, inputs):
    """Prepare the same observed means as the v3 time or dose view."""
    need(
        isinstance(config, dict) and set(config) <= {"xlabel", "ylabel", "max_gap"},
        "Origin export only accepts equivalent plain labels and a maximum gap",
    )
    ix = [
        i for i, (j, _, _, _) in enumerate(items) if j["goal"] in ("course", "response")
    ]
    need(len(ix) == 1, "Use an unambiguous time or dose panel for Origin")
    i = ix[0]
    j, d, order, _ = items[i]
    if __package__:
        from .panels import names
    else:
        from panels import names
    series = meta[i]["series"]
    x = [v["level"] for v in series[order[0]]]
    need(all([v["level"] for v in series[k]] == x for k in order), "Unaligned X axis")
    mat = np.array([x] + [[v["mean"] for v in series[k]] for k in order], float).T
    job = {
        "columns": [
            j["roles"]["time" if j["goal"] == "course" else "dose"],
            *names(j, order),
        ],
        "kind": "line_symbol",
        "colors": [design[i]["colors"][k] for k in order],
        "xlabel": config.get("xlabel", j["xlabel"]),
        "ylabel": config.get("ylabel", j["ylabel"]),
        "max_gap": config.get("max_gap", j.get("max_gap")),
        "caption": j["caption"],
        "source": j["source"],
        "counts": {k: [v["n"] for v in series[k]] for k in order},
    }
    need(
        not j.get("max_gap") or job["max_gap"] <= j["max_gap"],
        "Do not loosen gap requirements",
    )

    def plain(s):
        return s.replace("$_2$", "₂").replace("$^{-2}$", "⁻²").replace("$^{-1}$", "⁻¹")

    need(
        job["xlabel"] == plain(j["xlabel"]) and job["ylabel"] == plain(j["ylabel"]),
        "Origin must preserve titles and units",
    )
    return write_package(job, mat, stage, inputs[j["files"][j["table"]]])


def load_job(folder):
    job = json.loads((folder / "origin.json").read_bytes())
    data = folder / "worksheet.csv"
    need(sha(data) == job["worksheet_sha256"], "Worksheet changed")
    mat = table(data, job["columns"])
    validate(job, mat)
    need(len(mat) == job["rows"], "Observation count changed")
    return job, mat


def check_native(wks, layer, job, mat):
    for k, col in enumerate(mat.T):
        observed = np.asarray(wks.to_list(k), float)
        need(
            observed.shape == col.shape
            and np.allclose(observed, col, rtol=1e-12, atol=1e-13),
            "Origin worksheet drift",
        )
    plots = layer.plot_list()
    need(len(plots) == mat.shape[1] - 1, "Wrong number of graph series")
    for plot, c in zip(plots, job["colors"]):
        need(
            tuple(plot.color) == tuple(bytes.fromhex(c[1:])),
            "Origin series color changed",
        )
    for axis in "xy":
        need(layer.axis(axis).title == job[axis + "label"], "Origin axis title drift")
        low, high = sorted(getattr(layer, axis + "lim")[:2])
        vals = mat[:, 0] if axis == "x" else mat[:, 1:]
        need(low <= vals.min() and vals.max() <= high, "Graph clips data")


def native(op, out, job, mat):
    need(
        op.oext, "Use external Python in a fresh process, never an active Origin window"
    )
    need(not any(c in str(out) for c in '"$%\r\n[];'), "Use a plain local output path")
    try:
        op.set_show(False)
        wks = op.new_sheet("w", lname="Measurements")
        wks.cols = mat.shape[1]
        for k, col in enumerate(mat.T):
            wks.from_list(
                k, col.tolist(), lname=job["columns"][k], axis="Y" if k else "X"
            )
        page = op.new_graph(template="Origin")
        layer = page[0]
        for k, c in enumerate(job["colors"], 1):
            p = layer.add_plot(
                wks,
                coly=k,
                colx=0,
                type={"line": "l", "line_symbol": "y", "scatter": "s"}[job["kind"]],
            )
            p.color = c
        layer.rescale()
        for ax in "xy":
            layer.axis(ax).title = job[ax + "label"]
        layer.lt_exec("legend -r")
        check_native(wks, layer, job, mat)
        project = out / "figure.opju"
        need(
            op.save(str(project)) and project.stat().st_size > 0,
            "Origin project save failed",
        )
        need(op.open(str(project), readonly=True), "Origin cannot reopen saved project")
        page = op.find_graph()
        check_native(op.find_sheet("w"), page[0], job, mat)
        for ext in ("png", "pdf"):
            target = out / ("figure." + ext)
            need(
                page.save_fig(
                    str(target), width=3000 if ext == "png" else 0, replace=False
                )
                and target.is_file(),
                "Native export failed",
            )
        with Image.open(out / "figure.png") as im:
            need(
                im.width >= 2000 and im.convert("L").getextrema()[0] < 240,
                "Empty or undersized Origin export",
            )
            im.load()
        from pypdf import PdfReader

        need(len(PdfReader(out / "figure.pdf").pages) == 1, "Expected one Origin graph")
        return {
            "state": "native_reopened",
            "native_tested": True,
            "visual_review": "pending",
            "worksheet_sha256": job["worksheet_sha256"],
            "outputs": {p.name: sha(p) for p in out.glob("figure.*")},
        }
    finally:
        op.exit()


def run(folder, out):
    job, mat = load_job(folder)
    need(not out.exists(), "Choose a new output folder")
    need(
        probe()["state"] == "available_to_try",
        "Native Origin unavailable. Keep the prepared package for an Origin workstation",
    )
    import originpro as op

    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        target = Path(tmp).resolve() / "native"
        target.mkdir()
        report = native(op, target, job, mat)
        write_json(target / "origin-report.json", report)
        target.rename(out)
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("probe")
    for action in ("prepare", "run"):
        cmd = sub.add_parser(action)
        cmd.add_argument("input", type=Path)
        cmd.add_argument("out", type=Path)
    a = cli.parse_args()
    try:
        result = (
            probe()
            if a.command == "probe"
            else {"prepare": prepare, "run": run}[a.command](a.input, a.out)
        )
        print(json.dumps(result))
    except (ValueError, KeyError, OSError) as e:
        cli.error(str(e))
