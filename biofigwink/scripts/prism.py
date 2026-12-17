"""GraphPad Prism for Windows. Verify paired or balanced independent columns by reopening it."""

import argparse
import csv
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import re
import subprocess
import xml.etree.ElementTree as ET


def table(path, independent=False):
    raw = Path(path).read_bytes()
    text = raw.decode(
        "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    )
    rows = list(csv.reader(text.splitlines(), delimiter="\t"))
    if independent and rows and all(len(row) == len(rows[0]) for row in rows):
        while len(rows[0]) > 2 and all(not row[-1].strip() for row in rows):
            for row in rows:
                row.pop()
    if (
        len(rows) < 2
        or len(rows[0]) < 2
        or (not independent and len(rows[0]) != 2)
        or any(len(row) != len(rows[0]) for row in rows)
    ):
        raise ValueError(
            "Expected a rectangular TSV with two paired or multiple independent columns."
        )
    if independent and len(rows) < 3:
        raise ValueError("Require at least two observations per independent column")
    if not all(x.strip() and x.isascii() for x in rows[0]) or len(set(rows[0])) != len(
        rows[0]
    ):
        raise ValueError("Supply unique, nonempty ASCII condition labels.")
    try:
        data = [[Decimal(s) for s in row] for row in rows[1:]]
    except InvalidOperation as exc:
        raise ValueError("Observations must be numeric.") from exc
    if not all(v.is_finite() for row in data for v in row):
        raise ValueError("Non-finite observations")
    return rows[0], data


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def scheme_command(scheme):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,62}", scheme):
        raise ValueError(
            "Use the exact ASCII Prism scheme name with no quotes or newlines."
        )
    return f'ApplyColorScheme "{scheme}"'


def verify_page(svg, labels, pairs, contract):
    """Check exported axis text, numeric tick coverage and unapproved static labels."""
    texts = ["".join(t.itertext()).strip() for t in svg.findall(".//{*}text")]
    if not contract:
        return ["Supply a graph contract for axes, units and ranges"]
    axis = contract["value_axis"]
    ticks = contract["ticks"]
    if not axis.strip() or len(set(ticks)) < 2:
        raise ValueError("Expected a labelled value axis and printed tick range")
    extra = set(contract.get("context", []))
    wanted = set(labels) | {axis} | set(ticks) | extra
    alerts = []
    if wanted - set(texts):
        alerts.append("Missing graph text: " + ", ".join(sorted(wanted - set(texts))))
    values = [float(x) for row in pairs for x in row]
    tick_values = [float(x.replace("−", "-")) for x in ticks]
    if not all(map(math.isfinite, tick_values)):
        raise ValueError("Nonfinite tick labels")
    if not values or min(values) < min(tick_values) or max(values) > max(tick_values):
        alerts.append("Data extend beyond verified value-axis ticks")
    if any(t and t not in wanted for t in texts):
        alerts.append("Unapproved template labels, numbers or statistics")
    if texts.count(axis) != 1:
        alerts.append("Value axis needs a unique title including units")
    return alerts


