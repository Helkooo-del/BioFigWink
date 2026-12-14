"""Render chain A and its heme directly from deposited coordinates in PyMOL."""

import sys
from pathlib import Path

from pymol import cmd

atlas, raw, out = map(Path, sys.argv[1:4])
out.mkdir(exist_ok=True, parents=True)
for pid, path in [("4HHB", atlas / "input/4HHB.pdb"), ("1HHO", raw / "1HHO.pdb")]:
    cmd.reinitialize()
    cmd.load(str(path), "hb")
    cmd.remove("not chain A")
    cmd.remove("solvent")
    assert cmd.count_atoms("resn HEM and name FE") == 1
    cmd.hide("everything")
    cmd.bg_color("white")
    for key, val in dict(
        orthoscopic=1,
        ray_shadows=0,
        ambient=0.46,
        specular=0.17,
        antialias=2,
        ray_opaque_background=1,
        cartoon_fancy_helices=1,
        depth_cue=0,
        ray_trace_fog=0,
        ray_trace_mode=1,
        ray_trace_gain=0.035,
        stick_radius=0.18,
        cartoon_sampling=20,
    ).items():
        cmd.set(key, val)
    cmd.show("cartoon", "polymer.protein")
    cmd.color("lightblue", "polymer.protein")
    cmd.show("sticks", "resn HEM")
    cmd.color("orange", "resn HEM and elem C")
    cmd.color("firebrick", "elem O")
    cmd.color("marine", "elem N")
    cmd.show("spheres", "elem Fe or resn OXY")
    cmd.set("sphere_scale", 0.42)
    cmd.orient("polymer.protein")
    cmd.zoom("polymer.protein or resn HEM", buffer=2)
    cmd.png(str(out / (pid + "-chain.png")), width=1360, height=1360, ray=1, quiet=1)
    cmd.set("cartoon_transparency", 0.72)
    cmd.show("sticks", "resn HIS and resi 87+58")
    cmd.zoom("resn HEM or (resn HIS and resi 87+58)", buffer=1.4)
    cmd.png(str(out / (pid + "-heme.png")), width=1360, height=1360, ray=1, quiet=1)
    print(pid, cmd.count_atoms("resn OXY"), flush=True)
