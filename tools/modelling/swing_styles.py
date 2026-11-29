"""Preview every skin's swing effect, mirroring the plugin's RipEffect (ribbons) and
PuffEffect (smoke) step for step.

    python3 swing_styles.py <preview dir>
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from meshlib import Mesh, render
import build_skins as B
import refresh
B.ALL = refresh.ALL
import swing as W
from ocellus import bezier

# ---- mirrors SwingStyle.java
RIBBON_5 = [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5]]
STYLES = {
    "ocellus": dict(kind="ribbon", across=[-1.3, -1.0, -0.8, 0.8, 1.0, 1.3], strips=RIBBON_5, roles=[0, 1, 2, 1, 0], fin=1, life=28),
    "dagonhai": dict(kind="spells"),
    "dreadnoth": dict(kind="ribbon", across=[-1.2, -1.0, 1.0, 1.2], strips=[[0, 1], [1, 2], [2, 3]], roles=[1, 0, 1], fin=-1,
                      life=34, sag=0.05),
    "moia": dict(kind="ribbon", across=[-1.0, -0.8, -0.1, 0.1, 0.8, 1.0], strips=[[0, 1], [2, 3], [4, 5]], roles=[0, 1, 0],
                 fin=-1, life=40, drift=1.0, wave=(5.0, 0.22)),
    "bork": dict(kind="smoke"),
    "ezekiel": dict(kind="ribbon", across=[-12.0, -4.0, -1.5, 1.5, 4.0, 12.0], strips=RIBBON_5, roles=[0, 1, 2, 1, 0], fin=2,
                    life=18, tip=True, jitter=7.0, power=1.0),
}
ROWS = 14
TICKS_PER_FRAME = 2          # the plugin samples the blade every 2 client ticks


class Ribbon:
    def __init__(self, st, seed=1):
        self.st, self.rows, self.rng = st, [], np.random.RandomState(seed)

    def sample(self, a, b):
        if len(self.rows) == ROWS:
            self.rows.pop(0)
        strength = 0.0 if not self.rows else min(1.0, np.linalg.norm(b - self.rows[-1]["b"]) / 20.0)
        self.rows.append(dict(a=a.copy(), b=b.copy(), age=0, strength=strength))

    def tick(self):
        for r in self.rows:
            r["age"] += 1
        while self.rows and self.rows[0]["age"] > self.st["life"]:
            self.rows.pop(0)

    def mesh(self, rims, prefix):
        st, m = self.st, Mesh()
        n = len(self.rows)
        if n < 2:
            return m
        out = []
        for i, r in enumerate(self.rows):
            fade = max(0.0, 1 - r["age"] / st["life"]) ** st.get("power", 0.7)
            width = (fade if r["strength"] > 0.05 else 0.0) if st.get("tip") else r["strength"] * fade
            blade = r["b"] - r["a"]
            unit = blade / max(1e-6, np.linalg.norm(blade))
            if st.get("tip"):
                c, h = r["b"].copy(), unit * width
            else:
                c, h = (r["a"] + r["b"]) / 2, blade / 2 * width
            c[1] += st.get("drift", 0) * r["age"] - st.get("sag", 0) * r["age"] ** 2   # world y is up here
            if "wave" in st and width > 0:
                amp, speed = st["wave"]
                c += unit * amp * math.sin(r["age"] * speed + i * 0.9) * min(1.0, r["age"] / 8)
            if st.get("jitter") and 0 < i < n - 1:
                c += self.rng.uniform(-1, 1, 3) * st["jitter"]
            verts = [m.vert(*(c + h * k)) for k in st["across"]]
            if st["fin"] >= 0:
                fh = (3.0 if st.get("tip") else 9.0) * width
                verts += [m.vert(c[0], c[1] + fh, c[2]), m.vert(c[0], c[1] - fh, c[2])]
            out.append(verts)
        strips = st["strips"] + ([[len(st["across"]), len(st["across"]) + 1]] if st["fin"] >= 0 else [])
        roles = st["roles"] + ([st["fin"]] if st["fin"] >= 0 else [])
        for i in range(n - 1):
            rim = f"{prefix}rim{(i // 2) % len(rims)}"
            for (f, t), role in zip(strips, roles):
                col = f"{prefix}aura" if role == 0 else rim if role == 1 else f"{prefix}core"
                a, b, c, d = out[i][f], out[i][t], out[i + 1][t], out[i + 1][f]
                m.quad(a, b, c, d, col)
                m.quad(d, c, b, a, col)
        return m


# ---- mirrors PuffEffect.java
SHAPE = [(0, 1.0, 0)]
for k in range(4):
    a = math.pi / 2 * k
    SHAPE.append((0.85 * math.cos(a), 0.42, 0.85 * math.sin(a)))
for k in range(4):
    b = math.pi / 2 * k + math.pi / 4
    SHAPE.append((math.cos(b), -0.3, math.sin(b)))
SHAPE.append((0, -0.8, 0))


class Puffs:
    SMOKE, FLASH = 18, 3

    def __init__(self, seed=2):
        self.p, self.rng, self.last, self.since = [], np.random.RandomState(seed), None, 99

    def sample(self, a, b):
        new = self.last is None or self.since > 12
        moved = 0 if self.last is None else np.linalg.norm(b - self.last)
        self.last, self.since = b.copy(), 0
        if new:
            self.p.append(dict(pos=b.copy(), v=np.zeros(2), age=0, life=8, size=16.0, flash=True, turn=0))
            return
        if moved < 6:
            return
        f = 0.5 + 0.5 * self.rng.rand()
        ang = self.rng.rand() * math.tau
        if sum(1 for q in self.p if not q["flash"]) >= self.SMOKE:
            self.p.remove(next(q for q in self.p if not q["flash"]))
        self.p.append(dict(pos=a + (b - a) * f, v=np.array([math.cos(ang), math.sin(ang)]) * 0.25, age=0,
                           life=45 + self.rng.randint(25), size=22 + 10 * self.rng.rand(), flash=False, turn=self.rng.rand() * math.pi))

    def tick(self):
        self.since += 1
        for q in self.p:
            q["age"] += 1
            pr = q["age"] / q["life"]
            if not q["flash"]:
                q["pos"][1] += 0.55 * (1 - pr)
                q["pos"][0] += q["v"][0] * (1 - pr)
                q["pos"][2] += q["v"][1] * (1 - pr)
        self.p = [q for q in self.p if q["age"] < q["life"]]

    def mesh(self, prefix):
        m = Mesh()
        for q in self.p:
            pr = q["age"] / q["life"]
            r = q["size"] * (1 - pr) if q["flash"] else q["size"] * (0.35 + 0.65 * math.sqrt(pr)) * min(1.0, (1 - pr) * 4)
            c, s = math.cos(q["turn"]), math.sin(q["turn"])
            vs = [m.vert(q["pos"][0] + (x * c - z * s) * r, q["pos"][1] + y * r, q["pos"][2] + (x * s + z * c) * r)
                  for x, y, z in SHAPE]
            for k in range(4):
                k1 = (k + 1) % 4
                tris = [((0, 1 + k1, 1 + k), True), ((1 + k, 1 + k1, 5 + k), True),
                        ((1 + k1, 5 + k1, 5 + k), False), ((9, 5 + k, 5 + k1), False)]
                for (i, j, l), top in tris:
                    col = f"{prefix}flash" if q["flash"] else f"{prefix}light" if top else f"{prefix}dark"
                    m.tri(vs[i], vs[j], vs[l], col)
                    m.tri(vs[i], vs[l], vs[j], col)
        return m


# ---- mirrors SpellEffect.java
class Spells:
    LIFE, SCALE, LAG = 40, (1.0, 0.66, 0.4), (0.0, 13.0, 23.0)

    def __init__(self):
        self.p, self.last, self.samples, self.element = [], None, 0, 0

    def sample(self, a, b):
        d = None if self.last is None else b - self.last
        self.last = b.copy()
        if d is None:
            return
        moved = np.linalg.norm(d)
        if moved < 8 or moved > 400:
            return
        self.samples += 1
        if self.samples % 3:
            return
        self.p.append(dict(pos=b.copy(), v=d * 0.3, age=0, el=self.element))
        self.element = (self.element + 1) % 4

    def tick(self):
        for q in self.p:
            q["age"] += 1
            q["pos"] = q["pos"] + q["v"]
            q["v"] = q["v"] * 0.95
        self.p = [q for q in self.p if q["age"] < self.LIFE]

    def mesh(self, prefix):
        from meshlib import octa
        m = Mesh()
        for q in self.p:
            pr = q["age"] / self.LIFE
            size = 17.0 * min(1.0, q["age"] / 3.0) * min(1.0, (1 - pr) * 3.5) * (1 + 0.12 * math.sin(q["age"] * 0.9))
            speed = np.linalg.norm(q["v"])
            u = q["v"] / speed if speed > 1e-6 else np.zeros(3)
            for k in range(3):
                c = q["pos"] - u * self.LAG[k] * min(1.0, speed / 2.0 + 0.35)
                r = size * self.SCALE[k]
                name = f"{prefix}el{q['el']}_{k}"
                m.add(octa(tuple(c), r, r, r, (name, name)))
        return m


def palette_for(skin):
    pal = {}
    aura, rim, core, *more = skin.rip
    pre = skin.id + "_"
    pal[pre + "aura"] = (aura, 0.5)
    for i, c in enumerate([rim] + more):
        pal[f"{pre}rim{i}"] = (c, 1.0)
    pal[pre + "core"] = (core, 1.0)
    pal[pre + "light"] = (aura, 1 - 140 / 256)
    pal[pre + "dark"] = (core, 1 - 120 / 256)
    pal[pre + "flash"] = (rim, 1 - 40 / 256)
    for e, c in enumerate(([rim] + more)[:4]):
        for k, t in enumerate((0, 70, 130)):
            pal[f"{pre}el{e}_{k}"] = (c, 1 - t / 256)
    return pal, len([rim] + more)


def blade_points(skin):
    if skin.id == "ocellus":
        a = bezier(0.12)[0]
        tc, td = bezier(1.0)
    else:
        a = skin.curve(0.12)[0]
        tc, td = skin.curve(1.0)
    b = tc + td * 12
    return np.array([[a[1], a[0], 0]]), np.array([[b[1], b[0], 0]])


if __name__ == "__main__":
    out = sys.argv[1]
    static_world = W.scene_static()
    proj = W.camera(35, 34, (0, 95, -70))
    size = (420, 380)
    kw = dict(size=size, scale=0.84, center=(0, 0), bg=(60, 62, 70))
    font = ImageFont.load_default(size=16)
    sub = 3
    tfs = [W.IDLE] * 4
    for i in range(len(W.ATTACK) - 1):
        tfs += [W.lerp_tf(W.ATTACK[i], W.ATTACK[i + 1], k / sub) for k in range(sub)]
    tfs += [W.lerp_tf(W.ATTACK[-1], W.IDLE, k / 6) for k in range(6)] + [W.IDLE] * 24
    names = {"ocellus": "Ocellus: void rip", "dagonhai": "Dagon'hai: elemental spells", "dreadnoth": "Dreadnoth: jelly",
             "moia": "Moia: wisps", "bork": "Bork: cannon smoke", "ezekiel": "Ezekiel: lightning"}
    sims = {}
    for skin in B.ALL:
        st = STYLES[skin.id]
        sims[skin.id] = Puffs() if st["kind"] == "smoke" else Spells() if st["kind"] == "spells" else Ribbon(st)
    frames = []
    attacking = range(4, 4 + (len(W.ATTACK) - 1) * sub)
    for fi, tf in enumerate(tfs):
        phi = (fi / 24.0) % 1.0
        cells = []
        for skin in B.ALL:
            sim = sims[skin.id]
            A, Bp = blade_points(skin)
            if fi in attacking:
                sim.sample(W.to_world(A, tf)[0], W.to_world(Bp, tf)[0])
            for _ in range(TICKS_PER_FRAME):
                sim.tick()
            pal, nrims = palette_for(skin)
            pal.update(W.PAL)
            mesh, spal = B.styled(skin, phi)
            pal.update(spal)
            scene = Mesh()
            scene.v = [tuple(r) for r in proj(np.array(static_world.v))]
            scene.f = list(static_world.f)
            wm = Mesh()
            wm.v = [tuple(r) for r in proj(W.to_world(mesh.v, tf))]
            wm.f = mesh.f
            scene.add(wm)
            fx = sim.mesh(skin.id + "_") if isinstance(sim, (Puffs, Spells)) else sim.mesh(list(range(nrims)), skin.id + "_")
            if fx.v:
                fx.v = [tuple(r) for r in proj(np.array(fx.v))]
                scene.add(fx)
            im = render(scene, pal, **kw)
            ImageDraw.Draw(im).text((10, 8), names[skin.id], fill=(255, 235, 60), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
            cells.append(im)
        sheet = Image.new("RGB", (size[0] * 3, size[1] * 2))
        for i, im in enumerate(cells):
            sheet.paste(im, (size[0] * (i % 3), size[1] * (i // 3)))
        frames.append(sheet)
    frames[0].save(f"{out}/swing_effects.gif", save_all=True, append_images=frames[1:], duration=50, loop=0)
    pick = [4 + 3 * 13, 4 + 3 * 17, 4 + 3 * 21 + 4]
    strip = Image.new("RGB", (frames[0].width, frames[0].height * len(pick)))
    for i, fi in enumerate(pick):
        strip.paste(frames[fi], (0, frames[0].height * i))
    strip.save(f"{out}/swing_effects.png")
    print(len(frames), "frames")
