"""Write site/data.js (results and simplified district shapes) and copy the downloads into site/."""
import json
import shutil
from collections import defaultdict

import numpy as np
import pandas as pd

from outputs import DATA, OUT, ROOT, centroid, load_shapes

SITE = ROOT / "site"
WIDTH = 1000  # map units
TOLERANCE = 1.3  # map units


def merged_rings(rings):
    """Rings of one unit without the border between its merged districts."""
    edges = [(tuple(a), tuple(b)) for r in rings for a, b in zip(r[:-1], r[1:])]
    have = set(edges)
    nxt = defaultdict(list)
    for a, b in edges:
        if (b, a) not in have:
            nxt[a].append(b)
    out = []
    while nxt:
        start = p = next(iter(nxt))
        ring = [p]
        while True:
            q = nxt[p].pop()
            if not nxt[p]:
                del nxt[p]
            ring.append(q)
            p = q
            if p == start:
                break
        out.append(ring)
    return out


def simplify(pts):
    """Douglas-Peucker on an open line."""
    p = np.array(pts)
    keep = np.zeros(len(p), bool)
    keep[[0, -1]] = True
    stack = [(0, len(p) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        d, m = p[b] - p[a], p[a + 1:b] - p[a]
        n = np.hypot(*d)
        dist = np.abs(d[0] * m[:, 1] - d[1] * m[:, 0]) / n if n else np.hypot(m[:, 0], m[:, 1])
        i = int(dist.argmax())
        if dist[i] > TOLERANCE:
            i += a + 1
            keep[i] = True
            stack += [(a, i), (i, b)]
    return [tuple(x) for x in p[keep]]


def shared_simplify(shapes):
    """Simplify each border once, so neighbours still meet exactly."""
    nbr = defaultdict(set)
    for rings in shapes.values():
        for r in rings:
            for a, b in zip(r, r[1:]):
                nbr[a].add(b)
                nbr[b].add(a)
    cache = {}

    def arc(line):
        rev = line[::-1]
        key = min(tuple(line), tuple(rev))
        if key not in cache:
            cache[key] = simplify(key)
        return cache[key] if key == tuple(line) else cache[key][::-1]

    out = {}
    for unit, rings in shapes.items():
        out[unit] = []
        for r in rings:
            r = r[:-1]
            nodes = [i for i, p in enumerate(r) if len(nbr[p]) != 2] or [r.index(min(r))]
            r = r[nodes[0]:] + r[:nodes[0]]
            cuts = [i - nodes[0] for i in nodes] + [len(r)]
            r.append(r[0])
            ring = [r[0]]
            for a, b in zip(cuts, cuts[1:]):
                ring += arc(r[a:b + 1])[1:]
            out[unit].append(ring)
    return out


def main():
    raw = load_shapes()
    allpts = np.vstack([r for v in raw.values() for r in v])
    (x0, y0), (x1, y1) = allpts.min(0), allpts.max(0)
    kx = np.cos(np.radians((y0 + y1) / 2))
    k = WIDTH / ((x1 - x0) * kx)

    def project(r):
        return np.column_stack([(r[:, 0] - x0) * kx * k, (y1 - r[:, 1]) * k])

    shapes = shared_simplify({u: [[tuple(map(float, p)) for p in project(np.array(r))] for r in merged_rings(v)]
                              for u, v in raw.items()})
    df = pd.read_csv(DATA / "ranking.csv")
    water = pd.read_csv(DATA / "water_applied_vs_consumed.csv").set_index("unit")
    units = []
    for u in sorted(shapes):
        c = centroid(project(max(raw[u], key=len)))
        path = "".join("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in r[:-1]) + "Z" for r in shapes[u])
        rec = {"name": u, "kind": df[df.unit == u].group.iloc[0], "path": path,
               "label": [round(float(v), 1) for v in c], "seasons": {}}
        for r in df[df.unit == u].itertuples():
            rec["seasons"][r.season] = {
                "value": round(r.headline, 4), "min": round(r.headline_min, 4), "max": round(r.headline_max, 4),
                "group": r.group_headline, "check": round(r.crosscheck, 4), "checkGroup": r.group_crosscheck,
                "changedBy": r.changed_by.split(", ") if isinstance(r.changed_by, str) else [],
                "yield": round(r.crs_yield_kg_ha), "consumed": round(r.aeti_mm), "mask": round(r.mask_pct_crs)}
        w = water.loc[u]
        rec["seasons"]["2023-24"].update(applied=round(w.applied_mm), appliedUnclear=isinstance(w.note, str))
        units.append(rec)
    assert len(units) == 37
    data = {"width": WIDTH, "height": round(float((y1 - y0) * k), 1), "units": units}
    SITE.mkdir(exist_ok=True)
    (SITE / "data.js").write_text("const DATA = " + json.dumps(data, separators=(",", ":")) + ";\n", encoding="utf-8")
    shutil.copy(OUT / "summary.pdf", SITE)
    shutil.copy(DATA / "ranking.csv", SITE)
    n = sum(len(r) for v in shapes.values() for r in v)
    print(f"{n} points (from {len(allpts)}), data.js {(SITE / 'data.js').stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
