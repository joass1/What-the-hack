"""Turn the 5 mm-ply / 3 mm-acrylic cut files into per-part SVG drawings (JSON out)."""
import json
import math
import sys

CAD = __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
sys.path.insert(0, CAD)
from dxf_io import read_dxf  # noqa: E402

SRC = CAD + "/wood5_acrylic3/"


def bbox_pts(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def ent_bbox(e):
    if e[0] == "P":
        return bbox_pts(e[2])
    cx, cy, r = e[2], e[3], e[4]
    return cx - r, cy - r, cx + r, cy + r


def outers(ents):
    closed = [e for e in ents if e[0] == "P" and e[1] == "CUT" and e[2][0] == e[2][-1]]
    out = []
    for e in closed:
        b = ent_bbox(e)
        inside = any(o is not e and ent_bbox(o) != b and ent_bbox(o)[0] <= b[0] and ent_bbox(o)[1] <= b[1]
                     and ent_bbox(o)[2] >= b[2] and ent_bbox(o)[3] >= b[3] for o in closed)
        if not inside:
            out.append(e)
    return out


def members(ents, outer):
    x0, y0, x1, y1 = ent_bbox(outer)
    group = []
    for e in ents:
        a = ent_bbox(e)
        cx, cy = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2
        if x0 - 0.01 <= cx <= x1 + 0.01 and y0 - 0.01 <= cy <= y1 + 0.01:
            group.append(e)
    return group


def frame_of(group):
    """The part's extent: its largest closed cut outline (arcs would overstate it)."""
    polys = [e for e in group if e[0] == "P" and e[1] == "CUT"]
    ref = max(polys, key=lambda e: (ent_bbox(e)[2] - ent_bbox(e)[0]) * (ent_bbox(e)[3] - ent_bbox(e)[1]))
    return ent_bbox(ref)


def to_svg(group, rotate=False):
    """SVG body in a local frame: origin at the part's bottom-left, y flipped."""
    x0, y0, x1, y1 = frame_of(group)
    w, h = x1 - x0, y1 - y0

    def tr(x, y):
        lx, ly = x - x0, y - y0
        if rotate:            # turn a part drawn on its side upright (90 deg)
            lx, ly = ly, w - lx
        return lx, (h if not rotate else w) - ly

    out = []
    for layer in ("ENGRAVE", "CUT"):
        cls = "cut" if layer == "CUT" else "eng"
        for e in (e for e in group if e[1] == layer):
            if e[0] == "P":
                pts = [tr(*p) for p in e[2]]
                d = "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in pts)
                if e[2][0] == e[2][-1]:
                    d += " Z"
                out.append(f'<path class="{cls}" d="{d}"/>')
            elif e[0] == "C":
                x, y = tr(e[2], e[3])
                out.append(f'<circle class="{cls}" cx="{x:.2f}" cy="{y:.2f}" r="{e[4]:.2f}"/>')
            elif e[0] == "A":
                cx, cy, r, a0, a1 = e[2], e[3], e[4], e[5], e[6]
                sx, sy = tr(cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0)))
                ex, ey = tr(cx + r * math.cos(math.radians(a1)), cy + r * math.sin(math.radians(a1)))
                span = (a1 - a0) % 360
                large = 1 if span > 180 else 0
                sweep = 0 if not rotate else 0
                out.append(f'<path class="{cls}" d="M{sx:.2f} {sy:.2f} A{r:.2f} {r:.2f} 0 {large} {sweep} {ex:.2f} {ey:.2f}"/>')
    W, H = (h, w) if rotate else (w, h)
    return {"w": round(W, 2), "h": round(H, 2), "body": "\n".join(out)}


def find(group, wmm, hmm, tol=0.6):
    """Local centre (y-down) of the first closed CUT polyline of this size."""
    x0, _, _, y1 = frame_of(group)
    for e in group:
        if e[0] != "P" or e[1] != "CUT":
            continue
        b = ent_bbox(e)
        if abs((b[2] - b[0]) - wmm) < tol and abs((b[3] - b[1]) - hmm) < tol:
            return round((b[0] + b[2]) / 2 - x0, 2), round(y1 - (b[1] + b[3]) / 2, 2)
    return None


