import math

from mathutils import Vector

from bikekit import (
    LEFT,
    UP,
    Rig,
    caliper,
    chain_path,
    disc,
    dot,
    ellipse,
    extrude_outline,
    finned,
    grip,
    indicator,
    lever,
    loft,
    loft_path,
    merge,
    muffler,
    outline,
    plate,
    register_material,
    resample,
    revolve,
    ring,
    rod,
    rounded_rect,
    shell,
    shock,
    sweep,
    triple_clamp,
    v,
)

PAINT = "#2a5a9e"

WHEELBASE = 1.5
RAKE = 27.6
TRAIL = 0.119

ENGINE = register_material("supermeteor650_engine", "#1b1c1e", roughness=0.42, metallic=0.45)
FIN = register_material("supermeteor650_fin", "#6f7478", roughness=0.4, metallic=0.85)
ALLOY = register_material("supermeteor650_alloy", "#b7babc", roughness=0.3, metallic=0.9)
RIM = register_material("supermeteor650_rim", "#222427", roughness=0.62, metallic=0.25)
SEAT = register_material("supermeteor650_seat", "#151515", roughness=0.66, metallic=0.0)
STITCH = register_material("supermeteor650_stitch", "#7d7d78", roughness=0.7, metallic=0.0)
DECAL = register_material("supermeteor650_decal", "#aab1b6", roughness=0.35, metallic=0.55)
GLOSS = register_material("supermeteor650_gloss_black", "#0e0f10", roughness=0.15, metallic=0.3)
DARK = register_material("supermeteor650_dark", "#0c0d0e", roughness=0.4, metallic=0.2)
STEEL = register_material("supermeteor650_steel", "#c9cbcc", roughness=0.25, metallic=0.95)
BOLT = register_material("supermeteor650_bolt", "#2e3134", roughness=0.45, metallic=0.6)
CAN = register_material("supermeteor650_can", "#b4babf", roughness=0.18, metallic=1.0)
ROTOR = register_material("supermeteor650_rotor", "#9a9ea2", roughness=0.42, metallic=0.85)
COOLER = register_material("supermeteor650_cooler", "#141517", roughness=0.55, metallic=0.3)


def interp(table, x):
    if x <= table[0][0]:
        return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            t = t * t * (3 - 2 * t)
            return y0 + (y1 - y0) * t
    return table[-1][1]


def side_plate(points, inner, side, depth, material, round=0.0, count=None, smooth=False):
    y0 = inner if side > 0 else -inner - depth
    return plate(points, material, origin=(0, y0, 0), u=(1, 0, 0), w=(0, 0, 1), depth=depth, round=round, count=count, smooth=smooth)


def pillow(points, inner, depth, side, material, count=36, scales=((0.0, 1.0), (0.4, 0.985), (0.7, 0.94), (0.88, 0.84), (1.0, 0.6))):
    shape = outline([Vector(p) for p in points], count, True)
    centre = sum(shape, Vector((0, 0))) / len(shape)
    rings = []
    for t, scale in scales:
        y = side * (inner + depth * t)
        rings.append([v(centre.x + (p.x - centre.x) * scale, y, centre.y + (p.y - centre.y) * scale) for p in shape])
    if side < 0:
        rings = [list(reversed(r)) for r in rings]
    return loft(rings, material)


def rounded_box(centre, sx, sy, sz, material, r=0.008):
    rings = []
    for h in (-sz / 2, -sz / 2 + r * 0.7, sz / 2 - r * 0.7, sz / 2):
        shrink = r * 0.9 if abs(abs(h) - sz / 2) < 1e-9 else 0.0
        rings.append(ring(centre + v(0, 0, h), LEFT, v(1, 0, 0), rounded_rect(sy - shrink, sx - shrink, r, 16)))
    return loft(rings, material)


TANK_TOP = [(0.545, 0.775), (0.57, 0.81), (0.64, 0.87), (0.73, 0.93), (0.82, 0.963), (0.9, 0.978), (0.98, 0.978), (1.04, 0.973), (1.08, 0.962), (1.105, 0.943), (1.122, 0.91), (1.135, 0.862)]
TANK_BOTTOM = [(0.545, 0.752), (0.62, 0.742), (0.8, 0.745), (0.98, 0.765), (1.07, 0.778), (1.135, 0.8)]
TANK_HALF = [(0.545, 0.05), (0.585, 0.105), (0.66, 0.148), (0.76, 0.174), (0.88, 0.184), (0.98, 0.18), (1.04, 0.168), (1.09, 0.142), (1.12, 0.105), (1.135, 0.045)]
TANK_N = 2.6


def tank_frame(x):
    top = interp(TANK_TOP, x)
    bottom = interp(TANK_BOTTOM, x)
    half = interp(TANK_HALF, x)
    mid = bottom + (top - bottom) * 0.4
    return top, bottom, half, mid


def tank_section(x, count=32):
    top, bottom, half, mid = tank_frame(x)
    points = []
    for p in ellipse(half, top - mid, mid - bottom, n=TANK_N, count=count):
        h = (p.y + (mid - bottom)) / (top - bottom)
        tuck = 1 - 0.3 * max(0.0, 0.3 - h) / 0.3
        points.append(Vector((p.x * tuck, p.y + mid)))
    return points


def tank_y(x, z):
    top, bottom, half, mid = tank_frame(x)
    t = (z - mid) / ((top - mid) if z >= mid else (mid - bottom))
    t = min(0.999, abs(t))
    h = (z - bottom) / (top - bottom)
    tuck = 1 - 0.3 * max(0.0, 0.3 - h) / 0.3
    return half * (1 - t ** TANK_N) ** (1 / TANK_N) * tuck


def build_tank(rig):
    stations = [0.545 + (1.06 - 0.545) * k / 12 for k in range(13)] + [1.08, 1.096, 1.109, 1.12, 1.128, 1.135]
    rings = [[v(x, p.x, p.y) for p in tank_section(x)] for x in stations]
    rig.add(loft(rings, "body", along=2))
    cap = v(0.93, 0.0, 0.973)
    rig.add(revolve([(0.0, -0.01), (0.038, -0.01), (0.038, 0.004), (0.034, 0.011), (0.0, 0.014)], "chrome", origin=cap, axis=(0.04, 0, 1), segments=20, per=1))
    for side in (-1, 1):
        rig.add(badge(side))
    rig.add(extrude_outline([(0.56, 0.74), (1.1, 0.79), (1.1, 0.75), (0.6, 0.71)], -0.06, 0.06, "frame_black", round=0.01))
    rig.add(rounded_box(v(1.0, 0, 0.715), 0.16, 0.12, 0.07, ENGINE, r=0.012))
    for side in (-1, 1):
        rig.add(rod(v(0.97, side * 0.05, 0.68), v(1.0, side * 0.075, 0.62), 0.016, ENGINE, segments=10))


