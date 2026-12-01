import bisect
import math

from mathutils import Vector

from bikekit import (
    INCH,
    LEFT,
    UP,
    Rig,
    caliper,
    cast_spokes,
    catmull,
    chain,
    disc,
    ellipse,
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
    merge,
    outline,
    mirror,
    muffler,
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

PAINT = "#b8141e"

GLOSS = register_material("hunter350_gloss_black", "#0e0f10", roughness=0.22, metallic=0.25)
SATIN = register_material("hunter350_satin_black", "#19191a", roughness=0.5, metallic=0.35)
MATTE = register_material("hunter350_matte_black", "#202122", roughness=0.62, metallic=0.4)
FIN = register_material("hunter350_fin_edge", "#3a3b3c", roughness=0.32, metallic=0.6)
CYL = register_material("hunter350_cylinder", "#1c1c1c", roughness=0.5, metallic=0.15)
FIN_EDGE = register_material("hunter350_cylinder_edge", "#343536", roughness=0.35, metallic=0.4)
LETTER = register_material("hunter350_letter_maroon", "#6e0d12", roughness=0.28, metallic=0.1)
GOLD = register_material("hunter350_gold", "#c9a14a", roughness=0.3, metallic=0.8)
BADGE = register_material("hunter350_badge_red", "#c22a2c", roughness=0.35, metallic=0.2)
WHEEL = register_material("hunter350_wheel", "#141516", roughness=0.32, metallic=0.5)
RIM_STRIPE = register_material("hunter350_rim_stripe", "#b3221f", roughness=0.4, metallic=0.1)
SPRING = register_material("hunter350_spring_black", "#121212", roughness=0.4, metallic=0.3)
ROTOR = register_material("hunter350_rotor", "#4c4f52", roughness=0.6, metallic=0.5)
ROTOR_DARK = register_material("hunter350_rotor_dark", "#2a2b2c", roughness=0.55, metallic=0.4)
CARRIER = register_material("hunter350_carrier", "#111112", roughness=0.45, metallic=0.25)
TIP = register_material("hunter350_tip", "#6d7174", roughness=0.3, metallic=0.9)

WHEELBASE = 1.37
SPLIT = 0.665

TANK = [
    (0.520, 0.810, 0.775, 0.085),
    (0.550, 0.836, 0.756, 0.110),
    (0.590, 0.866, 0.736, 0.130),
    (0.640, 0.895, 0.723, 0.148),
    (0.700, 0.920, 0.718, 0.162),
    (0.760, 0.935, 0.716, 0.172),
    (0.820, 0.942, 0.716, 0.177),
    (0.880, 0.943, 0.716, 0.175),
    (0.940, 0.940, 0.716, 0.168),
    (0.980, 0.935, 0.718, 0.158),
    (1.010, 0.930, 0.721, 0.145),
    (1.030, 0.923, 0.726, 0.128),
    (1.044, 0.910, 0.735, 0.104),
    (1.052, 0.888, 0.752, 0.072),
    (1.056, 0.860, 0.775, 0.035),
]


def tank_n(x):
    t = min(1.0, max(0.0, (x - 0.86) / 0.17))
    return 2.35 + 0.75 * t * t * (3 - 2 * t)


def table(rows, column):
    dense = catmull([Vector((r[0], r[column])) for r in rows], 8)
    xs = [p.x for p in dense]
    ys = [p.y for p in dense]

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = bisect.bisect_left(xs, x)
        t = (x - xs[i - 1]) / (xs[i] - xs[i - 1])
        return ys[i - 1] + (ys[i] - ys[i - 1]) * t

    return f


TOP = table(TANK, 1)
BOTTOM = table(TANK, 2)
HALF = table(TANK, 3)


def recess(x, s):
    return 1 - 0.16 * math.exp(-(((x - 0.63) / 0.07) ** 2)) * math.exp(-(((s + 0.15) / 0.5) ** 2))


def tank_half(x, z):
    if x <= TANK[0][0] or x >= TANK[-1][0]:
        return 0.0
    top = TOP(x)
    bottom = BOTTOM(x)
    centre = (top + bottom) / 2
    b = (top - bottom) / 2
    s = (z - centre) / b
    if abs(s) >= 1:
        return 0.0
    n = tank_n(x)
    return HALF(x) * (1 - abs(s) ** n) ** (1 / n) * recess(x, s)


def tank_ring(x, count=32, grow=0.0):
    top = TOP(x)
    bottom = BOTTOM(x)
    centre = (top + bottom) / 2
    b = (top - bottom) / 2 + grow
    a = HALF(x)
    n = tank_n(x)
    points = []
    for k in range(count):
        t = 2 * math.pi * k / count
        c = math.cos(t)
        s = math.sin(t)
        sz = math.copysign(abs(s) ** (2 / n), s)
        sy = math.copysign(abs(c) ** (2 / n), c)
        points.append(v(x, (a * sy * recess(x, sz) + math.copysign(grow, c) * abs(c)), centre + b * sz))
    return points


def tank(rig):
    xs = [TANK[0][0] + (TANK[-1][0] - TANK[0][0]) * k / 26 for k in range(27)]
    xs = sorted(set([round(x, 4) for x in xs] + [SPLIT]))
    rings = [tank_ring(x) for x in xs]
    materials = ["body" if (a + b) / 2 > SPLIT else GLOSS for a, b in zip(xs, xs[1:])]
    rig.add(loft(rings, materials, cap_material=GLOSS))
    cap_centre = v(0.83, 0.0, TOP(0.83) + 0.002)
    rig.add(revolve([(0.0, 0.01), (0.03, 0.009), (0.036, 0.006), (0.038, 0.0), (0.0, -0.01)], "chrome", origin=cap_centre, axis=(0, 0, 1), segments=24))
    rig.add(revolve([(0.0, 0.0115), (0.012, 0.011), (0.0125, 0.0095), (0.0, 0.0095)], GLOSS, origin=cap_centre, axis=(0, 0, 1), segments=12))


def project_strip(points, width, side, material, lift=0.0022, step=0.01):
    points = [Vector(p) for p in points]
    closed = (points[0] - points[-1]).length < 1e-6
    if not closed:
        d0 = (points[1] - points[0]).normalized()
        d1 = (points[-1] - points[-2]).normalized()
        points = [points[0] - d0 * width * 0.5] + points[1:-1] + [points[-1] + d1 * width * 0.5]
    samples = []
    for i, (a, b) in enumerate(zip(points, points[1:])):
        steps = max(1, int((b - a).length / step))
        for k in range(0 if i == 0 else 1, steps + 1):
            samples.append((a + (b - a) * (k / steps), i))
    segments = [(b - a).normalized() for a, b in zip(points, points[1:])]
    rows = []
    for index, (p, i) in enumerate(samples):
        d = segments[i]
        at_joint = index + 1 < len(samples) and samples[index + 1][1] != i
        if at_joint:
            d = (segments[i] + segments[i + 1]).normalized()
        elif closed and index == 0:
            d = (segments[0] + segments[-1]).normalized()
        n = Vector((-d.y, d.x))
        scale = 1.0
        if at_joint:
            scale = min(2.0, 1.0 / max(0.5, abs(Vector((-segments[i].y, segments[i].x)).dot(n))))
        row = []
        for f in (-0.5, 0.5):
            q = p + n * width * f * scale
            y = tank_half(q.x, q.y)
            if y <= 0:
                row = None
                break
            row.append(v(q.x, side * (y + lift), q.y))
        if row:
            rows.append(row)
    if len(rows) < 2:
        return []
    return [shell(rows, 0.0008, material)]


GLYPHS = {
    "R": [[(0, 0), (0, 1), (0.62, 1), (0.84, 0.88), (0.84, 0.62), (0.62, 0.5), (0, 0.5)], [(0.42, 0.5), (0.9, 0)]],
    "O": [[(0.5 + 0.46 * math.cos(2 * math.pi * k / 14), 0.5 + 0.5 * math.sin(2 * math.pi * k / 14)) for k in range(15)]],
    "Y": [[(0, 1), (0.48, 0.48)], [(0.96, 1), (0.48, 0.48), (0.48, 0)]],
    "A": [[(0, 0), (0.48, 1), (0.96, 0)], [(0.2, 0.38), (0.76, 0.38)]],
    "L": [[(0, 1), (0, 0), (0.8, 0)]],
    "E": [[(0.8, 1), (0, 1), (0, 0), (0.8, 0)], [(0, 0.5), (0.6, 0.5)]],
    "N": [[(0, 0), (0, 1), (0.8, 0), (0.8, 1)]],
    "F": [[(0.8, 1), (0, 1), (0, 0)], [(0, 0.5), (0.6, 0.5)]],
    "I": [[(0.4, 0), (0.4, 1)]],
    "D": [[(0, 0), (0, 1), (0.45, 1), (0.8, 0.72), (0.8, 0.28), (0.45, 0), (0, 0)]],
}


def word(rig, text, start, base, height, width, gap, stroke, material, step=0.02):
    span = len(text) * width + (len(text) - 1) * gap
    for side in (-1, 1):
        for i, char in enumerate(text):
            for line in GLYPHS[char]:
                points = []
                for u, w in line:
                    reading = start + i * (width + gap) + u * width
                    x = reading if side < 0 else start + start + span - reading
                    points.append((x, base + w * height))
                for part in project_strip(points, stroke, side, material, step=step):
                    rig.add(part)


def lettering(rig):
    word(rig, "ROYAL", 0.672, 0.733, 0.084, 0.0535, 0.006, 0.02, LETTER)
    word(rig, "ROYAL", 0.876, 0.843, 0.015, 0.0105, 0.003, 0.003, GOLD, step=0.006)
    word(rig, "ENFIELD", 0.866, 0.821, 0.015, 0.0092, 0.0025, 0.003, GOLD, step=0.006)


SEAT = [
    (0.59, 0.82, 0.12, 0.04),
    (0.55, 0.826, 0.2, 0.075),
    (0.47, 0.812, 0.27, 0.105),
    (0.36, 0.803, 0.3, 0.115),
    (0.24, 0.814, 0.3, 0.115),
    (0.14, 0.842, 0.28, 0.11),
    (0.04, 0.862, 0.26, 0.1),
    (-0.06, 0.864, 0.24, 0.095),
    (-0.12, 0.855, 0.21, 0.085),
    (-0.15, 0.838, 0.15, 0.055),
]
TOP_SEAT = table(SEAT, 1)


def seat_line(points, radius=0.0022, material="lining"):
    return sweep([v(x, y, TOP_SEAT(x) + 0.0012) for x, y in points], radius, material, segments=4, per=1)


def seat(rig):
    stations = SEAT
    points = [v(x, 0, top - h / 2) for x, top, w, h in stations]
    profiles = [rounded_rect(w, h, min(h * 0.3, 0.026), 20) for x, top, w, h in stations]
    rig.add(loft_path(points, profiles, "seat_black", per=3, up=UP))
    rig.add(loft_path([v(x, 0, top - h - 0.008) for x, top, w, h in stations[1:-1]], [rounded_rect(w * 0.9, 0.02, 0.008, 20) for x, top, w, h in stations[1:-1]], SATIN, per=2, up=UP))
    lo, hi, half, slope = 0.19, 0.5, 0.1, 0.8
    for k in range(-3, 9):
        c = lo + k * 0.05
        for sign in (-1, 1):
            ys = sorted(((lo - c) / (sign * slope), (hi - c) / (sign * slope)))
            y0 = max(-half, ys[0])
            y1 = min(half, ys[1])
            if y1 - y0 < 0.02:
                continue
            rig.add(seat_line([(c + sign * slope * (y0 + (y1 - y0) * j / 3), y0 + (y1 - y0) * j / 3) for j in range(4)]))
    for x in (0.155,):
        tuck = [v(x, -0.145, TOP_SEAT(x) - 0.06), v(x, -0.142, TOP_SEAT(x) - 0.018), v(x, -0.12, TOP_SEAT(x) + 0.001), v(x, 0.0, TOP_SEAT(x) + 0.002), v(x, 0.12, TOP_SEAT(x) + 0.001), v(x, 0.142, TOP_SEAT(x) - 0.018), v(x, 0.145, TOP_SEAT(x) - 0.06)]
        rig.add(sweep(tuck, 0.0045, "lining", segments=5, per=3))
    for side in (-1, 1):
        welt = [v(x, side * (w / 2 - 0.004), top - 0.012) for x, top, w, h in stations[2:-2]]
        rig.add(sweep(welt, 0.003, "lining", segments=4, per=3))


PANEL = [(0.292, 0.628), (0.36, 0.642), (0.45, 0.655), (0.55, 0.664), (0.6, 0.664), (0.628, 0.646), (0.643, 0.603), (0.637, 0.57), (0.6, 0.545), (0.53, 0.512), (0.46, 0.49), (0.41, 0.485), (0.362, 0.497), (0.334, 0.525), (0.31, 0.58)]


def side_panel(base, crown, count=32):
    loop = outline(PANEL, count, smooth=True)
    cx = sum(p.x for p in loop) / len(loop) + 0.015
    cz = sum(p.y for p in loop) / len(loop) + 0.01
    rings = []
    for scale, lift in ((1.0, -0.012), (1.0, 0.0), (0.985, 0.4), (0.95, 0.62), (0.88, 0.8), (0.76, 0.92), (0.58, 0.98), (0.34, 1.0), (0.08, 1.0)):
        y = base + (lift if lift < 0 else crown * lift)
        rings.append([v(cx + (p.x - cx) * scale, y, cz + (p.y - cz) * scale) for p in loop])
    return loft(rings, GLOSS), cx, cz


def side_panels(rig):
    base = 0.1
    crown = 0.036
    panel, cx, cz = side_panel(base, crown)
    rig.add(panel, mirror=True)
    centre = v(0.43, base + crown - 0.004, 0.574)
    rig.add(disc(centre + v(0, 0.002, 0), LEFT, 0.04, 0.006, BADGE, segments=24), mirror=True)
    rig.add(disc(centre + v(0, 0.004, 0), LEFT, 0.031, 0.006, "trim_black", segments=24), mirror=True)
    rig.add(disc(centre + v(0, 0.006, 0), LEFT, 0.0045, 0.004, "chrome", segments=8), mirror=True)
    for z, half, tall in ((0.588, 0.016, 0.004), (0.574, 0.025, 0.009), (0.558, 0.012, 0.004)):
        rig.add(plate([(-half, -tall / 2), (half, -tall / 2), (half, tall / 2), (-half, tall / 2)], BADGE if z < 0.56 else "polished", origin=centre + v(0, 0.004, z - 0.575), u=(1, 0, 0), w=(0, 0, 1), depth=0.004), mirror=True)
    rig.add(disc(v(0.6, base + 0.012, 0.632), LEFT, 0.008, 0.006, "chrome", segments=8), mirror=True)
    rig.add(extrude_outline([(0.36, 0.51), (0.6, 0.53), (0.62, 0.64), (0.32, 0.63)], -0.1, 0.1, MATTE, round=0.01))


def dome(centre, radius, depth, material, axis, segments=20):
    return revolve([(0.0, depth), (radius * 0.6, depth * 0.95), (radius * 0.92, depth * 0.7), (radius, depth * 0.3), (radius, 0.0), (0.0, 0.0)], material, origin=centre, axis=axis, segments=segments)


def bolt_ring(rig, centre, a, b, count, y, phase=0.0, radius=0.0055):
    for k in range(count):
        t = 2 * math.pi * k / count + phase
        rig.add(disc(v(centre[0] + math.cos(t) * a, y, centre[1] + math.sin(t) * b), LEFT, radius, 0.006, FIN, segments=6))


def oval(cx, cz, a, b, count=28):
    return [(cx + a * math.cos(2 * math.pi * k / count), cz + b * math.sin(2 * math.pi * k / count)) for k in range(count)]


def engine(rig):
    case = [(0.5, 0.42), (0.53, 0.47), (0.62, 0.495), (0.72, 0.5), (0.85, 0.49), (0.89, 0.43), (0.902, 0.33), (0.878, 0.225), (0.8, 0.168), (0.62, 0.163), (0.54, 0.205), (0.495, 0.32)]
    rig.add(extrude_outline(case, -0.085, 0.085, MATTE, round=0.02, count=40, smooth=True))
    right = [(0.54, 0.462), (0.7, 0.484), (0.85, 0.46), (0.888, 0.37), (0.865, 0.29), (0.8, 0.248), (0.65, 0.252), (0.58, 0.266), (0.53, 0.34)]
    rig.add(extrude_outline(right, -0.12, -0.08, SATIN, round=0.014, count=36, smooth=True))
    clutch = (0.705, 0.378)
    rig.add(extrude_outline(oval(clutch[0], clutch[1], 0.122, 0.09), -0.134, -0.11, SATIN, round=0.01, count=30, smooth=True))
    bolt_ring(rig, clutch, 0.111, 0.08, 12, -0.135, phase=0.13)
    drum = (0.655, 0.381)
    rig.add(revolve([(0.066, 0.0), (0.07, 0.004), (0.066, 0.008), (0.062, 0.004)], FIN, origin=v(drum[0], -0.132, drum[1]), axis=(0, -1, 0), segments=32, close=True))
    rig.add(dome(v(drum[0], -0.132, drum[1]), 0.062, 0.016, SATIN, (0, -1, 0), segments=28))
    for points in (
        [(-0.03, -0.017), (-0.03, 0.017), (-0.013, 0.017), (-0.007, 0.008), (-0.013, 0.0), (-0.03, 0.0), (-0.005, -0.017)],
        [(0.025, 0.017), (0.008, 0.017), (0.008, -0.017), (0.025, -0.017)],
        [(0.008, 0.0), (0.021, 0.0)],
    ):
        rig.add(sweep([v(drum[0] + x, -0.1488, drum[1] + z) for x, z in points], 0.0026, FIN, segments=4, per=1))
    small = (0.777, 0.395)
    rig.add(revolve([(0.036, 0.0), (0.039, 0.003), (0.036, 0.006), (0.033, 0.003)], FIN, origin=v(small[0], -0.133, small[1]), axis=(0, -1, 0), segments=20, close=True))
    rig.add(dome(v(small[0], -0.133, small[1]), 0.034, 0.011, SATIN, (0, -1, 0), segments=20))
    tappet = [(0.555, 0.455), (0.62, 0.468), (0.64, 0.445), (0.62, 0.425), (0.56, 0.425), (0.545, 0.44)]
    rig.add(extrude_outline(tappet, -0.128, -0.11, SATIN, round=0.006, count=20, smooth=True))
    rig.add(disc(v(0.595, -0.129, 0.445), LEFT, 0.016, 0.006, FIN, segments=12))
    for x, z in ((0.545, 0.33), (0.86, 0.43), (0.87, 0.33), (0.8, 0.262), (0.62, 0.27)):
        rig.add(disc(v(x, -0.121, z), LEFT, 0.005, 0.004, FIN, segments=6))
    left = [(0.52, 0.43), (0.6, 0.462), (0.7, 0.47), (0.84, 0.45), (0.88, 0.33), (0.84, 0.23), (0.74, 0.2), (0.62, 0.215), (0.53, 0.29)]
    rig.add(extrude_outline(left, 0.08, 0.108, SATIN, round=0.012, count=32, smooth=True))
    alternator = (0.765, 0.335)
    rig.add(extrude_outline(oval(alternator[0], alternator[1], 0.092, 0.092, 32), 0.1, 0.12, SATIN, round=0.008, count=28, smooth=True))
    rig.add(dome(v(alternator[0], 0.118, alternator[1]), 0.078, 0.018, SATIN, (0, 1, 0), segments=28))
    rig.add(revolve([(0.08, 0.0), (0.084, 0.003), (0.08, 0.006), (0.076, 0.003)], FIN, origin=v(alternator[0], 0.118, alternator[1]), axis=(0, 1, 0), segments=32, close=True))
    bolt_ring(rig, alternator, 0.086, 0.086, 8, 0.121, phase=0.2)
    sprocket_cover = [(0.53, 0.37), (0.6, 0.392), (0.665, 0.37), (0.685, 0.31), (0.65, 0.255), (0.58, 0.245), (0.535, 0.28), (0.52, 0.33)]
    rig.add(extrude_outline(sprocket_cover, 0.1, 0.122, SATIN, round=0.008, count=24, smooth=True))
    for x, z in ((0.545, 0.35), (0.66, 0.36), (0.66, 0.27), (0.555, 0.265)):
        rig.add(disc(v(x, 0.123, z), LEFT, 0.0048, 0.005, FIN, segments=6))
    tilt = math.radians(3)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    base = v(0.77, 0, 0.495)
    rig.add(finned(base, axis, 0.13, (0.064, 0.056), (0.104, 0.09), 8, CYL, FIN_EDGE, shape="square", corner=0.22, pitch_ratio=0.34, count=20))
    head = base + axis * 0.13
    rig.add(finned(head, axis, 0.05, (0.074, 0.064), (0.1, 0.086), 3, CYL, FIN_EDGE, shape="square", corner=0.25, pitch_ratio=0.38, taper=0.97, count=20))
    top = head + axis * 0.05
    rings = []
    for along, sx, sy in ((0.0, 0.074, 0.064), (0.006, 0.076, 0.066), (0.014, 0.072, 0.062), (0.02, 0.06, 0.052), (0.024, 0.04, 0.034), (0.026, 0.015, 0.012)):
        rings.append(ring(top + axis * along, v(1, 0, 0), LEFT, rounded_rect(2 * sx, 2 * sy, min(sx, sy) * 0.8, 20)))
    rig.add(loft(rings, CYL))
    throttle = [v(0.71, 0, 0.638), v(0.64, 0, 0.62), v(0.575, 0, 0.6)]
    rig.add(sweep(throttle, [0.022, 0.026, 0.028], SATIN, segments=12, per=2))
    rig.add(rod(v(0.665, 0, 0.627), v(0.655, 0, 0.624), 0.03, FIN, segments=12))
    rig.add(rod(v(0.645, -0.015, 0.64), v(0.64, -0.045, 0.66), 0.006, SATIN, segments=6))
    port = v(0.874, -0.025, 0.63)
    return port


def exhaust(rig, port):
    header = [port, v(0.95, -0.045, 0.605), v(0.985, -0.06, 0.54), v(0.96, -0.075, 0.4), v(0.935, -0.09, 0.29), v(0.9, -0.105, 0.215), v(0.84, -0.12, 0.19), v(0.62, -0.135, 0.192), v(0.5, -0.155, 0.222), v(0.445, -0.165, 0.248)]
    rig.add(sweep(header, 0.024, MATTE, segments=12, per=4))
    rig.add(rod(port - v(0.005, 0, 0), port + v(0.025, -0.004, -0.012), 0.03, SATIN, segments=10))
    start = v(0.46, -0.164, 0.244)
    end = v(0.07, -0.185, 0.35)
    rig.add(muffler(start, end, [(0.0, 0.024), (0.12, 0.04), (0.22, 0.047), (0.93, 0.048), (0.97, 0.046), (1.0, 0.038)], MATTE, end_cap=TIP, segments=22))
    rig.add(sweep([v(0.33, -0.21, 0.27), v(0.25, -0.225, 0.3), v(0.16, -0.225, 0.325)], 0.006, SATIN, segments=6, per=2))
    rig.add(rod(v(0.27, -0.14, 0.31), v(0.27, -0.215, 0.3), 0.012, SATIN, segments=8))


def frame(rig, steer):
    head_low = steer.at_height(0.82)
    head_high = steer.at_height(1.0)
    rig.add(rod(head_low, head_high, 0.032, "frame_black", segments=14))
    spine = [steer.at_height(0.96), v(0.9, 0, 0.865), v(0.72, 0, 0.775), v(0.56, 0, 0.745)]
    rig.add(sweep(spine, 0.026, "frame_black", segments=10, per=4))
    down = [steer.at_height(0.86), v(1.0, 0.04, 0.66), v(0.955, 0.05, 0.5), v(0.925, 0.055, 0.38), v(0.905, 0.055, 0.27), v(0.865, 0.065, 0.165), v(0.62, 0.08, 0.145), v(0.53, 0.085, 0.22), v(0.515, 0.09, 0.4), v(0.53, 0.09, 0.62), v(0.56, 0.085, 0.74)]
    rig.add(sweep(down, 0.017, "frame_black", segments=10, per=3), mirror=True)
    rails = [v(0.6, 0.075, 0.745), v(0.3, 0.085, 0.725), v(0.05, 0.085, 0.738), v(-0.13, 0.075, 0.75)]
    rig.add(sweep(rails, 0.014, "frame_black", segments=8, per=4), mirror=True)
    rig.add(sweep([v(0.5, 0.095, 0.45), v(0.32, 0.1, 0.6), v(0.13, 0.1, 0.725)], 0.013, "frame_black", segments=8, per=3), mirror=True)
    rig.add(rod(v(-0.12, -0.075, 0.75), v(-0.12, 0.075, 0.75), 0.012, "frame_black", segments=8))
    rig.add(rod(v(0.52, -0.12, 0.385), v(0.52, 0.12, 0.385), 0.016, "chrome", segments=10))
    for side in (-1, 1):
        rig.add(extrude_outline([(0.47, 0.34), (0.56, 0.35), (0.57, 0.43), (0.5, 0.46), (0.46, 0.42)], side * 0.098 - 0.006, side * 0.098 + 0.006, "frame_black", round=0.003, count=16, smooth=True))
        rig.add(extrude_outline([(0.1, 0.68), (0.18, 0.7), (0.17, 0.74), (0.1, 0.74)], side * 0.11 - 0.005, side * 0.11 + 0.005, "frame_black", count=12, smooth=True))


def swingarm(rig):
    rz = rig.rear_axle.z
    for side in (-1, 1):
        y = side * 0.112
        path = [v(0.515, y, 0.385), v(0.3, y, 0.352), v(0.08, y, rz + 0.012), v(-0.02, y, rz)]
        rig.add(loft_path(path, [rounded_rect(0.03, 0.062, 0.01, 16), rounded_rect(0.028, 0.056, 0.01, 16), rounded_rect(0.026, 0.05, 0.01, 16), rounded_rect(0.026, 0.044, 0.01, 16)], "frame_black", per=3, up=UP))
        rig.add(disc(v(0.0, side * 0.13, rz), LEFT, 0.016, 0.008, "chrome", segments=8))
    rig.add(loft_path([v(0.42, -0.112, 0.37), v(0.42, 0.112, 0.37)], rounded_rect(0.04, 0.03, 0.01, 12), "frame_black", per=1))


def suspension(rig):
    for side in (-1, 1):
        rig.add(shock(v(0.035, side * 0.135, rig.rear_axle.z + 0.075), v(0.14, side * 0.128, 0.665), body_r=0.02, spring_r=0.03, wire_r=0.0048, coils=8, spring=(0.18, 0.76), segments=10, body=SATIN, spring_material=SPRING, rod_material=FIN, eye=GLOSS))


def fork(rig, steer):
    clamps = []
    for side in (-1, 1):
        y = side * 0.095
        top = steer.leg(0.995) + v(0, y, 0)
        axle = rig.front_axle + v(0, y, 0)
        rig.add(fork_leg(top, axle, stanchion=0.0205, slider=0.031, slider_len=0.27, upper=SATIN, lower=SATIN, seal="rubber", cap=SATIN))
        d = (top - axle).normalized()
        low = axle + d * ((0.585 - axle.z) / d.z)
        high = axle + d * ((0.75 - axle.z) / d.z)
        length = (high - low).length
        bellows = []
        ribs = 9
        for k in range(ribs * 2 + 1):
            bellows.append((0.033 if k % 2 else 0.027, length * k / (ribs * 2)))
        rig.add(revolve([(0.022, -0.004)] + bellows + [(0.022, length + 0.004)], "rubber", origin=low, axis=d, segments=14))
        reflector = axle + d * 0.19 + v(0.02, side * 0.03, 0)
        rig.add(rod(reflector - d * 0.03, reflector + d * 0.03, 0.007, "lens_amber", segments=6))
    for z in (0.985, 0.835):
        centre = steer.at_height(z)
        clamps.append(centre)
        rig.add(triple_clamp(centre, steer.direction, 0.095, SATIN, thickness=0.032 if z > 0.9 else 0.04, radius=0.03, stem=0.035))
    return clamps


def arch(width, depth, thickness, count=10):
    outer = []
    inner = []
    for k in range(count):
        phi = math.pi * (k / (count - 1) - 0.5)
        outer.append(Vector((width * math.sin(phi), depth * (math.cos(phi) - 1))))
        inner.append(Vector(((width - thickness) * math.sin(phi), (depth - thickness) * (math.cos(phi) - 1) - thickness)))
    return outer + inner[::-1]


def wheel_arch(centre, radius, start, stop, width, depth, material, steps=14):
    profile = arch(width, depth, 0.004)
    rings = []
    for k in range(steps + 1):
        a = math.radians(start + (stop - start) * k / steps)
        radial = v(math.cos(a), 0, math.sin(a))
        rings.append(ring(centre + radial * radius, LEFT, radial, [Vector((-p.x, p.y)) for p in profile]))
    return loft(rings, material)


def blade(points, axle, sizes, material):
    path = catmull([Vector((x, z)) for x, z in points], 3)
    count = len(path)
    rings = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, count - 1)] - path[max(i - 1, 0)]).normalized()
        n = Vector((-t.y, t.x))
        if n.dot(p - Vector((axle.x, axle.z))) < 0:
            n = -n
        f = i / (count - 1)
        k = min(int(f * (len(sizes) - 1)), len(sizes) - 2)
        local = f * (len(sizes) - 1) - k
        w = sizes[k][0] + (sizes[k + 1][0] - sizes[k][0]) * local
        d = sizes[k][1] + (sizes[k + 1][1] - sizes[k][1]) * local
        rings.append(ring(v(p.x, 0, p.y), LEFT, v(n.x, 0, n.y), arch(w, d, 0.006, 9)))
    return loft(rings, material)


