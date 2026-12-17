"""Internal PyMOL worker for a local PDB. Never open an external session."""

import json, re, sys
from pathlib import Path

stage = sys.argv[-1]
from pymol import cmd

s = json.loads(Path("settings.json").read_text(encoding="utf8"))
chain = s["chain"]
if not re.fullmatch("[A-Za-z0-9]", chain):
    raise ValueError("One chain ID required")
if stage == "build":
    cmd.load("input.pdb", "original", format="pdb")
    cmd.create(
        "bfwChain",
        "original and chain " + chain + " and polymer.protein and alt ''+A",
        1,
        1,
    )
    cmd.delete("original")
    cmd.hide("everything")
    cmd.show("cartoon", "bfwChain")
    cmd.spectrum("count", "marine_white_firebrick", "bfwChain", byres=1)
    cmd.set("orthoscopic", 1)
    cmd.set("ray_shadows", 0)
    cmd.bg_color("white")
    cmd.orient("bfwChain")
    cmd.zoom("bfwChain", 3)
    cmd.save("structure.pse")
elif stage == "check":
    cmd.load("structure.pse")
    atoms = cmd.get_model("bfwChain and name CA").atom
    if not all(a.chain == chain for a in atoms):
        raise ValueError("Extra chains")
    Path("atoms.json").write_text(
        json.dumps([(a.resi, a.resn, a.coord) for a in atoms])
    )
    Path("session.json").write_text(
        json.dumps(
            dict(
                version=cmd.get_version()[0],
                view=cmd.get_view(),
                objects=cmd.get_names(),
            )
        )
    )
    cmd.png("figure.png", width=1600, height=1350, dpi=400, ray=1, quiet=1)
else:
    raise ValueError(stage)