def run(
    exe,
    project,
    dest,
    source=None,
    graph=1,
    sheet=1,
    scheme=None,
    independent=False,
    contract=None,
):
    if contract is not None:
        if not source:
            raise ValueError("Graph contract requires source data")
        contract = json.loads(Path(contract).read_text(encoding="utf-8-sig"))
    if os.name != "nt":
        raise OSError("Prism automation requires Windows")
    exe, project = [Path(x).resolve(strict=True) for x in (exe, project)]
    dest = Path(dest).resolve()
    if not str(dest).isascii() or any(c in str(dest) for c in '"\r\n%'):
        raise ValueError("Use a simple ASCII output folder.")
    if project.suffix.lower() not in (".pzfx", ".pzf", ".prism", ".pzt"):
        raise ValueError("Expected an existing Prism project or template.")
    if min(sheet, graph) < 1 or not all(type(i) == int for i in (graph, sheet)):
        raise ValueError("Use positive integer indices.")
    tasks = subprocess.check_output(
        ["tasklist.exe", "/FO", "CSV", "/NH"], creationflags=subprocess.CREATE_NO_WINDOW
    )
    if any(x.lower().startswith(b'"prism') for x in tasks.splitlines()):
        raise RuntimeError("Prism is already open. Preserve the existing session.")
    before = digest(project)
    if source:
        labels, pairs = table(source, independent)
    dest.mkdir(parents=True, exist_ok=False)
    staged = dest / ("source" + project.suffix)
    shutil.copyfile(project, staged)
    lines = [f'Open "{staged}"']
    saved = dest / "figure.prism"
    if contract and contract.get("set_titles"):
        axis = contract["value_axis"]
        if not re.fullmatch(r"[A-Za-z0-9 ()/.,+_-]{1,72}", axis):
            raise ValueError("Unsafe axis")
        lines.extend(
            [f"GoTo G {graph}", f'SetAxisTitle Y "{axis}"', 'SetGraphTitle ""']
        )
    if scheme:
        scheme_command(scheme)
    if source:
        matrix = dest / "input.tsv"
        shutil.copyfile(source, matrix)
        lines += [f"GoTo D {sheet}", "ClearTable", f'Import "{matrix}"']
    if contract and contract.get("set_titles"):
        axis = contract["value_axis"]
        if not re.fullmatch(r"[A-Za-z0-9 ()/.,+_-]{1,72}", axis):
            raise ValueError("Unsafe axis")
        lines.extend(
            [f"GoTo G {graph}", f'SetAxisTitle Y "{axis}"', 'SetGraphTitle ""']
        )
    if scheme:
        lines.extend([f"GoTo G {graph}", scheme_command(scheme)])
    if source or scheme:
        lines.extend([f'Save "{saved}"', "Close", f'Open "{saved}"'])
    if source:
        lines.extend([f"GoTo D {sheet}", f'ExportTable "{dest / "readback.txt"}"'])
    lines.append(f"GoTo G {graph}")
    for ext in ("svg", "png", "pdf"):
        lines.append(f'Export{ext.upper()} "{dest / ("figure." + ext)}"')
    lines += [
        f'OpenOutput "{dest / "version.txt"}"',
        "WVersion",
        "CloseOutput",
        "Close",
    ]
    script = dest / "run.pzc"
    script.write_bytes(("\r\n".join(lines) + "\r\n").encode("ascii"))
    with (dest / "status.txt").open("w", encoding="ascii") as log:
        proc = subprocess.Popen(
            f'"{exe}" @"{script}"', cwd=dest, creationflags=subprocess.CREATE_NO_WINDOW
        )
        log.write(f"PID {proc.pid}\n")
        log.flush()
        try:
            code = proc.wait(timeout=60)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(
                f"Check Prism PID {proc.pid} and {dest}. No processes were killed."
            ) from exc
    if code or "COMPLETE! No Errors." not in (dest / "run.log").read_text(
        errors="replace"
    ):
        raise RuntimeError(f"Check {dest / 'run.log'}")
    if digest(project) != before:
        raise RuntimeError("Original project changed during processing.")
    if source and table(dest / "readback.txt", independent) != (labels, pairs):
        raise ValueError("Readback mismatch. Reject this output.")
    svg = ET.parse(dest / "figure.svg").getroot()
    if not svg.tag.endswith("}svg") or not list(svg.findall(".//{*}path")):
        raise ValueError("No vector paths exported")
    for suffix, magic in (("png", b"\x89PNG"), ("pdf", b"%PDF-")):
        if not (dest / ("figure." + suffix)).read_bytes().startswith(magic):
            raise ValueError(f"Check exported {suffix}")
    texts = ["".join(t.itertext()).strip() for t in svg.findall(".//{*}text")]
    alerts = []
    if contract is not None:
        alerts.extend(verify_page(svg, labels, pairs, contract))
    elif source:
        alerts.append("Graph units and range not certified without a contract")
        if not set(labels) <= set(texts):
            alerts.append("Check condition headers on the graph")
        if any(x and x not in labels and re.search("[A-Za-z]", x) for x in texts):
            alerts.append(
                "Inspect static template labels and embedded statistics before using the graph"
            )
    report = dict(
        graph_status="hold_for_template_review" if alerts else "inspect_graph",
        template_warnings=alerts,
        requested_scheme=scheme,
        template_sha256=before,
        graph=graph,
        sheet=sheet,
        prism=(dest / "version.txt").read_text(errors="replace").strip(),
        verified_pairs=len(pairs) if source and not independent else None,
        verified_group_sizes=dict.fromkeys(labels, len(pairs))
        if source and independent
        else None,
        input_sha256=digest(Path(source)) if source else None,
        labels=["".join(t.itertext()).strip() for t in svg.findall(".//{*}text")],
        visual_review="pending: inspect template annotations, units, scale, clipping and geometry",
    )
    (dest / "audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("exe", "project", "dest"):
        p.add_argument("--" + name, required=True)
    p.add_argument(
        "--contract", help="JSON value_axis, ticks and optional approved context"
    )
    p.add_argument("--scheme", help="Optional installed Prism color scheme")
    p.add_argument(
        "--independent",
        action="store_true",
        help="Balanced independent columns in a matching column template",
    )
    p.add_argument(
        "--source",
        help="Paired or balanced independent columns with ASCII condition headers in TSV format",
    )
    for key in ("sheet", "graph"):
        p.add_argument("--" + key, type=int, default=1)
    print(json.dumps(run(**vars(p.parse_args())), indent=2))