def fenders(rig):
    fa = rig.front_axle
    rig.add(wheel_arch(fa, rig.front_radius + 0.03, 38, 190, 0.062, 0.045, GLOSS, steps=20))
    for side in (-1, 1):
        rig.add(sweep([fa + v(0.12, side * 0.074, 0.2), fa + v(0.02, side * 0.08, 0.17), fa + v(-0.03, side * 0.085, 0.05)], 0.006, SATIN, segments=6, per=3))
    ra = rig.rear_axle
    hugger = [(0.13, 0.6), (0.04, 0.66), (-0.06, 0.69), (-0.16, 0.692), (-0.24, 0.672), (-0.3, 0.632), (-0.34, 0.58), (-0.36, 0.54)]
    rig.add(blade(hugger, ra, [(0.06, 0.026), (0.07, 0.05), (0.072, 0.062), (0.07, 0.064), (0.066, 0.06), (0.06, 0.052)], GLOSS))
    hanger = [v(-0.33, 0, 0.6), v(-0.35, 0, 0.55), v(-0.362, 0, 0.5), v(-0.368, 0, 0.455)]
    rig.add(loft_path(hanger, [rounded_rect(0.11, 0.03, 0.01, 16), rounded_rect(0.1, 0.028, 0.01, 16), rounded_rect(0.09, 0.026, 0.01, 16), rounded_rect(0.09, 0.026, 0.01, 16)], GLOSS, per=3, up=v(1, 0, 0)))
    tilt = math.radians(15)
    up = v(math.sin(tilt), 0, math.cos(tilt))
    rear = v(-math.cos(tilt), 0, math.sin(tilt))
    origin = v(-0.41, 0, 0.425)
    rig.add(plate([(-0.09, 0.0), (0.09, 0.0), (0.09, 0.11), (-0.09, 0.11)], SATIN, origin=origin, u=(0, 1, 0), w=up, depth=0.008, round=0.003))
    rig.add(plate([(-0.085, 0.006), (0.085, 0.006), (0.085, 0.104), (-0.085, 0.104)], "plate", origin=origin + rear * 0.008, u=(0, 1, 0), w=up, depth=0.0015))
    rig.add(disc(origin + up * 0.125 + rear * 0.006, rear, 0.014, 0.008, "lens_tail", segments=12))
    tail = [v(0.02, 0, 0.75), v(-0.08, 0, 0.758), v(-0.16, 0, 0.762), v(-0.2, 0, 0.762)]
    rig.add(loft_path(tail, [rounded_rect(w, h, 0.012, 16) for w, h in ((0.16, 0.05), (0.15, 0.048), (0.12, 0.044), (0.1, 0.04))], GLOSS, per=2, up=UP))
    rig.add(sweep([v(-0.16, 0, 0.745), v(-0.2, 0, 0.72), v(-0.23, 0, 0.675)], 0.014, GLOSS, segments=8, per=2))


