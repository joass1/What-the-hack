"""Generate RIPPLE laser-cutter DXF files (AEON Nova 10, mm) plus PNG previews.

Usage: python make_cad.py --ply 3.0 --acrylic 3.0 --kerf 0.15 --out .
CUT = layer CUT (colour 1, red); ENGRAVE = layer ENGRAVE (colour 5, blue).
Entities are tuples: ("P", layer, pts) polyline, ("C", layer, cx, cy, r),
("A", layer, cx, cy, r, a0, a1). Y is up; the front of the base is y = 0.
"""
import argparse
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

CUT, ENG = "CUT", "ENGRAVE"
COLORS = {CUT: 1, ENG: 5}
PLOT_COLOR = {CUT: "red", ENG: "blue"}
GAP = 3.0
MAX_SHEET = (420.0, 420.0)
MAST_W, MAST_H, MAST_R = 70.0, 400.0, 8.0
FLARE_W, FLARE_H, FILLET, SLOT_IN = 140.0, 60.0, 6.0, 12.0
CABLE_Y, CABLE_D = 285.0, 6.0
FOOT_L, FOOT_H = 170.0, 45.0
SIGN_W, PLATE_H, ART_BASE, ART_MARGIN = 180.0, 130.0, 12.0, 6.0
SERVO_W, SERVO_H, SCREW_D, SCREW_DX = 23.0, 12.5, 2.0, 14.0
AC_CENTRE = (146.0, 112.0)
BASE_W, BASE_H = 210.0, 100.0
HOLE_D, HOLE_IN = 3.0, 8.0
CHAN_W, CHAN_H, NOTCH_W = 184.0, 22.0, 10.0
TOP_SLOT_W, ACRYL_Y, PANEL_Y = 180.4, 72.0, 20.0
PANEL_W, PANEL_H = 180.0, 85.0

_BOWL = [(6, 12), (8, 10), (8, 8), (6, 6), (0, 6)]
_ROUND = [(8, 10), (6, 12), (2, 12), (0, 10), (0, 2), (2, 0), (6, 0), (8, 2)]
# Single-stroke letters, 8 wide x 12 tall.
LETTERS = {
    "R": [[(0, 0), (0, 12)] + _BOWL, [(4, 6), (8, 0)]],
    "I": [[(4, 0), (4, 12)], [(1, 0), (7, 0)], [(1, 12), (7, 12)]],
    "P": [[(0, 0), (0, 12)] + _BOWL],
    "L": [[(0, 12), (0, 0), (8, 0)]],
    "E": [[(8, 12), (0, 12), (0, 0), (8, 0)], [(0, 6), (6, 6)]],
    "C": [_ROUND],
    "G": [_ROUND + [(8, 6), (4, 6)]],
    "O": [_ROUND + [(8, 10)]],
    "A": [[(0, 0), (0, 8), (4, 12), (8, 8), (8, 0)], [(0, 6), (8, 6)]],
    "M": [[(0, 0), (0, 12), (4, 6), (8, 12), (8, 0)]],
    "V": [[(0, 12), (4, 0), (8, 12)]],
    "N": [[(0, 0), (0, 12), (8, 0), (8, 12)]],
}


# ---------- geometry helpers ----------
def poly(layer, pts, closed=False):
    pts = [(float(x), float(y)) for x, y in pts]
    if closed and pts[0] != pts[-1]:
        pts.append(pts[0])
    return ("P", layer, tuple(pts))


def rect(layer, x0, y0, x1, y1):
    return poly(layer, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], closed=True)


def circle(layer, cx, cy, r):
    return ("C", layer, float(cx), float(cy), float(r))


def arc(layer, cx, cy, r, a0, a1):
    return ("A", layer, float(cx), float(cy), float(r), float(a0), float(a1))


def arc_pts(cx, cy, r, a0, a1, n=8):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


def rounded_rect(layer, x0, y0, x1, y1, r):
    pts = (arc_pts(x1 - r, y0 + r, r, -90, 0, 4) + arc_pts(x1 - r, y1 - r, r, 0, 90, 4)
           + arc_pts(x0 + r, y1 - r, r, 90, 180, 4) + arc_pts(x0 + r, y0 + r, r, 180, 270, 4))
    return poly(layer, pts, closed=True)


