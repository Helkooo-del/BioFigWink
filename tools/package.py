"""Rebuild portable and skill ZIP files from tracked HEAD blobs only."""

import argparse
import hashlib
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def package(destination):
    destination.mkdir(exist_ok=True, parents=True)
    checks = []
    for kind, directory in (("skill", "biofigwink"), ("portable", "portable")):
        names = (
            git("ls-tree", "-r", "--name-only", "HEAD", "--", directory, "LICENSE")
            .decode()
            .splitlines()
        )
        if (
            f"{directory}/" + ("SKILL.md" if kind == "skill" else "README.md")
            not in names
        ):
            raise ValueError("Missing entry point")
        target = destination / f"BioFigWink-3.0.0-alpha.1-{kind}.zip"
        with zipfile.ZipFile(target, "w") as archive:
            for path in sorted(names):
                info = zipfile.ZipInfo(
                    path if path != "LICENSE" else f"{directory}/LICENSE"
                )
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(
                    info,
                    git("show", "HEAD:" + path),
                    compress_type=zipfile.ZIP_DEFLATED,
                    compresslevel=9,
                )
        with zipfile.ZipFile(target) as archive:
            if archive.testzip() is not None:
                raise ValueError("Broken ZIP")
        checks.append(
            f"{hashlib.sha256(target.read_bytes()).hexdigest()}  {target.name}"
        )
    (destination / "SHA256SUMS.txt").write_bytes(("\n".join(checks) + "\n").encode())
    print("\n".join(checks))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    package(parser.parse_args().destination)
