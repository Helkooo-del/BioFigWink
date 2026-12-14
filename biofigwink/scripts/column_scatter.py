"""Column scatter for means and between-unit SD. Set final axes and limits first."""
import numpy as np


def column_scatter(ax, x, values, color, diameter=4.0):
    """One numeric value per independent unit, equally spaced categories one unit apart."""
    y = np.asarray(values, dtype=float)
    if y.ndim != 1 or y.size < 2 or not np.isfinite(y).all():
        raise ValueError("Sample SD requires at least two finite independent units")
    if ax.get_xscale() != "linear" or ax.get_yscale() != "linear" or diameter <= 0:
        raise ValueError("Use linear axes and a positive marker diameter")
    m, sd = y.mean(), y.std(ddof=1)
    lo, hi = sorted(ax.get_ylim())
    if min(y.min(), m-sd) < lo or max(y.max(), m+sd) > hi:
        raise ValueError("Expand y limits to show all observations and SD")
    ax.figure.canvas.draw()
    dx, dy = abs(ax.transData.transform((1, 1))-ax.transData.transform((0, 0)))
    pt = ax.figure.dpi / 72
    gap = (diameter + .7) * pt
    placed = []
    offsets = np.zeros(y.size)
    for j, i in enumerate(np.argsort(y, kind="stable")):
        distance = abs(y[i]-m)*dy
        start = gap*.65
        if distance < gap*.6:
            start = .21*dx + gap*.6
        if abs(distance-sd*dy) < gap*.6:
            start = max(start, 2.5*pt + gap*.6)
        for d in np.arange(start, .45*dx, gap/5):
            offset = (-1)**j * d
            if all(np.hypot(offset-u, (y[i]-v)*dy) >= gap for u,v in placed):
                placed.append((offset, y[i]))
                offsets[i] = offset/dx
                break
        else:
            raise ValueError("Widen the panel or switch to a dense distribution view")
    ax.errorbar(x, m, yerr=sd, fmt="none", capsize=2.5, capthick=.65,
                elinewidth=.65, ecolor="black")
    ax.hlines(m, x-.21, x+.21, color="black", linewidth=1.1)
    ax.scatter(x+offsets, y, s=diameter**2, color=color, edgecolors="none", linewidths=0)
    return dict(n=len(y), mean=float(m), sd=float(sd))
