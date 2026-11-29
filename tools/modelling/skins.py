"""The five other Fractured Archive bosses as scythe skins, in OSRS style.

Style rules: chunky low-poly shapes with 4-8 sided tubes, thick bevelled blades with a lighter
cutting edge, flat colours with slight per-face lightness variation, opaque materials, and
translucency only for magic glows.

Every builder takes (phi, end): phi in [0, 1) is the idle-effect loop position, end is where
the haft stops (shortened for icons). Topology is identical for every phi, so the exporter
can store the idle effect as vertex animation.
"""
import colorsys
import math

import numpy as np

from meshlib import Mesh, tube, octa, plate, ear_clip

TAU = 2 * math.pi


# ------------------------------------------------------------------ helpers
class Pal(dict):
    def __call__(self, name, rgb, a=1.0):
        self[name] = (tuple(rgb), a)
        return name


def bez(p0, p1, p2):
    p0, p1, p2 = (np.array(q, float) for q in (p0, p1, p2))

    def f(u):
        if u > 1.0:
            pt, d = f(1.0)
            return pt + d * (u - 1.0) * 60, d
        pt = (1 - u) ** 2 * p0 + 2 * u * (1 - u) * p1 + u ** 2 * p2
        d = 2 * (1 - u) * (p1 - p0) + 2 * u * (p2 - p1)
        return pt, d / np.linalg.norm(d)
    return f


def outward(d):
    """Normal on the convex (spine) side of a blade curve, in (p, s)."""
    n = np.array([-d[1], d[0]])
    return -n if n[1] > 0 else n


def T(pts):
    """[(p, s, t)] -> [(s, p, t)]"""
    return [(q[1], q[0], q[2] if len(q) > 2 else 0.0) for q in pts]


def seg(a, b, r, c, sides=4):
    """Straight bar between two (p, s, t) points."""
    return tube(T([a, b]), [r, r], sides, c)


def spike(pts, r0, c, sides=4):
    """Tapering horn/flame along (p, s, t) points."""
    n = len(pts)
    return tube(T(pts), [r0 * (1 - i / (n - 1)) for i in range(n)], sides, c)


def band(s0, s1, r, c, sides=6):
    return tube([(s0, 0, 0), (s1, 0, 0)], [r, r], sides, c)


def disc(s, p, r, h, c, sides=8):
    """Flat round plate facing the blade faces (axis along t)."""
    return tube([(s, p, -h), (s, p, h)], [r, r], sides, c)


def blob(s, p, t, r, c, sides=6, rings=4, stretch=1.0):
    path, radii = [], []
    for i in range(rings + 1):
        a = math.pi * i / rings
        path.append((s - r * stretch * math.cos(a), p, t))
        radii.append(r * math.sin(a) if 0 < i < rings else 0.0)
    return tube(path, radii, sides, c)


def haft_tube(segs, sides):
    """A whole haft as one closed surface. segs: contiguous [(s0, s1, r_top, r_bottom, colour)]
    from the head down. Raised wraps are steps in the radius, never separate rings laid over
    the shaft: the game sorts a model's faces instead of depth-testing them, so overlapping
    parts flicker through each other."""
    path, radii, cols = [], [], []
    for i, (s0, s1, r0, r1, c) in enumerate(segs):
        if i == 0:
            path.append((s0, 0, 0))
            radii.append(r0)
        elif abs(segs[i - 1][3] - r0) > 1e-6:
            path.append((s0, 0, 0))
            radii.append(r0)
            cols.append(c if r0 > segs[i - 1][3] else segs[i - 1][4])
        path.append((s1, 0, 0))
        radii.append(r1)
        cols.append(c)
    return tube(path, radii, sides, cols)


def face_t(u, x, w_out, w_in, thick, edge_frac=0.38):
    """Height of a blade3 face above the centre plane, at x along the outward normal."""
    wo, wi, th = w_out(u), w_in(u), thick(u)
    lo = -wi * (1 - edge_frac)
    if x <= lo:
        return 0.8 * th * max(0.0, (x + wi) / (wi * edge_frac))
    return 0.8 * th + 0.2 * th * (x - lo) / (wo - lo)


