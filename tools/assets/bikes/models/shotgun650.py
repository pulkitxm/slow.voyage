import math

from mathutils import Vector

from bikekit import (
    INCH,
    LEFT,
    UP,
    Rig,
    caliper,
    chain_path,
    cover,
    disc,
    ellipse,
    extrude_outline,
    finned,
    fork_leg,
    grip,
    indicator,
    lever,
    loft,
    loft_path,
    merge,
    mirror,
    muffler,
    outline,
    plate,
    register_material,
    resample,
    revolve,
    ring,
    rod,
    rotor,
    rounded_rect,
    shell,
    sprocket,
    shock,
    sweep,
    triple_clamp,
    tyre,
    v,
    wheel_rim,
)

PAINT = "#15171a"

WHEELBASE = 1.465
RAKE = 25.3
TRAIL = 0.1014

GLOSS_BLACK = register_material("shotgun650_gloss_black", "#0c0d0e", roughness=0.16, metallic=0.3)
ENGINE = register_material("shotgun650_engine", "#151617", roughness=0.32, metallic=0.55)
FIN = register_material("shotgun650_fin", "#0d0e0f", roughness=0.55, metallic=0.25)
FIN_EDGE = register_material("shotgun650_fin_edge", "#4c5054", roughness=0.45, metallic=0.6)
EXHAUST = register_material("shotgun650_exhaust", "#141414", roughness=0.48, metallic=0.4)
EXHAUST_END = register_material("shotgun650_exhaust_end", "#0a0a0a", roughness=0.6, metallic=0.2)
WHEEL = register_material("shotgun650_wheel", "#1f2123", roughness=0.45, metallic=0.4)
MACHINED = register_material("shotgun650_machined", "#a7abae", roughness=0.28, metallic=0.9)
SEAT = register_material("shotgun650_seat", "#131313", roughness=0.66, metallic=0.0)
STITCH = register_material("shotgun650_stitch", "#4b4b49", roughness=0.7, metallic=0.0)
LETTERS = register_material("shotgun650_letters", "#e6e4de", roughness=0.35, metallic=0.2)
GRAPHIC = register_material("shotgun650_graphic", "#8d949a", roughness=0.3, metallic=0.75)
GRAPHIC_DARK = register_material("shotgun650_graphic_dark", "#2e3134", roughness=0.3, metallic=0.5)
FORK = register_material("shotgun650_fork", "#18191a", roughness=0.28, metallic=0.5)
ALLOY = register_material("shotgun650_alloy", "#9a9ea2", roughness=0.35, metallic=0.85)
REFLECTOR = register_material("shotgun650_reflector", "#e07a10", roughness=0.3, metallic=0.1)
BRACKET = register_material("shotgun650_bracket", "#3d4043", roughness=0.3, metallic=0.6)
RED_REFLECTOR = register_material("shotgun650_red_reflector", "#a3121a", roughness=0.3, metallic=0.1)
PANEL = register_material("shotgun650_panel", "#111214", roughness=0.6, metallic=0.3)
BADGE = register_material("shotgun650_badge", "#5d6266", roughness=0.35, metallic=0.7)
LAMP_DARK = register_material("shotgun650_lamp_dark", "#0e0f10", roughness=0.4, metallic=0.3)


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def interp(table, x):
    if x <= table[0][0]:
        return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            t = t * t * (3 - 2 * t)
            return y0 + (y1 - y0) * t
    return table[-1][1]


def side_plate(points, inner, side, depth, material, round=0.0):
    y0 = inner if side > 0 else -inner - depth
    return plate(points, material, origin=(0, y0, 0), u=(1, 0, 0), w=(0, 0, 1), depth=depth, round=round)


TANK_X0 = 0.55
TANK_X1 = 1.115
TANK_TOP = [(0.55, 0.78), (0.562, 0.84), (0.59, 0.885), (0.65, 0.918), (0.75, 0.94), (0.86, 0.952), (0.96, 0.952), (1.03, 0.94), (1.075, 0.915), (1.103, 0.87), (1.115, 0.81)]
TANK_BOTTOM = [(0.55, 0.748), (0.6, 0.737), (0.8, 0.733), (1.0, 0.737), (1.07, 0.748), (1.115, 0.775)]
TANK_HALF = [(0.55, 0.05), (0.575, 0.1), (0.64, 0.13), (0.74, 0.15), (0.84, 0.158), (0.94, 0.156), (1.02, 0.145), (1.07, 0.122), (1.1, 0.085), (1.115, 0.03)]


def tank_section(x, count=32):
    top = interp(TANK_TOP, x)
    bottom = interp(TANK_BOTTOM, x)
    half = interp(TANK_HALF, x)
    mid = bottom + (top - bottom) * 0.4
    points = []
    for p in ellipse(half, top - mid, mid - bottom, n=2.9, count=count):
        h = (p.y + (mid - bottom)) / (top - bottom)
        tuck = 1 - 0.34 * smooth(0.32, 0.0, h)
        points.append(Vector((p.x * tuck, p.y + mid)))
    return points


def tank_surface(x, z):
    best = None
    for p in tank_section(x, 64):
        if p.x > 0:
            d = abs(p.y - z)
            if best is None or d < best[0]:
                best = (d, p.x)
    return best[1]


def build_tank(rig):
    stations = [TANK_X0 + (TANK_X1 - TANK_X0) * (0.5 - 0.5 * math.cos(math.pi * k / 17)) for k in range(18)]
    rings = [[v(x, p.x, p.y) for p in tank_section(x)] for x in stations]
    rig.add(loft(rings, "body", along=2))
    cap = v(0.885, 0, 0.953)
    rig.add(revolve([(0.0, -0.01), (0.036, -0.01), (0.036, 0.003), (0.033, 0.009), (0.026, 0.012), (0.0, 0.013)], ALLOY, origin=cap, axis=(0.02, 0, 1), segments=20, per=1))
    for side in (-1, 1):
        rig.add(badge(side))


def conform(points, side, lift):
    out = []
    for x, z in points:
        out.append(v(x, side * (tank_surface(x, z) + lift), z))
    return out


def disc_grid(cx, cz, radius, side, lift, rings=4, spokes=16):
    grid = []
    for k in range(rings + 1):
        r = radius * k / rings
        row = []
        for j in range(spokes + 1):
            a = 2 * math.pi * j / spokes
            x = cx + math.cos(a) * r
            z = cz + math.sin(a) * r
            row.append(v(x, side * (tank_surface(x, z) + lift), z))
        if side < 0:
            row = list(reversed(row))
        grid.append(row)
    return grid


