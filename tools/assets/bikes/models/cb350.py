import math

import bmesh
from mathutils import Vector

from bikekit import (
    INCH,
    LEFT,
    UP,
    Rig,
    caliper,
    cast_spokes,
    catmull,
    chain_path,
    combine,
    disc,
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
    loft_x,
    merge,
    mirror,
    muffler,
    plate,
    register_material,
    resample,
    revolve,
    ring,
    rod,
    rotor,
    rounded_rect,
    shell,
    shock,
    slot,
    sprocket,
    sweep,
    triple_clamp,
    tyre,
    v,
    wheel_rim,
)

PAINT = "#4c1822"

WHEEL = register_material("cb350_wheel", "#121314", roughness=0.3, metallic=0.4)
GLOSS = register_material("cb350_gloss_black", "#101112", roughness=0.22, metallic=0.35)
FRAME = register_material("cb350_frame", "#121314", roughness=0.55, metallic=0.15)
ENGINE = register_material("cb350_engine", "#0b0c0d", roughness=0.72, metallic=0.0)
COVER = register_material("cb350_cover_bright", "#eceeef", roughness=0.24, metallic=0.85)
FIN = register_material("cb350_fin_edge", "#d2d5d7", roughness=0.22, metallic=0.9)
SEAT = register_material("cb350_seat", "#4a3529", roughness=0.62, metallic=0.0)
SEAT_SIDE = register_material("cb350_seat_side", "#3b2a21", roughness=0.7, metallic=0.0)
HANGER = register_material("cb350_hanger_satin", "#a7abae", roughness=0.55, metallic=0.55)
OUTLINE = register_material("cb350_badge_black", "#09090a", roughness=0.4, metallic=0.2)
LETTER = register_material("cb350_letter", "#e4e6e7", roughness=0.22, metallic=0.55)
ROTOR = register_material("cb350_rotor", "#d4d7d9", roughness=0.2, metallic=0.95)
TAIL_LENS = register_material("cb350_tail_lens", "#b4b8bb", roughness=0.12, metallic=0.5)

WHEELBASE = 1.441
RAKE = 25.0
OFFSET = 0.055

TANK = [
    (0.552, 0.858, 0.774, 0.100, 0.0),
    (0.582, 0.895, 0.757, 0.130, 0.10),
    (0.628, 0.925, 0.744, 0.152, 0.14),
    (0.700, 0.948, 0.737, 0.170, 0.12),
    (0.780, 0.959, 0.737, 0.183, 0.04),
    (0.870, 0.964, 0.742, 0.187, 0.0),
    (0.950, 0.964, 0.754, 0.179, 0.0),
    (1.005, 0.959, 0.772, 0.161, 0.0),
    (1.042, 0.946, 0.792, 0.134, 0.0),
    (1.066, 0.926, 0.814, 0.103, 0.0),
    (1.080, 0.900, 0.836, 0.067, 0.0),
    (1.086, 0.874, 0.856, 0.028, 0.0),
]
TANK_N = 2.5
TANK_LOW = 0.42
TANK_COUNT = 28


def lerp_table(rows, x, column):
    if x <= rows[0][0]:
        return rows[0][column]
    for a, b in zip(rows, rows[1:]):
        if x <= b[0]:
            f = (x - a[0]) / (b[0] - a[0])
            return a[column] + (b[column] - a[column]) * f
    return rows[-1][column]


def tank_frame(top, bottom):
    centre = bottom + (top - bottom) * TANK_LOW
    return centre, top - centre, centre - bottom


def tank_profile(half, up, down, knee):
    points = []
    for k in range(TANK_COUNT):
        t = 2 * math.pi * k / TANK_COUNT
        c = math.cos(t)
        s = math.sin(t)
        a = half * math.copysign(abs(c) ** (2 / TANK_N), c)
        b = (up if s >= 0 else down) * math.copysign(abs(s) ** (2 / TANK_N), s)
        if knee:
            f = math.exp(-(((b + 0.3 * down) / (0.45 * down)) ** 2))
            a *= 1 - knee * f
        points.append(Vector((a, b)))
    return points


def tank_y(x, z):
    centre, up, down = tank_frame(lerp_table(TANK, x, 1), lerp_table(TANK, x, 2))
    half = lerp_table(TANK, x, 3)
    extent = up if z >= centre else down
    t = min(0.999, abs(z - centre) / extent)
    return half * (1 - t**TANK_N) ** (1 / TANK_N)


def tank(rig):
    rings = []
    for x, top, bottom, half, knee in TANK:
        centre, up, down = tank_frame(top, bottom)
        rings.append(ring(v(x, 0, centre), LEFT, UP, tank_profile(half, up, down, knee)))
    rig.add(loft(rings, "body", along=3))
    cap = v(0.905, 0, 0.962)
    rig.add(revolve([(0.0, 0.016), (0.03, 0.014), (0.036, 0.006), (0.036, -0.01), (0.0, -0.01)], "chrome", origin=cap, axis=UP, segments=18, per=2))
    rig.add(revolve([(0.0, 0.02), (0.012, 0.019), (0.012, 0.014), (0.0, 0.014)], "polished", origin=cap, axis=UP, segments=10))


THICK = 0.24
THIN = 0.09


def serif(u, w):
    return ([(u - 0.14, w), (u + 0.14, w)], 0.085)


def arc(cx, cz, rx, rz, a0, a1, steps, thin=THIN, thick=THICK):
    points = []
    widths = []
    for k in range(steps + 1):
        a = a0 + (a1 - a0) * k / steps
        points.append((cx + rx * math.cos(a), cz + rz * math.sin(a)))
        widths.append(thin + (thick - thin) * abs(math.cos(a)))
    return (points, widths)


