import math

import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from bikekit import (
    LEFT,
    UP,
    Rig,
    caliper,
    catmull,
    chain,
    cover,
    disc,
    extrude_outline,
    fork_leg,
    grip,
    lever,
    loft,
    loft_path,
    merge,
    plate,
    register_material,
    revolve,
    ring,
    rod,
    rounded_rect,
    shell,
    shock,
    sprocket,
    sweep,
    mirrored,
    transformed,
    triple_clamp,
    v,
)
from carkit import box, closed, slot

PAINT = "#4fae2b"

EBONY = register_material("ninjazx10r_ebony", "#121315", roughness=0.22, metallic=0.25)
SATIN = register_material("ninjazx10r_satin", "#1b1c1e", roughness=0.5, metallic=0.35)
WHITE = register_material("ninjazx10r_white", "#e8eae9", roughness=0.22, metallic=0.05)
RED = register_material("ninjazx10r_red", "#bb171d", roughness=0.3, metallic=0.1)
LIME = register_material("ninjazx10r_lime", "#4fae2b", roughness=0.3, metallic=0.1)
ENGINE = register_material("ninjazx10r_engine", "#17181a", roughness=0.5, metallic=0.45)
CASE = register_material("ninjazx10r_case", "#26282b", roughness=0.38, metallic=0.6)
SILENCER = register_material("ninjazx10r_silencer", "#c3c7ca", roughness=0.26, metallic=0.9)
HEADER = register_material("ninjazx10r_header", "#8b847c", roughness=0.34, metallic=0.85)
RIM = register_material("ninjazx10r_rim", "#111213", roughness=0.32, metallic=0.45)
BREMBO = register_material("ninjazx10r_brembo", "#a6aaad", roughness=0.34, metallic=0.75)
SHOWA = register_material("ninjazx10r_showa", "#9d1a1f", roughness=0.28, metallic=0.45)
TUBE = register_material("ninjazx10r_tube", "#d4d8da", roughness=0.12, metallic=0.95)
SEAT = register_material("ninjazx10r_seat", "#262729", roughness=0.82, metallic=0.0)
HEEL = register_material("ninjazx10r_heel", "#b4b8bb", roughness=0.3, metallic=0.85)
SMOKE = register_material("ninjazx10r_smoke", "#1d2023", roughness=0.12, metallic=0.5)
FRAME = register_material("ninjazx10r_frame", "#3d4046", roughness=0.34, metallic=0.7)
BOLT = register_material("ninjazx10r_bolt", "#c8cbcd", roughness=0.25, metallic=0.9)

WHEELBASE = 1.45
RAKE = 25.0
OFFSET = 0.032


def table(points):
    dense = catmull([Vector((p[0], p[1], 0.0)) for p in points], 8)
    xs = [p.x for p in dense]
    ys = [p.y for p in dense]

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        lo, hi = 0, len(xs) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if xs[mid] <= x:
                lo = mid
            else:
                hi = mid
        t = (x - xs[lo]) / max(xs[hi] - xs[lo], 1e-9)
        return ys[lo] + (ys[hi] - ys[lo]) * t

    return f


W_LO = table([(0.45, 0.13), (0.6, 0.142), (0.8, 0.153), (1.0, 0.158), (1.17, 0.158)])
W_MID = table([(0.45, 0.13), (0.7, 0.17), (0.95, 0.212), (1.15, 0.236), (1.3, 0.236), (1.42, 0.218), (1.5, 0.185), (1.55, 0.145), (1.58, 0.095), (1.605, 0.03)])
W_HI = table([(0.95, 0.19), (1.15, 0.212), (1.3, 0.222), (1.42, 0.205), (1.5, 0.17), (1.55, 0.128), (1.58, 0.085), (1.605, 0.026)])

ZT = table([(1.10, 1.078), (1.17, 1.072), (1.25, 1.040), (1.34, 0.987), (1.42, 0.932), (1.48, 0.888), (1.53, 0.853), (1.57, 0.827), (1.59, 0.815), (1.605, 0.806)])
ZC = table([(1.10, 0.94), (1.25, 0.955), (1.36, 0.968), (1.42, 0.936), (1.48, 0.891), (1.53, 0.857), (1.57, 0.83), (1.59, 0.817), (1.605, 0.807)])
WT = table([(1.10, 0.15), (1.2, 0.15), (1.3, 0.135), (1.4, 0.11), (1.48, 0.08), (1.54, 0.048), (1.57, 0.03), (1.59, 0.018), (1.605, 0.008)])
ZB = table([(1.10, 0.79), (1.17, 0.778), (1.25, 0.772), (1.34, 0.766), (1.42, 0.755), (1.47, 0.755), (1.51, 0.76), (1.55, 0.772), (1.58, 0.786), (1.605, 0.797)])
ZR = table([(1.10, 0.885), (1.2, 0.865), (1.34, 0.84), (1.45, 0.808), (1.52, 0.80), (1.57, 0.801), (1.605, 0.801)])
WI = table([(1.10, 0.17), (1.25, 0.17), (1.38, 0.15), (1.46, 0.07), (1.52, 0.045), (1.57, 0.026), (1.605, 0.006)])
FACE = [(1.44, 0.185, 0.655, 0.762), (1.50, 0.178, 0.664, 0.766), (1.535, 0.162, 0.668, 0.772), (1.56, 0.125, 0.668, 0.782), (1.578, 0.07, 0.665, 0.79)]

LW = table([(0.485, 0.282), (0.60, 0.312), (0.70, 0.342), (0.82, 0.372), (0.97, 0.412), (1.10, 0.452), (1.17, 0.47)])
BZ = table([(0.485, 0.27), (0.55, 0.234), (0.66, 0.192), (0.82, 0.182), (1.10, 0.178), (1.17, 0.185)])
RED_TOP = table([(0.66, 0.192), (0.70, 0.197), (0.9, 0.226), (1.13, 0.262), (1.165, 0.268)])
FE = table([(1.17, 0.47), (1.262, 0.505), (1.355, 0.58), (1.42, 0.645), (1.465, 0.70), (1.495, 0.735)])
TE = table([(0.80, 0.358), (0.90, 0.43), (0.98, 0.51), (1.05, 0.66), (1.10, 0.74), (1.15, 0.778)])

