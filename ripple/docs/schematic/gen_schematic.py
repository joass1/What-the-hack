"""Draw the Ripple wiring schematic as one SVG, from the pin table in firmware/room_test/WIRING.md.

Usage: python gen_schematic.py ../schematic.svg
The board is an ESP32-S3-DevKitC-1 v1.1 drawn with its real header order (antenna at the top).
Parts on the left use header J1, parts on the right use header J3, each listed in pin order so no wires cross.
"""
import sys
from xml.sax.saxutils import escape

# Real header order, top (antenna end) to bottom (USB end).
J1 = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10", "11", "12", "13", "14", "5V", "G"]
J3 = ["G", "43", "44", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0", "45", "48", "47", "21", "20", "19", "G", "G"]

OUT, IN = "out", "in"
# name, module, signals [(gpio, label on the module)], power [(module pin, net)], note, kind, group
LEFT = [
    ("Room light", "2 x RGB module (HW-479 / KY-016) in parallel", [("4", "R"), ("5", "G"), ("6", "B")], [("−", "G")],
     "Modules without resistors: 220 Ω in each colour wire", OUT, None),
    ("SOUND rival", "Microphone module (KY-037 / KY-038)", [("7", "D0")], [("+", "3V3"), ("G", "G")], "A0 not connected. Blue screw: light just off when quiet", IN, None),
    ("SHAKE rival", "Shock or tap module (KY-002 / KY-031)", [("15", "S")], [("+", "3V3"), ("−", "G")], "Taped to the desk or chair", IN, None),
    ("NEAR rival", "IR proximity module (KY-032 \"Avoid\")", [("16", "OUT")], [("+", "3V3"), ("GND", "G")], "Leave the EN jumper on", IN, None),
    ("MOTION lamp", "LED on the panel", [("17", "long leg, via 220 Ω")], [("short leg", "G")], "", OUT, None),
    ("RIPPLE lamp", "Green LED on the panel", [("18", "long leg, via 220 Ω")], [("short leg", "G")], "Green may need 100 Ω to be bright at 3.3 V", OUT, None),
    ("Timeout knob", "Rotary encoder (KY-040)", [("8", "CLK"), ("9", "DT"), ("10", "SW")], [("+", "3V3"), ("GND", "G")],
     "+ must be 3V3: its pull-ups feed CLK and DT", IN, None),
    ("Louvre servo", "SG90 in the acrylic sign (air-con flap)", [("11", "orange (signal)")], [("red", "5V"), ("brown", "G")], "", OUT, None),
    ("Gauge servo", "SG90 in the panel (needle)", [("12", "orange (signal)")], [("red", "5V"), ("brown", "G")], "470 to 1000 µF across 5V and G if the board resets", OUT, None),
    ("SOUND lamp", "LED on the panel", [("13", "long leg, via 220 Ω")], [("short leg", "G")], "", OUT, None),
    ("Buzzer", "Passive buzzer (KY-006)", [("14", "S")], [("−", "G")], "Middle pin not connected", OUT, None),
]
RIGHT = [
    ("Temperature", "DHT11 module", [("1", "S (data)")], [("+", "3V3"), ("−", "G")], "", IN, None),
    ("Room light level", "Photoresistor module (KY-018)", [("2", "S")], [("+", "3V3"), ("−", "G")], "", IN, None),
    ("IR receiver", "HW-490 / KY-022", [("42", "S")], [("+", "3V3"), ("−", "G")], "Learns a remote's OFF and ON buttons", IN, "ir"),
    ("NEAR lamp", "LED on the panel", [("41", "long leg, via 220 Ω")], [("short leg", "G")], "", OUT, None),
    ("SHAKE lamp", "LED on the panel", [("40", "long leg, via 220 Ω")], [("short leg", "G")], "", OUT, None),
    ("IR LED", "HW-481 / KY-005", [("47", "S")], [("+", "3V3"), ("−", "G")], "Replays OFF / ON at 38 kHz, under 1 m from the device", OUT, "ir"),
    ("Relay", "KY-019 relay module", [("21", "S")], [("+", "5V"), ("−", "G")], "COM / NO switch a 5 V USB fan or lamp only. Never mains.", OUT, None),
]

C = {
    "bg": "#ffffff", "fg": "#17222a", "muted": "#56656d", "rule": "#cad4d5", "box": "#f6f8f8",
    "pcb": "#1d3b34", "pcb_text": "#e8f2ee", "pcb_dim": "#7f9a92", "metal": "#b8c0c4", "pad": "#e0b54a",
    OUT: "#2f6fd6", IN: "#2b8a3e", "5V": "#d64541", "3V3": "#e08a1e", "G": "#222222", "ir": "#cf3f2a",
}
FONT = "font-family=\"Segoe UI, Helvetica, Arial, sans-serif\""

W, PITCH = 1500, 28
BX0, BX1, BY0 = 625, 875, 112          # board left / right edge, top
PIN_Y0 = BY0 + 70
BOX_W = 300
LX1 = 395                                # right edge of the left boxes
RX0 = 1105                               # left edge of the right boxes
INFO_X = 660                             # notes go under the board, clear of the left-hand wires
TITLE_H, ROW_H, PWR_H, NOTE_H, PAD = 24, 19, 22, 17, 9


def t(x, y, s, size=13, weight=400, fill=None, anchor="start", italic=False):
    st = ' font-style="italic"' if italic else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" {FONT} font-size="{size}" font-weight="{weight}" '
            f'fill="{fill or C["fg"]}" text-anchor="{anchor}"{st}>{escape(s)}</text>')


