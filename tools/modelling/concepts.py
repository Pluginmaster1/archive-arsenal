"""Rough concept scythes for the other Fractured Archive bosses. Static first-pass sketches."""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from meshlib import Mesh, tube, octa, plate, render, rot
import variants as V
import export_plugin

PAL = dict(V.PAL)


def col(name, rgb, a=1.0):
    PAL[name] = (rgb, a)
    return name


def bez(p0, p1, p2):
    p0, p1, p2 = map(lambda q: np.array(q, float), (p0, p1, p2))

    def f(u):
        pt = (1 - u) ** 2 * p0 + 2 * u * (1 - u) * p1 + u ** 2 * p2
        d = 2 * (1 - u) * (p1 - p0) + 2 * u * (p2 - p1)
        return pt, d / np.linalg.norm(d)
    return f


def normal(d):
    n = np.array([-d[1], d[0]])
    return -n if n[1] > 0 else n        # outer (convex) side


def T(pts):
    """(p, s, t) -> mesh (s, p, t)"""
    return [(q[1], q[0], q[2] if len(q) > 2 else 0) for q in pts]


def ridge(cf, u0, u1, k, hw, ridge_t, cols, point=True):
    """Double-edged blade along a curve. cols = (outer lit, outer shade, inner lit, inner shade)."""
    m = Mesh()
    rows = []
    for i in range(k + 1):
        u = u0 + (u1 - u0) * i / k
        c, d = cf(u)
        n = normal(d)
        w = hw(u)
        if point and i == k:
            w = 0
        ea, eb = c + n * w, c - n * w
        rows.append((m.vert(ea[1], ea[0], 0), m.vert(c[1], c[0], ridge_t), m.vert(eb[1], eb[0], 0), m.vert(c[1], c[0], -ridge_t)))
    cc = [cols[0], cols[2], cols[3], cols[1]]
    for i in range(k):
        r0, r1 = rows[i], rows[i + 1]
        for j in range(4):
            j2 = (j + 1) % 4
            m.quad(r0[j], r0[j2], r1[j2], r1[j], cc[j])
    a, b, c_, d_ = rows[0]
    m.tri(a, c_, b, cols[1]); m.tri(a, d_, c_, cols[1])
    return m.orient_outward()


def outline(cf, us, wo, wi, tip_ext=0.0):
    outer, inner = [], []
    for u in us:
        c, d = cf(min(u, 1.0))
        n = normal(d)
        outer.append(tuple(c + n * wo(u)))
        inner.append(tuple(c - n * wi(u)))
    c, d = cf(1.0)
    return outer + [tuple(c + d * tip_ext)] + inner[::-1]


def haft(cols, radii=None, n=5, wobble=1.0, top=-6):
    path = [(248, 0, 0), (236, 0.5 * wobble, 0), (196, 2 * wobble, 0.5), (150, -1.5 * wobble, 1), (104, 1.5 * wobble, -1),
            (64, -1 * wobble, 0), (30, 0, 0), (top, 0, 0)]
    radii = radii or [0, 2.6, 3.4, 3.6, 3.8, 4.0, 4.2, 3.4]
    return tube(path, radii, n, cols, twist=0.3)


def band(s0, s1, r, c, n=6):
    return tube([(s0, 0, 0), (s1, 0, 0)], [r, r], n, c)


def disc(s, p, r, h, c, n=8):
    return tube([(s, p, -h), (s, p, h)], [r, r], n, c)


def spike(pts, r0, c, n=3):
    radii = [r0 * (1 - i / (len(pts) - 1)) for i in range(len(pts))]
    return tube(T(pts), radii, n, c)


CURVE = bez((4, 8), (72, -8), (106, 58))
US = np.linspace(0, 1, 9)