GLYPHS = {
    "H": (0.86, [([(0.12, 0.0), (0.12, 1.0)], THICK), ([(0.74, 0.0), (0.74, 1.0)], THICK), ([(0.12, 0.5), (0.74, 0.5)], THIN), serif(0.12, 0.042), serif(0.12, 0.958), serif(0.74, 0.042), serif(0.74, 0.958)]),
    "O": (0.92, [arc(0.46, 0.5, 0.36, 0.455, 0.0, 2 * math.pi, 16)]),
    "N": (0.88, [([(0.12, 0.0), (0.12, 1.0)], THIN), ([(0.12, 1.0), (0.76, 0.0)], THICK), ([(0.76, 0.0), (0.76, 1.0)], THIN), serif(0.12, 0.042), serif(0.06, 0.958), serif(0.80, 0.958)]),
    "D": (0.88, [([(0.15, 0.0), (0.15, 1.0)], THICK), ([(0.0, 0.958), (0.4, 0.958), (0.64, 0.85), (0.76, 0.5), (0.64, 0.15), (0.4, 0.042), (0.0, 0.042)], [THIN, THIN, 0.16, THICK, 0.16, THIN, THIN])]),
    "A": (0.92, [([(0.08, 0.0), (0.46, 1.0)], THIN), ([(0.46, 1.0), (0.84, 0.0)], THICK), ([(0.24, 0.34), (0.68, 0.34)], THIN), serif(0.08, 0.042), serif(0.84, 0.042)]),
    "C": (0.8, [arc(0.44, 0.5, 0.35, 0.455, 0.25 * math.pi, 1.75 * math.pi, 12)]),
    "B": (0.8, [([(0.12, 0.0), (0.12, 1.0)], THICK), ([(0.02, 0.958), (0.44, 0.958), (0.62, 0.86), (0.62, 0.62), (0.44, 0.52), (0.12, 0.52)], 0.12), ([(0.12, 0.52), (0.48, 0.52), (0.68, 0.4), (0.68, 0.14), (0.48, 0.042), (0.02, 0.042)], 0.13)]),
    "3": (0.78, [([(0.08, 0.86), (0.24, 0.96), (0.5, 0.96), (0.65, 0.84), (0.62, 0.63), (0.42, 0.53), (0.26, 0.53)], 0.12), ([(0.42, 0.53), (0.64, 0.43), (0.68, 0.2), (0.52, 0.04), (0.25, 0.04), (0.06, 0.13)], 0.13)]),
    "5": (0.78, [([(0.7, 0.958), (0.16, 0.958), (0.12, 0.56)], 0.12), ([(0.12, 0.56), (0.36, 0.61), (0.6, 0.55), (0.71, 0.34), (0.63, 0.1), (0.42, 0.03), (0.2, 0.04), (0.06, 0.13)], 0.13)]),
    "0": (0.78, [arc(0.39, 0.5, 0.29, 0.455, 0.0, 2 * math.pi, 14, 0.11, 0.17)]),
}


def text_length(text, height, spacing):
    return height * (sum(GLYPHS[c][0] for c in text) + spacing * (len(text) - 1))


def stroke_quads(bm, points, widths, scale, place, outward, index, grow, lift):
    if not isinstance(widths, (list, tuple)):
        widths = [widths] * len(points)
    pts = [Vector((u * scale, w * scale)) for u, w in points]
    count = len(pts)
    loop = (pts[0] - pts[-1]).length < 1e-9
    tangents = []
    for i in range(count):
        if loop and i in (0, count - 1):
            a = pts[-2]
            b = pts[1]
        else:
            a = pts[max(i - 1, 0)]
            b = pts[min(i + 1, count - 1)]
        tangents.append((b - a).normalized())
    if grow and not loop:
        pts[0] = pts[0] - tangents[0] * grow
        pts[-1] = pts[-1] + tangents[-1] * grow
    left = []
    right = []
    for p, t, width in zip(pts, tangents, widths):
        normal = Vector((-t.y, t.x))
        half = width * scale / 2 + grow
        left.append(p + normal * half)
        right.append(p - normal * half)
    for i in range(count - 1):
        quad = [left[i], right[i], right[i + 1], left[i + 1]]
        verts = [bm.verts.new(place(q.x, q.y, lift)) for q in quad]
        face = bm.faces.new(verts)
        face.material_index = index
        face.normal_update()
        if face.normal.dot(outward) < 0:
            face.normal_flip()


def text_mesh(text, height, spacing, place, outward, material, back=None, border=0.0, lift=0.0018, back_lift=0.0008):
    bm = bmesh.new()
    outward = Vector(outward)
    layers = [(material, 0.0, lift)]
    if back:
        layers.insert(0, (back, border, back_lift))
    for name, grow, height_off in layers:
        index = slot(name)
        start = 0.0
        for c in text:
            width, strokes = GLYPHS[c]
            for points, widths in strokes:
                shifted = [(u + start, w) for u, w in points]
                stroke_quads(bm, shifted, widths, height, place, outward, index, grow, height_off)
            start += width + spacing
    return bm


def plane_text(text, height, spacing, centre, right, up, material, back=None, border=0.0, lift=0.0012):
    centre = Vector(centre)
    right = Vector(right).normalized()
    up = Vector(up).normalized()
    normal = right.cross(up)
    length = text_length(text, height, spacing)

    def place(a, b, l):
        return centre + right * (a - length / 2) + up * (b - height / 2) + normal * l

    return text_mesh(text, height, spacing, place, normal, material, back, border, lift, lift * 0.5)


def tank_badges(rig):
    height = 0.036
    spacing = 0.1
    length = text_length("HONDA", height, spacing)
    cx = 0.905
    base = 0.857
    for side in (-1, 1):

        def place(a, b, l, side=side):
            x = cx - length / 2 + a if side < 0 else cx + length / 2 - a
            z = base + b
            return v(x, side * (tank_y(x, z) + l), z)

        rig.add(text_mesh("HONDA", height, spacing, place, (0, side, 0), LETTER, OUTLINE, border=0.0035, lift=0.0026, back_lift=0.0014))