def pin_y(header, gpio):
    return PIN_Y0 + header.index(gpio) * PITCH


def box_h(part):
    _, _, sig, _, note, _, _ = part
    return TITLE_H + 16 + len(sig) * ROW_H + PWR_H + (NOTE_H if note else 0) + PAD


def stack(parts, header):
    """Place boxes top to bottom in pin order, each as close to its first pin as the stack allows."""
    ys, y = [], 100
    for p in parts:
        want = pin_y(header, p[2][0][0]) - TITLE_H - 16 - 6
        y = max(y, want - 40)
        ys.append(y)
        y += box_h(p) + 12
    return ys


def net_chip(x, y, pin, net):
    label = f"{pin} → {net}"
    w = 9 + len(label) * 6.6
    col = C[net]
    return (f'<rect x="{x:.1f}" y="{y - 12:.1f}" width="{w:.1f}" height="17" rx="8.5" fill="{col}" fill-opacity="0.12" stroke="{col}"/>'
            + t(x + w / 2, y + 0.5, label, 11.5, 600, col, "middle")), w


def draw_part(part, x0, y0, side, header):
    name, module, sig, power, note, kind, group = part
    h = box_h(part)
    out = []
    dash = ' stroke-dasharray="5 4"' if group == "ir" else ""
    edge = C["ir"] if group == "ir" else C["rule"]
    out.append(f'<rect x="{x0}" y="{y0:.1f}" width="{BOX_W}" height="{h:.1f}" rx="7" fill="{C["box"]}" stroke="{edge}"{dash}/>')
    out.append(t(x0 + 12, y0 + 19, name, 14.5, 700))
    if group == "ir":
        out.append(t(x0 + BOX_W - 12, y0 + 19, "on the BEACON", 11, 700, C["ir"], "end"))
    out.append(t(x0 + 12, y0 + 35, module, 11.5, 400, C["muted"]))
    wires = []
    for i, (gpio, label) in enumerate(sig):
        py = y0 + TITLE_H + 16 + 13 + i * ROW_H
        if side == "L":
            px = x0 + BOX_W
            out.append(t(px - 12, py + 4, label, 12.5, 600, C[kind], "end"))
        else:
            px = x0
            out.append(t(px + 12, py + 4, label, 12.5, 600, C[kind]))
        out.append(f'<circle cx="{px}" cy="{py:.1f}" r="3.6" fill="{C[kind]}"/>')
        wires.append((gpio, px, py, kind))
    cy = y0 + TITLE_H + 16 + len(sig) * ROW_H + 15
    cx = x0 + 12
    for pin, net in power:
        chip, w = net_chip(cx, cy, pin, net)
        out.append(chip)
        cx += w + 6
    if note:
        out.append(t(x0 + 12, cy + 19, note, 11, 400, C["muted"], italic=True))
    return out, wires