def circles(group, r, tol=0.05):
    x0, _, _, y1 = frame_of(group)
    return [(round(e[2] - x0, 2), round(y1 - e[3], 2)) for e in group if e[0] == "C" and abs(e[4] - r) < tol]


def size(e):
    b = ent_bbox(e)
    return round(b[2] - b[0], 1), round(b[3] - b[1], 1)


parts = {}

ents = read_dxf(SRC + "node_stand.dxf")
outs = outers(ents)
mast = next(o for o in outs if size(o) == (140.0, 400.0))
foot = next(o for o in outs if size(o) == (45.0, 170.0))
parts["mast"] = to_svg(members(ents, mast))
parts["foot"] = to_svg([foot], rotate=True)

ents = read_dxf(SRC + "room_display_acrylic.dxf")
outs = outers(ents)
sign = next(o for o in outs if size(o)[0] == 180.0)
g = members(ents, sign)
parts["sign"] = to_svg(g)
parts["sign"]["servo"] = find(g, 23.0, 12.5)
needle = next(o for o in outs if size(o) == (46.0, 9.0))
flap = next(o for o in outs if size(o) == (40.0, 10.0))
parts["needle"] = to_svg(members(ents, needle))
parts["flap"] = to_svg(members(ents, flap))

ents = read_dxf(SRC + "recut_panel_only.dxf")
outs = outers(ents)
panel = outs[0]
g = members(ents, panel)
parts["panel"] = to_svg(g)
parts["panel"]["servo"] = find(g, 23.0, 12.5)
parts["panel"]["leds"] = sorted(circles(g, 2.55))
parts["panel"]["encoder"] = circles(g, 3.6)

ents = read_dxf(SRC + "room_display_base.dxf")
outs = outers(ents)
plates = [o for o in outs if size(o) == (210.0, 100.0)]
inner_polys = lambda o: [e for e in members(ents, o) if e[0] == "P" and e is not o]  # noqa: E731
top = next(o for o in plates if len(o[2]) == 5 and inner_polys(o))
bottom = next(o for o in plates if len(o[2]) == 5 and not inner_polys(o))
frame = next(o for o in plates if len(o[2]) == 13)
parts["top_plate"] = to_svg(members(ents, top))
parts["bottom_plate"] = to_svg(members(ents, bottom))
parts["frame"] = to_svg(members(ents, frame))

ents = read_dxf(SRC + "sensor_box.dxf")
outs = outers(ents)
lid = [o for o in outs if size(o) == (110.2, 70.2)]
ends = [o for o in outs if size(o) == (70.1, 50.1)]
walls = [o for o in outs if size(o) == (110.2, 50.1)]
front = next(w for w in walls if any(e[1] == "ENGRAVE" for e in members(ents, w)))
back = next(w for w in walls if w is not front)
end_a, end_b = ends
notch_end = max(ends, key=lambda o: len(o[2]))
plain_end = end_b if notch_end is end_a else end_a
parts["box_base"] = to_svg(members(ents, lid[0]))
parts["box_lid"] = to_svg(members(ents, lid[1]))
parts["box_front"] = to_svg(members(ents, front))
parts["box_back"] = to_svg(members(ents, back))
parts["box_end_notch"] = to_svg(members(ents, notch_end))
parts["box_end"] = to_svg(members(ents, plain_end))
parts["box_note"] = {"notch_vertices": [len(e[2]) for e in ends]}

json.dump(parts, open(sys.argv[1], "w"), indent=1)
print({k: (v.get("w"), v.get("h")) for k, v in parts.items() if isinstance(v, dict) and "w" in v})
print("sign servo", parts["sign"]["servo"], "panel servo", parts["panel"]["servo"],
      "leds", parts["panel"]["leds"], "enc", parts["panel"]["encoder"], parts["box_note"])