def seat(rig):
    rider = [
        (0.592, 0.843, 0.792, 0.060),
        (0.562, 0.838, 0.777, 0.100),
        (0.512, 0.822, 0.769, 0.136),
        (0.432, 0.806, 0.765, 0.155),
        (0.340, 0.800, 0.764, 0.162),
        (0.262, 0.803, 0.764, 0.160),
        (0.220, 0.808, 0.765, 0.156),
        (0.204, 0.806, 0.766, 0.153),
    ]
    pillion = [
        (0.216, 0.840, 0.790, 0.142),
        (0.203, 0.858, 0.783, 0.148),
        (0.180, 0.866, 0.779, 0.150),
        (0.060, 0.868, 0.777, 0.149),
        (-0.070, 0.866, 0.778, 0.143),
        (-0.135, 0.862, 0.780, 0.137),
        (-0.153, 0.857, 0.782, 0.134),
    ]
    for rows, n in ((rider, 3.4), (pillion, 3.8)):
        stations = []
        for x, top, bottom, half in rows:
            centre = (top + bottom) / 2
            stations.append((x, centre, half, top - centre, centre - bottom, n))
        rig.add(loft_x(stations, SEAT, count=24, along=2))
    pan = [(x, bottom + 0.003, half * 0.97, 0.011, 0.011, 3.0) for x, top, bottom, half in rider[1:] + pillion[2:]]
    rig.add(loft_x(pan, GLOSS, count=12, along=1))
    for side in (-1, 1):
        rig.add(sweep([v(0.54, side * 0.118, 0.828), v(0.42, side * 0.152, 0.803), v(0.25, side * 0.158, 0.806)], 0.0025, SEAT_SIDE, segments=4, per=3))
    rig.add(plane_text("HONDA", 0.017, 0.12, v(-0.1535, 0, 0.822), (0, -1, 0), (0, 0, 1), LETTER, lift=0.0015))


def fender_grid(path, normal_of, half, drop, cols=7):
    grid = []
    for p in path:
        n = normal_of(p)
        row = []
        for j in range(cols):
            s = -1 + 2 * j / (cols - 1)
            row.append(p + LEFT * (s * half) - n * (drop * s * s))
        grid.append(row)
    return grid


def radial(centre):
    def f(p):
        d = p - centre
        d.y = 0
        return d.normalized()

    return f


def fenders(rig):
    axle = rig.front_axle
    radius = rig.front_radius + 0.03
    path = []
    for k in range(19):
        a = math.radians(63 + (206 - 63) * k / 18)
        path.append(axle + v(math.cos(a) * radius, 0, math.sin(a) * radius))
    rig.add(shell(fender_grid(path, radial(axle), 0.064, 0.024), 0.003, "body"))
    for side in (-1, 1):
        y = side * 0.082
        rig.add(sweep([axle + v(-0.08, y, 0.2), axle + v(0.0, y, 0.33), axle + v(0.12, y, 0.27)], 0.0055, "chrome", segments=6, per=3))
        rig.add(sweep([axle + v(-0.03, y, 0.06), axle + v(-0.11, y, 0.25)], 0.006, FRAME, segments=6, per=1))

    rear = rig.rear_axle
    rear_path_pts = [(0.17, 0.665), (0.08, 0.71), (-0.02, 0.738), (-0.12, 0.74), (-0.22, 0.722), (-0.30, 0.688), (-0.355, 0.645), (-0.39, 0.60)]
    rear_path = catmull([v(x, 0, z) for x, z in rear_path_pts], 3)
    rig.add(shell(fender_grid(rear_path, radial(rear + v(-0.03, 0, 0.04)), 0.085, 0.03), 0.003, "body"))
    hugger = []
    for k in range(9):
        a = math.radians(40 + 80 * k / 8)
        hugger.append(rear + v(math.cos(a) * (rig.rear_radius + 0.03), 0, math.sin(a) * (rig.rear_radius + 0.03)))
    rig.add(shell(fender_grid(hugger, radial(rear), 0.07, 0.02), 0.003, GLOSS))


def badge(centre, right, up, scale=1.0, text="CB350", script=True):
    centre = Vector(centre)
    right = Vector(right).normalized()
    up = Vector(up).normalized()
    normal = right.cross(up)
    outer = []
    for k in range(24):
        t = 2 * math.pi * k / 24
        a = math.cos(t) * 0.056
        b = math.sin(t) * 0.025
        if b < 0:
            b *= 1 + 0.35 * (1 - abs(math.cos(t)))
        outer.append((-a * scale, b * scale))
    inner = [(a * 0.88, b * 0.8) for a, b in outer]
    parts = [plate(outer, "chrome", origin=centre, u=-right, w=up, depth=0.003 * scale, round=0.001 * scale)]
    parts.append(plate(inner, OUTLINE, origin=centre + normal * 0.0024 * scale, u=-right, w=up, depth=0.0012 * scale))
    face = centre + normal * 0.0037 * scale
    parts.append(plane_text(text, 0.017 * scale, 0.08, face + up * 0.005 * scale, right, up, "chrome", lift=0.0003))
    if script:
        wave = [(k / 10, 0.12 * math.sin(k * 1.9)) for k in range(11)]
        span = 0.03 * scale

        def place(a, b, l):
            return face + right * (a - span / 2 + 0.006 * scale) + up * (b - 0.0115 * scale) + normal * l

        bm = bmesh.new()
        stroke_quads(bm, wave, 0.07, span, place, normal, slot("rim_gold"), 0.0, 0.0004)
        parts.append(bm)
    return combine(*parts)


