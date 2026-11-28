"""Generate RIPPLE laser-cutter DXF files (AEON Nova 10, mm) plus PNG previews.

Usage: python make_cad.py --ply 3.0 --acrylic 3.0 --kerf 0.15 --out .
CUT = layer CUT (colour 1, red); ENGRAVE = layer ENGRAVE (colour 5, blue).
Entities are tuples: ("P", layer, pts) polyline, ("C", layer, cx, cy, r),
("A", layer, cx, cy, r, a0, a1). Y is up; the front of the base is y = 0.
"""
import argparse
import math
import os

from dxf_io import dxf_text, preview, read_dxf, verify
from finger_box import box_panels, check_joints
from geom import (CUT, ENG, arc, arc_pts, bbox, check_art_clear, check_holes, circle, label, move, poly,
                  rect, rounded_rect, sample)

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
LED_NAMES = ("MOTION", "SOUND", "SHAKE", "NEAR", "RIPPLE")
BOX_INSIDE, USB_NOTCH, MAX_BOX = (100.0, 60.0, 40.0), (12.0, 7.0), 300.0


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
    led_x = [100 + 17 * i for i in range(5)]
    cuts = servo_cutout(sx, sy) + [circle(CUT, 135, 34, 3.6)] + [circle(CUT, x, 68, 2.55) for x in led_x]
    art = [arc(ENG, gx, gy, gr, 20, 160)]
    for i in range(9):
        a, ln = math.radians(160 - 17.5 * i), (8 if i in (0, 4, 8) else 5)
        art.append(poly(ENG, [(gx + gr * math.cos(a), gy + gr * math.sin(a)),
                              (gx + (gr - ln) * math.cos(a), gy + (gr - ln) * math.sin(a))]))
    art += label("CALM", 21.4, 40, 4 / 12) + label("MOVING", 105.3, 40, 4 / 12)
    for i, (word, x) in enumerate(zip(LED_NAMES, led_x)):  # alternate rows so neighbours never touch
        art += label(word, x, 58.5 if i % 2 == 0 else 53.0, 3.5 / 12)
    art.append(poly(ENG, [(159.5, 63), (159.5, 73)]))  # divider: RIPPLE stands apart
    body = move(cuts + art, 0, ply)
    return check_art_clear(check_holes(body + [rect(CUT, 0, 0, PANEL_W, PANEL_H + ply)], 1.0), 3.0)


def room_display_base(ply, kerf, acrylic):
    parts = ([align_holes() + [rect(CUT, 0, 0, BASE_W, BASE_H)]] + [spacer() for _ in range(5)]
             + [top_plate(ply, kerf, acrylic)])
    ents = []
    for i, part in enumerate([check_holes(p, 3.0) for p in parts] + [instrument_panel(ply)]):
        ents += move(part, (i % 2) * (BASE_W + GAP), (i // 2) * (BASE_H + GAP))
    return ents


# ---------- sealed sensor box (plywood) ----------
def nest(parts, cols):
    """Row-pack parts left to right, GAP mm between bounding boxes."""
    out, x, y, row_h = [], 0.0, 0.0, 0.0
    for i, part in enumerate(parts):
        if i and i % cols == 0:
            x, y, row_h = 0.0, y + row_h + GAP, 0.0
        x0, y0, x1, y1 = bbox(part)
        out += move(part, x - x0, y - y0)
        x, row_h = x + x1 - x0 + GAP, max(row_h, y1 - y0)
    return out


def sensor_box(ply, kerf):
    panels = box_panels(ply, kerf, BOX_INSIDE, {"left": USB_NOTCH})
    pairs = check_joints(panels, ply)
    print(f"sensor_box: {len(pairs)} joined edge pairs checked complementary")
    lo = BOX_INSIDE[0] + 2 * ply
    text = label("RIPPLE", lo / 2, 26, 9 / 12) + label("NO CAMERA  NO LENS", lo / 2, 14, 4 / 12)
    parts = []
    for name in ("bottom", "top", "left", "front", "back", "right"):
        parts.append([poly(CUT, panels[name]["cut"], closed=True)] + (text if name == "front" else []))
    ents = nest(parts, 3)
    bb = bbox(ents)
    assert bb[2] - bb[0] <= MAX_BOX and bb[3] - bb[1] <= MAX_BOX, "box sheet too big"
    return ents


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ply", type=float, default=3.0, help="plywood thickness (mm)")
    ap.add_argument("--acrylic", type=float, default=3.0, help="acrylic thickness (mm)")
    ap.add_argument("--kerf", type=float, default=0.15, help="laser kerf (mm)")
    ap.add_argument("--out", default=".", help="output folder")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    files = {"node_stand": node_stand(a.ply, a.kerf), "room_display_acrylic": room_display_acrylic(a.ply),
             "room_display_base": room_display_base(a.ply, a.kerf, a.acrylic),
             "sensor_box": sensor_box(a.ply, a.kerf)}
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
