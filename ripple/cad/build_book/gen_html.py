"""Build the Ripple build book page from parts.json (drawn from the real cut files)."""
import html
import json
import math
import sys

P = json.load(open(sys.argv[1]))
OUT = sys.argv[2]


# ---------------------------------------------------------------- svg helpers
def svg(w, h, body, pad=12, cls="dwg", label="", left=None, right=None):
    lp = pad if left is None else left
    rp = pad if right is None else right
    vb = f"{-lp:.1f} {-pad:.1f} {w + lp + rp:.1f} {h + 2 * pad:.1f}"
    return (f'<svg class="{cls}" viewBox="{vb}" role="img" aria-label="{html.escape(label)}" '
            f'preserveAspectRatio="xMidYMid meet">{body}</svg>')


def part(name, x=0, y=0):
    return f'<g transform="translate({x} {y})">{P[name]["body"]}</g>'


def text(x, y, s, size, cls="lbl", anchor="start", weight=None):
    w = f' font-weight="{weight}"' if weight else ""
    return (f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" '
            f'text-anchor="{anchor}"{w}>{html.escape(s)}</text>')


def callout(px, py, tx, ty, s, size, anchor="start", cls="lbl"):
    """Leader from a point on the drawing to a label."""
    dot = f'<circle class="pin-dot" cx="{px:.1f}" cy="{py:.1f}" r="{size * 0.22:.2f}"/>'
    line = f'<path class="lead" d="M{px:.1f} {py:.1f} L{tx:.1f} {ty:.1f}"/>'
    dy = size * 0.35
    lab = text(tx + (size * 0.4 if anchor == "start" else -size * 0.4), ty + dy, s, size, cls, anchor)
    return dot + line + lab


def dim_h(x1, x2, y, s, size):
    t = size * 0.5
    return (f'<path class="dim" d="M{x1} {y} L{x2} {y} M{x1} {y - t} L{x1} {y + t} M{x2} {y - t} L{x2} {y + t}"/>'
            + text((x1 + x2) / 2, y - size * 0.45, s, size, "dimt", "middle"))


def dim_v(x, y1, y2, s, size):
    t = size * 0.5
    mid = (y1 + y2) / 2
    return (f'<path class="dim" d="M{x} {y1} L{x} {y2} M{x - t} {y1} L{x + t} {y1} M{x - t} {y2} L{x + t} {y2}"/>'
            f'<text class="dimt" x="{x - size * 0.5:.1f}" y="{mid:.1f}" font-size="{size}" text-anchor="middle" '
            f'transform="rotate(-90 {x - size * 0.5:.1f} {mid:.1f})">{html.escape(s)}</text>')


def rect(x, y, w, h, cls, rx=0):
    return f'<rect class="{cls}" x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx}"/>'


def arrow(x1, y1, x2, y2, cls="arrow"):
    ang = math.atan2(y2 - y1, x2 - x1)
    a = 0.45
    L = 7
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a))
    p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return (f'<path class="{cls}" d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}"/>'
            f'<path class="{cls}-head" d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} Z"/>')


