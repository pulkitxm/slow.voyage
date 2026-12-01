import math

from bikekit import (
    INCH,
    FORWARD,
    LEFT,
    UP,
    Rig,
    caliper,
    cast_spokes,
    catmull,
    circle,
    combine,
    chain,
    disc,
    dot,
    ellipse,
    extrude_outline,
    finned,
    fork_leg,
    grip,
    headlamp,
    lamp_lens,
    lever,
    loft,
    loft_path,
    merge,
    mirror,
    plate,
    register_material,
    revolve,
    ring,
    rod,
    rotor,
    rounded_rect,
    shell,
    shock,
    sprocket,
    sweep,
    triple_clamp,
    tyre,
    v,
    wheel_rim,
)

PAINT = "#4b1716"

register_material("meteor350_wheel", "#17181a", roughness=0.35, metallic=0.45)
register_material("meteor350_machined", "#c4c7c9", roughness=0.22, metallic=0.95)
register_material("meteor350_badge", "#25090d", roughness=0.3, metallic=0.3)
register_material("meteor350_reflector", "#d8621a", roughness=0.25, metallic=0.0)
register_material("meteor350_case", "#1b1c1e", roughness=0.42, metallic=0.4)
register_material("meteor350_plate", "#3a3d40", roughness=0.5, metallic=0.3)
register_material("meteor350_finedge", "#eef0f1", roughness=0.18, metallic=0.95)
register_material("meteor350_finblack", "#0a0b0c", roughness=0.55, metallic=0.1)
register_material("meteor350_red", "#c3161b", roughness=0.35, metallic=0.1)
register_material("meteor350_dial", "#dfe2dc", roughness=0.5, metallic=0.0)
register_material("meteor350_lcd", "#30505c", roughness=0.2, metallic=0.1)
register_material("meteor350_emboss", "#6d6e70", roughness=0.6, metallic=0.1)

FONT = {
    "R": (0.8, [[(0, 0), (0, 1), (0.62, 1), (0.8, 0.84), (0.8, 0.69), (0.62, 0.53), (0, 0.53)], [(0.42, 0.53), (0.8, 0)]]),
    "O": (0.85, [[(0.2, 0), (0, 0.22), (0, 0.78), (0.2, 1), (0.65, 1), (0.85, 0.78), (0.85, 0.22), (0.65, 0), (0.2, 0)]]),
    "Y": (0.8, [[(0, 1), (0.4, 0.5), (0.8, 1)], [(0.4, 0.5), (0.4, 0)]]),
    "A": (0.85, [[(0, 0), (0.425, 1), (0.85, 0)], [(0.2, 0.38), (0.65, 0.38)]]),
    "L": (0.65, [[(0, 1), (0, 0), (0.65, 0)]]),
    "E": (0.68, [[(0.68, 1), (0, 1), (0, 0), (0.68, 0)], [(0, 0.5), (0.55, 0.5)]]),
    "N": (0.8, [[(0, 0), (0, 1), (0.8, 0), (0.8, 1)]]),
    "F": (0.68, [[(0.68, 1), (0, 1), (0, 0)], [(0, 0.5), (0.55, 0.5)]]),
    "I": (0.0, [[(0, 0), (0, 1)]]),
    "D": (0.8, [[(0, 0), (0, 1), (0.5, 1), (0.8, 0.72), (0.8, 0.28), (0.5, 0), (0, 0)]]),
    "M": (0.95, [[(0, 0), (0, 1), (0.475, 0.35), (0.95, 1), (0.95, 0)]]),
    "T": (0.8, [[(0, 1), (0.8, 1)], [(0.4, 1), (0.4, 0)]]),
    "3": (0.68, [[(0, 1), (0.68, 1), (0.68, 0), (0, 0)], [(0.15, 0.5), (0.68, 0.5)]]),
    "5": (0.68, [[(0.68, 1), (0, 1), (0, 0.52), (0.68, 0.52), (0.68, 0), (0, 0)]]),
    "0": (0.68, [[(0, 0), (0, 1), (0.68, 1), (0.68, 0), (0, 0)]]),
    " ": (0.3, []),
}


def text_width(text, gap=0.35):
    return sum(FONT[ch][0] + gap for ch in text) - gap


def lettering(text, start, u, w, height, stroke, material, place=None, gap=0.35, slant=0.0, thickness=0.0006):
    half = stroke / 2 / height
    parts = []
    cursor = 0.0

    def point(x, y):
        p = start + u * ((cursor + x + slant * y) * height) + w * (y * height)
        return place(p) if place else p

    for ch in text:
        width, strokes = FONT[ch]
        for line in strokes:
            for a, b in zip(line, line[1:]):
                dx = b[0] - a[0]
                dy = b[1] - a[1]
                length = math.hypot(dx, dy)
                dx /= length
                dy /= length
                nx, ny = -dy * half, dx * half
                ax, ay = a[0] - dx * half, a[1] - dy * half
                bx, by = b[0] + dx * half, b[1] + dy * half
                grid = [[point(ax - nx, ay - ny), point(ax + nx, ay + ny)], [point(bx - nx, by - ny), point(bx + nx, by + ny)]]
                parts.append(shell(grid, thickness, material))
        cursor += width + gap
    return combine(*parts)


WHEELBASE = 1.4
RAKE = 26.7
OFFSET = 0.051
FORK_Y = 0.095