def lights(rig, steer):
    centre = v(1.262, 0, 0.862)
    body, lens = headlamp(centre, (1, 0, 0.04), 0.09, depth=0.105, shell=GLOSS, bezel=GLOSS, lens="lens_head")
    rig.add(body)
    rig.headlight(lens)
    axis = v(1, 0, 0.04).normalized()
    rig.add(revolve([(0.05, 0.0152), (0.07, 0.0118), (0.07, 0.0098), (0.05, 0.0132)], "chrome", origin=centre, axis=axis, segments=24, close=True))
    rig.add(revolve([(0.0, 0.0205), (0.02, 0.0198), (0.024, 0.0175), (0.024, 0.0155), (0.0, 0.0155)], GLOSS, origin=centre, axis=axis, segments=20))
    rig.add(revolve([(0.024, 0.0185), (0.028, 0.0168), (0.028, 0.0152), (0.024, 0.016)], "chrome", origin=centre, axis=axis, segments=20, close=True))
    for k in range(4):
        t = math.pi / 4 + k * math.pi / 2
        a = v(0, math.cos(t), math.sin(t))
        rig.add(rod(centre + axis * 0.0158 + a * 0.028, centre + axis * 0.0128 + a * 0.05, 0.0025, GLOSS, segments=4))
    for side in (-1, 1):
        rig.add(sweep([steer.leg(0.9) + v(0, side * 0.115, 0), v(1.19, side * 0.105, 0.88), v(1.205, side * 0.088, 0.865)], 0.008, SATIN, segments=6, per=3))
        rig.add(indicator(v(1.12, side * 0.12, 0.855), v(1.16, side * 0.19, 0.85), radius=0.022, material="lens_amber", stalk=SATIN))
        rig.add(indicator(v(-0.17, side * 0.05, 0.765), v(-0.215, side * 0.13, 0.77), radius=0.022, material="lens_amber", stalk=SATIN))
    rig.add(revolve([(0.0, -0.04), (0.046, -0.04), (0.05, -0.005), (0.048, 0.0)], GLOSS, origin=v(-0.235, 0, 0.758), axis=(-1, 0, 0), segments=20))
    rig.taillight(lamp_lens(v(-0.235, 0, 0.758), (-1, 0, 0), 0.043, "lens_tail", depth=0.012, segments=20))


