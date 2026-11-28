"""Closed six-panel finger-jointed box: outlines from cell ownership, kerf offset, joint checks.

Outer box = inside + 2 * ply. Every panel is a full outer-size rectangle. Along each edge the
strip (depth = ply) is split into one corner cell at each end plus an odd number of finger
cells (index 1..m). On an edge shared by P and Q the finger cell with index i belongs to the
higher-priority panel when i is even and to the other panel when i is odd, so the two edges
are exact complements. A corner cell belongs to the lowest-priority of the three panels that
meet there: it owns the first finger on both of its edges, so the corner stays attached.
The finished outline is offset outward by kerf / 2: fingers come out wider by kerf and
cut-outs narrower by kerf (the laser then removes that kerf, giving a snug fit).
"""
import bisect
import math

NAMES = ("bottom", "top", "front", "back", "left", "right")  # priority order
_XY = ("x", "y", ("front", "back", "left", "right"))  # axes of u, v; neighbours at v=0, v=B, u=0, u=A
_XZ = ("x", "z", ("bottom", "top", "left", "right"))
_YZ = ("y", "z", ("bottom", "top", "front", "back"))
SPEC = {"bottom": _XY, "top": _XY, "front": _XZ, "back": _XZ, "left": _YZ, "right": _YZ}
FINGER_MM = 10.0


def _breaks(inside, t):
    """Axis cell boundaries: corner cell, odd number of finger cells, corner cell."""
    m = min(range(1, 60, 2), key=lambda k: abs(inside / k - FINGER_MM))
    return [0.0] + [t + inside * i / m for i in range(m + 1)] + [inside + 2 * t]


def _present(name, um, vm, ax):
    au, av, nb = SPEC[name]
    iu, iv = bisect.bisect_right(ax[au], um) - 1, bisect.bisect_right(ax[av], vm) - 1
    end_u, end_v = iu in (0, len(ax[au]) - 2), iv in (0, len(ax[av]) - 2)
    if not end_u and not end_v:
        return True
    qu, qv = nb[2] if iu == 0 else nb[3], nb[0] if iv == 0 else nb[1]
    if end_u and end_v:
        return name == max((name, qu, qv), key=NAMES.index)
    other, idx = (qu, iv) if end_u else (qv, iu)
    return (idx % 2 == 0) == (NAMES.index(name) < NAMES.index(other))


def _trace(occ, us, vs):
    """Counter-clockwise boundary of a simply connected set of grid cells."""
    n, m = len(us) - 1, len(vs) - 1
    full = lambda i, j: 0 <= i < n and 0 <= j < m and occ[i][j]  # noqa: E731
    edges = {}
    for i in range(n):
        for j in range(m):
            if occ[i][j]:
                for cond, a, b in ((not full(i, j - 1), (i, j), (i + 1, j)),
                                   (not full(i + 1, j), (i + 1, j), (i + 1, j + 1)),
                                   (not full(i, j + 1), (i + 1, j + 1), (i, j + 1)),
                                   (not full(i - 1, j), (i, j + 1), (i, j))):
                    if cond:
                        assert a not in edges, "pinched outline"
                        edges[a] = b
    start = next(iter(edges))
    loop, cur = [start], edges[start]
    while cur != start:
        loop.append(cur)
        cur = edges[cur]
    assert len(loop) == len(edges), "outline is not a single loop"
    pts = [(us[i], vs[j]) for i, j in loop]
    keep = [p for k, p in enumerate(pts) if (p[0] - pts[k - 1][0]) * (pts[(k + 1) % len(pts)][1] - p[1])
            != (p[1] - pts[k - 1][1]) * (pts[(k + 1) % len(pts)][0] - p[0])]
    return keep


def _offset(pts, d):
    def normal(a, b):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        return (b[1] - a[1]) / L, -(b[0] - a[0]) / L
    out = []
    for k, p in enumerate(pts):
        n1, n2 = normal(pts[k - 1], p), normal(p, pts[(k + 1) % len(pts)])
        out.append((p[0] + d * (n1[0] + n2[0]), p[1] + d * (n1[1] + n2[1])))
    return out


def box_panels(ply, kerf, inside, notches=None):
    """Return {name: {"nom", "cut", "size", "mask"}}; notches = {name: (width, height)} at bottom edge."""
    ax = {k: _breaks(v, ply) for k, v in zip("xyz", inside)}
    out = {}
    for name in NAMES:
        au, av = SPEC[name][:2]
        a, b = ax[au][-1], ax[av][-1]
        nw, nh = (notches or {}).get(name, (0.0, 0.0))
        us = sorted(set(ax[au] + ([a / 2 - nw / 2, a / 2 + nw / 2] if nw else [])))
        vs = sorted(set(ax[av] + ([nh] if nw else [])))
        occ = [[_present(name, (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2, ax)
                and not (nw and abs((us[i] + us[i + 1]) / 2 - a / 2) < nw / 2 and vs[j + 1] <= nh)
                for j in range(len(vs) - 1)] for i in range(len(us) - 1)]
        nom = _trace(occ, us, vs)
        mask = {0: (a / 2 - nw / 2 - 1, a / 2 + nw / 2 + 1)} if nw else {}
        out[name] = {"nom": nom, "cut": _offset(nom, kerf / 2), "size": (a, b), "mask": mask}
    return out


def _inside(p, pts):
    c = False
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < x0 + (p[1] - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def _runs(states):
    runs = []
    for k, s in enumerate(states):
        if runs and runs[-1][2] == s:
            runs[-1][1] = k
        else:
            runs.append([k, k, s])
    return runs


def _edge_states(panel, edge, ply, step, masks):
    a, b = panel["size"]
    length = a if edge < 2 else b
    pos = [ply + step * (k + 0.5) for k in range(int((length - 2 * ply) / step))]
    pos = [s for s in pos if not any(lo <= s <= hi for lo, hi in masks)]
    probe = {0: lambda s: (s, ply / 2), 1: lambda s: (s, b - ply / 2),
             2: lambda s: (ply / 2, s), 3: lambda s: (a - ply / 2, s)}[edge]
    return pos, [_inside(probe(s), panel["nom"]) for s in pos]


def check_joints(panels, ply, step=0.25):
    """Assert every joined edge pair is complementary (same count and pitch); return the pairs."""
    report = []
    for p in NAMES:
        for e, q in enumerate(SPEC[p][2]):
            if NAMES.index(p) > NAMES.index(q):
                continue
            eq = SPEC[q][2].index(p)
            masks = [m for pn, ed in ((p, e), (q, eq)) for m in [panels[pn]["mask"].get(ed)] if m]
            pos_p, st_p = _edge_states(panels[p], e, ply, step, masks)
            pos_q, st_q = _edge_states(panels[q], eq, ply, step, masks)
            assert pos_p == pos_q, f"{p}/{q}: edges sampled differently"
            runs_p, runs_q = _runs(st_p), _runs(st_q)
            flipped = [[a, b, not s] for a, b, s in runs_p]
            assert flipped == runs_q, f"{p}/{q}: finger pattern is not complementary"
            report.append((p, q, sum(1 for r in runs_p if r[2])))
    assert len(report) == 12, "expected 12 joined edge pairs"
    return report
