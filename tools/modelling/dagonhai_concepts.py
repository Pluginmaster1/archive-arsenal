"""The Dagon'hai redesign: two concepts for review before building.

The fight: a Zamorakian splinter faction (an elder with a staff-monk and a tome-monk) working
a ritual round a cauldron to unseal the Book of Life and Death, channelling elemental spells
and hurling god tomes at the cauldron.

    python3 dagonhai_concepts.py <preview dir> [gif]
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from meshlib import Mesh, tube, octa, plate
from skins import (Pal, Skin, T, bez, outward, spike, haft_tube, decal, blade3, wave, frac, ELEMENTS, DAGONHAI, TAU)
import build_skins as B

ELEMENT_LIT = [lit for lit, _ in ELEMENTS]


def monk_staff(P, end, head):
    """The monks' staff: blackened wood, crimson cloth wraps, bronze ferrules, an iron foot."""
    wood, cloth, cloth_d = P("wood", (52, 40, 36)), P("cloth", (150, 26, 26)), P("cloth_d", (104, 18, 20))
    bronze, iron_d = P("bronze", (150, 112, 52)), P("iron_d", (44, 42, 48))
    segs = list(head) + [(head[-1][1], 60, 4.4, 4.4, wood), (60, 66, 5.2, 5.2, bronze), (66, 92, 5.0, 5.0, cloth),
                         (92, 98, 5.2, 5.2, bronze), (98, 168, 4.4, 4.4, wood), (168, 174, 5.2, 5.2, bronze),
                         (174, 196, 5.0, 5.0, cloth_d), (196, 202, 5.2, 5.2, bronze), (202, end - 10, 4.4, 4.4, wood),
                         (end - 10, end - 4, 5.4, 5.4, iron_d), (end - 4, end + 12, 5.4, 0, iron_d)]
    return haft_tube(segs, 6)


# ------------------------------------------------------------------ A: the ritual focus
# The cauldron at the heart of the ritual, shrunk to a censer that crowns the staff. Each of the
# four elements flares from it in turn, the way the monks channel them into the real one. Black
# iron blade with a Zamorakian crimson edge.
DA = Pal()
DA_CURVE = bez((4, 10), (78, -10), (110, 56))
DA_WO = lambda u: 6.0 * (1 - u) + 1.6
DA_WI = lambda u: 13.0 * (1 - u) ** 0.7 + 1.2
DA_TH = lambda u: 5.0 * (1 - u) + 1.3


def dagonhai_a(phi, end=248):
    iron_d, iron, crimson = DA("iron_d", (44, 42, 48)), DA("iron", (70, 68, 76)), DA("crimson", (156, 24, 26))
    pot, pot_l, brew = DA("pot", (58, 56, 62)), DA("pot_l", (88, 86, 94)), DA("brew", (36, 28, 44))
    bronze = DA("bronze", (150, 112, 52))
    el = [DA(f"el{i}", c) for i, c in enumerate(ELEMENT_LIT)]
    el_g = [DA(f"elg{i}", c, 0.35) for i, c in enumerate(ELEMENT_LIT)]
    m = Mesh()
    m.add(monk_staff(DA, end, [(-6, 4, 5.4, 5.4, bronze), (4, 22, 5.8, 5.8, iron_d)]))
    # the censer: a squat iron cauldron on the staff's crown, with a lip and three stubby feet
    cs = -6.0
    m.add(tube([(cs, 0, 0), (cs - 4, 0, 0), (cs - 14, 0, 0), (cs - 22, 0, 0), (cs - 24, 0, 0)],
               [6.0, 11.0, 12.5, 11.0, 12.4], 8, [pot, pot, pot_l, pot]))
    m.add(tube([(cs - 24, 0, 0), (cs - 24.6, 0, 0)], [10.4, 10.4], 8, brew))
    for k in range(3):
        a = TAU * k / 3 + 0.5
        m.add(spike([(9 * math.cos(a), cs - 3, 9 * math.sin(a)), (11 * math.cos(a), cs + 3, 11 * math.sin(a))], 2.6, pot))
    # the elements flare from the brew in turn, each a flame with a glow behind it
    for k in range(4):
        a = TAU * k / 4 + 0.4
        turn = frac(phi - k / 4.0)
        rise = max(0.0, math.sin(math.pi * min(1.0, turn * 2)))
        h = 6 + 30 * rise
        base = (5.5 * math.cos(a), cs - 24, 5.5 * math.sin(a))
        mid = (4.5 * math.cos(a) + 2 * wave(phi, 4, k * 0.3), cs - 24 - h * 0.55, 4.5 * math.sin(a))
        tip = (1.5 * math.cos(a), cs - 24 - h, 1.5 * math.sin(a))
        m.add(spike([base, mid, tip], 3.2 + 2.6 * rise, el[k], sides=4))
        g = 0.2 + 11 * rise
        m.add(octa((cs - 34, 0, 0), g, g * 1.2, g, (el_g[k], el_g[k])))
    # black-iron blade with a crimson edge
    m.add(blade3(DA_CURVE, 0, 1, 10, DA_WO, DA_WI, DA_TH, (iron_d, iron, crimson)))
    for side in (1, -1):
        # a crimson-lacquered band where the blade meets the socket
        u = 0.07
        ref = [(0, -DA_WI(u)), (0, DA_WO(u))]
        m.add(decal(DA_CURVE, u, [(-3, -DA_WI(u) * 0.8), (3, -DA_WI(u) * 0.8), (3, DA_WO(u) * 0.85), (-3, DA_WO(u) * 0.85)],
                    DA_WO, DA_WI, DA_TH, bronze, side, ref=ref))
    return m