TANK = [
    (1.012, 0.935, 0.85, 0.05),
    (1.0, 0.957, 0.812, 0.102),
    (0.975, 0.97, 0.79, 0.13),
    (0.92, 0.979, 0.772, 0.15),
    (0.86, 0.983, 0.76, 0.159),
    (0.80, 0.982, 0.75, 0.161),
    (0.74, 0.976, 0.742, 0.158),
    (0.68, 0.96, 0.737, 0.15),
    (0.62, 0.925, 0.737, 0.137),
    (0.57, 0.875, 0.743, 0.118),
    (0.535, 0.825, 0.756, 0.088),
    (0.52, 0.79, 0.768, 0.04),
]
TANK_N = 2.35


def tank_section(x):
    for a, b in zip(TANK, TANK[1:]):
        if b[0] <= x <= a[0]:
            f = (a[0] - x) / (a[0] - b[0])
            return tuple(a[i] + (b[i] - a[i]) * f for i in range(1, 4))
    edge = TANK[0] if x > TANK[0][0] else TANK[-1]
    return edge[1:]


def tank_frame(top, bottom):
    centre = bottom + 0.42 * (top - bottom)
    return centre, top - centre, centre - bottom


def tank_y(x, z):
    top, bottom, half = tank_section(x)
    centre, up, down = tank_frame(top, bottom)
    b = (z - centre) / (up if z >= centre else down)
    b = min(abs(b), 1.0)
    return half * (1 - b**TANK_N) ** (1 / TANK_N)


def badge(rig, side):
    def onto(offset):
        return lambda p: v(p.x, side * (tank_y(p.x, p.z) + offset), p.z)

    rear, front = 0.712, 0.912
    lift = math.radians(7)

    def axis_point(u):
        x = rear + (front - rear) * u
        return x, 0.872 + (x - rear) * math.tan(lift)

    def height(u):
        if u < 0.78:
            return 0.0265 * (u / 0.78) ** 0.6
        return 0.0265 * math.sqrt(max(0.0, 1 - ((u - 0.78) / 0.22) ** 2))

    def strip(us, scale, offset, thickness, material):
        place = onto(offset)
        rows = []
        for u in us:
            x, z = axis_point(u)
            h = max(height(u) * scale, 0.0012)
            rows.append([place(v(x, 0, z + h * s)) for s in (-1, -0.5, 0, 0.5, 1)])
        rig.add(shell(rows, thickness, material))

    strip([k / 16 for k in range(17)], 1.0, 0.0035, 0.0015, "chrome")
    strip([0.27 + 0.69 * k / 10 for k in range(11)], 0.7, 0.006, 0.0005, "meteor350_badge")
    size = 0.0115
    span = text_width("ROYAL ENFIELD") * size
    mid_u = 0.62
    x, z = axis_point(mid_u)
    direction = v(math.cos(lift), 0, math.sin(lift))
    up = v(-math.sin(lift), 0, math.cos(lift))
    if side > 0:
        direction = v(-direction.x, 0, -direction.z)
    start = v(x, 0, z) - direction * (span / 2) - up * (size / 2)
    rig.add(lettering("ROYAL ENFIELD", start, direction, up, size, 0.0019, "chrome", place=onto(0.0075), thickness=0.0005))


def tank(rig):
    rings = []
    for x, top, bottom, half in TANK:
        centre, up, down = tank_frame(top, bottom)
        rings.append(ring(v(x, 0, centre), LEFT, UP, ellipse(half, up, down, n=TANK_N, count=32)))
    rig.add(loft(rings, "body", along=3))
    rig.add(revolve([(0.0, 0.0), (0.03, 0.0), (0.031, 0.008), (0.026, 0.016), (0.0, 0.018)], "chrome", origin=v(0.865, 0, 0.98), axis=UP, segments=20))
    for side in (-1, 1):
        badge(rig, side)


def seat(rig):
    stations = [
        (0.556, 0.802, 0.775, 0.045, 2.6),
        (0.53, 0.795, 0.735, 0.085, 3.0),
        (0.49, 0.78, 0.705, 0.125, 3.2),
        (0.44, 0.768, 0.698, 0.152, 3.4),
        (0.38, 0.767, 0.698, 0.166, 3.4),
        (0.31, 0.774, 0.702, 0.166, 3.4),
        (0.25, 0.787, 0.71, 0.155, 3.3),
        (0.205, 0.803, 0.72, 0.138, 3.2),
        (0.172, 0.82, 0.735, 0.12, 3.0),
        (0.158, 0.822, 0.75, 0.09, 2.6),
    ]
    rings = []
    for x, top, bottom, half, n in stations:
        centre = top - 0.03
        rings.append(ring(v(x, 0, centre), LEFT, UP, ellipse(half, top - centre, centre - bottom, n=n, count=28)))
    rig.add(loft(rings, "seat_black", along=2))
    pillion = [
        (0.17, 0.822, 0.775, 0.095, 3.0),
        (0.14, 0.828, 0.768, 0.112, 3.6),
        (0.0, 0.83, 0.766, 0.117, 3.8),
        (-0.13, 0.828, 0.768, 0.114, 3.8),
        (-0.17, 0.824, 0.772, 0.105, 3.4),
        (-0.183, 0.812, 0.778, 0.085, 3.0),
    ]
    rings = []
    for x, top, bottom, half, n in pillion:
        centre = top - 0.016
        rings.append(ring(v(x, 0, centre), LEFT, UP, ellipse(half, top - centre, centre - bottom, n=n, count=24)))
    rig.add(loft(rings, "seat_black", along=2))
    base = [(0.16, 0.775), (0.16, 0.752), (0.0, 0.748), (-0.16, 0.752), (-0.18, 0.77), (0.0, 0.772)]
    rig.add(extrude_outline(base, -0.1, 0.1, "trim_black", round=0.01, count=24, smooth=True))