def surface_point(x, z, side, lift):
    return v(x, side * (tank_y(x, z) + lift), z)


def badge(side):
    cx, cz = 0.968, 0.885
    normal = (surface_point(cx, cz, side, 0.0) - v(cx, 0, cz - 0.03)).normalized()
    centre = surface_point(cx, cz, side, 0.0)
    bm = revolve([(0.0, 0.011), (0.03, 0.009), (0.036, 0.004), (0.037, -0.006), (0.0, -0.006)], "chrome", origin=centre, axis=normal, segments=24, per=1)
    merge(bm, disc(centre + normal * 0.011, normal, 0.027, 0.0015, DARK, segments=20))
    merge(bm, disc(centre + normal * 0.0122, normal, 0.017, 0.0012, "chrome", segments=16))
    for k, (dz, r0) in enumerate(((0.012, 0.0055), (-0.004, 0.0045))):
        points = []
        for s in range(7):
            t = s / 6
            x = cx - 0.03 - 0.17 * t
            z = cz + dz + 0.05 * t ** 1.3 - 0.004 * k * t
            points.append(surface_point(x, z, side, 0.002))
        bm_wing = sweep(points, [r0, r0 * 0.9, r0 * 0.75, r0 * 0.6, r0 * 0.45, r0 * 0.32, r0 * 0.2], "chrome", segments=6, per=2)
        merge(bm, bm_wing)
    return bm


def build_seat(rig):
    def top(x):
        return interp([(0.185, 0.798), (0.22, 0.79), (0.27, 0.765), (0.33, 0.748), (0.4, 0.75), (0.47, 0.762), (0.535, 0.785), (0.565, 0.792)], x)

    def half(x):
        return interp([(0.185, 0.12), (0.22, 0.17), (0.3, 0.185), (0.4, 0.17), (0.48, 0.12), (0.54, 0.075), (0.565, 0.05)], x)

    xs = [0.185 + (0.565 - 0.185) * k / 16 for k in range(17)]
    rings = []
    for x in xs:
        t = top(x)
        rings.append(ring(v(x, 0, t - 0.04), LEFT, UP, ellipse(half(x), 0.04, max(0.03, t - 0.04 - 0.67), n=3.2, count=24)))
    rig.add(loft(rings, SEAT, along=1))
    for side in (-1, 1):
        points = [v(x, side * (half(x) * 0.9), top(x) - 0.012) for x in xs[2:-2]]
        rig.add(sweep(points, 0.0022, STITCH, segments=4, per=2))
    def ptop(x):
        return interp([(-0.115, 0.805), (-0.095, 0.828), (-0.05, 0.836), (0.1, 0.836), (0.18, 0.83), (0.215, 0.81)], x)

    def phalf(x):
        return interp([(-0.115, 0.05), (-0.095, 0.095), (-0.05, 0.11), (0.1, 0.12), (0.18, 0.12), (0.215, 0.09)], x)

    pxs = [-0.115 + (0.215 + 0.115) * k / 10 for k in range(11)]
    rings = []
    for x in pxs:
        t = ptop(x)
        rings.append(ring(v(x, 0, t - 0.03), LEFT, UP, ellipse(phalf(x), 0.03, 0.035, n=3.4, count=24)))
    rig.add(loft(rings, SEAT, along=1))
    for x in (-0.06, 0.16):
        rig.add(sweep([v(x, -0.115, 0.83), v(x, 0.0, 0.839), v(x, 0.115, 0.83)], 0.002, STITCH, segments=4, per=2))


def build_frame(rig, steer):
    head_top = steer.at_height(0.985)
    head_low = steer.at_height(0.785)
    rig.add(sweep([head_low - steer.direction * 0.02, head_top + steer.direction * 0.01], 0.033, "frame_black", per=1, segments=16))
    spine = [steer.at_height(0.93) + v(-0.02, 0, -0.01), v(0.98, 0, 0.79), v(0.76, 0, 0.73), v(0.56, 0, 0.695)]
    rig.add(sweep(spine, 0.026, "frame_black", per=4))
    for side in (-1, 1):
        y = side * 0.1
        down = [head_low + v(-0.005, side * 0.035, 0.0), v(1.1, side * 0.07, 0.66), v(1.075, side * 0.09, 0.45), v(1.05, y, 0.26), v(1.0, y, 0.165), v(0.9, y, 0.14), v(0.65, y, 0.14), v(0.53, y, 0.19), v(0.5, y, 0.3)]
        rig.add(sweep(down, 0.017, "frame_black", per=3, segments=10))
        rear_post = [v(0.62, y, 0.165), v(0.55, y, 0.27), v(0.45, side * 0.105, 0.4), v(0.33, side * 0.11, 0.53), v(0.25, side * 0.112, 0.64), v(0.2, side * 0.112, 0.67)]
        rig.add(sweep(rear_post, 0.019, "frame_black", per=3, segments=10))
        rail = [v(0.56, side * 0.085, 0.695), v(0.4, side * 0.1, 0.675), v(0.2, side * 0.112, 0.67), v(0.0, side * 0.112, 0.675), v(-0.12, side * 0.105, 0.69)]
        rig.add(sweep(rail, 0.014, "frame_black", per=3, segments=10))
        stay = [v(0.6, side * 0.085, 0.71), v(0.585, side * 0.1, 0.62), v(0.575, side * 0.105, 0.45), v(0.56, side * 0.105, 0.3)]
        rig.add(sweep(stay, 0.017, "frame_black", per=2, segments=10))
        rig.add(side_plate([(0.48, 0.33), (0.6, 0.31), (0.61, 0.42), (0.52, 0.44)], 0.103, side, 0.01, "frame_black", round=0.003))
        loop = [v(0.25, side * 0.125, 0.665), v(0.17, side * 0.13, 0.645), v(0.12, side * 0.132, 0.6), v(0.11, side * 0.13, 0.55)]
        rig.add(sweep(loop, 0.012, "frame_black", per=3, segments=8))
    rig.add(sweep([v(0.565, -0.1, 0.33), v(0.565, 0.1, 0.33)], 0.015, "frame_black", per=1))
    rig.add(sweep([v(0.56, -0.07, 0.7), v(0.56, 0.07, 0.7)], 0.014, "frame_black", per=1))
    rig.add(sweep([v(-0.11, -0.105, 0.69), v(-0.11, 0.105, 0.69)], 0.012, "frame_black", per=1))