# ---------------------------------------------------------------- 1. booth layout
def booth():
    fs = 34
    b = []
    b.append(rect(0, 0, 1800, 750, "table", 14))
    b.append(text(900, -40, "PRESENTERS STAND THIS SIDE", fs * 0.8, "cap", "middle"))
    b.append(text(900, 1010, "JUDGES STAND THIS SIDE", fs * 0.8, "cap", "middle"))
    # stands at the front corners
    for cx, name, sub in ((200, "BEACON", "board + IR, on a stand"), (1600, "SENSOR", "sealed box, on a stand")):
        b.append(rect(cx - 85, 610, 170, 5, "ply"))
        b.append(rect(cx - 2.5, 540, 5, 150, "ply"))
        b.append(rect(cx - 70, 575, 140, 75, "stand-top", 6))
        b.append(text(cx, 470, name, fs, "lbl-strong", "middle"))
        b.append(text(cx, 508, sub, fs * 0.72, "lbl", "middle"))
    b.append('<path class="radio" d="M280 612 L1520 612"/>')
    b.append(text(900, 590, "radio path, 1.2 to 1.5 m", fs * 0.8, "radio-t", "middle"))
    b.append(dim_h(200, 1600, 715, "1.4 m (tape both feet to the table)", fs * 0.7))
    # visitor
    b.append('<circle class="visitor" cx="900" cy="860" r="70"/>')
    b.append(text(900, 872, "STAND HERE", fs * 0.62, "visitor-t", "middle"))
    b.append(text(900, 965, "tape mark, as close to the radio path as the table allows", fs * 0.62, "lbl", "middle"))
    # model room
    b.append(rect(795, 160, 210, 100, "ply"))
    b.append(rect(810, 190, 180, 5, "acrylic"))
    b.append(rect(810, 235, 180, 6, "ply-dark"))
    b.append(text(900, 140, "MODEL ROOM (base, sign, panel)", fs * 0.72, "lbl-strong", "middle"))
    b.append(rect(820, 40, 160, 70, "bboard", 6))
    b.append(text(900, 82, "room board + breadboards", fs * 0.6, "lbl", "middle"))
    # laptop and remote appliance
    b.append(rect(1250, 60, 330, 230, "laptop", 10))
    b.append(text(1415, 185, "LAPTOP (dashboard)", fs * 0.7, "lbl", "middle"))
    b.append(rect(130, 80, 260, 170, "appliance", 10))
    b.append(text(260, 160, "FAN or TV", fs * 0.7, "lbl-strong", "middle"))
    b.append(text(260, 198, "with an IR remote", fs * 0.6, "lbl", "middle"))
    b.append(arrow(200, 540, 230, 268, "ir"))
    b.append(text(255, 400, "infrared, under 1 m", fs * 0.6, "ir-t"))
    return svg(1800, 1000, "".join(b), pad=60, label="Booth layout seen from above")


# ---------------------------------------------------------------- 2. stands
def stand_front():
    fs = 12
    b = [part("mast")]
    # feet seen end-on, bottom flush
    for x in (9.57, 125.58):
        b.append(rect(x, 355, 4.86, 45, "ply"))
    b.append(rect(47, 22, 46, 34, "bboard", 3))
    b.append(rect(52, 16, 36, 10, "board", 2))
    b.append(callout(70, 40, 150, 30, "breadboard, stuck on", fs))
    b.append(callout(70, 115, 150, 115, "cable hole", fs))
    b.append(callout(12, 378, -18, 330, "foot, end-on", fs, "end"))
    b.append(dim_v(-12, 0, 400, "400", fs * 0.9))
    b.append(dim_h(0, 140, 420, "140", fs * 0.9))
    b.append(text(70, 455, "FRONT VIEW", fs * 1.05, "cap", "middle"))
    return svg(140, 455, "".join(b), pad=40, left=110, right=150, label="Stand, front view")


def stand_side():
    fs = 12
    b = [rect(0, 355, 170, 45, "ply"), rect(82.5, 0, 5, 400, "ply")]
    b.append(rect(83, 0, 4, 100, "bboard-edge"))
    b.append(callout(85, 200, 120, 160, "mast, edge-on", fs))
    b.append(callout(30, 377, 30, 330, "foot", fs))
    b.append(dim_h(0, 170, 420, "170", fs * 0.9))
    b.append(text(85, 455, "SIDE VIEW", fs * 1.05, "cap", "middle"))
    return svg(170, 455, "".join(b), pad=40, right=120, label="Stand, side view")


def stand_parts():
    fs = 11
    b = [part("mast"), part("foot", 175, 355), part("foot", 175, 290)]
    b.append(text(70, -10, "MAST x2", fs, "lbl-strong", "middle"))
    b.append(text(260, 280, "FOOT x4", fs, "lbl-strong", "middle"))
    b.append(callout(12, 389, -14, 420, "slot from below", fs * 0.9, "end"))
    b.append(callout(260, 360, 330, 340, "slot from above", fs * 0.9))
    return svg(345, 400, "".join(b), pad=30, left=110, right=40, label="Stand parts")


