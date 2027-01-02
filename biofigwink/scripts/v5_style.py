"""Conditional transfer of panel evidence. Geometry is measured after rendering."""

import numpy as np


def refine(design, k, v, width, groups, d, o, facts, locked):
    name = k + "." + v
    n = (
        max(d.groupby(o["group"]).size())
        if d is not None and o.get("group")
        else len(d) if d is not None else 0
    )
    style = design["style"]
    try:
        if __package__:
            from . import panel_evidence
        else:
            import panel_evidence
        ref = panel_evidence.recommend(
            name, width_mm=width, groups=max(1, len(groups)), n=int(n)
        )
    except ModuleNotFoundError as e:
        if str(e.name).split(".")[-1] != "panel_evidence":
            raise
        ref = {}
    design["panel_reference"] = ref
    t = ref.get("style", {})
    roles = t.get("palette") or []
    used = []
    if (
        groups
        and not locked
        and not facts.get("monochrome")
        and len(roles) >= len(groups)
        and len(set(roles)) == len(roles)
    ):
        if k in (
            "column",
            "grouped",
            "trajectory",
            "dose",
            "survival",
            "identity",
            "composition",
            "paired",
        ):
            design["palette"] = roles[: len(groups)]
            used.append("palette")
    if (
        not design["palette"]
        and k in ("trajectory", "dose", "grouped", "column", "survival")
        and len(groups) > 1
        and not facts.get("monochrome")
    ):
        if __package__:
            from .paper_rules import _INKS, _EXTRA
        else:
            from paper_rules import _INKS, _EXTRA
        design["palette"] = list((_INKS["groups"] + _EXTRA)[: len(groups)])
        design["reasons"].append("Group palette keyed to biological levels.")
    if k in ("column", "paired", "trajectory", "dose", "grouped", "survival"):
        if t.get("line_pt"):
            style["line_width_pt"] = float(np.clip(t["line_pt"], 0.65, 1.15))
            used.append("line_pt")
        if t.get("aspect"):
            style["aspect"] = float(np.clip(1 / t["aspect"], 0.56, 0.96))
            used.append("aspect")
    if k in ("column", "paired") and t.get("point_pt"):
        style["point_area_pt2"] = float(np.clip(t["point_pt"], 2.9, 4.2)) ** 2
        used.append("point_pt")
    if k in ("column", "paired") and len(groups) < 5:
        style["aspect"] = (
            max(0.72, style["aspect"]) if width < 100 else min(0.78, style["aspect"])
        )
    if k == "markers" and v == "dots":
        style["aspect"] = float(np.clip((len(groups) * 6 + 27) / width, 0.52, 1.12))
        style["tick_angle"] = 40
    if k in ("trajectory", "dose", "grouped", "survival") and groups:
        # Approximate the key's physical width. printproof uses the actual font.
        key_width = 9 + max(map(len, groups)) * 1.45
        style["legend_columns"] = max(
            1, min(len(groups), int((width - 14) // key_width))
        )
    design["transferred"] = used
    design["locked_colors"] = bool(locked)


def drafts(draw, files, j, folder=None):
    """Compare genuine structures at print scale, not cosmetic recolouring."""
    import matplotlib.pyplot as plt

    if __package__:
        from .printproof import proof
    else:
        from printproof import proof
    groups = j.get("groups", [])
    k, v = j["family"], j["view"]
    candidates = ["original"]
    if k in ("trajectory", "dose") and v in ("mean", "response") and len(groups) > 1:
        candidates = ["overlay", "facets"]
    elif k == "identity" and v == "classes" and len(groups) >= 5:
        candidates = ["side", "top"]
    elif k == "markers" and v == "dots":
        candidates = ["top", "side"]
    if __package__:
        from . import layout_options
    else:
        import layout_options
    candidates = layout_options.alternatives(j, candidates)
    requested = layout_options.settings(j).get("structure")
    if requested in ("facets", "overlay") and set(candidates) == {"overlay", "facets"}:
        candidates = [requested]
    versions = []
    discarded = []
    for layout in candidates:
        import warnings

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", UserWarning)
            before = set(plt.get_fignums())
            try:
                fig, m = draw(files, dict(j, layout=layout), j["width_mm"])
                layout_options.arrange(fig, j, layout, m)
                # No key on this particular plot: its first rendering is already definitive.
                if layout.startswith("key_") and not m.get("key_placement"):
                    if layout_options.settings(j).get("legend", "auto") != "auto":
                        raise ValueError(
                            "Requested legend placement is unavailable for this artwork"
                        )
                    candidates[:] = [layout]
                p = proof(fig, j)
            except ValueError as exc:
                # Only a *layout* failure may fall back. Never discard a failed science check.
                for num in set(plt.get_fignums()) - before:
                    plt.close(num)
                if not any(
                    x in str(exc).lower()
                    for x in (
                        "label collision",
                        "category labels",
                        "tick layout",
                        "crowded labels",
                    )
                ):
                    raise
                discarded.append(dict(layout=layout, error=str(exc)))
                continue
        messages = list(
            dict.fromkeys(
                str(w.message) for w in caught if issubclass(w.category, UserWarning)
            )
        )
        m["warnings"] = messages
        fin = p["final"]
        hard = (
            len(fin["overflow"])
            + len(fin["collision_candidates"])
            + p["crowded_points"]
            + sum(
                ("collapsed to zero" in w or "missing from font" in w) for w in messages
            )
        )
        axes = [
            a
            for a in fig.axes
            if a.get_visible() and a.axison and not hasattr(a, "_colorbar")
        ]
        width, height = fig.get_size_inches() * 25.4
        occupied = sum(a.get_position().width * a.get_position().height for a in axes)
        cost = 1 - min(0.9, occupied) + max(0, height / width - 1) * 0.15
        if layout == "overlay":
            # Shared coordinates aid comparisons until SD intervals obscure one another.
            segments = [
                np.array([t[:, 1] for t in bar.lines[2][0].get_segments() if len(t)])
                for bar in axes[0].containers
            ]
            pairs = [
                np.mean((x[:, 0] <= y[:, 1]) & (x[:, 1] >= y[:, 0]))
                for z, x in enumerate(segments)
                for y in segments[z + 1 :]
                if len(x) == len(y) > 0
            ]
            if pairs:
                # Intersecting intervals can be easy to read if the centres are distinct.
                # Count actual collisions of mean symbols in physical points as well.
                mids = [np.mean(x, axis=1) for x in segments if x.size]
                overlap = []
                for i, x in enumerate(mids):
                    for y in mids[i + 1 :]:
                        if len(x) != len(y):
                            continue
                        scale = (
                            axes[0].get_position().height
                            * fig.get_figheight()
                            * 72
                            / np.ptp(axes[0].get_ylim())
                        )
                        overlap.append(float(np.mean(abs(x - y) * scale < 4)))
                cost += (
                    0.11 * float(np.mean(pairs))
                    + 0.58 * max(overlap, default=0)
                    + 0.06 * max(0, len(groups) - 2)
                )
            else:
                cost += 0.4
        if layout == "facets":
            cost += 0.14
        spaces, pressure = layout_options.pressure(fig)
        cost += pressure
        row = dict(
            axes_mm=spaces,
            layout=layout,
            failures=hard,
            area_fraction=round(occupied, 4),
            reading_cost=round(float(cost), 4),
        )
        m["print"] = p
        if folder is not None and len(candidates) > 1 and not hard:
            proofs = folder / "drafts"
            proofs.mkdir(exist_ok=True)
            # A provisional rendering is never described as an exported final.
            fig.savefig(proofs / (layout + ".png"), dpi=180, facecolor="white")
            row["preview"] = "drafts/" + layout + ".png"
        versions.append((fig, m, row))
    if not versions:
        raise ValueError("All layout trials failed: " + str(discarded))
    best = min(
        versions, key=lambda item: (item[2]["failures"], item[2]["reading_cost"])
    )
    for fig, m, record in versions:
        if fig is not best[0]:
            plt.close(fig)
    if best[2]["failures"]:
        raise ValueError(
            "Layout needs reflow at final size: "
            + str(best[1]["print"]["final"])
            + str(best[1]["warnings"][:1])
        )
    best[1]["drafts"] = [x[2] for x in versions] + discarded
    best[1]["selected"] = best[2]["layout"]
    return best[:2]