TT = table([(0.52, 0.826), (0.58, 0.872), (0.66, 0.934), (0.75, 0.976), (0.85, 0.996), (0.95, 1.0), (1.02, 0.994), (1.06, 0.982), (1.085, 0.962), (1.10, 0.94)])
TB = table([(0.52, 0.80), (0.62, 0.776), (0.72, 0.770), (0.885, 0.80), (1.0, 0.84), (1.073, 0.868), (1.10, 0.875)])
TW = table([(0.52, 0.07), (0.56, 0.105), (0.62, 0.135), (0.7, 0.158), (0.82, 0.178), (0.95, 0.19), (1.03, 0.18), (1.08, 0.15), (1.10, 0.12)])
CB = table([(0.47, 0.75), (0.585, 0.68), (0.8, 0.70), (1.0, 0.74), (1.073, 0.765), (1.09, 0.80)])
TAIL_BOTTOM = table([(-0.186, 0.982), (-0.172, 0.968), (-0.13, 0.944), (-0.07, 0.912), (0.0, 0.895), (0.08, 0.878), (0.15, 0.862), (0.22, 0.843), (0.30, 0.818), (0.40, 0.80), (0.47, 0.79)])
TAIL_STRIPE = table([(-0.05, 0.93), (0.05, 0.915), (0.15, 0.9), (0.25, 0.875), (0.35, 0.845), (0.46, 0.825)])
TAIL_HALF = table([(-0.186, 0.03), (-0.172, 0.045), (-0.13, 0.057), (-0.07, 0.07), (0.0, 0.083), (0.08, 0.096), (0.15, 0.106), (0.22, 0.113), (0.30, 0.117), (0.40, 0.118), (0.47, 0.115)])
CW = table([(0.47, 0.12), (0.6, 0.15), (0.8, 0.165), (1.0, 0.165), (1.09, 0.14)])


def half_width(x, z):
    lo, mid, hi = W_LO(x), W_MID(x), W_HI(x)
    if z <= 0.58:
        t = max(0.0, min(1.0, (z - 0.18) / 0.40))
        return lo + (mid - lo) * math.sin(t * math.pi / 2)
    t = min(1.0, (z - 0.58) / 0.27)
    return mid + (hi - mid) * t * t


def mirror_half(half):
    return half + [(-a, b) for a, b in reversed(half[1:-1])]


def smooth_loop(points, per=2):
    return [(p.x, p.y) for p in catmull([Vector((a, b, 0.0)) for a, b in points], per, loop=True)]


def cowl_profile(x):
    zt, zc, wt, zb, zr, wi = ZT(x), ZC(x), WT(x), ZB(x), ZR(x), WI(x)
    h = zt - zb
    wb = half_width(x, zb)
    zm = zb + 0.45 * h
    wm = max(half_width(x, zm), wt + 0.01, wb)
    half = [
        (0.0, zc),
        (wt * 0.45, zc + 0.55 * (zt - zc)),
        (wt * 0.85, zt),
        (wt + 0.3 * (wm - wt), zt - 0.12 * h),
        (wm * 0.985, zm + 0.18 * h),
        (wm, zm - 0.12 * h),
        (wb, zb + 0.14 * h),
        (wb - 0.008, zb),
        (wi + 0.016, zb + 0.004),
        (wi, zr - 0.012),
        (wi * 0.5, zr),
        (0.0, zr),
    ]
    return smooth_loop(mirror_half(half))


def tank_section(top, bottom, half, count=14):
    h = top - bottom
    shoulder = min(0.034, 0.3 * h)
    half_pts = [
        (0.0, top),
        (0.42 * half, top - 0.004),
        (0.68 * half, top - 0.6 * shoulder),
        (0.80 * half, top - shoulder),
        (0.83 * half, top - shoulder - 0.006),
        (0.96 * half, top - 0.42 * h),
        (half, top - 0.68 * h),
        (0.93 * half, bottom + 0.08 * h),
        (0.62 * half, bottom),
        (0.0, bottom),
    ]
    return smooth_loop(mirror_half(half_pts), per=2)


def box_profile(top, bottom, half_top, half_bottom, count=24, n=3.0):
    centre = (top + bottom) / 2
    up = top - centre
    out = []
    for s in range(count):
        t = 2 * math.pi * s / count
        c = math.cos(t)
        sn = math.sin(t)
        half = half_bottom + (half_top - half_bottom) * (0.5 + 0.5 * sn)
        a = half * math.copysign(abs(c) ** (2 / n), c)
        b = up * math.copysign(abs(sn) ** (2 / n), sn)
        out.append((a, centre + b))
    return out


def section_loft(stations, profile_fn, material, along=2, cap_material=None):
    rings = [ring(v(x, 0, 0), LEFT, UP, profile_fn(x)) for x in stations]
    return loft(rings, material, along=along, cap_material=cap_material)


def grid_shell(columns, lower, upper, rows, material, thickness=0.006, width=half_width, side=1):
    grid = []
    for x in columns:
        lo = lower(x)
        hi = upper(x)
        grid.append([v(x, side * width(x, lo + (hi - lo) * j / rows), lo + (hi - lo) * j / rows) for j in range(rows + 1)])
    return shell(grid, thickness, material)


def spaced(a, b, count, ease=True):
    out = []
    for k in range(count + 1):
        t = k / count
        if ease:
            t = 0.5 - 0.5 * math.cos(math.pi * t)
        out.append(a + (b - a) * t)
    return out


class Decal:
    def __init__(self, parts, tilt=0.0):
        self.tilt = tilt
        bm = bmesh.new()
        for part in parts:
            merge(bm, part, free=False)
        bm.normal_update()
        self.tree = BVHTree.FromBMesh(bm)
        bm.free()

    def hit(self, a, z, side):
        if side == 0:
            origin = Vector((2.5, a, z))
            direction = Vector((-1, 0, 0))
        else:
            direction = Vector((0, -side, -self.tilt)).normalized()
            origin = Vector((a, side * 0.2, z)) - direction * 1.5
        location, normal, _, _ = self.tree.ray_cast(origin, direction, 4.0)
        if location is None:
            return None, None
        if normal.dot(direction) > 0:
            normal = -normal
        return location, normal

    def grid(self, rows, material, side=1, lift=0.0016):
        bm = bmesh.new()
        index = slot(material)
        made = []
        normals = []
        for row in rows:
            line = []
            for x, z in row:
                location, normal = self.hit(x, z, side)
                if location is None:
                    line.append(None)
                    continue
                normals.append(normal)
                line.append(bm.verts.new(location + normal * lift))
            made.append(line)
        for i in range(len(made) - 1):
            for j in range(len(made[i]) - 1):
                quad = [made[i][j], made[i + 1][j], made[i + 1][j + 1], made[i][j + 1]]
                if any(q is None for q in quad):
                    continue
                try:
                    face = bm.faces.new(quad)
                except ValueError:
                    continue
                face.material_index = index
        bm.normal_update()
        average = sum(normals, Vector()) / max(1, len(normals))
        for face in bm.faces:
            face.smooth = True
            if face.normal.dot(average) < 0:
                face.normal_flip()
        return bm

    def band(self, x0, x1, lower, upper, material, side=1, columns=16, rows=2):
        lines = []
        for x in spaced(x0, x1, columns, ease=False):
            lo = lower(x)
            hi = upper(x)
            lines.append([(x, lo + (hi - lo) * j / rows) for j in range(rows + 1)])
        return self.grid(lines, material, side)

    def stripe(self, points, width, material, side=1, per=4):
        path = catmull([Vector((p[0], p[1], 0.0)) for p in points], per)
        lines = []
        for k, p in enumerate(path):
            a = path[max(0, k - 1)]
            b = path[min(len(path) - 1, k + 1)]
            t = (b - a).normalized()
            n = Vector((-t.y, t.x, 0.0))
            lines.append([(p.x - n.x * width / 2, p.y - n.y * width / 2), (p.x + n.x * width / 2, p.y + n.y * width / 2)])
        return self.grid(lines, material, side)

    def polygon(self, quad, material, side=1, steps=2, lift=0.0016):
        (x0, z0), (x1, z1), (x2, z2), (x3, z3) = quad
        lines = []
        for i in range(steps + 1):
            s = i / steps
            bottom = (x0 + (x1 - x0) * s, z0 + (z1 - z0) * s)
            top = (x3 + (x2 - x3) * s, z3 + (z2 - z3) * s)
            lines.append([(bottom[0] + (top[0] - bottom[0]) * j / steps, bottom[1] + (top[1] - bottom[1]) * j / steps) for j in range(steps + 1)])
        return self.grid(lines, material, side, lift)


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def slant(x0, y0, x1, y1, t):
    return [(x0, y0), (x0 + t, y0), (x1 + t, y1), (x1, y1)]


