"""Tiny low-poly mesh toolkit + software renderer for OSRS-style models.

Working space is (s, p, t):
  s = along the haft (0 at the head, increasing toward the butt)
  p = blade direction (perpendicular to haft, in the blade plane)
  t = thickness (out of the blade plane)
"""
import colorsys
import json
import math

import numpy as np
from PIL import Image


# ---------------------------------------------------------------- colour
def rgb_to_jagex(rgb):
    r, g, b = [c / 255.0 for c in rgb]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return (min(63, int(round(h * 63))), min(7, int(round(s * 7))), min(127, int(round(l * 127))))


def jagex_to_rgb(hsl):
    hue, sat, lum = hsl
    r, g, b = colorsys.hls_to_rgb((hue + 0.5) / 64.0, lum / 128.0, (sat + 0.5) / 8.0)
    return np.array([r, g, b])


# ---------------------------------------------------------------- mesh
class Mesh:
    def __init__(self):
        self.v = []          # (s, p, t) floats
        self.f = []          # (a, b, c, colour_name)

    def vert(self, s, p, t):
        self.v.append((float(s), float(p), float(t)))
        return len(self.v) - 1

    def tri(self, a, b, c, col):
        self.f.append((a, b, c, col))

    def quad(self, a, b, c, d, col, col2=None):
        self.tri(a, b, c, col)
        self.tri(a, c, d, col2 or col)

    def add(self, other):
        off = len(self.v)
        self.v += other.v
        self.f += [(a + off, b + off, c + off, col) for a, b, c, col in other.f]

    def signed_volume(self):
        v = np.array(self.v)
        vol = 0.0
        for a, b, c, _ in self.f:
            vol += np.dot(v[a], np.cross(v[b], v[c]))
        return vol / 6.0

    def orient_outward(self):
        """Closed component: make faces point outward (positive volume)."""
        if self.signed_volume() < 0:
            self.f = [(a, c, b, col) for a, b, c, col in self.f]
        return self


def _norm(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def tube(path, radii, n, cols, cap_start=True, cap_end=True, twist=0.0):
    """Swept n-gon. cols: one colour per segment (or single name)."""
    m = Mesh()
    path = [np.array(p, float) for p in path]
    if isinstance(cols, str):
        cols = [cols] * (len(path) - 1)
    rings = []
    ref = None
    for i, c in enumerate(path):
        a = path[max(i - 1, 0)]
        b = path[min(i + 1, len(path) - 1)]
        tan = _norm(b - a)
        if ref is None:
            guess = np.array([0, 0, 1.0]) if abs(tan[2]) < 0.9 else np.array([0, 1.0, 0])
            ref = _norm(np.cross(tan, guess))
        else:
            ref = _norm(ref - tan * np.dot(ref, tan))
        bi = np.cross(tan, ref)
        ring = []
        if radii[i] <= 1e-6:
            ring = [m.vert(*c)] * n
        else:
            for k in range(n):
                ang = 2 * math.pi * k / n + twist * i
                ring.append(m.vert(*(c + radii[i] * (math.cos(ang) * ref + math.sin(ang) * bi))))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n):
            k2 = (k + 1) % n
            if r0[k] != r0[k2]:
                m.tri(r0[k], r0[k2], r1[k2], cols[i])
            if r1[k] != r1[k2]:
                m.tri(r0[k], r1[k2], r1[k], cols[i])
    if cap_start and radii[0] > 1e-6:
        for k in range(1, n - 1):
            m.tri(rings[0][0], rings[0][k + 1], rings[0][k], cols[0])
    if cap_end and radii[-1] > 1e-6:
        for k in range(1, n - 1):
            m.tri(rings[-1][0], rings[-1][k], rings[-1][k + 1], cols[-1])
    return m.orient_outward()


def octa(center, rs, rp, rt, cols):
    """Diamond finial; cols = (lit, shade)."""
    m = Mesh()
    c = np.array(center, float)
    ax = [np.array([rs, 0, 0]), np.array([0, rp, 0]), np.array([0, 0, rt])]
    vs = [m.vert(*(c + sgn * a)) for a in ax for sgn in (1, -1)]  # +s -s +p -p +t -t
    for si in (0, 1):
        for pi in (2, 3):
            for ti in (4, 5):
                m.tri(vs[si], vs[pi], vs[ti], cols[0] if ti == 4 else cols[1])
    return m.orient_outward()


