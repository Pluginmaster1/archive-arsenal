"""Export every Archive Arsenal skin for the plugin and render the review images.

    python3 build_skins.py <plugin resources dir> <preview dir> [gif]
"""
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from meshlib import Mesh, render, rot, rgb_to_jagex, to_game_space
import export_plugin
import skins as S
import variants as V
from ocellus import bezier

FRAMES = 24

OCELLUS = S.Skin("ocellus", "Ocellus", lambda phi, end=248: export_plugin.main_mesh(phi), dict(V.PAL),
                 lambda u: bezier(min(u, 1.0)), lambda u: 12.0, lambda u: 12.0,
                 motes=([(208, 172, 255), (170, 100, 255)], 0.62),
                 rip=((160, 108, 250), (132, 52, 232), (16, 12, 28)),
                 trail=[(214, 190, 255), (96, 40, 200)])
OCELLUS.raw = True          # approved model: keep it exactly as it was
ALL = [OCELLUS] + S.BOSSES


def styled(skin, phi, end=248):
    mesh = skin.build(phi, end)
    if getattr(skin, "raw", False):
        return mesh, skin.pal
    return S.stylize(mesh, skin.pal, skin.plain)


def pack(rgb):
    h, s, l = rgb_to_jagex(rgb)
    return (h << 10) | (s << 7) | l


def rgb_int(rgb):
    return (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]


def game_pt(p, s, t):
    return [int(round(c)) for c in to_game_space(np.array([[s, p, t]]))[0]]