# ---------------------------------------------------------------- 3. base stack
def base_side():
    """Side view, front on the left: depth 100 across, layers exploded upwards."""
    fs = 6.4
    g = 9
    t = 5
    b = []
    names = ["bottom plate", "frame 1", "frame 2", "frame 3", "top plate (2 slots)"]
    y = 230
    for i, n in enumerate(names):
        top = y - i * (t + g)
        b.append(rect(0, top - t, 100, t, "ply"))
        if n.startswith("frame"):
            b.append(rect(61, top - t, 22, t, "channel"))
        if n.startswith("top"):
            b.append(rect(17.6, top - t, 4.86, t, "slot"))
            b.append(rect(70.4, top - t, 3.2, t, "slot"))
        b.append(text(106, top - 0.8, n, fs, "lbl"))
    top_y = y - 4 * (t + g) - t
    # panel and sign raised above their slots
    b.append(rect(17.6, top_y - 16 - 90, 4.86, 90, "ply-dark"))
    b.append(rect(70.4, top_y - 16 - 135, 3.2, 135, "acrylic"))
    b.append(arrow(20, top_y - 14, 20, top_y - 2))
    b.append(arrow(72, top_y - 14, 72, top_y - 2))
    b.append(text(14, top_y - 110, "PANEL", fs, "lbl-strong", "end"))
    b.append(text(14, top_y - 102, "front slot", fs * 0.9, "lbl", "end"))
    b.append(text(78, top_y - 145, "ACRYLIC SIGN", fs, "lbl-strong"))
    b.append(text(78, top_y - 137, "back slot", fs * 0.9, "lbl"))
    b.append(text(50, y + 52, "dashed = the LED channel inside each frame", fs * 0.9, "lbl", "middle"))
    b.append(dim_h(0, 20, y + 14, "20", fs * 0.9))
    b.append(dim_h(0, 72, y + 26, "72 from the front", fs * 0.9))
    b.append(text(0, y + 40, "FRONT", fs, "cap"))
    b.append(text(100, y + 40, "BACK", fs, "cap", "end"))
    return svg(100, y + 52, "".join(b), pad=24, left=60, right=80, label="Base, exploded side view")


def top_plate():
    fs = 7
    b = [part("top_plate")]
    b.append(callout(105, 80, 105, 116, "front slot: panel (5 mm)", fs, "middle"))
    b.append(callout(150, 28, 150, -10, "back slot: acrylic sign (3 mm)", fs, "middle"))
    b.append(text(105, 128, "FRONT EDGE", fs, "cap", "middle"))
    b.append(dim_h(0, 210, -22, "210", fs * 0.9))
    return svg(210, 130, "".join(b), pad=24, left=30, right=60, label="Top plate")


def frame():
    fs = 7
    b = [part("frame")]
    b.append(callout(105, 3, 140, -12, "wire notch: always at the BACK", fs))
    b.append(callout(30, 28, 30, 62, "LED channel", fs))
    b.append(text(105, 115, "FRONT EDGE", fs, "cap", "middle"))
    return svg(210, 115, "".join(b), pad=24, left=30, right=90, label="Frame")


# ---------------------------------------------------------------- 4. sign and LEDs
def leds_in_frame():
    fs = 7
    b = [part("frame")]
    for cx in (60, 150):
        b.append(rect(cx - 10, 20.5, 20, 15, "board", 2))
        b.append(f'<circle class="led" cx="{cx}" cy="28" r="3.2"/>')
    b.append('<path class="wire" d="M60 35 C60 46, 104 44, 104 0"/>')
    b.append('<path class="wire" d="M150 35 C150 46, 106 44, 106 0"/>')
    b.append(callout(60, 28, 40, 70, "RGB module, LED facing UP", fs))
    b.append(callout(150, 28, 170, 70, "second RGB module", fs))
    b.append(callout(105, 2, 150, -12, "wires out through the notch", fs))
    b.append(text(105, 115, "FRONT EDGE", fs, "cap", "middle"))
    return svg(210, 115, "".join(b), pad=24, left=30, right=110, label="LED modules in the frame channel")