def decal(cf, u, pts, w_out, w_in, thick, col, side, lift=0.35, ref=None):
    """A flat single-sided shape painted on a blade face. pts are (along, out) offsets from the
    blade centre line at u. Single-sided so the decal on the far face is culled, which lets
    decals use a higher draw priority without showing through the blade."""
    c, d = cf(u)
    n = outward(d)
    world = [c + d * a + n * o for a, o in pts]
    t = max(face_t(u, o, w_out, w_in, thick) for _, o in (ref or pts)) + lift
    m = Mesh()
    vs = [m.vert(q[1], q[0], side * t) for q in world]
    for a, b, cc in ear_clip([tuple(q) for q in world]):
        m.tri(vs[a], vs[b], vs[cc], col)
    v = np.array(m.v)
    fixed = []
    for a, b, cc, name in m.f:
        nz = np.cross(v[b] - v[a], v[cc] - v[a])[2]
        fixed.append((a, cc, b, name) if nz * side < 0 else (a, b, cc, name))
    m.f = fixed
    return m


def diamond(r):
    return [(-r, 0), (0, -r * 0.75), (r, 0), (0, r * 0.75)]


def blade3(cf, u0, u1, k, w_out, w_in, thick, cols, edge_frac=0.38, tip=True):
    """OSRS-style single-edged blade: a flat spine on the outer side, a broad body, and a
    bevelled cutting edge on the inner side. cols = (spine, body, edge)."""
    m = Mesh()
    rows = []
    for i in range(k + 1):
        u = u0 + (u1 - u0) * i / k
        c, d = cf(u)
        n = outward(d)
        if tip and i == k:
            rows.append([m.vert(c[1], c[0], 0)] * 5)
            continue
        wo, wi, th = w_out(u), w_in(u), thick(u)
        so, mid, ed = c + n * wo, c - n * wi * (1 - edge_frac), c - n * wi
        rows.append([m.vert(so[1], so[0], th), m.vert(mid[1], mid[0], th * 0.8), m.vert(ed[1], ed[0], 0),
                     m.vert(mid[1], mid[0], -th * 0.8), m.vert(so[1], so[0], -th)])
    for i in range(k):
        r0, r1 = rows[i], rows[i + 1]
        edge = cols[2](u0 + (u1 - u0) * (i + 0.5) / k) if callable(cols[2]) else cols[2]
        seg_cols = [cols[1], edge, edge, cols[1], cols[0]]
        for j in range(5):
            j2 = (j + 1) % 5
            if r1[j] == r1[j2]:
                m.tri(r0[j], r0[j2], r1[j2], seg_cols[j])
            else:
                m.quad(r0[j], r0[j2], r1[j2], r1[j], seg_cols[j])
    r = rows[0]
    m.tri(r[0], r[2], r[1], cols[0])
    m.tri(r[0], r[3], r[2], cols[0])
    m.tri(r[0], r[4], r[3], cols[0])
    return m.orient_outward()


def face_point(cf, u, off, w_out, thick, side):
    """A point on a blade3 face: off along the outward normal, on the +t (side=1) or -t face."""
    c, d = cf(u)
    q = c + outward(d) * off
    return q, side * (thick(u) * 0.92 + 0.35)


def wave(phi, freq, offset):
    return math.sin(TAU * (freq * phi + offset))


def frac(x):
    return x - math.floor(x)


# ------------------------------------------------------------------ skin record
class Skin:
    def __init__(self, sid, name, build, pal, curve, w_out, w_in, motes, rip, trail, plain=(), icon_keep=(), decals=()):
        self.id, self.name, self.build, self.pal = sid, name, build, pal
        self.curve, self.w_out, self.w_in = curve, w_out, w_in
        self.motes = motes          # ([rgb, ...], rise per client tick; negative falls)
        self.rip = rip              # (aura rgb, rim rgb, core rgb, further rims cycled along the rip...)
        self.trail = trail          # gradient stops along the swing trail, 2 or more rgb
        self.decals = dict(decals)  # colour -> draw priority for painted-on layers (higher draws on top)
        self.plain = set(plain)     # colours that keep a flat tone (glows, effects)
        self.icon_keep = set(icon_keep)  # translucent colours that still belong in the icon


