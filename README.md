# Ripple: the room that feels you through Wi-Fi

Team CTFudders, What The Hack 2026 (SUTD), theme Green Intelligence.

Ripple uses the ESP32-S3's own Wi-Fi radio as a presence sensor that can tell **empty**, **still** and **moving** apart, so the cooling stays on for a person sitting still and switches off when the room is really empty. The decision is made on the sensor board. A laser-cut model room acts on it, and an infrared beacon replays the OFF button of a real air-con, fan or TV.

**Everything for the submission is in [`ripple/`](ripple/). Start with [`ripple/README.md`](ripple/README.md).**

| What | Where |
|---|---|
| Firmware: one Arduino sketch for all three boards (beacon, sensor, room) | [`ripple/firmware/ripple_node/`](ripple/firmware/ripple_node/) |
| Laptop dashboard and detection reference (Python, FastAPI) | [`ripple/app/`](ripple/app/) |
| CAD: the laser-cut files we used (5 mm plywood, 3 mm acrylic, DXF) | [`ripple/cad/wood5_acrylic3/`](ripple/cad/wood5_acrylic3/) |
| Schematic and wiring | [`ripple/docs/schematic.svg`](ripple/docs/schematic.svg), [`ripple/firmware/room_test/WIRING.md`](ripple/firmware/room_test/WIRING.md) |
| Build book (drawings of every part) and 3D model of the booth | [`ripple/docs/build-book.html`](ripple/docs/build-book.html), [`ripple/docs/ripple-3d.html`](ripple/docs/ripple-3d.html) (download and open in a browser) |
| How to flash, place and run it | [`ripple/BUILD.md`](ripple/BUILD.md) |
| Evidence, prior art and what we claim | [`ripple/docs/evidence.md`](ripple/docs/evidence.md), [`ripple/docs/novelty-scan.md`](ripple/docs/novelty-scan.md) |

The other files at this level (`Build plan.md`, `firmware/`, `app/`, `cad/`) are from an earlier idea that we dropped on Saturday afternoon. They are kept for the record.