def badge(side):
    cx = 0.955
    cz = 0.868
    bm = shell(disc_grid(cx, cz, 0.045, side, 0.0012), 0.0015, GRAPHIC_DARK)
    loop = [(cx + 0.041 * math.cos(2 * math.pi * k / 24), cz + 0.041 * math.sin(2 * math.pi * k / 24)) for k in range(25)]
    merge(bm, sweep(conform(loop, side, 0.0028), 0.0022, BADGE, segments=5, per=1))
    letter_r = [(cx - 0.02, cz - 0.022), (cx - 0.02, cz + 0.02), (cx - 0.002, cz + 0.02), (cx + 0.003, cz + 0.005), (cx - 0.018, cz + 0.001), (cx + 0.004, cz - 0.022)]
    merge(bm, sweep(conform(letter_r, side, 0.0035), 0.0032, BADGE, segments=5, per=2))
    letter_e = [(cx + 0.026, cz + 0.02), (cx + 0.01, cz + 0.02), (cx + 0.008, cz - 0.022), (cx + 0.026, cz - 0.022)]
    merge(bm, sweep(conform(letter_e, side, 0.0035), 0.003, BADGE, segments=5, per=1))
    merge(bm, sweep(conform([(cx + 0.009, cz - 0.001), (cx + 0.023, cz - 0.001)], side, 0.0035), 0.0028, BADGE, segments=5, per=1))
    return bm


def build_seat(rig):
    top_table = [(0.195, 0.84), (0.203, 0.858), (0.218, 0.866), (0.245, 0.858), (0.29, 0.83), (0.35, 0.812), (0.43, 0.804), (0.51, 0.8), (0.57, 0.792), (0.62, 0.772)]
    half_table = [(0.195, 0.07), (0.203, 0.118), (0.22, 0.145), (0.29, 0.152), (0.38, 0.14), (0.48, 0.112), (0.57, 0.082), (0.62, 0.055)]
    bottom_table = [(0.195, 0.818), (0.215, 0.805), (0.26, 0.782), (0.33, 0.762), (0.43, 0.754), (0.53, 0.75), (0.62, 0.752)]
    xs = [0.195, 0.2, 0.208, 0.22] + [0.24 + 0.38 * k / 12 for k in range(13)]
    rings = []
    for x in xs:
        t = interp(top_table, x)
        hw = interp(half_table, x)
        b = interp(bottom_table, x)
        up = min(0.025, (t - b) * 0.5)
        rings.append(ring(v(x, 0, t - up), LEFT, UP, ellipse(hw, up, max(0.01, t - up - b), n=3.2, count=24)))
    rig.add(loft(rings, SEAT, along=1))
    for side in (-1, 1):
        points = [v(x, side * (interp(half_table, x) * 0.97 + 0.001), interp(top_table, x) - 0.016) for x in xs[3:-2]]
        rig.add(sweep(points, 0.0022, STITCH, segments=5, per=2))
    pan = [(0.215, 0.802), (0.26, 0.778), (0.33, 0.758), (0.43, 0.75), (0.53, 0.746), (0.6, 0.748), (0.6, 0.74), (0.53, 0.738), (0.43, 0.742), (0.33, 0.75), (0.26, 0.77), (0.22, 0.792)]
    rig.add(extrude_outline(pan, -0.085, 0.085, GLOSS_BLACK, round=0.003, count=32, smooth=True))
    rig.add(extrude_outline([(0.3, 0.76), (0.36, 0.752), (0.37, 0.69), (0.33, 0.68)], -0.012, 0.012, "frame_black", round=0.004))
    rig.add(sweep([v(0.33, -0.11, 0.68), v(0.33, 0.11, 0.68)], 0.01, "frame_black", per=1))


