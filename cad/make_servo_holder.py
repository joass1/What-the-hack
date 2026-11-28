"""Writes servo_holder_sg90.stl: a drop-in cradle for an SG90-class micro servo.

The servo body drops into the pocket from above and its two mounting tabs rest
on the end walls. The flat base is glued to the model. One end wall has a gap
for the servo cable. Units are millimetres. Print flat on the base, no supports.
"""
import os

# SG90 body is about 22.8 x 12.2 mm; the tabs sit about 15.9 mm above the bottom.
POCKET_X, POCKET_Y = 23.4, 12.8   # 0.3 mm clearance each side
WALL = 3.0
BASE_X, BASE_Y, BASE_Z = 46.0, 30.0, 2.0
WALL_TOP = BASE_Z + 15.8          # tabs rest here; body floats 0.1 mm above the base
CABLE_GAP = 6.0
OVERLAP = 0.1                     # boxes overlap slightly so the slicer fuses them

ox, oy = POCKET_X / 2 + WALL, POCKET_Y / 2 + WALL   # outer half-sizes of the wall ring
px, py = POCKET_X / 2, POCKET_Y / 2
z0 = BASE_Z - OVERLAP

boxes = [
    # (xmin, xmax, ymin, ymax, zmin, zmax)
    (-BASE_X / 2, BASE_X / 2, -BASE_Y / 2, BASE_Y / 2, 0.0, BASE_Z),            # base plate
    (-ox, ox, py, oy, z0, WALL_TOP),                                             # long wall +y
    (-ox, ox, -oy, -py, z0, WALL_TOP),                                           # long wall -y
    (px, ox, -py - OVERLAP, py + OVERLAP, z0, WALL_TOP),                         # end wall +x
    (-ox, -px, CABLE_GAP / 2, py + OVERLAP, z0, WALL_TOP),                       # end post, cable side
    (-ox, -px, -py - OVERLAP, -CABLE_GAP / 2, z0, WALL_TOP),                     # end post, cable side
]


def box_triangles(x0, x1, y0, y1, z0, z1):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    quads = [
        ((0, 3, 2, 1), (0, 0, -1)), ((4, 5, 6, 7), (0, 0, 1)),
        ((0, 1, 5, 4), (0, -1, 0)), ((2, 3, 7, 6), (0, 1, 0)),
        ((1, 2, 6, 5), (1, 0, 0)), ((3, 0, 4, 7), (-1, 0, 0)),
    ]
    for (a, b, c, d), n in quads:
        yield n, (v[a], v[b], v[c])
        yield n, (v[a], v[c], v[d])


out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "servo_holder_sg90.stl")
count = 0
with open(out, "w", encoding="ascii", newline="\n") as f:
    f.write("solid servo_holder_sg90\n")
    for b in boxes:
        for n, tri in box_triangles(*b):
            f.write("  facet normal %g %g %g\n    outer loop\n" % n)
            for p in tri:
                f.write("      vertex %.3f %.3f %.3f\n" % p)
            f.write("    endloop\n  endfacet\n")
            count += 1
    f.write("endsolid servo_holder_sg90\n")

xs = [c for b in boxes for c in b[0:2]]
ys = [c for b in boxes for c in b[2:4]]
zs = [c for b in boxes for c in b[4:6]]
print("wrote", out)
print("triangles:", count)
print("size (mm): %.1f x %.1f x %.1f" % (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)))
print("pocket (mm): %.1f x %.1f, depth %.1f" % (POCKET_X, POCKET_Y, WALL_TOP - BASE_Z))