def wire(gpio, px, py, kind, side, header):
    by = pin_y(header, gpio)
    bx = BX0 if side == "L" else BX1
    s1 = bx - 34 if side == "L" else bx + 34
    s2 = px + 30 if side == "L" else px - 30
    col = C[kind]
    return (f'<polyline points="{bx},{by} {s1},{by} {s2},{py:.1f} {px},{py:.1f}" fill="none" stroke="{col}" '
            f'stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>'
            + t((bx + s1) / 2, by - 5, gpio, 11, 700, col, "middle"))


def draw_board(used_l, used_r):
    out = []
    bh = PIN_Y0 - BY0 + 21 * PITCH + 60
    out.append(f'<rect x="{BX0}" y="{BY0}" width="{BX1 - BX0}" height="{bh}" rx="10" fill="{C["pcb"]}"/>')
    mx0, mx1 = BX0 + 62, BX1 - 62
    out.append(f'<rect x="{mx0}" y="{BY0 + 10}" width="{mx1 - mx0}" height="150" rx="4" fill="{C["metal"]}"/>')
    out.append(t((BX0 + BX1) / 2, BY0 + 30, "antenna end", 11, 600, "#4a5559", "middle"))
    out.append(t((BX0 + BX1) / 2, BY0 + 92, "ESP32-S3", 15, 700, "#2a3236", "middle"))
    out.append(t((BX0 + BX1) / 2, BY0 + 110, "WROOM-1 N16R8", 11, 600, "#2a3236", "middle"))
    out.append(t((BX0 + BX1) / 2, BY0 + 215, "ROOM BOARD", 17, 700, C["pcb_text"], "middle"))
    out.append(t((BX0 + BX1) / 2, BY0 + 234, "DevKitC-1 v1.1", 12, 400, C["pcb_dim"], "middle"))
    out.append(t((BX0 + BX1) / 2, BY0 + 300, "on-board RGB LED", 11, 400, C["pcb_dim"], "middle"))
    out.append(t((BX0 + BX1) / 2, BY0 + 315, "= GPIO38, no wire", 11, 400, C["pcb_dim"], "middle"))
    out.append(t(BX0 + 14, BY0 + 50, "J1", 11, 700, C["pcb_dim"]))
    out.append(t(BX1 - 14, BY0 + 50, "J3", 11, 700, C["pcb_dim"], "end"))
    for header, x, used, anchor, dx in ((J1, BX0, used_l, "start", 14), (J3, BX1, used_r, "end", -14)):
        for i, name in enumerate(header):
            y = PIN_Y0 + i * PITCH
            on = name in used or name in ("3V3", "5V", "G")
            out.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{C["pad"] if on else "#5c6f69"}" stroke="{C["pcb"]}" stroke-width="1.5"/>')
            col = C.get(name, C["pcb_text"]) if name in ("3V3", "5V") else (C["pcb_text"] if on else C["pcb_dim"])
            if name in ("3V3", "5V"):
                col = "#ffb070" if name == "3V3" else "#ff8d86"
            out.append(t(x + dx, y + 4.5, name, 12.5, 700 if on else 400, col, anchor))
    uy = BY0 + bh
    for ux, lab in ((BX0 + 70, "UART port (use this)"), (BX1 - 70, "USB port")):
        out.append(f'<rect x="{ux - 18}" y="{uy - 8}" width="36" height="14" rx="3" fill="{C["metal"]}"/>')
        out.append(t(ux, uy + 24, lab, 11.5, 600, C["muted"], "middle"))
    return out, uy


def rails(y_top):
    """Power rules strip: where 5V, 3V3 and G come from."""
    """Power rules, drawn in the free space under the board and right of the left-hand wires."""
    out = [t(INFO_X, y_top, "Power", 15, 700)]
    items = [("5V", ["5V pin: both servos' red wire and the relay's +.", "Nothing else."]),
             ("3V3", ["3V3 pins: every sensor's +, the knob's + and both IR", "modules' +. The GPIOs are 3.3 V only."]),
             ("G", ["G pins: every −, GND, brown wire and LED short leg,", "joined on one ground row."])]
    for i, (net, lines) in enumerate(items):
        y = y_top + 30 + i * 46
        out.append(f'<line x1="{INFO_X}" y1="{y - 4}" x2="{INFO_X + 50}" y2="{y - 4}" stroke="{C[net]}" stroke-width="4" stroke-linecap="round"/>')
        for k, line in enumerate(lines):
            out.append(t(INFO_X + 62, y + k * 17, line, 13, 400))
    return out, y_top + 30 + 3 * 46


