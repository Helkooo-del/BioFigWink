"""Run with a Python interpreter that provides PyMOL. No structure refinement."""
from pathlib import Path
import sys
from pymol import cmd
out = Path("data")
out.mkdir(exist_ok=True)
cmd.load("input/4HHB.pdb", "hb")
cmd.hide("everything")
cmd.bg_color("white")
for key, val in dict(orthoscopic=1, ray_shadows=0, ambient=.46, specular=.22,
                     antialias=2, ray_opaque_background=1, cartoon_fancy_helices=1,
                     depth_cue=0, ray_trace_fog=0, ray_trace_mode=1, ray_trace_gain=.035,
                     stick_radius=.18, cartoon_sampling=20).items():
    cmd.set(key, val)
cmd.show("cartoon", "polymer.protein")
for c, col in zip("ABCD",["0x4FAB82","0x3795C5","0xB5CF73","0x9CD3E7"]):
    cmd.color(col, "chain "+c)
cmd.show("sticks","resn HEM")
cmd.color("0x9E3640","resn HEM")
cmd.show("spheres","resn HEM and elem Fe")
cmd.set("sphere_scale",.46)
cmd.color("0xEE982A","resn HEM and elem Fe")
cmd.orient("polymer.protein")
cmd.turn("x",15)
def save(name, selection, pad):
    cmd.zoom(selection,buffer=pad)
    cmd.png(str(out/(name+".png")),width=1600,height=1600,ray=1,quiet=1)
save("tetramer","polymer.protein or resn HEM",1.7)
cmd.hide("everything")
site="chain A and (resn HEM or resi 87+58)"
cmd.show("sticks",site+" and (not polymer.protein or not name N+C+O)")
cmd.color("0xC5874E","chain A and resn HEM and elem C")
cmd.color("0x445ECC",site+" and elem N")
cmd.color("0xD6463A",site+" and elem O")
cmd.show("spheres","chain A and resn HEM and elem Fe")
cmd.set("sphere_scale",.32)
cmd.orient(site)
cmd.turn("x",-22)
cmd.turn("z",20)
save("site",site,1.3)
print(cmd.get_version()[0])
