import math

from mathutils import Vector

from bikekit import (
    LEFT,
    UP,
    Rig,
    box,
    cable,
    caliper,
    catmull,
    chain,
    cover,
    disc,
    ellipse,
    ellipsoid,
    extrude_outline,
    finned,
    fork_leg,
    grip,
    headlamp,
    indicator,
    lamp_lens,
    lever,
    loft,
    loft_path,
    mirror,
    muffler,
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

PAINT = "#5c0e0f"

GOLD = register_material("classic350_gold", "#c9a04e", roughness=0.3, metallic=0.75)
CREAM = register_material("classic350_cream", "#ece2c8", roughness=0.4, metallic=0.1)
BADGE_RED = register_material("classic350_badge_red", "#7d1714", roughness=0.35, metallic=0.2)
SEAT = register_material("classic350_seat", "#4a2e26", roughness=0.72, metallic=0.0)
PAD = register_material("classic350_kneepad", "#262626", roughness=0.85, metallic=0.0)
PLATE = register_material("classic350_plate", "#55585a", roughness=0.5, metallic=0.4)
BARREL = register_material("classic350_barrel", "#18191a", roughness=0.62, metallic=0.2)
FIN = register_material("classic350_fin_edge", "#8f9395", roughness=0.4, metallic=0.8)
SUMP = register_material("classic350_sump", "#202123", roughness=0.55, metallic=0.3)
PAN = register_material("classic350_seat_pan", "#141414", roughness=0.6, metallic=0.1)
DIAL = register_material("classic350_dial", "#d9d3c2", roughness=0.45, metallic=0.0)
NEEDLE = register_material("classic350_needle", "#c4361f", roughness=0.4, metallic=0.0)

WHEELBASE = 1.39
RAKE = 24.0
OFFSET = 0.035


def table(points):
    dense = catmull([Vector(p) for p in points], 10)
    xs = [p.x for p in dense]
    ys = [p.y for p in dense]

    def at(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        for i in range(len(xs) - 1):
            if xs[i] <= x <= xs[i + 1]:
                f = (x - xs[i]) / max(xs[i + 1] - xs[i], 1e-9)
                return ys[i] + (ys[i + 1] - ys[i]) * f
        return ys[-1]

    return at


def split_profile(half, top, bottom, n_top=2.2, n_bottom=3.0, count=32):
    out = []
    for s in range(count):
        t = 2 * math.pi * s / count
        c = math.cos(t)
        sn = math.sin(t)
        n = n_top if sn >= 0 else n_bottom
        a = half * math.copysign(abs(c) ** (2 / n), c)
        b = (top if sn >= 0 else bottom) * math.copysign(abs(sn) ** (2 / n), sn)
        out.append(Vector((a, b)))
    return out


TANK_REAR = 0.552
TANK_FRONT = 1.065
TANK_TOP = table([(0.552, 0.775), (0.585, 0.845), (0.65, 0.905), (0.74, 0.935), (0.86, 0.947), (0.97, 0.94), (1.03, 0.915), (1.065, 0.87)])
TANK_BOTTOM = table([(0.552, 0.752), (0.585, 0.735), (0.7, 0.72), (0.86, 0.712), (0.97, 0.72), (1.03, 0.74), (1.065, 0.79)])
TANK_HALF = table([(0.552, 0.04), (0.585, 0.115), (0.64, 0.15), (0.72, 0.17), (0.82, 0.178), (0.92, 0.172), (1.0, 0.148), (1.045, 0.11), (1.065, 0.07)])
TANK_WAIST = 0.42


def tank_section(x):
    top = TANK_TOP(x)
    bottom = TANK_BOTTOM(x)
    centre = bottom + (top - bottom) * TANK_WAIST
    return centre, TANK_HALF(x), top - centre, centre - bottom


def tank_y(x, z, n_top=2.2, n_bottom=3.0):
    centre, half, up, down = tank_section(x)
    dz = z - centre
    h = up if dz >= 0 else down
    n = n_top if dz >= 0 else n_bottom
    r = min(abs(dz) / max(h, 1e-6), 0.999)
    return half * (1 - r**n) ** (1 / n)


def tank_point(x, z, side, lift=0.0):
    y = tank_y(x, z)
    e = 0.004
    dydx = (tank_y(x + e, z) - tank_y(x - e, z)) / (2 * e)
    dydz = (tank_y(x, z + e) - tank_y(x, z - e)) / (2 * e)
    normal = Vector((-dydx, 1.0, -dydz)).normalized()
    normal.y *= side
    return Vector((x, side * y, z)) + normal * lift, normal


PAD_REAR = 0.598
PAD_FRONT = 0.79


def pad_shape(t):
    rear = math.sin(0.5 * math.pi * min(t / 0.3, 1.0)) ** 0.55
    f = max(t - 0.3, 0.0) / 0.7
    front = max(1 - f**1.7, 0.0) ** 0.65
    return rear * front


def pad_band(x):
    t = (x - PAD_REAR) / (PAD_FRONT - PAD_REAR)
    low = TANK_BOTTOM(x) + 0.022
    high = min(TANK_TOP(x) - 0.032, 0.89)
    shape = pad_shape(min(max(t, 0.0), 1.0))
    mid = (low + high) / 2 - (1 - shape) * (high - low) * 0.22
    return mid, max((high - low) / 2 * shape, 0.002)


def tank_oval(cx, cz, rx, rz, side, lift, thickness, material, rows=9, cols=7):
    grid = []
    for k in range(rows):
        u = -1 + 2 * k / (rows - 1)
        x = cx + rx * u
        h = max(rz * max(1 - u * u, 0.0) ** 0.5, 0.0008)
        grid.append([tank_point(x, cz + h * (-1 + 2 * j / (cols - 1)), side, lift)[0] for j in range(cols)])
    return shell(grid, thickness, material)


def tank_curve(points, side, lift, count):
    dense = catmull([Vector(p) for p in points], 8)
    path = resample([Vector((p.x, p.y)) for p in dense], count, loop=False, smooth=False)
    return [tank_point(p.x, p.y, side, lift)[0] for p in path]


def build_tank(rig):
    rings = []
    stations = [TANK_REAR + (TANK_FRONT - TANK_REAR) * k / 15 for k in range(16)]
    for x in stations:
        centre, half, up, down = tank_section(x)
        rings.append(ring(v(x, 0, centre), LEFT, UP, split_profile(max(half, 0.01), max(up, 0.008), max(down, 0.008), count=32)))
    rig.add(loft(rings, "body", along=2))
    rows = 13
    xs = [PAD_REAR + (PAD_FRONT - PAD_REAR) * k / (rows - 1) for k in range(rows)]
    for side in (-1, 1):
        grid = []
        for x in xs:
            mid, half = pad_band(x)
            grid.append([tank_point(x, mid + half * (-1 + 2 * j / 6), side, 0.004)[0] for j in range(7)])
        rig.add(shell(grid, 0.006, PAD))
        for j in range(1, 5):
            rib = []
            for x in xs[1:-1]:
                mid, half = pad_band(x)
                rib.append(tank_point(x, mid + half * (-1 + 2 * j / 5) * 0.92, side, 0.0095)[0])
            rig.add(sweep(rib, 0.0024, PAD, segments=4, per=1))
        cx, cz = 0.885, 0.832
        rig.add(tank_oval(cx, cz, 0.057, 0.036, side, 0.0035, 0.004, GOLD))
        rig.add(tank_oval(cx, cz, 0.05, 0.029, side, 0.0062, 0.003, CREAM))
        for dz, letters, width in ((0.008, 5, 0.044), (-0.008, 7, 0.064)):
            for i in range(letters):
                lx = cx - width / 2 + width * i / (letters - 1)
                stroke = [tank_point(lx - 0.001, cz + dz - 0.0036, side, 0.0085)[0], tank_point(lx + 0.001, cz + dz + 0.0036, side, 0.0085)[0]]
                rig.add(sweep(stroke, 0.0019, BADGE_RED, segments=3, per=1))
        stripe = [(1.04, TANK_BOTTOM(1.04) + 0.016), (0.98, TANK_BOTTOM(0.98) + 0.011), (0.88, TANK_BOTTOM(0.88) + 0.011), (0.76, TANK_BOTTOM(0.76) + 0.011), (0.66, TANK_BOTTOM(0.66) + 0.011), (0.606, 0.762), (0.588, 0.79), (0.59, 0.82), (0.607, 0.848), (0.635, 0.874)]
        rig.add(sweep(tank_curve(stripe, side, 0.0015, 30), 0.0018, GOLD, segments=4, per=1))
    for side in (-1, 1):
        line = []
        for k in range(14):
            x = 0.6 + (1.0 - 0.6) * k / 13
            y = side * 0.085 * (TANK_HALF(x) / 0.172)
            centre, half, up, down = tank_section(x)
            r = min(abs(y) / half, 0.999)
            z = centre + up * (1 - r**2.2) ** (1 / 2.2)
            line.append(v(x, y, z + 0.0015))
        rig.add(sweep(line, 0.0016, GOLD, segments=4, per=2))
    cap = v(0.86, 0, TANK_TOP(0.86) + 0.004)
    rig.add(ellipsoid(cap, (0.045, 0.032, 0.012), "polished", count=16, rows=6))
    rim = [cap + v(math.cos(2 * math.pi * k / 16) * 0.036, math.sin(2 * math.pi * k / 16) * 0.025, 0.0075) for k in range(16)]
    rig.add(sweep(rim + rim[:1], 0.0022, "brushed", segments=4, per=1))
    rig.add(ellipsoid(cap + v(0, 0, 0.011), (0.018, 0.013, 0.004), "brushed", count=12, rows=3))


def seat_loft(stations, material, count=24):
    rings = []
    for x, top, half, thick in stations:
        up = thick * 0.42
        rings.append(ring(v(x, 0, top - up), LEFT, UP, split_profile(half, up, thick - up, n_top=3.0, n_bottom=4.5, count=count)))
    return loft(rings, material, along=2)


def pan_loft(stations, material, count=20):
    rings = []
    for x, top, half, thick in stations:
        rings.append(ring(v(x, 0, top - thick + 0.006), LEFT, UP, split_profile(half * 1.02, 0.012, 0.012, n_top=4.0, n_bottom=4.0, count=count)))
    return loft(rings, material, along=1)


def build_seat(rig):
    rider = [
        (0.59, 0.786, 0.045, 0.035),
        (0.55, 0.785, 0.068, 0.05),
        (0.5, 0.789, 0.102, 0.064),
        (0.44, 0.796, 0.138, 0.078),
        (0.37, 0.806, 0.165, 0.093),
        (0.3, 0.823, 0.178, 0.108),
        (0.24, 0.847, 0.18, 0.122),
        (0.2, 0.862, 0.174, 0.13),
        (0.176, 0.867, 0.155, 0.13),
        (0.162, 0.86, 0.11, 0.115),
    ]
    rig.add(seat_loft(rider, SEAT))
    rig.add(pan_loft(rider[1:], PAN))
    pillion = [
        (0.175, 0.83, 0.1, 0.055),
        (0.155, 0.845, 0.124, 0.068),
        (0.09, 0.851, 0.132, 0.072),
        (0.01, 0.848, 0.128, 0.07),
        (-0.035, 0.84, 0.112, 0.062),
        (-0.055, 0.826, 0.075, 0.045),
    ]
    rig.add(seat_loft(pillion, SEAT, count=24))
    rig.add(pan_loft(pillion[1:-1], PAN, count=16))
    for side in (-1, 1):
        rig.add(sweep([v(0.2, side * 0.07, 0.74), v(0.21, side * 0.08, 0.705)], 0.008, "frame_black", segments=6, per=1))
        for x in (0.12, -0.01):
            rig.add(rod(v(x, side * 0.085, 0.79), v(x, side * 0.088, 0.705), 0.007, "frame_black", segments=6))
        rig.add(rod(v(0.06, side * 0.155, 0.795), v(0.07, side * 0.09, 0.705), 0.006, "chrome", segments=6))
    rail = [v(0.19, -0.13, 0.735), v(0.13, -0.152, 0.79), v(0.02, -0.155, 0.8), v(-0.07, -0.13, 0.806), v(-0.1, 0, 0.81), v(-0.07, 0.13, 0.806), v(0.02, 0.155, 0.8), v(0.13, 0.152, 0.79), v(0.19, 0.13, 0.735)]
    rig.add(sweep(rail, 0.0095, "chrome", segments=8, per=4))
    return v(0.36, 0, 0.808)


def fender(centre, radius, a0, a1, width, valance, material, steps=24, crown=0.016):
    half = width / 2
    columns = [(-half, -valance), (-half, -valance * 0.55), (-half + 0.003, -0.012), (-half * 0.82, 0.004), (-half * 0.5, crown * 0.8), (0.0, crown)]
    columns = columns + [(-y, r) for y, r in reversed(columns[:-1])]
    grid = []
    for k in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * k / steps)
        base = radius(math.degrees(a)) if callable(radius) else radius
        grid.append([centre + v(math.cos(a) * (base + dr), y, math.sin(a) * (base + dr)) for y, dr in columns])
    return shell(grid, 0.004, material)


def fender_stripes(rig, centre, radius, a0, a1, offset, lift):
    for side in (-1, 1):
        points = []
        for k in range(15):
            a = math.radians(a0 + (a1 - a0) * k / 14)
            base = radius(math.degrees(a)) if callable(radius) else radius
            r = base + lift
            points.append(centre + v(math.cos(a) * r, side * offset, math.sin(a) * r))
        rig.add(sweep(points, 0.0016, GOLD, segments=3, per=1))


def rear_radius(angle):
    return table([(55, 0.39), (75, 0.405), (95, 0.41), (125, 0.405), (150, 0.39), (172, 0.375)])(angle)


def build_frame(rig, steer, pivot):
    head_low = steer.at_height(0.79)
    head_high = steer.at_height(0.99)
    rig.add(rod(head_low, head_high, 0.03, "frame_black", segments=14))
    rig.add(sweep([steer.at_height(0.95) + v(-0.02, 0, 0), v(0.86, 0, 0.735), v(0.62, 0, 0.71), v(0.46, 0, 0.69)], 0.024, "frame_black", segments=10, per=4))
    for side in (-1, 1):
        down = [
            steer.at_height(0.86) + v(-0.01, side * 0.03, 0),
            v(1.0, side * 0.06, 0.66),
            v(0.965, side * 0.072, 0.42),
            v(0.945, side * 0.08, 0.26),
            v(0.9, side * 0.088, 0.2),
            v(0.78, side * 0.09, 0.19),
            v(0.58, side * 0.09, 0.195),
            v(0.52, side * 0.09, 0.26),
            v(0.505, side * 0.09, pivot.z),
            v(0.48, side * 0.088, 0.58),
            v(0.44, side * 0.085, 0.68),
        ]
        rig.add(sweep(down, 0.016, "frame_black", segments=8, per=3))
        rig.add(sweep([v(0.5, side * 0.07, 0.69), v(0.3, side * 0.085, 0.7), v(0.1, side * 0.088, 0.71), v(-0.05, side * 0.088, 0.705)], 0.014, "frame_black", segments=8, per=4))
        rig.add(sweep([v(0.49, side * 0.09, 0.47), v(0.3, side * 0.1, 0.6), v(0.15, side * 0.1, 0.69)], 0.014, "frame_black", segments=8, per=3))
        rig.add(sweep([v(0.47, side * 0.125, 0.205), v(0.2, side * 0.125, 0.35), v(-0.29, side * 0.118, 0.565)], 0.012, "frame_black", segments=8, per=2))
        stay = []
        for k in range(12):
            a = math.radians(60 + (166 - 60) * k / 11)
            r = rear_radius(math.degrees(a)) - 0.068
            stay.append(rig.rear_axle + v(math.cos(a) * r, side * 0.108, math.sin(a) * r))
        rig.add(sweep(stay, 0.009, "frame_black", segments=6, per=2))
    rig.add(sweep([v(0.5, -0.09, pivot.z), v(0.5, 0.09, pivot.z)], 0.012, "chrome", segments=8, per=1))
    guard = [v(0.36, 0.13, 0.69), v(0.16, 0.175, 0.69), v(-0.18, 0.175, 0.64), v(-0.24, 0.17, 0.56), v(-0.05, 0.17, 0.47), v(0.18, 0.15, 0.4)]
    rig.add(sweep(guard, 0.008, "frame_black", segments=6, per=4))
    for x0, z0, z1 in ((0.08, 0.68, 0.44), (-0.08, 0.66, 0.5)):
        rig.add(sweep([v(x0, 0.174, z0), v(x0 + 0.03, 0.172, z1)], 0.006, "frame_black", segments=6, per=1))


def front_radius(angle):
    return table([(52, 0.356), (64, 0.37), (80, 0.38), (110, 0.383), (150, 0.379), (205, 0.37)])(angle)


def build_fork(rig, steer):
    axle = rig.front_axle
    spacing = 0.103
    top_z = 0.995
    for side in (-1, 1):
        off = v(0, side * spacing, 0)
        top = steer.leg(top_z) + off
        rig.add(fork_leg(top, axle + off, stanchion=0.0205, slider=0.03, slider_len=0.2, upper="chrome", lower="alloy", cap="chrome"))
        d = steer.direction
        rig.add(revolve([(0.0, 0.0), (0.03, 0.0), (0.035, 0.02), (0.035, 0.36), (0.031, 0.38), (0.0, 0.38)], "body", origin=steer.leg(0.6) + off, axis=d, segments=16))
        refl = steer.leg(0.46) + off + v(0.028, side * 0.012, 0)
        rig.add(box(refl, (0.012, 0.012, 0.055), "lens_amber", rotation=None, bevel=0.003))
        for angle, start in ((66, axle + off + v(0.035, side * 0.012, 0.035)), (122, axle + off + v(-0.02, side * 0.004, 0.12))):
            a = math.radians(angle)
            r = front_radius(angle) - 0.03
            rig.add(sweep([start, axle + v(math.cos(a) * r, side * 0.081, math.sin(a) * r)], 0.0055, "frame_black", segments=6, per=1))
    for z in (0.79, 0.962):
        centre = steer.leg(z).lerp(steer.at_height(z), 0.45)
        rig.add(triple_clamp(centre, steer.direction, spacing, "frame_black" if z > 0.9 else "body", thickness=0.028, radius=0.036, stem=0.03))
    rig.add(rod(axle + v(0, -spacing - 0.04, 0), axle + v(0, spacing + 0.04, 0), 0.009, "chrome", segments=8))
    rig.add(caliper(axle, 0.15, -0.072, angle=160, span=0.085, height=0.05, width=0.05, material="caliper_black"))
    rig.add(disc(axle + v(0, -0.058, 0), LEFT, 0.062, 0.003, "steel", segments=24, inner=0.05), "Wheel_F")
    sensor = axle + v(-0.05, -0.066, 0.045)
    rig.add(box(sensor, (0.018, 0.014, 0.022), "trim_black", bevel=0.003))
    rig.add(cable([sensor + v(0, -0.004, 0.01), steer.leg(0.45) + v(-0.03, -0.122, 0), steer.leg(0.7) + v(-0.035, -0.125, 0), steer.leg(0.86) + v(-0.05, -0.1, 0)], 0.0028, "rubber", per=4))
    a = math.radians(152)
    hose_start = axle + v(math.cos(a) * 0.15, -0.085, math.sin(a) * 0.15)
    hose = [hose_start, steer.leg(0.5) + v(0.035, -0.128, 0), steer.leg(0.72) + v(0.045, -0.132, 0), steer.leg(0.86) + v(0.06, -0.15, 0), v(1.04, -0.2, 1.0), v(0.975, -0.205, 1.06)]
    rig.add(cable(hose, 0.0045, "rubber", per=5))


def build_nacelle(rig, steer):
    dx = steer.leg(0.93).x - 1.111
    lamp_centre = v(1.25 + dx, 0, 0.93)
    shell_part, lens = headlamp(lamp_centre, (1, 0, 0), 0.09, depth=0.05, shell="body", bezel="chrome", segments=24)
    rig.add(shell_part)
    rig.headlight(lens)
    visor = []
    steps = 14
    for k in range(steps + 1):
        a = math.radians(30 + 120 * k / steps)
        reach = 0.03 * math.sin(math.pi * k / steps) ** 0.7
        row = []
        for j in range(4):
            f = j / 3
            r = 0.0955 + 0.004 * f
            row.append(lamp_centre + v(0.004 + reach * f, math.cos(a) * r, math.sin(a) * r - 0.004 * f * f))
        visor.append(row)
    rig.add(shell(visor, 0.0025, "chrome"))
    stations = [
        (1.072, 0.996, 0.085, 0.03, 0.06),
        (1.095, 0.99, 0.132, 0.048, 0.1),
        (1.13, 0.978, 0.136, 0.06, 0.11),
        (1.17, 0.962, 0.124, 0.07, 0.1),
        (1.21, 0.944, 0.104, 0.082, 0.095),
        (1.238, 0.932, 0.094, 0.092, 0.094),
    ]
    rings = [ring(v(x + dx, 0, z), LEFT, UP, split_profile(h, u, d, n_top=2.6, n_bottom=2.4, count=28)) for x, z, h, u, d in stations]
    rig.add(loft(rings, "body", along=2))
    for side in (-1, 1):
        pilot = v(1.212 + dx, side * 0.096, 0.988)
        rig.add(revolve([(0.0, -0.03), (0.02, -0.028), (0.024, -0.01), (0.025, 0.0), (0.0, 0.0)], "chrome", origin=pilot, axis=(1, 0, 0), segments=14, per=1))
        rig.headlight(lamp_lens(pilot + v(0.001, 0, 0), (1, 0, 0), 0.019, "lens_clear", depth=0.006, segments=14))
        stalk = v(1.145 + dx, side * 0.128, 0.82)
        rig.add(indicator(stalk, stalk + v(0.03, side * 0.085, 0.0), radius=0.02, material="lens_amber", stalk="chrome"))
    rig.add(extrude_outline([(1.165 + dx, 0.765), (1.195 + dx, 0.765), (1.195 + dx, 0.875), (1.165 + dx, 0.875)], -0.085, 0.085, "body", round=0.01))
    rig.add(extrude_outline([(1.193 + dx, 0.79), (1.197 + dx, 0.79), (1.197 + dx, 0.815), (1.193 + dx, 0.815)], -0.03, 0.03, GOLD, round=0.0))
    tilt = math.radians(20)
    axis = v(-math.sin(tilt), 0, math.cos(tilt))
    pod = v(1.152 + dx, 0, 1.058)
    rig.add(revolve([(0.0, -0.075), (0.044, -0.07), (0.054, -0.03), (0.056, -0.006), (0.056, 0.0), (0.0, 0.0)], "trim_black", origin=pod, axis=axis, segments=24, per=1))
    rig.add(disc(pod + axis * 0.002, axis, 0.06, 0.012, "chrome", segments=24, inner=0.047))
    rig.add(disc(pod - axis * 0.03, axis, 0.0575, 0.01, "chrome", segments=24, inner=0.05))
    rig.add(disc(pod, axis, 0.049, 0.004, "gauge", segments=24))
    rig.add(disc(pod + axis * 0.0025, axis, 0.044, 0.002, DIAL, segments=24, inner=0.037))
    across = v(math.cos(tilt), 0, math.sin(tilt))
    rig.add(box(pod + axis * 0.003 - across * 0.02, (0.012, 0.03, 0.004), "lens_smoke", rotation=None, bevel=0.001))
    rig.add(sweep([pod + axis * 0.004, pod + axis * 0.004 + (across * 0.6 + v(0, -0.8, 0)).normalized() * 0.036], 0.0017, NEEDLE, segments=4, per=1))
    tripper = v(1.168 + dx, -0.078, 1.03)
    rig.add(revolve([(0.0, -0.035), (0.026, -0.03), (0.031, -0.008), (0.032, 0.0), (0.0, 0.0)], "trim_black", origin=tripper, axis=axis, segments=16, per=1))
    rig.add(disc(tripper + axis * 0.002, axis, 0.032, 0.005, "chrome", segments=16, inner=0.026))
    rig.add(disc(tripper, axis, 0.027, 0.003, "lens_smoke", segments=16))
    return lamp_centre


def build_bars(rig, steer):
    clamp = steer.at_height(1.0) + v(0.005, 0, 0.02)
    grips = []
    for side in (-1, 1):
        rig.add(rod(clamp + v(0, side * 0.045, -0.02), clamp + v(0, side * 0.045, 0.03), 0.014, "chrome", segments=8))
    bar = [
        v(0.93, -0.3, 1.05),
        v(0.94, -0.255, 1.052),
        v(0.995, -0.17, 1.085),
        v(clamp.x - 0.005, -0.08, clamp.z + 0.035),
        v(clamp.x, 0, clamp.z + 0.03),
        v(clamp.x - 0.005, 0.08, clamp.z + 0.035),
        v(0.995, 0.17, 1.085),
        v(0.94, 0.255, 1.052),
        v(0.93, 0.3, 1.05),
    ]
    rig.add(sweep(bar, 0.011, "chrome", segments=10, per=4))
    for side in (-1, 1):
        inner = v(0.932, side * 0.27, 1.051)
        outer = v(0.922, side * 0.39, 1.048)
        rig.add(grip(inner, outer, 0.017, "rubber", "chrome"))
        grips.append(inner.lerp(outer, 0.5))
        rig.add(box(v(0.935, side * 0.245, 1.055), (0.05, 0.04, 0.04), "trim_black", bevel=0.008))
        pivot = v(0.955, side * 0.235, 1.06)
        rig.add(lever(pivot, v(0.93, side * 0.37, 1.035), "alloy", 0.012))
        stem = v(0.958, side * 0.215, 1.065)
        head = v(0.99, side * 0.43, 1.275)
        rig.add(mirror(stem, head, radius=0.05, material="chrome", stalk="chrome", facing=(-1, 0, 0.1)))
    rig.add(rod(v(0.97, -0.2, 1.07), v(0.97, -0.2, 1.11), 0.02, "trim_black", segments=10))
    for side in (-1, 1):
        rig.add(sweep([v(0.952, side * 0.225, 1.052), v(1.0, side * 0.17, 1.03), v(1.06, side * 0.1, 0.98), v(1.1, side * 0.06, 0.92)], 0.004, "rubber", segments=5, per=4))
    return grips


def dome(centre, side, profile, depth, material, steps=5):
    rings = [ring(centre - v(0, side * 0.012, 0), (1, 0, 0), (0, 0, 1), profile(1.0))]
    for k in range(steps + 1):
        t = k / steps
        scale = max(math.cos(t * math.pi / 2) ** 0.45, 0.0)
        rings.append(ring(centre + v(0, side * depth * math.sin(t * math.pi / 2) ** 0.8, 0), (1, 0, 0), (0, 0, 1), profile(scale)))
    return loft(rings, material)


def script(start, length, height, side_y, waves, material, radius=0.0022):
    points = []
    count = waves * 3 + 1
    for k in range(count):
        t = k / (count - 1)
        points.append(v(start[0] + length * t, side_y, start[1] + height * math.sin(t * waves * math.pi * 1.5) * (0.6 + 0.4 * math.sin(t * 7.0))))
    return sweep(points, radius, material, segments=4, per=2)


def build_engine(rig):
    case = [(0.56, 0.47), (0.55, 0.37), (0.57, 0.29), (0.615, 0.245), (0.7, 0.228), (0.84, 0.232), (0.9, 0.27), (0.925, 0.36), (0.912, 0.45), (0.875, 0.505), (0.75, 0.522), (0.61, 0.512)]
    rig.add(extrude_outline(case, -0.1, 0.1, "alloy", round=0.016, count=44, smooth=True))
    sump = [(0.578, 0.31), (0.6, 0.258), (0.66, 0.232), (0.76, 0.226), (0.85, 0.232), (0.898, 0.268), (0.91, 0.31)]
    rig.add(extrude_outline(sump, -0.104, 0.104, SUMP, round=0.01, count=24, smooth=True))
    clutch = v(0.675, -0.1, 0.382)
    rig.add(dome(clutch, -1, lambda s: ellipse(0.08 * s, 0.094 * s, 0.088 * s, 0.13 * s, n=2.1, count=32), 0.042, "polished"))
    egg = [clutch + v(math.cos(2 * math.pi * k / 24) * (0.082 if math.cos(2 * math.pi * k / 24) > 0 else 0.132), -0.012, math.sin(2 * math.pi * k / 24) * (0.096 if math.sin(2 * math.pi * k / 24) > 0 else 0.09)) for k in range(24)]
    rig.add(sweep(egg + egg[:1], 0.004, "alloy", segments=5, per=1))
    rig.add(script((0.615, 0.392), 0.085, 0.0045, -0.1445, 7, "brushed", radius=0.002))
    rig.add(script((0.628, 0.37), 0.075, 0.0045, -0.1445, 7, "brushed", radius=0.002))
    timing = [(0.772, 0.43), (0.84, 0.448), (0.888, 0.425), (0.912, 0.365), (0.9, 0.305), (0.86, 0.285), (0.8, 0.29), (0.768, 0.33)]
    rig.add(extrude_outline(timing, -0.128, -0.098, "polished", round=0.009, steps=2))
    rig.add(disc(v(0.845, -0.131, 0.37), (0, 1, 0), 0.03, 0.006, "brushed", segments=16))
    filter_cap = v(0.79, -0.104, 0.262)
    rig.add(disc(filter_cap + v(0, -0.007, 0), (0, 1, 0), 0.03, 0.014, "alloy", segments=18))
    for k in range(3):
        a = math.radians(90 + 120 * k)
        rig.add(rod(filter_cap + v(math.cos(a) * 0.024, -0.012, math.sin(a) * 0.024), filter_cap + v(math.cos(a) * 0.024, -0.019, math.sin(a) * 0.024), 0.004, "steel", segments=6))
    rig.add(cover(v(0.665, 0.1, 0.39), 0.1, 0.042, "polished", axis=(0, 1, 0), dome=0.5, segments=24))
    trim = [v(0.665 + math.cos(2 * math.pi * k / 24) * 0.1, 0.104, 0.39 + math.sin(2 * math.pi * k / 24) * 0.1) for k in range(24)]
    rig.add(sweep(trim + trim[:1], 0.004, "alloy", segments=5, per=1))
    rig.add(cover(v(0.5, 0.1, 0.36), 0.05, 0.022, "alloy", axis=(0, 1, 0), dome=0.3, segments=14))
    tilt = math.radians(6)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    base = v(0.785, 0, 0.505)
    rig.add(finned(base, axis, 0.11, (0.05, 0.05), (0.095, 0.08), 8, BARREL, FIN, shape="square", corner=0.3, pitch_ratio=0.2, count=20))
    head_base = base + axis * 0.11
    rig.add(finned(head_base, axis, 0.095, (0.06, 0.06), (0.1, 0.085), 6, "alloy", "fin_edge", shape="square", corner=0.35, pitch_ratio=0.36, taper=0.92, count=20))
    top = head_base + axis * 0.095
    rig.add(revolve([(0.0, 0.0), (0.065, 0.0), (0.062, 0.008), (0.045, 0.014), (0.0, 0.016)], "alloy", origin=top, axis=axis, segments=16, per=2))
    rig.add(sweep([v(0.66, 0, 0.6), v(0.6, 0, 0.62), v(0.56, 0, 0.63)], 0.028, "engine_black", segments=10, per=3))
    rig.add(rod(v(0.83, -0.02, 0.24), v(0.83, -0.02, 0.21), 0.03, "alloy", segments=10))
    horn = v(1.0, 0.098, 0.695)
    facing = v(0.75, 0.66, -0.05).normalized()
    rig.add(revolve([(0.0, -0.022), (0.036, -0.02), (0.043, -0.006), (0.044, 0.0), (0.0, 0.0)], "trim_black", origin=horn, axis=facing, segments=16, per=1))
    rig.add(disc(horn + facing * 0.001, facing, 0.04, 0.004, "chrome", segments=16, inner=0.032))
    rig.add(disc(horn, facing, 0.032, 0.003, "grille", segments=16))
    rig.add(rod(horn - facing * 0.02, v(1.005, 0.062, 0.68), 0.006, "frame_black", segments=6))
    return v(0.88, -0.03, 0.62)


def build_exhaust(rig, port):
    header = [
        port,
        v(0.925, -0.055, 0.6),
        v(0.955, -0.098, 0.535),
        v(0.985, -0.115, 0.43),
        v(0.985, -0.118, 0.3),
        v(0.948, -0.128, 0.225),
        v(0.84, -0.142, 0.205),
        v(0.62, -0.158, 0.21),
        v(0.42, -0.182, 0.228),
        v(0.32, -0.198, 0.236),
    ]
    rig.add(sweep(header, 0.021, "chrome", segments=12, per=3))
    start = v(0.32, -0.2, 0.236)
    end = v(-0.3, -0.205, 0.298)
    rig.add(muffler(start, end, [(0.0, 0.022), (0.08, 0.05), (0.15, 0.052), (0.78, 0.052), (0.8, 0.044), (0.83, 0.038), (0.97, 0.037), (1.0, 0.031)], "chrome", end_cap="polished", segments=20, per=1))
    rig.add(disc(end + (end - start).normalized() * 0.002, end - start, 0.018, 0.004, "grille", segments=12))
    rig.add(sweep([v(0.25, -0.15, 0.3), v(0.2, -0.19, 0.27)], 0.007, "chrome", segments=6, per=1))


def build_side_covers(rig):
    for side in (-1, 1):
        y = side * 0.118
        rig.add(oval_cover(v(0.565, y, 0.625), side, 0.085, 0.105, 0.036))
        rig.add(oval_ring(v(0.565, y, 0.625), side, 0.085, 0.105))
        panel = [(0.232, 0.652), (0.35, 0.662), (0.462, 0.662), (0.472, 0.642), (0.455, 0.55), (0.437, 0.462), (0.418, 0.43), (0.37, 0.42), (0.31, 0.428), (0.265, 0.462), (0.243, 0.53), (0.232, 0.615)]
        rig.add(extrude_outline(panel, *sorted((side * 0.1, side * 0.135)), "body", round=0.012, count=32, smooth=True))
        yb = side * 0.1365
        swoosh = [v(0.285, yb, 0.522), v(0.33, yb, 0.512), v(0.39, yb, 0.518), v(0.43, yb, 0.535), v(0.445, yb, 0.552)]
        rig.add(sweep(swoosh, 0.0028, GOLD, segments=4, per=3))
        loop = [v(0.36 + math.cos(2 * math.pi * k / 18) * 0.06, yb, 0.545 + math.sin(2 * math.pi * k / 18) * 0.024 + 0.006 * math.cos(2 * math.pi * k / 18)) for k in range(18)]
        rig.add(sweep(loop + loop[:1], 0.0022, GOLD, segments=4, per=1))
        rig.add(script((0.318, 0.548), 0.075, 0.009, yb, 5, GOLD, radius=0.0024))
        rig.add(sweep([v(0.37, yb, 0.53), v(0.4, yb, 0.53)], 0.002, GOLD, segments=4, per=1))


def oval_cover(centre, side, rx, rz, depth, material="body"):
    rings = [ring(centre - v(0, side * 0.02, 0), (1, 0, 0), (0, 0, 1), ellipse(rx, rz, count=24))]
    for k in range(6):
        t = k / 5
        scale = max(math.cos(t * math.pi / 2) ** 0.5, 0.0)
        rings.append(ring(centre + v(0, side * depth * math.sin(t * math.pi / 2) ** 0.8, 0), (1, 0, 0), (0, 0, 1), ellipse(rx * scale, rz * scale, count=24)))
    return loft(rings, material)


def oval_ring(centre, side, rx, rz):
    points = [centre + v(math.cos(2 * math.pi * k / 20) * rx, side * 0.004, math.sin(2 * math.pi * k / 20) * rz) for k in range(20)]
    return sweep(points + points[:1], 0.0045, "chrome", segments=5, per=1)


def build_rear(rig):
    axle = rig.rear_axle
    rig.add(fender(axle, rear_radius, 58, 172, 0.2, 0.072, "body", steps=22, crown=0.018))
    fender_stripes(rig, axle, rear_radius, 72, 165, 0.032, 0.0215)
    for a0, span in ((143.0, 0.044), (139.5, 0.05)):
        points = []
        for k in range(13):
            t = k / 12
            a = math.radians(a0 + 0.9 * math.sin(t * 6 * math.pi) * (0.5 + 0.5 * math.sin(t * 5.0)))
            r = rear_radius(math.degrees(a)) + 0.0205
            points.append(axle + v(math.cos(a) * r, -span / 2 + span * t, math.sin(a) * r))
        rig.add(sweep(points, 0.0022, GOLD, segments=4, per=2))
    tail = v(-0.385, 0, 0.64)
    rig.add(rod(v(-0.3, 0, 0.64), tail + v(0.01, 0, 0), 0.042, "trim_black", segments=16))
    rig.add(disc(tail - v(0.004, 0, 0), (1, 0, 0), 0.046, 0.008, "chrome", segments=20, inner=0.036))
    rig.taillight(lamp_lens(tail - v(0.006, 0, 0), (-1, 0, 0), 0.037, "lens_tail", depth=0.014, segments=20))
    rig.add(box(v(-0.375, 0, 0.47), (0.012, 0.2, 0.11), PLATE, bevel=0.004))
    rig.add(box(v(-0.37, 0, 0.535), (0.02, 0.08, 0.04), "trim_black", bevel=0.005))
    rig.add(box(v(-0.37, 0, 0.47), (0.008, 0.21, 0.12), "trim_black", bevel=0.002))
    rig.add(rod(v(-0.33, -0.15, 0.575), v(-0.33, 0.15, 0.575), 0.007, "chrome", segments=8))
    for side in (-1, 1):
        base = v(-0.33, side * 0.15, 0.575)
        rig.add(indicator(base, base + v(-0.02, side * 0.035, 0), radius=0.019, material="lens_amber", stalk="chrome"))


def build_swingarm(rig, pivot):
    for side in (-1, 1):
        rig.add(loft_path([v(pivot.x, side * 0.098, pivot.z), v(0.25, side * 0.1, (pivot.z + rig.rear_radius) / 2 + 0.003), v(-0.01, side * 0.1, rig.rear_radius)], rounded_rect(0.028, 0.048, 0.008, 12), "frame_black", per=2, up=UP))
        rig.add(shock(v(0.03, side * 0.122, rig.rear_radius + 0.055), v(0.135, side * 0.112, 0.675), body_r=0.02, spring_r=0.03, wire_r=0.005, coils=8, spring=(0.18, 0.72), body="chrome", spring_material="chrome", segments=10))
    rig.add(rod(v(0, -0.13, rig.rear_radius), v(0, 0.13, rig.rear_radius), 0.01, "chrome", segments=8))
    front = v(0.49, 0.108, 0.36)
    rig.add(chain(rig.rear_axle + v(0, 0.108, 0), 0.1, front, 0.04, 0.108, pitch=0.03, detail="band"))
    rig.add(chain_guard(rig, front))
    rig.add(caliper(rig.rear_axle, 0.135, -0.08, angle=118, span=0.07, height=0.042, width=0.042, material="caliper_black"))
    rig.add(disc(rig.rear_axle + v(0, -0.094, 0), LEFT, 0.07, 0.003, "steel", segments=24, inner=0.058), "Wheel_R")
    a = math.radians(108)
    hose_start = rig.rear_axle + v(math.cos(a) * 0.14, -0.08, math.sin(a) * 0.14)
    rig.add(cable([hose_start, v(0.02, -0.112, 0.43), v(0.2, -0.118, 0.39), v(0.38, -0.13, 0.36), v(0.46, -0.15, 0.31)], 0.0042, "rubber", per=4))
    sensor = rig.rear_axle + v(0.07, -0.1, 0.04)
    rig.add(box(sensor, (0.02, 0.014, 0.018), "trim_black", bevel=0.003))
    rig.add(cable([sensor + v(0.008, -0.004, 0.006), v(0.2, -0.112, 0.37), v(0.4, -0.12, 0.42)], 0.0026, "rubber", per=3))


def chain_guard(rig, front):
    rear = rig.rear_axle
    top_rear = rear.z + 0.1
    top_front = front.z + 0.04
    path = []
    normals = []
    for k in range(9):
        t = k / 8
        x = 0.44 - (0.44 - 0.04) * t
        z = top_rear + (top_front - top_rear) * (x / front.x) + 0.024
        path.append(v(x, 0, z))
        normals.append(v(0, 0, 1))
    for k in range(1, 6):
        a = math.radians(84 + 46 * k / 5)
        r = 0.124
        path.append(rear + v(math.cos(a) * r, 0, math.sin(a) * r))
        normals.append(v(math.cos(a), 0, math.sin(a)))
    grid = []
    for p, n in zip(path, normals):
        row = []
        for y, rise in ((0.086, -0.002), (0.112, 0.004), (0.128, 0.002), (0.136, -0.016), (0.138, -0.044)):
            row.append(p + n * rise + v(0, y, 0))
        grid.append(row)
    return shell(grid, 0.003, "engine_black")


def build_controls(rig):
    pegs = []
    for side in (-1, 1):
        peg = v(0.52, side * 0.255, 0.285)
        rig.add(sweep([peg - v(0, side * 0.12, 0), peg - v(0, side * 0.06, 0)], 0.011, "frame_black", segments=6, per=1))
        rig.add(rod(peg - v(0, side * 0.065, 0), peg + v(0, side * 0.06, 0), 0.017, "rubber", segments=10))
        pegs.append(peg)
        pillion = v(0.18, side * 0.22, 0.345)
        rig.add(rod(pillion - v(0, side * 0.09, 0), pillion + v(0, side * 0.045, 0), 0.013, "rubber", segments=8))
    rig.add(sweep([v(0.5, 0.15, 0.32), v(0.6, 0.18, 0.3), v(0.68, 0.19, 0.3)], 0.007, "chrome", segments=6, per=3))
    rig.add(rod(v(0.68, 0.17, 0.3), v(0.68, 0.22, 0.3), 0.01, "rubber", segments=6))
    rig.add(sweep([v(0.48, -0.15, 0.27), v(0.6, -0.19, 0.27), v(0.66, -0.2, 0.29)], 0.007, "chrome", segments=6, per=3))
    rig.add(box(v(0.67, -0.205, 0.292), (0.05, 0.04, 0.012), "rubber", bevel=0.003))
    rig.add(sweep([v(0.44, 0.1, 0.2), v(0.3, 0.14, 0.215), v(0.2, 0.15, 0.235)], 0.011, "frame_black", segments=6, per=2))
    for side in (-1, 1):
        rig.add(sweep([v(0.5, side * 0.1, 0.2), v(0.36, side * 0.12, 0.2), v(0.26, side * 0.12, 0.24)], 0.011, "frame_black", segments=6, per=2))
    rig.add(sweep([v(0.26, -0.12, 0.24), v(0.26, 0.12, 0.24)], 0.011, "frame_black", segments=6, per=1))
    rig.add(box(v(0.36, 0, 0.58), (0.36, 0.17, 0.24), "trim_black", bevel=0.03))
    rig.add(box(v(0.47, 0, 0.47), (0.14, 0.15, 0.16), "trim_black", bevel=0.03))
    return pegs


def build():
    rig = Rig(
        WHEELBASE,
        front=dict(rim=19, width=0.1, aspect=0.9, kind="laced", spokes=40, cross=3, flange=0.05, hub_width=0.055, rim_metal="chrome", spoke_metal="chrome", hub_metal="alloy", crown=0.55, segments=40, rotors=[{"side": -1, "radius": 0.15, "inner": 0.1, "offset": 0.072, "holes": 36, "carrier": None, "bolts": 6}]),
        rear=dict(rim=18, width=0.12, aspect=0.8, kind="laced", spokes=40, cross=3, flange=0.052, hub_width=0.065, rim_metal="chrome", spoke_metal="chrome", hub_metal="alloy", crown=0.5, segments=40, rotors=[{"side": -1, "radius": 0.135, "inner": 0.085, "offset": 0.08, "holes": 0, "carrier": "alloy", "bolts": 5}], sprocket_spec={"side": 1, "teeth": 39, "radius": 0.1, "offset": 0.108}),
    )
    steer = rig.steering(RAKE, OFFSET)
    pivot = v(0.5, 0, 0.395)
    build_frame(rig, steer, pivot)
    build_fork(rig, steer)
    rig.add(fender(rig.front_axle, front_radius, 52, 205, 0.15, 0.06, "body", steps=22, crown=0.016))
    fender_stripes(rig, rig.front_axle, front_radius, 60, 175, 0.026, 0.0175)
    build_nacelle(rig, steer)
    grips = build_bars(rig, steer)
    build_tank(rig)
    seat = build_seat(rig)
    port = build_engine(rig)
    build_exhaust(rig, port)
    build_side_covers(rig)
    build_rear(rig)
    build_swingarm(rig, pivot)
    pegs = build_controls(rig)
    rig.rider(seat + v(0.0, 0, 0.0), grips, pegs, outfit="classic", helmet="open")
    return rig