def cockpit(rig, steer):
    top = steer.at_height(0.985)
    bar_centre = top + v(0.03, 0, 0.055)
    for side in (-1, 1):
        rig.add(rod(top + v(0.03, side * 0.035, 0.0), bar_centre + v(0, side * 0.035, 0), 0.014, SATIN, segments=8))
    grips = []
    bar = [v(0.94, -0.3, 1.02), v(0.97, -0.2, 1.035), bar_centre + v(0, -0.06, 0), bar_centre + v(0, 0.06, 0), v(0.97, 0.2, 1.035), v(0.94, 0.3, 1.02)]
    rig.add(sweep(bar, 0.011, SATIN, segments=10, per=4))
    for side in (-1, 1):
        inner = v(0.94, side * 0.3, 1.02)
        outer = v(0.935, side * 0.42, 1.018)
        rig.add(grip(inner, outer, radius=0.017, material="rubber", end=SATIN))
        grips.append(inner.lerp(outer, 0.5))
        rig.add(rod(v(0.94, side * 0.255, 1.02), v(0.94, side * 0.295, 1.02), 0.02, SATIN, segments=10))
        rig.add(lever(v(0.965, side * 0.265, 1.03), v(0.93, side * 0.4, 1.035), material=SATIN))
        rig.add(mirror(v(0.95, side * 0.245, 1.04), v(0.925, side * 0.32, 1.17), radius=0.048, material=GLOSS, stalk=SATIN))
    pod = top + v(0.115, 0.032, 0.012)
    pod_axis = v(-0.45, 0, 1)
    rig.add(revolve([(0.0, -0.04), (0.03, -0.036), (0.045, -0.022), (0.05, -0.006), (0.05, 0.008), (0.0, 0.008)], GLOSS, origin=pod, axis=pod_axis, segments=24, per=2))
    rig.add(disc(pod + pod_axis.normalized() * 0.009, pod_axis, 0.041, 0.002, "gauge", segments=24))
    rig.add(disc(pod + pod_axis.normalized() * 0.0105, pod_axis, 0.046, 0.0015, "chrome", segments=24, inner=0.041))
    small = top + v(0.1, -0.062, 0.0)
    rig.add(revolve([(0.0, -0.018), (0.022, -0.016), (0.03, -0.004), (0.03, 0.004), (0.0, 0.004)], GLOSS, origin=small, axis=pod_axis, segments=20))
    rig.add(disc(small + pod_axis.normalized() * 0.005, pod_axis, 0.024, 0.002, "gauge", segments=20))
    for side in (-1, 1):
        rig.add(sweep([v(0.96, side * 0.24, 1.04), v(1.0, side * 0.2, 0.98), v(1.04, side * 0.12, 0.9), v(1.0, side * 0.07, 0.8)], 0.004, "rubber", segments=5, per=3))
    return grips


