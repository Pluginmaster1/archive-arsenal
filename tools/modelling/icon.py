"""Render the Archive Arsenal item icon (36x32, hard-edged, OSRS style) and the Plugin Hub icon."""
import math
import sys

import numpy as np
from PIL import Image

from meshlib import Mesh, tube, render, rot
import ocellus as oc
import variants as V

W, H = 36, 32


def icon_mesh():
    m = Mesh()
    # shortened haft so the head reads at icon size
    path = [(150, 0, 0), (140, 0.5, 0), (104, 1.5, -1), (64, -1, 0), (30, 0, 0), (-5, 0, 0)]
    m.add(tube(path, [0, 3.6, 4.4, 4.6, 4.8, 3.8], 5, ["root_olive", "root", "root_dark", "root_dark", "root_dead"], twist=0.35))
    m.add(oc.hilt())
    m.add(oc.roots())
    m.add(oc.steel())
    m.add(V.core_and_rim())
    glow = V.ring(7.5, 0.3, 19, 6)
    m.add(V.both(lambda s: V.sheet(glow, 0, "aura_icon", s)))
    m.add(V.stars(0.0, 0.0))
    return m


def outline(body, border=(1, 1, 1), shadow=(48, 32, 32)):
    """body: HxWx4 uint8 with hard alpha. Adds the game's 1px outline and drop shadow."""
    out = body.copy()
    solid = body[:, :, 3] > 0
    edge = np.zeros_like(solid)
    edge[1:, :] |= solid[:-1, :]; edge[:-1, :] |= solid[1:, :]
    edge[:, 1:] |= solid[:, :-1]; edge[:, :-1] |= solid[:, 1:]
    edge &= ~solid
    out[edge] = (*border, 255)
    filled = solid | edge
    sh = np.zeros_like(solid)
    sh[1:, 1:] = filled[:-1, :-1]
    sh &= ~filled
    out[sh] = (*shadow, 255)
    return out


if __name__ == "__main__":
    out_dir = sys.argv[1]
    pal = dict(V.PAL)
    pal["aura_icon"] = ((150, 104, 240), 1.0)
    m = icon_mesh()
    R = rot(yaw=math.radians(12), roll=math.radians(38))
    P = np.array(m.v) @ R.T
    xs, ys = P[:, 1], P[:, 0]
    scale = min((W - 3) / (xs.max() - xs.min()), (H - 3) / (ys.max() - ys.min()))
    center = ((xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2)
    rgba = render(m, pal, size=(W, H), R=R, scale=scale, center=center, ss=12, rgba=True)
    body = np.zeros((H, W, 4), np.uint8)
    solid = rgba[:, :, 3] >= 0.42
    body[solid, :3] = (np.clip(rgba[solid, :3] * 1.12, 0, 1) * 255).astype(np.uint8)
    # pure black means "transparent" to the game, so lift it slightly
    dark = solid & (body[:, :, :3].sum(axis=2) < 6)
    body[dark, :3] = (6, 4, 10)
    body[solid, 3] = 255
    Image.fromarray(body).save(f"{out_dir}/arsenal_icon.png")
    final = outline(body)
    Image.fromarray(final).save(f"{out_dir}/icon_outlined.png")
    # preview: 10x on an inventory-brown backdrop
    bg = Image.new("RGBA", (W, H), (62, 53, 41, 255))
    bg.alpha_composite(Image.fromarray(final))
    bg.resize((W * 10, H * 10), Image.NEAREST).save(f"{out_dir}/icon_preview.png")
    print("scale", scale, "solid px", int(solid.sum()))
