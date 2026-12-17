"""Typed handoffs for isolated optional environments, never enter a user session."""

from pathlib import Path
import numpy as np
import re, shutil, json, argparse

if __package__:
    from . import matlab_bridge, origin_bridge
    from .studio import save, local, require, sha
else:
    import matlab_bridge, origin_bridge
    from studio import save, local, require, sha


def signal_mode(prompt):
    def match(t):
        return re.search(t, prompt, re.I)

    if match("topograph|spatial|电极分布|头皮|空间分布"):
        return "topography"
    if match("时频|频率.*随.*时间|spectrogram|time.frequency"):
        return "timefrequency"
    if match("频谱|功率|频段|频带|spectrum|power|band|PSD"):
        return "spectrum"
    if match("扫描|伏安|回扫|电位|cyclic|voltamm"):
        return "cycle"
    if match("标准|标定|校准|calibrat|standard"):
        return "calibration"
    if match("信号|波形|时间|变化|记录|时程|trace|time|waveform|signal|recording"):
        return "trace"
    raise ValueError("Identify the measured quantity and comparison")


def signal(path, spec, out, execute=False):
    d = spec["data"].copy()
    mode = signal_mode(spec["prompt"])
    require("mode" not in d, "Do not prescribe a mode")
    if mode == "topography":
        return spatial(path, spec, out)
    a = matlab_bridge.load(path, d)
    if d.get("header_rows") == 1:
        import csv

        with path.open(encoding="utf-8-sig") as f:
            headers = next(csv.reader(f))
        require(
            headers == [d["index"], *d["names"]], "Channel order differs from header"
        )
    d.update(mode=mode, width_mm=spec.get("width_mm", 120), source=spec["source"])
    if mode in ("spectrum", "timefrequency"):
        require(
            d.get("reference") and d.get("unit") and d.get("time_unit") == "s",
            "Provide original reference, amplitude unit and seconds",
        )
        d["power"] = "PSD (" + d["unit"] + "^2/Hz)"
        d["xlabel"], d["ylabel"] = (
            ("Frequency (Hz)", d["power"])
            if mode == "spectrum"
            else ("Time (s)", "Frequency (Hz)")
        )
        d.pop("event_times", None)
        d["caption"] = (
            f"{d['reference']}. Periodic Hann, {d['window']} samples, 50% overlap. Mean removed per window."
        )
    else:
        d["caption"] = (
            d.get("reference", "Acquisition order")
            + ". Values are displayed without interpolation."
        )
    if spec.get("backend") == "origin":
        require(
            mode in ("trace", "cycle", "calibration") and not execute,
            "Origin handoff supports XY values. Use origin_bridge run in a configured environment.",
        )
        require(
            not d.get("event_times"), "Origin XY adapter cannot preserve event lines"
        )
        require(len(d["names"]) <= 3, "Provide a project palette for larger arrays")
        job = dict(
            kind="line" if mode == "trace" else "scatter",
            columns=[d.get("index", "X"), *d["names"]],
            xlabel=d["xlabel"],
            ylabel=d["ylabel"],
            source=d["source"],
            caption=d["caption"],
            colors=["#2F6190", "#B64762", "#157C64"][: len(d["names"])],
            max_gap=d.get("gap"),
        )
        require(
            mode != "cycle",
            "Do not sort voltammetry. Use MATLAB for a connected bidirectional sweep.",
        )
        origin_bridge.validate(job, a)
        out.mkdir(parents=True, exist_ok=False)
        return origin_bridge.write_package(job, a, out, sha(path))
    require(spec.get("backend", "matlab") == "matlab", "Unknown native signal backend")
    return matlab_bridge.run(a, d, out) if execute else matlab_bridge.prepare(a, d, out)


def spatial(path, spec, out):
    import pandas as pd

    d = spec["data"]
    require(
        spec.get("backend", "matlab") == "matlab"
        and d["reference"]
        and d["unit"]
        and d["projection"],
        "Require electrode coordinate convention and reference",
    )
    df = pd.read_csv(path)
    require(
        list(df.columns) == ["channel", "x", "y", "value"]
        and df.channel.tolist() == d["names"]
        and df.channel.is_unique
        and not df.duplicated(["x", "y"]).any(),
        "Supply the correct electrode order and coordinates",
    )
    require(np.isfinite(df.iloc[:, 1:].to_numpy(float)).all(), "Nonfinite electrode")
    out.mkdir(exist_ok=False, parents=True)
    shutil.copyfile(path, out / "electrodes.csv")
    save(out / "metadata.json", spec)
    (out / "electrodes.m").write_text(
        """t=readtable('electrodes.csv','TextType','string');
s=jsondecode(fileread('metadata.json'));
f=figure('Visible','off','Color','w');
scatter(t.x,t.y,55,t.value,'filled');axis equal; box off;
text(t.x,t.y,t.channel,'VerticalAlignment','bottom','Interpreter','none')
cb=colorbar;cb.Title.String=s.data.unit;cb.Title.Interpreter='none';
savefig(f,'map.fig');exportgraphics(f,'map.png','Resolution',450)
close(f)
""",
        encoding="utf8",
    )
    return dict(state="prepared", electrodes=len(df), interpolation=False)


