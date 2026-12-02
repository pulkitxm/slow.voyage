import math

from mathutils import Matrix, Vector

from bikekit import (
    LEFT,
    UP,
    Rig,
    box,
    caliper,
    chain,
    cover,
    disc,
    ellipse,
    ellipsoid,
    extrude_outline,
    finned,
    grip,
    headlamp,
    lamp_lens,
    lever,
    loft,
    loft_path,
    merge,
    mirror,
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

PAINT = "#0b0c0e"

PIN = "bullet500_pinstripe"
BADGE_RED = "bullet500_badge_red"
BADGE_DARK = "bullet500_badge_dark"
SEAT = "bullet500_seat"
BADGE_GOLD = "bullet500_badge_gold"
FIN_CORE = "bullet500_fin_core"
CASE = "bullet500_case"
PIPE = "bullet500_pipe"
RIB = "bullet500_rib"
GROOVE = "bullet500_groove"

TANK = [
    (0.512, 0.8, 0.04, 0.026, 0.026),
    (0.518, 0.803, 0.085, 0.04, 0.04),
    (0.535, 0.81, 0.112, 0.058, 0.055),
    (0.58, 0.824, 0.128, 0.08, 0.072),
    (0.65, 0.838, 0.138, 0.097, 0.086),
    (0.74, 0.848, 0.146, 0.1, 0.093),
    (0.83, 0.851, 0.149, 0.096, 0.094),
    (0.91, 0.851, 0.146, 0.086, 0.088),
    (0.962, 0.851, 0.13, 0.068, 0.066),
    (0.994, 0.851, 0.095, 0.047, 0.044),
    (1.01, 0.851, 0.045, 0.022, 0.02),
    (1.015, 0.851, 0.008, 0.005, 0.005),
]
TANK_N = 2.6

SEAT_STATIONS = [
    (-0.207, 0.81, 0.748, 0.075),
    (-0.2, 0.858, 0.74, 0.108),
    (-0.185, 0.874, 0.736, 0.118),
    (-0.1, 0.877, 0.735, 0.123),
    (0.05, 0.877, 0.736, 0.127),
    (0.11, 0.874, 0.738, 0.13),
    (0.14, 0.862, 0.74, 0.135),
    (0.175, 0.836, 0.742, 0.144),
    (0.215, 0.812, 0.744, 0.15),
    (0.27, 0.803, 0.746, 0.153),
    (0.37, 0.802, 0.748, 0.152),
    (0.44, 0.812, 0.752, 0.14),
    (0.49, 0.826, 0.76, 0.115),
    (0.53, 0.836, 0.775, 0.085),
    (0.56, 0.833, 0.79, 0.05),
    (0.572, 0.826, 0.8, 0.018),
]


def smooth_rows(rows, per):
    out = []
    count = len(rows)
    for i in range(count - 1):
        p0 = rows[max(0, i - 1)]
        p1 = rows[i]
        p2 = rows[i + 1]
        p3 = rows[min(count - 1, i + 2)]
        for s in range(per):
            t = s / per
            t2 = t * t
            t3 = t2 * t
            out.append(tuple(0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3) for a, b, c, d in zip(p0, p1, p2, p3)))
    out.append(rows[-1])
    return out


def lookup(rows, x):
    if x <= rows[0][0]:
        return rows[0]
    for a, b in zip(rows, rows[1:]):
        if a[0] <= x <= b[0]:
            f = (x - a[0]) / max(1e-9, b[0] - a[0])
            return tuple(p + (q - p) * f for p, q in zip(a, b))
    return rows[-1]


TANK_DENSE = smooth_rows(TANK, 3)


def tank_y(x, z):
    _, zc, half, up, down = lookup(TANK_DENSE, x)
    h = up if z >= zc else down
    t = min(1.0, abs(z - zc) / max(h, 1e-6))
    return half * max(0.0, 1.0 - t**TANK_N) ** (1.0 / TANK_N)


def register():
    register_material(PIN, "#d9d7cf", roughness=0.3, metallic=0.55)
    register_material(BADGE_RED, "#d2522b", roughness=0.42, metallic=0.05)
    register_material(BADGE_GOLD, "#c9a24a", roughness=0.3, metallic=0.85)
    register_material(FIN_CORE, "#2b2d30", roughness=0.55, metallic=0.5)
    register_material(CASE, "#8c9194", roughness=0.48, metallic=0.75)
    register_material(PIPE, "#9ba1a5", roughness=0.1, metallic=1.0)
    register_material(RIB, "#26272a", roughness=0.72, metallic=0.0)
    register_material(GROOVE, "#050505", roughness=1.0, metallic=0.0)
    register_material(BADGE_DARK, "#1a1b1d", roughness=0.4, metallic=0.3)
    register_material(SEAT, "#151515", roughness=0.62, metallic=0.0)


def crown_radius(rim, width, aspect, crown, y):
    rim_r = rim * 0.0254 / 2
    height = width * aspect
    half = width / 2
    a = math.acos(max(-1.0, min(1.0, y / half)))
    return rim_r + (1 - crown) * height + crown * height * math.sin(a)


def front_tread(rim, width, aspect, crown):
    bm = None
    for y in (-0.03, -0.012, 0.012, 0.03):
        w = 0.0018
        r0 = crown_radius(rim, width, aspect, crown, y - w)
        r1 = crown_radius(rim, width, aspect, crown, y + w)
        band = revolve([(r0 - 0.003, y - w), (r0 + 0.0004, y - w), (r1 + 0.0004, y + w), (r1 - 0.003, y + w)], GROOVE, segments=40)
        if bm is None:
            bm = band
        else:
            merge(bm, band)
    return bm


