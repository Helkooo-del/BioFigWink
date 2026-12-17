"""Read one explicit, lossless grayscale plane in Bio-Formats and check raw samples independently."""

import hashlib, json, argparse
from pathlib import Path
import numpy as np
from PIL import Image


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check(source, meta, plane):
    if digest(source) != meta["sha256"]:
        raise ValueError("Source changed")
    with Image.open(source) as im:
        if getattr(im, "n_frames", 1) != 1 or im.mode not in (
            "L",
            "I;16",
            "I;16B",
            "I;16L",
        ):
            raise ValueError("Use a single grayscale plane")
        expected = np.array(im)
    if tuple(meta[k] for k in ("series", "z", "c", "t")) != (1, 1, 1, 1):
        raise ValueError("Ambiguous plane")
    if (
        plane.shape != (meta["height"], meta["width"])
        or plane.dtype.itemsize != expected.dtype.itemsize
        or not np.array_equal(expected, plane)
    ):
        raise ValueError("Sample mismatch")
    return True


def run(jvm, jar, source, out):
    import jpype

    if (
        digest(jar)
        != "41901379a6dd7e098d8a669929ba4c2c2409e7f9a8ae6f2b66682e2c62310f8b"
    ):
        raise ValueError("Select the verified Bio-Formats 8.3.0 package")
    source = source.resolve(strict=True)
    if source.suffix.lower() not in (".png", ".tif", ".tiff"):
        raise ValueError("Use PNG or TIFF")
    out = out.resolve()
    out.mkdir(parents=True)
    before = digest(source)
    jpype.startJVM(
        str(jvm.resolve(strict=True)),
        "-Djava.awt.headless=true",
        "-Duser.home=" + str(out),
        classpath=[str(jar.resolve())],
    )
    J = jpype.JClass
    J("loci.common.DebugTools").setRootLevel("ERROR")
    fmt = J("loci.formats.FormatTools")
    reader = J("loci.formats.ImageReader")()
    store = J("loci.formats.MetadataTools").createOMEXMLMetadata()
    try:
        reader.setMetadataStore(store)
        reader.setId(str(source))
        meta = dict(
            version=str(fmt.VERSION),
            jar=digest(jar),
            sha256=before,
            series=reader.getSeriesCount(),
            z=reader.getSizeZ(),
            c=reader.getSizeC(),
            t=reader.getSizeT(),
            height=reader.getSizeY(),
            width=reader.getSizeX(),
            bits=reader.getBitsPerPixel(),
            format=str(reader.getFormat()),
            pixel_type=str(fmt.getPixelTypeString(reader.getPixelType())),
            little_endian=bool(reader.isLittleEndian()),
        )
        if (
            reader.isRGB()
            or reader.isIndexed()
            or reader.getImageCount() != 1
            or meta["series"] != 1
            or meta["pixel_type"] not in ("uint8", "uint16")
        ):
            raise ValueError("Requires a reviewed series and channel mapping")
        for axis in "XY":
            size = getattr(store, "getPixelsPhysicalSize" + axis)(0)
            meta["physical_" + axis] = (
                None
                if size is None
                else dict(
                    value=float(size.value().doubleValue()),
                    unit=str(size.unit().getSymbol()),
                )
            )
        raw = bytes(reader.openBytes(0))
        dtype = ("<" if meta["little_endian"] else ">") + (
            "u1" if meta["pixel_type"] == "uint8" else "u2"
        )
        plane = np.frombuffer(raw, dtype=dtype).reshape(meta["height"], meta["width"])
        meta["exact"] = check(source, meta, plane)
        meta["pixel_digest"] = hashlib.sha256(raw).hexdigest()
        meta["scale_bar"] = "Only after source calibration is independently confirmed"
        (out / "plane.json").write_text(json.dumps(meta, indent=2), encoding="utf8")
    finally:
        reader.close()
        jpype.shutdownJVM()
    return json.loads((out / "plane.json").read_text(encoding="utf8"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for s in ("jvm", "jar", "source", "out"):
        ap.add_argument(s, type=Path)
    print(run(**vars(ap.parse_args())))
