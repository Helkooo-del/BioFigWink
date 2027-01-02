"""Build the published archives from one tracked commit and verify all members."""
import argparse
import hashlib
import io
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def package(destination):
    destination.mkdir(exist_ok=True, parents=True)
    commit = git("rev-parse", "HEAD").decode().strip()
    raw = git("archive", "--format=zip", commit)
    checks = []
    with zipfile.ZipFile(io.BytesIO(raw)) as source:
        def read(path):
            return source.read(path).decode("utf-8")

        version = re.search(r'^  version: "(\d+\.\d+\.\d+)"$', read("biofigwink/SKILL.md"), re.M)[1]
        name = f"BioFigWink-{version}"
        groups = {
            "skill": ("biofigwink", "SKILL.md"),
            "portable": ("portable", "README.md"),
            "Figures": ("examples/v5", "README.md"),
            "source": ("", "README.md"),
        }
        for file in ("README.md", "README.zh-CN.md"):
            for kind in groups:
                if f"releases/download/v{version}/{name}-{kind}.zip" not in read(file):
                    raise ValueError(f"Incorrect download in {file} for {kind}")
        for lang in ("zh", "en"):
            for kind in ("Universal", "Lite"):
                if f"BioFigWink {version}" not in read(f"portable/BioFigWink-{kind}.{lang}.md"):
                    raise ValueError("Portable version mismatch")
        for kind, (directory, entry) in groups.items():
            target = destination / f"{name}-{kind}.zip"
            prefix = directory + "/" if directory else ""
            root = name + "/" if not directory else ""
            if prefix + entry not in source.namelist():
                raise ValueError("Missing entry point")
            with zipfile.ZipFile(target, "w") as archive:
                for path in sorted(source.namelist()):
                    if path.endswith("/") or (not path.startswith(prefix) and path != "LICENSE"):
                        continue
                    dst = root + (prefix + "LICENSE" if path == "LICENSE" else path)
                    info = zipfile.ZipInfo(dst)
                    info.create_system = 3
                    info.external_attr = source.getinfo(path).external_attr
                    archive.writestr(info, source.read(path), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(target) as archive:
                if archive.testzip() is not None or len(set(archive.namelist())) != len(archive.namelist()):
                    raise ValueError("Invalid ZIP")
                if root + prefix + entry not in archive.namelist():
                    raise ValueError("Missing packaged entry point")
            checks.append(f"{hashlib.sha256(target.read_bytes()).hexdigest()}  {target.name}")
    (destination / "SHA256SUMS.txt").write_bytes(("\n".join(checks) + "\n").encode())
    print("\n".join(checks))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    package(parser.parse_args().destination)