# ------------------------------------------------------------------ Dagon'hai
def dagonhai():
    m = Mesh()
    black, ash = col("d_black", (34, 30, 32)), col("d_ash", (58, 52, 54))
    red, red_d = col("d_red", (176, 26, 34)), col("d_red_d", (112, 16, 24))
    iron, iron_l, iron_d = col("d_iron", (70, 70, 80)), col("d_iron_l", (104, 104, 116)), col("d_iron_d", (40, 40, 48))
    ember, ember_h = col("d_ember", (238, 120, 28)), col("d_ember_h", (255, 196, 70))
    flame = col("d_flame", (255, 140, 40), 0.3)
    wisp = col("d_wisp", (236, 236, 240), 0.7)
    m.add(haft([ash, black, black, black, black, black, black]))
    for s0 in (70, 128, 186):
        m.add(band(s0, s0 + 12, 5.0, red))
        m.add(band(s0 + 12, s0 + 15, 5.4, red_d))
    # blade: black iron with a burning inner edge
    hw = lambda u: 15 * (1 - u) ** 0.5 + 1
    hot = outline(CURVE, US, lambda u: hw(u) * 0.2, lambda u: hw(u) + 4.5, 8)
    m.add(plate(hot, -1, 1, ember, ember, ember_h))
    m.add(ridge(CURVE, 0, 1, 8, hw, 4, (iron_l, iron, iron, iron_d)))
    glow = outline(CURVE, US, lambda u: 0, lambda u: hw(u) + 13 + 5 * math.sin(u * 19), 14)
    m.add(plate(glow, 0, 0, flame, flame))
    # ritual cauldron hung on the back of the head, flames licking out of it
    m.add(tube([(18, -20, 0), (11, -20, 0), (-3, -20, 0), (-8, -20, 0)], [6, 12, 12, 10], 7, [iron_d, iron, iron_l]))
    m.add(tube([(-8, -20, 0), (-9.5, -20, 0)], [9, 9], 7, red))
    for dp, dt, hgt in ((-4, 2, 26), (4, -2, 19), (0, 3, 14)):
        m.add(spike([(-20 + dp, -9, dt), (-20 + dp * 1.6, -9 - hgt * 0.6, dt), (-20 + dp, -9 - hgt, dt * 0.5)], 3.8, ember))
    m.add(band(4, 9, 5.6, iron))
    # pointed-hat finial
    m.add(tube([(-4, 0, 0), (-10, 0, 0), (-22, -2, 0), (-38, -7, 0)], [6.5, 4.6, 2.6, 0], 5, [red, black, black]))
    # pale wisps rising off the blade
    for u, h in ((0.3, 26), (0.55, 34), (0.8, 22)):
        c, d = CURVE(u)
        m.add(spike([(c[0] + 6, c[1] - 8, 0), (c[0] + 9, c[1] - 8 - h * 0.5, 2), (c[0] + 5, c[1] - 8 - h, 0)], 1.8, wisp))
    return m


# ------------------------------------------------------------------ Dreadnoth the Jellied
def dreadnoth():
    m = Mesh()
    bone, bone_d = col("j_bone", (226, 214, 184)), col("j_bone_d", (176, 160, 128))
    jelly = col("j_jelly", (214, 22, 44), 0.52)
    jelly_d = col("j_jelly_d", (150, 10, 30), 0.62)
    spot = col("j_spot", (118, 8, 24))
    # spine haft: alternating vertebrae
    path, radii, cols = [], [], []
    s = 248
    i = 0
    while s > -6:
        path.append((s, math.sin(s * 0.05) * 1.5, 0))
        radii.append(0 if s == 248 else (4.8 if i % 2 else 2.8))
        cols.append(bone if i % 2 else bone_d)
        s -= 9
        i += 1
    m.add(tube(path, radii, 5, cols[:-1]))
    # bones suspended in the blade: a spine with ribs
    cf = bez((4, 8), (74, -10), (104, 54))
    pts = [cf(u)[0] for u in np.linspace(0, 0.97, 8)]
    m.add(tube(T([(p[0], p[1], 0) for p in pts]), [3.0, 2.8, 2.6, 2.4, 2.1, 1.8, 1.4, 0], 4, bone))
    for u in (0.15, 0.3, 0.45, 0.6, 0.75):
        c, d = cf(u)
        n = -normal(d)
        ln = 15 * (1 - u * 0.6)
        m.add(spike([(c[0], c[1], 0), tuple(c + n * ln * 0.6 + d * 2) + (2.5,), tuple(c + n * ln + d * 6) + (0,)], 1.7, bone_d))
    # the jelly itself
    us = np.linspace(0, 1, 11)
    hw = lambda u: 19 * (1 - u) ** 0.45 + 3
    wob = lambda u: 2.5 * math.sin(u * 15)
    body = outline(cf, us, lambda u: hw(u) * 0.55 + wob(u), lambda u: hw(u) + wob(u + 1), 10)
    m.add(plate(body, -6, 6, jelly, jelly, jelly_d))
    for u, off, r in ((0.12, -8, 3), (0.3, 4, 2.2), (0.42, -12, 2.6), (0.6, -3, 2), (0.72, -9, 1.8), (0.25, -16, 1.6)):
        c, d = cf(u)
        q = c - normal(d) * -off
        for t in (6.4, -6.4):
            m.add(octa((q[1], q[0], t), r, r, 0.5, (spot, spot)))
    # drips and a blob oozing down the haft
    for u, ln in ((0.35, 16), (0.55, 24), (0.8, 12)):
        c, d = cf(u)
        q = c - normal(d) * (hw(u) + 1)
        m.add(tube(T([(q[0], q[1], 0), (q[0], q[1] + ln * 0.6, 0), (q[0], q[1] + ln, 0)]), [2.6, 1.6, 2.4], 4, jelly_d))
    m.add(tube([(-8, 0, 0), (6, 0, 0), (30, 0, 0), (52, 0, 0)], [6, 9.5, 7.5, 0], 6, jelly))
    return m