def controls(rig):
    pegs = []
    for side in (-1, 1):
        peg = v(0.5, side * 0.165, 0.36)
        pegs.append(peg)
        rig.add(extrude_outline([(0.47, 0.33), (0.55, 0.33), (0.56, 0.39), (0.5, 0.41)], side * 0.12 - 0.006, side * 0.12 + 0.006, SATIN, round=0.003, count=12, smooth=True))
        rig.add(rod(peg - v(0, side * 0.05, 0), peg + v(0, side * 0.055, 0), 0.014, "rubber", segments=8))
        rig.add(rod(v(0.17, side * 0.11, 0.45), v(0.17, side * 0.19, 0.44), 0.011, "rubber", segments=8))
        rig.add(sweep([v(0.22, side * 0.105, 0.56), v(0.18, side * 0.115, 0.47), v(0.17, side * 0.115, 0.44)], 0.008, SATIN, segments=6, per=2))
    rig.add(lever(v(0.53, -0.14, 0.37), v(0.64, -0.16, 0.33), material=SATIN))
    rig.add(lever(v(0.53, 0.14, 0.37), v(0.63, 0.16, 0.4), material=SATIN))
    return pegs


def cast_wheel(width, aspect, rim_width, crown, hub_radius, hub_width, rotor_spec, sprocket_spec=None, segments=36):
    rim_r = 17 * INCH / 2
    height = width * aspect
    bm = tyre(rim_r, width, height, segments=segments, rim_width=rim_width, crown=crown)
    merge(bm, wheel_rim(rim_r, rim_width, WHEEL, segments=segments, depth=0.026, lip=WHEEL))
    merge(bm, cast_spokes(rim_r, hub_radius, 10, "straight", 0.036, 0.019, 0.022, material=WHEEL, rim_inset=0.026, profile_count=8))
    hw = hub_width
    merge(bm, revolve([(0, -hw - 0.012), (0.02, -hw - 0.012), (hub_radius, -hw), (hub_radius, hw), (0.02, hw + 0.012), (0, hw + 0.012)], WHEEL, segments=24))
    spec = dict(rotor_spec)
    side = spec.pop("side")
    spec["offset"] = abs(spec["offset"]) * (1 if side > 0 else -1)
    merge(bm, rotor(**spec))
    if sprocket_spec:
        spec = dict(sprocket_spec)
        side = spec.pop("side")
        spec["offset"] = abs(spec["offset"]) * (1 if side > 0 else -1)
        merge(bm, sprocket(**spec))
    return bm, rim_r + height