GLYPHS = {
    "K": [rect(0, 0, 1.1, 5), slant(1.0, 2.2, 2.8, 5, 1.3), slant(1.5, 2.8, 2.8, 0, 1.3)],
    "a": [rect(2.0, 0, 3.0, 3.6), rect(0.2, 2.7, 3.0, 3.6), rect(0, 0, 3.0, 0.9), rect(0, 0, 0.95, 2.1), rect(0, 1.4, 3.0, 2.2)],
    "w": [slant(0, 3.6, 0.9, 0, 0.95), slant(0.9, 0, 1.8, 3.0, 0.95), slant(1.8, 3.0, 2.7, 0, 0.95), slant(2.7, 0, 3.6, 3.6, 0.95)],
    "s": [rect(0, 0, 3, 0.9), rect(2.1, 0, 3, 2.2), rect(0, 1.35, 3, 2.25), rect(0, 1.35, 0.9, 3.6), rect(0, 2.7, 3, 3.6)],
    "k": [rect(0, 0, 1, 5), slant(1.0, 1.5, 2.0, 3.6, 1.1), slant(1.2, 1.9, 2.0, 0, 1.1)],
    "i": [rect(0, 0, 1, 3.6), rect(0, 4.2, 1, 5.1)],
    "Z": [rect(0, 4.1, 3.4, 5), rect(0, 0, 3.4, 0.9), slant(0, 0.9, 2.2, 4.1, 1.2)],
    "X": [slant(0, 0, 2.4, 5, 1.1), slant(2.4, 0, 0, 5, 1.1)],
    "-": [rect(0, 2.0, 1.6, 2.9)],
    "1": [rect(0.6, 0, 1.6, 5), rect(0, 3.9, 0.8, 5)],
    "0": [rect(0, 0, 1, 5), rect(2.4, 0, 3.4, 5), rect(0, 0, 3.4, 1), rect(0, 4, 3.4, 5)],
    "R": [rect(0, 0, 1, 5), rect(0, 4, 3.2, 5), rect(2.3, 2.5, 3.2, 5), rect(0, 2.2, 3.2, 3.1), slant(1.4, 2.2, 2.4, 0, 1.0)],
    "N": [rect(0, 0, 1, 5), rect(2.6, 0, 3.6, 5), slant(0, 5, 2.6, 0, 1.0)],
    "n": [rect(0, 0, 1, 3.6), rect(2.1, 0, 3.1, 3.6), rect(0, 2.7, 3.1, 3.6)],
    "j": [rect(0.8, -1.2, 1.8, 3.6), rect(0, -1.2, 1.8, -0.4), rect(0.8, 4.2, 1.8, 5.1)],
    "c": [rect(0, 0, 3, 0.9), rect(0, 0, 0.95, 3.6), rect(0, 2.7, 3, 3.6)],
    "g": [rect(0, 0.6, 0.95, 3.6), rect(0, 2.7, 3.0, 3.6), rect(2.05, -1.2, 3.0, 3.6), rect(0, 0.6, 3.0, 1.5), rect(0, -1.2, 3.0, -0.3)],
    "T": [rect(0, 4.1, 3.6, 5), rect(1.3, 0, 2.3, 5)],
    "e": [rect(0, 0, 3, 0.9), rect(0, 0, 0.95, 3.6), rect(0, 2.7, 3, 3.6), rect(2.05, 1.4, 3, 3.6), rect(0, 1.4, 3, 2.2)],
    "m": [rect(0, 0, 0.9, 3.6), rect(1.6, 0, 2.5, 3.6), rect(3.2, 0, 4.1, 3.6), rect(0, 2.7, 4.1, 3.6)],
    " ": [],
}


def glyph_width(char):
    quads = GLYPHS[char]
    if not quads:
        return 2.0
    return max(p[0] for q in quads for p in q)


def lettering(rig, decal, text, rear, angle, height, material, side, spacing=0.7, italic=0.0, wide=1.0):
    unit = height / 5
    a = math.radians(angle)
    forward = (math.cos(a) * wide, math.sin(a) * wide)
    length = sum(glyph_width(c) + spacing for c in text) - spacing
    if side < 0:
        origin = rear
        along = forward
        up = (-math.sin(a), math.cos(a))
    else:
        origin = (rear[0] + forward[0] * length * unit, rear[1] + forward[1] * length * unit)
        along = (-forward[0], -forward[1])
        up = (math.sin(a), math.cos(a))
    cursor = 0.0
    for char in text:
        for quad in GLYPHS[char]:
            points = []
            for u, w in quad:
                u = cursor + u + italic * w
                points.append((origin[0] + (along[0] * u + up[0] * w) * unit, origin[1] + (along[1] * u + up[1] * w) * unit))
            rig.add(decal.polygon(points, material, side, steps=1, lift=0.0022))
        cursor += glyph_width(char) + spacing