def build_side_panels(rig):
    shape = [(0.268, 0.52), (0.29, 0.552), (0.33, 0.578), (0.41, 0.61), (0.5, 0.626), (0.548, 0.627), (0.565, 0.6), (0.566, 0.5), (0.556, 0.432), (0.53, 0.408), (0.44, 0.412), (0.36, 0.435), (0.3, 0.47), (0.272, 0.5)]
    for side in (-1, 1):
        rig.add(side_plate(shape, 0.1, side, 0.032, "body", round=0.012, count=44, smooth=True))
        rig.add(panel_lettering(side, 0.1322))
    rig.add(extrude_outline([(0.29, 0.6), (0.55, 0.63), (0.55, 0.44), (0.32, 0.47)], -0.1, 0.1, ENGINE, round=0.015))


GLYPHS = {
    "6": [[(0.62, 1.0), (0.12, 1.0), (0.0, 0.88), (0.0, 0.12), (0.12, 0.0), (0.5, 0.0), (0.62, 0.12), (0.62, 0.43), (0.5, 0.55), (0.0, 0.55)]],
    "5": [[(0.62, 1.0), (0.0, 1.0), (0.0, 0.55), (0.5, 0.55), (0.62, 0.43), (0.62, 0.12), (0.5, 0.0), (0.0, 0.0)]],
    "0": [[(0.12, 0.0), (0.5, 0.0), (0.62, 0.12), (0.62, 0.88), (0.5, 1.0), (0.12, 1.0), (0.0, 0.88), (0.0, 0.12), (0.12, 0.0)]],
}


def stroke_quads(points, width):
    quads = []
    for a, b in zip(points, points[1:]):
        a = Vector(a)
        b = Vector(b)
        d = (b - a).normalized()
        n = Vector((-d.y, d.x)) * (width / 2)
        a = a - d * (width / 2)
        b = b + d * (width / 2)
        quads.append([tuple(a + n), tuple(a - n), tuple(b - n), tuple(b + n)])
    return quads


def panel_lettering(side, inner):
    bm = None
    x_start = 0.39
    mirror_sum = 0.848
    base = 0.468
    height = 0.064
    slant = 0.26
    advance = 0.049

    def place(u, w):
        x = x_start + u + slant * (w - base)
        if side > 0:
            x = mirror_sum - x
        return (x, w)

    def put(quad, depth, material):
        nonlocal bm
        part = side_plate([place(u, w) for u, w in quad], inner, side, depth, material)
        if bm is None:
            bm = part
        else:
            merge(bm, part)

    for k, ch in enumerate("650"):
        for stroke in GLYPHS[ch]:
            pts = [(k * advance + px * height * 0.62, base + py * height) for px, py in stroke]
            for quad in stroke_quads(pts, 0.012):
                put(quad, 0.0014, DECAL)
    script_top = base + height - 0.004
    for k in range(10):
        u0 = -0.092 + k * 0.0085
        w0 = script_top - 0.014
        put([(u0, w0), (u0 + 0.0062, w0), (u0 + 0.0062 + slant * 0.012, w0 + 0.012), (u0 + slant * 0.012, w0 + 0.012)], 0.0012, DECAL)
    put([(-0.098, base + 0.03), (-0.004, base + 0.035), (-0.004, base + 0.038), (-0.092, base + 0.0345)], 0.0012, DECAL)
    return bm


