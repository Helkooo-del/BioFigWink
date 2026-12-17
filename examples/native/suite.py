"""Base MATLAB CI. Use public data only. Run from the repository root."""

import hashlib
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "biofigwink/scripts"))
import matlab_bridge as m

D = Path("native-output")


def sensor():
    for name, mode, x, y, fig in [
        ("chrono", "trace", "Time (s)", "Current (uA)", "6A"),
        ("cv0", "cycle", "Potential (V)", "Current (uA)", "1, first sweep pair"),
        (
            "calibration",
            "calibration",
            "Glucose (mM)",
            "Peak current change (uA)",
            "5B",
        ),
    ]:
        data = np.loadtxt(
            Path(__file__).with_name(name + ".csv"), delimiter=",", skiprows=1
        )
        m.prepare(
            data,
            dict(
                mode=mode,
                xlabel=x,
                ylabel=y,
                gap=0.21,
                names=["Current"],
                caption="Observed values in acquisition order. No calibration model plotted.",
                source="T. Rebis et al., doi:10.5281/zenodo.22942809, CC BY 4.0, Fig. "
                + fig,
            ),
            D / name,
        )


def eeg(root):
    def read(file, expected):
        b = (root / file).read_bytes()
        assert hashlib.sha256(b).hexdigest() == expected
        h = b[256:16896]
        labels = [
            s.decode().strip().strip(".").lower()
            for s in np.frombuffer(h[:1024], dtype="S16")
        ]
        assert h[104 * 65 : 120 * 65] == h[120 * 65 : 136 * 65]
        a = (
            np.frombuffer(b[16896:], "<i2")
            .reshape(-1, 10320)[:, :10240]
            .reshape(-1, 64, 160)
            .transpose(0, 2, 1)
            .reshape(-1, 64)
        )
        return a[:, labels.index("oz")] - a.mean(axis=1)

    y1 = read(
        "eyesopen.edf",
        "4743b736131a7e147c150e8b37711029b6cda5e356c4b3e8261a03cdcaaf8b0c",
    )
    y2 = read(
        "closed.edf", "31a95e0a880e6c3d89960d9d62c144f24cc4e9f5d7e93c7f864ef61cd49e847e"
    )
    for mode, unit, axis in [
        ("trace", "Time (s)", "Oz (uV)"),
        ("spectrum", "Frequency (Hz)", "PSD (uV^2/Hz)"),
        ("timefrequency", "Time (s)", "Frequency (Hz)"),
    ]:
        tf = mode == "timefrequency"
        a = np.column_stack(
            (np.arange(len(y1)) / 160, y2) if tf else (np.arange(len(y1)) / 160, y1, y2)
        )
        m.prepare(
            a,
            dict(
                mode=mode,
                xlabel=unit,
                ylabel=axis,
                power="PSD (uV^2/Hz)",
                fs=160,
                gap=0.007,
                window=640,
                **(
                    {"event_times": [0.0]}
                    if mode == "trace"
                    else {"band_hz": [8.0, 13.0]}
                    if mode == "spectrum"
                    else {}
                ),
                names=["Eyes closed"] if tf else ["Eyes open", "Eyes closed"],
                caption="Oz, average reference, one participant. Separate resting sessions aligned to recording onset. Spectra use 4 s periodic Hann windows and 50% overlap.",
                source="PhysioNet EEGMMIDB 1.0.0 S001 R01/R02, Schalk et al.",
            ),
            D / mode,
        )


def check():
    folders = sorted((p for p in D.iterdir() if p.is_dir()))
    assert len(folders) >= 3
    for folder in folders:
        print(m.verify(folder))
        f = folder / ("power.csv" if folder.name == "timefrequency" else "series1.csv")
        original = f.read_bytes()
        try:
            a = np.loadtxt(f, delimiter=",")
            a[0, -1] += 1
            np.savetxt(f, a, delimiter=",")
            try:
                m.verify(folder)
            except AssertionError:
                pass
            else:
                raise RuntimeError("Missed a modified value")
        finally:
            f.write_bytes(original)


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        sensor()
        if len(sys.argv) > 2:
            eeg(Path(sys.argv[2]))
    else:
        check()