def sign():
    fs = 7
    sx, sy = P["sign"]["servo"]
    b = [part("sign")]
    b.append(callout(sx, sy, 200, sy - 12, "louvre servo goes through here", fs))
    b.append(callout(sx, sy + 8, 200, sy + 14, "flap glued on its horn", fs))
    b.append(f'<path class="glow" d="M10 135 L170 135"/>')
    b.append(callout(90, 133, 90, 160, "bottom 5 mm drops into the back slot; light enters this edge", fs, "middle"))
    return svg(180, 160, "".join(b), pad=24, left=30, right=150, label="Acrylic sign")


# ---------------------------------------------------------------- 5. panel
LAMPS = [("MOTION", 17), ("SOUND", 13), ("SHAKE", 40), ("NEAR", 41), ("RIPPLE", 18)]


def panel():
    fs = 6.2
    sx, sy = P["panel"]["servo"]
    ex, ey = P["panel"]["encoder"][0]
    b = [part("panel")]
    b.append(callout(sx, sy, -8, sy + 22, "gauge servo, screwed in from BEHIND", fs, "end"))
    b.append(callout(sx + 5.4, sy, -8, sy - 24, "needle glued on the horn", fs, "end"))
    b.append(callout(ex, ey, 196, ey + 14, "knob (rotary encoder)", fs))
    for i, ((x, y), (name, pin)) in enumerate(zip(P["panel"]["leds"], LAMPS)):
        b.append(callout(x, y, x, -12 - (9 if i % 2 else 0), f"pin {pin}", fs * 0.95, "middle"))
    b.append(text(90, 101, "bottom 5 mm drops into the front slot", fs, "lbl", "middle"))
    return svg(180, 102, "".join(b), pad=34, left=130, right=95, label="Instrument panel")


# ---------------------------------------------------------------- 6. sensor box
def box_parts():
    fs = 7
    b = []
    layout = [("box_base", 0, 0, "BASE"), ("box_lid", 125, 0, "LID (not glued)"),
              ("box_front", 0, 88, "FRONT WALL (engraved face OUT)"), ("box_back", 125, 88, "BACK WALL"),
              ("box_end_notch", 0, 156, "END WALL with USB notch"), ("box_end", 125, 156, "END WALL")]
    for name, x, y, label in layout:
        b.append(part(name, x, y))
        b.append(text(x, y - 3, label, fs, "lbl-strong"))
    b.append(callout(35, 156 + 46.5, 95, 156 + 62, "USB notch", fs))
    return svg(235, 210, "".join(b), pad=16, label="Sensor box panels")


def iso(x, y, z):
    return ((x - y) * 0.866, (x + y) * 0.5 - z)


def poly(pts, cls):
    d = "M" + " L".join(f"{u:.1f} {v:.1f}" for u, v in pts) + " Z"
    return f'<path class="{cls}" d="{d}"/>'