def build_engine(rig):
    case = [(0.53, 0.4), (0.56, 0.46), (0.64, 0.49), (0.76, 0.5), (0.9, 0.495), (0.96, 0.45), (0.975, 0.32), (0.955, 0.22), (0.9, 0.175), (0.68, 0.168), (0.58, 0.19), (0.535, 0.27)]
    rig.add(extrude_outline(case, -0.14, 0.14, ENGINE, round=0.02, count=40, smooth=True))
    clutch = [(0.565, 0.4), (0.6, 0.452), (0.68, 0.475), (0.8, 0.472), (0.895, 0.452), (0.935, 0.385), (0.932, 0.285), (0.885, 0.222), (0.76, 0.2), (0.64, 0.208), (0.582, 0.262)]
    rig.add(pillow(clutch, 0.138, 0.055, -1, ENGINE))
    logo = v(0.69, -0.196, 0.35)
    rig.add(revolve([(0.0, 0.0), (0.07, 0.0), (0.072, 0.004), (0.066, 0.008), (0.0, 0.009)], ALLOY, origin=logo, axis=(0, -1, 0), segments=32, per=1))
    rig.add(disc(logo + v(0, -0.009, 0), (0, -1, 0), 0.058, 0.0016, ENGINE, segments=28))
    rig.add(disc(logo + v(0, -0.0105, 0), (0, -1, 0), 0.05, 0.0014, ALLOY, segments=24))
    rig.add(disc(logo + v(0, -0.0118, 0), (0, -1, 0), 0.044, 0.0012, ENGINE, segments=24))
    lx, lz = logo.x, logo.z
    for k, (dz, reach) in enumerate(((0.016, 0.04), (0.004, 0.036), (-0.008, 0.03))):
        for sx in (-1, 1):
            rig.add(side_plate([(lx + sx * 0.012, lz + dz), (lx + sx * reach, lz + dz + 0.002), (lx + sx * (reach - 0.006), lz + dz + 0.008), (lx + sx * 0.012, lz + dz + 0.008)], 0.2085, -1, 0.0012, ALLOY))
    rig.add(side_plate([(lx - 0.013, lz - 0.026), (lx + 0.013, lz - 0.026), (lx + 0.013, lz + 0.03), (lx - 0.013, lz + 0.03)], 0.2085, -1, 0.0012, ALLOY))
    for x, z in ((0.59, 0.3), (0.61, 0.425), (0.7, 0.458), (0.82, 0.456), (0.905, 0.41), (0.915, 0.29), (0.86, 0.228), (0.72, 0.215), (0.63, 0.23)):
        rig.add(disc(v(x, -0.186, z), (0, -1, 0), 0.0055, 0.006, BOLT, segments=8))
    left = [(0.6, 0.46), (0.72, 0.495), (0.86, 0.49), (0.93, 0.44), (0.95, 0.32), (0.92, 0.23), (0.83, 0.2), (0.7, 0.2), (0.62, 0.25), (0.595, 0.35)]
    rig.add(pillow(left, 0.138, 0.04, 1, ENGINE))
    alt = v(0.85, 0.178, 0.35)
    rig.add(revolve([(0.0, 0.0), (0.085, 0.0), (0.088, 0.01), (0.08, 0.018), (0.0, 0.022)], ENGINE, origin=alt, axis=(0, 1, 0), segments=32, per=1))
    rig.add(disc(alt + v(0, 0.022, 0), (0, 1, 0), 0.05, 0.002, ALLOY, segments=24))
    rig.add(disc(alt + v(0, 0.0235, 0), (0, 1, 0), 0.037, 0.0015, ENGINE, segments=20))
    sprocket_cover = [(0.5, 0.43), (0.6, 0.45), (0.64, 0.36), (0.6, 0.26), (0.5, 0.28)]
    rig.add(extrude_outline(sprocket_cover, 0.12, 0.165, ENGINE, round=0.012, count=24, smooth=True))
    tilt = math.radians(8)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    fwd = v(math.cos(tilt), 0, -math.sin(tilt))
    base = v(0.83, 0, 0.47)
    rig.add(finned(base, axis, 0.165, (0.085, 0.13), (0.122, 0.168), 11, ENGINE, FIN, shape="square", corner=0.2, pitch_ratio=0.2, count=16))
    head = base + axis * 0.165
    rig.add(finned(head, axis, 0.07, (0.09, 0.14), (0.122, 0.172), 5, ENGINE, FIN, shape="square", corner=0.2, pitch_ratio=0.22, taper=0.97, count=20))
    rocker = head + axis * 0.07
    stations = ((0.0, 0.11, 0.165, 0.03), (0.022, 0.11, 0.165, 0.03), (0.042, 0.1, 0.155, 0.03), (0.052, 0.08, 0.13, 0.025))
    rig.add(loft([ring(rocker + axis * h, fwd, LEFT, rounded_rect(2 * hx, 2 * hy, r, 24)) for h, hx, hy, r in stations], ENGINE, along=1))
    for side in (-1, 1):
        rig.add(rod(rocker + axis * 0.04 + v(0.02, side * 0.07, 0), rocker + axis * 0.06 + v(0.04, side * 0.07, 0), 0.009, "rubber", segments=8))
        tb = v(0.67, side * 0.1, 0.655)
        rig.add(side_plate([(0.61, 0.615), (0.725, 0.61), (0.735, 0.7), (0.62, 0.705)], 0.085, side, 0.065, "chrome", round=0.014))
        for dz in (0.635, 0.672):
            rig.add(side_plate([(0.635, dz), (0.705, dz), (0.705, dz + 0.012), (0.635, dz + 0.012)], 0.15, side, 0.0015, DARK))
        rig.add(rod(tb + v(0.06, -side * 0.01, 0), tb + v(0.1, -side * 0.03, -0.01), 0.022, ENGINE, segments=12))
    rig.add(extrude_outline([(0.62, 0.17), (0.92, 0.17), (0.9, 0.15), (0.65, 0.15)], -0.1, 0.1, ENGINE, round=0.006))
    build_cooler(rig)
    return head + axis * 0.03


def build_cooler(rig):
    up = v(0, 0, 1)
    fwd = v(1, 0, 0)
    bottom = v(1.14, 0, 0.52)
    width = 0.2
    height = 0.18
    depth = 0.036
    centre = bottom + up * (height / 2)
    rig.add(rounded_box(centre, depth, width + 0.024, height + 0.02, COOLER, r=0.007))
    for k in range(4):
        y = (k - 1.5) * width / 3.2
        rig.add(rod(bottom + v(0, y, 0) + fwd * (depth / 2 + 0.001), bottom + v(0, y, 0) + fwd * (depth / 2 + 0.001) + up * height, 0.0025, "frame_black", segments=6))
    fins = 13
    for k in range(fins):
        h = (k + 0.5) * height / fins
        p = bottom + up * h + fwd * (depth / 2 + 0.002)
        rig.add(plate([(-width / 2, -0.0022), (width / 2, -0.0022), (width / 2, 0.0022), (-width / 2, 0.0022)], FIN, origin=p, u=(0, 1, 0), w=up, depth=0.003))
    for side in (-1, 1):
        rig.add(rod(centre + v(-0.01, side * (width / 2 + 0.012), 0.06), v(1.07, side * 0.08, 0.66), 0.006, "frame_black", segments=6))
        rig.add(sweep([bottom + v(-0.01, side * 0.07, 0.01), v(1.05, side * 0.1, 0.46), v(1.0, side * 0.12, 0.43), v(0.96, side * 0.14, 0.42)], 0.0065, "rubber", segments=6))