def rear_tread(rim, width, aspect, crown, count=36):
    bm = None
    for k in range(count):
        theta = 2 * math.pi * k / count
        rotation = Matrix.Rotation(-theta, 3, "Y")
        for y, shift in ((-0.026, 0.0), (0.026, 0.5)):
            r = crown_radius(rim, width, aspect, crown, y)
            spin = Matrix.Rotation(-shift * 2 * math.pi / count, 3, "Y")
            tilt = Matrix.Rotation(math.copysign(math.radians(25), y), 3, "X")
            lean = math.atan2(-y, 0.06)
            normal = Matrix.Rotation(-lean * 0.8, 3, "Z")
            matrix = spin @ rotation @ normal @ tilt
            part = box(spin @ rotation @ Vector((r - 0.0012, y, 0)), (0.003, 0.034, 0.005), GROOVE, rotation=matrix)
            if bm is None:
                bm = part
            else:
                merge(bm, part)
    w = 0.0022
    r0 = crown_radius(rim, width, aspect, crown, -w)
    merge(bm, revolve([(r0 - 0.003, -w), (r0 + 0.0003, -w), (r0 + 0.0003, w), (r0 - 0.003, w)], GROOVE, segments=40))
    return bm


def wheels():
    front = dict(
        rim=19,
        width=0.09,
        aspect=0.9,
        kind="laced",
        spokes=40,
        cross=3,
        flange=0.046,
        hub_width=0.05,
        hub_metal="alloy",
        rim_metal="chrome",
        spoke_metal="chrome",
        crown=0.6,
        segments=36,
        tread=RIB,
        extra=[front_tread(19, 0.09, 0.9, 0.6)],
        rotors=[{"side": 1, "radius": 0.14, "inner": 0.06, "offset": 0.066, "holes": 36, "carrier": None, "material": "steel"}],
    )
    rear = dict(
        rim=18,
        width=0.12,
        aspect=0.8,
        kind="laced",
        spokes=40,
        cross=3,
        flange=0.05,
        hub_width=0.06,
        hub_metal="alloy",
        rim_metal="chrome",
        spoke_metal="chrome",
        crown=0.5,
        segments=36,
        tread=RIB,
        extra=[rear_tread(18, 0.12, 0.8, 0.5)],
        rotors=[{"side": 1, "radius": 0.12, "inner": 0.062, "offset": 0.074, "holes": 24, "carrier": None, "material": "steel"}],
        sprocket_spec={"side": -1, "teeth": 38, "radius": 0.098, "offset": 0.085, "material": "steel"},
    )
    return front, rear


def tank(rig):
    rings = []
    for x, zc, half, up, down in TANK_DENSE:
        rings.append(ring(v(x, 0, zc), LEFT, UP, ellipse(half, up, down, n=TANK_N, count=20)))
    rig.add(loft(rings, "body"))
    seam = [v(x, 0, zc + up + 0.001) for x, zc, half, up, down in TANK_DENSE[3:-4]]
    rig.add(sweep(seam, 0.003, "body", segments=5, per=1))
    rig.add(ellipsoid(v(0.795, 0, 0.955), (0.046, 0.03, 0.016), "chrome", count=14, rows=6))
    rig.add(revolve([(0.0, 0.0), (0.024, 0.0), (0.026, 0.006), (0.02, 0.012), (0.0, 0.014)], "chrome", origin=v(0.8, 0, 0.963), axis=(0, 0, 1), segments=14, per=2))
    rig.add(box(v(0.76, 0, 0.96), (0.03, 0.016, 0.01), "chrome", bevel=0.003))

    def oval(cx, cz, a, front_b, rear_b, n, count, grow=0.0):
        points = []
        for k in range(count + 1):
            t = 2 * math.pi * k / count
            c = math.cos(t)
            s = math.sin(t)
            b = rear_b + (front_b - rear_b) * (c + 1) / 2 + grow
            x = cx + (a + grow) * math.copysign(abs(c) ** (2 / n), c)
            z = cz + b * math.copysign(abs(s) ** (2 / n), s)
            points.append(v(x, tank_y(x, z) + 0.0016, z))
        return points

    for grow, radius in ((0.0, 0.0026), (-0.012, 0.0017)):
        rig.add(sweep(oval(0.768, 0.858, 0.194, 0.072, 0.056, 2.6, 36, grow), radius, PIN, segments=3, per=1), mirror=True)

    def badge_plate(points, material, depth, lift, count=24, round=0.0015):
        bm = plate(points, material, origin=(0, -0.003, 0), u=(1, 0, 0), w=(0, 0, 1), depth=depth + 0.003, round=round, steps=1, count=count, smooth=True)
        for vert in bm.verts:
            vert.co.y += tank_y(vert.co.x, vert.co.z) + lift
        return bm

    wing = [(0.632, 0.897), (0.69, 0.904), (0.75, 0.905), (0.8, 0.898), (0.8, 0.858), (0.772, 0.857), (0.73, 0.864), (0.685, 0.875), (0.642, 0.888)]
    rig.add(badge_plate(wing, "polished", 0.004, 0.0), mirror=True)
    for z in (0.893, 0.881, 0.869):
        feather = [v(x, tank_y(x, z) + 0.0048, z) for x in (0.655 + (0.893 - z) * 1.2, 0.72, 0.785)]
        rig.add(sweep(feather, 0.0012, "chrome", segments=4, per=1), mirror=True)

    def shield(cx, cz, w, h, r):
        return [(cx + p.x, cz + p.y) for p in rounded_rect(w, h, r, 24)]

    rig.add(badge_plate(shield(0.826, 0.878, 0.072, 0.052, 0.012), BADGE_GOLD, 0.005, 0.0), mirror=True)
    rig.add(badge_plate(shield(0.826, 0.878, 0.064, 0.044, 0.008), BADGE_RED, 0.0065, 0.0), mirror=True)
    for cz, w in ((0.885, 0.03), (0.871, 0.042)):
        rig.add(badge_plate(shield(0.826, cz, w, 0.0035, 0.0017), BADGE_GOLD, 0.0075, 0.0, count=10, round=0.0), mirror=True)