def tail(rig):
    lamp = v(-0.29, 0, 0.775)
    housing = []
    for x, w, h, r in ((-0.225, 0.07, 0.05, 0.02), (-0.26, 0.11, 0.07, 0.026), (-0.30, 0.13, 0.078, 0.028), (-0.316, 0.13, 0.078, 0.028)):
        housing.append(ring(v(x, 0, lamp.z), LEFT, UP, rounded_rect(w, h, r, 16)))
    rig.add(loft(housing, "chrome", along=1))
    rig.taillight(plate(rounded_rect(0.116, 0.066, 0.023, 16), TAIL_LENS, origin=v(-0.3155, 0, lamp.z), u=(0, 1, 0), w=(0, 0, 1), depth=0.005, round=0.002))
    rig.add(sweep([v(-0.21, 0, 0.73), v(-0.23, 0, 0.76)], 0.014, GLOSS, segments=8, per=1))
    for side in (-1, 1):
        rig.add(indicator(v(-0.285, side * 0.06, 0.776), v(-0.295, side * 0.13, 0.776), radius=0.019, material="lens_amber", stalk=GLOSS))
    centre = v(-0.395, 0, 0.54)
    tilt = math.radians(14)
    w = v(-math.sin(tilt), 0, math.cos(tilt))
    board = [(-0.105, -0.062), (0.105, -0.062), (0.105, 0.062), (-0.105, 0.062)]
    rig.add(plate(board, "trim_black", origin=centre, u=v(0, 1, 0), w=w, depth=0.006, round=0.002))
    rig.add(badge(centre + v(-0.0062, 0, 0) + w * 0.01, v(0, -1, 0), w, scale=1.05))
    rig.add(sweep([v(-0.36, 0, 0.64), v(-0.385, 0, 0.6), centre + w * 0.05], 0.012, GLOSS, segments=6, per=2))
    rig.add(lamp_lens(centre + w * -0.075 + v(-0.012, 0, 0), v(-1, 0, 0), 0.016, "lens_tail", depth=0.004, segments=10))


def side_panels(rig):
    outline_pts = [(0.578, 0.736), (0.43, 0.740), (0.27, 0.734), (0.237, 0.716), (0.230, 0.672), (0.242, 0.622), (0.28, 0.579), (0.35, 0.553), (0.45, 0.542), (0.54, 0.544), (0.573, 0.564), (0.585, 0.637)]
    rig.add(extrude_outline(outline_pts, 0.102, 0.134, "body", round=0.0135, steps=3, count=40, smooth=True), mirror=True)
    for side in (-1, 1):
        rig.add(badge(v(0.41, side * 0.1338, 0.662), v(-side, 0, 0), (0, 0, 1)))


def cheap_cover(centre, radius, depth, material, axis=(0, 1, 0), segments=16):
    return revolve([(0.0, depth), (radius * 0.7, depth * 0.95), (radius * 0.95, depth * 0.7), (radius, depth * 0.3), (radius, 0.0), (0.0, 0.0)], material, origin=centre, axis=axis, segments=segments)


def engine(rig):
    case = [(0.575, 0.47), (0.64, 0.515), (0.74, 0.525), (0.975, 0.525), (1.012, 0.49), (1.03, 0.40), (1.022, 0.31), (0.985, 0.255), (0.92, 0.232), (0.76, 0.226), (0.64, 0.236), (0.585, 0.27), (0.565, 0.35)]
    rig.add(extrude_outline(case, -0.098, 0.098, GLOSS, round=0.02, count=40, smooth=True))
    clutch = [(0.60, 0.445), (0.655, 0.492), (0.75, 0.506), (0.84, 0.484), (0.895, 0.425), (0.905, 0.35), (0.87, 0.288), (0.79, 0.255), (0.67, 0.25), (0.605, 0.285), (0.584, 0.36)]
    rig.add(extrude_outline(clutch, -0.122, -0.09, GLOSS, round=0.016, steps=3, count=40, smooth=True))
    hub = v(0.67, 0, 0.37)
    lobe = [(hub.x + math.cos(2 * math.pi * k / 24) * 0.097, hub.z + math.sin(2 * math.pi * k / 24) * 0.097) for k in range(24)]
    rig.add(extrude_outline(lobe, -0.133, -0.115, GLOSS, round=0.008, count=24))
    face = -0.1445
    rig.add(revolve([(0.0, 0.0115), (0.07, 0.0115), (0.079, 0.009), (0.083, 0.004), (0.083, 0.0), (0.0, 0.0)], COVER, origin=v(hub.x, -0.133, hub.z), axis=(0, -1, 0), segments=28))
    band = [(p.x, p.y) for p in rounded_rect(0.112, 0.03, 0.015, 16)]
    rig.add(plate(band, OUTLINE, origin=v(hub.x, face + 0.0004, hub.z), u=(-1, 0, 0), w=(0, 0, 1), depth=0.0014))
    rig.add(plane_text("HONDA", 0.0135, 0.1, v(hub.x, face - 0.001, hub.z), (1, 0, 0), (0, 0, 1), LETTER, lift=0.0004))
    for k in range(4):
        a = math.radians(30 + 90 * k)
        rig.add(disc(v(hub.x + math.cos(a) * 0.06, face + 0.0015, hub.z + math.sin(a) * 0.06), LEFT, 0.0055, 0.003, "polished", segments=6))
    rig.add(cheap_cover(v(0.815, -0.12, 0.425), 0.036, 0.018, GLOSS, axis=(0, -1, 0)))
    rig.add(disc(v(0.815, -0.139, 0.425), LEFT, 0.022, 0.003, "polished", segments=12, inner=0.017))
    rig.add(cheap_cover(v(0.95, -0.096, 0.31), 0.045, 0.018, GLOSS, axis=(0, -1, 0)))
    left = [(0.56, 0.40), (0.62, 0.465), (0.74, 0.49), (0.88, 0.485), (0.95, 0.44), (0.975, 0.35), (0.94, 0.27), (0.84, 0.245), (0.68, 0.25), (0.58, 0.30)]
    rig.add(extrude_outline(left, 0.09, 0.122, GLOSS, round=0.016, count=36, smooth=True))
    rig.add(revolve([(0.0, 0.016), (0.062, 0.016), (0.07, 0.01), (0.07, 0.0), (0.0, 0.0)], "chrome", origin=v(0.81, 0.122, 0.35), axis=(0, 1, 0), segments=24))
    rig.add(plate([(-0.03, -0.007), (0.03, -0.007), (0.03, 0.007), (-0.03, 0.007)], OUTLINE, origin=v(0.81, 0.1382, 0.35), u=(1, 0, 0), w=(0, 0, 1), depth=0.0012))
    rig.add(cheap_cover(v(0.64, 0.11, 0.33), 0.04, 0.02, GLOSS))
    rig.add(rod(v(0.715, 0.02, 0.548), v(0.715, 0.13, 0.548), 0.032, ENGINE, segments=12))
    rig.add(disc(v(0.715, 0.132, 0.548), LEFT, 0.026, 0.006, "polished", segments=12))
    rig.add(capsule_box(v(0.655, 0.075, 0.67), 0.03, 0.026, "chrome"))
    tilt = math.radians(7)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    base = v(0.82, 0, 0.5)
    rig.add(finned(base, axis, 0.166, (0.074, 0.062), (0.104, 0.088), 11, ENGINE, FIN, shape="square", corner=0.22, pitch_ratio=0.17, count=16))
    head = base + axis * 0.166
    rig.add(finned(head, axis, 0.068, (0.078, 0.066), (0.106, 0.09), 4, ENGINE, FIN, shape="square", corner=0.25, pitch_ratio=0.2, taper=0.94, count=16))
    top = head + axis * 0.068
    rig.add(loft([ring(top + axis * h, v(math.cos(tilt), 0, -math.sin(tilt)), LEFT, rounded_rect(2 * a, 2 * b, r, 16)) for h, a, b, r in ((0.0, 0.098, 0.08, 0.03), (0.018, 0.094, 0.076, 0.03), (0.03, 0.078, 0.06, 0.025))], GLOSS))
    rig.add(capsule_box(v(0.712, -0.075, 0.66), 0.034, 0.03, "chrome"))
    rig.add(capsule_box(v(0.925, -0.075, 0.66), 0.026, 0.024, "chrome"))
    rig.add(loft_x([(0.60, 0.635, 0.06, 0.06, 0.06, 3.0), (0.66, 0.64, 0.065, 0.065, 0.07, 3.0), (0.72, 0.65, 0.05, 0.05, 0.06, 3.0)], GLOSS, count=16, along=1))
    rig.add(rod(v(0.62, 0.0, 0.62), v(0.73, 0.0, 0.645), 0.028, ENGINE, segments=10))
    rig.add(cheap_cover(v(1.09, -0.045, 0.69), 0.036, 0.02, GLOSS, axis=(1, 0, 0.2)))
    rig.add(sweep([v(0.76, -0.07, 0.515), v(0.735, -0.085, 0.6), v(0.75, -0.075, 0.69)], 0.0045, "brushed", segments=5, per=3))
    rig.add(sweep([v(0.62, -0.06, 0.6), v(0.60, -0.09, 0.53), v(0.63, -0.085, 0.47)], 0.005, "rubber", segments=5, per=3))
    port = head + axis * 0.034 + v(0.07, -0.018, 0)
    return port


