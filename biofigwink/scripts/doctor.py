"""Offline self-check. No network access, external model launch or file changes."""

import argparse
from importlib import metadata
import json
from pathlib import Path
import platform
import shutil, os
import sys


def adapters():
    bins = {
        "matlab": "matlab",
        "prism": "prism_EN_10.exe",
        "origin": "Origin64.exe",
        "rscript": "Rscript",
        "seurat": "Rscript",
        "pymol": "pymol",
        "fiji": "ImageJ-win64.exe",
        "imagej": "ij.jar",
        "bioformats": "bioformats_package.jar",
        "qupath": "QuPath",
    }
    result = {}
    for k, v in bins.items():
        hit = os.environ.get("BFW_" + k.upper()) or shutil.which(v)
        if not hit and platform.system() == "Windows":
            candidate = {
                "prism": "D:/Prism10/prism_EN_10.exe",
                "pymol": "D:/PYMOL/python.exe",
                "imagej": "D:/ij154-win-java8/ImageJ/ij.jar",
            }.get(k)
            if candidate and Path(candidate).is_file():
                hit = candidate
        if not hit and k in ("rscript","seurat") and platform.system() == "Windows":
            hit = next(
                iter(
                    sorted(
                        Path("C:/Program Files/R").glob("R-*/bin/Rscript.exe"),
                        reverse=True,
                    )
                ),
                None,
            )
        result[k] = dict(
            path=str(hit) if hit and Path(hit).is_file() else None,
            status="not launched",
            version="unverified",
        )
    for pkg in (
        "flowkit",
        "scanpy",
        "resvg-py",
        "PyMuPDF",
        "originpro",
        "matlabengine",
        "jpype1",
    ):
        try:
            result[pkg] = dict(version=metadata.version(pkg), status="package present")
        except metadata.PackageNotFoundError:
            result[pkg] = dict(status="package not detected")
    return result


def inspect(chinese=False):
    packages = {}
    for key in (
        "matplotlib",
        "numpy",
        "Pillow",
        "pypdf",
        "PyMuPDF",
        "colorspacious",
        "pandas",
        "scipy",
    ):
        try:
            packages[key] = metadata.version(key)
        except metadata.PackageNotFoundError:
            packages[key] = None
    fonts = {}
    for name in ["Arial"] + (["SimSun"] if chinese else []):
        try:
            from matplotlib.font_manager import FontProperties, findfont

            fonts[name] = bool(
                findfont(FontProperties(family=name), fallback_to_default=False)
            )
        except (ValueError, ImportError):
            fonts[name] = False
    ready = False
    failure = None
    if all(packages.values()):
        try:
            if __package__:
                from . import render
            else:
                import render
            ready = bool(
                render.DRAW
                and render.VIEWS
                and (
                    Path(__file__).resolve().parents[1] / "references/panels.json"
                ).is_file()
            )
        except Exception as exc:
            failure = type(exc).__name__
    return dict(
        skill_version="5.0.0",
        python=platform.python_version(),
        system=platform.system(),
        packages=packages,
        adapters=adapters(),
        fonts=fonts,
        engine_import=ready,
        error=failure,
        ready=ready and all(fonts.values()) and sys.version_info >= (3, 11),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--chinese", action="store_true")
    report = inspect(p.parse_args().chinese)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["ready"] else 1)