def seat(rig):
    dense = smooth_rows(SEAT_STATIONS, 3)
    first, last, pitch = -0.17, 0.5, 0.03
    pleats = round((last - first) / pitch)
    rows = [row for row in dense if row[0] < first - 0.004]
    for k in range(pleats * 3 + 1):
        x = first + pitch * k / 3
        _, top, bottom, half = lookup(dense, x)
        rows.append((x, top + (-0.0045 if k % 3 == 0 else 0.001), bottom, half))
    rows += [row for row in dense if row[0] > last + 0.004]
    rings = []
    for x, top, bottom, half in rows:
        zc = bottom + 0.03
        rings.append(ring(v(x, 0, zc), LEFT, UP, ellipse(half, max(0.004, top - zc), 0.03, n=3.2, count=16)))
    rig.add(loft(rings, SEAT))
    piping = [v(x, half - 0.004, bottom + 0.032) for x, top, bottom, half in dense[2:-3]]
    rig.add(sweep(piping[::2], 0.004, SEAT, segments=4, per=1), mirror=True)
    rig.add(extrude_outline([(-0.19, 0.745), (0.5, 0.765), (0.5, 0.71), (0.1, 0.69), (-0.19, 0.705)], -0.1, 0.1, "trim_black", round=0.01, steps=1))


def backrest(rig):
    loop = [v(-0.03, 0.125, 0.762), v(-0.14, 0.127, 0.762), v(-0.183, 0.122, 0.774), v(-0.196, 0.112, 0.84), v(-0.193, 0.085, 0.9), v(-0.19, 0.0, 0.908)]
    rig.add(sweep(loop, 0.009, "chrome", segments=7, per=3), mirror=True)
    pad = [ring(v(-0.207 + 0.02 * k, 0, 0.918), LEFT, UP, ellipse(0.1, 0.028, 0.022, n=3.0, count=20)) for k in range(3)]
    pad[0] = ring(v(-0.21, 0, 0.918), LEFT, UP, ellipse(0.09, 0.022, 0.018, n=3.0, count=20))
    pad[-1] = ring(v(-0.168, 0, 0.918), LEFT, UP, ellipse(0.09, 0.022, 0.018, n=3.0, count=20))
    rig.add(loft(pad, SEAT, along=2))


def fender_shell(centre, radius, start, end, rows, section, material):
    grid = []
    for k in range(rows + 1):
        a = math.radians(start + (end - start) * k / rows)
        grid.append([centre + v(math.cos(a) * (radius + dr), y, math.sin(a) * (radius + dr)) for y, dr in section])
    return shell(grid, 0.004, material)


def rear_body(rig):
    axle = rig.rear_axle
    section = [(-0.086, -0.08), (-0.088, -0.04), (-0.086, -0.005), (-0.075, 0.012), (-0.045, 0.02), (0.0, 0.022), (0.045, 0.02), (0.075, 0.012), (0.086, -0.005), (0.088, -0.04), (0.086, -0.08)]
    path = [(axle.x + math.cos(math.radians(a)) * 0.352, axle.z + math.sin(math.radians(a)) * 0.352) for a in range(24, 104, 8)]
    path += [(-0.15, 0.692), (-0.24, 0.712), (-0.31, 0.72), (-0.35, 0.712), (-0.378, 0.688), (-0.39, 0.64), (-0.392, 0.56), (-0.392, 0.46)]
    points = resample([Vector(p) for p in path], 34, loop=False)
    grid = []
    for i, p in enumerate(points):
        a = points[max(0, i - 1)]
        b = points[min(len(points) - 1, i + 1)]
        t = (b - a).normalized()
        nx, nz = t.y, -t.x
        grid.append([v(p.x + nx * dr, y, p.y + nz * dr) for y, dr in section])
    rig.add(shell(grid, 0.004, "body"))
    rig.add(sweep([v(-0.27, 0.09, 0.705), v(-0.15, 0.09, 0.722), v(0.0, 0.092, 0.72), v(0.14, 0.092, 0.71)], 0.006, "body", segments=6, per=4), mirror=True)
    lens_centre = v(-0.43, 0, 0.7)
    rig.add(revolve([(0.0, -0.05), (0.05, -0.05), (0.056, -0.03), (0.057, -0.012)], "body", origin=lens_centre, axis=(-1, 0, 0), segments=28, per=1))
    rig.add(revolve([(0.054, -0.014), (0.058, -0.012), (0.06, -0.002), (0.058, 0.004), (0.05, 0.006)], "chrome", origin=lens_centre, axis=(-1, 0, 0), segments=28, per=1))
    rig.taillight(lamp_lens(lens_centre + v(0.002, 0, 0), (-1, 0, 0), 0.051, "lens_tail", depth=0.018))
    rig.add(box(v(-0.426, 0, 0.53), (0.006, 0.2, 0.125), "plate", bevel=0.002))
    rig.add(box(v(-0.42, 0, 0.53), (0.008, 0.21, 0.135), "frame_black", bevel=0.002))
    rig.add(box(v(-0.413, 0, 0.6), (0.02, 0.05, 0.03), "frame_black", bevel=0.004))
    for side in (-1, 1):
        rig.add(bullet_lamp(v(-0.385, side * 0.118, 0.7), v(-0.45, side * 0.125, 0.7)))
        rig.add(rod(v(-0.38, side * 0.05, 0.7), v(-0.39, side * 0.118, 0.7), 0.006, "chrome", segments=6))


