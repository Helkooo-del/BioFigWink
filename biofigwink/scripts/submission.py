"""Create a local submission workspace. Keep source data separate from files for sharing."""

from pathlib import Path
import argparse
import shutil
import tempfile
import json
import hashlib
from pypdf import PdfReader
from PIL import Image
from xml.etree import ElementTree as ET

if __package__:
    from .figure_check import audit, SOURCES
else:
    from figure_check import audit, SOURCES


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def inspect_pdf(pdf):
    page = PdfReader(pdf).pages[0]
    fonts = []
    for item in (
        page["/Resources"].get_object().get("/Font", {}).get_object().values()
        if "/Font" in page["/Resources"]
        else []
    ):
        obj = item.get_object()
        desc = obj.get("/DescendantFonts", [obj])[0].get_object().get("/FontDescriptor")
        fonts.append(
            dict(
                name=str(obj.get("/BaseFont")),
                kind=str(obj.get("/Subtype")),
                embedded=bool(
                    desc
                    and any(
                        k in desc.get_object()
                        for k in ("/FontFile", "/FontFile2", "/FontFile3")
                    )
                ),
            )
        )
    return dict(fonts=fonts, text=bool(page.extract_text().strip()))


def packet(panel, out, journal, stage, article="research", previous=None):
    panel = Path(panel).resolve()
    out = Path(out).resolve()
    if out.exists() or out.is_relative_to(panel):
        raise ValueError("Choose a fresh sibling destination")
    if article != "research":
        raise ValueError("No journal profile for this manuscript type")
    if stage == "revision" and previous is None:
        raise ValueError("Select the prior panel for comparison")
    files = [
        "figure.png",
        "figure.svg",
        "figure.pdf",
        "caption.txt",
        "alt.txt",
        "result.json",
        "decision.json",
        "source/request.json",
    ]
    if any(
        t.is_symlink() or not t.resolve().is_relative_to(panel)
        for t in panel.rglob("*")
    ):
        raise ValueError("Linked input")
    for name in files:
        if not (panel / name).is_file() or not (panel / name).stat().st_size:
            raise ValueError("Missing " + name)

    def read(name):
        return json.loads((panel / name).read_text(encoding="utf8"))

    j = read("decision.json")
    r = read("result.json")
    refs = read("source/request.json")
    if refs["source"] != j["source"] or j["source"] not in (
        panel / "caption.txt"
    ).read_text(encoding="utf8"):
        raise ValueError("Source attribution mismatch")
    for k, name in j["files"].items():
        src = (panel / "source" / name).resolve()
        if (
            not src.is_relative_to(panel / "source")
            or digest(src) != j["observations"][k]["sha256"]
            or digest(src) != r["inputs"][name]
        ):
            raise ValueError("Source drift")
    svg = ET.parse(panel / "figure.svg")
    labels = ["".join(t.itertext()) for t in svg.findall(".//{*}text")]
    if labels != r["objects"]["svg_labels"]:
        raise ValueError("Unreviewed SVG label edits")
    report = audit(panel, journal, stage, article)
    pdf = inspect_pdf(panel / "figure.pdf")
    hold = list(r["flags"])
    if r["objects"]["crosscheck"]["unresolved_groups"]:
        hold.append("unresolved vector group")
    if not all(t["embedded"] and t["kind"] != "/Type3" for t in pdf["fonts"]):
        hold.append("font embedding")
    if labels and not pdf["text"]:
        hold.append("PDF text outlined or missing")
    if report["export_dpi"] < 299:
        hold.append("export resolution")
    if abs(report["size_mm"][0] - j["width_mm"]) > 0.2:
        hold.append("placed width")
    for check in report["automated"]:
        if not all(check.values()):
            hold.append(check)
    if r["objects"]["crosscheck"]["unmatched_text"]:
        hold.append("check PDF labels")
    stage_checks = {
        "initial": ["figure order in manuscript", "caption and citation placement"],
        "revision": [
            "response letter cross-references",
            "review altered sources and estimates",
        ],
        "production": [
            "native artwork and layer editability",
            "placed source resolution",
            "publisher proofs",
        ],
    }
    title_checks = {
        "nature": [
            "Check panel letters separately from body text",
            "Inspect photographic sources at placed size",
        ],
        "science": [
            "Check live instructions for the selected Science article and stage"
        ],
        "cell": [
            "Confirm Cell-specific artwork and graphical abstract policy directly with publisher"
        ],
    }
    report.update(
        stage_checks=stage_checks[stage] + title_checks[journal],
        pdf=pdf,
        technical_holds=hold,
        guide_access="partial numeric checks"
        if journal == "nature" and stage == "production"
        else "current stage criteria unverified",
        source=SOURCES[journal],
        checked_on="2026-12-17",
        status="technical hold" if hold else "await journal and author review",
    )
    if report["guide_access"].endswith("unverified"):
        report["reviewed"] = None
    out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as root:
        p = Path(root) / "packet"
        share = p / "review"
        share.mkdir(parents=True)
        for name in ["figure.pdf", "caption.txt", "alt.txt", "figure.png"] + (
            ["figure.svg"] if stage == "production" else []
        ):
            shutil.copyfile(panel / name, share / name)
        private = p / "local-only"
        shutil.copytree(panel, private)
        if stage == "revision":
            before = Path(previous).resolve()
            changes = {
                name: dict(prior=digest(before / name), now=digest(panel / name))
                for name in files
                if digest(before / name) != digest(panel / name)
            }
            report["revision"] = changes
            for name in ["caption.txt", "figure.png"]:
                shutil.copyfile(before / name, private / ("prior-" + name))
        with Image.open(share / "figure.png") as im:
            if min(im.size) < 2:
                raise ValueError("Invalid render")
            im.verify()
        (p / "audit.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8"
        )
        checks = {
            x.relative_to(p).as_posix(): digest(x)
            for x in sorted(p.rglob("*"))
            if x.is_file()
        }
        (p / "manifest.json").write_text(json.dumps(checks, indent=2), encoding="utf8")
        validate(p)
        p.rename(out)
    return report


def validate(folder):
    p = Path(folder)
    expected = json.loads((p / "manifest.json").read_text(encoding="utf8"))
    if {
        t.relative_to(p).as_posix(): digest(t)
        for t in p.rglob("*")
        if t.is_file() and t != p / "manifest.json"
    } != expected:
        raise ValueError("Packet contents changed")
    return True


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for n in ["panel", "out", "journal", "stage"]:
        ap.add_argument(n)
    ap.add_argument("--previous")
    print(packet(**vars(ap.parse_args()))["status"])
