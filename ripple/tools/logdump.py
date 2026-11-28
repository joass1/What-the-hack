"""Read the sensor board's overnight diary and say what it shows.

Usage:  python logdump.py COM4 [out.csv] [--lit 600]

The board keeps one line per minute while "log on" is set (see BUILD.md).
This asks for them ("log dump"), saves them as a CSV file, and prints the one
number the pitch needs: for how long was the room empty, and for how much of
that time were the lights on and the air cool?

--lit is the light-sensor reading above which the room lights count as on
(look at the readings with the lights on and off and pick a value between).
"""
from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

import serial

BAUD = 921600
EMPTY_SECONDS = 50          # a minute counts as empty when at least this much of it was
TEMP_UNKNOWN = 127
FIELDS = ("minute", "empty_s", "still_s", "moving_s", "unknown_s", "temp_c", "humidity", "light", "room_on_s")
DUMP_TIMEOUT_S = 20.0


def read_log(port: str) -> list[dict]:
    """Ask the board for its diary. Returns one dict per logged minute."""
    rows: list[dict] = []
    ser = serial.Serial()
    ser.port, ser.baudrate, ser.timeout = port, BAUD, 0.5
    ser.dtr = False             # do not restart the board
    ser.rts = False
    ser.open()
    with ser:
        ser.write(b"raw 0\n")
        time.sleep(0.3)
        ser.reset_input_buffer()
        ser.write(b"log dump\n")
        deadline = time.time() + DUMP_TIMEOUT_S
        while time.time() < deadline:
            line = ser.readline().decode("ascii", "replace").strip()
            if line == "L,end":
                break
            parts = line.split(",")
            if len(parts) != len(FIELDS) + 1 or parts[0] != "L":
                continue
            try:
                rows.append(dict(zip(FIELDS, (int(value) for value in parts[1:]))))
            except ValueError:
                continue
        ser.write(b"raw 1\n")
    return rows


def summarise(rows: list[dict], lit_above: int) -> str:
    if not rows:
        return "The diary is empty. Was 'log on' set, and has at least a minute passed?"
    empty = [row for row in rows if row["empty_s"] >= EMPTY_SECONDS]
    with_env = [row for row in empty if row["temp_c"] != TEMP_UNKNOWN]
    lit = [row for row in with_env if row["light"] >= lit_above]
    lines = [
        f"Logged {len(rows)} minutes ({len(rows) / 60:.1f} hours).",
        f"Empty for {len(empty)} minutes ({len(empty) / 60:.1f} hours), "
        f"{100 * len(empty) / len(rows):.0f} % of the time.",
    ]
    if with_env:
        mean_temp = sum(row["temp_c"] for row in with_env) / len(with_env)
        lines.append(f"While empty, the lights were on for {len(lit)} minutes ({len(lit) / 60:.1f} hours) "
                     f"(light reading at or above {lit_above}).")
        lines.append(f"While empty, the air averaged {mean_temp:.1f} C "
                     f"(lowest {min(row['temp_c'] for row in with_env)}, "
                     f"highest {max(row['temp_c'] for row in with_env)}).")
    else:
        lines.append("No temperature or light readings: the room board was not heard during the empty minutes.")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Read the sensor board's overnight diary")
    parser.add_argument("port")
    parser.add_argument("out", nargs="?", default="overnight_log.csv")
    parser.add_argument("--lit", type=int, default=600, help="light reading that counts as lights on")
    args = parser.parse_args()

    rows = read_log(args.port)
    if rows:
        with Path(args.out).open("w", newline="", encoding="ascii") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        sys.stdout.write(f"saved {len(rows)} minutes to {args.out}\n")
    sys.stdout.write(summarise(rows, args.lit) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