def bullet_lamp(base, tip, radius=0.021):
    base = Vector(base)
    tip = Vector(tip)
    length = (tip - base).length
    axis = tip - base
    body = revolve([(0.0, 0.0), (radius * 0.5, 0.003), (radius * 0.9, length * 0.3), (radius, length * 0.62), (radius * 0.96, length * 0.8), (0.0, length * 0.8)], "chrome", origin=base, axis=axis, segments=10, per=1)
    lens = revolve([(radius * 0.97, length * 0.8), (radius * 0.9, length * 0.92), (radius * 0.55, length), (0.0, length * 1.02)], "lens_amber", origin=base, axis=axis, segments=10, per=1)
    merge(body, lens)
    return body


def shield_points(cx, cz, w, h, r):
    return [(cx + p.x, cz + p.y) for p in rounded_rect(w, h, r, 16)]


def side_boxes(rig):
    tool = [(0.125, 0.578), (0.14, 0.607), (0.32, 0.648), (0.348, 0.632), (0.353, 0.47), (0.336, 0.436), (0.3, 0.438), (0.145, 0.553)]
    rig.add(extrude_outline(tool, 0.07, 0.138, "body", round=0.016, steps=2, count=28, smooth=True), mirror=True)
    shape = outline(tool, 48, True)
    inset = []
    for i, p in enumerate(shape):
        t = (shape[(i + 1) % len(shape)] - shape[i - 1]).normalized()
        inset.append(v(p.x - t.y * 0.011, 0.1392, p.y + t.x * 0.011))
    rig.add(sweep(inset + [inset[0]], 0.0011, PIN, segments=3, per=1), mirror=True)
    rig.add(disc(v(0.318, 0.139, 0.606), LEFT, 0.013, 0.006, "chrome", segments=14), mirror=True)
    rig.add(disc(v(0.318, 0.142, 0.606), LEFT, 0.005, 0.003, BADGE_DARK, segments=10), mirror=True)
    cx, cz = 0.27, 0.556
    wing = [(cx - 0.045, cz + 0.006), (cx - 0.03, cz + 0.016), (cx, cz + 0.02), (cx + 0.03, cz + 0.016), (cx + 0.045, cz + 0.006), (cx + 0.03, cz - 0.004), (cx, cz - 0.008), (cx - 0.03, cz - 0.004)]
    rig.add(plate(wing, "chrome", origin=(0, 0.136, 0), depth=0.006, round=0.0015, steps=1, count=32, smooth=True), mirror=True)
    for dz in (0.008, 0.0, -0.008):
        for sx in (-1, 1):
            rig.add(sweep([v(cx + sx * 0.042, 0.1425, cz + dz * 0.5 + 0.004), v(cx + sx * 0.024, 0.1425, cz + dz + 0.004)], 0.0009, "polished", segments=3, per=1), mirror=True)
    rig.add(plate(shield_points(cx, cz + 0.006, 0.034, 0.016, 0.004), "polished", origin=(0, 0.137, 0), depth=0.0075, round=0.001, steps=1, count=20, smooth=True), mirror=True)
    rig.add(plate(shield_points(cx, cz + 0.006, 0.028, 0.006, 0.002), BADGE_DARK, origin=(0, 0.14, 0), depth=0.0055, count=12, smooth=True), mirror=True)
    rig.add(plate(shield_points(cx, cz - 0.011, 0.022, 0.011, 0.004), "polished", origin=(0, 0.137, 0), depth=0.0072, round=0.001, steps=1, count=16, smooth=True), mirror=True)
    rig.add(extrude_outline([(0.1, 0.705), (0.46, 0.725), (0.46, 0.55), (0.36, 0.5), (0.2, 0.55), (0.1, 0.63)], 0.03, 0.068, "trim_black", count=24, smooth=False), mirror=True)
    battery = [(0.408, 0.548), (0.56, 0.548), (0.565, 0.555), (0.565, 0.698), (0.558, 0.705), (0.41, 0.705), (0.404, 0.698), (0.404, 0.555)]
    rig.add(extrude_outline(battery, 0.04, 0.112, "trim_black", round=0.008, count=32, smooth=False), mirror=True)


