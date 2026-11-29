"""Design refresh (0.10): The Dagon'hai as the Book of Life and Death, a darker Dreadnoth with
his own skull, a sharper Moia, Ocellus tinted to match Orion's Blade, and OSRS-style icons
with the blade to the left.

    python3 refresh.py <preview dir> [gif]
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from meshlib import Mesh, tube, octa, plate, render, rot
from skins import (Pal, Skin, T, bez, outward, spike, haft_tube, decal, diamond, blade3, wave, frac, ELEMENTS, TAU,
                   BORK, EZEKIEL, DAGONHAI, DREADNOTH, MOIA)
import build_skins as B

ELEMENT_LIT = [lit for lit, _ in ELEMENTS]


def scaled(mesh, k, about):
    """Scale a mesh's vertices by k about a point (s, p, t)."""
    a = np.array(about, float)
    mesh.v = [tuple(a + (np.array(v) - a) * k) for v in mesh.v]
    return mesh


def box(levels, col, both=False):
    """A four-sided block along s. levels: [(s, p_centre, half_p, half_t)]. Faces point outward."""
    m = Mesh()
    rings = [[m.vert(s, p + hp * a, ht * b) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))] for s, p, hp, ht in levels]
    for i in range(len(rings) - 1):
        for k in range(4):
            k1 = (k + 1) % 4
            m.quad(rings[i][k], rings[i][k1], rings[i + 1][k1], rings[i + 1][k], col)
    m.quad(*rings[0][::-1], col)
    m.quad(*rings[-1], col)
    return m.orient_outward()


# ------------------------------------------------------------------ The Dagon'hai
# The Book of Life and Death, sealed in crystal on its nest of roots, at the head of an elder's
# staff: robe-grey cloth, red wedges, the gold diamond belt and its tassels. The four elements
# the monks channel circle the seal.
DG = Pal()
DG_CURVE = bez((8, 8), (80, -10), (110, 56))
DG_WO = lambda u: 6.0 * (1 - u) + 1.6
DG_WI = lambda u: 13.0 * (1 - u) ** 0.7 + 1.2
DG_TH = lambda u: 4.8 * (1 - u) + 1.3


