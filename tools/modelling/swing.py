"""Preview the scythe through the attack swing, using Art of War's published motion track
(side, forward, height, yaw, pitch, roll per animation frame) and the same transform maths."""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from meshlib import Mesh, tube, octa, render, to_game_space
import variants as V
from ocellus import bezier

IDLE = [-11, -97, -108, 0, -79, 0]
ATTACK = [
    [-11, -99, -108, 0, -79, 0], [-13, -104, -80, 1, -66, 5], [5, -103, -59, -6, -50, 1], [-8, -113, -66, 6, -41, 2],
    [-26, -124, -72, 26, -38, 1], [-20, -117, -63, 31, -28, -1], [-8, -125, -85, 48, -22, -32], [-16, -139, -135, 36, -43, -63],
    [-59, -127, -154, 31, -66, -68], [-101, -99, -141, 67, -50, -58], [-122, -67, -161, 58, -71, -68], [-139, -24, -158, 77, -69, -66],
    [0, -148, -130, 41, -35, -57], [83, -103, -93, 34, -3, -50], [122, -39, -141, 77, 84, -49], [115, -64, -134, 82, 83, -52],
    [96, -100, -121, 83, 65, -63], [53, -101, -85, 55, 21, -58], [18, -112, -75, 31, -23, -46], [-5, -122, -95, 13, -64, -37],
    [-19, -113, -85, 19, -64, -22], [-48, -108, -86, 24, -77, 9],
]


def lerp_tf(a, b, t):
    out = []
    for i in range(6):
        d = b[i] - a[i]
        if i >= 3:
            d = ((d + 540) % 360 + 360) % 360 - 180
        out.append(a[i] + d * t)
    return out


def to_world(spt, tf):
    """(s,p,t) model points -> world (x, up, z), following the plugin's build/translate/rotate order."""
    side, fwd, height, yaw, pitch, roll = tf
    g = to_game_space(np.asarray(spt, float))
    x, y, z = g[:, 0], g[:, 1], g[:, 2]
    p, r, w = math.radians(pitch), math.radians(roll), math.radians(yaw)
    y, z = y * math.cos(p) - z * math.sin(p), y * math.sin(p) + z * math.cos(p)
    x, y = x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r)
    x = x + (side * math.cos(w) - fwd * math.sin(w))
    y = y + height
    z = z + (fwd * math.cos(w) + side * math.sin(w))
    X = x * math.cos(w) + z * math.sin(w)
    Z = z * math.cos(w) - x * math.sin(w)
    return np.stack([X, -y, Z], axis=1)


def camera(az_deg, el_deg, target):
    az, el = math.radians(az_deg), math.radians(el_deg)
    f = -np.array([math.cos(el) * math.sin(az), math.sin(el), math.cos(el) * math.cos(az)])
    r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    tgt = np.array(target, float)

    def proj(world):
        w = np.asarray(world, float) - tgt
        return np.stack([-(w @ u), w @ r, -(w @ f)], axis=1)
    return proj


def scene_static():
    """Ground tiles and a neutral stand-in figure, in world space."""
    m = Mesh()
    for i in range(-2, 3):
        for j in range(-2, 3):
            x0, z0 = i * 128 - 64, j * 128 - 64
            vs = [m.vert(x0, 0, z0), m.vert(x0 + 128, 0, z0), m.vert(x0 + 128, 0, z0 + 128), m.vert(x0, 0, z0 + 128)]
            m.quad(*vs, "tile_a" if (i + j) % 2 == 0 else "tile_b")
    body = tube([(0, 0, 0), (0, 70, 0), (0, 130, 0), (0, 150, 0)], [20, 24, 30, 14], 8, "dummy")
    head = octa((0, 172, 0), 17, 20, 17, ("dummy_hi", "dummy"))
    m.add(body); m.add(head)
    return m


PAL = dict(V.PAL)
PAL.update({"tile_a": ((92, 96, 104), 1.0), "tile_b": ((84, 88, 96), 1.0),
            "dummy": ((150, 150, 156), 1.0), "dummy_hi": ((176, 176, 182), 1.0)})

RIP_A = np.array([[bezier(0.12)[0][1], bezier(0.12)[0][0], 0]])
_tc, _td = bezier(1.0)
RIP_B = np.array([[(_tc + _td * 12)[1], (_tc + _td * 12)[0], 0]])