def build_frame(rig, steer):
    head_top = steer.at_height(0.965)
    head_low = steer.at_height(0.785)
    rig.add(sweep([head_low - steer.direction * 0.015, head_top + steer.direction * 0.015], 0.032, "frame_black", per=1, segments=16))
    spine = [head_top + v(-0.02, 0, -0.03), v(0.98, 0, 0.8), v(0.75, 0, 0.73), v(0.58, 0, 0.705)]
    rig.add(sweep(spine, 0.026, "frame_black", per=4))
    for side in (-1, 1):
        rail = [v(0.6, side * 0.075, 0.71), v(0.45, side * 0.1, 0.69), v(0.3, side * 0.11, 0.675), v(0.2, side * 0.112, 0.67), v(0.12, side * 0.09, 0.68), v(-0.05, side * 0.07, 0.715)]
        rig.add(sweep(rail, 0.014, "frame_black", per=3, segments=10))
        post = [v(0.6, side * 0.08, 0.71), v(0.58, side * 0.095, 0.56), v(0.565, side * 0.1, 0.42), v(0.56, side * 0.1, 0.3), v(0.59, side * 0.1, 0.205)]
        rig.add(sweep(post, 0.017, "frame_black", per=3, segments=10))
        diagonal = [v(0.2, side * 0.115, 0.672), v(0.33, side * 0.118, 0.56), v(0.45, side * 0.114, 0.458), v(0.545, side * 0.105, 0.37)]
        rig.add(sweep(diagonal, 0.02, "frame_black", per=2, segments=12))
        cradle = [head_low + v(0.01, side * 0.03, -0.02), v(1.1, side * 0.06, 0.64), v(1.03, side * 0.08, 0.45), v(1.005, side * 0.085, 0.28), v(0.96, side * 0.09, 0.2), v(0.8, side * 0.095, 0.185), v(0.62, side * 0.1, 0.19), v(0.59, side * 0.1, 0.205)]
        rig.add(sweep(cradle, 0.017, "frame_black", per=3, segments=10))
        gusset = [(0.53, 0.3), (0.6, 0.3), (0.61, 0.43), (0.54, 0.44)]
        rig.add(side_plate(gusset, 0.104, side, 0.008, "frame_black", round=0.003))
        rig.add(rod(v(0.585, side * 0.112, 0.355), v(0.585, side * 0.122, 0.355), 0.02, ALLOY, segments=12))
    gusset_points = [head_low + v(0.0, 0, -0.01), head_top + v(-0.01, 0, -0.03), v(0.99, 0, 0.79), v(1.04, 0, 0.7)]
    rig.add(plate([(p.x, p.z) for p in gusset_points], "frame_black", origin=(0, -0.012, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.024, round=0.004))
    rig.add(rod(v(1.0, -0.07, 0.68), v(1.0, 0.07, 0.68), 0.018, ENGINE, segments=12))
    rig.add(sweep([v(0.59, -0.1, 0.205), v(0.59, 0.1, 0.205)], 0.015, "frame_black", per=1))
    rig.add(sweep([v(0.58, -0.095, 0.56), v(0.58, 0.095, 0.56)], 0.013, "frame_black", per=1))
    rig.add(sweep([v(0.2, -0.112, 0.67), v(0.2, 0.112, 0.67)], 0.012, "frame_black", per=1))
    rig.add(sweep([v(-0.05, -0.07, 0.715), v(-0.05, 0.07, 0.715)], 0.011, "frame_black", per=1))


def build_side_panels(rig):
    shape = [(0.265, 0.664), (0.42, 0.67), (0.582, 0.674), (0.59, 0.56), (0.582, 0.43), (0.565, 0.395), (0.54, 0.4), (0.41, 0.525), (0.29, 0.637)]
    for side in (-1, 1):
        y0 = side * 0.095
        y1 = side * 0.133
        rig.add(extrude_outline(shape, min(y0, y1), max(y0, y1), PANEL, round=0.012, count=44, smooth=True))
        rig.add(panel_graphics(side, side * 0.1345))
    rig.add(extrude_outline([(0.31, 0.655), (0.57, 0.665), (0.565, 0.42), (0.53, 0.42)], -0.095, 0.095, ENGINE, round=0.01))


def digit_strokes(char):
    if char == "6":
        return [[(0.95, 0.98), (0.45, 0.92), (0.08, 0.55), (0.05, 0.2), (0.4, 0.0), (0.85, 0.1), (0.95, 0.4), (0.6, 0.58), (0.12, 0.45)]]
    if char == "5":
        return [[(1.0, 1.0), (0.22, 1.0), (0.1, 0.58), (0.6, 0.62), (0.95, 0.38), (0.78, 0.05), (0.3, 0.0), (0.02, 0.15)]]
    loop = []
    for k in range(13):
        a = 2 * math.pi * k / 12
        loop.append((0.5 + 0.45 * math.cos(a), 0.5 + 0.5 * math.sin(a)))
    return [loop]


def panel_graphics(side, y):
    bm = None
    forward = -side
    height = 0.045
    width = 0.032
    slant = 0.01
    start = 0.425 if side < 0 else 0.537
    for index, char in enumerate("650"):
        left = start + forward * index * 0.04
        for stroke in digit_strokes(char):
            points = []
            for u, w in stroke:
                x = left + forward * (u * width + w * slant)
                z = 0.56 + w * height
                points.append(v(x, y, z))
            part = sweep(points, 0.005, GRAPHIC, segments=4, per=2)
            if bm is None:
                bm = part
            else:
                merge(bm, part)
    lettering(bm, "SHOTGUN", 0.46 if side < 0 else 0.55, 0.535, 0.0125, y, GRAPHIC, radius=0.0015, direction=forward, slant=0.25)
    lettering(bm, "TWIN", 0.38 if side < 0 else 0.42, 0.612, 0.0095, y, GRAPHIC, radius=0.0012, direction=forward, slant=0.25)
    return bm


def pillow(points, inner, depth, side, material, count=36):
    shape = outline([Vector(p) for p in points], count, True)
    centre = sum(shape, Vector((0, 0))) / len(shape)
    rings = []
    for t, scale in ((0.0, 1.0), (0.35, 0.985), (0.62, 0.94), (0.82, 0.84), (0.94, 0.66), (1.0, 0.3)):
        y = side * (inner + depth * t)
        rings.append([v(centre.x + (p.x - centre.x) * scale, y, centre.y + (p.y - centre.y) * scale) for p in shape])
    if side < 0:
        rings = [list(reversed(r)) for r in rings]
    return loft(rings, material)


def oval(cx, cz, rx, rz, count=14):
    return [(cx + rx * math.cos(2 * math.pi * k / count), cz + rz * math.sin(2 * math.pi * k / count)) for k in range(count)]


GLYPHS = {
    "R": [[(0, 0), (0, 1), (0.48, 1), (0.64, 0.86), (0.64, 0.66), (0.48, 0.53), (0, 0.53)], [(0.3, 0.53), (0.68, 0)]],
    "O": [[(0.34 + 0.34 * math.cos(2 * math.pi * k / 10), 0.5 + 0.5 * math.sin(2 * math.pi * k / 10)) for k in range(11)]],
    "Y": [[(0, 1), (0.34, 0.5), (0.68, 1)], [(0.34, 0.5), (0.34, 0)]],
    "A": [[(0, 0), (0.34, 1), (0.68, 0)], [(0.14, 0.38), (0.54, 0.38)]],
    "L": [[(0, 1), (0, 0), (0.58, 0)]],
    "E": [[(0.6, 1), (0, 1), (0, 0), (0.6, 0)], [(0, 0.5), (0.48, 0.5)]],
    "N": [[(0, 0), (0, 1), (0.64, 0), (0.64, 1)]],
    "F": [[(0.6, 1), (0, 1), (0, 0)], [(0, 0.5), (0.48, 0.5)]],
    "I": [[(0.1, 1), (0.1, 0)]],
    "D": [[(0, 0), (0, 1), (0.32, 1), (0.58, 0.82), (0.66, 0.5), (0.58, 0.18), (0.32, 0), (0, 0)]],
    "S": [[(0.62, 0.88), (0.45, 1), (0.15, 1), (0.0, 0.84), (0.06, 0.6), (0.58, 0.42), (0.66, 0.18), (0.5, 0), (0.15, 0), (0.0, 0.12)]],
    "H": [[(0, 0), (0, 1)], [(0.62, 0), (0.62, 1)], [(0, 0.5), (0.62, 0.5)]],
    "T": [[(0, 1), (0.64, 1)], [(0.32, 1), (0.32, 0)]],
    "G": [[(0.64, 0.84), (0.45, 1), (0.2, 1), (0, 0.75), (0, 0.25), (0.2, 0), (0.45, 0), (0.64, 0.2), (0.64, 0.45), (0.36, 0.45)]],
    "U": [[(0, 1), (0, 0.25), (0.15, 0), (0.5, 0), (0.64, 0.25), (0.64, 1)]],
    "W": [[(0, 1), (0.2, 0), (0.42, 0.7), (0.64, 0), (0.84, 1)]],
}

WIDTHS = {"I": 0.35, "O": 0.82, "N": 0.8, "R": 0.8, "Y": 0.8, "A": 0.8, "D": 0.8, "W": 0.98, "G": 0.8, "U": 0.8}


def lettering(bm, word, x0, z0, height, y, material, radius=0.0019, direction=1, slant=0.0):
    x = x0
    for char in word:
        for stroke in GLYPHS[char]:
            points = [v(x + direction * (u + w * slant) * height, y, z0 + w * height) for u, w in stroke]
            merge(bm, sweep(points, radius, material, segments=4, per=1))
        x += direction * (WIDTHS.get(char, 0.72) * height + height * 0.16)


def oval_band(cx, cz, rx, rz, y, width, depth, material, count=40):
    rings = []
    for k in range(count):
        a = 2 * math.pi * k / count
        p = Vector((cx + rx * math.cos(a), y, cz + rz * math.sin(a)))
        n = Vector((math.cos(a) / rx, 0, math.sin(a) / rz)).normalized()
        rings.append(ring(p, n, LEFT, rounded_rect(width, depth, min(width, depth) * 0.45, 6)))
    return loft(rings, material, caps=False, loop=True)


def build_engine(rig):
    case = [(0.54, 0.47), (0.62, 0.492), (0.75, 0.5), (0.93, 0.5), (0.985, 0.455), (0.995, 0.32), (0.97, 0.245), (0.9, 0.205), (0.64, 0.205), (0.57, 0.24), (0.54, 0.32)]
    rig.add(extrude_outline(case, -0.14, 0.14, ENGINE, round=0.02, count=40, smooth=True))
    clutch = oval(0.76, 0.335, 0.195, 0.128, 18)
    rig.add(pillow(clutch, 0.135, 0.07, -1, GLOSS_BLACK, count=40))
    rig.add(oval_band(0.76, 0.335, 0.195 * 0.88, 0.128 * 0.88, -0.19, 0.011, 0.006, "polished", count=36))
    bm = pillow(oval(0.68, 0.36, 0.085, 0.06, 12), 0.2, 0.006, -1, GLOSS_BLACK, count=24)
    lettering(bm, "ROYAL", 0.638, 0.364, 0.022, -0.2075, LETTERS)
    lettering(bm, "ENFIELD", 0.626, 0.332, 0.022, -0.2075, LETTERS)
    rig.add(bm)
    for a in (0.35, 2.4, 4.0, 5.5):
        p = v(0.76 + 0.182 * math.cos(a), -0.182, 0.335 + 0.116 * math.sin(a))
        rig.add(disc(p, (0, -1, 0), 0.005, 0.004, ENGINE, segments=6))
    rig.add(cover(v(0.9, -0.138, 0.43), 0.035, 0.012, GLOSS_BLACK, axis=(0, -1, 0), dome=0.6))
    left = oval(0.72, 0.345, 0.12, 0.115, 16)
    rig.add(pillow(left, 0.135, 0.07, 1, GLOSS_BLACK, count=32))
    rig.add(oval_band(0.72, 0.345, 0.12 * 0.9, 0.115 * 0.9, 0.188, 0.008, 0.005, "polished", count=28))
    rig.add(disc(v(0.72, 0.2025, 0.345), (0, 1, 0), 0.052, 0.004, ALLOY, segments=24, inner=0.046))
    sprocket_cover = [(0.54, 0.44), (0.62, 0.45), (0.65, 0.36), (0.61, 0.27), (0.54, 0.28)]
    rig.add(extrude_outline(sprocket_cover, 0.12, 0.165, ENGINE, round=0.012, count=24, smooth=True))
    tilt = math.radians(8)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    base = v(0.815, 0, 0.49)
    for y in (-0.066, 0.066):
        rig.add(finned(base + v(0, y, 0), axis, 0.1, (0.08, 0.058), (0.124, 0.104), 6, FIN, FIN_EDGE, shape="square", corner=0.42, pitch_ratio=0.17, count=16))
    head = base + axis * 0.1
    rig.add(finned(head, axis, 0.054, (0.085, 0.13), (0.124, 0.172), 3, FIN, FIN_EDGE, shape="square", corner=0.3, pitch_ratio=0.17, taper=0.98, count=16))
    rocker = head + axis * 0.054
    across = v(math.cos(tilt), 0, -math.sin(tilt))
    rig.add(loft([ring(rocker + axis * h, across, LEFT, rounded_rect(2 * hx, 2 * hy, r, 24)) for h, hx, hy, r in ((0.0, 0.108, 0.158, 0.03), (0.006, 0.113, 0.162, 0.034), (0.036, 0.113, 0.162, 0.036), (0.052, 0.103, 0.152, 0.036), (0.06, 0.084, 0.132, 0.03))], GLOSS_BLACK, along=1))
    for side in (-1, 1):
        for dx in (-0.06, 0.0, 0.06):
            rig.add(disc(rocker + axis * 0.06 + across * dx + v(0, side * 0.1, 0), axis, 0.007, 0.004, ALLOY, segments=6))
    for side in (-1, 1):
        rig.add(rod(head + axis * 0.03 + v(-0.13, side * 0.055, 0), head + axis * 0.03 + v(-0.16, side * 0.06, 0.005), 0.016, "rubber", segments=10))
        box = [(0.6, 0.57), (0.705, 0.575), (0.712, 0.71), (0.608, 0.716)]
        rig.add(side_plate(box, 0.04, side, 0.105, GLOSS_BLACK, round=0.014))
        for k in range(5):
            z = 0.592 + 0.024 * k
            rig.add(side_plate([(0.622, z), (0.69, z), (0.69, z + 0.008), (0.622, z + 0.008)], 0.145, side, 0.004, ENGINE))
        rig.add(rod(v(0.64, side * 0.03, 0.712), v(0.64, side * 0.03, 0.73), 0.016, GLOSS_BLACK, segments=10))
        rig.add(sweep([v(0.65, side * 0.06, 0.6), v(0.6, side * 0.08, 0.55), v(0.58, side * 0.09, 0.47)], 0.006, "rubber", segments=6, per=2))
    rig.add(extrude_outline([(1.062, 0.45), (1.1, 0.455), (1.122, 0.62), (1.082, 0.625)], -0.054, 0.054, GLOSS_BLACK, round=0.005))
    for k in range(9):
        y = -0.044 + 0.011 * k
        rig.add(rod(v(1.104, y, 0.468), v(1.123, y, 0.607), 0.0032, ENGINE, segments=4))
    for side in (-1, 1):
        rig.add(sweep([v(1.098, side * 0.04, 0.622), v(1.06, side * 0.085, 0.665), v(0.99, side * 0.135, 0.63), v(0.955, side * 0.15, 0.52)], 0.0065, ENGINE, segments=6))
    rig.add(extrude_outline([(0.64, 0.21), (0.9, 0.21), (0.89, 0.19), (0.66, 0.19)], -0.1, 0.1, ENGINE, round=0.005))
    return head


def build_exhaust(rig):
    for side in (-1, 1):
        y = side * 0.065
        header = [
            v(0.935, y, 0.6),
            v(0.985, side * 0.075, 0.585),
            v(1.03, side * 0.095, 0.535),
            v(1.05, side * 0.105, 0.43),
            v(1.045, side * 0.11, 0.3),
            v(1.02, side * 0.1, 0.215),
            v(0.96, side * 0.09, 0.18),
            v(0.9, side * 0.085, 0.172),
        ]
        rig.add(sweep(header, 0.021, EXHAUST, segments=10, per=2))
        link = [
            v(0.64, side * 0.1, 0.17),
            v(0.55, side * 0.13, 0.185),
            v(0.45, side * 0.152, 0.22),
            v(0.33, side * 0.16, 0.27),
            v(0.27, side * 0.165, 0.298),
        ]
        rig.add(sweep(link, 0.021, EXHAUST, segments=10, per=2))
        start = v(0.28, side * 0.166, 0.296)
        end = v(-0.32, side * 0.178, 0.372)
        length = (end - start).length
        rig.add(muffler(start, end, [(0.0, 0.022), (0.03, 0.023), (0.08, 0.034), (0.15, 0.048), (0.19, 0.05), (0.97, 0.05), (1.0, 0.045)], EXHAUST, end_cap=EXHAUST_END, segments=20, per=1))
        direction = (end - start).normalized()
        rig.add(slash_sleeve(start + direction * (length - 0.125), start + direction * (length + 0.004), 0.0555, 0.03, EXHAUST))
        rig.add(disc(end + direction * 0.006, direction, 0.026, 0.004, "engine_black", segments=16))
        rig.add(sweep([v(0.06, side * 0.11, 0.42), v(0.05, side * 0.15, 0.4), v(0.04, side * 0.168, 0.385)], 0.008, "frame_black", per=2))
    box = [(0.61, 0.145), (0.92, 0.14), (0.935, 0.165), (0.92, 0.2), (0.62, 0.205), (0.6, 0.175)]
    rig.add(extrude_outline(box, -0.115, 0.115, EXHAUST, round=0.018, count=28, smooth=True))
    for x in (0.68, 0.86):
        rig.add(disc(v(x, -0.117, 0.172), (0, -1, 0), 0.007, 0.004, ALLOY, segments=8))


def build_fork(rig, steer):
    top_z = 0.985
    low_z = 0.83
    d = steer.direction
    for side in (-1, 1):
        y = side * 0.1
        top = steer.leg(top_z + 0.012) + v(0, y, 0)
        axle = rig.front_axle + v(0, y, 0)
        rig.add(fork_leg(top, axle, stanchion=0.0215, slider=0.029, slider_len=0.205, usd=True, upper=FORK, lower="chrome", cap=FORK, lug=0.032))
        reflector = steer.leg(0.56) + v(0.0, y, 0)
        rig.add(plate([(-0.008, -0.022), (0.008, -0.022), (0.008, 0.022), (-0.008, 0.022)], REFLECTOR, origin=reflector + v(0, side * 0.03, 0), u=v(-d.z, 0, d.x) * -1, w=d, depth=0.004))
    for z, t in ((top_z, 0.026), (low_z, 0.03)):
        centre = steer.leg(z).lerp(steer.at_height(z), 0.5)
        rig.add(triple_clamp(centre, d, 0.1, FORK, thickness=t, radius=0.032, stem=0.03))
    rig.add(caliper(rig.front_axle, 0.16, -0.078, angle=145, span=0.09, height=0.05, width=0.052, material="caliper_black"))
    return steer.leg(top_z).lerp(steer.at_height(top_z), 0.5)


def fender_grid(centre, radius, a0, a1, half, drop, steps, columns=9, flare=0.0):
    grid = []
    for k in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * k / steps)
        row = []
        for j in range(columns):
            s = (j - (columns - 1) / 2) / ((columns - 1) / 2)
            r = radius - drop * abs(s) ** 3.2
            y = s * half * (1 + flare * abs(s) ** 3)
            row.append(v(centre.x + math.cos(a) * r, y, centre.z + math.sin(a) * r))
        grid.append(row)
    return grid