def overview(y):
    out = [t(INFO_X, y, "The three boards", 15, 700)]
    boxes = [("BEACON", "sends Wi-Fi packets 100 times a second", "carries the IR receiver and IR LED", "power bank or charger"),
             ("SENSOR", "measures the radio, decides on the chip", "EMPTY / STILL / MOVING, in the sealed box", "laptop USB (for the dashboard)"),
             ("ROOM", "obeys the verdict", "everything on this sheet", "power bank or laptop")]
    bw, bh, gap = 330, 82, 34
    for i, (n, a, b, p) in enumerate(boxes):
        by = y + 14 + i * (bh + gap)
        out.append(f'<rect x="{INFO_X}" y="{by}" width="{bw}" height="{bh}" rx="7" fill="{C["box"]}" stroke="{C["rule"]}"/>')
        out.append(t(INFO_X + 12, by + 22, n, 14, 700))
        out.append(t(INFO_X + 12, by + 40, a, 12, 400))
        out.append(t(INFO_X + 12, by + 56, b, 12, 400, C["muted"]))
        out.append(t(INFO_X + 12, by + 73, "Power: " + p, 11.5, 600, C["muted"]))
        if i < 2:
            ax, ay = INFO_X + 40, by + bh
            out.append(f'<line x1="{ax}" y1="{ay + 4}" x2="{ax}" y2="{ay + gap - 3}" stroke="{C["fg"]}" stroke-width="1.8" marker-end="url(#arr)"/>')
            lab = "Wi-Fi packets over ESP-NOW" if i == 0 else "the verdict, over ESP-NOW"
            out.append(t(ax + 12, ay + gap / 2 + 4, lab, 11, 600, C["muted"]))
    notes = ["All three boards run the same sketch", "(ripple/firmware/ripple_node) and remember", "their role. The sensor needs no wiring",
             "beyond USB. The two IR modules (dashed,", "right) sit on the beacon in our build;", "the pins are the same on any board."]
    for k, line in enumerate(notes):
        out.append(t(INFO_X + bw + 30, y + 36 + k * 18, line, 12, 400, C["muted"]))
    return out, y + 14 + 3 * bh + 2 * gap


def main(path):
    ly, ry = stack(LEFT, J1), stack(RIGHT, J3)
    body, wires = [], []
    for part, y in zip(LEFT, ly):
        o, w = draw_part(part, LX1 - BOX_W, y, "L", J1)
        body += o
        wires += [wire(*wd, "L", J1) for wd in w]
    for part, y in zip(RIGHT, ry):
        o, w = draw_part(part, RX0, y, "R", J3)
        body += o
        wires += [wire(*wd, "R", J3) for wd in w]
    used_l = {g for p in LEFT for g, _ in p[2]}
    used_r = {g for p in RIGHT for g, _ in p[2]}
    board, board_bottom = draw_board(used_l, used_r)
    parts_bottom = max(ly[-1] + box_h(LEFT[-1]), ry[-1] + box_h(RIGHT[-1]))
    power, rules_bottom = rails(board_bottom + 80)
    boards, over_bottom = overview(rules_bottom + 30)
    H = max(parts_bottom, over_bottom) + 40
    head = [
        t(70, 48, "Ripple: wiring schematic", 26, 700),
        t(70, 72, "Room board, ESP32-S3-DevKitC-1 v1.1. Numbers are the GPIO numbers printed beside the header pins. "
                  "Blue wires drive outputs, green wires read inputs. Unplug USB before changing a wire.", 13, 400, C["muted"]),
    ]
    legend = [t(W - 70, 48, "Team CTFudders · What The Hack 2026", 12, 600, C["muted"], "end")]
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.0f}" width="{W}" height="{H:.0f}">',
           '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
           f'<path d="M0,0 L10,5 L0,10 z" fill="{C["fg"]}"/></marker></defs>',
           f'<rect width="100%" height="100%" fill="{C["bg"]}"/>']
    svg += head + legend + wires + board + body
    svg += power + boards
    svg.append("</svg>")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(svg) + "\n")
    print("wrote", path, f"{W}x{H:.0f}")


if __name__ == "__main__":
    main(sys.argv[1])