def ear_clip(poly):
    """Triangulate simple polygon (list of (x, y)); returns index triples (CCW)."""
    n = len(poly)
    idx = list(range(n))
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    if area < 0:
        idx.reverse()

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def inside(pt, a, b, c):
        return cross(a, b, pt) >= -1e-9 and cross(b, c, pt) >= -1e-9 and cross(c, a, pt) >= -1e-9

    tris = []
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        m = len(idx)
        done = False
        for i in range(m):
            ia, ib, ic = idx[(i - 1) % m], idx[i], idx[(i + 1) % m]
            a, b, c = poly[ia], poly[ib], poly[ic]
            if cross(a, b, c) <= 1e-9:
                continue
            if any(inside(poly[j], a, b, c) for j in idx if j not in (ia, ib, ic)):
                continue
            tris.append((ia, ib, ic))
            idx.pop(i)
            done = True
            break
        if not done:  # degenerate: drop a vertex
            idx.pop(0)
    if len(idx) == 3:
        tris.append(tuple(idx))
    return tris


def plate(outline, t0, t1, col_front, col_back=None, col_side=None, to3d=None):
    """Extrude a 2D outline [(p, s)] between thickness t0<t1.
    If t0 == t1, makes a double-sided sheet. If col_back is False, single sheet facing +t."""
    m = Mesh()
    to3d = to3d or (lambda p, s, t: (s, p, t))
    tris = ear_clip(outline)
    front = [m.vert(*to3d(p, s, t1)) for p, s in outline]
    for a, b, c in tris:
        m.tri(front[a], front[b], front[c], col_front)
    if col_back is False:
        return m
    back = front if t0 == t1 else [m.vert(*to3d(p, s, t0)) for p, s in outline]
    for a, b, c in tris:
        m.tri(back[a], back[c], back[b], col_back or col_front)
    if t0 != t1 and col_side:
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            m.quad(front[i], back[i], back[j], front[j], col_side)
    return m


# ---------------------------------------------------------------- export
def to_game_space(v):
    """(s, p, t) -> game model (x, y, z), matching the reference scythe frame."""
    v = np.asarray(v, float)
    return np.stack([-24 + v[:, 2], -84 + v[:, 1], -112 + v[:, 0]], axis=1)


def export_json(mesh, palette, path, flip=False):
    xyz = np.rint(to_game_space(mesh.v)).astype(int)
    # merge identical vertices
    remap, uniq = {}, []
    index = []
    for row in map(tuple, xyz):
        if row not in remap:
            remap[row] = len(uniq)
            uniq.append(row)
        index.append(remap[row])
    names = sorted({f[3] for f in mesh.f})
    pal = []
    for nme in names:
        rgb, alpha = palette[nme]
        hue, sat, lum = rgb_to_jagex(rgb)
        pal.append([round((63 - hue) / 63.0 - 1e-4, 6), round((lum + 0.01) / 127.0, 6),
                    round((sat + 0.01) / 7.0, 6), alpha])
    faces, fci = [], []
    for a, b, c, col in mesh.f:
        a, b, c = index[a], index[b], index[c]
        if len({a, b, c}) < 3:
            continue
        faces.append([a, c, b] if flip else [a, b, c])
        fci.append(names.index(col))
    data = {
        "useVertexColours": False,
        "vertices": [list(map(int, u)) for u in uniq],
        "faces": faces,
        "vertexColours": [],
        "vertexColourIndex": [],
        "faceColours": pal,
        "faceColourIndex": fci,
        "priorities": [0] * len(faces),
    }
    with open(path, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    return data


# ---------------------------------------------------------------- render
def rot(yaw=0, pitch=0, roll=0):
    """Rotation in (s, p, t) space. yaw: about haft (s)."""
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cr, sr = math.cos(roll), math.sin(roll)
    Rs = np.array([[1, 0, 0], [0, cy, -sy], [0, sy, cy]])       # about s
    Rt = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])       # about t (in-plane tilt)
    Rp = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])       # about p
    return Rp @ Rt @ Rs


