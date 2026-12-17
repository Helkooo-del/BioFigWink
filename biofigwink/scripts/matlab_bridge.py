"""Prepare MATLAB-native jobs. Independently validate freshly reopened objects."""

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
from scipy import signal


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def prepare(matrix, spec, out):
    a = np.asarray(matrix, float)
    s = dict(spec)
    require(
        a.ndim == 2 and 2 <= a.shape[1] <= 13 and len(a) >= 3 and np.isfinite(a).all(),
        "Finite numeric matrix required",
    )
    names = s["names"]
    require(
        isinstance(names, list) and len(set(names)) == len(names) == a.shape[1] - 1,
        "Supply unique series in column order",
    )
    for x in names + [s[k] for k in ("xlabel", "ylabel", "source", "caption")]:
        require(
            isinstance(x, str) and x.strip() and x.isprintable() and x != "bfwAxes",
            "Invalid name or provenance",
        )
    mode = s["mode"]
    require(
        mode in ("trace", "cycle", "calibration", "spectrum", "timefrequency"),
        "Unsupported mode",
    )
    s.setdefault("width_mm", 120)
    require(80 <= s["width_mm"] <= 190, "Check output width")
    dx = np.diff(a[:, 0])
    if mode == "cycle":
        require(dx.min() < 0 < dx.max(), "Both sweep directions required")
    elif mode == "calibration":
        require(np.all(dx > 0), "Expected increasing reference levels")
    elif mode == "trace":
        require(
            np.all(dx > 0) and 0 < s["gap"] < np.inf,
            "Supply increasing times and gap limit",
        )
    else:
        n = s["window"]
        require(
            type(n) is int and 8 <= n <= len(a) and n % 2 == 0, "Even window required"
        )
        require(
            0 < s["fs"] < np.inf and np.allclose(dx * s["fs"], 1, rtol=1e-6),
            "Sampling interval or time unit mismatch",
        )
        if mode == "timefrequency":
            require(
                len(names) == 1 and len(a) >= n * 1.5 and s.get("power"),
                "Single channel and power units required",
            )
    if mode == "spectrum":
        require(
            "Hz" in s["xlabel"] and "Hz" in s["ylabel"],
            "Frequency and spectral density units required",
        )
    if mode == "timefrequency":
        require(
            "Hz" in s["ylabel"] and "Hz" in s["power"],
            "Spectrogram requires Hz and power density",
        )
    if "event_times" in s:
        events = np.array(s["event_times"], float)
        require(
            mode == "trace"
            and events.ndim == 1
            and len(events)
            and np.all(np.diff(events) > 0)
            and a[0, 0] <= events[0]
            and events[-1] <= a[-1, 0],
            "Events must be ordered and in the recording",
        )
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    np.savetxt(out / "samples.csv", a, delimiter=",", fmt="%.17g")
    s["samples_sha256"] = digest(out / "samples.csv")
    (out / "job.json").write_text(
        json.dumps(s, ensure_ascii=True, allow_nan=False, indent=2), encoding="ascii"
    )
    shutil.copyfile(Path(__file__).with_name("bfw_native.m"), out / "bfw_native.m")
    (out / "caption.txt").write_text(
        s["caption"] + "\n" + s["source"] + "\n", encoding="utf8"
    )
    return {"state": "prepared", "job": digest(out / "job.json")}