def frame(rig, steer):
    head_low = steer.at_height(0.855)
    head_high = steer.at_height(1.0)
    rig.add(rod(head_low, head_high, 0.026, "frame_black", segments=12))
    rig.add(sweep([steer.at_height(0.97), v(0.88, 0, 0.83), v(0.66, 0, 0.765), v(0.5, 0, 0.735)], 0.02, "frame_black", segments=10, per=3))
    rig.add(sweep([steer.at_height(0.88), v(0.985, 0, 0.72), v(0.955, 0, 0.55), v(0.925, 0, 0.42)], 0.02, "frame_black", segments=10, per=3))
    rig.add(sweep([v(0.5, 0.0, 0.735), v(0.47, 0.075, 0.728), v(0.3, 0.09, 0.722), v(0.05, 0.092, 0.712), v(-0.26, 0.085, 0.705)], 0.014, "frame_black", segments=8, per=3), mirror=True)
    rig.add(sweep([v(0.47, 0.075, 0.728), v(0.468, 0.078, 0.55), v(0.445, 0.08, 0.385)], 0.016, "frame_black", segments=8, per=2), mirror=True)
    rig.add(sweep([v(0.445, 0.08, 0.385), v(0.3, 0.09, 0.53), v(0.105, 0.1, 0.66), v(-0.05, 0.094, 0.708)], 0.012, "frame_black", segments=8, per=3), mirror=True)
    plates = [(0.4, 0.27), (0.5, 0.24), (0.53, 0.3), (0.53, 0.5), (0.49, 0.52), (0.42, 0.48), (0.4, 0.4)]
    rig.add(extrude_outline(plates, 0.055, 0.075, "frame_black", round=0.004, count=28, smooth=False), mirror=True)
    pivot = v(0.445, 0, 0.375)
    rig.add(rod(pivot + v(0, -0.105, 0), pivot + v(0, 0.105, 0), 0.012, "steel", segments=10))
    rig.add(disc(pivot + v(0, -0.1, 0), LEFT, 0.022, 0.01, "chrome", segments=12), mirror=True)
    for side in (-1, 1):
        rig.add(loft_path([v(pivot.x, side * 0.088, pivot.z), v(0.22, side * 0.092, 0.35), v(0.0, side * 0.095, rig.rear_radius)], rounded_rect(0.03, 0.044, 0.008, 12), "frame_black", per=2, up=(0, side, 0)))
        rig.add(box(v(-0.005, side * 0.1, rig.rear_radius), (0.06, 0.008, 0.035), "frame_black", bevel=0.004))
        rig.add(disc(v(0.0, side * 0.108, rig.rear_radius), LEFT, 0.014, 0.012, "chrome", segments=10))
    rig.add(rod(v(0.0, -0.11, rig.rear_radius), v(0.0, 0.11, rig.rear_radius), 0.009, "steel", segments=8))
    rig.add(rod(v(-0.31, 0.098, 0.553), v(0.36, 0.11, 0.34), 0.006, "frame_black", segments=6), mirror=True)
    rig.add(sweep([v(0.35, 0.11, 0.34), v(0.36, 0.15, 0.338), v(0.362, 0.19, 0.338)], 0.011, "rubber", segments=8, per=1), mirror=True)


def forks(rig, steer):
    axle = rig.front_axle
    d = steer.direction
    spread = 0.098
    for side in (-1, 1):
        off = v(0, side * spread, 0)
        base = axle + off
        slider_top = base + d * 0.29
        rig.add(revolve([(0.0, -0.03), (0.022, -0.03), (0.026, -0.01), (0.027, 0.04), (0.027, 0.27), (0.029, 0.28), (0.029, 0.29), (0.0, 0.292)], "alloy", origin=base, axis=d, segments=16, per=1))
        rig.add(revolve([(0.0, 0.0), (0.031, 0.0), (0.031, 0.022), (0.0, 0.022)], "rubber", origin=slider_top - d * 0.005, axis=d, segments=16, per=1))
        top = axle + off + d * ((0.93 - axle.z) / d.z)
        rig.add(revolve([(0.0, 0.0), (0.029, 0.0), (0.0305, 0.02), (0.0305, (top - slider_top).length), (0.0, (top - slider_top).length)], "body", origin=slider_top + d * 0.012, axis=d, segments=16, per=1))
        rig.add(disc(base + v(0, side * 0.03, 0), LEFT, 0.014, 0.012, "chrome", segments=6))
    rig.add(triple_clamp(steer.leg(0.87).lerp(steer.at_height(0.87), 0.5), d, spread, "frame_black", thickness=0.03, radius=0.036))
    rig.add(triple_clamp(steer.leg(1.04).lerp(steer.at_height(1.04), 0.5), d, spread, "frame_black", thickness=0.022, radius=0.03))
    rig.add(rod(axle + v(0, -0.135, 0), axle + v(0, 0.135, 0), 0.009, "steel", segments=8))


def front_fender(rig):
    axle = rig.front_axle
    section = [(-0.066, -0.058), (-0.068, -0.02), (-0.064, 0.003), (-0.05, 0.014), (-0.025, 0.019), (0.0, 0.02), (0.025, 0.019), (0.05, 0.014), (0.064, 0.003), (0.068, -0.02), (0.066, -0.058)]
    rig.add(fender_shell(axle, 0.345, 46, 205, 20, section, "body"))
    for side in (-1, 1):
        y = side * 0.072
        a = math.radians(64)
        top = axle + v(math.cos(a) * 0.33, y, math.sin(a) * 0.33)
        rig.add(sweep([top, axle + v(0.07, y, 0.1), axle + v(0.035, y, 0.03)], 0.006, "frame_black", segments=6, per=3))
        b = math.radians(196)
        low = axle + v(math.cos(b) * 0.31, y, math.sin(b) * 0.31)
        rig.add(rod(low, axle + v(-0.03, y, -0.02), 0.006, "frame_black", segments=6))


