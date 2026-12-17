"""Prism 10.6 Windows. Paired TSV, independent positive columns (geometric mean and 95% CI), or complete longitudinal wide data."""

from pathlib import Path
import csv
import json
import re
import shutil
import hashlib
import subprocess
import argparse
import numpy as np
from xml.etree import ElementTree as ET
from scipy.optimize import linear_sum_assignment

TEMPLATES = {
    "columns": "ea28cc2fb2c2db0886a6338c97db2e1c5b77573a04757140d09bf4634556eb67",
    "xy": "0fd4867bb1fe46f55c4242c9ca8babf2d66f3e92c25a9ec7ab87812127b20cd6",
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):
    return list(
        csv.reader(Path(p).read_text(encoding="utf-8-sig").splitlines(), delimiter="\t")
    )


def valid(ok, why):
    if not ok:
        raise ValueError(why)


def prepare(mode, source, ylabel):
    h, *rows = read(source)
    valid(
        mode in ["pairs", "time", "columns"]
        and len(rows) >= 2
        and len(h) >= 2
        and len(set(h)) == len(h)
        and all(len(x) == len(h) for x in rows),
        "Rectangular data and unique headings required",
    )
    valid(
        all(
            re.fullmatch(r"[a-zA-Z0-9][- a-zA-Z0-9_()./%+]{0,39}", s)
            for s in h + [ylabel]
        ),
        "Use short ASCII names with units",
    )
    data = np.asarray([[float(v) if v else np.nan for v in row] for row in rows])
    valid(
        not np.isinf(data).any()
        and np.nanmin(data) >= 0
        and np.isfinite(data).sum(axis=0).min() >= 2,
        "Nonnegative data with at least two observations per column required",
    )
    if mode == "columns":
        valid(
            len(h) == 2
            and all(np.all(np.diff(np.isnan(col).astype(int)) >= 0) for col in data.T),
            "Two groups with trailing empty cells only",
        )
        valid(np.nanmin(data) > 0, "Positive measurements required for geometric mean")
        unit = re.search(r"\([A-Za-z0-9%/]+\)$", ylabel)
        valid(
            unit and max(map(len, h)) + len(unit[0]) <= 11,
            "Need compact group names and units",
        )
        return [[s + " " + unit[0] for s in h]] + rows, None
    valid(np.isfinite(data).all(), "Do not bridge missing observations")
    if mode == "pairs":
        valid(len(h) == 2, "Two matched measurements per row")
        label = "1 = " + h[0] + "              2 = " + h[1]
        rows = [[str(i + 1), *col] for i, col in enumerate(zip(*rows))]
        h = ["Condition"] + ["S" + str(i + 1) for i in range(len(data))]
    else:
        label = h[0]
        valid(np.all(np.diff(data[:, 0]) > 0), "Strictly increasing times required")
    valid(len(h) <= 21, "Maximum 20 traces for this template")
    # The template suppresses its first eight keys. Leave those slots empty.
    return [[x[0]] + [""] * 8 + x[1:] for x in [h] + rows], label