def build_fenders(rig):
    fa = rig.front_axle
    rig.add(shell(fender_grid(fa, 0.355, 36, 150, 0.068, 0.04, 20), 0.0035, "body"))
    for a in (70, 132):
        p = fa + v(math.cos(math.radians(a)) * 0.34, 0, math.sin(math.radians(a)) * 0.34)
        for side in (-1, 1):
            rig.add(sweep([v(p.x, side * 0.062, p.z), fa + v(math.cos(math.radians(a)) * 0.2, side * 0.086, math.sin(math.radians(a)) * 0.2), fa + v(0.0, side * 0.1, 0.06)], 0.0055, "frame_black", segments=6, per=2))
    ra = rig.rear_axle
    rig.add(shell(fender_grid(ra, 0.458, 42, 136, 0.122, 0.125, 22, columns=11, flare=0.05), 0.004, "body"))
    for side in (-1, 1):
        rig.add(sweep([v(0.15, side * 0.08, 0.66), v(0.02, side * 0.08, 0.7), v(-0.12, side * 0.078, 0.7), v(-0.24, side * 0.076, 0.665)], 0.009, "frame_black", per=3, segments=8))
        rig.add(side_plate([(0.14, 0.7), (0.24, 0.704), (0.335, 0.7), (0.3, 0.655), (0.235, 0.6), (0.19, 0.6), (0.15, 0.64)], 0.12, side, 0.01, "frame_black", round=0.004))
        rig.add(disc(v(0.19, side * 0.131, 0.668), (0, side, 0), 0.012, 0.006, FORK, segments=10))
        rig.add(disc(v(0.255, side * 0.131, 0.665), (0, side, 0), 0.018, 0.003, FORK, segments=12, inner=0.011))