def dagonhai(phi, end=248):
    robe_d, robe, robe_l = DG("robe_d", (60, 56, 60)), DG("robe", (92, 88, 92)), DG("robe_l", (150, 146, 150))
    red, red_d = DG("red", (150, 26, 24)), DG("red_d", (104, 18, 20))
    gold, gold_l = DG("gold", (214, 150, 30)), DG("gold_l", (248, 206, 60))
    root, root_d = DG("root", (86, 76, 44)), DG("root_d", (58, 50, 30))
    cover, cover_d, pages, sigil = DG("cover", (64, 150, 100)), DG("cover_d", (40, 104, 70)), DG("pages", (196, 222, 190)), DG("sigil", (170, 248, 190))
    crystal, crystal_l = DG("crystal", (96, 204, 140), 0.3), DG("crystal_l", (150, 232, 180), 0.3)
    wedge, stud = DG("wedge", (150, 26, 24)), DG("stud", (248, 206, 60))
    el = [DG(f"el{i}", c) for i, c in enumerate(ELEMENT_LIT)]
    m = Mesh()
    # the elder's staff: robe-grey, red cloth, the diamond belt as a faceted gold ring
    segs = [(-10, 2, 5.6, 5.6, root_d), (2, 20, 5.8, 5.8, robe_d), (20, 24, 5.0, 5.0, robe),
            (24, 28, 5.0, 7.6, gold_l), (28, 32, 7.6, 5.0, gold), (32, 74, 4.6, 4.6, robe),
            (74, 90, 5.4, 5.4, red), (90, 152, 4.6, 4.6, robe), (152, 166, 5.4, 5.4, red_d),
            (166, end - 12, 4.6, 4.6, robe), (end - 12, end - 6, 5.6, 5.6, gold), (end - 6, end + 10, 5.6, 0, gold)]
    m.add(haft_tube(segs, 6))
    # the belt's tassels
    for side in (1, -1):
        sway = 1.6 * wave(phi, 1, 0.25 * side)
        m.add(tube([(31, 0, side * 6), (40, sway * 0.5, side * 7.5), (48, sway, side * 8)], [0.9, 0.9, 0.9], 3, red))
        m.add(octa((52, sway, side * 8), 4.2, 2.2, 2.2, (gold_l, gold)))
    # the nest of roots
    cs = -26.0
    body, m = m, Mesh()
    m.add(tube([(cs + 17, 0, 0), (cs + 12, 0, 0), (cs + 7, 0, 0)], [5.5, 11.5, 8.5], 6, [root_d, root]))
    for side in (1, -1):
        m.add(tube([(cs + 12, -9 * side, 4 * side), (cs + 1, -13 * side, 7 * side), (cs - 9, -5 * side, 8 * side),
                    (cs - 5, 7 * side, 7 * side)], [2.8, 2.4, 2.0, 1.2], 4, root))
        m.add(tube([(cs + 10, 8 * side, -5 * side), (cs + 4, 12 * side, -8 * side), (cs - 2, 9 * side, -8 * side)],
                   [2.4, 2.0, 1.2], 4, root_d))
    # the book, a sigil on its cover
    tilt = math.radians(-18)
    def bk(x, y):
        return (x * math.cos(tilt) - y * math.sin(tilt), cs - 1 + x * math.sin(tilt) + y * math.cos(tilt))
    m.add(plate([bk(-7, -9), bk(7, -9), bk(7, 9), bk(-7, 9)], -3.4, 3.4, cover, cover_d, pages))
    for t0, t1 in ((3.4, 4.0), (-4.0, -3.4)):
        m.add(plate([bk(0, -5), bk(3.4, 0), bk(0, 5), bk(-3.4, 0)], t0, t1, sigil, sigil, sigil))
    # the crystal seal: a bowl with a jagged crown, breathing
    k = 1 + 0.035 * wave(phi, 1, 0)
    m.add(tube([(cs + 16, 0, 0), (cs + 9, 0, 0), (cs - 3, 0, 0), (cs - 9, 0, 0)],
               [6.0 * k, 15.0 * k, 18.0 * k, 17.0 * k], 8, [crystal, crystal_l, crystal], cap_end=False))
    crown = Mesh()
    ring = [(cs - 9, 17.0 * k * math.cos(TAU * j / 8), -17.0 * k * math.sin(TAU * j / 8)) for j in range(8)]
    for j in range(8):
        a = TAU * (j + 0.5) / 8
        h = 13 if j % 2 == 0 else 7
        peak = (cs - 9 - h, 15.5 * k * math.cos(a), -15.5 * k * math.sin(a))
        v = [crown.vert(*ring[j]), crown.vert(*ring[(j + 1) % 8]), crown.vert(*peak)]
        n = np.cross(np.array(ring[(j + 1) % 8]) - ring[j], np.array(peak) - ring[j])
        out = np.array([0, math.cos(a), -math.sin(a)])
        crown.tri(v[0], v[1], v[2], crystal_l if j % 2 == 0 else crystal) if np.dot(n, out) > 0 else \
            crown.tri(v[0], v[2], v[1], crystal_l if j % 2 == 0 else crystal)
    m.add(crown)
    body.add(scaled(m, 1.5, (-9, 0, 0)))
    m = body
    cs = -34.0
    # the four elements circling the seal
    for j in range(4):
        a = TAU * (phi + j / 4.0)
        m.add(octa((cs - 2 + 6 * math.sin(a * 2), 34 * math.cos(a), 34 * math.sin(a)), 4.0, 4.0, 4.0, (el[j], el[j])))
    # the blade: robe-grey iron with the hat's red wedges and the belt's gold studs
    m.add(blade3(DG_CURVE, 0, 1, 10, DG_WO, DG_WI, DG_TH, (robe_d, robe, robe_l)))
    for side in (1, -1):
        for u in (0.16, 0.36, 0.56, 0.74):
            wo, wi = DG_WO(u), DG_WI(u)
            ref = [(0, -wi * 0.5), (0, wo * 0.85)]
            m.add(decal(DG_CURVE, u, [(-5.5 + 2 * u, wo * 0.85), (5.5 - 2 * u, wo * 0.85), (0, -wi * 0.5)],
                        DG_WO, DG_WI, DG_TH, wedge, side, ref=ref))
        for u in (0.26, 0.46, 0.65):
            wi = DG_WI(u)
            ref = [(0, -wi * 0.3), (0, 0)]
            m.add(decal(DG_CURVE, u, [(x, y - wi * 0.12) for x, y in diamond(2.3 - u)], DG_WO, DG_WI, DG_TH, stud, side, ref=ref))
    return m