def casquette(rig, steer):
    stations = [
        (0.975, 1.0, 0.06, 0.06, 0.06),
        (0.995, 0.99, 0.1, 0.08, 0.085),
        (1.03, 0.975, 0.124, 0.094, 0.105),
        (1.08, 0.968, 0.128, 0.1, 0.108),
        (1.12, 0.96, 0.118, 0.098, 0.1),
        (1.15, 0.955, 0.104, 0.095, 0.096),
        (1.16, 0.952, 0.096, 0.092, 0.092),
    ]
    rings = [ring(v(x, 0, zc), LEFT, UP, ellipse(half, up, down, n=2.7, count=28)) for x, zc, half, up, down in stations]
    rig.add(loft(rings, "body", along=2))
    centre = v(1.198, 0, 0.95)
    body, lens = headlamp(centre, (1, 0, 0), 0.094, depth=0.08, shell="chrome", bezel="chrome", segments=24)
    rig.add(body)
    rig.headlight(lens)
    visor = []
    for k in range(4):
        x = 1.196 + 0.012 * k
        row = []
        for j in range(15):
            a = math.radians(32 + 116 * j / 14)
            r = 0.1 + 0.0025 * k
            row.append(v(x, math.cos(a) * r, centre.z + math.sin(a) * r))
        visor.append(row)
    rig.add(shell(visor, 0.0018, "chrome"))
    dial = v(1.045, 0, 1.072)
    normal = Vector((-0.45, 0, 0.89)).normalized()
    rig.add(revolve([(0.0, 0.0), (0.05, 0.0), (0.05, 0.014), (0.043, 0.016), (0.0, 0.006)], ["chrome", "chrome", "chrome", "gauge"], origin=dial - normal * 0.006, axis=normal, segments=24, per=1))
    rig.add(disc(dial + normal * 0.009 + v(0.0, 0.0, 0.0), normal, 0.034, 0.002, "lens_clear", segments=20))
    rig.add(disc(v(1.1, 0, 1.064), (0.2, 0, 1), 0.012, 0.008, "chrome", segments=10))
    rig.add(box(v(1.1, 0, 0.862), (0.07, 0.16, 0.014), "frame_black", bevel=0.004))
    bracket = [v(1.075, -0.15, 0.805), v(1.1, -0.1, 0.83), v(1.115, 0.0, 0.838), v(1.1, 0.1, 0.83), v(1.075, 0.15, 0.805)]
    rig.add(loft_path(bracket, rounded_rect(0.04, 0.008, 0.003, 12), "chrome", per=3, up=UP))
    for side in (-1, 1):
        rig.add(bullet_lamp(v(1.035, side * 0.152, 0.788), v(1.125, side * 0.155, 0.784)))


def bars(rig):
    clamp = v(0.968, 0, 1.072)
    path = [clamp, v(0.968, 0.08, 1.078), v(0.952, 0.19, 1.104), v(0.915, 0.268, 1.112), v(0.875, 0.315, 1.106), v(0.828, 0.405, 1.098)]
    rig.add(sweep(path, 0.011, "chrome", segments=8, per=3), mirror=True)
    rig.add(box(clamp + v(0.0, 0.0, 0.01), (0.05, 0.1, 0.03), "chrome", bevel=0.008))
    grips = []
    axes = {}
    for side in (-1, 1):
        inner = v(0.868, side * 0.325, 1.105)
        outer = v(0.826, side * 0.41, 1.098)
        rig.add(grip(inner, outer, radius=0.017, material="rubber", end="chrome"))
        grips.append(inner.lerp(outer, 0.55))
        axes[side] = tuple((outer - inner).normalized())
        rig.add(box(v(0.88, side * 0.3, 1.108), (0.05, 0.045, 0.045), "trim_black", bevel=0.01))
        pivot = v(0.905, side * 0.305, 1.112)
        rig.add(lever(pivot, v(0.9, side * 0.43, 1.095), material="chrome", width=0.012))
        rig.add(mirror(v(0.905, side * 0.265, 1.12), v(0.86, side * 0.32, 1.285), radius=0.047, material="chrome", stalk="chrome", facing=(-1, side * 0.08, 0.1)))
    rig.add(box(v(0.912, -0.255, 1.135), (0.04, 0.05, 0.03), "trim_black", bevel=0.006))
    rig.add(sweep([v(0.89, -0.29, 1.1), v(0.96, -0.2, 1.06), v(1.03, -0.12, 0.95), v(1.06, -0.05, 0.86)], 0.005, "rubber", segments=6, per=4))
    rig.add(sweep([v(0.89, 0.29, 1.1), v(0.98, 0.22, 1.04), v(1.02, 0.14, 0.92), v(1.0, 0.05, 0.84)], 0.005, "rubber", segments=6, per=4))
    rig.add(sweep([v(0.915, -0.25, 1.13), v(1.02, -0.17, 1.0), v(1.12, 0.06, 0.8), v(1.28, 0.11, 0.55), v(1.33, 0.12, 0.42)], 0.005, "rubber", segments=6, per=4))
    return grips, axes


