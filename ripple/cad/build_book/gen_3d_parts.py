"""Export the real part outlines (5 mm ply / 3 mm acrylic) as 2D shapes for the 3D viewer.

Each part: outer polygon, holes (polygons), engraving (polylines), all in mm in the
part's own frame (origin at the outline's bottom-left, y up), plus a few feature points.
Usage: python gen_3d_parts.py out.json
"""
import json
import math
import os
import sys

CAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, CAD)
from dxf_io import read_dxf  # noqa: E402

SRC = os.path.join(CAD, "wood5_acrylic3")
ARC_STEP_DEG = 8


def bbox(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def ent_pts(e):
    """Any entity as a list of points (arcs and circles sampled)."""
    if e[0] == "P":
        return list(e[2])
    cx, cy, r = e[2], e[3], e[4]
    a0, a1 = (0.0, 360.0) if e[0] == "C" else (e[5], e[6])
    span = (a1 - a0) % 360 or 360
    n = max(8, int(span / ARC_STEP_DEG))
    return [(cx + r * math.cos(math.radians(a0 + span * i / n)), cy + r * math.sin(math.radians(a0 + span * i / n)))
            for i in range(n + 1)]


def closed_cut(e):
    return e[1] == "CUT" and (e[0] == "C" or (e[0] == "P" and e[2][0] == e[2][-1]))


def outers(ents):
    closed = [e for e in ents if e[0] == "P" and closed_cut(e)]
    res = []
    for e in closed:
        b = bbox(e[2])
        inside = any(o is not e and bbox(o[2]) != b and bbox(o[2])[0] <= b[0] and bbox(o[2])[1] <= b[1]
                     and bbox(o[2])[2] >= b[2] and bbox(o[2])[3] >= b[3] for o in closed)
        if not inside:
            res.append(e)
    return res


def shape(ents, outer, rotate=False):
    x0, y0, x1, y1 = bbox(outer[2])
    w = x1 - x0

    def loc(p):
        x, y = p[0] - x0, p[1] - y0
        return (round(y, 2), round(w - x, 2)) if rotate else (round(x, 2), round(y, 2))

    holes, engr = [], []
    for e in ents:
        if e is outer:
            continue
        b = bbox(ent_pts(e))
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        if not (x0 <= cx <= x1 and y0 <= cy <= y1):
            continue
        pts = [loc(p) for p in ent_pts(e)]
        if closed_cut(e):
            holes.append(pts)
        elif e[1] == "ENGRAVE":
            engr.append(pts)
    return {"outer": [loc(p) for p in outer[2]], "holes": holes, "engrave": engr}


def size(o):
    b = bbox(o[2])
    return round(b[2] - b[0], 1), round(b[3] - b[1], 1)


def hole_centre(part, w, h, tol=0.7):
    for hole in part["holes"]:
        b = bbox(hole)
        if abs(b[2] - b[0] - w) < tol and abs(b[3] - b[1] - h) < tol:
            return [round((b[0] + b[2]) / 2, 2), round((b[1] + b[3]) / 2, 2)]
    return None


def round_holes(part, r, tol=0.1):
    out = []
    for hole in part["holes"]:
        b = bbox(hole)
        if abs((b[2] - b[0]) / 2 - r) < tol:
            out.append([round((b[0] + b[2]) / 2, 2), round((b[1] + b[3]) / 2, 2)])
    return sorted(out)


def upright_foot(part):
    """Foot drawn on its side on the sheet: make sure its slot opens at the top."""
    near_mid = [p for p in part["outer"] if 80 < p[0] < 90]
    if any(abs(p[1]) < 0.01 for p in near_mid):
        flip = lambda pts: [(x, round(45 - y, 2)) for x, y in pts]  # noqa: E731
        part = {"outer": flip(part["outer"]), "holes": [flip(h) for h in part["holes"]],
                "engrave": [flip(g) for g in part["engrave"]]}
    return part


def main(out_path):
    P = {}
    ents = read_dxf(os.path.join(SRC, "node_stand.dxf"))
    outs = outers(ents)
    P["mast"] = shape(ents, next(o for o in outs if size(o) == (140.0, 400.0)))
    P["foot"] = upright_foot(shape(ents, next(o for o in outs if size(o) == (45.0, 170.0)), rotate=True))

    ents = read_dxf(os.path.join(SRC, "room_display_base.dxf"))
    outs = outers(ents)
    plates = [o for o in outs if size(o) == (210.0, 100.0)]
    for o in plates:
        s = shape(ents, o)
        if len(o[2]) == 13:
            P["frame"] = s
        elif any(len(h) == 5 for h in s["holes"]):
            P["top_plate"] = s
        else:
            P["bottom_plate"] = s

    ents = read_dxf(os.path.join(SRC, "recut_panel_only.dxf"))
    P["panel"] = shape(ents, outers(ents)[0])
    P["panel"]["servo"] = hole_centre(P["panel"], 23.0, 12.5)
    P["panel"]["encoder"] = round_holes(P["panel"], 3.6)
    P["panel"]["lamps"] = round_holes(P["panel"], 2.55)

    ents = read_dxf(os.path.join(SRC, "room_display_acrylic.dxf"))
    outs = outers(ents)
    P["sign"] = shape(ents, next(o for o in outs if size(o)[0] == 180.0))
    P["sign"]["servo"] = hole_centre(P["sign"], 23.0, 12.5)
    P["needle"] = shape(ents, next(o for o in outs if size(o) == (46.0, 9.0)))
    P["flap"] = shape(ents, next(o for o in outs if size(o) == (40.0, 10.0)))

    ents = read_dxf(os.path.join(SRC, "sensor_box.dxf"))
    outs = outers(ents)
    flats = [o for o in outs if size(o) == (110.2, 70.2)]
    walls = [o for o in outs if size(o) == (110.2, 50.1)]
    ends = [o for o in outs if size(o) == (70.1, 50.1)]
    P["box_base"], P["box_lid"] = shape(ents, flats[0]), shape(ents, flats[1])
    shaped_walls = [shape(ents, w) for w in walls]
    P["box_front"] = next(s for s in shaped_walls if s["engrave"])
    P["box_back"] = next(s for s in shaped_walls if not s["engrave"])
    shaped_ends = [shape(ents, e) for e in ends]
    notch = lambda s: any(abs(p[1] - 7.0) < 0.2 for p in s["outer"])  # noqa: E731
    P["box_end_notch"] = next(s for s in shaped_ends if notch(s))
    P["box_end"] = next(s for s in shaped_ends if not notch(s))

    json.dump(P, open(out_path, "w"), separators=(",", ":"))
    print({k: (len(v["outer"]), len(v["holes"]), len(v["engrave"])) for k, v in P.items()})
    print("panel", P["panel"]["servo"], P["panel"]["encoder"], P["panel"]["lamps"], "sign", P["sign"]["servo"])
    print("foot top-mid vertices", sorted({p[1] for p in P["foot"]["outer"] if 80 < p[0] < 90}))
    print("needle holes", [bbox(h) for h in P["needle"]["holes"]], "flap holes", [bbox(h) for h in P["flap"]["holes"]])


if __name__ == "__main__":
    main(sys.argv[1])