def side_panels(rig):
    outline_points = [(0.53, 0.666), (0.45, 0.656), (0.33, 0.626), (0.262, 0.596), (0.222, 0.556), (0.234, 0.505), (0.28, 0.472), (0.4, 0.46), (0.512, 0.46), (0.533, 0.49), (0.537, 0.6)]
    rig.add(extrude_outline(outline_points, 0.095, 0.128, "body", round=0.014, steps=2, count=36, smooth=True), mirror=True)
    for side in (-1, 1):
        forward = v(-side, 0, 0)
        y = side * 0.1295
        size = 0.024
        span = text_width("METEOR") * size + 0.25 * size
        centre = 0.378
        start = v(centre + side * span / 2, y, 0.548)
        rig.add(lettering("METEOR", start, forward, UP, size, 0.0042, "chrome", slant=0.25, thickness=0.0012))
        small = 0.013
        tail = centre - side * span / 2
        width = text_width("350") * small
        start = v(tail + side * (0.002 + width), y, 0.528)
        rig.add(lettering("350", start, forward, UP, small, 0.0028, "meteor350_red", slant=0.2, thickness=0.0012))
    rig.add(extrude_outline([(0.56, 0.72), (0.17, 0.725), (0.15, 0.66), (0.2, 0.55), (0.27, 0.45), (0.56, 0.45)], -0.098, 0.098, "meteor350_case", round=0.01, count=20, smooth=True))


def front_fender(rig):
    axle = rig.front_axle
    radius = rig.front_radius + 0.036
    profile = [(-0.062, -0.03), (-0.064, -0.01), (-0.057, 0.005), (-0.032, 0.013), (0.0, 0.015), (0.032, 0.013), (0.057, 0.005), (0.064, -0.01), (0.062, -0.03)]
    grid = []
    for k in range(25):
        a = math.radians(27 + (162 - 27) * k / 24)
        direction = v(math.cos(a), 0, math.sin(a))
        taper = 1.0 if a < math.radians(140) else 1.0 - 0.35 * (a - math.radians(140)) / math.radians(22)
        grid.append([axle + direction * (radius + dr * taper) + LEFT * y for y, dr in profile])
    rig.add(shell(grid, 0.004, "body"))
    for side in (-1, 1):
        y = side * 0.068
        stay = [axle + v(math.cos(math.radians(a)), 0, math.sin(math.radians(a))) * (radius - 0.03) + LEFT * y for a in (60, 90, 118)]
        rig.add(sweep(stay, 0.006, "frame_black", segments=6, per=3))
        rig.add(rod(stay[2], axle + v(-0.03, y, 0.2), 0.008, "frame_black", segments=6))


def rear_fender(rig):
    path = [v(0.16, 0, 0.7), v(0.04, 0, 0.716), v(-0.08, 0, 0.714), v(-0.18, 0, 0.696), v(-0.27, 0, 0.657), v(-0.345, 0, 0.6), v(-0.398, 0, 0.537), v(-0.428, 0, 0.485)]
    profile = [(-0.104, -0.12), (-0.107, -0.06), (-0.1, -0.006), (-0.07, 0.012), (0.0, 0.018), (0.07, 0.012), (0.1, -0.006), (0.107, -0.06), (0.104, -0.12)]
    dense = catmull(path, 3)
    grid = []
    for i, p in enumerate(dense):
        a = dense[max(0, i - 1)]
        b = dense[min(len(dense) - 1, i + 1)]
        t = (b - a).normalized()
        n = v(-t.z, 0, t.x)
        if n.z < 0 and n.x > 0:
            n = -n
        if n.dot(p - v(0, 0, 0.314)) < 0:
            n = -n
        depth = 1.0 if i < len(dense) * 0.35 else max(0.25, 1.0 - (i - len(dense) * 0.35) / (len(dense) * 0.5) * 0.75)
        narrow = 1.0 - 0.14 * max(0.0, (i - len(dense) * 0.5) / (len(dense) * 0.5))
        grid.append([p + n * (dr * depth if dr < 0 else dr) + LEFT * (y * narrow) for y, dr in profile])
    rig.add(shell(grid, 0.004, "body"))


def blinker(rig, base, tip):
    rig.add(rod(base, tip, 0.006, "frame_black", segments=6))
    axis = (tip - base).normalized()
    profile = [(0.0, 0.0), (0.012, 0.002), (0.018, 0.012), (0.021, 0.024), (0.019, 0.036), (0.011, 0.045), (0.0, 0.047)]
    rig.add(revolve(profile, ["frame_black", "frame_black", "lens_amber", "lens_amber", "lens_amber", "lens_amber"], origin=tip - axis * 0.004, axis=axis, segments=14))