def verify(folder):
    d = Path(folder)
    meta = json.loads((d / "reopened.json").read_text(encoding="utf-8-sig"))
    s = json.loads((d / "job.json").read_text())
    require(digest(d / "samples.csv") == s["samples_sha256"], "Source changed")
    a = np.loadtxt(d / "samples.csv", delimiter=",", ndmin=2)
    for key in ("names", "xlabel", "ylabel"):
        require(meta[key] == s[key], "Reopened object differs: " + key)
    evidence = []
    for k, name in enumerate(s["names"], 1):
        x, y = a[:, 0], a[:, k]
        item = {"name": name, "observations": len(x)}
        if s["mode"] in ("spectrum", "timefrequency"):
            fr, t, z = signal.spectrogram(
                y,
                fs=s["fs"],
                window="hann",
                nperseg=s["window"],
                noverlap=s["window"] // 2,
            )
            if s["mode"] == "timefrequency":
                np.testing.assert_allclose(
                    np.loadtxt(d / "power.csv", delimiter=","), z, rtol=1e-7, atol=1e-10
                )
                ext = np.loadtxt(d / "extent.csv", delimiter=",")
                np.testing.assert_allclose(
                    ext[:4], [x[0] + t[0], x[0] + t[-1], 0, fr[-1]]
                )
                require(
                    ext[4] <= z.min() + 1e-9 and ext[5] >= z.max() - 1e-9,
                    "Power clipped",
                )
                evidence.append(item)
                continue
            x, y = fr, z.mean(axis=1)
            if s.get("band_hz"):
                lo, hi = s["band_hz"]
                require(0 <= lo < hi <= s["fs"] / 2, "Invalid frequency band")
                item["band_power"] = float(y[(x >= lo) & (x < hi)].sum() * x[1])
            item.update(peak_hz=float(x[y.argmax()]), power=float(y.sum() * x[1]))
        elif s["mode"] == "trace":
            cuts = np.where(np.diff(x) > s["gap"])[0] + 1
            x, y = np.insert(x, cuts, np.nan), np.insert(y, cuts, np.nan)
        elif s["mode"] == "calibration":
            item["descriptive_ols_residuals"] = (
                y - np.polyval(np.polyfit(x, y, 1), x)
            ).tolist()
        data = np.loadtxt(d / f"series{k}.csv", delimiter=",", ndmin=2)
        np.testing.assert_allclose(
            data, np.column_stack([x, y]), rtol=1e-8, atol=1e-10, equal_nan=True
        )
        l, r, b, h = meta["limits"]
        require(
            l <= np.nanmin(x) + 1e-8
            and r >= np.nanmax(x) - 1e-8
            and b <= np.nanmin(y) + 1e-8
            and h >= np.nanmax(y) - 1e-8,
            "Series clipped",
        )
        evidence.append(item)
    for suffix, magic in (("fig", b"MATLAB"), ("png", b"\x89PNG"), ("pdf", b"%PDF-")):
        require(
            (d / ("figure." + suffix)).read_bytes().startswith(magic),
            "Invalid " + suffix,
        )
    report = dict(
        state="native_reopened",
        release=meta["release"],
        platform=meta["platform"],
        series=evidence,
        arial_available="Arial" in meta["fonts"],
        visual_review="pending",
        job=digest(d / "job.json"),
        outputs={p.name: digest(p) for p in d.glob("figure.*")},
    )
    (d / "audit.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    return report


def run(a, s, d, engine=False):
    prepare(a, s, d)
    for stage in ("create", "check"):
        if engine:
            import matlab.engine

            app = matlab.engine.start_matlab()
            try:
                app.cd(str(Path(d).resolve()), nargout=0)
                app.bfw_native(stage, nargout=0)
            finally:
                app.quit()
        else:
            command = (
                ["matlab"]
                + (["-wait"] if __import__("os").name == "nt" else [])
                + ["-batch", "bfw_native('" + stage + "')"]
            )
            subprocess.run(command, cwd=d, check=True, timeout=600)
    return verify(d)


def load(p, s):
    if p.suffix.lower() == ".mat":
        from scipy.io import loadmat, whosmat

        key = s["variable"]
        require(
            any(
                n == key
                and t in {"double", "single", "int16", "int32", "uint16", "uint32"}
                and len(shape) == 2
                for n, shape, t in whosmat(p)
            ),
            "Only numeric MAT matrices through v7.2",
        )
        a = loadmat(p, variable_names=[key])[key]
        require(np.isrealobj(a), "Complex matrix requires a specified transform")
        return a
    return np.loadtxt(p, delimiter=",", skiprows=s.get("header_rows", 0), ndmin=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "run", "verify"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--spec", type=Path)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--engine", action="store_true")
    args = parser.parse_args()
    if args.action == "verify":
        print(verify(args.folder))
    else:
        spec = json.loads(args.spec.read_text(encoding="utf-8-sig"))
        data = load(args.input, spec)
        print(
            prepare(data, spec, args.folder)
            if args.action == "prepare"
            else run(data, spec, args.folder, args.engine)
        )