def capsule_box(centre, length, radius, material):
    return revolve([(0.0, -length), (radius * 0.8, -length), (radius, -length * 0.6), (radius, length * 0.6), (radius * 0.8, length), (0.0, length)], material, origin=centre, axis=(1, 0, 0), segments=12, per=1)


def exhaust(rig, port):
    header = [
        port,
        port + v(0.04, -0.008, -0.004),
        v(1.02, -0.06, 0.64),
        v(1.058, -0.088, 0.52),
        v(1.066, -0.104, 0.38),
        v(1.045, -0.117, 0.264),
        v(0.975, -0.13, 0.214),
        v(0.84, -0.142, 0.205),
        v(0.68, -0.151, 0.222),
        v(0.52, -0.158, 0.256),
    ]
    rig.add(sweep(header, 0.0185, "chrome", segments=12, per=5))
    rig.add(revolve([(0.019, -0.01), (0.03, -0.006), (0.03, 0.012), (0.019, 0.016)], "chrome", origin=port, axis=v(1, 0, 0.0), segments=12))
    dense = catmull(header[2:], 4)
    twin = []
    count = len(dense)
    for i, p in enumerate(dense):
        a = dense[max(i - 1, 0)]
        b = dense[min(i + 1, count - 1)]
        t = v(b.x - a.x, 0, b.z - a.z).normalized()
        n = v(t.z, 0, -t.x)
        f = min(1.0, i / 4, (count - 1 - i) / 6)
        twin.append(p + n * (0.036 * f) + v(0, 0.012 * f, 0))
    twin = [port + v(-0.01, 0.01, -0.02)] + twin[2:]
    rig.add(sweep(twin, 0.0165, "chrome", segments=10, per=1))
    rig.add(muffler(v(0.70, -0.15, 0.219), v(0.47, -0.16, 0.268), [(0.0, 0.026), (0.06, 0.03), (0.94, 0.03), (1.0, 0.026)], "chrome", segments=16, per=1))
    start = v(0.52, -0.158, 0.256)
    end = v(-0.168, -0.178, 0.368)
    rig.add(muffler(start, end, [(0.0, 0.021), (0.06, 0.023), (0.3, 0.037), (0.62, 0.043), (0.93, 0.046), (0.955, 0.05), (0.975, 0.053), (0.99, 0.05), (1.0, 0.03)], "chrome", end_cap="polished", segments=20, per=2))
    rig.add(revolve([(0.0, 0.0), (0.016, 0.0), (0.016, -0.004)], OUTLINE, origin=end + (end - start).normalized() * 0.0005, axis=end - start, segments=12))
    rig.add(sweep([v(0.16, -0.16, 0.33), v(0.17, -0.14, 0.40), v(0.2, -0.12, 0.43)], 0.008, GLOSS, segments=6, per=2))