def tail(rig):
    housing = revolve([(0.0, 0.0), (0.026, 0.005), (0.043, 0.03), (0.05, 0.06), (0.053, 0.088), (0.05, 0.095), (0.0, 0.095)], "frame_black", origin=v(-0.206, 0, 0.72), axis=(-1, 0, 0), segments=24, per=2)
    rig.add(housing)
    rig.add(disc(v(-0.302, 0, 0.72), (-1, 0, 0), 0.054, 0.008, "chrome", segments=24, inner=0.044))
    rig.taillight(lamp_lens(v(-0.303, 0, 0.72), (-1, 0, 0), 0.045, "lens_tail", depth=0.012))
    rig.add(sweep([v(-0.19, 0, 0.69), v(-0.2, 0, 0.7), v(-0.208, 0, 0.715)], 0.011, "frame_black", segments=8, per=2))
    holder = rounded_rect(0.205, 0.135, 0.015, 20)
    tilt = math.radians(6)
    w = v(-math.sin(tilt), 0, math.cos(tilt))
    rig.add(plate([(p.x, p.y) for p in holder], "trim_black", origin=v(-0.452, 0, 0.405), u=LEFT, w=w, depth=0.008, round=0.002, steps=1))
    face = rounded_rect(0.185, 0.1, 0.006, 16)
    rig.add(plate([(p.x, p.y) for p in face], "meteor350_plate", origin=v(-0.4615, 0, 0.405) + w * 0.008, u=LEFT, w=w, depth=0.002, steps=1))
    rig.add(disc(v(-0.469, 0, 0.408), (-1, 0, 0.1), 0.032, 0.004, "chrome", segments=20, inner=0.026))
    rig.add(sweep([v(-0.448, 0, 0.465), v(-0.44, 0, 0.495), v(-0.42, 0, 0.52)], 0.012, "trim_black", segments=8, per=3))
    rig.add(disc(v(-0.47, 0, 0.345), (-1, 0, 0.2), 0.016, 0.006, "lens_tail", segments=12))
    for side in (-1, 1):
        blinker(rig, v(-0.415, side * 0.05, 0.515), v(-0.405, side * 0.155, 0.52))


def backrest(rig):
    tilt = math.radians(13)
    w = v(-math.sin(tilt), 0, math.cos(tilt))
    pad = rounded_rect(0.19, 0.17, 0.05, 24)
    origin = v(-0.163, 0, 0.94)
    depth = 0.068
    rig.add(plate([(p.x, p.y) for p in pad], "seat_black", origin=origin, u=LEFT, w=w, depth=depth, round=0.026, steps=3))
    out = w.cross(LEFT).normalized()
    size = 0.009
    span = text_width("ROYAL ENFIELD") * size
    start = origin + out * (depth + 0.0012) + LEFT * (span / 2) + w * 0.05
    rig.add(lettering("ROYAL ENFIELD", start, -LEFT, w, size, 0.0016, "meteor350_emboss", thickness=0.0008))
    for side in (-1, 1):
        rig.add(sweep([v(-0.06, side * 0.11, 0.775), v(-0.17, side * 0.105, 0.8), v(-0.225, side * 0.075, 0.87), v(-0.24, side * 0.06, 0.95)], 0.0095, "frame_black", segments=8, per=4))
    rig.add(sweep([v(-0.235, -0.06, 0.95), v(-0.24, 0, 0.955), v(-0.235, 0.06, 0.95)], 0.0095, "frame_black", segments=8, per=3))


def frame(rig, steer):
    head_low = steer.at_height(0.8)
    head_top = steer.at_height(0.985)
    rig.add(rod(head_low, head_top, 0.03, "frame_black", segments=16))
    rig.add(sweep([steer.at_height(0.95) + v(-0.02, 0, 0), v(0.88, 0, 0.87), v(0.7, 0, 0.8), v(0.54, 0, 0.74)], 0.026, "frame_black", segments=10, per=3))
    down = [head_low + v(-0.01, 0.03, 0.02), v(1.035, 0.06, 0.72), v(1.03, 0.08, 0.55), v(1.0, 0.088, 0.36), v(0.955, 0.095, 0.245), v(0.865, 0.1, 0.2), v(0.62, 0.1, 0.2), v(0.535, 0.1, 0.24), v(0.49, 0.1, 0.33), v(0.478, 0.1, 0.46), v(0.495, 0.095, 0.62), v(0.535, 0.085, 0.72)]
    rig.add(sweep(down, 0.0165, "frame_black", segments=10, per=3), mirror=True)
    rig.add(sweep([v(0.54, 0.085, 0.722), v(0.3, 0.09, 0.712), v(0.1, 0.095, 0.715), v(-0.15, 0.09, 0.728), v(-0.27, 0.065, 0.728)], 0.0135, "frame_black", segments=8, per=3), mirror=True)
    rig.add(sweep([v(-0.27, -0.065, 0.728), v(-0.29, 0, 0.73), v(-0.27, 0.065, 0.728)], 0.0135, "frame_black", segments=8, per=3))
    rig.add(sweep([v(0.48, 0.1, 0.43), v(0.3, 0.106, 0.56), v(0.13, 0.112, 0.68), v(0.1, 0.1, 0.714)], 0.015, "frame_black", segments=8, per=3), mirror=True)
    rig.add(extrude_outline([(0.96, 0.84), (1.02, 0.9), (1.045, 0.8), (1.04, 0.66), (1.0, 0.7)], 0.035, 0.05, "frame_black", round=0.004, steps=1), mirror=True)
    rig.add(rod(v(0.47, -0.12, 0.375), v(0.47, 0.12, 0.375), 0.012, "steel", segments=8))


