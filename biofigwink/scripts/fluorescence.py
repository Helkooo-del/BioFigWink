"""Display normalized monochrome intensities without changing raw measurements."""
import numpy as np
from matplotlib.colors import to_rgb


def channel_views(planes, colors, mode="matched"):
    """Return singles and their additive RGB merge, in source order."""
    if mode not in ("matched", "grayscale"):
        raise ValueError("single_channel_mode must be matched or grayscale")
    if len(planes) != len(colors) or len(planes) not in (2, 3):
        raise ValueError("Supply one display color for each of two or three planes")
    keys = [to_rgb(c) for c in colors]
    if len(set(keys)) != len(keys) or (0., 0., 0.) in keys:
        raise ValueError("Channel colors would hide or conflate signal")
    merged = np.zeros((*planes[0].shape, 3), dtype=np.float32)
    singles = []
    for plane, key in zip(planes, keys):
        if plane.shape != merged.shape[:2]:
            raise ValueError("Channel geometry mismatch")
        rendered = plane.astype(np.float32, copy=False)[..., None] * np.asarray(key, dtype=np.float32)
        merged += rendered
        singles.append(rendered if mode == "matched" else plane)
    return singles, np.clip(merged, 0, 1, out=merged)