DAGONHAI2 = Skin("dagonhai", "The Dagon'hai", dagonhai, DG, DG_CURVE, DG_WO, DG_WI,
                 motes=(ELEMENT_LIT, 0.8), rip=DAGONHAI.rip, trail=DAGONHAI.trail,
                 plain=("sigil", "stud") + tuple(f"el{i}" for i in range(4)),
                 icon_keep=("crystal", "crystal_l"),
                 decals={"wedge": 1, "stud": 1, "crystal": 3, "crystal_l": 3})


# ------------------------------------------------------------------ Dreadnoth the Jellied
# His own bones, dark blood-red, set in pale red jelly. The horned skull clamps the blade in its
# jaws inside a pinched block of jelly; ribs claw out of the blade's back.
JL = Pal()
JL_CURVE = bez((4, 10), (78, -10), (110, 56))
JL_WO = lambda u: 3.6 * (1 - u) + 1.0
JL_WI = lambda u: 9.0 * (1 - u) ** 0.7 + 0.9
JL_TH = lambda u: 3.4 * (1 - u) + 1.0


def dreadnoth(phi, end=248):
    bone_d, bone, bone_l = JL("bone_d", (62, 12, 16)), JL("bone", (104, 20, 22)), JL("bone_l", (144, 34, 30))
    eye, pit = JL("eye", (255, 76, 30)), JL("pit", (40, 6, 10))
    jelly, jelly_e = JL("jelly", (204, 112, 112), 0.42), JL("jelly_e", (230, 164, 160), 0.42)
    block = JL("block", (214, 136, 132), 0.36)
    drip = JL("drip", (200, 92, 96))
    m = Mesh()
    # spine haft: vertebrae as radius steps on one surface, ending in a claw
    segs, s0, i = [], -12.0, 0
    while s0 < end - 6:
        s1 = min(s0 + (10 if i % 2 == 0 else 5), end - 6)
        r = 5.6 if i % 2 == 0 else 3.2
        segs.append((s0, s1, r, r, bone if i % 2 == 0 else bone_d))
        s0, i = s1, i + 1
    segs.append((end - 6, end + 12, 5.0, 0, bone_l))
    m.add(haft_tube(segs, 6))
    # bone blade, ribs clawing out of its back
    m.add(blade3(JL_CURVE, 0, 1, 9, JL_WO, JL_WI, JL_TH, (bone_d, bone, bone_l)))
    for u in (0.34, 0.52, 0.7, 0.86):
        c, d = JL_CURVE(u)
        n = outward(d)
        L = 24 * (1 - 0.5 * u)
        base = c + n * JL_WO(u)
        m.add(spike([tuple(base) + (0,), tuple(base + n * L * 0.65 - d * L * 0.1) + (0,),
                     tuple(base + n * L * 0.95 + d * L * 0.45) + (0,), tuple(base + n * L * 0.8 + d * L * 0.95) + (0,)], 4.6, bone, sides=5))
    # the skull: heavy cranium, long snout over the blade, the jaw under it
    m.add(tube([(-13, -15, 0), (-14, -9, 0), (-15, 0, 0), (-12, 10, 0), (-10, 20, 0), (-8, 28, 0), (-6, 32, 0)],
               [0, 8.6, 9.6, 6.6, 5.2, 4.0, 0], 6, [bone, bone_l, bone, bone, bone_d, bone_d]))
    m.add(tube([(20, 0, 0), (25, 9, 0), (27, 20, 0), (25, 29, 0)], [4.2, 3.6, 2.8, 0], 5, [bone_d, bone, bone_d]))
    for side in (1, -1):
        m.add(octa((-16, 4, side * 6.9), 3.6, 4.6, 1.2, (pit, pit)))
        m.add(octa((-16, 4.5, side * 7.6), 1.8, 2.6, 0.8, (eye, eye)))
        # horns: a great pair swept up and back, a lesser pair out to the side
        m.add(spike([(-3, -21, side * 4), (-14, -31, side * 9), (-13, -44, side * 11), (-6, -52, side * 10)], 4.0, bone_l, sides=5))
        m.add(spike([(-10, -17, side * 6), (-21, -20, side * 12), (-27, -30, side * 13)], 3.0, bone, sides=4))
        for j in range(4):                              # fangs, upper and lower
            p = 12 + j * 4.6
            m.add(spike([(p, -6.5 + j * 0.5, side * 3.4), (p + 0.6, -0.5 + j * 0.4, side * 3.2)], 1.5, bone_l, sides=3))
            m.add(spike([(p, 23.5 + j * 0.3, side * 3.4), (p + 0.4, 18.5, side * 3.2)], 1.3, bone_l, sides=3))
    m.add(spike([(2, -23, 0), (-2, -33, 0), (3, -41, 0)], 3.0, bone, sides=4))      # crest horn
    # the jelly hull, rippling along the blade
    ripple = lambda u: 1.8 * wave(phi, 1, -2.0 * u)
    m.add(blade3(JL_CURVE, 0.16, 1.1, 9,
                 lambda u: 11 * max(0.0, 1 - u) ** 0.6 + 3 + ripple(u),
                 lambda u: 17 * max(0.0, 1 - u) ** 0.6 + 3 + ripple(u + 0.25),
                 lambda u: 6.0 * max(0.0, 1 - u) + 2.6 + 0.4 * ripple(u),
                 (jelly, jelly, jelly_e)))
    # the block of jelly round the skull: pinched at the waist, wobbling
    w = 1.5 * wave(phi, 1, 0)
    m.add(box([(-26, 6, 26 - w, 14 - w * 0.4), (4, 6, 21 + w, 11.5 + w * 0.4), (34, 6, 26 - w, 14 - w * 0.4)], block))
    # drips forming on the lower edge
    for k, u in enumerate((0.36, 0.58, 0.8)):
        c, d = JL_CURVE(u)
        base = c - outward(d) * (17 * (1 - u) ** 0.6 + 2)
        life = frac(2 * phi + k * 0.37)
        L = 3 + 16 * life
        m.add(tube(T([(base[0], base[1], 0), (base[0], base[1] + L * 0.55, 0), (base[0], base[1] + L, 0)]),
                   [3.0, 1.5, 2.8], 5, drip))
    return m