# ------------------------------------------------------------------ Moia
def moia():
    m = Mesh()
    iron, iron_d = col("m_iron", (84, 82, 94)), col("m_iron_d", (52, 50, 62))
    pale, pale_d, pale_s = col("m_pale", (232, 230, 240)), col("m_pale_d", (186, 182, 204)), col("m_pale_s", (140, 134, 162))
    robe, trim = col("m_robe", (44, 38, 58)), col("m_trim", (122, 78, 176))
    soul, soul_h = col("m_soul", (160, 96, 226)), col("m_soul_h", (206, 160, 255))
    glow = col("m_glow", (170, 110, 240), 0.38)
    eye = col("m_eye", (24, 16, 36))
    m.add(haft([iron_d, iron_d, iron, iron, iron, iron_d, iron_d], radii=[0, 2.0, 2.6, 2.8, 2.9, 3.0, 3.2, 2.8], n=4, wobble=0.3))
    for s0 in (56, 150):
        m.add(band(s0, s0 + 16, 3.9, trim, n=4))
    # fence-spike finial and collar
    m.add(tube([(-4, 0, 0), (-10, 0, 0), (-16, 0, 0), (-34, 0, 0)], [3.4, 5.5, 2.4, 0], 4, [iron, iron_d, iron]))
    # slender pale blade
    cf = bez((4, 6), (76, -14), (112, 50))
    hw = lambda u: 9.5 * (1 - u) ** 0.6 + 0.8
    m.add(ridge(cf, 0, 1, 9, hw, 3, (pale, pale_d, pale_d, pale_s)))
    # hair-like spikes swept back off the spine
    for u, ln in ((0.12, 30), (0.26, 36), (0.4, 32), (0.54, 26), (0.68, 19), (0.8, 12)):
        c, d = cf(u)
        n = normal(d)
        base = c + n * hw(u) * 0.6
        tip = base + n * ln * 0.75 - d * ln * 0.75
        a, b = base - d * 5, base + d * 5
        m.add(plate([tuple(a), tuple(b), tuple(tip)], -1, 1, pale, pale_d, pale_s))
    # tattered robe strip
    cloth = [(-2, 12), (-6, 34), (-14, 62), (-9, 66), (-11, 80), (-4, 70), (-1, 86), (2, 60), (3, 30)]
    m.add(plate(cloth, 4, 5, robe, trim, trim))
    # soul lantern: a skull-light hanging from the back of the head
    m.add(tube(T([(-3, 4, 0), (-14, 6, 0), (-20, 14, 0)]), [1.1, 1.1, 1.1], 3, iron_d))
    m.add(octa((24, -20, 0), 9, 7.5, 7, (soul_h, soul)))
    for dt in (3, -3):
        m.add(octa((23, -24, dt), 2.2, 1.6, 1.6, (eye, eye)))
    m.add(octa((24, -20, 0), 15, 13, 12, (glow, glow)))
    for k, (dp, h) in enumerate(((-6, 30), (2, 40), (7, 24))):
        m.add(spike([(-20 + dp, 12, 0), (-20 + dp * 1.8, 12 - h * 0.5, 3 - k * 3), (-20 + dp, 12 - h, 0)], 2.4, glow))
    return m