def swingarm(rig):
    pivot = v(0.47, 0, 0.375)
    axle = rig.rear_axle
    for side in (-1, 1):
        y = side * 0.115
        rig.add(loft_path([v(pivot.x, y, pivot.z), v(0.25, y, 0.35), v(axle.x + 0.02, y, axle.z + 0.002)], [rounded_rect(0.028, 0.058, 0.008, 12), rounded_rect(0.028, 0.05, 0.008, 12), rounded_rect(0.028, 0.04, 0.008, 12)], "frame_black", per=3, up=UP))
        rig.add(extrude_outline([(-0.035, 0.30), (0.04, 0.30), (0.04, 0.33), (-0.035, 0.33)], y + side * 0.01 - 0.007, y + side * 0.01 + 0.007, "frame_black", round=0.003, steps=1))
        rig.add(disc(v(0.0, y + side * 0.018, axle.z), LEFT, 0.014, 0.008, "steel", segments=6))
    rig.add(loft_path([v(0.41, -0.115, 0.37), v(0.41, 0.115, 0.37)], rounded_rect(0.03, 0.04, 0.008, 12), "frame_black", per=1, up=UP))
    for side in (-1, 1):
        rig.add(shock(v(0.035, side * 0.135, 0.37), v(0.13, side * 0.135, 0.665), body_r=0.019, spring_r=0.03, wire_r=0.0048, coils=7, spring=(0.2, 0.82), body="engine_black", spring_material="chrome"))


def dome(centre, radius, depth, material, axis, segments=24):
    profile = [(0.0, 0.0), (radius, 0.0), (radius, depth * 0.45), (radius * 0.88, depth * 0.85), (radius * 0.55, depth), (0.0, depth)]
    return revolve(profile, material, origin=centre, axis=axis, segments=segments)


def engine(rig):
    case = [(0.545, 0.44), (0.57, 0.50), (0.64, 0.53), (0.86, 0.53), (0.915, 0.50), (0.935, 0.42), (0.915, 0.33), (0.87, 0.27), (0.77, 0.235), (0.63, 0.245), (0.56, 0.29), (0.535, 0.37)]
    rig.add(extrude_outline(case, -0.105, 0.105, "meteor350_case", round=0.02, steps=2, count=40, smooth=True))
    right = [(0.56, 0.465), (0.62, 0.49), (0.76, 0.485), (0.84, 0.465), (0.865, 0.40), (0.845, 0.335), (0.77, 0.265), (0.64, 0.262), (0.575, 0.3), (0.553, 0.38)]
    rig.add(extrude_outline(right, -0.124, -0.1, "meteor350_case", round=0.01, steps=2, count=36, smooth=True))
    rig.add(dome(v(0.668, -0.122, 0.368), 0.086, 0.03, "meteor350_case", (0, -1, 0), 28))
    clutch = v(0.668, -0.122, 0.368)
    rig.add(disc(clutch + v(0, -0.0305, 0), (0, -1, 0), 0.0475, 0.002, "meteor350_machined", segments=28, inner=0.0435))
    for k in range(10):
        a = 2 * math.pi * k / 10 + 0.15
        rig.add(disc(clutch + v(math.cos(a) * 0.08, -0.0215, math.sin(a) * 0.08), (0, -1, 0), 0.0055, 0.007, "meteor350_machined", segments=6))
    oval = ellipse(0.041, 0.011, count=20)
    rig.add(plate([(p.x, p.y) for p in oval], "meteor350_case", origin=clutch + v(0, -0.034, 0), u=FORWARD, w=UP, depth=0.004, round=0.0015, steps=1))
    size = 0.0056
    span = text_width("ROYAL ENFIELD") * size
    rig.add(lettering("ROYAL ENFIELD", clutch + v(-span / 2, -0.0348, -size / 2), FORWARD, UP, size, 0.0015, "meteor350_machined", thickness=0.0006))
    timing = v(0.802, -0.122, 0.398)
    outline_points = [(timing.x + math.cos(2 * math.pi * k / 24) * 0.062, timing.z + math.sin(2 * math.pi * k / 24) * 0.047) for k in range(24)]
    rig.add(extrude_outline(outline_points, -0.14, -0.118, "meteor350_case", round=0.008, steps=2))
    for k in range(8):
        a = 2 * math.pi * k / 8 + 0.2
        rig.add(disc(v(timing.x + math.cos(a) * 0.054, -0.1405, timing.z + math.sin(a) * 0.04), (0, -1, 0), 0.0048, 0.006, "meteor350_machined", segments=6))
    rig.add(disc(v(0.762, -0.1265, 0.294), (0, -1, 0), 0.0135, 0.004, "meteor350_machined", segments=16, inner=0.0095))
    rig.add(disc(v(0.762, -0.1265, 0.294), (0, -1, 0), 0.0098, 0.0034, "lens_clear", segments=16))
    gearbox = [(0.52, 0.45), (0.6, 0.474), (0.64, 0.41), (0.62, 0.33), (0.54, 0.318), (0.512, 0.39)]
    rig.add(extrude_outline(gearbox, -0.118, -0.098, "meteor350_case", round=0.007, steps=2, count=24, smooth=True))
    for x, z in ((0.53, 0.44), (0.6, 0.458), (0.53, 0.335), (0.605, 0.335)):
        rig.add(disc(v(x, -0.119, z), (0, -1, 0), 0.0045, 0.005, "meteor350_machined", segments=6))
    left = [(0.68, 0.49), (0.86, 0.49), (0.905, 0.42), (0.875, 0.33), (0.78, 0.29), (0.68, 0.32)]
    rig.add(extrude_outline(left, 0.1, 0.118, "meteor350_case", round=0.008, steps=2, count=28, smooth=True))
    rig.add(dome(v(0.785, 0.116, 0.405), 0.075, 0.026, "meteor350_case", (0, 1, 0), 28))
    rig.add(extrude_outline([(0.50, 0.33), (0.6, 0.3), (0.665, 0.36), (0.63, 0.45), (0.52, 0.44)], 0.1, 0.122, "meteor350_case", round=0.008, steps=2, count=24, smooth=True))
    tilt = math.radians(6)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    base = v(0.768, 0, 0.515)
    rig.add(finned(base, axis, 0.112, (0.06, 0.055), (0.1, 0.088), 8, "meteor350_finblack", "meteor350_finedge", shape="square", corner=0.22, pitch_ratio=0.42, count=20))
    head = base + axis * 0.112
    rig.add(finned(head, axis, 0.085, (0.07, 0.066), (0.112, 0.098), 5, "meteor350_finblack", "meteor350_finedge", shape="square", corner=0.22, pitch_ratio=0.4, count=20))
    top = head + axis * 0.085
    rings = []
    for k, (h, s) in enumerate(((0.0, 1.0), (0.012, 1.0), (0.026, 0.93), (0.034, 0.78))):
        rings.append(ring(top + axis * h, FORWARD, LEFT, rounded_rect(0.2 * s, 0.15 * s, 0.03, 24)))
    rig.add(loft(rings, "meteor350_case"))
    port = head + axis * 0.035 + v(0.1, -0.025, 0)
    rig.add(rod(port + v(-0.02, 0, 0), port + v(0.02, -0.005, -0.005), 0.026, "meteor350_case", segments=12))
    rig.add(extrude_outline([(0.556, 0.57), (0.646, 0.57), (0.652, 0.675), (0.56, 0.68)], -0.11, -0.004, "chrome", round=0.01, steps=2))
    for k in range(5):
        z = 0.586 + k * 0.017
        rig.add(extrude_outline([(0.569, z), (0.637, z), (0.638, z + 0.0075), (0.57, z + 0.0075)], -0.1135, -0.106, "trim_black", round=0.002, steps=1))
    rig.add(rod(v(0.60, -0.03, 0.66), v(0.66, -0.02, 0.64), 0.022, "meteor350_case", segments=10))
    rig.add(sweep([head + axis * 0.06 + v(-0.04, -0.06, 0), v(0.7, -0.085, 0.72), v(0.66, -0.07, 0.75)], 0.005, "rubber", segments=6, per=3))
    return port + v(0.02, -0.005, -0.005)


