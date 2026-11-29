"""Ocellus scythe: The Blade, bound sideways to a root haft, tearing into the void."""
import math
import sys

import numpy as np

from meshlib import Mesh, tube, octa, plate, export_json, render, rot

PALETTE = {
    # name: ((r, g, b), opacity)
    "steel_hi":   ((176, 188, 222), 1.0),
    "steel":      ((138, 152, 196), 1.0),
    "steel_lo":   ((100, 112, 158), 1.0),
    "gold_hi":    ((214, 176, 62), 1.0),
    "gold":       ((178, 138, 38), 1.0),
    "gold_lo":    ((128, 96, 26), 1.0),
    "grip":       ((70, 46, 128), 1.0),
    "grip_lo":    ((46, 32, 92), 1.0),
    "gem":        ((20, 14, 30), 1.0),
    "void":       ((16, 12, 28), 1.0),
    "void_side":  ((34, 26, 58), 1.0),
    "rim":        ((132, 52, 232), 1.0),
    "rim_hi":     ((170, 100, 255), 1.0),
    "aura":       ((186, 150, 255), 0.34),
    "star":       ((236, 236, 246), 1.0),
    "root_dead":  ((38, 32, 28), 1.0),
    "root_dark":  ((62, 50, 34), 1.0),
    "root":       ((98, 76, 44), 1.0),
    "root_olive": ((104, 98, 54), 1.0),
}

SWORD_S = 12.0   # the sword's axis sits at this s (it lies along p)


def bezier(u):
    """Centreline of the torn part of the blade, in (p, s). u<0 extrapolates back toward the hilt."""
    p0, p1, p2 = np.array([44.0, SWORD_S]), np.array([92.0, 8.0]), np.array([109.0, 62.0])
    if u < 0:
        d = 2 * (p1 - p0)
        return p0 + d * u, d / np.linalg.norm(d)
    pt = (1 - u) ** 2 * p0 + 2 * u * (1 - u) * p1 + u ** 2 * p2
    d = 2 * (1 - u) * (p1 - p0) + 2 * u * (p2 - p1)
    return pt, d / np.linalg.norm(d)


def haft():
    path = [(248, 0, 0), (236, 0.5, 0), (196, 2, 0.5), (150, -1.5, 1), (104, 1.5, -1), (64, -1, 0), (30, 0, 0), (-5, 0, 0)]
    radii = [0, 2.6, 3.4, 3.6, 3.8, 4.0, 4.2, 3.4]
    cols = ["root_olive", "root_olive", "root", "root", "root_dark", "root_dark", "root_dead"]
    return tube(path, radii, 5, cols, twist=0.35)


def hilt():
    m = Mesh()
    S = SWORD_S
    # crossguard: bar along s, sitting at p 4..10, swept back slightly at the ends
    guard_path = [(S - 31, 5, 0), (S - 20, 8, 0), (S - 7, 9.5, 0), (S, 10.5, 0), (S + 7, 9.5, 0), (S + 20, 8, 0), (S + 31, 5, 0)]
    m.add(tube(guard_path, [1.8, 2.8, 3.8, 5.2, 3.8, 2.8, 1.8], 4,
               ["gold_lo", "gold", "gold_hi", "gold_hi", "gold", "gold_lo"], twist=0))
    m.add(octa((S - 36, 4, 0), 7, 4.2, 3.6, ("gold_hi", "gold_lo")))
    m.add(octa((S + 36, 4, 0), 7, 4.2, 3.6, ("gold_hi", "gold_lo")))
    # grip: runs back through the haft and out the far side
    m.add(tube([(S, 5, 0), (S, -12, 0), (S, -30, 0)], [3.0, 2.6, 2.3], 5, ["grip", "grip_lo"]))
    # pommel: pointed gold hood with a dark gem
    m.add(tube([(S, -28, 0), (S, -33, 0), (S, -40, 0), (S, -52, 0)], [2.6, 6.2, 5.0, 0], 4,
               ["gold", "gold_hi", "gold_lo"], twist=0))
    m.add(octa((S, -37, 0), 3.4, 4.6, 5.6, ("gem", "gem")))
    return m