def build_exhaust(rig):
    for side in (-1, 1):
        header = [
            v(0.965, side * 0.06, 0.6),
            v(1.03, side * 0.075, 0.585),
            v(1.09, side * 0.1, 0.545),
            v(1.115, side * 0.115, 0.46),
            v(1.11, side * 0.125, 0.34),
            v(1.085, side * 0.13, 0.24),
            v(1.03, side * 0.14, 0.175),
            v(0.93, side * 0.15, 0.155),
            v(0.75, side * 0.155, 0.16),
            v(0.58, side * 0.16, 0.18),
            v(0.45, side * 0.168, 0.2),
            v(0.36, side * 0.178, 0.212),
            v(0.3, side * 0.182, 0.222),
        ]
        rig.add(sweep(header, 0.02, "chrome", segments=10, per=3))
        start = v(0.31, side * 0.182, 0.228)
        end = v(-0.27, side * 0.19, 0.282)
        direction = (end - start).normalized()
        length = (end - start).length
        profile = [(0.0, 0.021), (0.025, 0.024), (0.075, 0.041), (0.1, 0.043), (0.385, 0.043), (0.395, 0.047), (0.415, 0.049), (0.94, 0.049), (0.965, 0.047), (0.982, 0.04), (0.993, 0.03), (1.0, 0.018)]
        rig.add(muffler(start, end, profile, CAN, end_cap=STEEL, segments=26, per=1))
        rig.add(revolve([(0.0, 0.0), (0.021, 0.0), (0.042, 0.05), (0.0, 0.05)], "chrome", origin=start, axis=direction, segments=24))
        rig.add(revolve([(0.0494, 0.0), (0.0508, 0.003), (0.0508, 0.011), (0.0494, 0.014)], STEEL, origin=start + direction * (0.4 * length), axis=direction, segments=32))
        shield_a = start + direction * 0.12
        shield_b = start + direction * 0.36
        rig.add(sweep([shield_a + v(0, side * 0.042, 0.024), shield_b + v(0, side * 0.047, 0.0)], 0.003, STEEL, segments=6, per=1))
        rig.add(sweep([v(0.06, side * 0.135, 0.38), v(0.05, side * 0.165, 0.31), v(0.05, side * 0.175, 0.29)], 0.008, "frame_black", per=2))
    rig.add(sweep([v(1.02, -0.14, 0.17), v(1.02, 0.14, 0.17)], 0.013, "chrome", per=1))
    rig.add(side_plate([(0.6, 0.148), (0.86, 0.142), (0.865, 0.176), (0.6, 0.182)], 0.17, -1, 0.006, "chrome", round=0.002))
    for x in (0.64, 0.82):
        rig.add(disc(v(x, -0.178, 0.162), (0, -1, 0), 0.007, 0.006, BOLT, segments=8))


def build_fork(rig, steer):
    top_z = 0.955
    low_z = 0.8
    d = steer.direction
    for side in (-1, 1):
        y = side * 0.105
        top = steer.leg(top_z + 0.03) + v(0, y, 0)
        axle = rig.front_axle + v(0, y, 0)
        joint = axle + d * 0.3
        rig.add(revolve([(0.0, 0.0), (0.026, 0.0), (0.03, 0.012), (0.03, (top - joint).length), (0.024, (top - joint).length + 0.01), (0.0, (top - joint).length + 0.012)], "frame_black", origin=joint, axis=d, segments=16))
        rig.add(rod(axle + d * 0.04, joint + d * 0.01, 0.0215, STEEL, segments=16, caps=False))
        rig.add(revolve([(0.0, -0.03), (0.027, -0.03), (0.03, 0.0), (0.026, 0.06), (0.023, 0.09), (0.0, 0.09)], "frame_black", origin=axle, axis=d, segments=14))
        rig.add(rod(axle + v(0, side * 0.0, 0), axle + v(0, side * 0.022, 0), 0.012, STEEL, segments=10))
        bracket = [axle + d * 0.1 + v(0.035, side * 0.02, 0), axle + d * 0.17 + v(0.06, side * 0.025, 0), axle + d * 0.24 + v(0.09, side * 0.02, 0)]
        rig.add(sweep(bracket, [0.012, 0.011, 0.009], ALLOY, segments=8, per=2))
        refl = axle + d * 0.37 + v(0.03, 0, 0)
        rig.add(plate([(-0.008, -0.03), (0.008, -0.03), (0.008, 0.03), (-0.008, 0.03)], "lens_amber", origin=refl + v(0, side * 0.0, 0), u=(0, 1, 0), w=d, depth=0.004, round=0.002))
    for z, t in ((top_z, 0.032), (low_z, 0.036)):
        centre = steer.leg(z).lerp(steer.at_height(z), 0.5)
        rig.add(triple_clamp(centre, d, 0.105, ALLOY, thickness=t, radius=0.032, stem=0.03))
    rig.add(caliper(rig.front_axle, 0.16, -0.073, angle=165, span=0.09, height=0.05, width=0.05, material="frame_black"))
    return steer.leg(top_z).lerp(steer.at_height(top_z), 0.5)


def profile_shell(points, centre, width, drop, cols, power, per):
    path = resample([Vector((p[0], p[1])) for p in points], (len(points) - 1) * per + 1, loop=False, smooth=True)
    grid = []
    for p in path:
        inward = (Vector((centre.x, centre.z)) - p).normalized()
        row = []
        for j in range(cols):
            s = (j - (cols - 1) / 2) / ((cols - 1) / 2)
            q = p + inward * drop * abs(s) ** power
            yy = s * width / 2 * (1 - 0.15 * abs(s) ** 6)
            row.append(v(q.x, yy, q.y))
        grid.append(row)
    return grid


def build_fenders(rig):
    def arc(centre, radius, a0, a1, width, steps, drop, cols=9, power=2.0):
        grid = []
        for k in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * k / steps)
            row = []
            for j in range(cols):
                s = (j - (cols - 1) / 2) / ((cols - 1) / 2)
                r = radius - drop * abs(s) ** power
                yy = s * width / 2 * (1 - 0.15 * abs(s) ** 6)
                row.append(v(centre.x + math.cos(a) * r, yy, centre.z + math.sin(a) * r))
            grid.append(row)
        return grid

    fa = rig.front_axle
    rig.add(shell(arc(fa, 0.37, 52, 172, 0.15, 20, 0.05, power=3.0), 0.004, "body"))
    ra = rig.rear_axle
    rig.add(shell(profile_shell([(0.28, 0.6), (0.2, 0.69), (0.08, 0.742), (-0.06, 0.748), (-0.19, 0.728), (-0.28, 0.69), (-0.35, 0.6), (-0.395, 0.48), (-0.41, 0.39)], ra, 0.255, 0.1, 11, 4.0, 3), 0.005, "body"))
    for side in (-1, 1):
        for x, z in ((-0.05, 0.69), (-0.2, 0.62), (0.17, 0.68)):
            rig.add(disc(v(x, side * 0.124, z), (0, side, 0), 0.008, 0.006, STEEL, segments=8))