def box_iso():
    L, W, H = 110, 70, 50
    fs = 7
    lift = 34
    P3 = {k: iso(*v) for k, v in {
        "A": (0, W, 0), "B": (L, W, 0), "C": (L, 0, 0),
        "A2": (0, W, H), "B2": (L, W, H), "C2": (L, 0, H), "D2": (0, 0, H)}.items()}
    b = [poly([P3["A"], P3["B"], P3["B2"], P3["A2"]], "ply"),
         poly([P3["B"], P3["C"], P3["C2"], P3["B2"]], "ply-dark")]
    # USB notch on the end wall (x = L), centred, 12 wide, 7 tall
    n = [iso(L, 29, 0), iso(L, 29, 7), iso(L, 41, 7), iso(L, 41, 0)]
    b.append(poly(n, "hole"))
    cu, cv = iso(L, 35, 3)
    b.append(f'<path class="cable" d="M{cu:.1f} {cv:.1f} C{cu + 30:.1f} {cv + 8:.1f}, {cu + 40:.1f} {cv + 30:.1f}, {cu + 70:.1f} {cv + 34:.1f}"/>')
    lid = [iso(0, W, H + lift), iso(L, W, H + lift), iso(L, 0, H + lift), iso(0, 0, H + lift)]
    b.append(poly(lid, "ply-light"))
    b.append(poly([P3["A2"], P3["B2"], P3["C2"], P3["D2"]], "opening"))
    mu, mv = iso(L / 2, W / 2, H + lift)
    b.append(arrow(mu, mv + 6, mu, mv + lift - 6))
    fu, fv = iso(L / 2, W, H / 2)
    b.append(callout(fu, fv, fu - 40, fv + 46, "RIPPLE / NO CAMERA NO LENS, facing out", fs, "end"))
    b.append(callout(cu, cv, cu + 40, cv - 40, "only the USB cable comes out", fs))
    b.append(callout(mu + 30, mv - 5, mu + 70, mv - 30, "lid lifts off", fs))
    b.append(text(fu - 10, fv - 6, "board inside, loose or taped", fs * 0.9, "lbl-onply", "middle"))
    us = [p[0] for p in P3.values()] + [p[0] for p in lid]
    vs = [p[1] for p in P3.values()] + [p[1] for p in lid]
    x0, y0 = min(us) - 120, min(vs) - 50
    w, h = max(us) - x0 + 130, max(vs) - y0 + 70
    return (f'<svg class="dwg" viewBox="{x0:.1f} {y0:.1f} {w:.1f} {h:.1f}" role="img" '
            f'aria-label="Sensor box assembled">{"".join(b)}</svg>')


# ---------------------------------------------------------------- 7. board pin map
LEFT = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10",
        "11", "12", "13", "14", "5V", "G"]
RIGHT = ["G", "TX", "RX", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0", "45", "48",
         "47", "21", "20", "19", "G", "G"]
USE = {
    "3V3": ("power", "+ of every sensor module"), "5V": ("power", "servo red wires, relay +"),
    "G": ("power", "all grounds"),
    "4": ("out", "room light R"), "5": ("out", "room light G"), "6": ("out", "room light B"),
    "7": ("in", "SOUND sensor D0"), "15": ("in", "SHAKE sensor S"), "16": ("in", "NEAR sensor OUT"),
    "17": ("out", "MOTION lamp"), "18": ("out", "RIPPLE lamp"), "13": ("out", "SOUND lamp"),
    "40": ("out", "SHAKE lamp"), "41": ("out", "NEAR lamp"),
    "8": ("in", "knob CLK"), "9": ("in", "knob DT"), "10": ("in", "knob SW"),
    "11": ("out", "louvre servo"), "12": ("out", "gauge servo"), "14": ("out", "buzzer"),
    "21": ("out", "relay S"), "1": ("in", "temp/humidity S"), "2": ("in", "light sensor S"),
    "42": ("ir", "IR receiver (beacon board)"), "47": ("ir", "IR LED (beacon board)"),
}


def pinmap():
    fs = 8.2
    top, step = 46, 13.2
    b = [rect(0, 0, 120, 372, "pcb", 6)]
    b.append(rect(28, 6, 64, 40, "can", 3))
    b.append(text(60, 30, "ESP32-S3", fs, "lbl-onpcb", "middle"))
    b.append(text(60, 41, "metal can", fs * 0.8, "lbl-onpcb", "middle"))
    b.append(rect(14, 350, 26, 16, "usb", 2))
    b.append(rect(80, 350, 26, 16, "usb", 2))
    b.append(text(27, 345, "UART", fs * 0.75, "lbl-onpcb", "middle"))
    b.append(text(93, 345, "USB", fs * 0.75, "lbl-onpcb", "middle"))
    b.append(text(60, 386, "cable goes in the UART socket", fs * 0.8, "lbl", "middle"))
    for side, pins in (("L", LEFT), ("R", RIGHT)):
        x = 10 if side == "L" else 110
        for i, name in enumerate(pins):
            y = top + i * step
            kind = USE.get(name, (None, None))[0]
            b.append(f'<circle class="pin {kind or "free"}" cx="{x}" cy="{y:.1f}" r="3.6"/>')
            tx = x + 7 if side == "L" else x - 7
            b.append(text(tx, y + fs * 0.33, name, fs * 0.82, "pinno", "start" if side == "L" else "end"))
            if kind:
                lx = -10 if side == "L" else 130
                b.append(f'<path class="lead-{kind}" d="M{x - 4 if side == "L" else x + 4} {y:.1f} L{lx} {y:.1f}"/>')
                b.append(text(lx - 3 if side == "L" else lx + 3, y + fs * 0.33, USE[name][1], fs,
                              f"use-{kind}", "end" if side == "L" else "start"))
    return (f'<svg class="dwg pinmap" viewBox="-160 -6 440 400" role="img" '
            f'aria-label="Room board pin map">{"".join(b)}</svg>')