def microscopy(path, spec, out):
    from PIL import Image

    d = spec["data"]
    require(
        path.suffix.lower() in (".png", ".tif", ".tiff"),
        "Prepare a single lossless plane",
    )
    with Image.open(path) as im:
        require(
            im.n_frames == 1 and im.mode in ("L", "I;16"),
            "Declare series, C, Z, T and original bit depth first",
        )
        box = d["box"]
        require(
            len(box) == 4 and all(type(t) == int for t in box), "Use integer crop edges"
        )
        a, b, c, e = box
        require(0 <= a < c <= im.width and 0 <= b < e <= im.height, "Outside image")
        require(d.get("channel") and spec.get("source"), "Identify measured channel")
        out.mkdir(parents=True, exist_ok=False)
        raw = out / ("plane" + path.suffix.lower())
        shutil.copyfile(path, raw)
        np.save(out / "expected.npy", np.asarray(im)[b:e, a:c], allow_pickle=False)
    save(
        out / "crop.json",
        dict(source_sha256=sha(path), details=spec, expected=sha(out / "expected.npy")),
    )
    # Ordinary TIFF or PNG for ImageJ. No implicit conversion of Bio-Formats hyperstacks.
    macro = f'base = getArgument();\nopen(base + "{raw.name}");\nmakeRectangle({a},{b},{c - a},{e - b});\nrun("Crop");\nsaveAs("Tiff", base + "crop.tif");\nclose();\n'
    (out / "crop.ijm").write_text(macro, encoding="ascii")
    return dict(state="prepared", channel=d["channel"], box=box)


def check_crop(out):
    from PIL import Image

    note = json.loads((out / "crop.json").read_text(encoding="utf8"))
    require(
        sha(out / "expected.npy") == note["expected"]
        and sha(next(out.glob("plane.*"))) == note["source_sha256"],
        "Changed reference",
    )
    with Image.open(out / "crop.tif") as im:
        a = np.asarray(im)
    b = np.load(out / "expected.npy", allow_pickle=False)
    require(
        a.dtype == b.dtype and np.array_equal(a, b),
        "Crop remapped intensities or changed bounds",
    )
    return dict(state="exact pixel agreement", shape=a.shape)


def scanpy(path, spec, out):
    import scanpy as sc

    x = sc.read_h5ad(path, backed="r")
    try:
        d = spec["data"]
        require(
            x.obs_names.is_unique
            and x.var_names.is_unique
            and x.obsm[d["embedding"]].shape == (x.n_obs, 2),
            "Unique IDs and fixed two-dimensional embedding required",
        )
        require(
            d["group"] in x.obs and x.obs[d["group"]].notna().all(), "Check annotation"
        )
        require(d["layer"] == "X" or d["layer"] in x.layers, "Unknown expression layer")
        require(
            0 < len(d["features"]) <= 80
            and len(set(d["features"])) == len(d["features"])
            and set(d["features"]) <= set(x.var_names),
            "Supply a measured, non-duplicated marker subset",
        )
        frame = sc.get.obs_df(
            x,
            keys=[d["group"], *d["features"]],
            layer=None if d["layer"] == "X" else d["layer"],
            use_raw=False,
        )
        require(frame.index.equals(x.obs_names), "Cell order mismatch")
        frame[["x", "y"]] = x.obsm[d["embedding"]]
        require(
            np.isfinite(frame[[*d["features"], "x", "y"]].to_numpy(float)).all(),
            "Nonfinite input",
        )
        out.mkdir(parents=True, exist_ok=False)
        frame.to_csv(out / "projection.csv", index_label="barcode")
        save(
            out / "readback.json",
            dict(input=sha(path), table=sha(out / "projection.csv"), spec=spec),
        )
        return dict(state="extracted", rows=len(frame))
    finally:
        x.file.close()


def dispatch(spec, base, dest, execute=False):
    files = local(Path(base).resolve(), spec["files"])
    out = Path(dest)
    require(len(files) == 1, "Expected one original project")
    if "signal" in files:
        if execute:
            require(signal_mode(spec["prompt"]) != "topography", "Spatial handoff only")
        return signal(files["signal"], spec, out, execute)
    if "h5ad" in files:
        return scanpy(files["h5ad"], spec, out)
    require(
        not execute and spec.get("backend") == "fiji" and "image" in files,
        "Fiji handoff only",
    )
    return microscopy(files["image"], spec, out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("request", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    print(
        dispatch(
            json.loads(a.request.read_text(encoding="utf-8-sig")),
            a.request.parent,
            a.destination,
            a.execute,
        )
    )
