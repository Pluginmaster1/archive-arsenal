"""Bork and Ezekiel redesign concepts (two options each), for review before building.

    python3 redesign.py <preview dir> [gif]
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from meshlib import Mesh, tube, octa, plate, render
from skins import (Pal, Skin, T, bez, outward, spike, blob, haft_tube, decal, diamond, blade3, wave, frac,
                   stylize, BORK, EZEKIEL)
import build_skins as B


def puffs(m, col, origin, n, phi, rise, drift, size, rate=1.0):
    """Smoke puffs leaving a point, swelling as they rise, then thinning away. origin (p, s)."""
    for k in range(n):
        life = frac(phi * rate + k / n)
        r = (size * 0.3 + size * life) * min(1.0, 3.2 * (1 - life)) + 0.06
        m.add(blob(origin[1] - rise * life, origin[0] + drift * life * (1 if k % 2 else -0.6), 0, r, col, sides=6, rings=4))


# ------------------------------------------------------------------ Bork A: the siege reaper
# The top of the haft is a cannon barrel, still smoking. A crude hammered blade with a toothed
# spine is lashed on with bronze straps, and a single tusk curls up beside the muzzle.
BA = Pal()
BA_CURVE = bez((6, 12), (72, -4), (104, 52))
BA_WO = lambda u: 7.0 * (1 - u) + 2.4
BA_WI = lambda u: 18.0 * (1 - u) ** 0.55 + 2.2
BA_TH = lambda u: 5.6 * (1 - u) + 1.7


def bork_a(phi, end=248):
    iron_d, iron, iron_l = BA("iron_d", (50, 50, 56)), BA("iron", (82, 82, 90)), BA("iron_l", (146, 146, 150))
    bronze, bronze_d = BA("bronze", (156, 114, 54)), BA("bronze_d", (104, 74, 36))
    oak, hide, rope = BA("oak", (88, 60, 36)), BA("hide", (118, 86, 56)), BA("rope", (150, 124, 84))
    ivory, bore = BA("ivory", (226, 214, 180)), BA("bore", (18, 16, 18))
    ember = BA("ember", (255, 156, 40))
    smoke = BA("smoke", (186, 184, 176), 0.5)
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
    m.add(blade3(BA_CURVE, 0, 1, 9, BA_WO, BA_WI, BA_TH, (iron_d, iron, iron_l)))
    for u in (0.24, 0.4, 0.56, 0.72):
        c, d = BA_CURVE(u)
        n = outward(d)
        base = c + n * (BA_WO(u) - 0.5)
        tip = c + n * (BA_WO(u) + 6.5 - 3 * u) - d * 4
        m.add(spike([(base[0], base[1], 0), (tip[0], tip[1], 0)], BA_TH(u) * 0.95, iron_d, sides=4))
    for side in (1, -1):
        # the bronze straps over the blade root, riveted
        for a in (-1.5, 6.5):
            m.add(decal(BA_CURVE, 0.1, [(a - 2.2, -BA_WI(0.1) * 0.85), (a + 2.2, -BA_WI(0.1) * 0.85),
                                         (a + 2.2, BA_WO(0.1) * 0.9), (a - 2.2, BA_WO(0.1) * 0.9)],
                        BA_WO, BA_WI, BA_TH, bronze, side))
        for a, o in ((-1.5, -4), (6.5, 2)):
            m.add(decal(BA_CURVE, 0.1, [(a + x, o + y) for x, y in diamond(1.3)], BA_WO, BA_WI, BA_TH, bronze_d, side,
                        lift=0.7, ref=[(a, -BA_WI(0.1) * 0.85), (a, BA_WO(0.1) * 0.9)]))
    # a tusk curling up beside the muzzle
    m.add(spike([(-7, 6, 0), (-17, -6, 0), (-21, -22, 0), (-16, -36, 0)], 5.0, ivory, sides=5))
    # slow match from the touch-hole, its ember glowing
    m.add(tube(T([(-9.2, 50, 0), (-12.5, 54, 0), (-13, 60, 0), (-11, 64, 0)]), [1.3, 1.3, 1.3, 1.3], 4, rope))
    e = 1.8 + 0.6 * wave(phi, 6, 0)
    m.add(octa((64.5, -11, 0), e, e, e, (ember, ember)))
    # the muzzle still smoking
    puffs(m, smoke, (0, -33), 3, phi, 34, 6, 9)
    return m


BORK_A = Skin("bork_a", "Bork A: Siege reaper", bork_a, BA, BA_CURVE, BA_WO, BA_WI,
              motes=([(178, 176, 168), (255, 156, 40)], 0.55),
              rip=((186, 184, 176), (255, 156, 40), (60, 58, 56)),
              trail=[(255, 200, 80), (120, 110, 100)],
              plain=("ember", "bore"))


# ------------------------------------------------------------------ Bork B: the smork cleaver
# A great hooked cleaver of riveted scrap plate, a smoke-stack chimney behind the head belching
# soot, horn-tusks at the joint, and a red war-paint stripe.
BB = Pal()
BB_CURVE = bez((6, 10), (66, -8), (98, 40))
BB_WO = lambda u: 9.0 * (1 - u) + 4.0
BB_WI = lambda u: 20.0 * (1 - u) ** 0.4 + 3.0
BB_TH = lambda u: 5.0 * (1 - u) + 2.0


def bork_b(phi, end=248):
    iron_d, iron, iron_l = BB("iron_d", (60, 58, 60)), BB("iron", (98, 94, 92)), BB("iron_l", (156, 152, 146))
    seam, rivet, paint = BB("seam", (40, 38, 40)), BB("rivet", (128, 100, 60)), BB("paint", (150, 40, 30))
    wood, hide, hide_d = BB("wood", (96, 66, 40)), BB("hide", (132, 98, 62)), BB("hide_d", (94, 66, 42))
    horn, horn_d = BB("horn", (220, 208, 172)), BB("horn_d", (170, 152, 116))
    soot = BB("soot", (70, 68, 66), 0.55)
    ember = BB("ember", (255, 130, 40))
    m = Mesh()
    segs = [(-8, 2, 4.0, 7.0, iron_d), (2, 22, 7.0, 7.0, iron), (22, 28, 5.2, 5.2, iron_d)]
    s0 = 28
    for i in range(4):
        segs += [(s0, s0 + 22, 5.0, 5.0, wood), (s0 + 22, s0 + 34, 6.0, 6.0, hide if i % 2 == 0 else hide_d)]
        s0 += 34
    segs += [(s0, end - 8, 5.0, 5.0, wood), (end - 8, end + 8, 6.4, 0, iron_d)]
    m.add(haft_tube(segs, 7))
    m.add(blade3(BB_CURVE, 0, 1, 9, BB_WO, BB_WI, BB_TH, (iron_d, iron, iron_l)))
    for side in (1, -1):
        # seams between the scrap plates, rivets along them
        for u in (0.3, 0.58):
            ref = [(0, -BB_WI(u) * 0.7), (0, BB_WO(u) * 0.85)]
            m.add(decal(BB_CURVE, u, [(-0.7, -BB_WI(u) * 0.7), (0.7, -BB_WI(u) * 0.7), (0.7, BB_WO(u) * 0.85),
                                       (-0.7, BB_WO(u) * 0.85)], BB_WO, BB_WI, BB_TH, seam, side, ref=ref))
            for o in (-BB_WI(u) * 0.4, BB_WO(u) * 0.4):
                m.add(decal(BB_CURVE, u, [(2.4 + x, o + y) for x, y in diamond(1.2)], BB_WO, BB_WI, BB_TH, rivet,
                            side, ref=ref))
        # a red war-paint stripe, smeared along the blade
        c0 = 0.1
        ref = [(0, -3), (0, 3)]
        m.add(decal(BB_CURVE, 0.16, [(-9, 4.0), (6, 5.2), (14, 3.0), (13, -2.4), (2, -1.0), (-8, -0.8)], BB_WO, BB_WI,
                    BB_TH, paint, side, ref=[(0, -3), (0, 5.2)]))
    # horn-tusks at the joint, curling up
    for t, r in ((5.0, 5.0), (-5.0, 5.0)):
        m.add(spike([(2, -4, t), (12, -14, t * 1.8), (12, -28, t * 2.2), (4, -36, t * 2.0)], r, horn, sides=5))
    # a smoke-stack chimney behind the head, belching soot
    m.add(tube(T([(-6, 14, 0), (-16, 4, 0), (-20, -18, 0), (-20, -30, 0)]), [3.8, 3.8, 3.8, 3.8], 6, iron_d))
    m.add(tube(T([(-20, -30, 0), (-20, -37, 0)]), [5.6, 5.6], 6, iron))
    e = 1.6 + 0.8 * wave(phi, 5, 0.2)
    m.add(octa((-37.6, -20, 0), e, e * 0.5, e, (ember, ember)))
    puffs(m, soot, (-20, -39), 3, phi, 38, 8, 9)
    return m


BORK_B = Skin("bork_b", "Bork B: Smork cleaver", bork_b, BB, BB_CURVE, BB_WO, BB_WI,
              motes=([(90, 86, 82), (255, 130, 40)], 0.5),
              rip=((80, 78, 76), (150, 40, 30), (40, 38, 40)),
              trail=[(255, 170, 60), (70, 68, 66)],
              plain=("ember", "seam", "paint"),
              decals={"seam": 1, "rivet": 2, "paint": 1})


# ------------------------------------------------------------------ Ezekiel A: the seraph's glaive
# Polished steel with a gilded spine and a dark fuller that lightning runs along. Two small
# steel wings sweep back from the socket around a cyan crystal; a white-wrapped haft.
EA = Pal()
EA_CURVE = bez((4, 10), (84, -8), (114, 58))
EA_WO = lambda u: 5.2 * (1 - u) + 1.4
EA_WI = lambda u: 13.0 * (1 - u) ** 0.65 + 1.0
EA_TH = lambda u: 4.6 * (1 - u) + 1.1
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


def ezekiel_a(phi, end=248):
    steel_d, steel, steel_l = EA("steel_d", (104, 104, 132)), EA("steel", (198, 202, 218)), EA("steel_l", (240, 242, 250))
    gold, gold_d = EA("gold", (210, 170, 62)), EA("gold_d", (150, 114, 38))
    wrap, violet = EA("wrap", (224, 222, 230)), EA("violet", (108, 82, 168))
    cyan, cyan_d = EA("cyan", (96, 228, 248)), EA("cyan_d", (40, 150, 184))
    bolt, glow = EA("bolt", (196, 248, 255)), EA("glow", (100, 230, 250), 0.3)
    m = Mesh()
    segs = [(-30, -22, 0.0, 4.2, gold), (-22, -18, 4.2, 4.2, gold_d), (-18, 20, 4.8, 4.8, steel_d),
            (20, 26, 5.6, 5.6, gold), (26, 112, 4.2, 4.2, wrap), (112, 118, 5.0, 5.0, violet),
            (118, 196, 4.2, 4.2, wrap), (196, 202, 5.0, 5.0, violet), (202, end - 14, 4.2, 4.2, wrap),
            (end - 14, end - 8, 5.4, 5.4, gold), (end - 8, end + 12, 5.4, 0, gold)]
    m.add(haft_tube(segs, 6))
    m.add(blade3(EA_CURVE, 0, 1, 10, EA_WO, EA_WI, EA_TH, (gold, steel, steel_l)))
    fuller = []
    for side in (1, -1):
        for u0, u1 in ((0.08, 0.32), (0.32, 0.56), (0.56, 0.8)):
            pts = []
            for u, o in ((u0, 1.6), (u1, 1.6), (u1, -0.6), (u0, -0.6)):
                c, d = EA_CURVE(u)
                pts.append(c + outward(d) * o * (1 - u * 0.6))
            c, d = EA_CURVE((u0 + u1) / 2)
            n = outward(d)
            local = [(float(np.dot(q - c, d)), float(np.dot(q - c, n))) for q in pts]
            m.add(decal(EA_CURVE, (u0 + u1) / 2, local, EA_WO, EA_WI, EA_TH, steel_d, side))
    # lightning running down the fuller, now and then
    frame = int(round(phi * 24)) % 24
    rng = np.random.RandomState(700 + frame)
    on = frame < 5
    for side in (1, -1):
        pts = []
        for u in np.linspace(0.08, 0.8, 7):
            c, d = EA_CURVE(u)
            q = c + outward(d) * 0.5 * (1 - u * 0.6)
            pts.append((q[0], q[1], side * (EA_TH(u) * 0.95 + 0.7)))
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


EZEKIEL_A = Skin("ezekiel_a", "Ezekiel A: Seraph's glaive", ezekiel_a, EA, EA_CURVE, EA_WO, EA_WI,
                 motes=([(156, 242, 255), (238, 252, 255)], 0.7),
                 rip=((140, 230, 250), (196, 248, 255), (230, 250, 255)),
                 trail=[(240, 255, 255), (60, 180, 230)],
                 plain=("cyan", "cyan_d", "bolt"),
                 decals={"steel_d": 1})


# ------------------------------------------------------------------ Ezekiel B: the hall of swords
# The blade is a wing of claimed swords hung from a gilded spine, longest at the tip, the way
# swords stand planted in Ezekiel's hall. Lightning is called down onto the last blade.
EB = Pal()
EB_CURVE = bez((4, 6), (80, -14), (112, 40))
SWORD = [(0, 0), (1.6, 3), (1.6, 0.82), (0, 1), (-1.6, 0.82), (-1.6, 3)]


def ezekiel_b(phi, end=248):
    steel_d, steel, steel_l = EB("steel_d", (110, 110, 138)), EB("steel", (200, 204, 220)), EB("steel_l", (236, 238, 248))
    gold, gold_d = EB("gold", (210, 170, 62)), EB("gold_d", (150, 114, 38))
    grip, wrap, violet = EB("grip", (90, 66, 140)), EB("wrap", (224, 222, 230)), EB("violet", (108, 82, 168))
    bolt, glow = EB("bolt", (196, 248, 255)), EB("glow", (100, 230, 250), 0.3)
    m = Mesh()
    segs = [(-24, -16, 0.0, 4.0, gold), (-16, 20, 4.6, 4.6, gold_d), (20, 110, 4.2, 4.2, wrap),
            (110, 116, 5.0, 5.0, violet), (116, 200, 4.2, 4.2, wrap), (200, 206, 5.0, 5.0, violet),
            (206, end - 14, 4.2, 4.2, wrap), (end - 14, end - 8, 5.4, 5.4, gold), (end - 8, end + 12, 5.4, 0, gold)]
    m.add(haft_tube(segs, 6))
    # the gilded spine
    spine = [EB_CURVE(u)[0] for u in np.linspace(0, 1, 9)]
    m.add(tube(T([(q[0], q[1], 0) for q in spine]), list(np.linspace(4.6, 1.8, 9)), 6, gold))
    # the swords, hung edge-down from the spine
    for k, u in enumerate(np.linspace(0.1, 0.94, 6)):
        c, d = EB_CURVE(u)
        n = outward(d)
        a = -n * 0.5 + d * 0.87
        a /= np.linalg.norm(a)
        b = np.array([-a[1], a[0]])
        length, width = 24 + 20 * u, 7.6 - 2.4 * u
        root = c - n * 2.4
        outline = []
        for x, y in [(1, 0.0), (1, 0.82), (0, 1.0), (-1, 0.82), (-1, 0.0)]:
            q = root + b * x * width / 2 + a * y * length
            outline.append((q[0], q[1]))
        m.add(plate(outline, -1.0, 1.0, steel, steel, steel_l))
        # crossguard and grip stub
        g0, g1 = root + b * (width / 2 + 2.6), root - b * (width / 2 + 2.6)
        m.add(tube(T([(g0[0], g0[1], 0), (g1[0], g1[1], 0)]), [1.3, 1.3], 4, gold_d))
    # lightning called down onto the last sword
    frame = int(round(phi * 24)) % 24
    rng = np.random.RandomState(900 + frame)
    c, d = EB_CURVE(0.94)
    n = outward(d)
    a = -n * 0.5 + d * 0.87
    a /= np.linalg.norm(a)
    tip = c - n * 2.4 + a * (24 + 20 * 0.94)
    on = frame < 6
    pts = [(tip[0], tip[1] - 80 * f, 0) for f in np.linspace(0, 1, 7)]
    lightning(m, rng, pts, 1.8, bolt, on)
    flash = 1.0 + 8.0 * max(0.0, 1 - frame / 6.0) if on else 0.06
    m.add(octa((tip[1], tip[0], 0), flash, flash, flash, (glow, glow)))
    return m


EZEKIEL_B = Skin("ezekiel_b", "Ezekiel B: Hall of swords", ezekiel_b, EB, EB_CURVE, lambda u: 4, lambda u: 30,
                 motes=([(156, 242, 255), (238, 252, 255)], 0.7),
                 rip=((140, 230, 250), (196, 248, 255), (230, 250, 255)),
                 trail=[(240, 255, 255), (60, 180, 230)],
                 plain=("bolt", "gold_d"))


OLD_BORK = BORK
OLD_BORK.name = "Bork (current)"
OLD_EZ = EZEKIEL
OLD_EZ.name = "Ezekiel (current)"
SHEET = [OLD_BORK, BORK_A, BORK_B, OLD_EZ, EZEKIEL_A, EZEKIEL_B]


if __name__ == "__main__":
    out = sys.argv[1]
    size = (560, 520)
    font = ImageFont.load_default(size=22)
    sheet = Image.new("RGB", (size[0] * 3, size[1] * 2))
    for i, skin in enumerate(SHEET):
        sheet.paste(B.panel(skin, 0.1, size, font), (size[0] * (i % 3), size[1] * (i // 3)))
    sheet.save(f"{out}/redesign_concepts.png")
    if len(sys.argv) > 2:
        gsize = (400, 370)
        gfont = ImageFont.load_default(size=18)
        frames = []
        for fi in range(24):
            row = Image.new("RGB", (gsize[0] * 2, gsize[1] * 2))
            for i, skin in enumerate([BORK_A, BORK_B, EZEKIEL_A, EZEKIEL_B]):
                row.paste(B.panel(skin, fi / 24, gsize, gfont), (gsize[0] * (i % 2), gsize[1] * (i // 2)))
            frames.append(row)
        frames[0].save(f"{out}/redesign_idle.gif", save_all=True, append_images=frames[1:], duration=90, loop=0)