def move(ents, dx, dy):
    out = []
    for e in ents:
        if e[0] == "P":
            out.append((e[0], e[1], tuple((x + dx, y + dy) for x, y in e[2])))
        else:
            out.append((e[0], e[1], e[2] + dx, e[3] + dy) + e[4:])
    return out


def sample(e):
    """Points along an entity, for bounding boxes and previews."""
    if e[0] == "P":
        return list(e[2])
    if e[0] == "C":
        return arc_pts(e[2], e[3], e[4], 0, 360, 64)
    a1 = e[6] + 360 if e[6] < e[5] else e[6]
    return arc_pts(e[2], e[3], e[4], e[5], a1, 48)


def bbox(ents):
    pts = [p for e in ents for p in sample(e)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def label(word, cx, y0, s):
    """Engraved text, letter height 12*s, centred on cx."""
    x0 = cx - ((len(word) - 1) * 12 + 8) * s / 2
    return [poly(ENG, [(x0 + (i * 12 + x) * s, y0 + y * s) for x, y in stroke])
            for i, ch in enumerate(word) for stroke in LETTERS[ch]]


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1.0)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def check_holes(ents, margin):
    """Every cut hole keeps `margin` mm of material to every polyline."""
    for h in (e for e in ents if e[0] == "C" and e[1] == CUT):
        for e in (e for e in ents if e[0] == "P"):
            for a, b in zip(e[2], e[2][1:]):
                assert seg_dist(h[2:4], a, b) - h[4] >= margin - 1e-6, f"hole {h[2:4]} too close"
    return ents


def servo_cutout(cx, cy):
    return [rect(CUT, cx - SERVO_W / 2, cy - SERVO_H / 2, cx + SERVO_W / 2, cy + SERVO_H / 2),
            circle(CUT, cx - SCREW_DX, cy, SCREW_D / 2), circle(CUT, cx + SCREW_DX, cy, SCREW_D / 2)]


# ---------- node stand (plywood) ----------
def mast(ply, kerf):
    """Inverted-T mast in one piece: 140 wide base flaring into a 70 wide column."""
    sw, lap, x0, f = ply - kerf, FOOT_H / 2, (FLARE_W - MAST_W) / 2, FILLET
    pts = [(0, 0)]
    for cx in (SLOT_IN, FLARE_W - SLOT_IN):
        pts += [(cx - sw / 2, 0), (cx - sw / 2, lap), (cx + sw / 2, lap), (cx + sw / 2, 0)]
    pts.append((FLARE_W, 0))
    pts += arc_pts(FLARE_W - 8, FLARE_H - 8, 8, 0, 90, 4)
    pts += arc_pts(x0 + MAST_W + f, FLARE_H + f, f, 270, 180, 4)
    pts += arc_pts(x0 + MAST_W - MAST_R, MAST_H - MAST_R, MAST_R, 0, 90)
    pts += arc_pts(x0 + MAST_R, MAST_H - MAST_R, MAST_R, 90, 180)
    pts += arc_pts(x0 - f, FLARE_H + f, f, 0, -90, 4)
    pts += arc_pts(8, FLARE_H - 8, 8, 90, 180, 4)
    return check_holes([circle(CUT, FLARE_W / 2, CABLE_Y, CABLE_D / 2), poly(CUT, pts, closed=True)], 3)


def foot(ply, kerf):
    """Foot plate, already rotated to stand upright (45 wide x 170 tall) for nesting."""
    sw, lap, mid = ply - kerf, FOOT_H / 2, FOOT_L / 2
    pts = [(0, 0), (FOOT_L, 0), (FOOT_L, FOOT_H),
           (mid + sw / 2, FOOT_H), (mid + sw / 2, FOOT_H - lap),
           (mid - sw / 2, FOOT_H - lap), (mid - sw / 2, FOOT_H), (0, FOOT_H)]
    return [poly(CUT, [(FOOT_H - y, x) for x, y in pts], closed=True)]


def node_stand(ply, kerf):
    ents = []
    for i in range(2):
        ents += move(mast(ply, kerf), i * (FLARE_W + GAP), 0)
    fx0 = 2 * (FLARE_W + GAP)
    for col in range(2):
        for row in range(2):
            ents += move(foot(ply, kerf), fx0 + col * (FOOT_H + GAP), row * (FOOT_L + GAP))
    return ents