def build_tail(rig):
    base = v(-0.2, 0, 0.775)
    facing = v(-1, 0, 0.04).normalized()
    rig.add(sweep([v(-0.13, 0, 0.74), v(-0.15, 0, 0.765), v(-0.17, 0, 0.772)], 0.011, "frame_black", per=1))
    rig.add(revolve([(0.0, -0.05), (0.016, -0.05), (0.03, -0.036), (0.039, -0.012), (0.042, 0.02), (0.042, 0.038)], GLOSS_BLACK, origin=base, axis=facing, segments=20, per=2))
    rig.add(revolve([(0.034, 0.036), (0.046, 0.036), (0.048, 0.046), (0.044, 0.054), (0.036, 0.052)], "chrome", origin=base, axis=facing, segments=20))
    rig.taillight(revolve([(0.0, 0.07), (0.018, 0.068), (0.03, 0.061), (0.036, 0.051), (0.037, 0.044), (0.0, 0.044)], "lens_tail", origin=base, axis=facing, segments=20, per=1))
    rig.add(sweep([v(-0.26, 0, 0.705), v(-0.33, 0, 0.665), v(-0.36, 0, 0.625)], 0.011, "frame_black", per=2))
    rig.add(side_plate([(-0.27, 0.7), (-0.3, 0.698), (-0.378, 0.626), (-0.352, 0.612)], -0.012, 1, 0.024, "frame_black", round=0.004))
    rig.add(sweep([v(-0.36, -0.13, 0.628), v(-0.365, 0.0, 0.626), v(-0.36, 0.13, 0.628)], 0.0075, "frame_black", per=1))
    for side in (-1, 1):
        rig.add(indicator(v(-0.36, side * 0.13, 0.628), v(-0.375, side * 0.155, 0.628), radius=0.018, stalk="frame_black"))
    tilt = Vector((-0.2, 0, -1)).normalized()
    origin = v(-0.368, 0, 0.612)
    rig.add(plate([(-0.095, -0.012), (0.095, -0.012), (0.095, 0.106), (-0.095, 0.106)], "frame_black", origin=origin, u=(0, 1, 0), w=tilt, depth=0.008, round=0.003))
    rig.add(plate([(-0.084, 0.012), (0.084, 0.012), (0.084, 0.1), (-0.084, 0.1)], "plate", origin=origin + Vector((-1, 0, 0.2)).normalized() * 0.0082, u=(0, 1, 0), w=tilt, depth=0.002))
    rig.add(disc(origin + Vector((-1, 0, 0.2)).normalized() * 0.009 + tilt * 0.0, Vector((-1, 0, 0.2)), 0.009, 0.002, BADGE, segments=12))
    rig.add(disc(v(-0.392, 0, 0.49), (-1, 0, 0), 0.02, 0.006, RED_REFLECTOR, segments=14))
    rig.add(rod(v(-0.386, 0, 0.508), v(-0.388, 0, 0.495), 0.006, "frame_black", segments=6))