def export(skin, path):
    built = [styled(skin, i / FRAMES) for i in range(FRAMES)]
    pal = built[0][1]
    meshes = [b[0] for b in built]
    n = len(meshes[0].v)
    assert all(len(m.v) == n and len(m.f) == len(meshes[0].f) for m in meshes), skin.id
    pos = np.stack([np.rint(to_game_space(m.v)).astype(int) for m in meshes])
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
        rgb, alpha = pal[nm]
        palette.append([pack(rgb), max(0, min(255, int(round(256 * (1 - alpha)))))])
    faces, fcol, prio = [], [], []
    for a, b, c, col in meshes[0].f:
        a, b, c = index[a], index[b], index[c]
        if len({a, b, c}) < 3:
            continue
        faces.append([a, b, c])
        fcol.append(names.index(col))
        prio.append(getattr(skin, "decals", {}).get(col.split("~")[0], 0))
    moving = [i for i in range(pos.shape[1]) if (pos[:, i, :] != pos[0, i, :]).any()]
    rng = np.random.RandomState(11)
    spawns = []
    for _ in range(24):
        u = rng.uniform(0.0, 0.98)
        c, d = skin.curve(u)
        q = c + S.outward(d) * rng.uniform(-skin.w_in(u), skin.w_out(u))
        spawns.append(game_pt(q[0], q[1], rng.uniform(-5, 5)))
    if skin.id == "ocellus":
        a = bezier(0.12)[0]
        tc, td = bezier(1.0)
    else:
        a = skin.curve(0.12)[0]
        tc, td = skin.curve(1.0)
    b = tc + td * 12
    data = {
        "name": skin.name,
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
        "priorities": prio,
        "moteColours": [pack(c) for c in skin.motes[0]],
        "moteRise": skin.motes[1],
        "ripColours": [pack(c) for c in skin.rip],
        "trailStart": rgb_int(skin.trail[0]),
        "trailEnd": rgb_int(skin.trail[-1]),
        "trailStops": [rgb_int(c) for c in skin.trail],
    }
    with open(path, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    Vn, Fn = len(data["vertices"]), len(faces)
    from meshlib import Mesh as _M  # noqa
    export_plugin.poly_count([1, 0, 0, 0, 1], Fn - 3, Vn - 3)
    return Vn, Fn, len(moving), len(palette)


def make_icon(skin, path):
    if skin.id == "ocellus":
        import shutil
        shutil.copy("/home/claude/out/arsenal_icon.png", path)    # the approved icon
        return
    mesh, pal = styled(skin, 0.5, end=150)
    keep = Mesh()
    keep.v = mesh.v
    keep.f = [f for f in mesh.f if pal[f[3]][1] >= 0.6 or f[3] in skin.icon_keep]
    W, H = 36, 32
    R = rot(yaw=math.radians(12), roll=math.radians(38))
    P = np.array(keep.v) @ R.T
    used = sorted({i for f in keep.f for i in f[:3]})
    xs, ys = P[used, 1], P[used, 0]
    scale = min((W - 3) / (xs.max() - xs.min()), (H - 3) / (ys.max() - ys.min()))
    center = ((xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2)
    rgba = render(keep, pal, size=(W, H), R=R, scale=scale, center=center, ss=12, rgba=True)
    body = np.zeros((H, W, 4), np.uint8)
    solid = rgba[:, :, 3] >= 0.3
    body[solid, :3] = (np.clip(rgba[solid, :3] * 1.12, 0, 1) * 255).astype(np.uint8)
    dark = solid & (body[:, :, :3].astype(int).sum(axis=2) < 6)
    body[dark, :3] = (6, 4, 10)
    body[solid, 3] = 255
    Image.fromarray(body).save(path)


def outlined(path):
    body = np.array(Image.open(path).convert("RGBA"))
    out = body.copy()
    solid = body[:, :, 3] > 0
    edge = np.zeros_like(solid)
    edge[1:, :] |= solid[:-1, :]; edge[:-1, :] |= solid[1:, :]
    edge[:, 1:] |= solid[:, :-1]; edge[:, :-1] |= solid[:, 1:]
    edge &= ~solid
    out[edge] = (1, 1, 1, 255)
    filled = solid | edge
    sh = np.zeros_like(solid)
    sh[1:, 1:] = filled[:-1, :-1]
    sh &= ~filled
    out[sh] = (48, 32, 32, 255)
    bg = Image.new("RGBA", body.shape[1::-1], (62, 53, 41, 255))
    bg.alpha_composite(Image.fromarray(out))
    return bg


VIEW = dict(R=rot(yaw=math.radians(22), roll=math.radians(-10)), scale=2.3, center=(40, 30))


def panel(skin, phi, size, font):
    mesh, pal = styled(skin, phi)
    im = render(mesh, pal, size=size, **VIEW)
    ImageDraw.Draw(im).text((14, 12), skin.name, fill=(255, 235, 60), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
    return im


if __name__ == "__main__":
    res, prev = sys.argv[1], sys.argv[2]
    for skin in ALL:
        print(skin.id, "verts/faces/moving/palette", export(skin, f"{res}/{skin.id}.json"))
        make_icon(skin, f"{res}/{skin.id}_icon.png")
    # concept sheet
    size = (560, 520)
    font = ImageFont.load_default(size=22)
    sheet = Image.new("RGB", (size[0] * 3, size[1] * 2))
    for i, skin in enumerate(ALL):
        sheet.paste(panel(skin, 0.15, size, font), (size[0] * (i % 3), size[1] * (i // 3)))
    sheet.save(f"{prev}/arsenal_skins.png")
    # icon strip
    strip = Image.new("RGBA", (36 * 6 + 5 * 4, 32), (62, 53, 41, 255))
    for i, skin in enumerate(ALL):
        strip.paste(outlined(f"{res}/{skin.id}_icon.png"), (i * 40, 0))
    strip.resize((strip.width * 6, strip.height * 6), Image.NEAREST).save(f"{prev}/arsenal_icons.png")
    if len(sys.argv) > 3:
        gsize = (400, 370)
        gfont = ImageFont.load_default(size=18)
        frames = []
        n = 16
        for fi in range(n):
            row = Image.new("RGB", (gsize[0] * 3, gsize[1] * 2))
            for i, skin in enumerate(ALL):
                row.paste(panel(skin, fi / n, gsize, gfont), (gsize[0] * (i % 3), gsize[1] * (i // 3)))
            frames.append(row)
        frames[0].save(f"{prev}/arsenal_idle_effects.gif", save_all=True, append_images=frames[1:], duration=90, loop=0)