DAGONHAI_A = Skin("dagonhai_a", "Dagon'hai A: Ritual focus", dagonhai_a, DA, DA_CURVE, DA_WO, DA_WI,
                  motes=(ELEMENT_LIT, 0.8), rip=DAGONHAI.rip, trail=DAGONHAI.trail,
                  plain=tuple(f"el{i}" for i in range(4)) + ("brew",))


# ------------------------------------------------------------------ B: the Book of Life and Death
# The sealed book they are trying to open, chained shut at the head of a monk's staff. Elemental
# light leaks from the pages as the seal strains, one element at a time. The blade is cut from
# black iron with a parchment-pale edge, like a page.
DB = Pal()
DB_CURVE = bez((10, 8), (80, -10), (110, 56))
DB_WO = lambda u: 5.6 * (1 - u) + 1.5
DB_WI = lambda u: 12.0 * (1 - u) ** 0.7 + 1.1
DB_TH = lambda u: 4.6 * (1 - u) + 1.2
BOOK = [(-11, -16), (11, -16), (11, 14), (-11, 14)]


def dagonhai_b(phi, end=248):
    iron_d, iron, page = DB("iron_d", (44, 42, 48)), DB("iron", (70, 68, 76)), DB("page", (222, 210, 176))
    leather, leather_d = DB("leather", (110, 22, 26)), DB("leather_d", (70, 14, 18))
    leaves, chain, lock = DB("leaves", (206, 192, 156)), DB("chain", (96, 94, 102)), DB("lock", (196, 156, 56))
    el_g = [DB(f"elg{i}", c, 0.4) for i, c in enumerate(ELEMENT_LIT)]
    m = Mesh()
    m.add(monk_staff(DB, end, [(14, 22, 5.6, 5.6, iron_d)]))
    # the book: two covers and the page block between them
    m.add(plate(BOOK, 4.6, 6.6, leather, leather_d, leather_d))
    m.add(plate(BOOK, -6.6, -4.6, leather_d, leather, leather_d))
    m.add(plate([(-10, -15), (10, -15), (10, 13), (-10, 13)], -4.6, 4.6, leaves, leaves, page))
    # chains across both covers, and a lock
    for s in (-8, 6):
        for side in (1, -1):
            t0, t1 = (6.6, 7.4) if side > 0 else (-7.4, -6.6)
            m.add(plate([(-11.6, s - 1.4), (11.6, s - 1.4), (11.6, s + 1.4), (-11.6, s + 1.4)], t0, t1, chain, chain, chain))
    m.add(octa((-1, 0, 8.4), 3.0, 2.6, 1.4, (lock, lock)))
    # light leaking from the pages, an element at a time, as the seal strains
    for k in range(4):
        turn = frac(phi - k / 4.0)
        g = 0.2 + 9 * max(0.0, math.sin(math.pi * min(1.0, turn * 2)))
        corner = [(-12, -16), (12, -16), (12, 14), (-12, 14)][k]
        m.add(octa((corner[1], corner[0], 0), g, g, g * 0.8, (el_g[k], el_g[k])))
    # black-iron blade with a page-pale edge
    m.add(blade3(DB_CURVE, 0, 1, 10, DB_WO, DB_WI, DB_TH, (iron_d, iron, page)))
    return m


DAGONHAI_B = Skin("dagonhai_b", "Dagon'hai B: Book of Life and Death", dagonhai_b, DB, DB_CURVE, DB_WO, DB_WI,
                  motes=(ELEMENT_LIT, 0.8), rip=DAGONHAI.rip, trail=DAGONHAI.trail,
                  plain=("chain",))

DAGONHAI.name = "Dagon'hai (current)"

if __name__ == "__main__":
    out = sys.argv[1]
    size = (560, 520)
    font = ImageFont.load_default(size=22)
    sheet = Image.new("RGB", (size[0] * 3, size[1]))
    for i, skin in enumerate([DAGONHAI, DAGONHAI_A, DAGONHAI_B]):
        sheet.paste(B.panel(skin, 0.1, size, font), (size[0] * i, 0))
    sheet.save(f"{out}/dagonhai_concepts.png")
    if len(sys.argv) > 2:
        gsize = (400, 370)
        gfont = ImageFont.load_default(size=18)
        frames = []
        for fi in range(24):
            row = Image.new("RGB", (gsize[0] * 2, gsize[1]))
            for i, skin in enumerate([DAGONHAI_A, DAGONHAI_B]):
                row.paste(B.panel(skin, fi / 24, gsize, gfont), (gsize[0] * i, 0))
            frames.append(row)
        frames[0].save(f"{out}/dagonhai_idle.gif", save_all=True, append_images=frames[1:], duration=90, loop=0)