def rounded_box(centre, sx, sy, sz, material):
    rings = []
    for h in (-sz / 2, -sz / 2 + 0.006, sz / 2 - 0.006, sz / 2):
        shrink = 0.006 if abs(abs(h) - sz / 2) < 1e-9 else 0.0
        rings.append(ring(centre + v(0, 0, h), LEFT, v(1, 0, 0), rounded_rect(sy - shrink, sx - shrink, 0.008, 16)))
    return loft(rings, material)


def cowl_grid(centre, steps=6, arcs=13):
    grid = []
    for k in range(steps + 1):
        t = k / steps
        row = []
        for j in range(arcs):
            a = math.radians(28 + 124 * j / (arcs - 1))
            lip = math.sin(a) ** 2
            dx = 0.012 + 0.02 * lip * (1 - t) - 0.14 * t
            r = 0.116 - 0.05 * t * t
            dz = 0.012 * t
            row.append(centre + v(dx, -math.cos(a) * r, math.sin(a) * r * 0.97 + dz))
        grid.append(row)
    return grid


def build_lamps(rig, steer):
    centre = v(1.322, 0, 0.88)
    facing = Vector((1, 0, -0.02)).normalized()
    rig.add(revolve([(0.0, -0.15), (0.05, -0.145), (0.084, -0.12), (0.102, -0.08), (0.108, -0.035), (0.108, -0.012)], GLOSS_BLACK, origin=centre, axis=facing, segments=28, per=2))
    rig.add(revolve([(0.094, 0.006), (0.108, -0.016), (0.113, -0.012), (0.114, 0.006), (0.11, 0.014), (0.1, 0.016), (0.093, 0.012)], GLOSS_BLACK, origin=centre, axis=facing, segments=32, per=1))
    rig.add(shell(cowl_grid(centre), 0.004, GLOSS_BLACK))
    rig.add(revolve([(0.0, -0.004), (0.06, -0.004), (0.095, 0.0), (0.095, 0.004)], LAMP_DARK, origin=centre, axis=facing, segments=28))
    rig.headlight(revolve([(0.073, 0.004), (0.074, 0.008), (0.079, 0.008), (0.08, 0.004)], "lens_head", origin=centre, axis=facing, segments=32))
    rig.add(revolve([(0.0, -0.012), (0.026, -0.008), (0.04, 0.002), (0.046, 0.008), (0.05, 0.008)], MACHINED, origin=centre + facing * 0.004, axis=facing, segments=24, per=1))
    rig.headlight(revolve([(0.0, 0.02), (0.012, 0.018), (0.02, 0.01), (0.022, 0.0), (0.0, 0.0)], "lens_head", origin=centre + facing * 0.002, axis=facing, segments=20, per=1))
    for side in (-1, 1):
        ear = steer.leg(0.9) + v(0.0, side * 0.1, 0.0)
        rig.add(sweep([ear + v(0.0, side * 0.03, 0), centre + v(-0.08, side * 0.11, -0.005), centre + v(-0.06, side * 0.1, 0.0)], 0.008, "frame_black", per=2, segments=8))
        root = steer.leg(0.875) + v(0.0, side * 0.128, 0.0)
        rig.add(indicator(root, centre + v(-0.045, side * 0.178, -0.005), radius=0.024, stalk="frame_black"))


