"""Record raw lines from a Ripple node to a file, for replay and tuning.

Usage:  python record.py COM4 30 out.rpl ["sniff 1" ...]
Each saved line is "<host seconds since start>\t<line from the board>".
"""
import sys
import time

import serial

BAUD = 921600


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    port, seconds, out_path = sys.argv[1], float(sys.argv[2]), sys.argv[3]
    commands = sys.argv[4:]
    frames = 0
    with serial.Serial(port, BAUD, timeout=0.2) as ser, open(out_path, "w", encoding="ascii") as out:
        time.sleep(2.0)  # opening the port resets the board
        for cmd in commands:
            ser.write((cmd + "\n").encode())
            time.sleep(0.1)
        start = time.time()
        while time.time() - start < seconds:
            line = ser.readline().decode("ascii", "replace").strip()
            if not line:
                continue
            out.write(f"{time.time() - start:.4f}\t{line}\n")
            frames += line.startswith("C,")
    print(f"saved {frames} CSI frames to {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