# ---------- room display sign (acrylic) ----------
def ripples(cx, cy):
    return [arc(ENG, cx, cy, r, 280, 350) for r in (8, 14, 20, 26)] + [circle(ENG, cx, cy, 2)]


def room_shell():
    lamp = [poly(ENG, [(90, 130), (90, 120)]),
            poly(ENG, [(82, 110), (98, 110), (94, 120), (86, 120)], closed=True),
            circle(ENG, 90, 106, 3)]
    window = [poly(ENG, [(10, 52), (22, 52), (22, 88), (10, 88)]), poly(ENG, [(10, 70), (22, 70)])]
    return [rect(ENG, 10, 34, 170, 130)] + window + lamp


def air_conditioner(cx, cy):
    """Rounded box with >= 4 mm margin round the servo cut-out and its screws, plus airflow."""
    hw, hh = SCREW_DX + SCREW_D / 2 + 4, SERVO_H / 2 + 4
    flow = [poly(ENG, [(cx + dx, cy - hh - 5), (cx + dx + 3, cy - hh - 15)]) for dx in (-12, 0, 12)]
    return [rounded_rect(ENG, cx - hw, cy - hh, cx + hw, cy + hh, 5)] + flow


def furniture():
    desk = [poly(ENG, [(118, 34), (118, 62), (166, 62), (166, 34)])]
    chair = [poly(ENG, [(90, 66), (90, 46), (106, 46)]),
             poly(ENG, [(92, 46), (92, 34)]), poly(ENG, [(104, 46), (104, 34)])]
    person = [circle(ENG, 97, 78, 5),
              poly(ENG, [(97, 73), (97, 48), (111, 48), (111, 34)]),
              poly(ENG, [(97, 68), (108, 64), (116, 64)])]
    return desk + chair + person


def check_margin(ents, w, h, margin):
    for e in (e for e in ents if e[1] == ENG):
        for x, y in sample(e):
            assert margin - 1e-6 <= x <= w - margin + 1e-6, f"art too close in x: {x}"
            assert margin - 1e-6 <= y <= h - margin + 1e-6, f"art too close in y: {y}"


def needle():
    """46 mm long needle: 9 mm round hub with 2 mm hole, tapering to a 2 mm tip (along +x)."""
    r, tip = 4.5, 1.0
    x_tip = 46.0 - r
    a = math.degrees(math.atan2(tip, x_tip) + math.acos(r / math.hypot(x_tip, tip)))
    pts = [(x_tip, tip), (x_tip, -tip)] + arc_pts(0, 0, r, 360 - a, a, 20)
    return [circle(CUT, 0, 0, 1.0), poly(CUT, pts, closed=True)]


def flap():
    return [circle(CUT, 5, 5, 1.0), rounded_rect(CUT, 0, 0, 40, 10, 2)]


def room_display_acrylic(ply):
    ac_x, ac_y = AC_CENTRE
    art = (room_shell() + air_conditioner(ac_x, ac_y) + furniture() + ripples(24, 122)
           + label("RIPPLE", SIGN_W / 2, 16, 1.0) + servo_cutout(ac_x, ac_y))
    art = move(art, 0, ply - ART_BASE)
    sign_h = PLATE_H + ply
    check_margin(art, SIGN_W, sign_h, ART_MARGIN)
    ents = art + [rect(CUT, 0, 0, SIGN_W, sign_h)]
    for i in range(3):
        ents += move(needle(), SIGN_W + GAP + 4.5, 4.5 + i * 12)
        ents += move(flap(), SIGN_W + GAP, 36 + i * 13)
    return check_holes(ents, 1.0)


# ---------- room display base + instrument panel (plywood) ----------
def align_holes():
    return [circle(CUT, x, y, HOLE_D / 2)
            for x in (HOLE_IN, BASE_W - HOLE_IN) for y in (HOLE_IN, BASE_H - HOLE_IN)]