def build_tail(rig):
    ra = rig.rear_axle
    lamp = v(-0.335, 0, 0.73)
    face = Vector((-1, 0, 0))
    rig.add(revolve([(0.0, -0.068), (0.026, -0.066), (0.042, -0.045), (0.049, -0.02), (0.05, 0.0)], "body", origin=lamp, axis=face, segments=28, per=1))
    rig.add(revolve([(0.043, 0.0), (0.052, 0.0), (0.0545, 0.007), (0.05, 0.013), (0.043, 0.01)], "chrome", origin=lamp, axis=face, segments=28))
    rig.taillight(revolve([(0.0, 0.017), (0.026, 0.015), (0.04, 0.009), (0.044, 0.0), (0.0, 0.0)], "lens_tail", origin=lamp, axis=face, segments=28, per=1))
    rig.add(sweep([v(-0.255, 0, 0.705), v(-0.285, 0, 0.712), v(-0.29, 0, 0.72)], 0.014, "body", segments=10, per=2))
    mount = v(-0.33, 0, 0.53)
    rig.add(sweep([ra + v(-0.24, 0, 0.27), mount + v(0.02, 0, 0.0), mount + v(-0.04, 0, -0.08)], 0.012, "frame_black", per=2))
    rig.add(sweep([v(-0.36, -0.14, 0.535), v(-0.36, 0.14, 0.535)], 0.009, "frame_black", per=1))
    for side in (-1, 1):
        rig.add(indicator(v(-0.36, side * 0.12, 0.535), v(-0.375, side * 0.135, 0.535), radius=0.02, stalk="frame_black"))
        rig.add(revolve([(0.0, 0.0), (0.02, 0.0), (0.022, 0.006), (0.016, 0.014), (0.0, 0.016)], "lens_amber", origin=v(-0.395, side * 0.135, 0.535), axis=(-1, 0, 0), segments=14, per=1))
    plate_origin = v(-0.435, 0, 0.475)
    dirv = Vector((-0.2, 0, -1)).normalized()
    rig.add(plate([(-0.095, 0.0), (0.095, 0.0), (0.095, 0.115), (-0.095, 0.115)], "frame_black", origin=plate_origin, u=(0, 1, 0), w=dirv, depth=0.005, round=0.002))
    rig.add(disc(plate_origin + dirv * 0.055 + Vector((-1, 0, 0.2)).normalized() * 0.0035, Vector((-1, 0, 0.2)), 0.028, 0.002, ALLOY, segments=20))
    rig.add(disc(plate_origin + dirv * 0.055 + Vector((-1, 0, 0.2)).normalized() * 0.0045, Vector((-1, 0, 0.2)), 0.022, 0.002, GLOSS, segments=20))
    rig.add(plate([(-0.025, 0.0), (0.025, 0.0), (0.025, 0.014), (-0.025, 0.014)], "lens_tail", origin=plate_origin + v(-0.028, 0, -0.13), u=(0, 1, 0), w=(1, 0, 0), depth=0.004))
    rig.add(sweep([v(-0.37, 0, 0.53), v(-0.43, 0, 0.48)], 0.01, "frame_black", per=1))


def build_cockpit(rig, steer, clamp):
    d = steer.direction
    grips = []
    for side in (-1, 1):
        base = clamp + v(-0.012, side * 0.04, 0.0)
        rig.add(rod(base, base + d * 0.06, 0.014, ALLOY, segments=10))
    mount = clamp + d * 0.062 + v(-0.012, 0, 0)
    bar = []
    for side in (-1, 1):
        bar.append([
            mount + v(0.0, side * 0.04, 0.0),
            mount + v(-0.01, side * 0.12, 0.012),
            mount + v(-0.06, side * 0.195, 0.045),
            mount + v(-0.13, side * 0.25, 0.07),
            mount + v(-0.2, side * 0.28, 0.075),
            mount + v(-0.224, side * 0.315, 0.073),
        ])
    path = list(reversed(bar[0])) + bar[1][1:]
    rig.add(sweep(path, 0.0115, "chrome", segments=12, per=4))
    rig.add(rounded_box(mount + v(0.0, 0, 0.008), 0.045, 0.11, 0.03, ALLOY, r=0.01))
    for side in (-1, 1):
        inner = mount + v(-0.222, side * 0.318, 0.073)
        outer = mount + v(-0.232, side * 0.43, 0.072)
        rig.add(grip(inner, outer, radius=0.0175, material="rubber", end="chrome"))
        grips.append(inner.lerp(outer, 0.45))
        cube = mount + v(-0.214, side * 0.294, 0.073)
        rig.add(rounded_box(cube, 0.05, 0.045, 0.05, "chrome" if side < 0 else "chrome", r=0.012))
        rig.add(lever(cube + v(0.025, side * 0.015, 0.0), cube + v(0.05, side * 0.14, -0.01), material=ALLOY, width=0.012))
        base = mount + v(-0.2, side * 0.29, 0.1)
        head = base + v(-0.03, side * 0.112, 0.205)
        rig.add(sweep([base, base + v(-0.01, side * 0.03, 0.08), head], 0.0065, "chrome", segments=8, per=3))
        rig.add(revolve([(0.0, -0.018), (0.036, -0.015), (0.047, -0.004), (0.047, 0.002), (0.0, 0.002)], "chrome", origin=head, axis=(1, 0, -0.1), segments=22, per=1))
        rig.add(disc(head + Vector((-1, 0, 0.1)).normalized() * 0.003, (-1, 0, 0.1), 0.043, 0.002, "mirror", segments=22))
    reservoir = mount + v(-0.17, -0.25, 0.115)
    rig.add(rod(reservoir - v(0, 0, 0.022), reservoir + v(0, 0, 0.018), 0.02, ENGINE, segments=12))
    rig.add(disc(reservoir + v(0, 0, 0.02), (0, 0, 1), 0.021, 0.005, ALLOY, segments=12))
    face = Vector((-0.55, 0, 0.83)).normalized()
    speedo = mount + v(-0.03, 0.045, 0.06)
    rig.add(rod(mount + v(0, 0.045, 0.01), speedo - face * 0.03, 0.01, ENGINE, segments=8))
    rig.add(revolve([(0.0, -0.05), (0.035, -0.048), (0.05, -0.03), (0.053, 0.0), (0.0, 0.0)], DARK, origin=speedo, axis=face, segments=24, per=1))
    rig.add(revolve([(0.046, 0.0), (0.055, 0.0), (0.055, 0.006), (0.048, 0.01)], DARK, origin=speedo, axis=face, segments=24))
    rig.add(disc(speedo + face * 0.004, face, 0.046, 0.003, "gauge", segments=24))
    rig.add(disc(speedo + face * 0.0062, face, 0.02, 0.0012, "lens_clear", segments=16))
    trip = mount + v(-0.02, -0.06, 0.045)
    rig.add(revolve([(0.0, -0.035), (0.026, -0.032), (0.032, -0.015), (0.033, 0.0), (0.0, 0.0)], DARK, origin=trip, axis=face, segments=20, per=1))
    rig.add(disc(trip + face * 0.003, face, 0.028, 0.002, "gauge", segments=18))
    rig.add(sweep([rig.front_axle + v(-0.12, -0.09, 0.07), rig.front_axle + v(-0.1, -0.13, 0.3), steer.leg(0.8) + v(0.0, -0.14, 0.02), steer.leg(0.98) + v(-0.05, -0.17, 0.06), reservoir + v(0.02, 0.0, -0.03)], 0.0045, "rubber", segments=5))
    for side in (-1, 1):
        rig.add(sweep([mount + v(-0.19, side * 0.33, 0.06), mount + v(-0.05, side * 0.2, -0.04), steer.leg(0.82) + v(-0.1, side * 0.08, 0.0), v(1.05, side * 0.06, 0.8)], 0.0045, "rubber", segments=5))
    return grips