DREADNOTH2 = Skin("dreadnoth", "Dreadnoth the Jellied", dreadnoth, JL, JL_CURVE, JL_WO, JL_WI,
                  motes=DREADNOTH.motes, rip=((226, 150, 150), (120, 24, 26), (62, 12, 16)),
                  trail=[(236, 150, 150), (120, 16, 22)],
                  plain=("eye", "pit", "drip"), icon_keep=("jelly", "jelly_e"),
                  decals={"jelly": 3, "jelly_e": 3, "block": 4})


# ------------------------------------------------------------------ Moia
# Dressed as she is: charcoal robes trimmed in pale gold, violet bands, her white hair streaming
# back along the blade, and the violet diamond from her brow set in gold at the joint. Souls circle.
MO = Pal()
MO_CURVE = bez((4, 10), (80, -12), (112, 54))
MO_WO = lambda u: 6.0 * (1 - u) + 1.4
MO_WI = lambda u: 11.5 * (1 - u) ** 0.7 + 1.0
MO_TH = lambda u: 4.4 * (1 - u) + 1.2


def moia(phi, end=248):
    coal_d, coal, coal_l = MO("coal_d", (36, 34, 42)), MO("coal", (58, 56, 66)), MO("coal_l", (92, 90, 104))
    gold, gold_d = MO("gold", (204, 184, 116)), MO("gold_d", (150, 130, 74))
    purple, purple_d = MO("purple", (112, 62, 152)), MO("purple_d", (74, 40, 108))
    edge = MO("edge", (206, 214, 228))
    hair, hair_s = MO("hair", (240, 236, 248)), MO("hair_s", (190, 182, 212))
    gem, gem_d = MO("gem", (190, 110, 255)), MO("gem_d", (112, 50, 176))
    soul, soul_d = MO("soul", (170, 106, 232)), MO("soul_d", (98, 52, 156))
    trim, trim2 = MO("trim", (204, 184, 116)), MO("trim2", (112, 62, 152))
    glow = MO("glow", (176, 112, 244), 0.28)
    m = Mesh()
    # charcoal haft: a gold spire, a gold collar, violet bands clasped in gold, a gold point for a foot
    segs = [(-34, -12, 0, 3.2, gold), (-12, -8, 3.2, 6.6, gold_d), (-8, -4, 6.6, 5.4, gold), (-4, 20, 5.4, 5.4, coal_d),
            (20, 24, 6.4, 6.4, gold), (24, 56, 4.0, 4.0, coal)]
    s0 = 56
    for w in (56, 150):
        if w + 22 >= end - 8:
            break
        segs += [(s0, w, 4.0, 4.0, coal)] if w > s0 else []
        segs += [(w, w + 3, 5.4, 5.4, gold_d), (w + 3, w + 17, 5.0, 5.0, purple), (w + 17, w + 20, 5.4, 5.4, gold_d)]
        s0 = w + 20
    segs += [(s0, end - 14, 4.0, 4.0, coal), (end - 14, end - 10, 5.6, 5.6, gold_d), (end - 10, end + 12, 4.8, 0, gold)]
    m.add(haft_tube(segs, 6))
    # the robe's long gold points, hanging from the collar down the haft
    for side in (1, -1):
        m.add(spike([(0, 24, side * 4.8), (0, 38, side * 5.6), (0, 54, side * 4.6)], 2.6, gold, sides=4))
    # torn violet ribbons trailing from the upper band
    for side, ln in ((1, 30), (-1, 22)):
        sw = 3 * wave(phi, 1, 0.3 * side)
        m.add(plate([(-4.6, 70), (-8 - sw * 0.4, 70 + ln * 0.5), (-6 - sw, 70 + ln), (-3 - sw, 70 + ln * 0.8), (-4.2, 74 + ln * 0.4)],
                    side * 2.2 - 0.4, side * 2.2 + 0.4, purple, purple_d, purple_d))
    # the blade: charcoal with a pale edge, a gold line and a violet line down each face
    m.add(blade3(MO_CURVE, 0, 1, 10, MO_WO, MO_WI, MO_TH, (coal_d, coal, edge)))
    for side in (1, -1):
        for col, hi, lo in ((trim, 2.6, 1.2), (trim2, 0.2, -1.0)):
            for u0, u1 in ((0.08, 0.3), (0.3, 0.52), (0.52, 0.74), (0.74, 0.9)):
                pts = []
                for u, o in ((u0, hi), (u1, hi), (u1, lo), (u0, lo)):
                    c, d = MO_CURVE(u)
                    pts.append(c + outward(d) * o * (1 - u * 0.75))
                c, d = MO_CURVE((u0 + u1) / 2)
                n = outward(d)
                m.add(decal(MO_CURVE, (u0 + u1) / 2, [(float(np.dot(q - c, d)), float(np.dot(q - c, n))) for q in pts],
                            MO_WO, MO_WI, MO_TH, col, side))
    # her hair: white locks streaming back along the blade, drifting
    for i, u in enumerate((0.05, 0.18, 0.31, 0.44, 0.57, 0.7)):
        c, d = MO_CURVE(u)
        n = outward(d)
        L = 40 * (1 - 0.55 * u)
        lift = 0.12 * wave(phi, 1, i * 0.17)
        base = c + n * MO_WO(u) * 0.5
        mid = base + n * L * (0.42 + lift) - d * L * 0.35
        tip = base + n * L * (0.5 + 2 * lift) - d * L * 1.0
        m.add(spike([tuple(base - n * 2) + (0,), tuple(mid) + (0,), tuple(tip) + (0,)], 6.4 * (1 - 0.35 * u), [hair, hair_s], sides=4))
    # the violet diamond from her brow, set in gold at the joint
    gp, gs = -15.0, -4.0
    m.add(plate([(gp, gs - 15), (gp + 10, gs), (gp, gs + 15), (gp - 10, gs)], -2.2, 2.2, gold, gold, gold_d))
    m.add(octa((gs, gp, 0), 10.5, 6.6, 5.6, (gem, gem_d)))
    m.add(tube([(gs, gp + 9, 0), (gs + 2, -4, 0)], [2.6, 2.6], 4, gold_d))
    pulse = 1 + 0.16 * wave(phi, 1, 0)
    m.add(octa((gs, gp, 0), 15 * pulse, 11 * pulse, 10 * pulse, (glow, glow)))
    # souls circling the blade, tails streaming
    for k, u in enumerate((0.25, 0.55, 0.85)):
        c, d = MO_CURVE(u)
        n = outward(d)
        a = TAU * (phi + k / 3.0)
        q = c - n * (MO_WI(u) + 12 + 3 * math.sin(a)) + d * 4 * math.cos(a)
        t = 8 * math.cos(a)
        r = 5.2 - 0.7 * k
        m.add(octa((q[1], q[0], t), r, r, r, (soul, soul_d)))
        t1, t2 = q - d * 7 + n * 1.5, q - d * 15 + n * (4 + 2 * math.sin(a))
        m.add(spike([(q[0], q[1], t), (t1[0], t1[1], t * 0.9), (t2[0], t2[1], t * 0.7)], r * 0.75, soul_d, sides=3))
    return m