def build_cockpit(rig, steer, clamp):
    d = steer.direction
    mount = clamp + d * 0.055
    for side in (-1, 1):
        rig.add(rod(clamp + v(-0.005, side * 0.035, 0.0), clamp + v(-0.005, side * 0.035, 0.0) + d * 0.06, 0.013, FORK, segments=10))
    bar = []
    for side in (-1, 1):
        bar.append([
            mount + v(0.0, side * 0.035, 0.0),
            mount + v(-0.01, side * 0.11, 0.012),
            mount + v(-0.05, side * 0.19, 0.045),
            mount + v(-0.1, side * 0.25, 0.062),
            mount + v(-0.125, side * 0.31, 0.066),
            mount + v(-0.132, side * 0.4, 0.066),
        ])
    path = list(reversed(bar[0])) + bar[1][1:]
    rig.add(sweep(path, 0.011, FORK, segments=10, per=3))
    rig.add(rounded_box(mount + v(0.0, 0, 0.012), 0.05, 0.09, 0.03, FORK))
    grips = []
    for side in (-1, 1):
        inner = mount + v(-0.128, side * 0.3, 0.066)
        outer = mount + v(-0.133, side * 0.418, 0.066)
        rig.add(grip(inner, outer, radius=0.017, material="rubber", end=FORK))
        grips.append(inner.lerp(outer, 0.45))
        cube = mount + v(-0.122, side * 0.275, 0.066)
        rig.add(rounded_box(cube, 0.045, 0.04, 0.05, FORK))
        rig.add(lever(cube + v(0.025, side * 0.01, 0.0), cube + v(0.06, side * 0.18, -0.012), material=ALLOY, width=0.012))
        stalk = mount + v(-0.112, side * 0.262, 0.085)
        rig.add(mirror(stalk, stalk + v(-0.012, side * 0.022, 0.235), radius=0.042, material=FORK, stalk=FORK, glass="mirror", facing=(-1, 0, 0.1)))
    reservoir = mount + v(-0.1, -0.215, 0.105)
    rig.add(rounded_box(reservoir, 0.035, 0.045, 0.03, FORK))
    rig.add(sweep([rig.front_axle + v(-0.1, -0.09, 0.08), rig.front_axle + v(-0.08, -0.13, 0.32), steer.leg(0.82) + v(0.03, -0.14, 0.02), steer.leg(0.96) + v(0.02, -0.16, 0.06), reservoir + v(0.02, 0.0, -0.02)], 0.0045, "rubber", segments=5))
    rig.add(sweep([mount + v(-0.1, 0.27, 0.02), mount + v(0.05, 0.22, -0.06), v(1.12, 0.12, 0.78), v(1.0, 0.1, 0.62), v(0.92, 0.13, 0.44)], 0.004, "rubber", segments=5))
    face = Vector((-0.45, 0, 0.9)).normalized()
    pod = clamp + v(0.035, -0.07, 0.095)
    rig.add(revolve([(0.0, -0.035), (0.03, -0.034), (0.044, -0.02), (0.047, 0.0), (0.0, 0.0)], FORK, origin=pod, axis=face, segments=22, per=1))
    rig.add(revolve([(0.04, 0.0), (0.049, 0.0), (0.049, 0.006), (0.042, 0.009)], ALLOY, origin=pod, axis=face, segments=22))
    rig.add(disc(pod + face * 0.003, face, 0.04, 0.003, "gauge", segments=22))
    tripper = clamp + v(0.03, 0.06, 0.085)
    rig.add(revolve([(0.0, -0.025), (0.022, -0.024), (0.03, -0.01), (0.031, 0.0), (0.0, 0.0)], FORK, origin=tripper, axis=face, segments=18, per=1))
    rig.add(disc(tripper + face * 0.002, face, 0.025, 0.003, "gauge", segments=18))
    rig.add(sweep([pod - face * 0.03, clamp + v(0.0, -0.03, 0.06), clamp + v(0.0, 0.0, 0.04)], 0.007, FORK, per=1, segments=8))
    rig.add(sweep([tripper - face * 0.02, clamp + v(0.0, 0.03, 0.055), clamp + v(0.0, 0.0, 0.04)], 0.006, FORK, per=1, segments=8))
    return grips


def build_rear(rig):
    pivot = v(0.585, 0, 0.355)
    ra = rig.rear_axle
    for side in (-1, 1):
        y = side * 0.105
        rig.add(loft_path([v(pivot.x, y, pivot.z), v(0.35, y, 0.35), v(ra.x + 0.04, y, ra.z + 0.003), v(ra.x - 0.035, y, ra.z)], [rounded_rect(0.028, 0.055, 0.012, 16), rounded_rect(0.028, 0.06, 0.012, 16), rounded_rect(0.026, 0.045, 0.012, 16), rounded_rect(0.026, 0.04, 0.012, 16)], "frame_black", per=3, up=UP))
        rig.add(rod(ra + v(-0.03, y, 0), ra + v(0.0, y + side * 0.014, 0), 0.012, ALLOY, segments=8))
    rig.add(rod(v(pivot.x, -0.125, pivot.z), v(pivot.x, 0.125, pivot.z), 0.014, ALLOY, segments=10))
    rig.add(sweep([v(0.42, -0.105, 0.352), v(0.42, 0.105, 0.352)], 0.017, "frame_black", per=1))
    for side in (-1, 1):
        lower = v(0.05, side * 0.122, 0.385)
        upper = v(0.19, side * 0.122, 0.668)
        rig.add(shock(lower, upper, body_r=0.019, spring_r=0.03, wire_r=0.006, coils=8, spring=(0.12, 0.66), body=FORK, spring_material="chrome", rod_material="chrome", eye=FORK))
    rig.add(chain_band(ra + v(0, 0.1, 0), 0.098, v(0.605, 0.1, 0.33), 0.042, 0.1))
    rig.add(loft_path([v(0.5, 0.118, 0.39), v(0.3, 0.122, 0.405), v(0.1, 0.122, 0.4)], rounded_rect(0.01, 0.045, 0.004, 12), "frame_black", per=3, up=UP))
    rig.add(caliper(ra, 0.15, -0.08, angle=112, span=0.07, height=0.042, width=0.045, material="caliper_black"))


