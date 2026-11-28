"""ASCII DXF (R12 style) writer, independent reader, sanity checks and PNG previews."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from geom import COLORS, PLOT_COLOR, bbox, sample


PRELUDE = ("0 SECTION 2 HEADER 9 $ACADVER 1 AC1009 9 $INSUNITS 70 4 0 ENDSEC 0 SECTION 2 TABLES "
           "0 TABLE 2 LTYPE 70 1 0 LTYPE 2 CONTINUOUS 70 0 3 Solid 72 65 73 0 40 0.0 0 ENDTAB "
           "0 TABLE 2 LAYER 70 2 0 LAYER 2 CUT 70 0 62 1 6 CONTINUOUS "
           "0 LAYER 2 ENGRAVE 70 0 62 5 6 CONTINUOUS 0 ENDTAB 0 ENDSEC 0 SECTION 2 ENTITIES").split()


def _entity_rows(e):
    kind, layer = e[0], e[1]
    rows = [0, {"P": "POLYLINE", "C": "CIRCLE", "A": "ARC"}[kind], 8, layer, 62, COLORS[layer]]
    if kind == "P":
        rows += [66, 1, 70, 0]
        for x, y in e[2]:
            rows += [0, "VERTEX", 8, layer, 10, f"{x:.4f}", 20, f"{y:.4f}", 30, "0.0"]
        return rows + [0, "SEQEND", 8, layer]
    for code, val in zip((10, 20, 30, 40, 50, 51), (e[2], e[3], 0.0) + e[4:]):
        rows += [code, f"{val:.4f}"]
    return rows


def dxf_text(ents):
    rows = list(PRELUDE)
    for e in ents:
        rows += _entity_rows(e)
    return "\n".join(str(r) for r in rows + [0, "ENDSEC", 0, "EOF"]) + "\n"


def read_dxf(path):
    """Tiny independent parser for the entities we write."""
    with open(path, encoding="ascii") as f:
        lines = [ln.strip() for ln in f]
    recs = []
    for code, val in zip(lines[0::2], lines[1::2]):
        if code == "0":
            recs.append((val, {}))
        elif recs:
            recs[-1][1].setdefault(code, []).append(val)
    start = next(i for i, (n, d) in enumerate(recs)
                 if n == "SECTION" and d.get("2") == ["ENTITIES"]) + 1
    ents, pts, layer = [], None, None
    for name, d in recs[start:]:
        if name == "ENDSEC":
            break
        num = lambda c: float(d[c][0])  # noqa: E731
        if name == "POLYLINE":
            pts, layer = [], d["8"][0]
        elif name == "VERTEX":
            pts.append((num("10"), num("20")))
        elif name == "SEQEND":
            ents.append(("P", layer, tuple(pts)))
        elif name in ("CIRCLE", "ARC"):
            vals = [num(c) for c in ("10", "20", "40") + (("50", "51") if name == "ARC" else ())]
            ents.append((name[0], d["8"][0]) + tuple(vals))
        else:
            raise ValueError(f"unexpected entity {name}")
    return ents


def verify(ents, parsed):
    """Round-trip and sanity checks; returns (closed polyline count, entity count)."""
    assert len(parsed) == len(ents), "entity count changed after round trip"
    assert {e[1] for e in parsed} <= set(COLORS), "unexpected layer"
    for a, b in zip(bbox(ents), bbox(parsed)):
        assert abs(a - b) < 1e-3, "bbox changed after round trip"
    assert min(bbox(parsed)[:2]) >= 0, "negative coordinate"
    seen = set()
    for e in (e for e in parsed if e[0] == "P"):
        for a, b in zip(e[2], e[2][1:]):
            key = tuple(sorted([(round(a[0], 3), round(a[1], 3)), (round(b[0], 3), round(b[1], 3))]))
            assert key not in seen, f"duplicate segment {key}"
            seen.add(key)
    return sum(1 for e in parsed if e[0] == "P" and e[2][0] == e[2][-1]), len(parsed)


def preview(ents, path, title):
    x0, y0, x1, y1 = bbox(ents)
    w, h = x1 - x0, y1 - y0
    scale = 9.0 / max(w, h)
    fig, ax = plt.subplots(figsize=(w * scale + 1.5, h * scale + 1.5))
    for e in ents:
        xs, ys = zip(*sample(e))
        ax.plot(xs, ys, color=PLOT_COLOR[e[1]], linewidth=0.9)
    ax.set_aspect("equal")
    ax.set_title(f"{title} - {w:.1f} x {h:.1f} mm  (red=CUT, blue=ENGRAVE)")
    ax.grid(True, linewidth=0.2)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)