# ---------------------------------------------------------------- parts list
PARTS = [
    ("mast", "Stand mast", "2", "2", "plywood", "140 x 400", "Step 1"),
    ("foot", "Stand foot", "4", "4", "plywood", "170 x 45", "Step 1"),
    ("bottom_plate", "Base bottom plate", "1", "1", "plywood", "210 x 100", "Step 2"),
    ("frame", "Base frame", "5", "3", "plywood", "210 x 100", "Step 2"),
    ("top_plate", "Base top plate", "1", "1", "plywood", "210 x 100", "Step 2"),
    ("panel", "Instrument panel (re-cut, 5 lamps)", "1", "1", "plywood", "180 x 90", "Step 4"),
    ("sign", "Room sign", "1", "1", "acrylic", "180 x 135", "Step 3"),
    ("needle", "Needle", "3", "1", "acrylic", "46 long", "Step 4"),
    ("flap", "Louvre flap", "3", "1", "acrylic", "40 x 10", "Step 3"),
    ("box_base", "Sensor box: base and lid", "2", "2", "plywood", "110 x 70", "Step 5"),
    ("box_front", "Sensor box: long walls", "2", "2", "plywood", "110 x 50", "Step 5"),
    ("box_end_notch", "Sensor box: end walls", "2", "2", "plywood", "70 x 50", "Step 5"),
]


def thumb(name):
    p = P[name]
    return svg(p["w"], p["h"], p["body"], pad=3, cls="thumb", label=name)


def parts_rows():
    rows = []
    for name, label, cut, use, mat, size, where in PARTS:
        rows.append(f'<tr><td class="tcell">{thumb(name)}</td><td><strong>{label}</strong></td>'
                    f'<td class="num">{cut}</td><td class="num">{use}</td><td><span class="mat {mat}">{mat}</span></td>'
                    f'<td class="num mono">{size}</td><td>{where}</td></tr>')
    return "\n".join(rows)


# ---------------------------------------------------------------- page
def step(n, title, intro, items, figs, sid):
    lis = "".join(f"<li>{i}</li>" for i in items)
    figures = "".join(f'<figure class="fig"><div class="scroll">{f}</div><figcaption>{c}</figcaption></figure>'
                      for f, c in figs)
    return f'''
<section class="step" id="{sid}" aria-labelledby="{sid}-h">
  <header class="step-head">
    <span class="step-no">{n}</span>
    <h2 id="{sid}-h">{title}</h2>
    <label class="done"><input type="checkbox" id="done-{sid}" data-step="{sid}"> Done</label>
  </header>
  <div class="step-body">
    <div class="instr"><p>{intro}</p><ol>{lis}</ol></div>
    <div class="figs">{figures}</div>
  </div>
</section>'''


STYLE = open(sys.argv[3], encoding="utf-8").read()

