"""Parse the text lines a Ripple node prints over USB.

Two kinds of line:
  C,<src>,<seq>,<ms>,<rssi>,<noise>,<len>,<base64>   one CSI frame from a Ripple node
  A,<src>,...same fields...                            one CSI frame from an ordinary
                                                       access point ("ambient" mode)
  {"ev": ...}                                         an event or 1 Hz stats
Anything else (boot noise, half lines) is ignored.
"""
from __future__ import annotations

import base64
import binascii
import json
from dataclasses import dataclass

import numpy as np

CSI_PREFIX = "C,"
AMBIENT_PREFIX = "A,"
AMBIENT_GROUP_CHARS = 3     # access points send several network names from one radio
CSI_FIELDS = 8
BYTES_PER_SUBCARRIER = 2
LTF_BYTES = 128            # one 64-sub-carrier training field
SUBCARRIERS_PER_LTF = 64

# Sub-carrier index layout inside one 64-entry training field is
# 0..31 then -32..-1. Only some carry signal:
#   HT-LTF (802.11n, our own beacons): -28..-1 and +1..+28  (56)
#   L-LTF  (802.11g, access-point beacons): -26..-1 and +1..+26 (52)
# The first word of a frame can be invalid on this chip, which hits
# sub-carrier +1 of whichever field comes first, so +1 is skipped there.
_HT_ORDER = np.array(list(range(36, 64)) + list(range(1, 29)))
_LLTF_ORDER = np.array(list(range(38, 64)) + list(range(2, 27)))


@dataclass(frozen=True)
class CsiFrame:
    """One received packet's channel measurement."""

    src: str            # last two bytes of the sender's MAC, hex
    seq: int
    board_ms: int
    rssi: int
    amplitude: np.ndarray   # per valid sub-carrier, ascending frequency
    ambient: bool = False   # True when the sender is an ordinary access point

    @property
    def link_id(self) -> str:
        """Frames with the same link id travelled the same radio path."""
        return f"{self.src[:AMBIENT_GROUP_CHARS]}*" if self.ambient else self.src


@dataclass(frozen=True)
class BoardEvent:
    """A JSON line from the board (boot, id, stat, ack, err)."""

    data: dict


def amplitudes_from_iq(raw: np.ndarray) -> np.ndarray | None:
    """Turn the board's raw I/Q bytes into amplitudes of the valid sub-carriers.

    A 256-byte frame is L-LTF followed by HT-LTF: use the HT-LTF half.
    A 128-byte frame is L-LTF only. Other lengths are not usable.
    """
    if raw.size == 2 * LTF_BYTES:
        field, order = raw[LTF_BYTES:], _HT_ORDER
    elif raw.size == LTF_BYTES:
        field, order = raw, _LLTF_ORDER
    else:
        return None
    pairs = field.astype(np.float32).reshape(SUBCARRIERS_PER_LTF, BYTES_PER_SUBCARRIER)
    return np.hypot(pairs[:, 0], pairs[:, 1])[order]


def parse_line(line: str) -> CsiFrame | BoardEvent | None:
    """Parse one line. Returns None for anything malformed."""
    line = line.strip()
    if line.startswith(CSI_PREFIX) or line.startswith(AMBIENT_PREFIX):
        return _parse_csi(line)
    if line.startswith("{"):
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            return None
        return BoardEvent(data) if isinstance(data, dict) else None
    return None


def _parse_csi(line: str) -> CsiFrame | None:
    parts = line.split(",")
    if len(parts) != CSI_FIELDS:
        return None
    try:
        seq, board_ms, rssi, length = int(parts[2]), int(parts[3]), int(parts[4]), int(parts[6])
        raw = np.frombuffer(base64.b64decode(parts[7], validate=True), dtype=np.int8)
    except (ValueError, binascii.Error):
        return None
    if raw.size != length:
        return None
    amplitude = amplitudes_from_iq(raw)
    if amplitude is None:
        return None
    return CsiFrame(src=parts[1], seq=seq, board_ms=board_ms, rssi=rssi, amplitude=amplitude,
                    ambient=parts[0] == "A")