def spacer():
    cx0, cx1 = (BASE_W - CHAN_W) / 2, (BASE_W + CHAN_W) / 2
    c0, c1 = ACRYL_Y - CHAN_H / 2, ACRYL_Y + CHAN_H / 2
    n0, n1 = (BASE_W - NOTCH_W) / 2, (BASE_W + NOTCH_W) / 2
    pts = [(0, 0), (BASE_W, 0), (BASE_W, BASE_H), (n1, BASE_H), (n1, c1), (cx1, c1),
           (cx1, c0), (cx0, c0), (cx0, c1), (n0, c1), (n0, BASE_H), (0, BASE_H)]
    return align_holes() + [poly(CUT, pts, closed=True)]


def top_plate(ply, kerf, acrylic):
    def slot(cy, width):
        return rect(CUT, (BASE_W - TOP_SLOT_W) / 2, cy - width / 2,
                    (BASE_W + TOP_SLOT_W) / 2, cy + width / 2)
    return (align_holes() + [slot(ACRYL_Y, acrylic + 0.2), slot(PANEL_Y, ply - kerf), rect(CUT, 0, 0, BASE_W, BASE_H)])


def instrument_panel(ply):
    sx, sy, gx, gy, gr = 55.0, 38.0, 60.4, 38.0, 34.0
    cuts = servo_cutout(sx, sy) + [circle(CUT, 135, 34, 3.6), circle(CUT, 115, 66, 2.55),
                                   circle(CUT, 155, 66, 2.55)]
    art = [arc(ENG, gx, gy, gr, 20, 160)]
    for i in range(9):
        a, ln = math.radians(160 - 17.5 * i), (8 if i in (0, 4, 8) else 5)
        art.append(poly(ENG, [(gx + gr * math.cos(a), gy + gr * math.sin(a)),
                              (gx + (gr - ln) * math.cos(a), gy + (gr - ln) * math.sin(a))]))
    art += (label("PIR", 115, 53, 5 / 12) + label("RIPPLE", 155, 53, 5 / 12)
            + label("CALM", 21.4, 40, 4 / 12) + label("MOVING", 105.3, 40, 4 / 12))
    body = move(cuts + art, 0, ply)
    return check_holes(body + [rect(CUT, 0, 0, PANEL_W, PANEL_H + ply)], 1.0)