def render(mesh, palette, size=(700, 900), R=None, scale=None, center=None,
           bg=(126, 130, 138), ss=2, quantize=True, rgba=False):
    W, H = size[0] * ss, size[1] * ss
    V = np.array(mesh.v, float)
    R = np.eye(3) if R is None else R
    P = V @ R.T
    # screen: x = p, y = s (down = toward butt), depth = t (toward camera = +t)
    xs, ys, zs = P[:, 1], P[:, 0], P[:, 2]
    if center is None:
        center = ((xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2)
    if scale is None:
        scale = 0.9 * min(size[0] / (xs.max() - xs.min()), size[1] / (ys.max() - ys.min()))
    sx = (xs - center[0]) * scale * ss + W / 2
    sy = (ys - center[1]) * scale * ss + H / 2

    yy = np.linspace(0, 1, H)[:, None, None]
    img = np.array(bg, float)[None, None, :] / 255.0 * (1.08 - 0.22 * yy) * np.ones((H, W, 3))
    zbuf = np.full((H, W), -1e9)
    cov = np.zeros((H, W))
    if rgba:
        img[:] = 0
    light = _norm(np.array([0.35, -0.5, 0.8]))  # in (screen-s, screen-p, depth) order of P

    def shade(col_name, nrm):
        rgb, alpha = palette[col_name]
        base = jagex_to_rgb(rgb_to_jagex(rgb)) if quantize else np.array(rgb) / 255.0
        if nrm[2] < 0:
            nrm = -nrm
        lam = max(0.0, float(np.dot(nrm, light)))
        return np.clip(base * (0.55 + 0.6 * lam), 0, 1), alpha

    def raster(face, write_depth, blend):
        a, b, c, col = face
        p0, p1, p2 = P[a], P[b], P[c]
        nrm = np.cross(p1 - p0, p2 - p0)
        if np.linalg.norm(nrm) < 1e-9:
            return
        if blend and nrm[2] < 0:      # translucent sheets are single-sided, as in the game client
            return
        colr, alpha = shade(col, _norm(nrm))
        x0, y0, x1, y1, x2, y2 = sx[a], sy[a], sx[b], sy[b], sx[c], sy[c]
        minx, maxx = int(max(0, math.floor(min(x0, x1, x2)))), int(min(W - 1, math.ceil(max(x0, x1, x2))))
        miny, maxy = int(max(0, math.floor(min(y0, y1, y2)))), int(min(H - 1, math.ceil(max(y0, y1, y2))))
        if minx > maxx or miny > maxy:
            return
        gx, gy = np.meshgrid(np.arange(minx, maxx + 1) + 0.5, np.arange(miny, maxy + 1) + 0.5)
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9:
            return
        w0 = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / den
        w1 = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / den
        w2 = 1 - w0 - w1
        z = w0 * zs[a] + w1 * zs[b] + w2 * zs[c]
        sub = zbuf[miny:maxy + 1, minx:maxx + 1]
        mask = (w0 >= 0) & (w1 >= 0) & (w2 >= 0) & (z > sub + (0 if write_depth else 1e-3))
        if not mask.any():
            return
        region = img[miny:maxy + 1, minx:maxx + 1]
        csub = cov[miny:maxy + 1, minx:maxx + 1]
        if blend:
            region[mask] = region[mask] * (1 - alpha) + colr * alpha
            csub[mask] = csub[mask] + (1 - csub[mask]) * alpha
        else:
            region[mask] = colr
            csub[mask] = 1.0
        if write_depth:
            sub[mask] = z[mask]

    opaque = [f for f in mesh.f if palette[f[3]][1] >= 0.999]
    trans = [f for f in mesh.f if palette[f[3]][1] < 0.999]
    for f in opaque:
        raster(f, True, False)
    trans.sort(key=lambda f: (zs[f[0]] + zs[f[1]] + zs[f[2]]))
    for f in trans:
        raster(f, False, True)
    if rgba:
        # box-filter the premultiplied image down, then un-premultiply
        pm = np.dstack([img, cov]).reshape(size[1], ss, size[0], ss, 4).mean(axis=(1, 3))
        a = pm[:, :, 3:4]
        rgb = np.where(a > 1e-6, pm[:, :, :3] / np.maximum(a, 1e-6), 0)
        return np.dstack([np.clip(rgb, 0, 1), a])
    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    return out.resize(size, Image.LANCZOS)
