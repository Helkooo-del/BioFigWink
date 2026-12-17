"""Run a new ImageJ 1.x JVM per crop. Preserve native samples and recheck independently."""

from pathlib import Path
import sys
import subprocess
import json
import argparse

if __package__:
    from .source_bridge import microscopy, check_crop, sha, save
else:
    from source_bridge import microscopy, check_crop, sha, save


def crop(jvm, jar, p):
    import jpype

    jpype.startJVM(
        str(jvm),
        "-Djava.awt.headless=true",
        "-Duser.home=" + str(p),
        classpath=[str(jar)],
    )
    IJ = jpype.JClass("ij.IJ")
    src = IJ.openImage(str(next(p.glob("plane.*"))))
    a, b, c, d = json.loads((p / "crop.json").read_text(encoding="utf8"))["details"][
        "data"
    ]["box"]
    processor = src.getProcessor()
    processor.setRoi(a, b, c - a, d - b)
    tile = jpype.JClass("ij.ImagePlus")("region", processor.crop())
    if not jpype.JClass("ij.io.FileSaver")(tile).saveAsTiff(str(p / "crop.tif")):
        raise ValueError("ImageJ did not save the crop")
    print("ImageJ " + str(IJ.getVersion()))
    jpype.shutdownJVM()


def run(jvm, jar, source, spec, out):
    jvm = Path(jvm).resolve(strict=True)
    jar = Path(jar).resolve(strict=True)
    root = Path(out).resolve()
    if root.exists():
        raise FileExistsError(root)
    results = []
    for name in ["first", "replay"]:
        p = root / name
        microscopy(Path(source), spec, p)
        args = [sys.executable, __file__, "--crop", str(jvm), str(jar), str(p)]
        r = subprocess.run(
            args,
            cwd=p,
            capture_output=True,
            timeout=90,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        (p / "log.txt").write_bytes(r.stdout + r.stderr)
        r.check_returncode()
        if not (p / "crop.tif").exists():
            raise RuntimeError("See " + str(p / "log.txt"))
        results.append(
            dict(
                **check_crop(p),
                version=r.stdout.decode(errors="replace").strip(),
                hash=sha(p / "crop.tif"),
            )
        )
    audit = dict(
        engine="ImageJ 1.x",
        jar=sha(jar),
        source=sha(source),
        outputs=results,
        scope="Single lossless plane only. No Bio-Formats or Fiji claim.",
    )
    save(root / "audit.json", audit)
    return audit


if __name__ == "__main__":
    if sys.argv[1] == "--crop":
        crop(*map(Path, sys.argv[2:]))
        sys.exit(0)
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ["jvm", "jar", "source", "spec", "out"]:
        parser.add_argument(k, type=Path)
    a = parser.parse_args()
    print(
        run(
            a.jvm,
            a.jar,
            a.source,
            json.loads(a.spec.read_text(encoding="utf-8-sig")),
            a.out,
        )
    )