def verify(folder, mode, ylabel):
    p = Path(folder)
    rows, label = prepare(mode, p / "input.tsv", ylabel)
    back = read(p / "out.txt")
    valid(len(rows) == len(back) and rows[0] == back[0], "Headers or row count changed")

    def numbers(r):
        return np.array([[float(v) if v else np.nan for v in row] for row in r[1:]])

    a = numbers(rows)
    valid(
        np.allclose(a, numbers(back), equal_nan=True, rtol=1e-6, atol=1e-8),
        "Value or missingness changed",
    )
    root = ET.parse(p / "fig.svg")
    texts = [
        " ".join("".join(t.itertext()).split()) for t in root.findall(".//{*}text")
    ]
    paths = root.findall(".//{*}path")
    wanted = (
        rows[0]
        if mode == "columns"
        else [ylabel, " ".join(label.split())] + rows[0][9:]
    )
    valid(
        all(t in texts for t in wanted)
        and all(t in wanted or re.fullmatch(r"[-.0-9]+", t) for t in texts),
        "Wrong native legend or label",
    )

    def coords(d):
        return np.array(re.findall(r"-?[\d.]+", d), float).reshape(-1, 2)

    axes = [
        coords(t.get("d"))[2::2]
        for t in paths
        if t.get("stroke") == "#000000" and t.get("d", "").count("M ") >= 3
    ]
    ticks = [
        float(t) for t in texts if t not in wanted and re.fullmatch(r"[-.0-9]+", t)
    ]
    yt = max(axes, key=lambda t: np.ptp(t[:, 1]))[:, 1]
    if mode == "columns":
        from scipy.stats import t as student

        valid(
            len(ticks) >= 2
            and ticks[0] > 0
            and np.allclose(np.diff(np.log10(ticks)), 1),
            "Log decade calibration required",
        )

        def project(z):
            return yt[0] + np.log10(z / ticks[0]) * (yt[1] - yt[0])

        dots = np.array(
            [
                coords(t.get("d").split("C")[0])[0]
                for t in paths
                if t.get("fill-rule") == "evenodd" and "C" in t.get("d", "")
            ]
        )
        bars = [
            (float(t.get("x1")), float(t.get("x2")), float(t.get("y1")))
            for t in root.findall(".//{*}line")
            if t.get("y1") == t.get("y2") and t.get("stroke") == "#000000"
        ]
        centers = sorted(set(round((x + y) / 2, 1) for x, y, _ in bars))
        valid(len(centers) == 2 and len(bars) == 6, "Need two independent intervals")
        err = []
        valid(len(dots) == np.isfinite(a).sum(), "Point count changed")
        for n, (x, col) in enumerate(zip(centers, a.T)):
            values = np.sort(project(col[np.isfinite(col)]))
            drawn = np.sort(dots[(dots[:, 0] < np.mean(centers)) == (n == 0), 1])
            valid(len(values) == len(drawn), "Group size changed")
            err.extend(abs(values - drawn))
            half = (
                student.ppf(0.975, len(values) - 1)
                * values.std(ddof=1)
                / len(values) ** 0.5
            )
            caps = sorted(z for u, v, z in bars if abs((u + v) / 2 - x) < 0.11)
            valid(len(caps) == 3, "Missing confidence interval")
            err.extend(abs(values.mean() + np.array([-half, 0, half]) - caps))
        count = len(dots)
    else:
        valid(len(axes) >= 2, "Tick calibration missing")
        yy = np.array(ticks[-len(yt) :])
        valid(len(yy) == len(yt) and np.all(np.diff(yy) > 0), "Unexpected Y axis")

        def project(z):
            return yt[0] + (z - yy[0]) * (yt[-1] - yt[0]) / (yy[-1] - yy[0])

        xt = max(axes, key=lambda t: np.ptp(t[:, 0]))[:, 0]
        xx = np.asarray(ticks[: -len(yy)])
        valid(len(xx) == len(xt) and np.all(np.diff(xx) > 0), "Unexpected X axis")
        xp = xt[0] + (a[:, 0] - xx[0]) * (xt[-1] - xt[0]) / (xx[-1] - xx[0])
        curves = [
            coords(t.get("d"))
            for t in paths
            if t.get("stroke-opacity") and "L" in t.get("d", "")
        ]
        observed = []
        for c in curves:
            if len(c) > 1 and np.array_equal(c[0], c[1]):
                c = c[1:]
            valid(
                len(c) == len(xp) and max(abs(c[:, 0] - xp)) < 0.22,
                "Time order changed",
            )
            observed.append(c[:, 1])
        expect = project(a[:, 9:].T)
        valid(len(expect) == len(observed), "Missing traces")
        cost = np.max(abs(expect[:, None, :] - np.array(observed)[None, :, :]), axis=2)
        err = cost[linear_sum_assignment(cost)]
        count = len(expect)
    valid(max(err) < 0.24, "Changed data geometry")
    valid(
        (p / "fig.pdf").read_bytes().startswith(b"%PDF")
        and (p / "fig.png").read_bytes().startswith(b"\x89PNG"),
        "Missing exports",
    )
    return dict(
        count=count,
        maximum_error_pt=float(max(err)),
        titles=wanted,
        mode=mode,
        state="reopened table and SVG geometry verified",
        visual="review at final size",
        version=(p / "version.txt").read_text(errors="replace").strip(),
        hashes={
            x.name: sha(x)
            for x in p.iterdir()
            if x.is_file()
            and x.suffix in (".prism", ".svg", ".pdf", ".png", ".tsv", ".pzt")
        },
    )