# ------------------------------------------------------------------ Bork and the Smorks
def bork():
    m = Mesh()
    wood, wood_d = col("b_wood", (124, 88, 50)), col("b_wood_d", (84, 58, 32))
    olive, yellow = col("b_olive", (112, 138, 42)), col("b_yellow", (206, 184, 54))
    slate, slate_l, slate_d = col("b_slate", (98, 114, 128)), col("b_slate_l", (140, 156, 168)), col("b_slate_d", (62, 74, 88))
    orange, orange_d = col("b_orange", (224, 122, 34)), col("b_orange_d", (150, 70, 20))
    ivory, ivory_d = col("b_ivory", (232, 222, 190)), col("b_ivory_d", (180, 166, 130))
    iron, tar = col("b_iron", (58, 58, 64)), col("b_tar", (18, 16, 20))
    smoke = col("b_smoke", (200, 200, 190), 0.4)
    m.add(haft([wood_d, wood, wood, wood, wood, wood_d, wood_d], radii=[0, 4.2, 5.0, 5.2, 5.2, 5.4, 5.6, 5.0], n=6, wobble=0.6))
    for i in range(8):                       # striped war-tent wrap
        s0 = 60 + i * 11
        m.add(band(s0, s0 + 11, 6.3, olive if i % 2 else yellow))
    m.add(disc(238, 0, 15, 3, wood_d, n=8))  # wagon wheel at the butt
    m.add(disc(238, 0, 5, 4.5, iron, n=6))
    # heavy slab blade with a bevelled edge
    cf = bez((4, 12), (66, 2), (92, 56))
    us = np.linspace(0, 1, 8)
    hw = lambda u: 24 - 9 * u
    edge = outline(cf, us, lambda u: hw(u) * 0.75, lambda u: hw(u) + 5, 16)
    m.add(plate(edge, -1, 1, slate_l, slate_l, slate_l))
    slab = outline(cf, us, lambda u: hw(u) * 0.8, lambda u: hw(u), 10)
    m.add(plate(slab, -4.5, 4.5, slate, slate, slate_d))
    # riveted shield boss with a crude rune
    c, d = cf(0.34)
    m.add(disc(c[1] + 2, c[0], 15, 6.5, orange, n=8))
    m.add(disc(c[1] + 2, c[0], 17, 5.2, orange_d, n=8))
    for t in (6.9, -6.9):
        m.add(octa((c[1] - 3, c[0], t), 7, 1.6, 0.4, (orange_d, orange_d)))
        m.add(octa((c[1] + 2, c[0] + 3, t), 1.6, 5, 0.4, (orange_d, orange_d)))
        m.add(octa((c[1] + 6, c[0] - 3, t), 1.6, 4, 0.4, (orange_d, orange_d)))
    # tusks
    m.add(spike([(-4, 0, 3), (-20, -8, 5), (-36, -4, 4), (-46, 8, 3)], 5.2, [ivory_d, ivory, ivory], n=5))
    m.add(spike([(-2, 26, -3), (-14, 20, -5), (-24, 26, -4), (-30, 36, -3)], 4.0, [ivory_d, ivory, ivory], n=5))
    # cannon muzzle on top of the haft, with a puff of smoke
    m.add(tube([(2, 0, 0), (-10, 0, 0), (-22, 0, 0), (-25, 0, 0)], [7, 7, 8.5, 8.5], 7, [iron, iron, iron]))
    m.add(tube([(-25, 0, 0), (-25.6, 0, 0)], [6, 6], 7, tar))
    m.add(octa((-40, 3, 0), 11, 9, 8, (smoke, smoke)))
    m.add(octa((-54, -4, 2), 7, 6, 6, (smoke, smoke)))
    # tar splats
    for u, off in ((0.2, 12), (0.6, -6), (0.82, 4)):
        c, d = cf(u)
        q = c + normal(d) * off
        for t in (4.9, -4.9):
            m.add(octa((q[1], q[0], t), 4.5, 3.4, 0.5, (tar, tar)))
    return m


