import math

from mathutils import Matrix, Vector

from bikekit import (
    FORWARD,
    INCH,
    LEFT,
    UP,
    Rig,
    box,
    caliper,
    catmull,
    chain,
    cover,
    disc,
    extrude_outline,
    fork_leg,
    grip,
    indicator,
    lamp_lens,
    lever,
    loft,
    loft_path,
    loft_x,
    plate,
    register_material,
    ring,
    rod,
    rounded_rect,
    shell,
    shock,
    sweep,
    triple_clamp,
    v,
    wheel,
)

PAINT = "#c8102e"

FRAME = register_material("panigalev4_frame", "#2e3135", roughness=0.45, metallic=0.5)
MATTE = register_material("panigalev4_matte", "#161718", roughness=0.62, metallic=0.05)
GOLD = register_material("panigalev4_gold", "#e0a93a", roughness=0.22, metallic=0.85)
TIN = register_material("panigalev4_tin", "#6b5a3c", roughness=0.3, metallic=0.85)
BREMBO = register_material("panigalev4_brembo", "#a3a6a8", roughness=0.32, metallic=0.75)
CLUTCH = register_material("panigalev4_clutch", "#8e8676", roughness=0.36, metallic=0.8)
TI = register_material("panigalev4_ti", "#9c9fa2", roughness=0.34, metallic=0.88)
SCREEN = register_material("panigalev4_screen", "#65717a", roughness=0.03, metallic=0.55)
RED = register_material("panigalev4_red", "#c8102e", roughness=0.32, metallic=0.05)
RIM = register_material("panigalev4_rim", "#1c1d1f", roughness=0.42, metallic=0.45)
SEAT = register_material("panigalev4_seat", "#232323", roughness=0.92, metallic=0.0)
ENGINE = register_material("panigalev4_engine", "#2a2c2e", roughness=0.5, metallic=0.5)
HEAD = register_material("panigalev4_head", "#7f8387", roughness=0.38, metallic=0.75)
CORE = register_material("panigalev4_core", "#4a4e52", roughness=0.5, metallic=0.6)
WHITE = register_material("panigalev4_white", "#ecebe6", roughness=0.4, metallic=0.05)
GREEN = register_material("panigalev4_green", "#1f8a3c", roughness=0.4, metallic=0.05)
LABEL = register_material("panigalev4_label", "#e6c31e", roughness=0.4, metallic=0.05)
REFLECTOR = register_material("panigalev4_reflector", "#a8121a", roughness=0.2, metallic=0.1)

WHEELBASE = 1.469
RAKE = 24.5
OFFSET = 0.034