def room_display_base(ply, kerf, acrylic):
    parts = ([align_holes() + [rect(CUT, 0, 0, BASE_W, BASE_H)]] + [spacer() for _ in range(5)]
             + [top_plate(ply, kerf, acrylic)])
    ents = []
    for i, part in enumerate([check_holes(p, 3.0) for p in parts] + [instrument_panel(ply)]):
        ents += move(part, (i % 2) * (BASE_W + GAP), (i // 2) * (BASE_H + GAP))
    return ents


# ---------- DXF writer / reader ----------
PRELUDE = ("0 SECTION 2 HEADER 9 $ACADVER 1 AC1009 9 $INSUNITS 70 4 0 ENDSEC 0 SECTION 2 TABLES "
           "0 TABLE 2 LTYPE 70 1 0 LTYPE 2 CONTINUOUS 70 0 3 Solid 72 65 73 0 40 0.0 0 ENDTAB "
           "0 TABLE 2 LAYER 70 2 0 LAYER 2 CUT 70 0 62 1 6 CONTINUOUS "
           "0 LAYER 2 ENGRAVE 70 0 62 5 6 CONTINUOUS 0 ENDTAB 0 ENDSEC 0 SECTION 2 ENTITIES").split()


def _entity_rows(e):
    kind, layer = e[0], e[1]
    rows = [0, {"P": "POLYLINE", "C": "CIRCLE", "A": "ARC"}[kind], 8, layer, 62, COLORS[layer]]
    if kind == "P":
        rows += [66, 1, 70, 0]
        for x, y in e[2]:
            rows += [0, "VERTEX", 8, layer, 10, f"{x:.4f}", 20, f"{y:.4f}", 30, "0.0"]
        return rows + [0, "SEQEND", 8, layer]
    for code, val in zip((10, 20, 30, 40, 50, 51), (e[2], e[3], 0.0) + e[4:]):
        rows += [code, f"{val:.4f}"]
    return rows


def dxf_text(ents):
    rows = list(PRELUDE)
    for e in ents:
        rows += _entity_rows(e)
    return "\n".join(str(r) for r in rows + [0, "ENDSEC", 0, "EOF"]) + "\n"


def read_dxf(path):
    """Tiny independent parser for the entities we write."""
    with open(path, encoding="ascii") as f:
        lines = [ln.strip() for ln in f]
    recs = []
    for code, val in zip(lines[0::2], lines[1::2]):
        if code == "0":
            recs.append((val, {}))
        elif recs:
            recs[-1][1].setdefault(code, []).append(val)
    start = next(i for i, (n, d) in enumerate(recs)
                 if n == "SECTION" and d.get("2") == ["ENTITIES"]) + 1
    ents, pts, layer = [], None, None
    for name, d in recs[start:]:
        if name == "ENDSEC":
            break
        num = lambda c: float(d[c][0])  # noqa: E731
        if name == "POLYLINE":
            pts, layer = [], d["8"][0]
        elif name == "VERTEX":
            pts.append((num("10"), num("20")))
        elif name == "SEQEND":
            ents.append(("P", layer, tuple(pts)))
        elif name in ("CIRCLE", "ARC"):
            vals = [num(c) for c in ("10", "20", "40") + (("50", "51") if name == "ARC" else ())]
            ents.append((name[0], d["8"][0]) + tuple(vals))
        else:
            raise ValueError(f"unexpected entity {name}")
    return ents


def verify(ents, parsed):
    """Round-trip and sanity checks; returns (closed polyline count, entity count)."""
    assert len(parsed) == len(ents), "entity count changed after round trip"
    assert {e[1] for e in parsed} <= set(COLORS), "unexpected layer"
    for a, b in zip(bbox(ents), bbox(parsed)):
        assert abs(a - b) < 1e-3, "bbox changed after round trip"
    assert min(bbox(parsed)[:2]) >= 0, "negative coordinate"
    seen = set()
    for e in (e for e in parsed if e[0] == "P"):
        for a, b in zip(e[2], e[2][1:]):
            key = tuple(sorted([(round(a[0], 3), round(a[1], 3)), (round(b[0], 3), round(b[1], 3))]))
            assert key not in seen, f"duplicate segment {key}"
            seen.add(key)
    return sum(1 for e in parsed if e[0] == "P" and e[2][0] == e[2][-1]), len(parsed)


def preview(ents, path, title):
    x0, y0, x1, y1 = bbox(ents)
    w, h = x1 - x0, y1 - y0
    scale = 9.0 / max(w, h)
    fig, ax = plt.subplots(figsize=(w * scale + 1.5, h * scale + 1.5))
    for e in ents:
        xs, ys = zip(*sample(e))
        ax.plot(xs, ys, color=PLOT_COLOR[e[1]], linewidth=0.9)
    ax.set_aspect("equal")
    ax.set_title(f"{title} - {w:.1f} x {h:.1f} mm  (red=CUT, blue=ENGRAVE)")
    ax.grid(True, linewidth=0.2)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ply", type=float, default=3.0, help="plywood thickness (mm)")
    ap.add_argument("--acrylic", type=float, default=3.0, help="acrylic thickness (mm)")
    ap.add_argument("--kerf", type=float, default=0.15, help="laser kerf (mm)")
    ap.add_argument("--out", default=".", help="output folder")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    files = {"node_stand": node_stand(a.ply, a.kerf), "room_display_acrylic": room_display_acrylic(a.ply),
             "room_display_base": room_display_base(a.ply, a.kerf, a.acrylic)}
    for name, ents in files.items():
        path = os.path.join(a.out, name + ".dxf")
        with open(path, "w", encoding="ascii", newline="\n") as f:
            f.write(dxf_text(ents))
        closed, count = verify(ents, read_dxf(path))
        x0, y0, x1, y1 = bbox(ents)
        print(f"{name}.dxf: {count} entities ({closed} closed polylines), "
              f"bbox ({x0:.2f},{y0:.2f})-({x1:.2f},{y1:.2f}) = {x1 - x0:.2f} x {y1 - y0:.2f} mm")
        preview(read_dxf(path), os.path.join(a.out, name + ".png"), name)
    bb = bbox(files["node_stand"])
    assert bb[2] - bb[0] <= MAX_SHEET[0] and bb[3] - bb[1] <= MAX_SHEET[1], "stand sheet too big"


if __name__ == "__main__":
    main()
