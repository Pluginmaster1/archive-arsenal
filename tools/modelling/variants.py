"""Aura / effect variants for the Ocellus scythe, as looping vertex animations."""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from meshlib import Mesh, octa, ear_clip, render, rot
import ocellus as oc
from ocellus import bezier

PAL = dict(oc.PALETTE)
PAL.update({
    "aura":       ((160, 108, 250), 0.50),
    "aura_soft":  ((160, 110, 250), 0.22),
    "aura_faint": ((124, 64, 236), 0.42),
    "aura_hot":   ((226, 188, 255), 0.62),
    "ripple":     ((176, 120, 255), 0.55),
    "mote":       ((208, 172, 255), 1.0),
})

US = np.linspace(-0.10, 1.06, 20)
_rng = np.random.RandomState(7)
SPIKE_O = [(k % 3 == 1) * (7 + 6 * _rng.rand()) for k in range(len(US))]
SPIKE_I = [(k % 3 == 2) * (5 + 5 * _rng.rand()) for k in range(len(US))]
TWO_PI = 2 * math.pi


def ring(width, spike, tip_ext, start_back, disp=None, spike_fn=None):
    """Closed outline around the tear. Point j always corresponds across rings."""
    outer, inner = [], []
    for k, u in enumerate(US):
        c, d = bezier(min(u, 1.0))
        if u > 1.0:
            c = c + d * (u - 1.0) * 70
        n = np.array([-d[1], d[0]])
        if n[1] > 0:
            n = -n
        f = (u + 0.10) / 1.16
        hw = 15.5 * min(1.0, 0.25 + f / 0.22) * max(0.0, 1 - max(0.0, f - 0.22) / 0.78) ** 0.6 + 1.2
        taper = 1 - 0.5 * f
        so = SPIKE_O[k] * taper * spike * (spike_fn(k) if spike_fn else 1)
        si = SPIKE_I[k] * taper * spike * (spike_fn(k + 50) if spike_fn else 1)
        outer.append((c + n * (hw + width + so) - d * 1.1 * so, n))
        inner.append((c - n * (hw * 0.9 + width * 0.92 + si) - d * 1.1 * si, -n))
    tc, td = bezier(1.0)
    c0, d0 = bezier(US[0])
    pts = outer + [(tc + td * tip_ext, td)] + inner[::-1] + [(c0 - d0 * start_back, -d0)]
    out = []
    for j, (p, nrm) in enumerate(pts):
        if disp:
            p = p + nrm * disp(j, len(pts)) + np.array(disp.lean if hasattr(disp, "lean") else (0, 0)) * disp(j, len(pts))
        out.append(p)
    return out


def face_dir(m, sign):
    v = np.array(m.v)
    fs = []
    for a, b, c, col in m.f:
        n = np.cross(v[b] - v[a], v[c] - v[a])
        fs.append((a, c, b, col) if n[2] * sign < 0 else (a, b, c, col))
    m.f = fs
    return m


def sheet(pts, t, col, sign, tris=None):
    m = Mesh()
    vs = [m.vert(p[1], p[0], t) for p in pts]
    for a, b, c in (tris or ear_clip([tuple(p) for p in pts])):
        m.tri(vs[a], vs[b], vs[c], col)
    return face_dir(m, sign)


def band(inner, outer, t_in, t_out, col, sign):
    m = Mesh()
    a = [m.vert(p[1], p[0], t_in) for p in inner]
    b = [m.vert(p[1], p[0], t_out) for p in outer]
    n = len(a)
    for j in range(n):
        k = (j + 1) % n
        m.quad(a[j], b[j], b[k], a[k], col)
    return face_dir(m, sign)


def both(fn):
    m = Mesh()
    m.add(fn(+1))
    m.add(fn(-1))
    return m


CORE = ring(0, 0.35, 9, -5)
CORE_TRIS = ear_clip([tuple(p) for p in CORE])
RIM_STATIC = ring(2.6, 1.0, 15, 3)
RIM_TRIS = ear_clip([tuple(p) for p in RIM_STATIC])


def core_and_rim(rim=None):
    m = Mesh()
    rim = rim or RIM_STATIC
    m.add(both(lambda s: sheet(rim, s * 1, "rim", s, RIM_TRIS if rim is RIM_STATIC else None)))
    m.add(both(lambda s: sheet(CORE, s * 3, "void", s, CORE_TRIS)))
    side = Mesh()
    f = [side.vert(p[1], p[0], 3) for p in CORE]
    b = [side.vert(p[1], p[0], -3) for p in CORE]
    for j in range(len(CORE)):
        k = (j + 1) % len(CORE)
        side.quad(f[j], b[j], b[k], f[k], "void_side")
    m.add(side)
    return m