def exhaust(rig, port):
    header = [port, port + v(0.03, -0.03, -0.022), v(0.958, -0.09, 0.55), v(0.968, -0.108, 0.45), v(0.963, -0.118, 0.33), v(0.935, -0.126, 0.25), v(0.875, -0.131, 0.217), v(0.815, -0.133, 0.213)]
    rig.add(sweep(header, 0.021, "chrome", segments=14, per=3))
    front, back = 0.835, -0.215

    def bottom(x):
        return 0.177 + (front - x) * 0.011

    def lateral(x):
        return -0.133 - (front - x) * 0.04

    stations = [(0.835, 0.0225), (0.818, 0.031), (0.8, 0.036), (0.3, 0.036), (0.296, 0.0375), (0.25, 0.052), (0.244, 0.0528), (0.238, 0.052), (-0.185, 0.052), (-0.205, 0.0495), (back, 0.046)]
    rings = [ring(v(x, lateral(x), bottom(x) + max(r, 0.036)), LEFT, UP, circle(r, 24)) for x, r in stations]
    materials = ["chrome"] * 4 + ["polished"] * 6
    rig.add(loft(rings, materials, caps=True, cap_material="polished"))
    tip = v(back - 0.001, lateral(back), bottom(back) + 0.046)
    rig.add(disc(tip, (-1, 0, 0), 0.034, 0.003, "grille", segments=18))
    rig.add(disc(tip + v(-0.0015, 0, 0), (-1, 0, 0), 0.04, 0.002, "steel", segments=18, inner=0.034))
    for x, r in ((0.72, 0.036), (0.56, 0.036), (0.4, 0.036), (0.17, 0.052), (-0.07, 0.052)):
        centre = v(x, lateral(x), bottom(x) + r)
        rig.add(disc(centre + v(0, -r * 0.82, r * 0.55), (0, -0.82, 0.55), 0.0055, 0.004, "steel", segments=8))
    can_top = bottom(0.08) + 0.104
    rig.add(sweep([v(0.08, lateral(0.08) + 0.02, can_top - 0.006), v(0.09, -0.14, can_top + 0.04), v(0.13, -0.125, 0.37)], 0.008, "frame_black", segments=6, per=3))


