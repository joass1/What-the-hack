"""Entity helpers, single-stroke font and hole checks shared by the CAD scripts.

Entities are tuples: ("P", layer, pts) polyline, ("C", layer, cx, cy, r),
("A", layer, cx, cy, r, a0, a1). Y is up.
"""
import math

CUT, ENG = "CUT", "ENGRAVE"
COLORS = {CUT: 1, ENG: 5}
PLOT_COLOR = {CUT: "red", ENG: "blue"}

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
    "D": [[(0, 0), (0, 12), (5, 12), (8, 9), (8, 3), (5, 0), (0, 0)]],
    "H": [[(0, 0), (0, 12)], [(8, 0), (8, 12)], [(0, 6), (8, 6)]],
    "K": [[(0, 0), (0, 12)], [(8, 12), (0, 5)], [(3.2, 7.8), (8, 0)]],
    "S": [[(8, 10), (6, 12), (2, 12), (0, 10), (0, 8), (2, 6), (6, 6), (8, 4), (8, 2), (6, 0), (2, 0), (0, 2)]],
    "T": [[(0, 12), (8, 12)], [(4, 12), (4, 0)]],
    "U": [[(0, 12), (0, 2), (2, 0), (6, 0), (8, 2), (8, 12)]],
    " ": [],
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


def check_art_clear(ents, margin):
    """Engraved points keep `margin` mm of clearance from every cut circle."""
    for h in (e for e in ents if e[0] == "C" and e[1] == CUT):
        for e in (e for e in ents if e[1] == ENG):
            for p in sample(e):
                assert math.dist(p, h[2:4]) - h[4] >= margin - 1e-6, f"engraving near hole {h[2:4]}"
    return ents