steps = [
    step("1", "Build the two stands",
         "Each stand is one T-shaped mast and two feet. Nothing is glued: the slots lock it together.",
         ["Take one mast and two feet.",
          "Turn a foot so its slot faces up. Lower the mast onto it so the two slots cross, at one end of the wide bottom.",
          "Do the same with the second foot at the other end. The bottoms of the mast and both feet end up level.",
          "If a joint is loose, a drop of wood glue fixes it. If it is too tight, sand the slot lightly.",
          "Later: stick a mini breadboard on the plain top of the mast and run the USB cable through the round hole."],
         [(stand_parts(), "The cut parts. The mast's two slots open downwards, the foot's slot opens upwards."),
          (stand_front(), "Assembled, from the front. Board about 35 cm above the table."),
          (stand_side(), "Assembled, from the side.")], "stands"),
    step("2", "Stack the base",
         "Five layers of 5 mm plywood, all 210 x 100 mm. With 5 mm wood use only three of the five frames.",
         ["Bottom: the plain plate (only four corner holes).",
          "Then three frames. Turn each one so its small wire notch is at the <strong>back</strong> edge. The channels line up.",
          "Top: the plate with two slots. The thicker slot (5 mm) is near the <strong>front</strong>, the thin one (3 mm) near the back.",
          "Line up the corner holes and glue the layers together with wood glue. Leave the slots clear.",
          "Do not put the sign or panel in yet: the LEDs go into the channel first (step 3)."],
         [(base_side(), "Side view, pulled apart. The LED channel sits right under the sign's slot."),
          (top_plate(), "Top plate, seen from above."),
          (frame(), "One frame, seen from above. Two are spare.")], "base"),
    step("3", "Light and fit the acrylic sign",
         "The LEDs sit in the channel and shine up into the bottom edge of the acrylic, so the engraved lines glow.",
         ["Lay the two RGB LED modules flat in the channel, LEDs pointing up, about a third of the way in from each end.",
          "Run their wires out through the notch at the back to the room board.",
          "Push the louvre servo into the rectangle on the sign from the back, and glue one acrylic flap onto its horn.",
          "Fit the horn only after the room board has moved the servo to its rest position.",
          "Drop the sign's bottom edge into the thin back slot. It should stand straight with the LEDs right under it."],
         [(leds_in_frame(), "Two RGB modules in the channel (seen from above, before the top plate goes on)."),
          (sign(), "The acrylic sign. Red = cut, blue = engraved art.")], "sign"),
    step("4", "Fit the instrument panel",
         "Use the re-cut panel with five lamp holes. Each lamp is a 5 mm LED with its own 220 ohm resistor.",
         ["Screw or hot-glue the gauge servo into its rectangle from behind, shaft towards the right end of the cut-out.",
          "Glue one acrylic needle onto the servo horn, after the room board has parked the servo at CALM.",
          "Push the rotary encoder's shaft through the round hole and put its nut on.",
          "Push the five LEDs through their holes from behind. Join all five short legs to one ground wire.",
          "Drop the panel's bottom edge into the thick front slot."],
         [(panel(), "The panel, seen from the front. Lamp names are engraved under each hole.")], "panel"),
    step("5", "Close the sensor box",
         "A box with no lens and no opening, so it is clear the sensor sees nothing. Only the USB cable comes out.",
         ["Find the six panels: base and lid (110 x 70), two long walls (110 x 50), two end walls (70 x 50).",
          "Press the four walls onto the base. The engraved wall faces out. The wall with the small notch is an end wall, notch at the bottom.",
          "Test one corner first. Glue only if a joint is loose.",
          "Put the sensor board inside, loose or taped, and feed its USB cable out through the notch.",
          "Push the lid on without glue so it can come off."],
         [(box_parts(), "The six panels as cut."),
          (box_iso(), "Assembled. The lid is shown lifted.")], "box"),
]

wiring = f'''
<section class="step" id="wiring" aria-labelledby="wiring-h">
  <header class="step-head">
    <span class="step-no">6</span>
    <h2 id="wiring-h">Wire the room board</h2>
    <label class="done"><input type="checkbox" id="done-wiring" data-step="wiring"> Done</label>
  </header>
  <div class="step-body">
    <div class="instr">
      <p>Board held with the metal can at the top and the USB sockets at the bottom. The number printed next to each pin on the board is the final word.</p>
      <ol>
        <li>Unplug the USB cable before you move any wire.</li>
        <li>Every sensor module's <code>+</code> goes to <strong>3V3</strong>. Only the servos' red wires and the relay's <code>+</code> go to <strong>5V</strong>.</li>
        <li>Every lamp LED gets its own 220 ohm resistor in series.</li>
        <li>Wire one part, test it with the <code>room_test</code> sketch, then the next. Order: room light, lamps, relay, knob, buzzer, servos, then the sensors if wires are left.</li>
        <li>The full table, by the labels printed on each module, is in <code>ripple/firmware/room_test/WIRING.md</code>.</li>
      </ol>
      <div class="legend">
        <span><i class="sw power"></i>power</span><span><i class="sw out"></i>output</span>
        <span><i class="sw in"></i>input</span><span><i class="sw ir"></i>beacon board only</span>
      </div>
    </div>
    <div class="figs"><figure class="fig"><div class="scroll">{pinmap()}</div>
      <figcaption>Room board pins. Pins 42 and 47 carry the infrared parts on the beacon board, not this one.</figcaption></figure></div>
  </div>
</section>'''