def blade_piece(stations, ridge_t, ragged=True):
    """Double-edged blade with a central ridge.
    stations: list of (centre(p, s), dir(p, s), half_width, skew) along the blade."""
    m = Mesh()
    rows = []
    for (c, d, hw, skew) in stations:
        n = np.array([-d[1], d[0]])              # perpendicular in the blade plane
        ea = c + n * hw + d * skew               # edge A
        eb = c - n * hw - d * skew               # edge B
        rows.append((m.vert(ea[1], ea[0], 0), m.vert(c[1], c[0], ridge_t),
                     m.vert(eb[1], eb[0], 0), m.vert(c[1], c[0], -ridge_t)))
    cols = ["steel_hi", "steel", "steel_lo", "steel"]
    for i in range(len(rows) - 1):
        r0, r1 = rows[i], rows[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            if hw_zero(stations[i + 1]):
                m.tri(r0[k], r0[k2], r1[k], cols[k])
            else:
                m.quad(r0[k], r0[k2], r1[k2], r1[k], cols[k])
    for r, flip in ((rows[0], False), (rows[-1], True)):
        a, b, c, d = r if not flip else r[::-1]
        m.tri(a, c, b, "steel_lo")
        m.tri(a, d, c, "steel_lo")
    return m.orient_outward()


def hw_zero(st):
    return st[2] < 1e-6


def steel():
    m = Mesh()
    S = SWORD_S
    d = np.array([1.0, 0.0])
    # intact root of the blade
    m.add(blade_piece([(np.array([12.0, S]), d, 11.5, 0), (np.array([26.0, S]), d, 11.0, 0),
                       (np.array([45.0, S - 0.3]), d, 10.2, 5.0)], 3.6))
    # shards drifting along the tear
    for (u0, u1, w0, w1, sk0, sk1) in [(0.10, 0.30, 9.6, 8.8, 5, -4), (0.40, 0.60, 8.0, 6.6, -4, 4), (0.71, 1.0, 5.6, 0, 3.5, 0)]:
        st = []
        for k in range(3):
            u = u0 + (u1 - u0) * k / 2
            c, dd = bezier(u)
            st.append((c, dd, w0 + (w1 - w0) * k / 2, sk0 + (sk1 - sk0) * k / 2))
        m.add(blade_piece(st, 5.2))
    return m


def tear_outlines():
    """Jagged outlines (black core, purple rim, soft aura) around the centreline."""
    us = np.linspace(-0.10, 1.06, 20)
    rng = np.random.RandomState(7)
    core_o, core_i, rim_o, rim_i, aura_o, aura_i = [], [], [], [], [], []
    for k, u in enumerate(us):
        c, d = bezier(min(u, 1.0))
        if u > 1.0:
            c = c + d * (u - 1.0) * 70
        n = np.array([-d[1], d[0]])
        if n[1] > 0:           # keep n pointing to the outer (convex, -s) side
            n = -n
        f = (u + 0.10) / 1.16
        hw = 15.5 * min(1.0, 0.25 + f / 0.22) * max(0.0, 1 - max(0.0, f - 0.22) / 0.78) ** 0.6 + 1.2
        spike_o = (k % 3 == 1) * (7 + 6 * rng.rand()) * (1 - 0.5 * f)
        spike_i = (k % 3 == 2) * (5 + 5 * rng.rand()) * (1 - 0.5 * f)
        back = d * -1.0
        core_o.append(c + n * (hw + 0.35 * spike_o) + back * 0.5 * spike_o)
        core_i.append(c - n * (hw * 0.9 + 0.35 * spike_i) + back * 0.5 * spike_i)
        rim_o.append(c + n * (hw + 2.6 + spike_o) + back * 1.1 * spike_o)
        rim_i.append(c - n * (hw * 0.9 + 2.4 + spike_i) + back * 1.1 * spike_i)
        aura_o.append(c + n * (hw + 9.5 + 0.3 * spike_o))
        aura_i.append(c - n * (hw * 0.9 + 8 + 0.3 * spike_i))
    tip_c, tip_d = bezier(1.0)

    def close(o, i, ext, start_jag):
        tip = tip_c + tip_d * ext
        c0, d0 = bezier(us[0])
        start = [c0 - d0 * j for j in start_jag]
        pts = o + [tip] + i[::-1]
        if start:
            pts += [start[0]]
        return [tuple(q) for q in pts]

    core = close(core_o, core_i, 9, [-5])
    rim = close(rim_o, rim_i, 15, [3])
    aura = close(aura_o[::2] + [aura_o[-1]], aura_i[::2] + [aura_i[-1]], 22, [8])
    return core, rim, aura


def tear():
    m = Mesh()
    core, rim, aura = tear_outlines()
    m.add(plate(rim, -1, 1, "rim", "rim"))
    m.add(plate(core, -3, 3, "void", "void", "void_side"))
    m.add(plate(aura, 0, 2, "aura", False))
    back = plate(aura, 0, -2, "aura", False)
    back.f = [(a, c, b, col) for a, b, c, col in back.f]
    m.add(back)
    # stars: little squares on both faces
    rng = np.random.RandomState(3)
    for u, off, sz in [(0.0, 9, 1.6), (0.08, -10, 1.3), (0.34, 7, 1.5), (0.35, -6, 1.1), (0.52, 9, 1.0),
                       (0.65, -5.5, 1.4), (0.66, 5, 1.1), (0.86, -3, 1.0), (0.2, 10.5, 1.0)]:
        c, d = bezier(u)
        n = np.array([-d[1], d[0]])
        q = c + n * off
        ang = rng.rand() * 1.2
        e1 = np.array([math.cos(ang), math.sin(ang)]) * sz
        e2 = np.array([-e1[1], e1[0]])
        for t, flip in ((4, False), (-4, True)):
            vs = [m.vert(w[1], w[0], t) for w in (q - e1 - e2, q + e1 - e2, q + e1 + e2, q - e1 + e2)]
            if flip:
                vs = vs[::-1]
            m.quad(*vs, "star")
    return m


def roots():
    """Dead roots gripping the hilt, lashing The Blade to the haft."""
    m = Mesh()

    def helix(s0, s1, turns, phase, r0, r1, tail, cols, n=5):
        pts, rad = [], []
        for k in range(n + 1):
            f = k / n
            ang = phase + turns * 2 * math.pi * f
            pts.append((s0 + (s1 - s0) * f, 6.0 * math.cos(ang), 6.0 * math.sin(ang)))
            rad.append(r0 + (r1 - r0) * f)
        pts += tail
        rad += [r1 * 0.75, 0][: len(tail)] if len(tail) == 2 else [0]
        return tube(pts, rad, 3, cols)

    m.add(helix(92, 26, 1.6, 0.4, 1.8, 2.2, [(20, 14, 5.5), (15, 27, 4.6)], ["root", "root_dark", "root_dark", "root_dead", "root_dead", "root_dead", "root_dead"]))
    m.add(helix(74, 30, 1.2, 3.4, 1.5, 2.0, [(24, 12, -6), (8, 24, -4.8)], ["root", "root_dark", "root_dead", "root_dead", "root_dead", "root_dead", "root_dead"]))
    m.add(helix(52, 20, 0.9, 1.9, 1.3, 1.7, [(13, -10, 3.6), (11, -22, 2.0)], ["root_dark", "root_dead", "root_dead", "root_dead", "root_dead", "root_dead", "root_dead"]))
    # a claw of root reaching up past the guard
    m.add(tube([(6, -3, -3), (-6, -1, -4), (-16, 4, -3), (-24, 9, -1)], [2.0, 1.7, 1.2, 0], 3, "root_dead"))
    return m


def build():
    m = Mesh()
    for part in (haft(), hilt(), steel(), tear(), roots()):
        m.add(part)
    return m


if __name__ == "__main__":
    out = sys.argv[1]
    mesh = build()
    data = export_json(mesh, PALETTE, out + "/ocellus_scythe.json")
    print("vertices", len(data["vertices"]), "faces", len(data["faces"]), "colours", len(data["faceColours"]))
    v = np.array(data["vertices"])
    print("bounds", v.min(0), v.max(0))
    d2 = math.radians
    views = {
        "side": dict(R=rot(yaw=0, roll=d2(-18)), size=(760, 900)),
        "three_quarter": dict(R=rot(yaw=d2(38), roll=d2(-18)), size=(760, 900)),
        "back": dict(R=rot(yaw=d2(180 - 30), roll=d2(18)), size=(760, 900)),
    }
    for name, kw in views.items():
        render(mesh, PALETTE, **kw).save(f"{out}/{name}.png")
    # close-up on the head
    R = rot(yaw=d2(24), roll=d2(-10))
    render(mesh, PALETTE, size=(1000, 760), R=R, scale=6.2, center=(34, 14)).save(f"{out}/head.png")
