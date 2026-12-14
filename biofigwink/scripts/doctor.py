"""Offline self-check. No network access, external model launch or file changes."""

import argparse
from importlib import metadata
import json
from pathlib import Path
import platform
import sys


def inspect(chinese=False):
    packages = {}
    for key in ("matplotlib", "numpy", "Pillow", "pypdf", "colorspacious"):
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
        python=platform.python_version(),
        system=platform.system(),
        packages=packages,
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