MOIA2 = Skin("moia", "Moia", moia, MO, MO_CURVE, MO_WO, MO_WI,
             motes=MOIA.motes, rip=MOIA.rip, trail=[(240, 236, 248), (204, 184, 116), (110, 60, 170)],
             plain=("gem", "gem_d", "soul", "soul_d"), decals={"trim": 1, "trim2": 1})


# ------------------------------------------------------------------ Bork and the Smorks
# The war machine as a scythe: its cannon for a head, plank-wood haft in studded iron bands,
# a great banded tusk, and Bork's spiked orange shield
# (left plain) riveted to a crude iron blade.
BK = Pal()
BK_CURVE = bez((6, 12), (72, -4), (104, 52))
BK_WO = lambda u: 7.0 * (1 - u) + 2.4
BK_WI = lambda u: 18.0 * (1 - u) ** 0.55 + 2.2
BK_TH = lambda u: 5.6 * (1 - u) + 1.7
from skins import puffs


def bork(phi, end=248):
    iron_d, iron, iron_l = BK("iron_d", (84, 80, 88)), BK("iron", (126, 122, 130)), BK("iron_l", (178, 174, 180))
    wood, wood_d = BK("wood", (170, 112, 50)), BK("wood_d", (124, 78, 36))
    ivory, ivory_d = BK("ivory", (228, 214, 172)), BK("ivory_d", (184, 168, 126))
    shield, shield_d, stud = BK("shield", (218, 108, 30)), BK("shield_d", (160, 70, 24)), BK("stud", (150, 146, 152))
    bore, rope, ember = BK("bore", (18, 16, 18)), BK("rope", (150, 124, 84)), BK("ember", (255, 156, 40))
    smoke = BK("smoke", (186, 184, 176), 0.5)
    m = Mesh()
    segs = [(-34, -27, 10.6, 10.6, iron_d),            # muzzle lip
            (-27, -7, 8.0, 8.4, iron),                 # chase
            (-7, 3, 9.8, 9.8, iron_d),                 # studded band
            (3, 30, 8.6, 9.0, iron),
            (30, 36, 10.2, 10.2, iron_d),              # reinforce ring
            (36, 56, 9.2, 9.8, iron),                  # breech
            (56, 62, 6.2, 6.2, iron_d),
            (62, 104, 5.4, 5.4, wood), (104, 110, 6.6, 6.6, iron_d),
            (110, 158, 5.4, 5.4, wood_d), (158, 164, 6.6, 6.6, iron_d),
            (164, end - 12, 5.4, 5.4, wood),
            (end - 12, end - 6, 6.6, 6.6, iron_d), (end - 6, end + 12, 6.2, 0, iron_l)]
    m.add(haft_tube(segs, 8))
    m.add(tube([(-34.1, 0, 0), (-34.6, 0, 0)], [6.8, 6.8], 8, bore))
    # studs on the bands, like the machine's spiked hoop
    for s0, r in ((-2, 9.4), (33, 9.8)):
        for j in range(4):
            a = TAU * (j + 0.5) / 4
            m.add(tube([(s0, r * math.cos(a), r * math.sin(a)), (s0, (r + 5) * math.cos(a), (r + 5) * math.sin(a))], [2.4, 0], 4, iron_l))
    # crude iron blade with a toothed spine
    m.add(blade3(BK_CURVE, 0, 1, 9, BK_WO, BK_WI, BK_TH, (iron_d, iron, iron_l)))
    for u in (0.3, 0.44, 0.58, 0.72):
        c, d = BK_CURVE(u)
        n = outward(d)
        base = c + n * (BK_WO(u) - 0.5)
        tip = c + n * (BK_WO(u) + 7 - 3 * u) - d * 4
        m.add(spike([(base[0], base[1], 0), (tip[0], tip[1], 0)], BK_TH(u) * 0.95, iron_d, sides=4))
    # Bork's shield riveted to each face: orange, dark-rimmed, studded
    u = 0.17
    for side in (1, -1):
        rim = [(9.6 * math.cos(TAU * j / 10), -2.2 + 9.6 * math.sin(TAU * j / 10)) for j in range(10)]
        m.add(decal(BK_CURVE, u, rim, BK_WO, BK_WI, BK_TH, shield_d, side))
        m.add(decal(BK_CURVE, u, [(x * 0.8, -2.2 + (y + 2.2) * 0.8) for x, y in rim], BK_WO, BK_WI, BK_TH, shield, side, lift=0.7, ref=rim))
        for j in range(5):
            a = TAU * j / 5 + 0.3
            m.add(decal(BK_CURVE, u, [(5.6 * math.cos(a) + x, -2.2 + 5.6 * math.sin(a) + y) for x, y in diamond(1.4)],
                        BK_WO, BK_WI, BK_TH, stud, side, lift=1.05, ref=rim))
        m.add(decal(BK_CURVE, u, [(x, -2.2 + y) for x, y in diamond(2.2)], BK_WO, BK_WI, BK_TH, stud, side, lift=1.05, ref=rim))
    # the great tusk beside the muzzle, in an iron band
    m.add(tube(T([(-8, 8, 0), (-17, 0, 0), (-21, -8, 0), (-23, -22, 0), (-17, -40, 0)]), [6.0, 5.8, 5.2, 4.0, 0], 5,
               [ivory_d, iron_d, ivory, ivory]))
    # slow match from the touch-hole, its ember glowing
    m.add(tube(T([(9.6, 50, 0), (13, 54, 0), (13.5, 60, 0), (11.5, 64, 0)]), [1.3, 1.3, 1.3, 1.3], 4, rope))
    e = 1.8 + 0.6 * wave(phi, 6, 0)
    m.add(octa((64.5, 11.5, 0), e, e, e, (ember, ember)))
    puffs(m, smoke, (0, -35), 3, phi, 34, 6, 9)
    return m