def frame(rig, steer):
    head_top = steer.at_height(0.99)
    head_low = steer.at_height(0.80)
    rig.add(rod(head_low, head_top - steer.direction * 0.01, 0.023, FRAME, segments=12))
    rig.add(sweep([steer.at_height(0.96), v(0.98, 0, 0.84), v(0.78, 0, 0.775), v(0.60, 0, 0.745)], 0.02, FRAME, segments=10, per=4))
    rig.add(sweep([steer.at_height(0.83), v(1.058, 0, 0.70), v(1.056, 0, 0.56)], 0.022, FRAME, segments=10, per=3))
    for side in (-1, 1):
        y = side * 0.065
        rig.add(sweep([v(1.056, 0, 0.56), v(1.05, y, 0.48), v(1.042, y, 0.30), v(1.01, y, 0.215), v(0.92, y, 0.195), v(0.66, y, 0.20), v(0.585, y * 1.3, 0.25), v(0.565, side * 0.095, 0.38)], 0.017, FRAME, segments=10, per=4))
        y = side * 0.095
        rig.add(sweep([v(0.60, 0, 0.745), v(0.58, y, 0.70), v(0.57, y, 0.55), v(0.565, y, 0.38)], 0.019, FRAME, segments=10, per=3))
        rig.add(sweep([v(0.60, side * 0.05, 0.75), v(0.45, side * 0.10, 0.758), v(0.15, side * 0.104, 0.764), v(-0.12, side * 0.095, 0.775), v(-0.25, side * 0.07, 0.75)], 0.014, FRAME, segments=8, per=4))
        rig.add(sweep([v(0.53, side * 0.1, 0.50), v(0.35, side * 0.112, 0.62), v(0.18, side * 0.12, 0.716)], 0.014, FRAME, segments=8, per=2))
        rig.add(sweep([v(0.18, side * 0.118, 0.716), v(0.0, side * 0.112, 0.73), v(-0.2, side * 0.1, 0.70)], 0.007, FRAME, segments=6, per=2))
        rig.add(rod(v(0.165, side * 0.098, 0.72), v(0.165, side * 0.15, 0.715), 0.012, FRAME, segments=8))
    rig.add(rod(v(-0.25, -0.07, 0.75), v(-0.25, 0.07, 0.75), 0.012, FRAME, segments=8))
    rig.add(loft_x([(0.25, 0.64, 0.085, 0.07, 0.08, 3.0), (0.58, 0.64, 0.088, 0.075, 0.09, 3.0)], GLOSS, count=16, along=1))


