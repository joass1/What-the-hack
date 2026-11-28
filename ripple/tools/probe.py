"""Quick look at what a Ripple node is hearing.

Usage:  python probe.py COM4 [seconds] [command ...]
Example: python probe.py COM4 6 "sniff 1"

Prints the node's event lines and a per-transmitter summary of the CSI frames.
"""
import base64
import collections
import sys
import time

import serial

BAUD = 921600


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    port = sys.argv[1]
    seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
    commands = sys.argv[3:]

    counts = collections.Counter()
    lens = collections.defaultdict(collections.Counter)
    rssi = collections.defaultdict(list)
    sample = {}
    events = []

    with serial.Serial(port, BAUD, timeout=0.2) as ser:
        time.sleep(2.0)  # opening the port resets the board
        for cmd in commands:
            ser.write((cmd + "\n").encode())
            time.sleep(0.1)
        end = time.time() + seconds
        while time.time() < end:
            line = ser.readline().decode("ascii", "replace").strip()
            if not line:
                continue
            if line.startswith("C,"):
                parts = line.split(",")
                if len(parts) != 8:
                    continue
                src = parts[1]
                counts[src] += 1
                lens[src][parts[6]] += 1
                rssi[src].append(int(parts[4]))
                sample[src] = parts[7]
            else:
                events.append(line)

    shown = events if len(events) <= 24 else events[:12] + ["..."] + events[-12:]
    for line in shown:
        print(line.encode("ascii", "replace").decode())
    print(f"\n{sum(counts.values())} CSI frames in {seconds:.0f}s from {len(counts)} transmitters")
    for src, n in counts.most_common(12):
        mean_rssi = sum(rssi[src]) / len(rssi[src])
        print(f"  {src}: {n / seconds:6.1f} Hz  rssi {mean_rssi:6.1f}  lens {dict(lens[src])}")
    if counts:
        top = counts.most_common(1)[0][0]
        raw = base64.b64decode(sample[top])
        iq = [b - 256 if b > 127 else b for b in raw]
        amps = [round((iq[i] ** 2 + iq[i + 1] ** 2) ** 0.5) for i in range(0, len(iq) - 1, 2)]
        print(f"  amplitudes of last frame from {top} ({len(amps)} sub-carriers):")
        print("  " + " ".join(str(a) for a in amps))
    return 0


if __name__ == "__main__":
    sys.exit(main())