BORK2 = Skin("bork", "Bork and the Smorks", bork, BK, BK_CURVE, BK_WO, BK_WI,
             motes=([(178, 176, 168), (255, 156, 40)], 0.55),
             rip=((186, 184, 176), (255, 156, 40), (60, 58, 56)),
             trail=[(255, 200, 80), (120, 110, 100)],
             plain=("ember", "bore", "stud"),
             decals={"shield_d": 1, "shield": 2, "stud": 3})


# ------------------------------------------------------------------ Ocellus
# Same model; the roots take the grey-mauve of the branches that hold Orion's Blade, the rim
# its hot violet.
OC_PAL = dict(B.OCELLUS.pal)
OC_PAL.update({"root_dead": ((54, 46, 56), 1.0), "root_dark": ((80, 70, 82), 1.0), "root": ((108, 96, 108), 1.0),
               "root_olive": ((126, 114, 122), 1.0), "rim": ((146, 44, 236), 1.0), "rim_hi": ((190, 104, 255), 1.0),
               "gold_hi": ((226, 186, 64), 1.0), "gold": ((190, 148, 40), 1.0)})
OCELLUS2 = Skin("ocellus", "Ocellus", B.OCELLUS.build, OC_PAL, B.OCELLUS.curve, B.OCELLUS.w_out, B.OCELLUS.w_in,
                motes=B.OCELLUS.motes, rip=B.OCELLUS.rip, trail=B.OCELLUS.trail)