def interp(table, t):
    if t <= table[0][0]:
        return table[0][1]
    for (t0, a), (t1, b) in zip(table, table[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0)
            f = f * f * (3 - 2 * f)
            return a + (b - a) * f
    return table[-1][1]


def stations_at(stations, x):
    columns = len(stations[0])
    return [interp([(s[0], s[c]) for s in stations], x) for c in range(1, columns)]


def mirror_half(half):
    return [Vector((y, z)) for y, z in half] + [Vector((-y, z)) for y, z in reversed(half[1:-1])]


def side_at(half, z, start):
    for (y0, z0), (y1, z1) in zip(half[start:], half[start + 1 :]):
        if min(z0, z1) <= z <= max(z0, z1) and abs(z1 - z0) > 1e-9:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return half[start][0]


STROKES = {
    "D": [[(0, 0), (0, 1)], [(0, 1), (0.45, 1), (0.7, 0.75), (0.7, 0.25), (0.45, 0), (0, 0)]],
    "U": [[(0, 1), (0, 0.2), (0.15, 0), (0.55, 0), (0.7, 0.2), (0.7, 1)]],
    "C": [[(0.7, 1), (0.2, 1), (0, 0.8), (0, 0.2), (0.2, 0), (0.7, 0)]],
    "A": [[(0, 0), (0.35, 1), (0.7, 0)], [(0.15, 0.4), (0.55, 0.4)]],
    "T": [[(0, 1), (0.7, 1)], [(0.35, 1), (0.35, 0)]],
    "I": [[(0.1, 0), (0.1, 1)]],
    "P": [[(0, 0), (0, 1), (0.5, 1), (0.65, 0.85), (0.65, 0.65), (0.5, 0.5), (0, 0.5)]],
    "N": [[(0, 0), (0, 1), (0.65, 0), (0.65, 1)]],
    "G": [[(0.7, 0.85), (0.55, 1), (0.15, 1), (0, 0.8), (0, 0.2), (0.15, 0), (0.55, 0), (0.7, 0.2), (0.7, 0.45), (0.4, 0.45)]],
    "L": [[(0, 1), (0, 0), (0.6, 0)]],
    "E": [[(0.65, 1), (0, 1), (0, 0), (0.65, 0)], [(0, 0.5), (0.5, 0.5)]],
}


def lettering(rig, text, place, height, advance, radius, material, slant=0.25, segments=4):
    cursor = 0.0
    for letter in text:
        for stroke in STROKES[letter]:
            points = [place(cursor + (a + slant * b) * height, b * height) for a, b in stroke]
            rig.add(sweep(points, radius, material, segments=segments, per=1))
        cursor += (0.45 if letter == "I" else advance) * height


def forged_wheel(rim, width, aspect, rim_width, rotors=(), sprocket_spec=None, extra=None):
    return wheel(
        rim=rim,
        width=width,
        aspect=aspect,
        kind="cast",
        rim_width=rim_width,
        rim_metal=RIM,
        crown=0.5,
        spokes=3,
        shape="y",
        split=0.5,
        fork=0.62,
        root=0.056,
        tip=0.017,
        thickness=0.021,
        hub_radius=0.056,
        hub_width=0.055,
        rotors=rotors,
        sprocket_spec=sprocket_spec,
        extra=extra,
    )


def floating_carrier(side, inner, offset):
    y = side * offset
    points = []
    hub = 0.06
    lean = 0.22
    for k in range(6):
        a = 2 * math.pi * k / 6
        for r, da in ((hub, -0.45 + lean), (0.088, -0.17 + lean * 0.5), (inner + 0.004, -0.1), (inner + 0.004, 0.1), (0.088, 0.17 + lean * 0.5), (hub, 0.45 + lean)):
            points.append((math.cos(a + da) * r, math.sin(a + da) * r))
    bm = plate(points, RIM, origin=(0, y - 0.004, 0), u=FORWARD, w=UP, depth=0.008, count=72, smooth=True)
    parts = [bm]
    for k in range(10):
        a = 2 * math.pi * (k + 0.5) / 10
        parts.append(disc(Vector((math.cos(a) * (inner + 0.002), y, math.sin(a) * (inner + 0.002))), LEFT, 0.0065, 0.011, "alloy", segments=6))
    return parts


def rim_labels(group_axle, half, rig, group):
    r = 17 * INCH / 2 + 0.003
    for side in (-1, 1):
        arc = [group_axle + v(math.cos(a) * r, side * (half + 0.004), math.sin(a) * r) for a in (math.radians(262 + 4 * k) for k in range(5))]
        rig.add(sweep(arc, 0.0045, RED, segments=6, per=1), group)
        label = [group_axle + v(math.cos(a) * (r - 0.004), side * (half + 0.003), math.sin(a) * (r - 0.004)) for a in (math.radians(112 + 4 * k) for k in range(6))]
        rig.add(sweep(label, 0.0028, LABEL, segments=4, per=1), group)


SIDE_TOP = [(0.70, 0.665), (0.78, 0.69), (0.90, 0.72), (1.03, 0.756), (1.15, 0.782), (1.30, 0.782), (1.45, 0.745)]
SIDE_BOTTOM = [(0.70, 0.16), (0.80, 0.14), (1.0, 0.13), (1.12, 0.14), (1.22, 0.2), (1.45, 0.3)]
SIDE_WIDTH = [(0.70, 0.18), (0.80, 0.2), (0.95, 0.214), (1.12, 0.214), (1.28, 0.2), (1.45, 0.178)]
SIDE_REAR = [(0.0, 0.70), (0.12, 0.74), (0.25, 0.80), (0.38, 0.822), (0.52, 0.816), (0.62, 0.785), (0.76, 0.735), (1.0, 0.715)]
SIDE_FRONT = [(0.0, 1.45), (0.2, 1.39), (0.4, 1.28), (0.62, 1.2), (0.82, 1.14), (1.0, 1.13)]
SPLIT = 0.62
BELLY = 0.17
ROUND = 2.4
TAPER = 0.16


def side_point(x, s):
    top = interp(SIDE_TOP, x)
    bottom = interp(SIDE_BOTTOM, x)
    width = interp(SIDE_WIDTH, x)
    knee = bottom + BELLY
    if s <= SPLIT:
        f = s / SPLIT
        z = top - (top - knee) * f
        y = width * (1 - 0.12 * (1 - f) ** 3) * (1 - TAPER * f)
    else:
        phi = (s - SPLIT) / (1 - SPLIT) * math.pi / 2
        y = width * (1 - TAPER) * math.cos(phi) ** (2 / ROUND)
        z = knee - BELLY * math.sin(phi) ** (2 / ROUND)
    return v(x, y, z)


def side_y(x, z):
    top = interp(SIDE_TOP, x)
    bottom = interp(SIDE_BOTTOM, x)
    width = interp(SIDE_WIDTH, x)
    knee = bottom + BELLY
    if z >= knee:
        f = min(max((top - z) / max(top - knee, 1e-6), 0), 1)
        return width * (1 - 0.12 * (1 - f) ** 3) * (1 - TAPER * f)
    q = min(1.0, (knee - z) / BELLY)
    phi = math.asin(q ** (ROUND / 2))
    return width * (1 - TAPER) * math.cos(phi) ** (2 / ROUND)


def on_side(x, z, lift=0.0):
    return v(x, side_y(x, z) + lift, z)


def side_panels(rig):
    rows = 24
    cols = 18
    grid = []
    for i in range(rows):
        t = i / (rows - 1)
        row = []
        for j in range(cols):
            s = j / (cols - 1)
            x = interp(SIDE_REAR, s) + (interp(SIDE_FRONT, s) - interp(SIDE_REAR, s)) * t
            row.append(side_point(x, s))
        grid.append(row)
    edge = grid[-1]
    for k in (1, 2, 3):
        grid.append([v(p.x - 0.01 * k, p.y * (1 - 0.13 * k), p.z) for p in edge])
    rig.add(shell(grid, 0.006, "body"), mirror=True)
    step = [on_side(x, z) for x, z in ((0.79, 0.345), (0.9, 0.36), (1.02, 0.378), (1.13, 0.395), (1.21, 0.405))]
    rig.add(loft_path(step, rounded_rect(0.012, 0.022, 0.003, 10), "body", per=3, up=LEFT), mirror=True)


COWL = [
    (1.02, 0.835, 0.168, 0.735, 0.7, 0.0),
    (1.12, 0.85, 0.19, 0.755, 0.7, 0.05),
    (1.22, 0.865, 0.203, 0.79, 0.705, 0.12),
    (1.3, 0.87, 0.207, 0.788, 0.71, 0.14),
    (1.38, 0.873, 0.205, 0.78, 0.715, 0.09),
    (1.45, 0.872, 0.186, 0.768, 0.718, 0.035),
    (1.51, 0.862, 0.145, 0.757, 0.724, 0.0),
    (1.56, 0.83, 0.09, 0.751, 0.731, 0.0),
    (1.6, 0.776, 0.026, 0.748, 0.74, 0.0),
]


def cowl_half(zt, w, ze, zu, ear):
    h = zt - ze
    return [
        (0.0, zt),
        (0.4 * w, zt - 0.06 * h + 0.3 * ear),
        (0.72 * w, zt - 0.2 * h + 0.75 * ear),
        (0.88 * w, zt - 0.4 * h + ear),
        (0.97 * w, ze + 0.3 * h + 0.2 * ear),
        (w, ze),
        (0.9 * w, ze - 0.35 * (ze - zu)),
        (0.55 * w, zu),
        (0.0, zu),
    ]


def cowl_edge(x):
    zt, w, ze, zu, ear = stations_at(COWL, x)
    return w, ze


def cowl(rig):
    rings = [ring(v(x, 0, 0), LEFT, UP, mirror_half(cowl_half(zt, w, ze, zu, ear))) for x, zt, w, ze, zu, ear in COWL]
    rig.add(loft(rings, "body", along=3))


def screen_point(u, s):
    a = abs(u)
    base = v(1.52 - 0.33 * a ** 1.5, 0.185 * u, 0.872 - 0.01 * a)
    top = v(1.272 - 0.1 * a ** 2, 0.145 * u, 1.183 - 0.1 * a ** 2)
    p = base.lerp(top, s)
    p.x += 0.03 * math.sin(math.pi * s) * max(0.0, 1 - a * a)
    return p


def screen(rig):
    grid = [[screen_point(-1 + 2 * j / 14, k / 8) for j in range(15)] for k in range(9)]
    rig.add(shell(grid, 0.004, SCREEN))


TANK = [
    (0.545, 0.835, 0.035, 0.815, 0.085, 0.775, 0.09, 0.722, 0.085),
    (0.575, 0.885, 0.05, 0.85, 0.105, 0.79, 0.1, 0.718, 0.1),
    (0.63, 0.945, 0.065, 0.878, 0.124, 0.8, 0.104, 0.718, 0.112),
    (0.7, 0.985, 0.09, 0.895, 0.146, 0.805, 0.11, 0.72, 0.126),
    (0.79, 1.003, 0.105, 0.903, 0.162, 0.81, 0.128, 0.724, 0.14),
    (0.88, 1.005, 0.11, 0.905, 0.166, 0.812, 0.14, 0.73, 0.146),
    (0.97, 0.99, 0.1, 0.9, 0.153, 0.815, 0.138, 0.736, 0.14),
    (1.05, 0.95, 0.07, 0.885, 0.13, 0.818, 0.128, 0.746, 0.12),
    (1.1, 0.905, 0.05, 0.865, 0.11, 0.818, 0.11, 0.76, 0.1),
    (1.12, 0.875, 0.03, 0.85, 0.082, 0.818, 0.085, 0.772, 0.078),
]


def tank_half(top, wt, zs, ws, zk, wk, bottom, wb):
    return [
        (0.0, top),
        (0.55 * wt, top - 0.004),
        (wt, top - 0.012),
        (ws - 0.008, zs + 0.016),
        (ws, zs),
        (ws - 0.016, zs - 0.01),
        (wk + 0.25 * (ws - wk), zs - 0.035),
        (wk, zk),
        (wb, bottom + 0.02),
        (0.8 * wb, bottom),
        (0.0, bottom),
    ]


def tank_at(x):
    return tank_half(*stations_at(TANK, x))


def tank_top(x, y):
    top = tank_at(x)[:4]
    y = abs(y)
    for (y0, z0), (y1, z1) in zip(top, top[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return top[-1][1]


def tank(rig):
    rings = [ring(v(s[0], 0, 0), LEFT, UP, mirror_half(tank_half(*s[1:]))) for s in TANK]
    rig.add(loft(rings, "body", along=3))
    window = [(0.6, 0.728), (0.93, 0.728), (0.7, 0.628)]
    rig.add(extrude_outline(window, 0.115, 0.14, FRAME, round=0.005), mirror=True)
    for k, material in enumerate((GREEN, WHITE, RED)):
        x = 0.83 + 0.018 * k
        y = side_at(tank_at(x), 0.83, 5)
        rig.add(box(v(x, y + 0.002, 0.83 + 0.004 * k), (0.018, 0.003, 0.006), material), mirror=True)

    def on_top(a, b):
        x = 0.95 - a
        y = -0.03 - b
        return v(x, y, tank_top(x, y) + 0.002)

    lettering(rig, "DUCATI", on_top, 0.016, 0.85, 0.0018, MATTE, segments=3)


TAIL = [
    (0.58, 0.75, 0.11, 0.1, 0.045, 0.05),
    (0.44, 0.75, 0.13, 0.11, 0.05, 0.045),
    (0.33, 0.79, 0.13, 0.1, 0.06, 0.055),
    (0.25, 0.85, 0.124, 0.075, 0.075, 0.07),
    (0.17, 0.93, 0.116, 0.052, 0.08, 0.07),
    (0.08, 0.985, 0.106, 0.038, 0.052, 0.068),
    (0.0, 1.018, 0.096, 0.03, 0.03, 0.035),
    (-0.08, 1.044, 0.082, 0.024, 0.011, 0.018),
]


def wedge(top_half, bottom_half, up, down, n=2.5, count=24):
    out = []
    for k in range(count):
        t = 2 * math.pi * k / count
        c = math.cos(t)
        s = math.sin(t)
        b = math.copysign(abs(s) ** (2 / n), s)
        f = 0.5 + 0.5 * b
        half = bottom_half + (top_half - bottom_half) * f ** 0.8
        out.append((half * math.copysign(abs(c) ** (2 / n), c), (up if s >= 0 else down) * b))
    return out


def tail(rig):
    rings = [ring(v(x, 0, z), LEFT, UP, wedge(wt, wb, t, b)) for x, z, wt, wb, t, b in TAIL]
    rig.add(loft(rings, "body", along=3, cap_material=MATTE))
    tray = [(0.3, 0.8, 0.07, 0.02, 0.02, 3.0), (0.15, 0.872, 0.075, 0.03, 0.03, 3.0), (0.02, 0.945, 0.08, 0.048, 0.042, 3.0), (-0.058, 0.988, 0.08, 0.05, 0.046, 3.0)]
    rig.add(loft_x(tray, MATTE, count=20, along=2))
    loop = [v(-0.061, 0.042 + p[0], 0.99 + p[1]) for p in rounded_rect(0.056, 0.08, 0.022, 16)]
    loop.append(loop[0])
    rig.taillight(sweep(loop, 0.0068, "lens_ember", segments=6, per=1), mirror=True)
    arm = [v(0.22, 0, 0.8), v(0.06, 0, 0.836), v(-0.09, 0, 0.856), v(-0.19, 0, 0.862)]
    rig.add(loft_path(arm, [rounded_rect(0.1, 0.05, 0.012, 12), rounded_rect(0.078, 0.036, 0.01, 12), rounded_rect(0.058, 0.026, 0.008, 12), rounded_rect(0.05, 0.022, 0.008, 12)], MATTE, per=3, up=UP))
    rig.add(box(v(-0.195, 0, 0.862), (0.024, 0.13, 0.022), MATTE))
    rig.add(box(v(-0.208, 0, 0.862), (0.004, 0.064, 0.02), REFLECTOR))
    for side in (-1, 1):
        rig.add(indicator(v(-0.198, side * 0.06, 0.862), v(-0.21, side * 0.128, 0.862), radius=0.012, material="lens_clear", stalk=MATTE))
    rig.add(plate([(-0.045, 0.0), (0.045, 0.0), (0.032, -0.1), (-0.032, -0.1)], MATTE, origin=v(-0.192, 0, 0.855), u=LEFT, w=v(0.2, 0, 1).normalized(), depth=0.006))
    rig.add(lamp_lens(v(-0.2, 0, 0.84), (-0.3, 0, -1), 0.01, "lens_clear"))


def seat(rig):
    stations = [
        (0.575, 0.815, 0.08, 0.025, 0.03),
        (0.52, 0.818, 0.13, 0.03, 0.035),
        (0.42, 0.818, 0.142, 0.033, 0.035),
        (0.33, 0.823, 0.132, 0.03, 0.03),
        (0.29, 0.832, 0.11, 0.02, 0.03),
    ]
    rig.add(loft_x([(x, z, w, t, b, 3.0) for x, z, w, t, b in stations], SEAT, count=24, along=2))


def nose_details(rig):
    xs = [1.425, 1.47, 1.515, 1.555, 1.585]
    edges = [(x, *cowl_edge(x)) for x in xs]
    drl = [v(x, w - 0.009, ze - 0.021) for x, w, ze in edges]
    tall = [rounded_rect(0.03, 0.034 - 0.004 * k, 0.007, 12) for k in range(len(xs))]
    rig.headlight(loft_path(drl, tall, "lens_head", per=2, up=UP), mirror=True)
    recess = [v(x, w - 0.02, ze - 0.012) for x, w, ze in edges]
    rig.add(loft_path(recess, rounded_rect(0.034, 0.044, 0.006, 12), "grille", per=2, up=UP), mirror=True)
    cavity = [v(x - 0.004, w - 0.03, ze - 0.06) for x, w, ze in edges]
    rig.add(loft_path(cavity, rounded_rect(0.05, 0.062, 0.01, 12), "grille", per=2, up=UP), mirror=True)
    lip = [v(x + 0.002, w - 0.018, ze - 0.104 + 0.008 * k) for k, (x, w, ze) in enumerate(edges)]
    rig.add(loft_path(lip, rounded_rect(0.036, 0.022, 0.008, 12), "body", per=2, up=UP), mirror=True)
    x, w, ze = edges[2]
    rig.headlight(plate(rounded_rect(0.04, 0.022, 0.008, 12), "lens_head", origin=v(x + 0.016, w - 0.04, ze - 0.062), u=v(0.6, -0.8, 0).normalized(), w=UP, depth=0.006), mirror=True)


def airfoil(chord, thick, count=12):
    out = []
    for k in range(count):
        t = 2 * math.pi * k / count
        a = chord / 2 * math.cos(t)
        f = 0.5 + 0.5 * math.cos(t)
        b = thick / 2 * math.sin(t) * (0.55 + 0.45 * f) + 0.3 * thick * (1 - math.cos(t) ** 2)
        out.append((a, b))
    return out


def winglets(rig):
    for root_z, tip_z, chord, lead, thick in ((0.706, 0.694, 0.116, 1.505, 0.024), (0.638, 0.624, 0.098, 1.49, 0.02)):
        rings = []
        for k in range(4):
            f = k / 3
            centre = v(lead - chord / 2 - 0.014 * f, 0.14 + 0.096 * f, root_z + (tip_z - root_z) * f)
            rings.append(ring(centre, FORWARD, UP, airfoil(chord, thick)))
        rig.add(loft(rings, MATTE), mirror=True)
    end = [(1.38, 0.718), (1.506, 0.712), (1.498, 0.665), (1.47, 0.616), (1.4, 0.604), (1.382, 0.64)]
    toe = Matrix.Rotation(math.radians(-14), 3, "Z")
    rig.add(plate([(a - 1.44, b) for a, b in end], MATTE, origin=v(1.44, 0.226, 0), u=toe @ FORWARD, w=UP, depth=0.018, round=0.006, count=24, smooth=True), mirror=True)


GILLS = [
    ([(1.09, 0.652), (1.035, 0.575), (1.0, 0.505), (0.988, 0.44)], 0.032),
    ([(1.192, 0.622), (1.138, 0.548), (1.103, 0.482), (1.092, 0.44)], 0.032),
    ([(0.952, 0.342), (0.9, 0.298), (0.858, 0.256)], 0.017),
    ([(1.024, 0.324), (0.972, 0.278), (0.93, 0.232)], 0.017),
]


def vents(rig):
    for centre, width in GILLS:
        path = catmull([Vector(p) for p in centre], 3)
        grid = []
        for k, p in enumerate(path):
            q = path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]
            normal = Vector((q.y, -q.x)).normalized()
            grid.append([on_side(p.x + normal.x * d * width / 2, p.y + normal.y * d * width / 2, 0.0015) for d in (-1, 0, 1)])
        rig.add(shell(grid, 0.003, "grille"), mirror=True)
        front = []
        fin = []
        for k, p in enumerate(path):
            q = path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]
            normal = Vector((q.y, -q.x)).normalized()
            edge = p + normal * width * 0.55
            front.append(on_side(edge.x, edge.y))
            fin.append(on_side(p.x, p.y, 0.002))
        depth = 0.03 if width > 0.02 else 0.018
        rig.add(loft_path(front, rounded_rect(0.007, depth, 0.003, 8), "body", per=1, up=LEFT), mirror=True)
        if width > 0.02:
            rig.add(loft_path(fin[1:-1], rounded_rect(0.004, 0.01, 0.0015, 6), "body", per=1, up=LEFT), mirror=True)


def logo(rig):
    for side in (-1, 1):
        def ducati(a, b, side=side):
            x = 1.18 + a if side < 0 else 1.4 - a
            z = 0.662 + b + (x - 1.18) * 0.02
            return v(x, side * (side_y(x, z) + 0.003), z)

        def panigale(a, b, side=side):
            x = 1.245 + a if side < 0 else 1.395 - a
            z = 0.638 + b
            return v(x, side * (side_y(x, z) + 0.0025), z)

        lettering(rig, "DUCATI", ducati, 0.042, 0.85, 0.0056, MATTE, slant=0.25 * -side, segments=5)
        lettering(rig, "PANIGALE", panigale, 0.014, 1.3, 0.0018, MATTE, slant=0.15 * -side, segments=3)


def fender(rig, steer):
    axle = rig.front_axle
    grid = []
    for k in range(11):
        a = math.radians(48 + 100 * k / 10)
        r = 0.335 + 0.01 * math.sin(math.pi * k / 10)
        row = []
        for j in range(5):
            y = (-1 + 2 * j / 4) * 0.072
            drop = 0.012 * abs(y / 0.072) ** 2
            row.append(axle + v(math.cos(a) * (r - drop), y, math.sin(a) * (r - drop)))
        grid.append(row)
    rig.add(shell(grid, 0.004, MATTE))
    side = [(1.33, 0.6), (1.52, 0.63), (1.6, 0.58), (1.47, 0.48), (1.36, 0.47)]
    rig.add(extrude_outline(side, 0.07, 0.08, MATTE, round=0.003), mirror=True)


def hugger(rig):
    axle = rig.rear_axle
    grid = []
    for k in range(10):
        a = math.radians(88 - 58 * k / 9)
        r = 0.382 - 0.012 * k / 9
        row = []
        half = 0.03 + 0.075 * min(1.0, k / 3)
        skirt = 0.045 * min(1.0, k / 3)
        for j in range(7):
            u = -1 + 2 * j / 6
            y = u * half
            rr = r - (skirt if abs(u) > 0.99 else 0.0)
            yy = y if abs(u) < 0.99 else y * 1.03
            row.append(axle + v(math.cos(a) * rr, yy, math.sin(a) * rr))
        grid.append(row)
    rig.add(shell(grid, 0.005, MATTE))


def front_end(rig):
    steer = rig.steering(RAKE, OFFSET)
    for side in (-1, 1):
        top = steer.leg(0.965) + v(0, side * 0.105, 0)
        axle = rig.front_axle + v(0, side * 0.105, 0)
        rig.add(fork_leg(top, axle, stanchion=0.0215, slider=0.028, slider_len=0.28, usd=True, upper=GOLD, lower=TIN, cap="engine_black", lug=0.032))
        rig.add(disc(steer.leg(0.42) + v(0.025, side * 0.134, 0), LEFT, 0.017, 0.004, "lens_amber", segments=14))
        rig.add(caliper(rig.front_axle, 0.165, side * 0.072, angle=158, span=0.105, height=0.058, width=0.05, material=BREMBO))
        a = math.radians(158)
        badge = rig.front_axle + v(math.cos(a) * 0.152, side * 0.0975, math.sin(a) * 0.152)
        rig.add(box(badge, (0.014, 0.003, 0.05), RED, rotation=Matrix.Rotation(math.radians(-22), 3, "Y")))
        rig.add(disc(rig.front_axle + v(0, side * 0.137, 0), LEFT, 0.019, 0.008, "engine_black", segments=12))
        rig.add(disc(rig.front_axle + v(0, side * 0.143, 0), LEFT, 0.012, 0.006, "polished", segments=6))
    for z, thick in ((0.905, 0.026), (0.72, 0.04)):
        centre = steer.leg(z).lerp(steer.at_height(z), 0.5)
        rig.add(triple_clamp(centre, steer.direction, 0.105, FRAME if z < 0.8 else "alloy", thickness=thick, radius=0.036))
    rig.add(rod(rig.front_axle + v(0, -0.13, 0), rig.front_axle + v(0, 0.13, 0), 0.012, "steel", segments=10))
    fender(rig, steer)
    return steer


def cockpit(rig, steer):
    grips = []
    for side in (-1, 1):
        root = steer.leg(0.872) + v(0, side * 0.105, 0)
        rig.add(rod(root - steer.direction * 0.02, root + steer.direction * 0.02, 0.032, FRAME, segments=12))
        inner = root + v(-0.03, side * 0.06, -0.006)
        outer = root + v(-0.085, side * 0.245, -0.022)
        rig.add(sweep([root, inner, outer], 0.0115, FRAME, segments=8, per=2))
        g0 = inner.lerp(outer, 0.35)
        rig.add(grip(g0, outer + (outer - inner).normalized() * 0.01, radius=0.017))
        grips.append(g0.lerp(outer, 0.55))
        rig.add(box(g0 - (outer - inner).normalized() * 0.02, (0.045, 0.03, 0.04), MATTE))
        pivot = g0 + v(0.035, 0, 0.0)
        rig.add(lever(pivot, outer + v(0.05, side * 0.01, -0.005), "alloy", width=0.012))
    rig.add(rod(steer.leg(0.872) + v(0.01, -0.13, 0.04), steer.leg(0.872) + v(0.0, -0.13, 0.085), 0.017, "lens_clear", segments=10))
    rig.add(box(v(1.235, 0, 0.955), (0.04, 0.16, 0.1), "gauge", rotation=Matrix.Rotation(math.radians(-25), 3, "Y")))
    for side in (-1, 1):
        base = v(1.31, side * 0.19, 0.985)
        head = v(1.295, side * 0.325, 1.06)
        rig.add(sweep([base, base.lerp(head, 0.55) + v(0.0, 0, 0.004), head + v(0.012, -side * 0.035, -0.008)], 0.0075, MATTE, segments=6, per=3))
        shape = [(-0.07, -0.02), (0.06, -0.026), (0.075, 0.012), (0.03, 0.03), (-0.06, 0.022)]
        shape = [(a * side, b) for a, b in shape]
        rig.add(plate(shape, MATTE, origin=head + v(0.018, 0, 0), u=LEFT, w=UP, depth=0.04, round=0.008, count=20, smooth=True))
        glass = [(a * 0.85, b * 0.8) for a, b in shape]
        rig.add(plate(glass, "mirror", origin=head + v(-0.022, 0, 0), u=LEFT, w=UP, depth=0.002, count=20, smooth=True))
        rig.add(sweep([head + v(0.022, side * -0.045, -0.013), head + v(0.023, side * 0.062, -0.017)], 0.0055, "lens_clear", segments=6, per=1))
    return grips


def engine(rig):
    case = [(0.44, 0.3), (0.5, 0.21), (0.66, 0.19), (0.84, 0.22), (0.92, 0.34), (0.88, 0.5), (0.72, 0.56), (0.55, 0.53), (0.45, 0.43)]
    rig.add(extrude_outline(case, -0.125, 0.125, ENGINE, round=0.02, count=36, smooth=True))
    head = [(0.52, 0.52), (0.7, 0.55), (0.73, 0.62), (0.68, 0.71), (0.53, 0.715), (0.48, 0.62)]
    rig.add(extrude_outline(head, -0.105, 0.105, HEAD, round=0.012, count=24))
    cam = [(0.52, 0.7), (0.68, 0.7), (0.66, 0.748), (0.54, 0.748)]
    rig.add(extrude_outline(cam, -0.085, 0.085, "alloy", round=0.01, count=16, smooth=True))
    for z in (0.585, 0.625, 0.665):
        rig.add(box(v(0.6, -0.107, z), (0.15, 0.006, 0.008), "engine"), mirror=True)
    rig.add(cover(v(0.707, -0.122, 0.393), 0.092, 0.034, CLUTCH, axis=(0, -1, 0), dome=0.25, segments=36))
    for k in range(8):
        a = 2 * math.pi * k / 8
        rig.add(disc(v(0.707 + math.cos(a) * 0.08, -0.152, 0.393 + math.sin(a) * 0.08), LEFT, 0.006, 0.006, "alloy", segments=6))
    rig.add(cover(v(0.68, 0.122, 0.37), 0.08, 0.022, ENGINE, axis=(0, 1, 0), dome=0.15, segments=24))
    frame = [(0.55, 0.752), (0.8, 0.76), (0.83, 0.7), (0.74, 0.665), (0.62, 0.69), (0.53, 0.705)]
    rig.add(extrude_outline(frame, 0.112, 0.13, FRAME, round=0.006, count=24, smooth=True), mirror=True)
    for x, z in ((0.6, 0.725), (0.76, 0.72), (0.7, 0.6), (0.57, 0.565), (0.5, 0.47)):
        rig.add(disc(v(x, -0.134, z), LEFT, 0.011, 0.01, "alloy", segments=8), mirror=True)
    shroud = [(0.37, 0.33), (0.5, 0.35), (0.565, 0.46), (0.55, 0.6), (0.47, 0.645), (0.39, 0.57), (0.35, 0.44)]
    rig.add(extrude_outline(shroud, -0.075, 0.075, MATTE, round=0.012))
    rig.add(shock(v(0.4, -0.085, 0.43), v(0.47, -0.085, 0.705), body_r=0.022, spring_r=0.031, wire_r=0.005, coils=6, spring=(0.18, 0.72), body="engine_black", spring_material=GOLD, eye="engine_black", segments=12))
    axis = v(0.07, 0, 0.275).normalized()
    rig.add(disc(v(0.4, -0.085, 0.43) + axis * 0.21, axis, 0.04, 0.012, GOLD, segments=14))
    rig.add(sweep([v(0.62, -0.1, 0.6), v(0.55, -0.11, 0.58), v(0.5, -0.1, 0.52), v(0.52, -0.09, 0.45)], 0.009, "alloy", segments=6, per=3))
    radiator = [(1.135, 0.255), (1.19, 0.25), (1.325, 0.63), (1.27, 0.65)]
    rig.add(extrude_outline(radiator, -0.15, 0.15, CORE, round=0.008))
    face = v(0.135, 0, 0.38).normalized()
    out = v(0.38, 0, -0.135).normalized()
    for k in range(1, 12):
        p = v(1.19, 0, 0.25).lerp(v(1.325, 0, 0.63), k / 12) + out * 0.002
        rig.add(box(p, (0.004, 0.27, 0.006), "grille", rotation=Matrix.Rotation(math.atan2(face.x, face.z), 3, "Y")))


SILENCER = [
    (0.8, 0.175, 0.09, 0.04, 0.04),
    (0.74, 0.19, 0.13, 0.075, 0.055),
    (0.6, 0.225, 0.15, 0.11, 0.07),
    (0.45, 0.26, 0.15, 0.1, 0.065),
    (0.37, 0.282, 0.135, 0.075, 0.068),
]


def prism(w, t, b):
    return [(w, 0.5 * t), (0.7 * w, t), (-0.7 * w, t), (-w, 0.5 * t), (-w, -0.35 * b), (-0.72 * w, -b), (0.72 * w, -b), (w, -0.35 * b)]


def exhaust(rig):
    rings = [ring(v(x, 0, z), LEFT, UP, prism(w, t, b)) for x, z, w, t, b in SILENCER]
    rig.add(loft(rings, TI))
    for side in (-1, 1):
        mouth = [(-0.034, -0.028), (0.03, -0.022), (0.026, 0.03), (-0.03, 0.022)]
        rig.add(plate([(a * side, b) for a, b in mouth], "grille", origin=v(0.372, side * 0.06, 0.28), u=LEFT, w=UP, depth=0.007))
        for dz in (0.035, -0.005):
            pts = []
            for x in (0.43, 0.55, 0.68):
                zc, w, t, b = stations_at(SILENCER, x)
                pts.append(v(x, side * (w + 0.002), zc + dz * (t / 0.1)))
            rig.add(sweep(pts, 0.004, "brushed", segments=4, per=2))
        shield = [(0.52, 0.35), (0.6, 0.345), (0.7, 0.3), (0.79, 0.285), (0.79, 0.225), (0.56, 0.26)]
        rig.add(extrude_outline(shield, side * 0.15, side * 0.157, MATTE, count=20, smooth=True))
        rig.add(sweep([v(0.75, side * 0.015, 0.25), v(0.85, side * 0.03, 0.2)], 0.02, TI, segments=10, per=1))
    letters = {
        "V": ([[(0, 1), (0.4, 0), (0.8, 1)]], RED),
        "4": ([[(0.6, 0), (0.6, 1), (0, 0.35), (0.8, 0.35)]], RED),
        "S": ([[(0.8, 1), (0.1, 1), (0, 0.55), (0.7, 0.45), (0.6, 0), (0, 0)]], WHITE),
    }
    x = 0.57
    for ch in "V4S":
        strokes, material = letters[ch]
        for stroke in strokes:
            pts = [v(x + (a + 0.25 * b) * 0.032, -0.161, 0.27 + b * 0.032 - (x - 0.57) * 0.2) for a, b in stroke]
            rig.add(sweep(pts, 0.004, material, segments=5, per=1))
        x += 0.04


def swingarm(rig):
    pivot = v(0.585, 0.1, 0.405)
    hub = v(0.0, 0.1, rig.rear_radius)
    path = [pivot, pivot.lerp(hub, 0.5) + v(0, 0.008, 0.015), hub + v(0.06, 0, 0)]
    profiles = [rounded_rect(0.05, 0.13, 0.02, 20), rounded_rect(0.048, 0.105, 0.02, 20), rounded_rect(0.045, 0.09, 0.02, 20)]
    rig.add(loft_path(path, profiles, FRAME, per=4, up=UP))
    rig.add(disc(hub, LEFT, 0.068, 0.05, FRAME, segments=28))
    rig.add(rod(pivot + v(0, -0.22, 0), pivot + v(0, 0.02, 0), 0.02, FRAME, segments=10))
    rig.add(caliper(rig.rear_axle, 0.1225, -0.072, angle=285, span=0.07, height=0.045, width=0.04, material=BREMBO))
    rig.add(chain(rig.rear_axle, 0.105, v(0.555, 0, 0.37), 0.042, 0.135, detail="band"))
    rig.add(disc(v(0.555, 0.135, 0.37), LEFT, 0.044, 0.008, "steel", segments=16))
    rig.add(disc(rig.rear_axle + v(0, 0.145, 0), LEFT, 0.062, 0.006, "engine_black", segments=20), "Wheel_R")
    rig.add(disc(rig.rear_axle + v(0, 0.153, 0), LEFT, 0.03, 0.012, "polished", segments=6), "Wheel_R")
    rig.add(disc(rig.rear_axle + v(0, -0.058, 0), LEFT, 0.046, 0.012, "engine_black", segments=24), "Wheel_R")
    rig.add(cover(rig.rear_axle + v(0, -0.064, 0), 0.032, 0.028, "polished", axis=(0, -1, 0), dome=0.35, segments=6), "Wheel_R")


def pegs(rig):
    points = []
    for side in (-1, 1):
        peg = v(0.405, side * 0.17, 0.385)
        hanger = [(0.36, 0.36), (0.43, 0.37), (0.5, 0.5), (0.47, 0.53), (0.38, 0.42)]
        rig.add(extrude_outline(hanger, side * 0.135, side * 0.145, FRAME, round=0.004))
        rig.add(rod(peg - v(0, side * 0.035, 0), peg + v(0, side * 0.04, 0), 0.011, "alloy", segments=8))
        rig.add(lever(peg + v(0.03, 0, -0.005), peg + v(0.14, side * 0.005, 0.02), "alloy", width=0.012))
        points.append(peg)
    return points


def build():
    front_rotors = [{"side": s, "radius": 0.165, "inner": 0.112, "offset": 0.072, "holes": 36, "carrier": None} for s in (-1, 1)]
    rear_rotor = [{"side": -1, "radius": 0.1225, "inner": 0.082, "offset": 0.072, "holes": 24, "carrier": RIM, "bolts": 5, "hub_radius": 0.05}]
    carriers = floating_carrier(-1, 0.112, 0.072) + floating_carrier(1, 0.112, 0.072)
    rig = Rig(
        WHEELBASE,
        front=forged_wheel(17, 0.12, 0.7, 3.5 * INCH, front_rotors, extra=carriers),
        rear=forged_wheel(17, 0.2, 0.6, 6.0 * INCH, rear_rotor, {"side": 1, "teeth": 41, "radius": 0.105, "offset": 0.132, "material": "alloy"}),
    )
    steer = front_end(rig)
    grips = cockpit(rig, steer)
    side_panels(rig)
    cowl(rig)
    screen(rig)
    nose_details(rig)
    winglets(rig)
    vents(rig)
    logo(rig)
    tank(rig)
    seat(rig)
    tail(rig)
    hugger(rig)
    engine(rig)
    exhaust(rig)
    swingarm(rig)
    rim_labels(rig.front_axle, 1.75 * INCH, rig, "Wheel_F")
    rim_labels(rig.rear_axle, 3.0 * INCH, rig, "Wheel_R")
    feet = pegs(rig)
    rig.rider(v(0.38, 0, 0.85), grips, feet, outfit="sport", helmet="sport", lean=66, hunch=0.03)
    return rig