def swingarm(rig):
    pivot = v(0.565, 0, 0.38)
    axle = rig.rear_axle
    for side in (-1, 1):
        y = side * 0.098
        pts = [pivot + v(0, y, 0), pivot.lerp(axle, 0.5) + v(0, y, 0.006), axle + v(0.02, y, 0)]
        rig.add(loft_path(pts, rounded_rect(0.026, 0.056, 0.01, 12), FRAME, per=3, up=UP))
        rig.add(plate([(-0.03, -0.02), (0.025, -0.02), (0.025, 0.02), (-0.03, 0.02)], FRAME, origin=axle + v(0, side * 0.112, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.006))
        rig.add(rod(axle + v(0.0, side * 0.098, 0), axle + v(0, side * 0.118, 0), 0.011, "chrome", segments=8))
        rig.add(plate([(-0.03, -0.01), (0.03, -0.01), (0.01, 0.05), (-0.02, 0.05)], FRAME, origin=v(0.06, side * 0.112, 0.35), u=(1, 0, 0), w=(0, 0, 1), depth=0.008))
    rig.add(rod(pivot + v(0, -0.11, 0), pivot + v(0, 0.11, 0), 0.016, FRAME, segments=10))
    rig.add(rod(v(0.45, -0.098, 0.37), v(0.45, 0.098, 0.37), 0.018, FRAME, segments=10))
    for side in (-1, 1):
        rig.add(shock(v(0.058, side * 0.123, 0.395), v(0.165, side * 0.123, 0.705), body_r=0.022, spring_r=0.031, wire_r=0.0048, coils=9, spring=(0.14, 0.72), body="chrome", spring_material="chrome", eye=GLOSS, segments=12))
    rig.add(chain_band(rig.rear_axle, 0.105, v(0.635, 0, 0.31), 0.036, 0.088))
    guard = [v(0.6, 0.1, 0.36), v(0.4, 0.1, 0.366), v(0.12, 0.1, 0.378)]
    rig.add(loft_path(guard, rounded_rect(0.045, 0.008, 0.003, 8), GLOSS, per=2, up=UP))
    rig.add(caliper(rig.rear_axle, 0.12, -0.075, angle=115, span=0.07, height=0.042, width=0.05, material="caliper_black"))


def chain_band(rear, rear_radius, front, front_radius, y, count=72):
    loop = resample(chain_path(rear, rear_radius, front, front_radius), count, loop=True, smooth=False)
    rings = []
    for i, p in enumerate(loop):
        q = loop[(i + 1) % count]
        o = loop[i - 1]
        t = (q - o).normalized()
        normal = v(-t.y, 0, t.x)
        height = 0.0125 if i % 2 == 0 else 0.0085
        rings.append(ring(v(p.x, y, p.y), LEFT, normal, rounded_rect(0.019, height, 0.003, 6)))
    return loft(rings, "chain", caps=False, loop=True)


def hangers(rig):
    members = [
        ([(0.545, 0.292), (0.44, 0.338), (0.32, 0.39), (0.215, 0.428)], 0.021),
        ([(0.57, 0.392), (0.46, 0.418), (0.34, 0.438), (0.215, 0.444)], 0.019),
        ([(0.47, 0.326), (0.43, 0.42)], 0.016),
        ([(0.36, 0.374), (0.33, 0.437)], 0.015),
        ([(0.43, 0.42), (0.36, 0.374)], 0.012),
    ]
    for side in (-1, 1):
        y = side * 0.143
        for points, width in members:
            profile = rounded_rect(width, 0.011, 0.004, 8)
            rig.add(loft_path([v(x, y, z) for x, z in points], profile, HANGER, per=2, up=LEFT))
        mount = [(0.585, 0.30), (0.585, 0.40), (0.545, 0.408), (0.51, 0.37), (0.51, 0.31), (0.535, 0.282)]
        rig.add(extrude_outline(mount, min(y - 0.006, y + 0.006), max(y - 0.006, y + 0.006), HANGER, round=0.003, count=16, smooth=True))
        rig.add(disc(v(0.215, y + side * 0.004, 0.436), LEFT, 0.017, 0.012, HANGER, segments=10))
        peg = v(0.525, side * 0.2, 0.298)
        rig.add(sweep([v(0.525, side * 0.14, 0.298), peg + v(0, side * 0.05, 0)], 0.015, "rubber", segments=10, per=1))
        pp = v(0.215, side * 0.185, 0.436)
        rig.add(sweep([v(0.215, side * 0.15, 0.436), pp + v(0, side * 0.03, 0)], 0.012, "rubber", segments=8, per=1))
    rig.add(lever(v(0.53, -0.16, 0.32), v(0.66, -0.17, 0.27), material=FRAME, width=0.014))
    rig.add(disc(v(0.665, -0.175, 0.27), LEFT, 0.016, 0.03, "rubber", segments=10))
    rig.add(lever(v(0.60, 0.13, 0.33), v(0.67, 0.17, 0.315), material=FRAME, width=0.012))
    rig.add(sweep([v(0.62, 0.15, 0.31), v(0.68, 0.16, 0.315)], 0.008, "rubber", segments=6, per=1))
    rig.add(sweep([v(0.77, -0.02, 0.20), v(0.68, -0.08, 0.15), v(0.60, -0.12, 0.13)], 0.009, GLOSS, segments=6, per=2))


def stands(rig):
    rig.add(sweep([v(0.52, 0.11, 0.235), v(0.44, 0.135, 0.205), v(0.30, 0.15, 0.19)], 0.011, FRAME, segments=8, per=2))
    rig.add(rod(v(0.30, 0.15, 0.19), v(0.27, 0.165, 0.188), 0.007, "rubber", segments=6))
    for side in (-1, 1):
        rig.add(sweep([v(0.53, side * 0.085, 0.215), v(0.44, side * 0.095, 0.18), v(0.36, side * 0.1, 0.172)], 0.011, FRAME, segments=8, per=2))
    rig.add(rod(v(0.36, -0.1, 0.172), v(0.36, 0.1, 0.172), 0.01, FRAME, segments=8))
    rig.add(rod(v(0.34, -0.1, 0.175), v(0.34, -0.16, 0.185), 0.008, FRAME, segments=6))


def saree_guard(rig):
    y = 0.175
    loop = [v(0.17, y - 0.02, 0.70), v(0.02, y, 0.705), v(-0.18, y, 0.665), v(-0.27, y, 0.56), v(-0.22, y, 0.42), v(-0.08, y, 0.37), v(0.06, y - 0.01, 0.38)]
    rig.add(sweep(loop, 0.0075, GLOSS, segments=6, per=4))
    for a, b in ((v(-0.06, y, 0.69), v(-0.06, y, 0.38)), (v(-0.17, y, 0.66), v(-0.17, y, 0.40)), (v(0.06, y, 0.70), v(0.06, y, 0.39))):
        rig.add(rod(a, b, 0.005, GLOSS, segments=6))
    rig.add(rod(v(-0.25, y, 0.52), v(0.06, y, 0.52), 0.005, GLOSS, segments=6))


def grab_rail(rig):
    path = [v(0.04, -0.15, 0.79), v(-0.10, -0.152, 0.795), v(-0.165, -0.15, 0.82), v(-0.18, -0.14, 0.89), v(-0.175, -0.10, 0.918), v(-0.17, 0.0, 0.922), v(-0.175, 0.10, 0.918), v(-0.18, 0.14, 0.89), v(-0.165, 0.15, 0.82), v(-0.10, 0.152, 0.795), v(0.04, 0.15, 0.79)]
    rig.add(sweep(path, 0.011, GLOSS, segments=10, per=4))
    for side in (-1, 1):
        rig.add(rod(v(0.03, side * 0.15, 0.79), v(0.03, side * 0.105, 0.766), 0.009, GLOSS, segments=6))


def cable(points, radius, material):
    return sweep(points, radius, material, segments=5, per=4)


def fork(rig, steer):
    axle = rig.front_axle
    for side in (-1, 1):
        y = side * 0.1
        rig.add(fork_leg(steer.leg(1.035) + v(0, y, 0), axle + v(0, y, 0), stanchion=0.0205, slider=0.03, slider_len=0.30, upper="chrome", lower=GLOSS, cap="alloy", lug=0.032))
        rig.add(plate([(-0.008, -0.022), (0.008, -0.022), (0.008, 0.022), (-0.008, 0.022)], "lens_amber", origin=steer.leg(0.55) + v(0.03, y, 0), u=(0, 1, 0), w=(math.sin(math.radians(-RAKE)), 0, math.cos(math.radians(RAKE))), depth=0.004))
    for z, t in ((1.015, 0.026), (0.80, 0.034)):
        rig.add(triple_clamp(steer.leg(z).lerp(steer.at_height(z), 0.45), steer.direction, 0.1, "alloy", thickness=t, radius=0.033))
    rig.add(caliper(axle, 0.155, -0.064, angle=152, span=0.085, height=0.05, width=0.058, material="caliper_black"))
    rig.add(cable([axle + v(-0.14, -0.08, 0.1), steer.leg(0.7) + v(-0.04, -0.06, 0), steer.leg(1.0) + v(-0.03, -0.1, 0.1), v(0.95, -0.25, 1.12)], 0.0045, "rubber"))
    rig.add(cable([v(1.06, 0.03, 0.80), v(1.12, 0.05, 0.86), v(1.15, 0.03, 0.95), v(1.17, 0.0, 1.0)], 0.004, "rubber"))
    rig.add(cable([v(1.05, -0.03, 0.82), v(1.0, -0.06, 0.95), v(0.96, -0.18, 1.08), v(0.94, -0.24, 1.12)], 0.004, "rubber"))


def front_lights(rig, steer):
    centre = v(1.31, 0, 0.906)
    axis = v(1, 0, -0.04).normalized()
    body, lens = headlamp(centre, axis, 0.094, depth=0.12, shell=GLOSS, bezel="chrome", lens="lens_head", segments=28)
    rig.add(body)
    rig.headlight(lens)
    rig.add(revolve([(0.05, 0.0), (0.062, 0.0), (0.062, 0.004), (0.05, 0.004)], "chrome", origin=centre + axis * 0.012, axis=axis, segments=20))
    for dz in (0.006, -0.03):
        rig.add(rod(centre + axis * 0.017 + v(0, -0.072, dz), centre + axis * 0.017 + v(0, 0.072, dz), 0.0045, "chrome", segments=6))
    for side in (-1, 1):
        y = side * 0.1
        ear = steer.leg(0.93) + v(0, y, 0)
        rig.add(sweep([ear + v(-0.01, 0, 0.02), ear + v(0.02, 0, 0.0), v(1.245, side * 0.094, 0.906)], 0.012, GLOSS, segments=8, per=2))
        rig.add(indicator(ear + v(0.01, side * 0.02, -0.04), ear + v(0.035, side * 0.09, -0.04), radius=0.02, material="lens_amber", stalk=GLOSS))
    pod = v(1.212, 0, 0.996)
    gauge_axis = v(-0.45, 0, 0.89).normalized()
    shell_bm, face = headlamp(pod, gauge_axis, 0.054, depth=0.055, shell=GLOSS, bezel="chrome", lens="gauge", segments=20)
    rig.add(shell_bm)
    rig.add(face)
    rig.add(disc(pod + gauge_axis * 0.017, gauge_axis, 0.032, 0.002, "lens_clear", segments=16, inner=0.026))
    rig.add(rod(pod - gauge_axis * 0.05, steer.at_height(1.0) + v(0.03, 0, 0), 0.012, GLOSS, segments=8))
    board_centre = v(1.262, 0, 0.785)
    board = [(-0.1, -0.024), (0.1, -0.024), (0.1, 0.024), (-0.1, 0.024)]
    rig.add(plate(board, "trim_black", origin=board_centre, u=(0, -1, 0), w=(0, 0, 1), depth=0.005, round=0.0015))
    rig.add(badge(board_centre + v(0.0052, 0, 0.001), (0, 1, 0), (0, 0, 1), scale=0.72, script=False))
    for side in (-1, 1):
        rig.add(rod(board_centre + v(-0.005, side * 0.09, 0), steer.leg(0.785) + v(0, side * 0.1, 0), 0.006, GLOSS, segments=6))


def cockpit(rig, steer):
    clamp = steer.at_height(1.035) + v(0.02, 0, 0)
    rise = clamp + v(-0.005, 0, 0.035)
    grips = []
    bar = []
    for side in (-1, 1):
        bar.append([rise + v(-0.02, side * 0.12, 0.01), rise + v(-0.12, side * 0.22, 0.05), v(0.905, side * 0.27, 1.115)])
    path = list(reversed(bar[0])) + [rise] + bar[1]
    rig.add(sweep(path, 0.0112, "chrome", segments=10, per=4))
    rig.add(rod(clamp, rise, 0.016, GLOSS, segments=10))
    for side in (-1, 1):
        inner = v(0.903, side * 0.268, 1.115)
        outer = v(0.886, side * 0.395, 1.12)
        rig.add(grip(inner, outer, radius=0.017, material="rubber", end="chrome"))
        grips.append(inner.lerp(outer, 0.5))
        rig.add(lever(v(0.94, side * 0.245, 1.12), v(0.925, side * 0.385, 1.10), material="alloy", width=0.011))
        rig.add(loft_x([(0.885, 1.115, 0.03, 0.028, 0.025, 3.0, side * 0.248), (0.925, 1.118, 0.03, 0.03, 0.03, 3.0, side * 0.248)], GLOSS, count=12, along=1))
        rig.add(mirror(v(0.93, side * 0.235, 1.13), v(0.975, side * 0.33, 1.30), radius=0.044, material="chrome", stalk="chrome"))
    rig.add(loft_x([(0.94, 1.125, 0.022, 0.02, 0.02, 3.0, -0.215), (0.98, 1.125, 0.022, 0.02, 0.02, 3.0, -0.215)], GLOSS, count=12, along=1))
    return grips


def cast_wheel(rim, width, aspect, rim_width, hub_width, crown=0.55, rotor_spec=None, sprocket_spec=None, segments=44):
    rim_r = rim * INCH / 2
    height = width * aspect
    bm = tyre(rim_r, width, height, segments=segments, rim_width=rim_width, crown=crown)
    merge(bm, wheel_rim(rim_r, rim_width, WHEEL, segments=segments, depth=0.036, lip=WHEEL))
    merge(bm, cast_spokes(rim_r, 0.058, count=15, shape="straight", root=0.023, tip=0.026, thickness=0.009, material=WHEEL, rim_inset=0.034, profile_count=6))
    merge(bm, revolve([(0, -hub_width - 0.014), (0.024, -hub_width - 0.014), (0.06, -hub_width), (0.062, -hub_width * 0.4), (0.062, hub_width * 0.4), (0.06, hub_width), (0.024, hub_width + 0.014), (0, hub_width + 0.014)], WHEEL, segments=20))
    if rotor_spec:
        merge(bm, rotor(**rotor_spec, material=ROTOR, segments=40))
    if sprocket_spec:
        merge(bm, sprocket(**sprocket_spec))
    return bm, rim_r + height


def wheel_specs():
    front = cast_wheel(19, 0.1, 0.9, 0.068, 0.048, rotor_spec={"radius": 0.155, "inner": 0.106, "offset": -0.064, "holes": 36, "carrier": OUTLINE, "bolts": 6, "hub_radius": 0.045})
    rear = cast_wheel(18, 0.13, 0.7, 0.088, 0.06, crown=0.5, rotor_spec={"radius": 0.12, "inner": 0.082, "offset": -0.075, "holes": 24, "carrier": OUTLINE, "bolts": 5, "hub_radius": 0.05}, sprocket_spec={"teeth": 41, "radius": 0.105, "offset": 0.088})
    return front, rear


def build():
    front, rear = wheel_specs()
    rig = Rig(WHEELBASE, front, rear)
    steer = rig.steering(rake=RAKE, offset=OFFSET)
    fork(rig, steer)
    frame(rig, steer)
    tank(rig)
    tank_badges(rig)
    seat(rig)
    side_panels(rig)
    port = engine(rig)
    exhaust(rig, port)
    swingarm(rig)
    hangers(rig)
    stands(rig)
    saree_guard(rig)
    grab_rail(rig)
    fenders(rig)
    tail(rig)
    front_lights(rig, steer)
    grips = cockpit(rig, steer)
    pegs = [v(0.525, side * 0.2, 0.298) for side in (-1, 1)]
    rig.rider(v(0.34, 0, 0.802), grips, pegs, outfit="classic", helmet="open")
    return rig