def stylize(mesh, pal, plain, amount=4.0):
    """Jagex-style per-face lightness variation on opaque materials. Paired triangles (quads)
    share a tone so faces read as facets, not noise."""
    new_pal = dict(pal)
    faces = []
    for i, (a, b, c, name) in enumerate(mesh.f):
        rgb, alpha = pal[name]
        if alpha < 0.999 or name in plain:
            faces.append((a, b, c, name))
            continue
        k = (((i // 2) * 2654435761) >> 9) % 3 - 1
        var = f"{name}~{k}"
        if var not in new_pal:
            h, l, s = colorsys.rgb_to_hls(*(x / 255.0 for x in rgb))
            l = min(1.0, max(0.0, l + k * amount / 127.0))
            new_pal[var] = (tuple(int(round(x * 255)) for x in colorsys.hls_to_rgb(h, l, s)), alpha)
        faces.append((a, b, c, var))
    out = Mesh()
    out.v, out.f = mesh.v, faces
    return out, new_pal


# ------------------------------------------------------------------ The Dagon'hai
# The trio's elemental phase: fire, water, earth and air.
DG = Pal()
DG_CURVE = bez((4, 10), (78, -10), (110, 56))
DG_WO = lambda u: 6.0 * (1 - u) + 1.6
DG_WI = lambda u: 13.0 * (1 - u) ** 0.7 + 1.2
DG_TH = lambda u: 5.0 * (1 - u) + 1.3
ELEMENTS = [((206, 44, 32), (130, 24, 20)), ((44, 96, 206), (26, 56, 138)),
            ((132, 92, 48), (86, 58, 30)), ((72, 172, 82), (40, 108, 50))]


def dagonhai(phi, end=248):
    staff, gold = DG("staff", (46, 38, 40)), DG("gold", (206, 164, 54))
    iron, iron_d = DG("iron", (74, 72, 80)), DG("iron_d", (46, 44, 52))
    pot, pot_l, brew = DG("pot", (64, 62, 70)), DG("pot_l", (92, 90, 98)), DG("brew", (40, 30, 52))
    el = [DG(f"el{i}", lit) for i, (lit, _) in enumerate(ELEMENTS)]
    el_d = [DG(f"el{i}_d", dark) for i, (_, dark) in enumerate(ELEMENTS)]
    rune = [DG(f"rune{i}", lit) for i, (lit, _) in enumerate(ELEMENTS)]
    stone = DG("stone", (150, 146, 140))
    m = Mesh()
    # staff: one surface, with a raised wrap for each element and a gold foot
    segs = [(-6, 22, 6.2, 6.2, iron_d), (22, 64, 4.4, 4.4, staff)]
    s0 = 64
    for i in range(4):
        if s0 + 14 >= end - 12:
            break
        segs += [(s0, s0 + 14, 5.4, 5.4, el[i]), (s0 + 14, s0 + 40, 4.4, 4.4, staff)]
        s0 += 40
    segs += [(s0, end - 10, 4.4, 4.4, staff), (end - 10, end - 3, 5.2, 5.2, gold), (end - 3, end + 7, 5.2, 0, gold)]
    m.add(haft_tube(segs, 6))
    # wizard-hat finial
    m.add(tube([(-5, 0, 0), (-7, 0, 0)], [10.5, 10.5], 8, staff))
    m.add(tube([(-7, 0, 0), (-11, 0, 0), (-20, -1.5, 0), (-30, -5, 0), (-38, -11, 0)],
               [6.8, 5.8, 3.8, 1.8, 0], 6, [el[0], staff, staff, staff]))
    # black-iron blade, its edge banded in the four elements, set with rune stones
    edge = lambda u: el[min(3, int(u * 4))]
    m.add(blade3(DG_CURVE, 0, 1, 12, DG_WO, DG_WI, DG_TH, (iron_d, iron, edge)))
    for i, u in enumerate((0.16, 0.36, 0.56, 0.74)):
        r = 4.2 - 0.5 * i
        for side in (1, -1):
            m.add(decal(DG_CURVE, u, diamond(r + 1.2), DG_WO, DG_WI, DG_TH, stone, side))
            m.add(decal(DG_CURVE, u, diamond(r * 0.62), DG_WO, DG_WI, DG_TH, rune[i], side, lift=0.7, ref=diamond(r + 1.2)))
    # the cauldron, hung off the back of the head
    cp = -27.0
    m.add(tube([(19, cp, 0), (12, cp, 0), (0, cp, 0), (-8, cp, 0)], [5.0, 14.0, 15.0, 14.2], 8, [pot, pot, pot_l]))
    m.add(tube([(-8, cp, 0), (-8.8, cp, 0)], [12.4, 12.4], 8, brew))
    for side in (1, -1):
        m.add(octa((-3, cp + side * 15.5, 0), 3.0, 1.8, 3.0, (pot_l, pot)))
    m.add(tube([(5, -1, 0), (5, cp + 12, 0)], [2.8, 2.8], 4, iron))
    # bubbles of each element rising from the brew
    for k in range(4):
        life = frac(2 * phi + k / 4.0)
        r = 2.6 * math.sin(math.pi * life) + 0.06
        a = TAU * k / 4
        m.add(octa((-9 - 8 * life, cp + 5 * math.cos(a), 5 * math.sin(a)), r, r, r, (el[k], el_d[k])))
    # four elemental flames dancing round the cauldron
    for k in range(8):
        a = TAU * k / 8 + 0.3
        h = 21 + 7 * wave(phi, 2, k * 0.37)
        sway = 2.5 * wave(phi, 1, k * 0.21)
        base = (cp + 14.2 * math.cos(a), 10, 14.2 * math.sin(a))
        mid = (cp + 16.5 * math.cos(a) + sway, 10 - h * 0.5, 16.5 * math.sin(a))
        tip = (cp + 15.5 * math.cos(a) - sway, 10 - h, 15.5 * math.sin(a))
        m.add(spike([base, mid, tip], 4.0, [el[k % 4], el_d[k % 4]], sides=3))
    return m


DAGONHAI = Skin("dagonhai", "The Dagon'hai", dagonhai, DG, DG_CURVE, DG_WO, DG_WI,
                motes=([lit for lit, _ in ELEMENTS], 0.8),
                rip=((226, 226, 236), ELEMENTS[0][0], (40, 36, 46), ELEMENTS[1][0], ELEMENTS[2][0], ELEMENTS[3][0]),
                trail=[lit for lit, _ in ELEMENTS],
                plain=["el0", "el1", "el2", "el3", "el0_d", "el1_d", "el2_d", "el3_d", "rune0", "rune1", "rune2", "rune3", "brew"],
                decals={"stone": 1, "rune0": 2, "rune1": 2, "rune2": 2, "rune3": 2})


# ------------------------------------------------------------------ Dreadnoth the Jellied
# A long-snouted beast skeleton suspended in a block of red jelly.
JL = Pal()
JL_CURVE = bez((4, 10), (78, -10), (110, 56))
JL_WO = lambda u: 3.6 * (1 - u) + 1.0
JL_WI = lambda u: 9.0 * (1 - u) ** 0.7 + 0.9
JL_TH = lambda u: 3.4 * (1 - u) + 1.0


def dreadnoth(phi, end=248):
    bone, bone_d, bone_l = JL("bone", (224, 212, 182)), JL("bone_d", (172, 156, 124)), JL("bone_l", (240, 232, 210))
    socket = JL("socket", (70, 16, 24))
    jelly, jelly_e = JL("jelly", (192, 12, 34), 0.58), JL("jelly_e", (226, 44, 64), 0.58)
    drip = JL("drip", (176, 18, 38))
    m = Mesh()
    # spine haft: vertebrae as radius steps on one surface
    segs, s0, i = [], -2.0, 0
    while s0 < end - 4:
        s1 = min(s0 + 9, end - 4)
        r = 5.4 if i % 2 == 0 else 3.4
        segs.append((s0, s1, r, r, bone if i % 2 == 0 else bone_d))
        s0, i = s1, i + 1
    segs.append((end - 4, end + 6, 6.0, 0, bone_l))
    m.add(haft_tube(segs, 6))
    # bone blade with ribs breaking out of its back
    m.add(blade3(JL_CURVE, 0, 1, 9, JL_WO, JL_WI, JL_TH, (bone_d, bone, bone_l)))
    for u in (0.14, 0.3, 0.46, 0.62, 0.78):
        c, d = JL_CURVE(u)
        n = outward(d)
        L = 22 * (1 - 0.5 * u)
        base = c + n * JL_WO(u)
        m.add(spike([tuple(base) + (0,), tuple(base + n * L * 0.6 + d * L * 0.12) + (0,),
                     tuple(base + n * L * 0.85 + d * L * 0.55) + (0,)], 3.0, bone))
    # the beast's skull at the joint: long snout pointing back, open jaw, swept horns
    sk = (-6.0, -6.0)                                   # (s, p) of the back of the cranium
    m.add(tube([(sk[0], sk[1] + 6, 0), (sk[0] - 1, sk[1] - 2, 0), (sk[0] + 1, sk[1] - 16, 0), (sk[0] + 3, sk[1] - 30, 0), (sk[0] + 4, sk[1] - 36, 0)],
               [5.5, 8.0, 6.0, 4.0, 0], 6, [bone_l, bone, bone, bone_d]))
    m.add(tube([(sk[0] + 6, sk[1] + 2, 0), (sk[0] + 9, sk[1] - 12, 0), (sk[0] + 12, sk[1] - 27, 0), (sk[0] + 12.5, sk[1] - 31, 0)],
               [3.4, 3.0, 2.0, 0], 5, [bone_d, bone_d, bone_d]))
    for side in (1, -1):
        m.add(spike([(sk[1] + 2, sk[0] - 5, side * 4), (sk[1] + 10, sk[0] - 14, side * 7), (sk[1] + 22, sk[0] - 16, side * 8)], 2.6, bone_l))
        m.add(octa((sk[0] - 2, sk[1] - 8, side * 6.2), 2.2, 3.0, 0.9, (socket, socket)))
        for k in range(4):                              # teeth
            q = sk[1] - 14 - k * 4.5
            m.add(spike([(q, sk[0] + 4, side * 2.4), (q - 0.5, sk[0] + 7.5, side * 2.2)], 1.2, bone_l, sides=3))
    # a block of jelly around the skull, wobbling
    wob = 1 + 0.07 * wave(phi, 1, 0)
    r = 15 * wob
    m.add(tube([(sk[0] - r * 0.8 / wob, sk[1] - 14, 0), (sk[0] + r * 0.8 / wob, sk[1] - 14, 0)], [r * 1.25, r * 1.25], 4, jelly))
    # the jelly hull, rippling along the blade
    ripple = lambda u: 1.8 * wave(phi, 1, -2.0 * u)
    m.add(blade3(JL_CURVE, 0, 1.1, 10,
                 lambda u: 12 * max(0.0, 1 - u) ** 0.6 + 3 + ripple(u),
                 lambda u: 18 * max(0.0, 1 - u) ** 0.6 + 3 + ripple(u + 0.25),
                 lambda u: 6.5 * max(0.0, 1 - u) + 2.6 + 0.4 * ripple(u),
                 (jelly, jelly, jelly_e)))
    # drips forming on the lower edge
    for k, u in enumerate((0.3, 0.55, 0.78)):
        c, d = JL_CURVE(u)
        base = c - outward(d) * (18 * (1 - u) ** 0.6 + 2)
        life = frac(2 * phi + k * 0.37)
        L = 3 + 16 * life
        m.add(tube(T([(base[0], base[1], 0), (base[0], base[1] + L * 0.55, 0), (base[0], base[1] + L, 0)]),
                   [3.0, 1.5, 2.8], 5, drip))
    return m


DREADNOTH = Skin("dreadnoth", "Dreadnoth the Jellied", dreadnoth, JL, JL_CURVE, JL_WO, JL_WI,
                 motes=([(226, 40, 60), (150, 12, 32)], -0.9),
                 rip=((240, 80, 100), (206, 30, 50), (110, 10, 26)),
                 trail=[(255, 130, 140), (150, 10, 30)],
                 plain=("socket", "drip"), icon_keep=("jelly", "jelly_e"))


# ------------------------------------------------------------------ Moia
MO = Pal()
MO_CURVE = bez((4, 10), (80, -12), (112, 54))
MO_WO = lambda u: 6.0 * (1 - u) + 1.4
MO_WI = lambda u: 11.0 * (1 - u) ** 0.7 + 1.0
MO_TH = lambda u: 4.4 * (1 - u) + 1.2


def moia(phi, end=248):
    iron, iron_l, iron_d = MO("iron", (84, 82, 94)), MO("iron_l", (118, 116, 128)), MO("iron_d", (54, 52, 64))
    purple, purple_d = MO("purple", (122, 72, 172)), MO("purple_d", (82, 46, 120))
    bone, bone_s, bone_e = MO("bone", (226, 222, 236)), MO("bone_s", (150, 144, 172)), MO("bone_e", (196, 190, 216))
    hair, hair_s = MO("hair", (240, 238, 248)), MO("hair_s", (184, 178, 204))
    eye, soul, soul_d = MO("eye", (198, 132, 255)), MO("soul", (160, 98, 222)), MO("soul_d", (96, 52, 150))
    glow = MO("glow", (176, 112, 244), 0.3)
    m = Mesh()
    # square graveyard-iron haft as one surface, fence-spike finial and foot
    segs = [(-32, -13, 0, 3.2, iron_l), (-13, -9, 3.2, 7.0, iron), (-9, -3, 7.0, 3.9, iron_l), (-3, 20, 5.4, 5.4, iron_d), (20, 52, 3.9, 3.9, iron)]
    s0 = 52
    for w in (52, 150):
        if w + 17 >= end - 8:
            break
        segs += [(s0, w, 3.9, 3.9, iron)] if w > s0 else []
        segs += [(w, w + 14, 4.9, 4.9, purple), (w + 14, w + 17, 5.2, 5.2, purple_d)]
        s0 = w + 17
    segs += [(s0, end - 8, 3.9, 3.9, iron), (end - 8, end + 8, 4.6, 0, iron_d)]
    m.add(haft_tube(segs, 4))
    # pale blade with a crest of spiked hair along its back
    m.add(blade3(MO_CURVE, 0, 1, 9, MO_WO, MO_WI, MO_TH, (bone_s, bone, bone_e)))
    for u in (0.1, 0.26, 0.42, 0.58, 0.74):
        c, d = MO_CURVE(u)
        n = outward(d)
        L = 27 * (1 - 0.55 * u)
        base = c + n * MO_WO(u) * 0.6
        half = 6.5 * (1 - 0.4 * u)
        tri = [tuple(base - d * half), tuple(base + d * half), tuple(base + n * L * 0.72 - d * L * 0.62)]
        m.add(plate(tri, -1.8, 1.8, hair, hair, hair_s))
    # carved skull at the joint, eyes burning purple
    sp = -10.0
    m.add(tube([(-11, sp, 0), (-8, sp, 0), (-2, sp, 0), (3, sp, 0)], [0, 6.6, 7.0, 5.0], 6, bone))
    m.add(tube([(3, sp, 0), (8, sp, 0)], [4.6, 3.4], 6, bone_s))
    m.add(tube([(2, sp + 5, 0), (2, -4, 0)], [2.4, 2.4], 4, iron_d))
    for side in (1, -1):
        for dp in (-2.8, 2.8):
            m.add(octa((-3, sp + dp, side * 6.0), 2.0, 1.8, 1.0, (eye, eye)))
    pulse = 1 + 0.12 * wave(phi, 1, 0)
    m.add(octa((-3, sp, 0), 13 * pulse, 12 * pulse, 12 * pulse, (glow, glow)))
    # soul orbs drifting around the blade
    for k, u in enumerate((0.25, 0.55, 0.85)):
        c, d = MO_CURVE(u)
        n = outward(d)
        a = TAU * (phi + k / 3.0)
        q = c + n * (MO_WO(u) + 13 + 3 * math.sin(a)) + d * 4 * math.cos(a)
        t = 7 * math.cos(a)
        r = 5.8 - 0.7 * k
        m.add(octa((q[1], q[0], t), r, r, r, (soul, soul_d)))
        tail = q - d * 8 - n * 2
        m.add(spike([(q[0], q[1], t), ((q[0] + tail[0]) / 2, (q[1] + tail[1]) / 2, t * 0.9), (tail[0], tail[1], t * 0.8)],
                    r * 0.7, soul_d, sides=3))
    return m


MOIA = Skin("moia", "Moia", moia, MO, MO_CURVE, MO_WO, MO_WI,
            motes=([(204, 152, 255), (132, 80, 204)], 0.5),
            rip=((190, 150, 255), (224, 218, 244), (58, 38, 88)),
            trail=[(236, 232, 255), (110, 60, 170)],
            plain=("eye", "soul", "soul_d"))


def puffs(m, col, origin, n, phi, rise, drift, size, rate=1.0):
    """Smoke puffs leaving a point, swelling as they rise, then thinning away. origin (p, s)."""
    for k in range(n):
        life = frac(phi * rate + k / n)
        r = (size * 0.3 + size * life) * min(1.0, 3.2 * (1 - life)) + 0.06
        m.add(blob(origin[1] - rise * life, origin[0] + drift * life * (1 if k % 2 else -0.6), 0, r, col, sides=6, rings=4))



# ------------------------------------------------------------------ Bork and the Smorks: the siege reaper
# The top of the haft is a cannon barrel, still smoking. A crude hammered blade with a toothed
# spine is lashed on with bronze straps, and a single tusk curls up beside the muzzle.
BK = Pal()
BK_CURVE = bez((6, 12), (72, -4), (104, 52))
BK_WO = lambda u: 7.0 * (1 - u) + 2.4
BK_WI = lambda u: 18.0 * (1 - u) ** 0.55 + 2.2
BK_TH = lambda u: 5.6 * (1 - u) + 1.7


def bork(phi, end=248):
    iron_d, iron, iron_l = BK("iron_d", (50, 50, 56)), BK("iron", (82, 82, 90)), BK("iron_l", (146, 146, 150))
    bronze, bronze_d = BK("bronze", (156, 114, 54)), BK("bronze_d", (104, 74, 36))
    oak, hide, rope = BK("oak", (88, 60, 36)), BK("hide", (118, 86, 56)), BK("rope", (150, 124, 84))
    ivory, bore = BK("ivory", (226, 214, 180)), BK("bore", (18, 16, 18))
    ember = BK("ember", (255, 156, 40))
    strap, strap_d = BK("strap", (156, 114, 54)), BK("strap_d", (104, 74, 36))
    smoke = BK("smoke", (186, 184, 176), 0.5)
    m = Mesh()
    segs = [(-32, -26, 10.0, 10.0, iron_d),            # muzzle lip
            (-26, -6, 7.8, 8.2, iron),                 # chase
            (-6, 4, 9.4, 9.4, bronze),                 # strap the blade is lashed under
            (4, 30, 8.4, 8.8, iron),
            (30, 36, 9.8, 9.8, bronze),                # reinforce ring
            (36, 58, 9.0, 9.6, iron),                  # breech
            (58, 64, 6.0, 6.0, iron_d),
            (64, 70, 5.4, 5.4, bronze_d),
            (70, 126, 5.0, 5.0, oak),
            (126, 154, 5.8, 5.8, hide),
            (154, end - 12, 5.0, 5.0, oak),
            (end - 12, end - 6, 6.2, 6.2, iron_d),
            (end - 6, end + 12, 6.2, 0, iron_d)]
    m.add(haft_tube(segs, 8))
    m.add(tube([(-32.1, 0, 0), (-32.6, 0, 0)], [6.4, 6.4], 8, bore))
    # hammered blade with a toothed spine
    m.add(blade3(BK_CURVE, 0, 1, 9, BK_WO, BK_WI, BK_TH, (iron_d, iron, iron_l)))
    for u in (0.24, 0.4, 0.56, 0.72):
        c, d = BK_CURVE(u)
        n = outward(d)
        base = c + n * (BK_WO(u) - 0.5)
        tip = c + n * (BK_WO(u) + 6.5 - 3 * u) - d * 4
        m.add(spike([(base[0], base[1], 0), (tip[0], tip[1], 0)], BK_TH(u) * 0.95, iron_d, sides=4))
    for side in (1, -1):
        # the bronze straps over the blade root, riveted
        for a in (-1.5, 6.5):
            m.add(decal(BK_CURVE, 0.1, [(a - 2.2, -BK_WI(0.1) * 0.85), (a + 2.2, -BK_WI(0.1) * 0.85),
                                         (a + 2.2, BK_WO(0.1) * 0.9), (a - 2.2, BK_WO(0.1) * 0.9)],
                        BK_WO, BK_WI, BK_TH, strap, side))
        for a, o in ((-1.5, -4), (6.5, 2)):
            m.add(decal(BK_CURVE, 0.1, [(a + x, o + y) for x, y in diamond(1.3)], BK_WO, BK_WI, BK_TH, strap_d, side,
                        lift=0.7, ref=[(a, -BK_WI(0.1) * 0.85), (a, BK_WO(0.1) * 0.9)]))
    # a tusk curling up beside the muzzle
    m.add(spike([(-7, 6, 0), (-17, -6, 0), (-21, -22, 0), (-16, -36, 0)], 5.0, ivory, sides=5))
    # slow match from the touch-hole, its ember glowing
    m.add(tube(T([(-9.2, 50, 0), (-12.5, 54, 0), (-13, 60, 0), (-11, 64, 0)]), [1.3, 1.3, 1.3, 1.3], 4, rope))
    e = 1.8 + 0.6 * wave(phi, 6, 0)
    m.add(octa((64.5, -11, 0), e, e, e, (ember, ember)))
    # the muzzle still smoking
    puffs(m, smoke, (0, -33), 3, phi, 34, 6, 9)
    return m


BORK = Skin("bork", "Bork and the Smorks", bork, BK, BK_CURVE, BK_WO, BK_WI,
              motes=([(178, 176, 168), (255, 156, 40)], 0.55),
              rip=((186, 184, 176), (255, 156, 40), (60, 58, 56)),
              trail=[(255, 200, 80), (120, 110, 100)],
              plain=("ember", "bore"),
              decals={"strap": 1, "strap_d": 2})


# ------------------------------------------------------------------ Ezekiel: the seraph's glaive
# Polished steel with a gilded spine and a dark fuller that lightning runs along. Two small
# steel wings sweep back from the socket around a cyan crystal; a white-wrapped haft.
EZ = Pal()
EZ_CURVE = bez((4, 10), (84, -8), (114, 58))
EZ_WO = lambda u: 5.2 * (1 - u) + 1.4
EZ_WI = lambda u: 13.0 * (1 - u) ** 0.65 + 1.0
EZ_TH = lambda u: 4.6 * (1 - u) + 1.1
SMALL_WING = [(-2, 4), (-8, -6), (-18, -16), (-28, -20), (-24, -14), (-30, -12), (-22, -7), (-26, -3), (-14, -1)]


def lightning(m, rng, pts, r, col, on):
    """A jagged bolt through pts (p, s, t); collapsed onto the first point when off."""
    out = []
    for j, q in enumerate(pts):
        if on:
            jit = (rng.uniform(-2.2, 2.2), rng.uniform(-2.2, 2.2)) if 0 < j < len(pts) - 1 else (0, 0)
            out.append((q[0] + jit[0], q[1] + jit[1], q[2]))
        else:
            out.append((pts[0][0], pts[0][1] + 0.02 * j, pts[0][2]))
    m.add(tube(T(out), [r] * len(out), 3, col))


def ezekiel(phi, end=248):
    steel_d, steel, steel_l = EZ("steel_d", (104, 104, 132)), EZ("steel", (198, 202, 218)), EZ("steel_l", (240, 242, 250))
    gold, gold_d = EZ("gold", (210, 170, 62)), EZ("gold_d", (150, 114, 38))
    wrap, violet = EZ("wrap", (224, 222, 230)), EZ("violet", (108, 82, 168))
    cyan, cyan_d = EZ("cyan", (96, 228, 248)), EZ("cyan_d", (40, 150, 184))
    bolt, glow = EZ("bolt", (196, 248, 255)), EZ("glow", (100, 230, 250), 0.3)
    fuller = EZ("fuller", (104, 104, 132))
    m = Mesh()
    segs = [(-30, -22, 0.0, 4.2, gold), (-22, -18, 4.2, 4.2, gold_d), (-18, 20, 4.8, 4.8, steel_d),
            (20, 26, 5.6, 5.6, gold), (26, 112, 4.2, 4.2, wrap), (112, 118, 5.0, 5.0, violet),
            (118, 196, 4.2, 4.2, wrap), (196, 202, 5.0, 5.0, violet), (202, end - 14, 4.2, 4.2, wrap),
            (end - 14, end - 8, 5.4, 5.4, gold), (end - 8, end + 12, 5.4, 0, gold)]
    m.add(haft_tube(segs, 6))
    m.add(blade3(EZ_CURVE, 0, 1, 10, EZ_WO, EZ_WI, EZ_TH, (gold, steel, steel_l)))
    for side in (1, -1):
        for u0, u1 in ((0.08, 0.32), (0.32, 0.56), (0.56, 0.8)):
            pts = []
            for u, o in ((u0, 1.6), (u1, 1.6), (u1, -0.6), (u0, -0.6)):
                c, d = EZ_CURVE(u)
                pts.append(c + outward(d) * o * (1 - u * 0.6))
            c, d = EZ_CURVE((u0 + u1) / 2)
            n = outward(d)
            local = [(float(np.dot(q - c, d)), float(np.dot(q - c, n))) for q in pts]
            m.add(decal(EZ_CURVE, (u0 + u1) / 2, local, EZ_WO, EZ_WI, EZ_TH, fuller, side))
    # lightning running down the fuller, now and then
    frame = int(round(phi * 24)) % 24
    rng = np.random.RandomState(700 + frame)
    on = frame < 5
    for side in (1, -1):
        pts = []
        for u in np.linspace(0.08, 0.8, 7):
            c, d = EZ_CURVE(u)
            q = c + outward(d) * 0.5 * (1 - u * 0.6)
            pts.append((q[0], q[1], side * (EZ_TH(u) * 0.95 + 0.7)))
        lightning(m, rng, pts, 0.8, bolt, on)
    # small steel wings swept back from the socket
    for side in (1, -1):
        lift = lambda p, s, t, side=side: (s, p, t + side * 5.8)
        m.add(plate([(p * 1.35 - 4, s * 1.35 + 2) for p, s in SMALL_WING], -1.0, 1.0, steel_l, steel_l, steel_d, to3d=lift))
    # the cyan crystal set in the socket
    m.add(octa((4, -4.6, 0), 4.2, 2.6, 5.4, (cyan, cyan_d)))
    pulse = 1 + 0.2 * wave(phi, 2, 0)
    m.add(octa((4, -5.5, 0), 8 * pulse, 6 * pulse, 8 * pulse, (glow, glow)))
    return m


EZEKIEL = Skin("ezekiel", "Ezekiel", ezekiel, EZ, EZ_CURVE, EZ_WO, EZ_WI,
                 motes=([(156, 242, 255), (238, 252, 255)], 0.7),
                 rip=((140, 230, 250), (196, 248, 255), (230, 250, 255)),
                 trail=[(240, 255, 255), (60, 180, 230)],
                 plain=("cyan", "cyan_d", "bolt"),
                 decals={"fuller": 1})


BOSSES = [DAGONHAI, DREADNOTH, MOIA, BORK, EZEKIEL]
