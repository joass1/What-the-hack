# RIPPLE laser-cut parts (v3)

Laser: AEON Nova 10 (bed 980 x 680 mm). Units are millimetres.
In every file: **red lines (layer CUT) = cut through**, **blue lines (layer ENGRAVE) = engrave only**.
Open the `.png` next to each `.dxf` to see what it looks like before cutting.

## What to ask the FabLab for

| File | Material | Drawing size | What is on it |
|------|----------|--------------|---------------|
| `node_stand.dxf` | plywood | 379 x 400 mm | 2 masts (T-shaped) + 4 feet = 2 stands |
| `room_display_acrylic.dxf` | clear acrylic | 229 x 133 mm | the room sign (with a servo cut-out) + 3 needles + 3 louvre flaps |
| `room_display_base.dxf` | plywood | 423 x 409 mm | 1 bottom plate, 5 LED frames, 1 top plate (2 slots), 1 instrument panel |
| `sensor_box.dxf` | plywood | 285 x 116 mm | 6 panels of a sealed box (no lens, no opening) for the kit-sensor board |

Ask them: "What thickness is your plywood and acrylic?" Default is 3 mm.
**Before cutting everything**, test-fit: cut one stand (a mast and a foot) and one base layer (the top plate) first and check the slots are snug. The fit depends on their laser.

## If the thickness is not 3 mm

Run this in this folder (needs Python with matplotlib; keep all the `.py` files together), then use the new files:

    python make_cad.py --ply 5 --acrylic 5

Options: `--ply` plywood thickness, `--acrylic` acrylic thickness, `--kerf` laser cut width (default 0.15), `--out` output folder.
If a slot is too tight or loose, change `--kerf` (bigger kerf = looser slot).
With thicker plywood the LED channel gets deeper (5 layers), so the LED boards sit lower: raise them with a card or foam pad so they nearly touch the acrylic.

## Stand (node_stand.dxf)

1. Each stand = 1 T-shaped mast (round hole in it) + 2 feet (the long 170 mm pieces).
2. Slide a foot onto the mast: the foot's notch goes over the mast, the mast's notch goes over the foot. Bottoms end up flush. The two slots are near the ends of the wide bottom, so the stand is stable.
3. Stick the breadboard on the plain top area of the mast (adhesive back). The ESP32 is about 350 mm above the table.
4. Run the cable through the round hole under the breadboard.

## Room display: base, sign and panel

Layers, bottom to top: the solid plate, the 5 frames, the top plate. All the same 210 x 100 mm, with 3 mm corner holes for pins or glue.

1. Stack the layers. Keep the wire notch of every frame at the **back** (the long edge far from the panel slot). Pin or glue.
2. The top plate has two slots: the **front slot** takes the instrument panel, the **back slot** takes the acrylic sign. Both pieces have a short tab on the bottom that drops into its slot (the tab is as deep as the plywood is thick; glue it).
3. The frames make a hollow channel under the acrylic slot. Put the 4 RGB LED modules (KY-016, 15 mm wide boards) lying flat in the channel, LEDs pointing **up** at the bottom edge of the acrylic, spaced evenly (about 45 mm apart). Wires leave through the notch at the back.
4. The breadboards for the room node sit on the table behind the base. Wires from the base notch go to them.

### Instrument panel (plywood, front slot)

- The gauge servo (SG90) screws or hot-glues into the rectangular cut-out **from behind**. Glue the needle onto the servo horn. The engraved arc is the scale: CALM on the left, MOVING on the right.
- The 7.2 mm hole is for the rotary encoder shaft (add a knob).
- Five 5 mm LED holes in a row, labelled MOTION, SOUND, SHAKE, NEAR and RIPPLE. A short engraved line separates RIPPLE from the four kit sensors.
- Each lamp is a 5 mm LED with its own 220 ohm resistor. Wire them to the board pins: 17 = MOTION, 13 = SOUND, 40 = SHAKE, 41 = NEAR, 18 = RIPPLE.

### Acrylic sign

- The louvre servo (SG90) goes through the rectangular cut-out in the sign (where the air conditioner is drawn). Glue one louvre flap onto its horn. The airflow strokes are engraved below it.
- Spare needles and flaps are cut from the same acrylic sheet next to the sign (3 each: use the extras as spares or for different looks).
- Light enters from the bottom edge, so the engraved lines glow.

## Sensor box (sensor_box.dxf)

A closed box, inside size 100 x 60 x 40 mm, for the ESP32-S3 on a mini breadboard. It has no lens and no opening facing the room. The only gap is a small 12 x 7 mm notch for the USB cable at the bottom of one short end wall.

1. Cut the 6 panels. Put each panel with the engraved face up when engraving: the wall with the words RIPPLE / NO CAMERA NO LENS is a long side wall, and that face is the outside.
2. The 4 walls and the bottom lock together with finger joints. Push them together; glue only if loose. The notch wall is a short end wall.
3. Put the board inside and feed the USB cable through the notch.
4. The lid also has fingers. Do not glue the lid: it is a friction fit and lifts off for access.
5. Test-fit one corner first. If the joints are too tight or loose, change `--kerf` and re-run.