def run(exe, template, source, mode, ylabel, out):
    p = Path(out).resolve()
    valid(
        sha(template) == TEMPLATES["columns" if mode == "columns" else "xy"],
        "Unverified Prism template",
    )
    rows, title = prepare(mode, source, ylabel)
    valid(
        p.is_absolute() and str(p).isascii() and not re.search(r'["\r\n]', str(p)),
        "Unsafe output path",
    )
    valid(
        "prism"
        not in subprocess.check_output(["tasklist", "/NH", "/FO", "CSV"])
        .decode(errors="ignore")
        .lower(),
        "Leave existing sessions untouched",
    )
    p.mkdir(parents=True)
    shutil.copyfile(source, p / "input.tsv")
    shutil.copyfile(template, p / "source.pzt")
    with (p / "data.tsv").open("w", newline="") as f:
        csv.writer(f, delimiter="\t").writerows(rows)

    def file(name):
        return '"' + str(p / name) + '"'

    cmds = [
        "Open " + file("source.pzt"),
        "GoTo D 1",
        "ClearTable",
        "Import " + file("data.tsv"),
        "GoTo G 1",
        f'SetAxisTitle Y "{ylabel}"',
    ]
    if title:
        cmds.append(f'SetAxisTitle X "{title}"')
    if mode == "time":
        step = max(1, int(np.ceil(float(rows[-1][0]) / 6)))
        cmds.extend(
            [
                "SetAxisLimits X top " + str(step * 6),
                "SetAxisLimits X bottom 0",
                "SetAxisLimits X interval " + str(step),
            ]
        )
    if mode == "pairs":
        cmds.extend(
            [
                "SetAxisLimits X top 3",
                "SetAxisLimits X bottom 0",
                "SetAxisLimits X interval 1",
            ]
        )
    cmds += (
        [
            "Save " + file("test.prism"),
            "Close",
            "Open " + file("test.prism"),
            "GoTo D 1",
            "ExportTable " + file("out.txt"),
            "GoTo G 1",
        ]
        + [
            "Export" + ext.upper() + " " + file("fig." + ext)
            for ext in ("pdf", "svg", "png")
        ]
        + ["OpenOutput " + file("version.txt"), "WVersion", "CloseOutput", "Close"]
    )
    (p / "run.pzc").write_bytes(("\r\n".join(cmds) + "\r\n").encode("ascii"))
    subprocess.run(
        '"' + str(Path(exe).resolve(strict=True)) + '" @' + file("run.pzc"),
        cwd=p,
        timeout=100,
        check=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    valid(
        "COMPLETE!" in (p / "run.log").read_text(errors="replace"), "Prism incomplete"
    )
    status = verify(p, mode, ylabel)
    status["outcome"] = ylabel
    (p / "caption.txt").write_text(
        ylabel
        + (
            ". Individual observations and geometric means with 95% t intervals in log space."
            if mode == "columns"
            else ". Ordered within-unit observations."
        ),
        encoding="utf8",
    )
    (p / "audit.json").write_text(json.dumps(status, indent=2))
    return status


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for s in ("exe", "template", "source", "mode", "ylabel", "out"):
        parser.add_argument(s)
    print(run(**vars(parser.parse_args())))