def build_lamps(rig, steer):
    centre = v(1.305, 0, 0.935)
    facing = Vector((1, 0, -0.02)).normalized()
    rig.add(revolve([(0.0, -0.11), (0.045, -0.105), (0.072, -0.085), (0.088, -0.055), (0.093, -0.03), (0.093, -0.012)], GLOSS, origin=centre, axis=facing, segments=28, per=2))
    rig.add(revolve([(0.084, 0.004), (0.094, -0.016), (0.1, -0.012), (0.101, 0.004), (0.098, 0.013), (0.089, 0.017), (0.083, 0.011)], ALLOY, origin=centre, axis=facing, segments=32, per=1))
    rig.headlight(revolve([(0.0, 0.01), (0.05, 0.009), (0.08, 0.006), (0.085, 0.0), (0.0, 0.0)], "lens_head", origin=centre, axis=facing, segments=28, per=1))
    rig.add(rod(centre + facing * 0.012 + v(0, -0.07, 0.0), centre + facing * 0.012 + v(0, 0.07, 0.0), 0.009, ALLOY, segments=8))
    rig.add(disc(centre + facing * 0.016, facing, 0.022, 0.006, ALLOY, segments=16))
    for side in (-1, 1):
        leg_a = steer.leg(0.955) + v(0, side * 0.105, 0)
        leg_b = steer.leg(0.86) + v(0, side * 0.105, 0)
        ear = centre + v(-0.03, side * 0.097, 0.0)
        tri = [(leg_a.x, leg_a.z + 0.015), (ear.x + 0.02, ear.z + 0.02), (ear.x + 0.02, ear.z - 0.03), (leg_b.x, leg_b.z - 0.015)]
        rig.add(side_plate(tri, 0.125, side, 0.012, ALLOY, round=0.004))
        rig.add(disc(ear + v(0, side * 0.03, 0), (0, side, 0), 0.012, 0.012, STEEL, segments=10))
        stalk = ear + v(-0.05, side * 0.025, -0.002)
        tip = stalk + v(0.0, side * 0.048, 0.0)
        rig.add(rod(stalk, tip, 0.007, "frame_black", segments=8))
        rig.add(revolve([(0.0, -0.035), (0.012, -0.033), (0.019, -0.015), (0.02, 0.0)], "frame_black", origin=tip + v(0.012, 0, 0), axis=(1, 0, 0), segments=14, per=1))
        rig.add(revolve([(0.0, 0.0), (0.02, 0.0), (0.021, 0.006), (0.015, 0.014), (0.0, 0.017)], "lens_amber", origin=tip + v(0.012, 0, 0), axis=(1, 0, 0), segments=14, per=1))


def build_rear(rig):
    pivot = v(0.545, 0, 0.37)
    ra = rig.rear_axle
    for side in (-1, 1):
        y = side * 0.125
        rig.add(loft_path([v(pivot.x, y, pivot.z), v(0.32, y, 0.355), v(ra.x + 0.04, y, ra.z + 0.005), v(ra.x - 0.035, y, ra.z)], rounded_rect(0.03, 0.055, 0.01, 16), "frame_black", per=3, up=UP))
        rig.add(rod(ra + v(-0.03, y, 0), ra + v(0.0, y + side * 0.018, 0), 0.013, STEEL, segments=8))
        rig.add(side_plate([(0.0, 0.345), (0.07, 0.37), (0.07, 0.42), (0.02, 0.43)], 0.14, side, 0.008, "frame_black", round=0.002))
    rig.add(rod(v(pivot.x, -0.14, pivot.z), v(pivot.x, 0.14, pivot.z), 0.016, STEEL, segments=10))
    rig.add(sweep([v(0.42, -0.125, 0.362), v(0.42, 0.125, 0.362)], 0.017, "frame_black", per=1))
    for side in (-1, 1):
        lower = v(0.04, side * 0.145, 0.405)
        upper = v(0.18, side * 0.14, 0.655)
        rig.add(shock(lower, upper, body_r=0.02, spring_r=0.03, wire_r=0.0055, coils=8, spring=(0.14, 0.66), body="frame_black", spring_material="chrome", rod_material="chrome", eye="frame_black"))
    rig.add(chain_band(ra + v(0, 0.115, 0), 0.105, v(0.6, 0.115, 0.33), 0.042, 0.115))
    rig.add(loft_path([v(0.47, 0.13, 0.405), v(0.3, 0.135, 0.42), v(0.1, 0.135, 0.43)], rounded_rect(0.012, 0.05, 0.005, 12), "frame_black", per=3, up=UP))
    rig.add(caliper(ra, 0.15, -0.08, angle=108, span=0.075, height=0.045, width=0.045, material="frame_black"))
    rig.add(sweep([ra + v(0.0, -0.08, 0.0), ra + v(0.13, -0.09, 0.14), ra + v(0.13, -0.1, 0.19)], 0.01, "frame_black", per=2))