STARS = [(0.0, 9, 1.6), (0.08, -10, 1.3), (0.34, 7, 1.5), (0.35, -6, 1.1), (0.52, 9, 1.0),
         (0.65, -5.5, 1.4), (0.66, 5, 1.1), (0.86, -3, 1.0), (0.2, 10.5, 1.0)]


def stars(phi, twinkle):
    m = Mesh()
    rng = np.random.RandomState(3)
    for i, (u, off, sz) in enumerate(STARS):
        c, d = bezier(u)
        q = c + np.array([-d[1], d[0]]) * off
        ang = rng.rand() * 1.2
        sz = sz * (1 - twinkle * (0.5 + 0.5 * math.sin(TWO_PI * (phi * (1 + i % 2) + i * 0.37))))
        e1 = np.array([math.cos(ang), math.sin(ang)]) * sz
        e2 = np.array([-e1[1], e1[0]])
        for t in (4, -4):
            vs = [m.vert(w[1], w[0], t) for w in (q - e1 - e2, q + e1 - e2, q + e1 + e2, q - e1 + e2)]
            m.quad(*vs, "star")
            m.quad(*vs[::-1], "star")
    return m


def motes(phi, count, rise, size, seed, speed=1):
    """Square motes that lift off the blade, swell, then shrink away."""
    m = Mesh()
    rng = np.random.RandomState(seed)
    for i in range(count):
        u0, off, t0, ph = rng.uniform(-0.05, 0.95), rng.uniform(-14, 16), rng.uniform(-7, 7), rng.rand()
        drift, sway, sz = rng.uniform(-0.25, 0.35), rng.uniform(2, 5), size * rng.uniform(0.7, 1.25)
        life = (phi * speed + ph) % 1.0
        c, d = bezier(u0)
        q = c + np.array([-d[1], d[0]]) * off
        p = q[0] + rise * drift * life + sway * math.sin(TWO_PI * (life + ph))
        s = q[1] - rise * life
        r = sz * math.sin(math.pi * life) ** 0.7
        col = "mote" if i % 3 else "rim_hi"
        vs = [m.vert(s + a * r, p + b * r, t0 + 2 * life) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        m.quad(*vs, col)
        m.quad(*vs[::-1], col)
    return m


# ------------------------------------------------------------------ variants
def variant_shroud(phi):
    """A. Thick, smooth shroud of void-light with motes lifting off the blade."""
    m = Mesh()
    m.add(oc.steel())
    m.add(core_and_rim())
    breathe = lambda j, n: 1.2 * math.sin(TWO_PI * (phi + j / n))
    outer = ring(15.0, 0.0, 27, 12, breathe)
    mid = ring(6.0, 0.35, 18, 6)
    m.add(both(lambda s: band(mid, outer, s * 7, 0, "aura", s)))
    m.add(both(lambda s: sheet(mid, s * 7, "aura_soft", s)))
    m.add(stars(phi, 0.35))
    m.add(motes(phi, 12, 52, 2.3, 11))
    return m


def variant_voidfire(phi):
    """B. Flames of void-fire licking off the back of the blade."""
    m = Mesh()
    m.add(oc.steel())
    m.add(core_and_rim())

    def flame(amp, lobes, speed, shift):
        def f(j, n):
            w = math.sin(TWO_PI * (lobes * j / n - speed * phi + shift))
            w2 = math.sin(TWO_PI * (2 * lobes * j / n + speed * phi + shift * 2))
            edge = 1.0 if j <= len(US) else 0.3      # mostly off the back (outer) edge
            return edge * amp * max(0.0, 0.75 * w + 0.25 * w2) ** 1.5
        f.lean = (-0.45, -0.35)
        return f

    base = ring(1.5, 0.9, 13, 2)
    hot = ring(3.5, 0.6, 15, 4, flame(13, 5, 1, 0.0))
    cool = ring(6.0, 0.3, 19, 7, flame(27, 5, 1, 0.12))
    m.add(both(lambda s: band(base, cool, s * 2, s * 2, "aura_faint", s)))
    m.add(both(lambda s: band(base, hot, s * 2, s * 2, "aura_hot", s)))
    m.add(stars(phi, 0.2))
    m.add(motes(phi, 6, 34, 1.5, 5, speed=2))
    return m


def variant_rift(phi):
    """C. An unstable rift: crackling rim, two breathing halos, orbiting fragments."""
    m = Mesh()
    m.add(oc.steel())
    crackle = lambda k: 0.45 + 1.0 * abs(math.sin(TWO_PI * (phi + k * 0.37)))
    rim = ring(2.6, 1.0, 15, 3, spike_fn=crackle)
    m.add(core_and_rim(rim))
    glow = ring(5.5, 0.5, 17, 5)
    m.add(both(lambda s: band(ring(1.5, 0.9, 13, 2), glow, s * 2, s * 2, "aura_soft", s)))
    for off in (0.0, 0.5):
        life = (phi + off) % 1.0
        w = 4 + 20 * life
        thick = 4.5 * (1 - life) ** 0.8
        a = ring(w, 0.6 * (1 - life), 14 + w, 2 + w * 0.7)
        bq = ring(w + thick, 0.6 * (1 - life), 14 + w + thick, 2 + (w + thick) * 0.7)
        m.add(both(lambda s: band(a, bq, s * 2, s * 2, "ripple", s)))
    m.add(stars(phi, 0.85))
    # fragments orbiting the blade
    for i, (u, rad, tr, ph, sz, col) in enumerate([(0.15, 24, 11, 0.0, 2.6, "steel_hi"), (0.45, 22, 10, 0.4, 2.0, "star"),
                                                   (0.7, 18, 9, 0.7, 2.2, "steel"), (0.9, 14, 8, 0.2, 1.7, "rim_hi")]):
        c, d = bezier(u)
        n = np.array([-d[1], d[0]])
        th = TWO_PI * (phi + ph) * (1 if i % 2 == 0 else -1)
        q = c + n * rad * math.cos(th)
        m.add(octa((q[1], q[0], tr * math.sin(th)), sz, sz * 0.7, sz * 0.8, (col, "steel_lo" if "steel" in col else col)))
    return m


VARIANTS = [("A  Shroud", variant_shroud), ("B  Voidfire", variant_voidfire), ("C  Rift", variant_rift)]


def static_parts():
    m = Mesh()
    for part in (oc.haft(), oc.hilt(), oc.roots()):
        m.add(part)
    return m


if __name__ == "__main__":
    out, frames = sys.argv[1], int(sys.argv[2])
    static = static_parts()
    R = rot(yaw=math.radians(24), roll=math.radians(-10))
    size = (440, 430)
    font = ImageFont.load_default(size=20)
    seq = []
    for fi in range(frames):
        phi = fi / frames
        row = Image.new("RGB", (size[0] * 3, size[1]))
        for vi, (label, fn) in enumerate(VARIANTS):
            m = Mesh()
            m.add(static)
            m.add(fn(phi))
            im = render(m, PAL, size=size, R=R, scale=2.45, center=(46, 22))
            ImageDraw.Draw(im).text((12, 10), label, fill=(255, 235, 60), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
            row.paste(im, (size[0] * vi, 0))
            if fi == 0:
                print(label, "faces", len(m.f), "verts", len(m.v))
        seq.append(row)
        if fi == 0:
            row.save(f"{out}/variants_frame0.png")
    seq[0].save(f"{out}/ocellus_aura_options.gif", save_all=True, append_images=seq[1:], duration=75, loop=0)


def variant_final(phi, mote_phi=None):
    """Chosen mix: A's shroud and motes + C's crackling rim and twinkling stars."""
    m = Mesh()
    m.add(oc.steel())
    crackle = lambda k: 0.45 + 1.0 * abs(math.sin(TWO_PI * (phi + k * 0.37)))
    m.add(core_and_rim(ring(2.6, 1.0, 15, 3, spike_fn=crackle)))
    breathe = lambda j, n: 1.2 * math.sin(TWO_PI * (phi + j / n))
    outer = ring(15.0, 0.0, 27, 12, breathe)
    mid = ring(6.0, 0.35, 18, 6)
    m.add(both(lambda s: band(mid, outer, s * 7, 0, "aura", s)))
    m.add(both(lambda s: sheet(mid, s * 7, "aura_soft", s)))
    m.add(stars(phi, 0.85))
    m.add(motes(phi if mote_phi is None else mote_phi, 12, 52, 2.3, 11))
    return m