def wheels():
    front_rim = 17 * 0.0254 / 2
    rear_rim = front_rim
    front = dict(
        rim=17,
        width=0.12,
        aspect=0.70,
        kind="cast",
        crown=0.62,
        rim_width=0.089,
        rim_metal=RIM,
        spokes=5,
        shape="straight",
        root=0.034,
        tip=0.022,
        thickness=0.02,
        curve=0.16,
        hub_radius=0.05,
        hub_width=0.055,
        rotors=[
            {"side": 1, "radius": 0.165, "inner": 0.13, "offset": 0.074, "holes": 24, "carrier": None},
            {"side": -1, "radius": 0.165, "inner": 0.13, "offset": 0.074, "holes": 24, "carrier": None},
        ],
        extra=[rim_stripe(front_rim, 0.089), floating_carrier(0.13, 0.074), floating_carrier(0.13, -0.074)],
    )
    rear = dict(
        rim=17,
        width=0.19,
        aspect=0.55,
        kind="cast",
        crown=0.48,
        rim_width=0.15,
        rim_metal=RIM,
        spokes=5,
        shape="straight",
        root=0.04,
        tip=0.024,
        thickness=0.022,
        curve=0.16,
        hub_radius=0.06,
        hub_width=0.07,
        rotors=[{"side": -1, "radius": 0.11, "inner": 0.078, "offset": 0.082, "holes": 24, "carrier": RIM, "bolts": 5, "hub_radius": 0.045}],
        sprocket_spec={"side": 1, "teeth": 39, "radius": 0.1, "offset": 0.1},
        extra=[rim_stripe(rear_rim, 0.15)],
    )
    return front, rear


