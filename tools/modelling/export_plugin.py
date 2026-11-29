"""Export the Archive Arsenal scythe (model + looping vertex animation + effect anchors) for the plugin."""
import json
import math
import sys

import numpy as np

from meshlib import Mesh, rgb_to_jagex, to_game_space
import ocellus as oc
import variants as V
from ocellus import bezier

FRAMES = 24
sys.setrecursionlimit(100000)


def main_mesh(phi):
    m = Mesh()
    m.add(V.static_parts())
    m.add(oc.steel())
    # void core (static)
    m.add(V.both(lambda s: V.sheet(V.CORE, s * 3, "void", s, V.CORE_TRIS)))
    side = Mesh()
    f = [side.vert(p[1], p[0], 3) for p in V.CORE]
    b = [side.vert(p[1], p[0], -3) for p in V.CORE]
    for j in range(len(V.CORE)):
        k = (j + 1) % len(V.CORE)
        side.quad(f[j], b[j], b[k], f[k], "void_side")
    m.add(side)
    # crackling rim: a band from the core's edge outward, so the topology never changes
    crackle = lambda k: 0.45 + 1.0 * abs(math.sin(V.TWO_PI * (phi + k * 0.37)))
    rim = V.ring(2.6, 1.0, 15, 3, spike_fn=crackle)
    inner = V.ring(-1.0, 0.2, 7, -6)
    m.add(V.both(lambda s: V.band(inner, rim, s * 1, s * 1, "rim", s)))
    # shroud
    breathe = lambda j, n: 1.2 * math.sin(V.TWO_PI * (phi + j / n))
    outer = V.ring(15.0, 0.0, 27, 12, breathe)
    mid = V.ring(6.0, 0.35, 18, 6)
    m.add(V.both(lambda s: V.band(mid, outer, s * 7, 0, "aura", s)))
    m.add(V.both(lambda s: V.sheet(mid, s * 7, "aura_soft", s)))
    m.add(V.stars(phi, 0.85))
    return m


def poly_count(polys, F, V_):
    if F == 0 and V_ == 0:
        return polys
    if F < 0 or V_ < 0 or F == 0:
        raise ValueError((F, V_))
    d = V_ / F
    if d == 3:
        polys[1] += F; return polys
    if d == 2:
        polys[2] += F; return polys
    if F + 2 > V_:
        c = F + 2 - V_; polys[3] += c
        return poly_count(polys, F - c, V_)
    if V_ % 2 == 0:
        polys[2] += 1; F -= 1; V_ -= 2
    else:
        polys[1] += 1; F -= 1; V_ -= 3
    return poly_count(polys, F, V_)


def game_pt(p, s, t):
    return [int(round(c)) for c in to_game_space(np.array([[s, p, t]]))[0]]


if __name__ == "__main__":
    out = sys.argv[1]
    meshes = [main_mesh(i / FRAMES) for i in range(FRAMES)]
    n = len(meshes[0].v)
    assert all(len(m.v) == n and len(m.f) == len(meshes[0].f) for m in meshes)
    pos = np.stack([np.rint(to_game_space(m.v)).astype(int) for m in meshes])   # frames x verts x 3
    # merge vertices that share the whole trajectory
    remap, uniq, index = {}, [], []
    for vi in range(n):
        key = pos[:, vi, :].tobytes()
        if key not in remap:
            remap[key] = len(uniq)
            uniq.append(vi)
        index.append(remap[key])
    pos = pos[:, uniq, :]
    names = sorted({f[3] for f in meshes[0].f})
    palette = []
    for nm in names:
        rgb, alpha = V.PAL[nm]
        hue, sat, lum = rgb_to_jagex(rgb)
        palette.append([(hue << 10) | (sat << 7) | lum, max(0, min(255, int(round(256 * (1 - alpha)))))])
    faces, fcol = [], []
    for a, b, c, col in meshes[0].f:
        a, b, c = index[a], index[b], index[c]
        if len({a, b, c}) < 3:
            continue
        faces.append([a, b, c]); fcol.append(names.index(col))
    moving = [i for i in range(pos.shape[1]) if (pos[:, i, :] != pos[0, i, :]).any()]
    # effect anchors
    rng = np.random.RandomState(11)
    spawns = []
    for _ in range(24):
        c, d = bezier(rng.uniform(-0.05, 0.98))
        q = c + np.array([-d[1], d[0]]) * rng.uniform(-13, 15)
        spawns.append(game_pt(q[0], q[1], rng.uniform(-6, 6)))
    a = bezier(0.12)[0]
    tc, td = bezier(1.0)
    b = tc + td * 12
    data = {
        "vertices": pos[0].tolist(),
        "faces": faces,
        "palette": palette,
        "faceColours": fcol,
        "frameCount": FRAMES,
        "movingVertices": moving,
        "frames": [pos[f][moving].tolist() for f in range(FRAMES)],
        "moteSpawns": spawns,
        "ripInner": game_pt(a[0], a[1], 0),
        "ripOuter": game_pt(b[0], b[1], 0),
    }
    with open(out, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    Vn, Fn = len(data["vertices"]), len(faces)
    print("verts", Vn, "faces", Fn, "moving", len(moving), "palette", len(palette), dict(zip(names, palette)))
    print("polys", poly_count([1, 0, 0, 0, 1], Fn - 3, Vn - 3))
    print("bounds", pos.min((0, 1)), pos.max((0, 1)))