def chain_band(rear, rear_radius, front, front_radius, y):
    points = resample(chain_path(rear, rear_radius, front, front_radius), 60, loop=True, smooth=False)
    rings = []
    count = len(points)
    for i, p in enumerate(points):
        q = points[(i + 1) % count]
        o = points[i - 1]
        t = (q - o).normalized()
        n = Vector((-t.y, t.x))
        rings.append(ring(Vector((p.x, y, p.y)), LEFT, Vector((n.x, 0, n.y)), rounded_rect(0.02, 0.011, 0.003, 8)))
    return loft(rings, "chain", caps=False, loop=True)


def carrier(rig, group, axle, offset, radius, outer, bobbins, holes):
    centre = axle + v(0, offset, 0)
    part = revolve([(0.045, -0.004), (radius, -0.004), (radius, 0.004), (0.045, 0.004)], RIM, origin=centre, axis=(0, 1, 0), segments=32)
    for k in range(bobbins):
        t = 2 * math.pi * (k + 0.5) / bobbins
        for face in (-1, 1):
            merge(part, dot(centre + v(math.cos(t) * (radius * 0.68), face * 0.0045, math.sin(t) * (radius * 0.68)), LEFT * face, radius * 0.13, "grille", sides=10))
    for k in range(bobbins):
        t = 2 * math.pi * k / bobbins
        merge(part, disc(centre + v(math.cos(t) * (radius + 0.002), 0, math.sin(t) * (radius + 0.002)), LEFT, 0.0068, 0.014, ALLOY, segments=8))
    mid = (radius + outer) / 2 + 0.004
    for k in range(holes):
        t = 2 * math.pi * (k + 0.5) / holes
        for face in (-1, 1):
            merge(part, dot(centre + v(math.cos(t) * mid, face * 0.0029, math.sin(t) * mid), LEFT * face, 0.0042, "grille", sides=8))
    rig.add(part, group)


def build_controls(rig):
    pegs = []
    for side in (-1, 1):
        peg = v(1.1, side * 0.31, 0.32)
        rig.add(sweep([peg - v(0, side * 0.1, 0), peg + v(0, side * 0.04, 0)], 0.017, "rubber", per=1, segments=10))
        rig.add(rod(peg - v(0, side * 0.155, 0), peg - v(0, side * 0.09, 0), 0.012, ALLOY, segments=8))
        rig.add(side_plate([(0.96, 0.27), (1.04, 0.26), (1.12, 0.29), (1.12, 0.35), (1.04, 0.355), (0.96, 0.33)], 0.15, side, 0.012, "frame_black", round=0.003))
        pegs.append(peg + v(0, side * 0.005, 0.0))
        p_peg = v(0.36, side * 0.2, 0.33)
        rig.add(sweep([p_peg - v(0, side * 0.05, 0), p_peg + v(0, side * 0.045, 0)], 0.013, "rubber", per=1, segments=8))
        rig.add(side_plate([(0.3, 0.3), (0.4, 0.32), (0.42, 0.37), (0.33, 0.37)], 0.15, side, 0.01, "frame_black", round=0.002))
    rig.add(sweep([v(1.06, -0.17, 0.3), v(1.12, -0.2, 0.34), v(1.17, -0.21, 0.39)], 0.008, "frame_black", per=2, segments=8))
    rig.add(rod(v(1.17, -0.18, 0.39), v(1.17, -0.25, 0.39), 0.013, "rubber", segments=8))
    rig.add(sweep([v(1.05, 0.17, 0.33), v(1.1, 0.2, 0.4), v(1.14, 0.21, 0.43)], 0.007, "frame_black", per=2, segments=8))
    rig.add(rod(v(1.14, 0.18, 0.43), v(1.14, 0.24, 0.43), 0.011, "rubber", segments=8))
    rig.add(sweep([v(0.95, 0.2, 0.42), v(1.04, 0.21, 0.41), v(1.13, 0.2, 0.4)], 0.005, "chrome", per=2, segments=6))
    rig.add(sweep([v(0.68, 0.11, 0.17), v(0.58, 0.16, 0.15), v(0.44, 0.19, 0.16)], 0.01, "frame_black", per=2))
    return pegs


def build():
    front_spokes = dict(kind="cast", rim_metal=RIM, spokes=10, shape="straight", root=0.017, tip=0.032, thickness=0.02, hub_radius=0.05, crown=0.6, segments=36)
    rear_spokes = dict(kind="cast", rim_metal=RIM, spokes=10, shape="straight", root=0.02, tip=0.036, thickness=0.022, hub_radius=0.055, crown=0.5, segments=36)
    rig = Rig(
        WHEELBASE,
        front=dict(
            rim=19,
            width=0.1,
            aspect=0.9,
            hub_width=0.05,
            rotors=[{"side": -1, "radius": 0.16, "inner": 0.12, "offset": 0.072, "holes": 0, "carrier": None, "bolts": 5, "material": ROTOR, "segments": 48}],
            **front_spokes,
        ),
        rear=dict(
            rim=16,
            width=0.15,
            aspect=0.8,
            hub_width=0.065,
            rotors=[{"side": -1, "radius": 0.15, "inner": 0.11, "offset": 0.08, "holes": 0, "carrier": None, "bolts": 5, "material": ROTOR, "segments": 48}],
            sprocket_spec={"side": 1, "teeth": 38, "radius": 0.105, "offset": 0.115},
            **rear_spokes,
        ),
        name="supermeteor650",
    )
    offset = rig.front_radius * math.sin(math.radians(RAKE)) - TRAIL * math.cos(math.radians(RAKE))
    steer = rig.steering(RAKE, offset)
    build_frame(rig, steer)
    carrier(rig, "Wheel_F", rig.front_axle, -0.072, 0.12, 0.16, 10, 30)
    carrier(rig, "Wheel_R", rig.rear_axle, -0.08, 0.11, 0.15, 8, 24)
    build_tank(rig)
    build_seat(rig)
    build_side_panels(rig)
    build_engine(rig)
    build_exhaust(rig)
    clamp = build_fork(rig, steer)
    build_fenders(rig)
    build_tail(rig)
    build_lamps(rig, steer)
    build_rear(rig)
    grips = build_cockpit(rig, steer, clamp)
    pegs = build_controls(rig)
    rig.rider(v(0.33, 0, 0.75), grips, pegs, outfit="cruiser", helmet="open")
    return rig