def floating_carrier(inner, y, arms=5, buttons=10):
    bm = bmesh.new()
    face = 1 if y > 0 else -1
    merge(bm, disc(Vector((0, y - face * 0.004, 0)), (0, 1, 0), inner - 0.002, 0.006, RIM, segments=30, inner=inner - 0.014))
    merge(bm, disc(Vector((0, y - face * 0.004, 0)), (0, 1, 0), 0.05, 0.008, RIM, segments=15, inner=0.03))
    for k in range(arms):
        t = 2 * math.pi * k / arms + 0.06
        a = Vector((math.cos(t), 0, math.sin(t)))
        n = Vector((-math.sin(t), 0, math.cos(t)))
        pts = [a * 0.045 + n * 0.008, a * 0.045 - n * 0.008, a * (inner - 0.01) - n * 0.006, a * (inner - 0.01) + n * 0.006]
        merge(bm, plate([(p.x, p.z) for p in pts], RIM, origin=(0, y - face * 0.004 - 0.003, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.006))
    for k in range(buttons):
        t = 2 * math.pi * k / buttons
        merge(bm, disc(Vector((math.cos(t) * (inner - 0.001), y + face * 0.002, math.sin(t) * (inner - 0.001))), (0, 1, 0), 0.0065, 0.009, BOLT, segments=6))
    return bm


def rim_stripe(rim_r, rim_w):
    w = rim_w / 2
    bm = bmesh.new()
    for side in (-1, 1):
        profile = [(rim_r - 0.007, side * (w + 0.0029)), (rim_r + 0.0008, side * (w + 0.0029)), (rim_r + 0.0008, side * (w + 0.0042)), (rim_r - 0.007, side * (w + 0.0042))]
        merge(bm, revolve(profile, LIME, segments=48, close=True))
    return closed(bm)


def cowl(rig):
    stations = [1.10, 1.13, 1.17, 1.22, 1.28, 1.34, 1.40, 1.45, 1.50, 1.54, 1.565, 1.585, 1.598, 1.605]
    bm = section_loft(stations, cowl_profile, "body", along=2, cap_material=EBONY)
    return bm


def face_block():
    rings = [ring(v(x, 0, 0), LEFT, UP, box_profile(top, bottom, half, half * 0.55, count=20, n=4.0)) for x, half, bottom, top in FACE]
    return loft(rings, EBONY, along=2)


def side_panel():
    columns = spaced(0.80, 1.495, 28)

    def lower(x):
        return LW(x) if x <= 1.17 else FE(x)

    def upper(x):
        return TE(x) if x <= 1.15 else ZB(x)

    return grid_shell(columns, lower, upper, 10, EBONY, thickness=0.006)


def belly():
    stations = [0.485, 0.50, 0.55, 0.63, 0.72, 0.82, 0.93, 1.02, 1.09, 1.14, 1.17]

    def profile(x):
        bz = BZ(x)
        top = LW(x)
        h = top - bz
        zs = [bz + h * k / 4 for k in range(1, 5)]
        half = [
            (0.0, bz - 0.004),
            (0.55 * half_width(x, bz), bz),
            (0.9 * half_width(x, zs[0]), zs[0]),
            (half_width(x, zs[1]), zs[1]),
            (half_width(x, zs[2]), zs[2]),
            (0.985 * half_width(x, zs[3]), zs[3]),
            (0.5 * half_width(x, top), top - 0.004),
            (0.0, top - 0.006),
        ]
        return smooth_loop(mirror_half(half))

    return section_loft(stations, profile, WHITE, along=2)


def screen():
    grid = []
    rows = 8
    cols = 12
    for j in range(rows + 1):
        t = j / rows
        line = []
        for i in range(cols + 1):
            s = -1 + 2 * i / cols
            bx = 1.40 - 0.235 * s * s
            base = v(bx, 0.122 * s, ZT(bx) + 0.004 if abs(s) > 0.6 else max(ZC(bx), ZT(bx) - 0.03) + 0.004)
            edge = v(1.235 - 0.1 * abs(s) - 0.02 * s * s, 0.128 * s, 1.20 - 0.055 * abs(s) - 0.065 * s * s)
            p = base.lerp(edge, t)
            bulge = math.sin(math.pi * t) * (1 - 0.6 * s * s) * 0.03
            p += v(0.55, 0, 0.83).normalized() * bulge
            line.append(p)
        grid.append(line)
    bm = shell(grid, 0.003, "cover")
    for j, i in ((1, 0), (4, 0), (1, 12), (4, 12)):
        p = grid[j][i]
        merge(bm, disc(p + v(0.002, 0, 0.004), (0.4, 0, 1), 0.006, 0.004, BOLT, segments=8))
    return bm


def tank():
    stations = [0.52, 0.535, 0.56, 0.60, 0.66, 0.73, 0.81, 0.89, 0.96, 1.02, 1.06, 1.085, 1.10]
    body = section_loft(stations, lambda x: tank_section(TT(x), TB(x) - 0.004, TW(x)), "body", along=2, cap_material=EBONY)
    stations = [0.47, 0.52, 0.58, 0.66, 0.76, 0.86, 0.96, 1.03, 1.075, 1.095]

    def lower(x):
        top = TB(x) + 0.012 if x >= 0.52 else 0.80
        half_top = TW(max(x, 0.53)) * 0.86
        return box_profile(top, CB(x), half_top, CW(x), count=24, n=2.6)

    cover = section_loft(stations, lower, EBONY, along=2)
    return body, cover


TAIL_TOP = table([(-0.186, 0.998), (-0.172, 1.004), (-0.13, 1.006), (-0.07, 1.003), (0.0, 0.997), (0.08, 0.99), (0.15, 0.97), (0.22, 0.905), (0.30, 0.858), (0.40, 0.822), (0.47, 0.808)])


def wedge_profile(top, bottom, half, count=16):
    h = top - bottom
    half_pts = [
        (0.0, top),
        (0.55 * half, top - 0.002),
        (0.74 * half, top - min(0.012, 0.2 * h)),
        (0.97 * half, top - 0.45 * h),
        (half, bottom + 0.18 * h),
        (0.78 * half, bottom),
        (0.0, bottom - 0.002),
    ]
    return smooth_loop(mirror_half(half_pts), per=2)


def tail():
    stations = [-0.186, -0.172, -0.13, -0.07, 0.0, 0.08, 0.15, 0.22, 0.30, 0.40, 0.47]
    rings = [ring(v(x, 0, 0), LEFT, UP, wedge_profile(TAIL_TOP(x), TAIL_BOTTOM(x), TAIL_HALF(x))) for x in stations]
    return loft(rings, "body", along=2)


def tail_lamp():
    stations = [-0.182, -0.172, -0.15, -0.12, -0.09, -0.06]
    rings = []
    for x in stations:
        z = TAIL_BOTTOM(x)
        half = TAIL_HALF(x) * (0.55 if x < -0.178 else 0.93)
        rings.append(ring(v(x, 0, 0), LEFT, UP, box_profile(z + 0.01, z - 0.013, half * 0.96, half, count=16, n=3.0)))
    return loft(rings, "lens_tail", along=1)


def pillion():
    data = [
        (-0.125, 1.018, 0.995, 0.045),
        (-0.09, 1.024, 0.992, 0.07),
        (0.0, 1.019, 0.985, 0.088),
        (0.08, 1.01, 0.975, 0.095),
        (0.135, 0.995, 0.955, 0.095),
        (0.155, 0.975, 0.93, 0.09),
    ]
    rings = [ring(v(x, 0, 0), LEFT, UP, box_profile(top, bottom, half * 0.9, half, count=20, n=3.0)) for x, top, bottom, half in data]
    return loft(rings, SEAT, along=2)


def seat():
    top = table([(0.15, 0.905), (0.175, 0.878), (0.25, 0.862), (0.33, 0.852), (0.44, 0.828), (0.52, 0.816), (0.59, 0.822)])
    half = table([(0.15, 0.11), (0.2, 0.135), (0.3, 0.138), (0.45, 0.122), (0.53, 0.1), (0.59, 0.08)])
    stations = [0.15, 0.17, 0.21, 0.27, 0.34, 0.41, 0.47, 0.53, 0.57, 0.595]
    rings = [ring(v(x, 0, 0), LEFT, UP, box_profile(top(x), 0.765, half(x) * 0.92, half(x) * 0.95, count=24, n=3.2)) for x in stations]
    return loft(rings, SEAT, along=2)


def front_fender(axle):
    grid = []
    for k in range(13):
        a = math.radians(52 + (116 - 52) * k / 12)
        line = []
        for j in range(7):
            s = -1 + 2 * j / 6
            r = 0.338 + 0.012 * math.sin(math.pi * k / 12) - 0.018 * s * s
            line.append(axle + v(math.cos(a) * r, 0.074 * s, math.sin(a) * r))
        grid.append(line)
    bm = shell(grid, 0.004, "body")
    flap = [(1.325, 0.625), (1.43, 0.618), (1.515, 0.47), (1.48, 0.385), (1.44, 0.395), (1.40, 0.49), (1.345, 0.565)]
    merge(bm, plate(flap, "body", origin=(0, 0.098, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.012, round=0.004, count=28, smooth=True))
    merge(bm, plate(flap, "body", origin=(0, -0.11, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.012, round=0.004, count=28, smooth=True))
    return bm


def build():
    front_spec, rear_spec = wheels()
    rig = Rig(WHEELBASE, front_spec, rear_spec)
    steer = rig.steering(RAKE, OFFSET)
    fa = rig.front_axle
    ra = rig.rear_axle

    nose = cowl(rig)
    panel = side_panel()
    pan = belly()
    tank_body, tank_cover = tank()
    tail_body = tail()

    side_decal = Decal([nose, panel, mirrored(panel), pan])
    belly_decal = Decal([pan], tilt=-0.35)
    top_decal = Decal([nose], tilt=0.9)
    brow_decal = Decal([nose], tilt=-0.5)
    face = face_block()
    front_decal = Decal([nose])
    face_decal = Decal([face])
    tank_decal = Decal([tank_body, tank_cover])
    tail_decal = Decal([tail_body])

    rig.add(nose)
    rig.add(face)
    rig.add(panel, mirror=True)
    rig.add(pan)
    rig.add(tank_body)
    rig.add(tank_cover)
    rig.add(tail_body)
    rig.add(pillion())
    rig.add(seat())
    rig.add(screen())
    rig.add(front_fender(fa))

    for side in (-1, 1):
        rig.add(belly_decal.band(0.69, 1.165, lambda x: BZ(x) + 0.004, RED_TOP, RED, side, columns=24, rows=3))
        rig.add(belly_decal.stripe([(x, RED_TOP(x) + 0.0035) for x in (0.68, 0.75, 0.85, 0.95, 1.05, 1.12, 1.165)], 0.005, EBONY, side))
        rig.add(side_decal.stripe([(0.83, 0.39), (0.95, 0.43), (1.10, 0.476), (1.18, 0.494), (1.27, 0.53), (1.35, 0.595), (1.42, 0.665)], 0.007, RED, side))
        rig.add(side_decal.stripe([(1.08, 0.735), (1.15, 0.738), (1.27, 0.738), (1.30, 0.728), (1.46, 0.712)], 0.007, RED, side))
        rig.add(side_decal.band(1.19, 1.47, table([(1.19, 0.823), (1.47, 0.808)]), table([(1.19, 0.838), (1.47, 0.826)]), EBONY, side, columns=8, rows=1))
        rig.add(brow_decal.band(1.40, 1.585, lambda x: ZB(x) + 0.012, lambda x: ZB(x) + 0.026, EBONY, side, columns=10, rows=1))
        rig.add(top_decal.stripe([(1.17, 1.035), (1.3, 0.975), (1.42, 0.90), (1.50, 0.848)], 0.03, EBONY, side))
        rig.add(top_decal.stripe([(1.18, 1.012), (1.3, 0.952), (1.42, 0.878), (1.49, 0.833)], 0.006, RED, side))
        rig.add(tank_decal.stripe([(0.52, 0.765), (0.62, 0.745), (0.72, 0.742), (0.80, 0.765), (0.95, 0.79), (1.06, 0.815)], 0.007, RED, side))
        rig.add(tank_decal.stripe([(0.50, 0.73), (0.585, 0.69), (0.8, 0.712), (1.0, 0.75), (1.07, 0.775)], 0.005, LIME, side))
        rig.add(tail_decal.band(-0.05, 0.46, lambda x: TAIL_BOTTOM(x) + 0.004, TAIL_STRIPE, EBONY, side, columns=16))
        rig.add(tail_decal.stripe([(x, TAIL_STRIPE(x) + 0.003) for x in (-0.05, 0.05, 0.15, 0.25, 0.35, 0.44)], 0.006, RED, side))
        lettering(rig, side_decal, "Kawasaki", (0.735, 0.227), 8.5, 0.048, EBONY, side, spacing=0.6)
        lettering(rig, side_decal, "ZX-", (1.15, 0.645), 4.0, 0.026, LIME, side, spacing=0.5, italic=0.4, wide=1.2)
        lettering(rig, side_decal, "10R", (1.212, 0.649), 4.0, 0.056, LIME, side, spacing=0.45, italic=0.4, wide=1.45)
        lettering(rig, side_decal, "Ninja", (1.205, 0.598), 9.0, 0.04, WHITE, side, spacing=0.35, italic=0.5)
        lettering(rig, tank_decal, "Kawasaki", (0.70, 0.922), 5.0, 0.024, EBONY, side, spacing=0.6)
        lettering(rig, tank_decal, "Racing Team", (0.712, 0.9), 5.0, 0.015, EBONY, side, spacing=0.6)

    rig.add(box(v(1.135, 0, 0.56), (0.035, 0.36, 0.40), "grille", rotation=Matrix.Rotation(math.radians(-14), 3, "Y")))
    rig.headlight(front_decal.polygon([(-0.03, 0.9), (0.03, 0.9), (0.042, 0.912), (-0.042, 0.912)], "lens_clear", 0, steps=4, lift=0.002))
    rig.add(face_decal.polygon([(-0.028, 0.676), (0.028, 0.676), (0.046, 0.787), (-0.046, 0.787)], "grille", 0, steps=4, lift=0.003))
    rig.add(disc(v(0.80, 0, TT(0.80) + 0.002), (0, 0, 1), 0.052, 0.006, BOLT, segments=24))
    rig.add(disc(v(0.80, 0, TT(0.80) + 0.006), (0, 0, 1), 0.038, 0.006, CASE, segments=20))

    for side in (-1, 1):
        housing = [(0.05, 0.714), (0.152, 0.728), (0.158, 0.768), (0.056, 0.762)]
        lens = [(0.064, 0.724), (0.14, 0.735), (0.145, 0.758), (0.07, 0.752)]
        rig.add(face_decal.polygon([(side * a, b) for a, b in housing], SMOKE, 0, steps=3, lift=0.003))
        rig.headlight(face_decal.polygon([(side * a, b) for a, b in lens], "lens_head", 0, steps=3, lift=0.005))

    rig.add(rod(steer.at_height(0.70), steer.at_height(0.96), 0.034, SATIN, segments=12))
    for side in (-1, 1):
        spar = [v(1.14, side * 0.07, 0.80), v(1.03, side * 0.145, 0.745), v(0.86, side * 0.163, 0.672), v(0.70, side * 0.16, 0.612), v(0.63, side * 0.152, 0.56)]
        rig.add(loft_path(spar, rounded_rect(0.045, 0.14, 0.016, 16), FRAME, per=3, up=UP))
        pivot_plate = [(0.53, 0.32), (0.66, 0.31), (0.70, 0.45), (0.69, 0.60), (0.61, 0.645), (0.545, 0.58), (0.52, 0.43)]
        rig.add(extrude_outline(pivot_plate, side * 0.128 - 0.02, side * 0.128 + 0.02, FRAME, round=0.008, count=28, smooth=True))
        rig.add(sweep([v(0.60, side * 0.10, 0.72), v(0.35, side * 0.095, 0.80), v(0.02, side * 0.075, 0.885)], 0.014, SATIN, segments=8, per=3))
        rig.add(sweep([v(0.60, side * 0.13, 0.58), v(0.35, side * 0.12, 0.66), v(0.12, side * 0.09, 0.78)], 0.012, SATIN, segments=8, per=3))

    engine(rig)
    exhaust(rig)
    swingarm(rig, ra)
    front_end(rig, steer, fa)
    controls(rig, steer)
    rear_details(rig, ra)

    grips = [v(1.086, side * 0.268, 0.849) for side in (-1, 1)]
    pegs = [v(0.42, side * 0.2, 0.36) for side in (-1, 1)]
    rig.rider(v(0.40, 0, 0.838), grips, pegs, outfit="sport", helmet="sport", lean=56.0, colors={"panel": LIME})
    return rig


def engine(rig):
    case = [(0.52, 0.30), (0.62, 0.24), (0.90, 0.215), (1.02, 0.25), (1.08, 0.36), (1.07, 0.50), (0.98, 0.60), (0.80, 0.64), (0.62, 0.62), (0.53, 0.48)]
    rig.add(extrude_outline(case, -0.125, 0.125, ENGINE, round=0.02, count=40, smooth=True))
    block = [(0.80, 0.58), (0.98, 0.56), (1.10, 0.74), (0.93, 0.80), (0.82, 0.70)]
    rig.add(extrude_outline(block, -0.17, 0.17, ENGINE, round=0.015, count=28, smooth=True))
    rig.add(cover(v(0.69, -0.148, 0.51), 0.082, 0.032, CASE, axis=(0, -1, 0), dome=0.5, segments=20))
    rig.add(cover(v(0.87, -0.148, 0.43), 0.066, 0.026, CASE, axis=(0, -1, 0), dome=0.5, segments=20))
    rig.add(cover(v(0.81, 0.148, 0.43), 0.078, 0.034, CASE, axis=(0, 1, 0), dome=0.5, segments=20))
    rig.add(cover(v(0.63, 0.148, 0.40), 0.055, 0.022, CASE, axis=(0, 1, 0), dome=0.4, segments=20))
    for k in range(8):
        a = 2 * math.pi * k / 8
        rig.add(disc(v(0.69 + math.cos(a) * 0.074, -0.172, 0.51 + math.sin(a) * 0.074), (0, 1, 0), 0.006, 0.006, BOLT, segments=6))


def exhaust(rig):
    for y in (-0.09, -0.03, 0.03, 0.09):
        rig.add(sweep([v(1.02, y, 0.68), v(1.10, y * 1.1, 0.57), v(1.11, y, 0.38), v(1.04, y * 0.6, 0.25), v(0.94, y * 0.3, 0.175)], 0.019, HEADER, segments=8, per=3))
    rig.add(sweep([v(0.97, 0, 0.17), v(0.72, -0.01, 0.158), v(0.48, -0.02, 0.17)], 0.03, HEADER, segments=14, per=3))
    box_rings = []
    for x, half, tall in ((0.53, 0.05, 0.03), (0.51, 0.09, 0.045), (0.39, 0.09, 0.048), (0.37, 0.06, 0.035)):
        box_rings.append(ring(v(x, -0.01, 0.205), LEFT, UP, rounded_rect(half * 2, tall * 2, 0.02, 20)))
    rig.add(loft(box_rings, HEADER, along=2))
    rig.add(sweep([v(0.40, -0.07, 0.23), v(0.33, -0.12, 0.30), v(0.25, -0.15, 0.37), v(0.215, -0.158, 0.395)], 0.03, EBONY, segments=12, per=4))
    front = v(0.215, -0.16, 0.397)
    rear = v(-0.155, -0.165, 0.565)
    axis = (rear - front).normalized()
    mid = front.lerp(rear, 0.5)
    can = rounded_rect(0.11, 0.135, 0.028, 24)
    small = rounded_rect(0.085, 0.1, 0.024, 24)
    rig.add(loft_path([front - axis * 0.03, front, mid, rear], [rounded_rect(0.06, 0.06, 0.028, 24), small, can, can], SILENCER, per=3, up=UP))
    rig.add(loft_path([rear, rear + axis * 0.012, rear + axis * 0.02], [can, [(p[0] * 0.9, p[1] * 0.9) for p in can], [(p[0] * 0.6, p[1] * 0.6) for p in can]], EBONY, per=1, up=UP))
    rig.add(rod(rear + axis * 0.012, rear + axis * 0.03, 0.022, HEADER, segments=12))


def swingarm(rig, ra):
    pivot_z = 0.424
    for side in (-1, 1):
        y = side * 0.125
        path = [v(0.60, y, pivot_z), v(0.45, y, 0.404), v(0.24, y, 0.362), v(0.0, y, ra.z), v(-0.035, y, ra.z - 0.004)]
        sections = [rounded_rect(0.052, 0.158, 0.016, 16), rounded_rect(0.052, 0.142, 0.016, 16), rounded_rect(0.05, 0.116, 0.015, 16), rounded_rect(0.046, 0.09, 0.014, 16), rounded_rect(0.044, 0.08, 0.014, 16)]
        rig.add(loft_path(path, sections, SATIN, per=3, up=UP))
        rig.add(disc(v(0.0, side * 0.152, ra.z), (0, 1, 0), 0.022, 0.012, BOLT, segments=12))
        rig.add(disc(v(0.58, side * 0.152, pivot_z), (0, 1, 0), 0.024, 0.01, BOLT, segments=12))
    rig.add(loft_path([v(0.54, -0.127, 0.37), v(0.40, -0.13, 0.268), v(0.22, -0.13, 0.252), v(0.06, -0.127, 0.282)], [rounded_rect(0.046, 0.06, 0.014, 16), rounded_rect(0.046, 0.055, 0.014, 16), rounded_rect(0.044, 0.05, 0.013, 16), rounded_rect(0.042, 0.05, 0.013, 16)], SATIN, per=3, up=UP))
    web = [(0.50, 0.33), (0.40, 0.29), (0.24, 0.285), (0.12, 0.31), (0.24, 0.33), (0.40, 0.355)]
    rig.add(extrude_outline(web, -0.131, -0.121, SATIN, round=0.003))
    rig.add(rod(v(0.53, -0.11, 0.41), v(0.53, 0.11, 0.41), 0.03, SATIN, segments=12))
    grid = []
    for k in range(9):
        a = math.radians(58 + (112 - 58) * k / 8)
        grid.append([v(ra.x + math.cos(a) * 0.352, -0.1 + 0.2 * j / 4, ra.z + math.sin(a) * 0.352) for j in range(5)])
    rig.add(shell(grid, 0.004, EBONY))
    rig.add(shock(v(0.50, 0, 0.47), v(0.66, 0, 0.525), body_r=0.02, spring_r=0.03, coils=6, body=SATIN, spring_material=SATIN))
    front_sprocket = v(0.665, 0.1, 0.385)
    rig.add(chain(v(0.0, 0.1, ra.z), 0.1, front_sprocket, 0.042, 0.1, detail="band"))
    rig.add(transformed(sprocket(17, 0.042, offset=0.1), Matrix.Translation(v(front_sprocket.x, 0, front_sprocket.z))))
    rig.add(caliper(ra, 0.11, -0.082, angle=300, span=0.07, height=0.042, width=0.045, material=CASE))


def front_end(rig, steer, fa):
    top = 0.965
    for side in (-1, 1):
        y = side * 0.105
        leg_top = steer.leg(top) + v(0, y, 0)
        axle = fa + v(0, y, 0)
        rig.add(fork_leg(leg_top, axle, stanchion=0.0215, slider=0.029, slider_len=0.25, usd=True, upper=EBONY, lower=TUBE, cap=SATIN))
        d = steer.direction
        n = v(math.cos(math.radians(RAKE)), 0, math.sin(math.radians(RAKE)))
        base = fa + v(0, y + side * 0.006, 0) + d * 0.09 + n * 0.034
        rig.add(rod(base, base + d * 0.19, 0.014, SATIN, segments=12))
        rig.add(rod(base + d * 0.06, base + d * 0.13, 0.0145, SHOWA, segments=12))
        rig.add(rod(base + d * 0.19, base + d * 0.21, 0.016, TUBE, segments=12))
        caliper_top = fa + v(-0.03, y - side * 0.03, 0.15)
        rig.add(sweep([caliper_top, caliper_top + v(0.02, side * 0.02, 0.1), steer.leg(0.66) + v(0.04, y + side * 0.03, 0), steer.leg(0.78) + v(0.03, y * 0.6, 0)], 0.0045, "rubber", segments=6, per=3))
        rig.add(caliper(fa, 0.165, side * 0.074, angle=152, span=0.105, height=0.05, width=0.05, material=BREMBO))
        rig.add(disc(fa + v(0, side * 0.137, 0), (0, 1, 0), 0.016, 0.01, BOLT, segments=10))
    damper_a = steer.at_height(0.73) + v(0.02, -0.07, 0)
    damper_b = v(1.03, -0.135, 0.735)
    rig.add(rod(damper_a, damper_b, 0.013, "caliper_gold", segments=10))
    rig.add(rod(damper_b, damper_b + (damper_b - damper_a).normalized() * 0.04, 0.008, TUBE, segments=8))
    for z, thickness in ((0.965, 0.026), (0.74, 0.034)):
        centre = steer.leg(z).lerp(steer.at_height(z), 0.45)
        rig.add(triple_clamp(centre, steer.direction, 0.105, SATIN, thickness=thickness, radius=0.036))
    for side in (-1, 1):
        cap = steer.leg(0.99) + v(0, side * 0.105, 0)
        rig.add(rod(cap - steer.direction * 0.02, cap, 0.022, BOLT, segments=10))


def controls(rig, steer):
    for side in (-1, 1):
        clamp = steer.leg(0.885) + v(0, side * 0.105, 0)
        inner = v(1.112, side * 0.2, 0.858)
        outer = v(1.062, side * 0.325, 0.84)
        rig.add(rod(clamp - steer.direction * 0.02, clamp + steer.direction * 0.02, 0.034, SATIN, segments=12))
        rig.add(sweep([clamp, clamp.lerp(inner, 0.5), inner], 0.011, SATIN, segments=8, per=2))
        rig.add(grip(inner, outer, radius=0.017, material="rubber", end=SATIN))
        rig.add(box(inner + v(0.005, side * 0.012, 0.004), (0.05, 0.035, 0.045), EBONY))
        rig.add(lever(inner + v(0.035, side * 0.02, 0.0), outer + v(0.07, side * 0.0, -0.008), material=SATIN))
    rig.add(sweep([v(1.13, -0.17, 0.89), v(1.13, -0.17, 0.935)], 0.017, "lens_smoke", segments=12, per=1))
    housing_rot = Matrix.Rotation(math.radians(36), 3, "Y")
    centre = v(1.205, 0, 0.985)
    rig.add(box(centre, (0.03, 0.18, 0.115), EBONY, rotation=housing_rot))
    rig.add(box(centre + housing_rot @ v(-0.016, 0, 0), (0.003, 0.13, 0.075), "gauge", rotation=housing_rot))
    for side in (-1, 1):
        base = v(1.40, side * 0.13, 0.935)
        head = v(1.405, side * 0.205, 1.0)
        rig.add(sweep([base, base.lerp(head, 0.5) + v(0.005, 0, 0.012), head], 0.009, EBONY, segments=8, per=3))
        rig.add(mirror_housing(v(1.375, side * 0.2, 1.008), side))


def mirror_housing(root, side):
    profile = [(0.0, -0.036), (0.05, -0.03), (0.095, -0.012), (0.098, 0.004), (0.06, 0.03), (0.0, 0.036)]
    bm = bmesh.new()
    rings = []
    for k, (y, scale, lift) in enumerate(((0.0, 0.9, -0.004), (0.02, 1.0, 0.0), (0.12, 1.0, 0.008), (0.165, 0.86, 0.012), (0.178, 0.6, 0.012))):
        pts = [(a * scale, b * scale + lift) for a, b in profile]
        rings.append(ring(root + v(0, side * y, 0), v(1, 0, 0), UP, pts))
    merge(bm, loft(rings, EBONY, along=1))
    glass = [(side * (y * 1.0), z) for y, z in ((0.012, -0.03), (0.165, -0.022), (0.17, 0.038), (0.014, 0.03))]
    merge(bm, plate([(a, b) for a, b in glass], "mirror", origin=root + v(-0.002, 0, 0), u=LEFT, w=UP, depth=0.002))
    strip = [(side * 0.03, -0.016), (side * 0.16, -0.006), (side * 0.16, 0.002), (side * 0.03, -0.008)]
    merge(bm, plate(strip, "lens_clear", origin=root + v(0.101, 0, 0), u=LEFT, w=UP, depth=0.006))
    return bm


def rear_details(rig, ra):
    for side in (-1, 1):
        peg = v(0.42, side * 0.2, 0.36)
        rig.add(rod(peg - v(0, side * 0.045, 0), peg + v(0, side * 0.04, 0), 0.011, HEEL, segments=8))
        heel = [(0.335, 0.47), (0.36, 0.43), (0.455, 0.405), (0.475, 0.44), (0.465, 0.535), (0.425, 0.565), (0.35, 0.55)]
        rig.add(extrude_outline(heel, side * 0.165 - 0.004, side * 0.165 + 0.004, HEEL, round=0.0015))
        for hole in ([(0.36, 0.475), (0.40, 0.455), (0.395, 0.50)], [(0.42, 0.45), (0.45, 0.44), (0.455, 0.49), (0.43, 0.505)], [(0.37, 0.525), (0.42, 0.52), (0.44, 0.545), (0.40, 0.55)]):
            rig.add(extrude_outline(hole, side * 0.165 - 0.0045, side * 0.165 + 0.0045, EBONY))
        rig.add(sweep([v(0.43, side * 0.16, 0.37), v(0.47, side * 0.15, 0.46), v(0.55, side * 0.14, 0.52)], 0.012, SATIN, segments=8, per=3))
        ppeg = v(0.157, side * 0.165, 0.61)
        rig.add(sweep([v(0.30, side * 0.12, 0.71), v(0.22, side * 0.135, 0.66), ppeg], 0.012, SATIN, segments=8, per=3))
        rig.add(rod(ppeg - v(0, side * 0.02, 0), ppeg + v(0, side * 0.055, 0), 0.01, HEEL, segments=8))
        rig.add(box(v(0.03, side * 0.098, 0.83), (0.035, 0.022, 0.09), SATIN))
        rig.add(disc(v(0.028, side * 0.112, 0.80), (0, 1, 0), 0.02, 0.008, "lens_tail", segments=16))
    rig.add(lever(v(0.43, 0.17, 0.375), v(0.57, 0.19, 0.37), material=SATIN))
    rig.add(lever(v(0.42, -0.17, 0.355), v(0.55, -0.19, 0.325), material=SATIN))
    plate_hanger(rig)
    rig.taillight(tail_lamp())


def plate_hanger(rig):
    arm = [v(-0.02, 0, 0.878), v(-0.12, 0, 0.868), v(-0.24, 0, 0.852), v(-0.31, 0, 0.838)]
    widths = [0.15, 0.14, 0.13, 0.13]
    rig.add(loft_path(arm, [rounded_rect(w, 0.034, 0.012, 16) for w in widths], SATIN, per=3, up=UP))
    rig.add(loft_path([v(-0.20, 0, 0.84), v(-0.27, 0, 0.82), v(-0.30, 0, 0.80)], [rounded_rect(0.1, 0.03, 0.01, 16)] * 3, SATIN, per=2, up=UP))
    tilt = math.radians(28)
    down = v(-math.sin(tilt), 0, -math.cos(tilt))
    face = v(-math.cos(tilt), 0, math.sin(tilt))
    top = v(-0.30, 0, 0.80)
    holder = [(-0.1, 0.0), (0.1, 0.0), (0.1, 0.152), (0.04, 0.182), (-0.04, 0.182), (-0.1, 0.152)]
    rig.add(plate(holder, SATIN, origin=top + face * 0.006, u=LEFT, w=down, depth=0.012, round=0.004))
    rig.add(plate([(-0.09, 0.012), (0.09, 0.012), (0.09, 0.142), (-0.09, 0.142)], "plate", origin=top + face * 0.008, u=LEFT, w=down, depth=0.002))
    rig.add(plate([(-0.032, 0.152), (0.032, 0.152), (0.028, 0.172), (-0.028, 0.172)], "lens_tail", origin=top + face * 0.01, u=LEFT, w=down, depth=0.004))
    for side in (-1, 1):
        stalk = v(-0.19, side * 0.065, 0.858)
        rig.add(box(stalk + v(0, side * 0.02, 0), (0.024, 0.04, 0.018), SATIN))
        rig.add(revolve([(0.0, 0.0), (0.011, 0.004), (0.013, 0.03), (0.0, 0.036)], "lens_amber", origin=stalk + v(0, side * 0.036, 0), axis=(0, side, 0), segments=10))