def rip_ribbon(history, life):
    """The tear left hanging in the air along the blade's path. history: newest last, entries (A, B)."""
    m = Mesh()
    pts = history[-life:]
    n = len(pts)
    if n < 2:
        return m
    rows = []
    for i, (a, b) in enumerate(pts):
        age = (n - 1 - i) / float(life)
        speed = 1.0
        if i > 0:
            speed = min(1.0, np.linalg.norm(b - pts[i - 1][1]) / 22.0)
        elif n > 1:
            speed = min(1.0, np.linalg.norm(pts[1][1] - b) / 22.0)
        w = max(0.0, (1 - age) ** 0.7) * speed
        mid, half = (a + b) / 2, (b - a) / 2
        rows.append([m.vert(*(mid + half * k * w)) for k in (-1.3, -1.0, -0.8, 0.8, 1.0, 1.3)])
    cols = ["aura", "rim", "void", "rim", "aura"]
    for i in range(n - 1):
        for k in range(5):
            a, b, c, d = rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]
            m.quad(a, b, c, d, cols[k])
            if cols[k] == "aura":
                m.quad(d, c, b, a, cols[k])
    return m


def frame_mesh(static_world, tf, phi, proj, history=None, life=14):
    model = Mesh()
    model.add(V.static_parts())
    model.add(V.variant_final(phi))
    out = Mesh()
    out.v = [tuple(r) for r in proj(np.array(static_world.v))]
    out.f = list(static_world.f)
    w = Mesh()
    w.v = [tuple(r) for r in proj(to_world(model.v, tf))]
    w.f = model.f
    out.add(w)
    if history is not None:
        rb = rip_ribbon(history, life)
        if rb.v:
            rb.v = [tuple(r) for r in proj(np.array(rb.v))]
            out.add(rb)
    return out


if __name__ == "__main__":
    out, mode = sys.argv[1], sys.argv[2]
    az = float(sys.argv[3]) if len(sys.argv) > 3 else 35
    static_world = scene_static()
    proj = camera(az, 34, (0, 95, -70))
    size = (560, 500)
    kw = dict(size=size, scale=1.12, center=(0, 0), bg=(60, 62, 70))
    font = ImageFont.load_default(size=18)
    if mode == "probe":
        for i, tf in enumerate(ATTACK):
            b = to_world(RIP_B, tf)[0]
            print(i, np.round(b).astype(int))
        ims = []
        for i in (0, 6, 9, 11, 12, 13, 14, 17):
            im = render(frame_mesh(static_world, ATTACK[i], 0.0, proj), PAL, **kw)
            ImageDraw.Draw(im).text((10, 8), f"frame {i}", fill=(255, 235, 60), font=font)
            ims.append(im.resize((420, 375)))
        sheet = Image.new("RGB", (1680, 750))
        for k, im in enumerate(ims):
            sheet.paste(im, (420 * (k % 4), 375 * (k // 4)))
        sheet.save(f"{out}/swing_probe.png")
    else:
        sub = 3
        tfs = [IDLE] * 8
        for i in range(len(ATTACK) - 1):
            tfs += [lerp_tf(ATTACK[i], ATTACK[i + 1], k / sub) for k in range(sub)]
        tfs += [lerp_tf(ATTACK[-1], IDLE, k / 6) for k in range(6)] + [IDLE] * 10
        panels = [("No swing effect", False), ("With void rip", True)]
        hist = []
        seq = []
        for fi, tf in enumerate(tfs):
            phi = (fi / 24.0) % 1.0
            hist.append((to_world(RIP_A, tf)[0], to_world(RIP_B, tf)[0]))
            row = Image.new("RGB", (size[0] * 2, size[1]))
            for pi, (label, rip) in enumerate(panels):
                im = render(frame_mesh(static_world, tf, phi, proj, hist if rip else None), PAL, **kw)
                ImageDraw.Draw(im).text((12, 10), label, fill=(255, 235, 60), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
                row.paste(im, (size[0] * pi, 0))
            seq.append(row)
        seq[0].save(f"{out}/ocellus_swing.gif", save_all=True, append_images=seq[1:], duration=45, loop=0)
        pick = [8 + 3 * k for k in (9, 11, 12, 13, 14, 16)]
        sheet = Image.new("RGB", (1120 * 2, 500 * 3))
        for k, fi in enumerate(pick):
            sheet.paste(seq[fi], (1120 * (k % 2), 500 * (k // 2)))
        sheet.resize((1400, 938)).save(f"{out}/swing_check.png")
        print(len(seq), "frames")