def build():
    front_rotor = {"side": -1, "radius": 0.15, "inner": 0.1, "offset": 0.068, "holes": 24, "material": ROTOR, "carrier": CARRIER, "bolts": 5, "hub_radius": 0.045}
    rear_rotor = {"side": -1, "radius": 0.135, "inner": 0.093, "offset": 0.075, "holes": 24, "material": ROTOR, "carrier": CARRIER, "bolts": 5, "hub_radius": 0.045}
    rig = Rig(
        WHEELBASE,
        front=cast_wheel(0.11, 0.7, 0.075, 0.6, 0.05, 0.05, front_rotor),
        rear=cast_wheel(0.14, 0.6, 0.095, 0.5, 0.055, 0.06, rear_rotor, {"side": 1, "teeth": 40, "radius": 0.105, "offset": 0.088}),
    )
    for name, spec in (("Wheel_F", front_rotor), ("Wheel_R", rear_rotor)):
        axle = rig.front_axle if name == "Wheel_F" else rig.rear_axle
        band = spec["inner"] + (spec["radius"] - spec["inner"]) * 0.3
        rig.add(disc(axle + v(0, -spec["offset"], 0), LEFT, band, 0.0056, ROTOR_DARK, segments=48, inner=spec["inner"]), name)
    for name, radius, width in (("Wheel_F", 17 * 0.0254 / 2, 0.075), ("Wheel_R", 17 * 0.0254 / 2, 0.095)):
        axle = rig.front_axle if name == "Wheel_F" else rig.rear_axle
        for side in (-1, 1):
            points = []
            for k in range(9):
                a = math.radians(215 + 50 * k / 8)
                points.append(axle + v(math.cos(a) * (radius - 0.006), side * (width / 2 + 0.0015), math.sin(a) * (radius - 0.006)))
            rig.add(sweep(points, 0.0035, RIM_STRIPE, segments=4, per=2), name)
    steer = rig.steering(25, 0.035)
    rig.add(caliper(rig.front_axle, 0.15, -0.068, angle=145, span=0.085, height=0.05, width=0.05, material=SATIN))
    rig.add(caliper(rig.rear_axle, 0.135, -0.075, angle=108, span=0.06, height=0.04, width=0.04, material=SATIN))
    rig.add(sweep([rig.rear_axle + v(0.0, -0.1, 0.03), rig.rear_axle + v(0.04, -0.1, 0.12)], 0.01, SATIN, segments=6, per=1))
    frame(rig, steer)
    tank(rig)
    lettering(rig)
    seat(rig)
    side_panels(rig)
    port = engine(rig)
    exhaust(rig, port)
    swingarm(rig)
    suspension(rig)
    rig.add(chain(rig.rear_axle + v(0, 0.088, 0), 0.105, v(0.6, 0.088, 0.31), 0.042, 0.088, detail="band"))
    rig.add(loft_path([v(0.5, 0.088, 0.385), v(0.3, 0.088, 0.4), v(0.12, 0.088, 0.425)], [arch(0.022, 0.025, 0.003, 8)] * 3, GLOSS, per=2, up=UP))
    fork(rig, steer)
    fenders(rig)
    lights(rig, steer)
    grips = cockpit(rig, steer)
    pegs = controls(rig)
    rig.rider(v(0.32, 0, 0.8), grips, pegs, outfit="classic", helmet="open")
    return rig