def engine(rig):
    case = [(0.47, 0.44), (0.53, 0.505), (0.66, 0.53), (0.8, 0.53), (0.87, 0.505), (0.905, 0.44), (0.9, 0.33), (0.86, 0.265), (0.78, 0.232), (0.62, 0.226), (0.52, 0.245), (0.47, 0.3), (0.458, 0.37)]
    rig.add(extrude_outline(case, -0.085, 0.085, CASE, round=0.02, steps=1, count=30, smooth=True))
    sump = [(0.5, 0.272), (0.52, 0.243), (0.62, 0.222), (0.78, 0.228), (0.86, 0.262), (0.875, 0.282), (0.7, 0.268)]
    rig.add(extrude_outline(sump, -0.09, 0.09, "engine_black", round=0.008, steps=1, count=20, smooth=True))
    gearbox = [(0.47, 0.44), (0.51, 0.485), (0.58, 0.5), (0.64, 0.49), (0.65, 0.3), (0.6, 0.268), (0.52, 0.274), (0.478, 0.32), (0.465, 0.38)]
    rig.add(extrude_outline(gearbox, -0.103, -0.08, CASE, round=0.01, count=32, smooth=True))
    timing = [(0.6, 0.44), (0.64, 0.484), (0.74, 0.498), (0.82, 0.486), (0.862, 0.45), (0.878, 0.39), (0.864, 0.322), (0.82, 0.28), (0.72, 0.262), (0.645, 0.272), (0.608, 0.31), (0.596, 0.38)]
    rig.add(extrude_outline(timing, -0.117, -0.08, "polished", round=0.016, count=36, smooth=True))
    rig.add(cover(v(0.805, -0.117, 0.39), 0.042, 0.011, "polished", axis=(0, -1, 0), dome=0.5, segments=20))
    rig.add(disc(v(0.805, -0.129, 0.39), LEFT, 0.03, 0.002, "chrome", segments=20, inner=0.024))
    rig.add(ellipsoid(v(0.69, -0.117, 0.4), (0.045, 0.008, 0.036), "polished", count=18, rows=5))
    rig.add(cover(v(0.555, -0.103, 0.38), 0.05, 0.01, CASE, axis=(0, -1, 0), dome=0.5, segments=18))
    for x, z in ((0.62, 0.43), (0.66, 0.475), (0.75, 0.488), (0.83, 0.468), (0.862, 0.4), (0.85, 0.33), (0.79, 0.285), (0.7, 0.275), (0.63, 0.3), (0.612, 0.37)):
        rig.add(disc(v(x, -0.118, z), LEFT, 0.005, 0.006, "chrome", segments=6))
    for x, z in ((0.49, 0.43), (0.55, 0.488), (0.5, 0.31), (0.57, 0.28)):
        rig.add(disc(v(x, -0.104, z), LEFT, 0.005, 0.006, "steel", segments=6))
    primary = [(0.5, 0.4), (0.56, 0.462), (0.68, 0.475), (0.78, 0.445), (0.825, 0.37), (0.795, 0.29), (0.68, 0.252), (0.55, 0.262), (0.494, 0.32)]
    rig.add(extrude_outline(primary, 0.08, 0.116, "polished", round=0.016, count=32, smooth=True))
    rig.add(cover(v(0.6, 0.116, 0.36), 0.062, 0.016, "polished", axis=(0, 1, 0), dome=0.5, segments=18))
    tilt = math.radians(5)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    base = v(0.765, 0, 0.49)
    rig.add(finned(base, axis, 0.046, (0.062, 0.056), (0.088, 0.076), 3, CASE, "alloy", shape="square", corner=0.3, pitch_ratio=0.45, count=12))
    barrel = base + axis * 0.046
    rig.add(finned(barrel, axis, 0.07, (0.07, 0.062), (0.104, 0.088), 5, "engine_black", "engine", shape="square", corner=0.26, pitch_ratio=0.42, count=16))
    head = barrel + axis * 0.07
    rig.add(finned(head, axis, 0.1, (0.086, 0.074), (0.116, 0.1), 8, FIN_CORE, "alloy", shape="square", corner=0.2, pitch_ratio=0.56, count=16))
    top = head + axis * 0.1
    for dx in (-0.054, 0.054):
        rig.add(box(top + v(dx, 0, 0.012), (0.1, 0.15, 0.03), "alloy", bevel=0.01))
    rig.add(box(top + v(0.0, 0, 0.004), (0.02, 0.12, 0.02), FIN_CORE, bevel=0.004))
    rig.add(box(head + axis * 0.03, (0.05, 0.21, 0.04), FIN_CORE, bevel=0.01))
    rig.add(rod(head + axis * 0.03 + v(-0.07, 0, 0.0), v(0.56, 0, 0.63), 0.024, "trim_black", segments=12))
    rig.add(rod(head + axis * 0.05 + v(0.0, -0.1, 0.0), head + axis * 0.05 + v(0.0, -0.126, 0.012), 0.008, "rubber", segments=6))
    rig.add(box(v(0.77, -0.075, 0.505), (0.06, 0.006, 0.026), "polished", bevel=0.002))
    rig.add(sweep([v(0.555, -0.03, 0.72), v(0.6, -0.035, 0.63), v(0.66, -0.04, 0.6)], 0.006, "rubber", segments=6, per=3))
    rig.add(disc(v(0.925, -0.04, 0.545), (0.6, -0.8, 0), 0.034, 0.02, "frame_black", segments=18))
    rig.add(rod(v(0.6, 0.0, 0.226), v(0.82, 0.0, 0.226), 0.018, "alloy", segments=10))
    return head + axis * 0.035 + v(0.11, -0.03, 0.0)


def exhaust(rig, port):
    header = [port, port + v(0.05, -0.03, -0.02), v(0.975, -0.1, 0.565), v(0.968, -0.112, 0.44), v(0.93, -0.12, 0.3), v(0.87, -0.128, 0.235), v(0.75, -0.136, 0.218), v(0.58, -0.145, 0.226), v(0.43, -0.154, 0.25)]
    rig.add(sweep(header, 0.0185, PIPE, segments=12, per=4))
    start = v(0.46, -0.156, 0.252)
    end = v(-0.45, -0.16, 0.262)
    length = (end - start).length
    profile = [(0.0, 0.0), (0.019, 0.0), (0.022, 0.015), (0.03, 0.04), (0.04, 0.07), (0.046, 0.1), (0.047, 0.13), (0.047, 0.76), (0.045, 0.775), (0.037, 0.795), (0.027, 0.808), (0.025, 0.815), (0.025, length - 0.02), (0.028, length - 0.006), (0.029, length - 0.002), (0.02, length), (0.0, length)]
    materials = [PIPE] * (len(profile) - 3) + ["engine_black", "engine_black"]
    rig.add(revolve(profile, materials, origin=start, axis=end - start, segments=22, per=1))
    rig.add(disc(start + (end - start).normalized() * 0.4, (0, -1, 0), 0.02, 0.01, "frame_black", segments=10))
    rig.add(sweep([v(0.28, -0.12, 0.3), v(0.26, -0.135, 0.282)], 0.008, "frame_black", segments=6, per=1))