# ------------------------------------------------------------------ Ezekiel
def ezekiel():
    m = Mesh()
    stone, stone_d = col("e_stone", (196, 198, 190)), col("e_stone_d", (142, 146, 140))
    steel, steel_l, steel_d = col("e_steel", (150, 158, 176)), col("e_steel_l", (204, 210, 224)), col("e_steel_d", (104, 112, 132))
    cyan, cyan_h = col("e_cyan", (64, 226, 240)), col("e_cyan_h", (200, 250, 255))
    glow = col("e_glow", (90, 230, 245), 0.22)
    gold = col("e_gold", (196, 160, 60))
    grips = [col("e_g_red", (176, 34, 40)), col("e_g_white", (228, 226, 220)), col("e_g_green", (40, 140, 70)),
             col("e_g_blue", (48, 96, 190)), col("e_g_purple", (120, 70, 170))]
    m.add(haft([stone_d, stone, stone, stone, stone, stone_d, stone_d], n=6, wobble=0.2))
    m.add(band(18, 26, 5.6, gold))
    m.add(band(-8, -2, 5.6, gold))
    # the heart of the storm at the joint
    m.add(octa((8, 2, 0), 9, 7, 7.5, (cyan_h, cyan)))
    m.add(octa((8, 2, 0), 16, 13, 13, (glow, glow)))
    # a fan of claimed swords forming the blade
    cf = bez((6, 8), (62, -6), (92, 44))
    tips = []
    for i, (u, ln, wd, lean) in enumerate(((0.0, 74, 6.5, -0.42), (0.2, 70, 6.0, -0.2), (0.42, 62, 5.5, 0.05), (0.64, 52, 5.0, 0.3), (0.86, 40, 4.4, 0.55))):
        c, d = cf(u)
        n = normal(d)
        ang = math.atan2(d[1], d[0]) + lean
        dd = np.array([math.cos(ang), math.sin(ang)])
        base = c - dd * 10
        sword = bez(tuple(base + dd * 9), tuple(base + dd * (9 + ln / 2)), tuple(base + dd * (9 + ln)))
        t_off = (i % 2) * 3 - 1.5
        blade = ridge(sword, 0, 1, 3, lambda v: wd * (1 - 0.25 * v), 2.4, (steel_l, steel, steel, steel_d))
        blade.v = [(a, b, c_ + t_off) for a, b, c_ in blade.v]
        m.add(blade)
        nn = np.array([-dd[1], dd[0]])
        g0, g1 = base + dd * 9 - nn * (wd + 5), base + dd * 9 + nn * (wd + 5)
        m.add(tube(T([tuple(g0) + (t_off,), tuple(g1) + (t_off,)]), [1.9, 1.9], 4, gold))
        m.add(tube(T([tuple(base + dd * 8) + (t_off,), tuple(base - dd * 4) + (t_off,)]), [2.0, 1.8], 4, grips[i]))
        tips.append(base + dd * (9 + ln))
    # lightning arcing between the sword tips
    for a, b in zip(tips[:-1], tips[1:]):
        mid = (a + b) / 2
        perp = np.array([-(b - a)[1], (b - a)[0]]) / (np.linalg.norm(b - a) + 1e-6)
        zig = [tuple(a) + (0,), tuple(a * 0.65 + b * 0.35 + perp * 7) + (3,), tuple(mid - perp * 6) + (-3,),
               tuple(a * 0.3 + b * 0.7 + perp * 5) + (2,), tuple(b) + (0,)]
        m.add(tube(T(zig), [1.3] * 5, 3, cyan))
    halo = outline(cf, np.linspace(0, 1, 7), lambda u: 30 - 8 * u, lambda u: 12, 22)
    m.add(plate(halo, 0, 0, glow, glow))
    return m


DESIGNS = [("Dagon'hai", dagonhai), ("Dreadnoth the Jellied", dreadnoth), ("Moia", moia),
           ("Bork and the Smorks", bork), ("Ezekiel", ezekiel)]

if __name__ == "__main__":
    out = sys.argv[1]
    size = (560, 520)
    R = rot(yaw=math.radians(22), roll=math.radians(-10))
    font = ImageFont.load_default(size=22)
    panels = []
    for label, fn in DESIGNS:
        mesh = fn()
        print(label, "faces", len(mesh.f), "verts", len(mesh.v))
        im = render(mesh, PAL, size=size, R=R, scale=2.35, center=(40, 34))
        ImageDraw.Draw(im).text((14, 12), label, fill=(255, 235, 60), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
        panels.append(im)
    oc_mesh = export_plugin.main_mesh(0.0)
    im = render(oc_mesh, PAL, size=size, R=R, scale=2.35, center=(40, 34))
    ImageDraw.Draw(im).text((14, 12), "Ocellus (built)", fill=(255, 235, 60), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
    panels.append(im)
    sheet = Image.new("RGB", (size[0] * 3, size[1] * 2))
    for i, im in enumerate(panels):
        sheet.paste(im, (size[0] * (i % 3), size[1] * (i // 3)))
    sheet.save(f"{out}/fractured_archive_concepts.png")