def controls(rig, steer):
    clamp = v(1.035, 0, 1.048)
    rig.add(rod(steer.at_height(0.985) + v(0.01, 0.045, 0.0), clamp + v(0, 0.045, -0.005), 0.012, "frame_black", segments=10), mirror=True)
    rig.add(rod(clamp + v(-0.012, -0.05, 0.0), clamp + v(0.012, -0.05, 0.0), 0.02, "frame_black", segments=10), mirror=True)
    path = [v(0.878, -0.378, 1.1), v(0.89, -0.27, 1.1), v(0.95, -0.225, 1.095), v(1.01, -0.17, 1.075), v(1.035, -0.1, 1.05), clamp, v(1.035, 0.1, 1.05), v(1.01, 0.17, 1.075), v(0.95, 0.225, 1.095), v(0.89, 0.27, 1.1), v(0.878, 0.378, 1.1)]
    rig.add(sweep(path, 0.011, "frame_black", segments=10, per=3))
    hands = []
    housing = [(0.9 + p.x, 1.106 + p.y) for p in rounded_rect(0.05, 0.044, 0.014, 16)]
    for side in (-1, 1):
        inner = v(0.888, side * 0.268, 1.1)
        outer = v(0.879, side * 0.376, 1.1)
        rig.add(grip(inner, outer, radius=0.017, material="rubber", end="chrome"))
        hands.append(v(0.884, side * 0.323, 1.1))
        rig.add(extrude_outline(housing, side * 0.245 - 0.019, side * 0.245 + 0.019, "trim_black", round=0.009, steps=2))
        rig.add(disc(v(0.874, side * 0.238, 1.116), (-1, 0, 0), 0.0065, 0.004, "meteor350_red" if side < 0 else "steel", segments=10))
        rig.add(disc(v(0.874, side * 0.252, 1.096), (-1, 0, 0), 0.0055, 0.004, "steel", segments=10))
        rig.add(rod(v(0.915, side * 0.205, 1.1), v(0.915, side * 0.225, 1.1), 0.014, "trim_black", segments=10))
        rig.add(lever(v(0.925, side * 0.215, 1.1), v(0.935, side * 0.355, 1.088)))
        rig.add(mirror(v(0.905, side * 0.212, 1.115), v(0.872, side * 0.31, 1.245), radius=0.052, material="chrome", stalk="chrome", facing=(-1, 0, 0.12)))
    rig.add(rod(v(0.945, -0.19, 1.1), v(0.945, -0.19, 1.14), 0.016, "trim_black", segments=10))
    speedo = v(1.148, 0.0, 1.062)
    face = v(-0.55, 0, 0.83).normalized()
    rig.add(revolve([(0.0, -0.04), (0.04, -0.038), (0.054, -0.02), (0.056, 0.0), (0.05, 0.006), (0.0, 0.006)], "trim_black", origin=speedo, axis=face, segments=24, per=1))
    rig.add(disc(speedo + face * 0.004, face, 0.046, 0.004, "gauge", segments=24))
    rig.add(disc(speedo + face * 0.0065, face, 0.05, 0.002, "chrome", segments=24, inner=0.045))
    right = -LEFT
    top = LEFT.cross(face).normalized()
    dial = speedo + face * 0.0064
    for k in range(13):
        a = math.radians(-125 + 250 * k / 12)
        direction = right * math.sin(a) + top * math.cos(a)
        rig.add(dot(dial + direction * 0.038, face, 0.0032 if k % 3 == 0 else 0.0022, "meteor350_dial", sides=4))
    a = math.radians(-70)
    direction = right * math.sin(a) + top * math.cos(a)
    side_dir = face.cross(direction).normalized()
    rig.add(shell([[dial - side_dir * 0.0014, dial + side_dir * 0.0014], [dial + direction * 0.034 - side_dir * 0.0007, dial + direction * 0.034 + side_dir * 0.0007]], 0.0006, "meteor350_red"))
    rig.add(dot(dial, face, 0.005, "trim_black", sides=8))
    window = dial - top * 0.02
    rig.add(shell([[window - right * 0.013 - top * 0.0055, window - right * 0.013 + top * 0.0055], [window + right * 0.013 - top * 0.0055, window + right * 0.013 + top * 0.0055]], 0.0006, "meteor350_lcd"))
    pod = v(1.122, -0.092, 1.079)
    rig.add(revolve([(0.0, -0.03), (0.03, -0.028), (0.036, 0.0), (0.0, 0.004)], "trim_black", origin=pod, axis=face, segments=20, per=1))
    rig.add(disc(pod + face * 0.002, face, 0.029, 0.004, "gauge", segments=20))
    rig.add(disc(pod + face * 0.0045, face, 0.021, 0.0015, "meteor350_lcd", segments=20))
    rig.add(disc(pod + face * 0.0045, face, 0.031, 0.0015, "chrome", segments=20, inner=0.028))
    rig.add(rod(speedo - face * 0.03, steer.at_height(0.99) + v(0.03, 0, 0.0), 0.01, "frame_black", segments=6))
    return hands


def front_end(rig, steer):
    for side in (-1, 1):
        y = side * FORK_Y
        top = steer.leg(1.0) + v(0, y, 0)
        axle = rig.front_axle + v(0, y, 0)
        rig.add(fork_leg(top, axle, stanchion=0.0205, slider=0.031, slider_len=0.33, upper="chrome", lower="engine_black", cap="frame_black", segments=12))
        rig.add(rod(steer.leg(0.79) + v(0, y, 0), steer.leg(0.97) + v(0, y, 0), 0.0265, "frame_black", segments=14))
        low = rig.front_axle + v(0, y, 0) + steer.direction * 0.16
        rig.add(plate([(-0.006, 0.0), (0.006, 0.0), (0.006, 0.09), (-0.006, 0.09)], "meteor350_reflector", origin=low + v(0.03, 0, 0), u=LEFT, w=steer.direction, depth=0.004, steps=1))
    for z in (0.985, 0.8):
        centre = steer.leg(z).lerp(steer.at_height(z), 0.45)
        rig.add(triple_clamp(centre, steer.direction, FORK_Y, "frame_black", thickness=0.03, radius=0.032))
    rig.add(caliper(rig.front_axle, 0.15, -0.075, angle=135, span=0.085, height=0.05, width=0.05, material="caliper_black"))
    rig.add(disc(rig.front_axle + v(0, -0.058, 0), LEFT, 0.06, 0.003, "steel", segments=24, inner=0.05), "Wheel_F")
    centre = v(1.293, 0, 0.905)
    body, lens = headlamp(centre, (1, 0, 0), 0.094, depth=0.115, shell="frame_black", bezel="chrome", lens="lens_head", segments=28)
    rig.add(body)
    rig.headlight(lens)
    rig.add(revolve([(0.094, -0.034), (0.0985, -0.029), (0.1005, -0.012), (0.1005, 0.002), (0.094, 0.002)], "chrome", origin=centre, axis=(1, 0, 0), segments=28, close=True))
    rig.add(disc(centre + v(0.004, 0, 0), (1, 0, 0), 0.03, 0.006, "chrome", segments=16))
    for side in (-1, 1):
        y = side * FORK_Y
        rig.add(sweep([steer.leg(0.9) + v(0.0, y, 0.0), v(1.17, side * 0.1, 0.903), v(1.215, side * 0.092, 0.905)], 0.009, "frame_black", segments=6, per=3))
        blinker(rig, v(1.19, side * 0.1, 0.886), v(1.196, side * 0.158, 0.886))
    front_fender(rig)