def drivetrain(rig):
    front = v(0.5, -0.085, 0.335)
    rig.add(disc(front, LEFT, 0.042, 0.008, "steel", segments=16))
    rig.add(chain(rig.rear_axle + v(0, -0.085, 0), 0.098, front, 0.042, -0.085, detail="band", pitch=0.03))
    axle = rig.rear_axle
    path = [axle + v(math.cos(math.radians(a)) * 0.112, -0.088, math.sin(math.radians(a)) * 0.112) for a in (165, 130, 98, 72)]
    path += [front + v(-0.04, -0.003, 0.058)]
    rig.add(loft_path(path, rounded_rect(0.012, 0.042, 0.004, 12), "frame_black", per=3, up=(0, -1, 0)))
    sector = []
    for k in range(9):
        a = math.radians(40 + 130 * k / 8)
        sector.append((axle.x + math.cos(a) * 0.118, axle.z + math.sin(a) * 0.118))
    for k in range(9):
        a = math.radians(170 - 130 * k / 8)
        sector.append((axle.x + math.cos(a) * 0.075, axle.z + math.sin(a) * 0.075))
    rig.add(plate(sector, "frame_black", origin=(0, -0.112, 0), depth=0.004))


def controls(rig):
    shaft = v(0.566, -0.104, 0.33)
    rig.add(rod(shaft, shaft + v(0, -0.03, 0), 0.016, "chrome", segments=10))
    kick = [shaft + v(0, -0.03, 0), v(0.568, -0.142, 0.38), v(0.575, -0.146, 0.46), v(0.585, -0.142, 0.53)]
    rig.add(loft_path(kick, rounded_rect(0.016, 0.026, 0.007, 12), "chrome", per=3, up=(0, -1, 0)))
    rig.add(rod(v(0.585, -0.136, 0.534), v(0.575, -0.2, 0.548), 0.014, "rubber", segments=10))
    rig.add(sweep([v(0.57, -0.1, 0.3), v(0.65, -0.145, 0.285), v(0.73, -0.15, 0.275)], 0.007, "frame_black", segments=6, per=3))
    rig.add(box(v(0.74, -0.15, 0.275), (0.04, 0.035, 0.01), "rubber", bevel=0.003))
    pivot = v(0.56, 0.1, 0.235)
    rig.add(rod(pivot, pivot + v(0, 0.04, 0), 0.012, "frame_black", segments=8))
    rig.add(sweep([pivot + v(0, 0.04, 0), v(0.64, 0.148, 0.222), v(0.72, 0.152, 0.232), v(0.755, 0.152, 0.262)], 0.007, "frame_black", segments=6, per=3))
    rig.add(rod(v(0.755, 0.145, 0.266), v(0.755, 0.185, 0.266), 0.009, "rubber", segments=8))
    rig.add(sweep([pivot + v(0, 0.04, 0), v(0.5, 0.15, 0.25), v(0.47, 0.152, 0.268)], 0.007, "frame_black", segments=6, per=3))
    rig.add(rod(v(0.47, 0.145, 0.27), v(0.47, 0.18, 0.27), 0.009, "rubber", segments=8))
    rig.add(sweep([v(0.5, 0.09, 0.26), v(0.42, 0.115, 0.245), v(0.29, 0.13, 0.25)], 0.009, "frame_black", segments=6, per=3))
    pegs = []
    for side in (-1, 1):
        peg = v(0.6, side * 0.2, 0.305)
        rig.add(rod(v(0.6, side * 0.07, 0.3), v(0.6, side * 0.15, 0.302), 0.012, "frame_black", segments=8))
        rig.add(revolve([(0.0, 0.0), (0.016, 0.0), (0.018, 0.01), (0.018, 0.085), (0.0, 0.09)], "rubber", origin=v(0.6, side * 0.15, 0.303), axis=(0, side, 0), segments=10, per=1))
        pegs.append(peg)
    return pegs


def build():
    register()
    front, rear = wheels()
    rig = Rig(1.38, front, rear)
    steer = rig.steering(rake=27, offset=0.05)
    rig.add(caliper(rig.front_axle, 0.14, 0.068, angle=162, span=0.075, height=0.045, width=0.05, material="caliper_black"))
    rig.add(caliper(rig.rear_axle, 0.12, 0.076, angle=305, span=0.06, height=0.04, width=0.045, material="caliper_black"))
    frame(rig, steer)
    forks(rig, steer)
    front_fender(rig)
    casquette(rig, steer)
    tank(rig)
    seat(rig)
    backrest(rig)
    rear_body(rig)
    side_boxes(rig)
    port = engine(rig)
    exhaust(rig, port)
    drivetrain(rig)
    pegs = controls(rig)
    for side in (-1, 1):
        rig.add(shock(v(0.02, side * 0.112, 0.345), v(0.105, side * 0.112, 0.66), body_r=0.018, spring_r=0.03, wire_r=0.0042, coils=7, spring=(0.14, 0.72), body="chrome", spring_material="chrome", eye="frame_black", segments=8))
        top = v(0.105, side * 0.112, 0.66)
        d = (top - v(0.02, side * 0.112, 0.345)).normalized()
        rig.add(revolve([(0.0, 0.0), (0.034, 0.0), (0.036, 0.01), (0.036, 0.06), (0.03, 0.068), (0.0, 0.068)], "chrome", origin=top - d * 0.1, axis=d, segments=16, per=1))
    grips, axes = bars(rig)
    rig.rider(v(0.3, 0, 0.812), grips, pegs, outfit="classic", helmet="open", grip_axes=axes)
    return rig