def chain_band(rear, rear_radius, front, front_radius, y):
    loop = resample(chain_path(rear, rear_radius, front, front_radius), 48, loop=True, smooth=False)
    rings = []
    count = len(loop)
    for i, p in enumerate(loop):
        q = loop[(i + 1) % count]
        o = loop[i - 1]
        t = (q - o).normalized()
        n = Vector((-t.y, t.x))
        rings.append(ring(Vector((p.x, y, p.y)), LEFT, Vector((n.x, 0, n.y)), rounded_rect(0.019, 0.011, 0.003, 8)))
    return loft(rings, "chain", caps=False, loop=True)


def build_controls(rig):
    pegs = []
    for side in (-1, 1):
        peg = v(0.53, side * 0.2, 0.315)
        rig.add(sweep([peg - v(0, side * 0.07, 0), peg + v(0, side * 0.05, 0)], 0.016, "rubber", per=1, segments=10))
        rig.add(rod(peg - v(0, side * 0.075, 0), peg - v(0, side * 0.065, 0), 0.02, ALLOY, segments=10))
        hanger = [(0.47, 0.29), (0.56, 0.295), (0.6, 0.345), (0.58, 0.39), (0.5, 0.34)]
        rig.add(side_plate(hanger, 0.122, side, 0.012, ALLOY, round=0.003))
        pegs.append(peg + v(0, side * 0.01, 0.0))
    rig.add(sweep([v(0.52, -0.14, 0.31), v(0.6, -0.17, 0.275), v(0.69, -0.212, 0.24), v(0.76, -0.215, 0.232)], 0.0075, ALLOY, per=2, segments=8))
    rig.add(rod(v(0.765, -0.205, 0.232), v(0.765, -0.245, 0.232), 0.012, "rubber", segments=8))
    rig.add(sweep([v(0.53, 0.14, 0.33), v(0.62, 0.18, 0.27), v(0.72, 0.214, 0.232), v(0.77, 0.216, 0.228)], 0.007, ALLOY, per=2, segments=8))
    rig.add(rod(v(0.775, 0.205, 0.228), v(0.775, 0.245, 0.228), 0.011, "rubber", segments=8))
    rig.add(sweep([v(0.6, 0.13, 0.22), v(0.6, 0.17, 0.18), v(0.56, 0.18, 0.1)], 0.009, "frame_black", per=2, segments=8))
    return pegs


def v_spokes(reach, hub_radius, count, root, tip, thickness):
    bm = None
    for n in range(count):
        base = 2 * math.pi * (n + 0.25) / count
        for sign in (-1, 1):
            a0 = base + sign * math.pi / (2 * count)
            a1 = base + sign * 0.045
            points = []
            for k in range(5):
                t = k / 4
                angle = a0 + (a1 - a0) * t
                radius = hub_radius * 0.85 + (reach - hub_radius * 0.85) * t
                points.append(Vector((math.cos(angle) * radius, 0.0, math.sin(angle) * radius)))
            widths = [root + (tip - root) * k / 4 for k in range(5)]
            profiles = [rounded_rect(w, thickness, min(w, thickness) * 0.45, 6) for w in widths]
            part = loft_path(points, profiles, WHEEL, per=1, up=LEFT)
            if bm is None:
                bm = part
            else:
                merge(bm, part)
    return bm


def slash_sleeve(start, end, radius, cut, material, segments=20, rows=6):
    axis = (end - start)
    length = axis.length
    axis.normalize()
    side = axis.cross(UP).normalized()
    up = side.cross(axis).normalized()
    rings = []
    for k in range(rows + 1):
        t = k / rows
        ring_points = []
        for j in range(segments):
            a = 2 * math.pi * j / segments
            offset = length * t + t * cut * math.sin(a)
            r = radius * (0.86 + 0.14 * min(1.0, t * 6))
            ring_points.append(start + axis * offset + (side * math.cos(a) + up * math.sin(a)) * r)
        rings.append(ring_points)
    return loft(rings, material, caps=True)


def cast_wheel(rim, width, aspect, hub_radius, hub_width, root, tip, thickness, crown, rotor_spec, sprocket_spec=None):
    rim_r = rim * INCH / 2
    height = width * aspect
    rim_w = width * 0.68
    bm = tyre(rim_r, width, height, segments=36, rim_width=rim_w, crown=crown)
    merge(bm, wheel_rim(rim_r, rim_w, WHEEL, segments=36, depth=0.026, lip=WHEEL))
    merge(bm, v_spokes(rim_r - 0.022, hub_radius, 9, root, tip, thickness))
    for face in (-1, 1):
        merge(bm, disc(v(0, face * (rim_w / 2 + 0.002), 0), LEFT, rim_r - 0.006, 0.0025, MACHINED, segments=36, inner=rim_r - 0.011))
    merge(bm, revolve([(0, -hub_width - 0.012), (0.02, -hub_width - 0.012), (hub_radius, -hub_width), (hub_radius, hub_width), (0.02, hub_width + 0.012), (0, hub_width + 0.012)], WHEEL, segments=24))
    merge(bm, rotor(**rotor_spec))
    if sprocket_spec:
        merge(bm, sprocket(**sprocket_spec))
    return bm, rim_r + height


def build():
    rig = Rig(
        WHEELBASE,
        front=cast_wheel(18, 0.1, 0.9, 0.05, 0.05, 0.021, 0.011, 0.015, 0.6, {"radius": 0.16, "inner": 0.112, "offset": -0.072, "holes": 24, "carrier": WHEEL, "hub_radius": 0.05, "bolts": 6, "segments": 40}),
        rear=cast_wheel(17, 0.15, 0.7, 0.055, 0.06, 0.023, 0.012, 0.017, 0.5, {"radius": 0.15, "inner": 0.1, "offset": -0.08, "holes": 20, "carrier": WHEEL, "hub_radius": 0.05, "bolts": 5, "segments": 40}, {"teeth": 46, "radius": 0.098, "offset": 0.1}),
        name="shotgun650",
    )
    offset = rig.front_radius * math.sin(math.radians(RAKE)) - TRAIL * math.cos(math.radians(RAKE))
    steer = rig.steering(RAKE, offset)
    build_frame(rig, steer)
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
    rig.rider(v(0.39, 0, 0.805), grips, pegs, outfit="cruiser", helmet="open")
    return rig