OCELLUS2.raw = True

ALL = [OCELLUS2, DAGONHAI2, DREADNOTH2, MOIA2, BORK2, EZEKIEL]


# ------------------------------------------------------------------ icons
ICON_R = rot(yaw=math.radians(180 - 14), roll=math.radians(24))


def make_icon(skin):
    """36x32, hard-edged, the blade to the left and the haft running down to the right, as the
    game draws its scythes. Colours are posterised a little, the way item sprites band."""
    mesh, pal = B.styled(skin, 0.5, end=112)
    pal = dict(pal)
    keep = Mesh()
    keep.v = mesh.v
    keep.f = [f for f in mesh.f if pal[f[3]][1] >= 0.6 or f[3].split("~")[0] in skin.icon_keep or f[3] == "aura"]
    for name in list(pal):
        if name.split("~")[0] in skin.icon_keep or name == "aura":
            pal[name] = (pal[name][0], 0.75)
    W, H = 36, 32
    P = np.array(keep.v) @ ICON_R.T
    used = sorted({i for f in keep.f for i in f[:3]})
    xs, ys = P[used, 1], P[used, 0]
    scale = min((W - 3) / (xs.max() - xs.min()), (H - 3) / (ys.max() - ys.min()))
    center = ((xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2)
    rgba = render(keep, pal, size=(W, H), R=ICON_R, scale=scale, center=center, ss=12, rgba=True)
    body = np.zeros((H, W, 4), np.uint8)
    solid = rgba[:, :, 3] >= 0.22
    rgb = np.clip(rgba[:, :, :3] * 1.15, 0, 1)
    rgb = np.round(rgb * 15) / 15                       # banding
    body[solid, :3] = (rgb[solid] * 255).astype(np.uint8)
    dark = solid & (body[:, :, :3].astype(int).sum(axis=2) < 6)
    body[dark, :3] = (6, 4, 10)
    body[solid, 3] = 255
    return Image.fromarray(body)


def icon_strip(path, zoom=6):
    cells = []
    for skin in ALL:
        im = make_icon(skin)
        im.save(f"/tmp/rd/icon_{skin.id}.png")
        cells.append(B.outlined(f"/tmp/rd/icon_{skin.id}.png"))
    strip = Image.new("RGB", (40 * len(cells), 36), (62, 53, 41))
    for i, c in enumerate(cells):
        strip.paste(c.convert("RGB"), (40 * i + 2, 2))
    strip.resize((strip.width * zoom, strip.height * zoom), Image.NEAREST).save(path)


if __name__ == "__main__":
    out = sys.argv[1]
    size = (560, 560)
    font = ImageFont.load_default(size=22)
    view = dict(B.VIEW)
    view["center"] = (40, 22)
    sheet = Image.new("RGB", (size[0] * 3, size[1] * 2))
    for i, skin in enumerate(ALL):
        mesh, pal = B.styled(skin, 0.15)
        im = render(mesh, pal, size=size, **view)
        ImageDraw.Draw(im).text((14, 12), skin.name, fill=(255, 235, 60), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
        sheet.paste(im, (size[0] * (i % 3), size[1] * (i // 3)))
    sheet.save(f"{out}/refresh_skins.png")
    mesh, pal = B.styled(MOIA2, 0.15)
    big = render(mesh, pal, size=(760, 720), R=view["R"], scale=3.4, center=(44, 18))
    ic = B.outlined("/tmp/rd/icon_moia.png") if False else None
    big.save(f"{out}/moia_v3.png")
    icon_strip(f"{out}/refresh_icons.png")
    if len(sys.argv) > 2:
        gsize = (400, 400)
        gfont = ImageFont.load_default(size=18)
        gview = dict(view)
        gview["scale"] = view["scale"] * 400 / 560
        frames = []
        for fi in range(24):
            row = Image.new("RGB", (gsize[0] * 3, gsize[1] * 2))
            for i, skin in enumerate(ALL):
                mesh, pal = B.styled(skin, fi / 24)
                im = render(mesh, pal, size=gsize, **gview)
                ImageDraw.Draw(im).text((10, 8), skin.name, fill=(255, 235, 60), font=gfont, stroke_width=2, stroke_fill=(0, 0, 0))
                row.paste(im, (gsize[0] * (i % 3), gsize[1] * (i // 3)))
            frames.append(row)
        frames[0].save(f"{out}/refresh_idle.gif", save_all=True, append_images=frames[1:], duration=90, loop=0)