page = f'''<title>Ripple Build Book</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;600&display=swap">
<style>{STYLE}</style>
<div class="wrap">
  <header class="masthead">
    <p class="eyebrow">CTFudders · What The Hack 2026 · Green Intelligence</p>
    <h1>Ripple Build Book</h1>
    <p class="lede">How to put together every laser-cut part, drawn from the actual cut files for 5 mm plywood and 3 mm acrylic. Measurements are in millimetres.</p>
    <div class="key">
      <span><i class="k cut"></i>laser cut</span><span><i class="k eng"></i>engraved</span>
      <span><i class="k plyk"></i>plywood</span><span><i class="k acr"></i>acrylic</span>
    </div>
  </header>

  <section class="overview" aria-labelledby="ov-h">
    <h2 id="ov-h">The booth, seen from above</h2>
    <p>The beacon and the sensor stand at the two front corners of the table, 1.2 to 1.5 m apart. The judge stands between them. The model room sits in the middle, the laptop to one side.</p>
    <figure class="fig wide"><div class="scroll">{booth()}</div></figure>
  </section>

  <section class="parts" aria-labelledby="parts-h">
    <h2 id="parts-h">Check your parts</h2>
    <div class="scroll"><table>
      <thead><tr><th></th><th>Part</th><th class="num">Cut</th><th class="num">Use</th><th>Material</th><th class="num">Size (mm)</th><th>Where</th></tr></thead>
      <tbody>{parts_rows()}</tbody>
    </table></div>
    <p class="note">Your base sheet may also have an older panel with two lamp holes. Use the re-cut panel with five.</p>
  </section>

  {"".join(steps)}
  {wiring}

  <section class="final" aria-labelledby="final-h">
    <h2 id="final-h">Before the judges arrive</h2>
    <ol>
      <li>Stands on their tape marks, 1.2 to 1.5 m apart, boards at the same height.</li>
      <li>Everyone off the line between them. Press <kbd>C</kbd> on the laptop, or hold the knob for two seconds: the board learns the empty room in 10 seconds.</li>
      <li>Turn the knob so the motion sensor gives up after about 10 seconds.</li>
      <li>Point the beacon's infrared LED at the fan or TV, under a metre away.</li>
      <li>Laptop open on the dashboard. Close the lid during the pitch to show the boards decide on their own.</li>
    </ol>
  </section>
  <footer class="foot">Files: <code>ripple/cad/wood5_acrylic3/</code> · wiring: <code>ripple/firmware/room_test/WIRING.md</code> · steps: <code>ripple/BUILD.md</code></footer>
</div>
<script>
(function () {{
  var KEY = "ripple-build-book-done";
  var saved = {{}};
  try {{ saved = JSON.parse(localStorage.getItem(KEY) || "{{}}") || {{}}; }} catch (e) {{ saved = {{}}; }}
  document.querySelectorAll("input[data-step]").forEach(function (box) {{
    var id = box.getAttribute("data-step");
    box.checked = !!saved[id];
    box.closest(".step").classList.toggle("is-done", box.checked);
    box.addEventListener("change", function () {{
      saved[id] = box.checked;
      box.closest(".step").classList.toggle("is-done", box.checked);
      try {{ localStorage.setItem(KEY, JSON.stringify(saved)); }} catch (e) {{}}
    }});
  }});
}})();
</script>
'''
open(OUT, "w", encoding="utf-8").write(page)
print("wrote", OUT, len(page), "bytes")
