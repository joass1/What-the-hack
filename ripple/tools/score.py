"""Score a labelled recording: how often was the verdict right?

Usage:  python score.py ../recordings/session_XXXX.rpl

A recording made with the dashboard's Record button holds the board's lines
plus "#label <empty|still|moving>" markers from the E / S / M keys. This
compares the chip's own verdict ("det" lines) with those labels, and prints
the spread of the motion and presence numbers per label, which is what the
thresholds are tuned from.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

LABELS = ("empty", "still", "moving")
CHIP_LABELS = ("empty", "still", "moving", "unknown")
SETTLE_S = 3.5          # ignore this long after each change of label (people take time to move)
PERCENTILES = (5, 50, 95)


def read_recording(path: Path) -> list[tuple[float, str]]:
    rows = []
    for row in path.read_text(encoding="ascii", errors="replace").splitlines():
        stamp, _, line = row.partition("\t")
        try:
            rows.append((float(stamp), line))
        except ValueError:
            continue
    return rows


def labelled_verdicts(rows: list[tuple[float, str]]) -> list[dict]:
    """Every chip verdict that falls inside a labelled, settled stretch."""
    label, since = None, 0.0
    out = []
    for t, line in rows:
        if line.startswith("#label"):
            parts = line.split("\t")
            new = parts[1] if len(parts) > 1 else "none"
            label, since = (new if new in LABELS else None), t
            continue
        if label is None or t - since < SETTLE_S or not line.startswith('{"ev":"det"'):
            continue
        try:
            det = json.loads(line)
        except json.JSONDecodeError:
            continue
        out.append({"t": t, "truth": label, "verdict": CHIP_LABELS[int(det.get("st", 3)) % 4],
                    "m": float(det.get("m", 0.0)), "p": float(det.get("p", 0.0)),
                    "room": bool(det.get("room", 1))})
    return out


def release_times(rows: list[tuple[float, str]]) -> list[float]:
    """Seconds from each 'empty' label to the room actually switching off."""
    times, waiting_since = [], None
    for t, line in rows:
        if line.startswith("#label"):
            waiting_since = t if line.endswith("\tempty") else None
        elif waiting_since is not None and line.startswith('{"ev":"det"') and '"room":0' in line:
            times.append(t - waiting_since)
            waiting_since = None
    return times


def report(path: Path) -> str:
    rows = read_recording(path)
    verdicts = labelled_verdicts(rows)
    if not verdicts:
        return "No labelled chip verdicts found. Was Record on, and were E / S / M pressed?"
    lines = [f"{path.name}: {len(verdicts)} labelled verdicts over {rows[-1][0]:.0f} s", ""]
    confusion: dict[str, Counter] = defaultdict(Counter)
    for item in verdicts:
        confusion[item["truth"]][item["verdict"]] += 1
    lines.append("truth \\ verdict   " + "".join(f"{name:>9}" for name in CHIP_LABELS) + "   correct")
    total_right = 0
    for truth in LABELS:
        row = confusion.get(truth)
        if not row:
            continue
        count = sum(row.values())
        total_right += row[truth]
        cells = "".join(f"{row[name]:>9}" for name in CHIP_LABELS)
        lines.append(f"{truth:<17}{cells}   {100 * row[truth] / count:5.1f} %")
    lines.append(f"overall: {100 * total_right / len(verdicts):.1f} % of settled verdicts correct")
    lines.append("")
    lines.append("spread per true label (5th / 50th / 95th percentile; 1.0 is the threshold)")
    for truth in LABELS:
        items = [v for v in verdicts if v["truth"] == truth]
        if not items:
            continue
        motion = np.percentile([v["m"] for v in items], PERCENTILES)
        presence = np.percentile([v["p"] for v in items], PERCENTILES)
        lines.append(f"  {truth:<7} motion {motion[0]:5.2f} {motion[1]:5.2f} {motion[2]:5.2f}"
                     f"   presence {presence[0]:5.2f} {presence[1]:5.2f} {presence[2]:5.2f}")
    releases = release_times(rows)
    if releases:
        lines.append("")
        lines.append("room switched off after 'empty' was pressed: "
                     + ", ".join(f"{value:.1f} s" for value in releases)
                     + f"   (median {float(np.median(releases)):.1f} s)")
    return "\n".join(lines)


def main() -> int:
    if len(sys.argv) != 2:
        sys.stdout.write(__doc__)
        return 2
    sys.stdout.write(report(Path(sys.argv[1])) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
