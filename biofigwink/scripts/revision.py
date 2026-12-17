"""Map external SVG edits without executing content or overwriting verified assets."""

from pathlib import Path
from xml.etree import ElementTree as ET
import argparse
import hashlib
import json
import csv
import re
import shutil
import tempfile

if __package__:
    from .manuscript import verify, read, sha
else:
    from manuscript import verify, read, sha


def scene(path):
    s = path.read_bytes()
    if len(s) > 50_000_000 or b"<!ENTITY" in s.upper():
        raise ValueError("Unsupported entity or size")
    root = ET.fromstring(s)
    if root.tag.split("}")[-1] != "svg":
        raise ValueError("Expected SVG")
    items = {}

    def record(node, name):
        tag = node.tag.split("}")[-1]
        if tag in (
            "script",
            "foreignObject",
            "animate",
            "set",
            "iframe",
            "object",
            "embed",
            "animateTransform",
        ):
            raise ValueError("Active element")
        for attr, val in node.attrib.items():
            key = attr.split("}")[-1].lower()
            if key.startswith("on") or (
                key == "href"
                and not val.startswith(
                    ("#", "data:image/png;base64,", "data:image/jpeg;base64,")
                )
            ):
                raise ValueError("Active link")
        if any(
            re.search(r"@import|url\(\s*[^#]", t, re.I)
            for t in list(node.attrib.values())
            + ([node.text or ""] if tag == "style" else [])
        ):
            raise ValueError("External reference")
        ident = node.get("id")
        if ident:
            name = "#" + ident
        if name in items:
            raise ValueError("Duplicate object ID")
        txt = (node.text or "").strip()
        items[name] = dict(
            tag=tag,
            attrs={
                k: hashlib.sha256(v.encode()).hexdigest() if len(v) > 180 else v
                for k, v in node.attrib.items()
            },
            text=txt
            if tag in ("text", "tspan", "title", "desc")
            else hashlib.sha256(txt.encode()).hexdigest(),
            tail=(node.tail or "").strip(),
            children=[x.get("id", x.tag) for x in node],
        )
        for n, x in enumerate(node):
            record(x, f"{name}/{n}")

    record(root, "root")
    return items


def compare(snapshot, panel, edited, out):
    snapshot = Path(snapshot)
    lock = verify(snapshot)
    out = Path(out).resolve()
    if (
        panel not in lock["ids"]
        or out.exists()
        or out.is_relative_to(snapshot.resolve())
    ):
        raise ValueError("Expected a known panel and fresh external destination")
    original = snapshot / panel / "figure.svg"
    edited = Path(edited)
    out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        p = Path(tmp) / "review"
        p.mkdir()
        for f, n in [(original, "prior"), (edited, "proposed")]:
            shutil.copyfile(f, p / (n + ".svg.txt"))
        verify(snapshot)
        before, after = [scene(p / (x + ".svg.txt")) for x in ("prior", "proposed")]
        rows = []
        for key in sorted(before.keys() | after.keys()):
            a, b = before.get(key, {}), after.get(key, {})
            if a == b:
                continue
            fields = [t for t in sorted(a.keys() | b.keys()) if a.get(t) != b.get(t)]
            reason = "unmapped"
            if a and b:
                if fields == ["text"] and a["tag"] in ("text", "tspan"):
                    reason = (
                        "numeric label"
                        if re.findall(r"[-+]?\d*\.?\d+", a["text"])
                        != re.findall(r"[-+]?\d*\.?\d+", b["text"])
                        else "wording"
                    )
                elif (
                    fields == ["attrs"]
                    and a["attrs"].keys() == b["attrs"].keys()
                    and all(
                        k in ("font-family", "font-size", "font-weight")
                        or v == b["attrs"][k]
                        for k, v in a["attrs"].items()
                    )
                ):
                    reason = "typography"
                else:
                    reason = "geometry, style, data or structure"
            rows.append(
                dict(
                    object=key,
                    fields=fields,
                    before={t: a.get(t) for t in fields},
                    after={t: b.get(t) for t in fields},
                    review=reason,
                )
            )
        report = dict(
            panel=panel,
            project=sha(snapshot / "lock.json"),
            original=sha(original),
            incoming=sha(p / "proposed.svg.txt"),
            changes=rows,
            status="hold for author review" if rows else "no mapped changes",
            applied=False,
        )
        (p / "review.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8"
        )
        p.rename(out)
        return report


def dependencies(stage, spec, changes):
    graph = {}
    with (stage / "response.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "Panel",
                "Action",
                "Changed measurements or layout",
                "Figures",
                "Manuscript references",
                "Author response",
            ]
        )
        for key, j in spec["panels"].items():
            panel = stage / key
            result = read(panel / "result.json")
            figures = [
                n
                for n, rows in spec.get("sheets", {}).items()
                if any(key in row for row in rows)
            ]
            refs = spec.get("citations", {}).get(key, [])
            data = j.get("data", {})
            m = result["metrics"]
            graph[key] = dict(
                inputs=result.get("inputs"),
                columns=data,
                units=data.get("unit"),
                exports={x.name: sha(x) for x in panel.iterdir() if x.is_file()},
                figures=figures,
                references=refs,
                objects=list(m.get("print", {}).get("marks", {})),
                caption=sha(panel / "caption.txt"),
            )
            w.writerow(
                [
                    key,
                    "rebuilt" if key in changes["rebuilt"] else "reused",
                    ",".join(changes["diff"].get(key, {}).get("changed_fields", [])),
                    ",".join(figures),
                    json.dumps(refs, ensure_ascii=False),
                    "",
                ]
            )
        for key in changes["removed"]:
            w.writerow([key, "removed", "", "", "", ""])
    (stage / "dependencies.json").write_text(
        json.dumps(graph, ensure_ascii=False, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    for key in ("snapshot", "panel", "edited", "out"):
        a.add_argument(key)
    print(compare(**vars(a.parse_args()))["status"])