def chain_side(rig):
    rig.add(chain(v(0, 0.095, rig.rear_radius), 0.103, v(0.535, 0.095, 0.36), 0.042, 0.095, detail="band"))
    rig.add(extrude_outline([(0.43, 0.425), (0.43, 0.442), (0.2, 0.448), (0.03, 0.442), (-0.02, 0.43), (0.0, 0.42), (0.2, 0.43)], 0.08, 0.12, "frame_black", round=0.004, steps=1, count=24, smooth=True))


def pegs(rig):
    pegs_at = []
    for side in (-1, 1):
        peg = v(0.925, side * 0.25, 0.335)
        rig.add(sweep([v(0.935, side * 0.098, 0.245), v(0.93, side * 0.16, 0.3), v(0.925, side * 0.2, 0.33)], 0.012, "frame_black", segments=8, per=3))
        rig.add(revolve([(0.0, 0.0), (0.015, 0.0), (0.017, 0.01), (0.017, 0.085), (0.014, 0.1), (0.0, 0.1)], "rubber", origin=peg - v(0, side * 0.05, 0), axis=(0, side, 0), segments=10, per=1))
        pegs_at.append(peg)
        rig.add(sweep([v(0.14, side * 0.12, 0.38), v(0.13, side * 0.15, 0.34), v(0.125, side * 0.17, 0.33)], 0.009, "frame_black", segments=6, per=3))
        rig.add(rod(v(0.125, side * 0.165, 0.33), v(0.125, side * 0.23, 0.33), 0.012, "rubber", segments=8))
    rig.add(sweep([v(0.83, -0.12, 0.29), v(0.9, -0.16, 0.31), v(0.975, -0.18, 0.335)], 0.008, "frame_black", segments=6, per=3))
    rig.add(rod(v(0.975, -0.165, 0.335), v(0.975, -0.215, 0.335), 0.014, "rubber", segments=8))
    rig.add(sweep([v(0.8, 0.125, 0.33), v(0.9, 0.16, 0.355), v(0.985, 0.175, 0.37)], 0.0075, "frame_black", segments=6, per=3))
    rig.add(rod(v(0.985, 0.16, 0.37), v(0.985, 0.21, 0.37), 0.011, "rubber", segments=8))
    return pegs_at


def cast_wheel(rim, width, aspect, rotor_spec, sprocket_spec=None, segments=36):
    rim_r = rim * INCH / 2
    height = width * aspect
    rim_w = width * 0.68
    bm = tyre(rim_r, width, height, segments=segments, rim_width=rim_w, crown=0.6)
    merge(bm, wheel_rim(rim_r, rim_w, "meteor350_wheel", segments=segments, depth=0.026, lip="meteor350_machined"))
    merge(bm, cast_spokes(rim_r, 0.04, 5, "y", 0.025, 0.0142, 0.0128, 0.0, 0.3, 0.33, 0.0, "meteor350_wheel", rim_inset=0.026, profile_count=6))
    hw = 0.055
    merge(bm, revolve([(0, -hw - 0.012), (0.018, -hw - 0.012), (0.038, -hw), (0.038, hw), (0.018, hw + 0.012), (0, hw + 0.012)], "meteor350_wheel", segments=20))
    merge(bm, rotor(**rotor_spec))
    if sprocket_spec:
        merge(bm, sprocket(**sprocket_spec))
    return bm, rim_r + height


def build():
    rig = Rig(
        WHEELBASE,
        front=cast_wheel(19, 0.1, 0.9, {"radius": 0.15, "inner": 0.106, "offset": -0.07, "holes": 36, "carrier": "engine_black", "bolts": 5, "hub_radius": 0.036, "segments": 40}),
        rear=cast_wheel(17, 0.14, 0.7, {"radius": 0.135, "inner": 0.096, "offset": -0.075, "holes": 24, "carrier": "engine_black", "bolts": 5, "hub_radius": 0.036, "segments": 40}, {"teeth": 39, "radius": 0.103, "offset": 0.095}),
    )
    steer = rig.steering(RAKE, OFFSET)
    frame(rig, steer)
    swingarm(rig)
    port = engine(rig)
    exhaust(rig, port)
    tank(rig)
    seat(rig)
    side_panels(rig)
    rear_fender(rig)
    tail(rig)
    backrest(rig)
    front_end(rig, steer)
    chain_side(rig)
    rig.add(caliper(rig.rear_axle, 0.135, -0.075, angle=110, span=0.07, height=0.045, width=0.045, material="caliper_black"))
    hands = controls(rig, steer)
    pegs_at = pegs(rig)
    rig.rider(v(0.35, 0, 0.768), hands, pegs_at, outfit="cruiser", helmet="open")
    return rig
