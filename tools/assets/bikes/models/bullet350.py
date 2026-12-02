import math

import bmesh
from mathutils import Matrix, Vector

from bikekit import (
    INCH,
    LEFT,
    UP,
    Rig,
    box,
    caliper,
    catmull,
    chain_path,
    disc,
    ellipse,
    extrude_outline,
    finned,
    fork_leg,
    grip,
    headlamp,
    lamp_lens,
    lathe,
    lever,
    loft,
    merge,
    mirror,
    muffler,
    outline,
    plate,
    register_material,
    revolve,
    ring,
    resample,
    rod,
    rounded_rect,
    shell,
    shock,
    slot,
    sweep,
    v,
    wheel,
)

PAINT = "#14161a"

GOLD = register_material("bullet350_gold", "#c4ad80", roughness=0.42, metallic=0.3)
GLOSS = register_material("bullet350_gloss", "#0e0f11", roughness=0.16, metallic=0.25)
MAROON = register_material("bullet350_maroon", "#6c111a", roughness=0.32, metallic=0.3)
DIAL = register_material("bullet350_dial", "#d8d5ca", roughness=0.35, metallic=0.1)
PLATE = register_material("bullet350_plate", "#9a9d9f", roughness=0.45, metallic=0.3)
STITCH = register_material("bullet350_piping", "#80817d", roughness=0.6, metallic=0.0)
CREAM = register_material("bullet350_cream", "#e6dec6", roughness=0.3, metallic=0.2)
ORANGE = register_material("bullet350_orange", "#c98a45", roughness=0.36, metallic=0.45)
NEEDLE = register_material("bullet350_needle", "#b3161c", roughness=0.35, metallic=0.1)
FLUID = register_material("bullet350_reservoir", "#d4d0c4", roughness=0.4, metallic=0.0)

WHEELBASE = 1.39
RAKE = 25.0
OFFSET = 0.04
FORK_HALF = 0.105

TANK = [
    (1.028, 0.868, 0.792, 0.03, 0.5),
    (1.014, 0.897, 0.757, 0.085, 0.45),
    (0.99, 0.917, 0.744, 0.118, 0.42),
    (0.95, 0.933, 0.734, 0.14, 0.4),
    (0.89, 0.943, 0.727, 0.15, 0.4),
    (0.82, 0.946, 0.722, 0.157, 0.4),
    (0.75, 0.939, 0.718, 0.159, 0.4),
    (0.68, 0.918, 0.715, 0.153, 0.42),
    (0.62, 0.886, 0.714, 0.137, 0.45),
    (0.58, 0.856, 0.716, 0.112, 0.48),
    (0.556, 0.822, 0.722, 0.085, 0.5),
    (0.546, 0.792, 0.736, 0.04, 0.5),
]
TANK_N = 2.3

SEAT = [
    (0.56, 0.765, 0.735, 0.05),
    (0.54, 0.786, 0.722, 0.1),
    (0.5, 0.8, 0.712, 0.135),
    (0.43, 0.805, 0.706, 0.155),
    (0.35, 0.805, 0.704, 0.16),
    (0.27, 0.808, 0.706, 0.158),
    (0.225, 0.818, 0.712, 0.155),
    (0.19, 0.84, 0.722, 0.15),
    (0.16, 0.858, 0.73, 0.146),
    (0.12, 0.866, 0.738, 0.144),
    (0.0, 0.868, 0.746, 0.14),
    (-0.1, 0.867, 0.75, 0.136),
    (-0.155, 0.86, 0.753, 0.128),
    (-0.185, 0.84, 0.757, 0.115),
    (-0.2, 0.808, 0.762, 0.08),
]
SEAT_N = 3.2
PLEATS = (0.53, 0.245, 9)

FONT = {
    "A": (".#.", "#.#", "###", "#.#", "#.#"),
    "B": ("##.", "#.#", "##.", "#.#", "##."),
    "C": ("###", "#..", "#..", "#..", "###"),
    "D": ("##.", "#.#", "#.#", "#.#", "##."),
    "E": ("###", "#..", "##.", "#..", "###"),
    "F": ("###", "#..", "##.", "#..", "#.."),
    "I": ("###", ".#.", ".#.", ".#.", "###"),
    "L": ("#..", "#..", "#..", "#..", "###"),
    "M": ("#.#", "###", "###", "#.#", "#.#"),
    "N": ("##.", "#.#", "#.#", "#.#", "#.#"),
    "O": ("###", "#.#", "#.#", "#.#", "###"),
    "P": ("###", "#.#", "###", "#..", "#.."),
    "R": ("##.", "#.#", "##.", "#.#", "#.#"),
    "S": ("###", "#..", "###", "..#", "###"),
    "T": ("###", ".#.", ".#.", ".#.", ".#."),
    "U": ("#.#", "#.#", "#.#", "#.#", "###"),
    "Y": ("#.#", "#.#", ".#.", ".#.", ".#."),
    "Z": ("###", "..#", ".#.", "#..", "###"),
    "0": ("###", "#.#", "#.#", "#.#", "###"),
    "1": (".#.", "##.", ".#.", ".#.", "###"),
    "2": ("###", "..#", "###", "#..", "###"),
    "3": ("###", "..#", "###", "..#", "###"),
    "4": ("#.#", "#.#", "###", "..#", "..#"),
    "5": ("###", "#..", "###", "..#", "###"),
    "6": ("###", "#..", "###", "#.#", "###"),
    "8": ("###", "#.#", "###", "#.#", "###"),
}


def glyph_rects(text):
    rects = []
    cursor = 0
    for char in text:
        if char == " ":
            cursor += 3
            continue
        for row, line in enumerate(FONT[char]):
            column = 0
            while column < 3:
                if line[column] != "#":
                    column += 1
                    continue
                start = column
                while column < 3 and line[column] == "#":
                    column += 1
                rects.append((cursor + start, 4 - row, cursor + column, 5 - row))
        cursor += 4
    return rects, cursor - 1


def lettering(text, centre, u, w, height, material, place=None, bm=None):
    pixel = height / 5
    rects, columns = glyph_rects(text)
    width = columns * pixel
    bm = bm or bmesh.new()
    index = slot(material)
    centre = Vector(centre)
    u = Vector(u).normalized()
    w = Vector(w).normalized()
    for a0, b0, a1, b1 in rects:
        corners = []
        for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
            p = centre + u * (a * pixel - width / 2) + w * (b * pixel - height / 2)
            corners.append(place(p) if place else p)
        bm.faces.new([bm.verts.new(p) for p in corners]).material_index = index
    return bm


def catmull_rows(rows, steps):
    rows = [list(r) for r in rows]
    padded = [[2 * a - b for a, b in zip(rows[0], rows[1])], *rows, [2 * a - b for a, b in zip(rows[-1], rows[-2])]]
    out = []
    for i in range(len(rows) - 1):
        p0, p1, p2, p3 = padded[i : i + 4]
        for k in range(steps):
            t = k / steps
            t2 = t * t
            t3 = t2 * t
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (3 * b - a - 3 * c + d) * t3) for a, b, c, d in zip(p0, p1, p2, p3)))
    out.append(tuple(rows[-1]))
    return out


def sample(rows, x):
    if x >= rows[0][0]:
        return rows[0]
    if x <= rows[-1][0]:
        return rows[-1]
    for a, b in zip(rows, rows[1:]):
        if b[0] <= x <= a[0]:
            f = (a[0] - x) / max(a[0] - b[0], 1e-9)
            return tuple(p + (q - p) * f for p, q in zip(a, b))
    return rows[-1]


TANK_DENSE = catmull_rows(TANK, 3)
SEAT_DENSE = catmull_rows(SEAT, 6)


def section_frame(row):
    x, top, bottom, half, frac = row
    centre = bottom + frac * (top - bottom)
    return x, centre, half, top - centre, centre - bottom


def tank_y(x, z):
    _, centre, half, up, down = section_frame(sample(TANK_DENSE, x))
    h = up if z >= centre else down
    b = min(1.0, abs(z - centre) / max(h, 1e-6))
    return half * max(0.0, 1 - b**TANK_N) ** (1 / TANK_N)


def tank_z(x, y):
    _, centre, half, up, _ = section_frame(sample(TANK_DENSE, x))
    a = min(1.0, abs(y) / max(half, 1e-6))
    return centre + up * max(0.0, 1 - a**TANK_N) ** (1 / TANK_N)


def seat_y(x, z):
    _, top, bottom, half = sample(SEAT_DENSE, x)
    centre = bottom + 0.42 * (top - bottom)
    h = top - centre if z >= centre else centre - bottom
    b = min(1.0, abs(z - centre) / max(h, 1e-6))
    return half * max(0.0, 1 - b**SEAT_N) ** (1 / SEAT_N)


def flat(y):
    return lambda x, z: y


def decal(points, surface, side, material, lift=0.0016, thick=0.0018, count=24, smooth=True):
    shape = outline(points, count, smooth)
    centre = sum(shape, Vector((0.0, 0.0))) / len(shape)
    bm = bmesh.new()
    index = slot(material)

    def at(p, extra):
        return bm.verts.new(v(p.x, side * (surface(p.x, p.y) + extra), p.y))

    layers = []
    for extra in (lift + thick, -0.002):
        outer = [at(p, extra) for p in shape]
        middle = [at(centre.lerp(p, 0.5), extra) for p in shape]
        core = at(centre, extra)
        layers.append((outer, middle, core))
    n = len(shape)
    for outer, middle, core in layers:
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((outer[i], outer[j], middle[j], middle[i])).material_index = index
            bm.faces.new((middle[i], middle[j], core)).material_index = index
    top, bottom = layers[0][0], layers[1][0]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((top[i], bottom[i], bottom[j], top[j])).material_index = index
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for face in bm.faces:
        face.smooth = True
    return bm


def side_text(text, x, z, height, surface, side, lift, material):
    def place(p):
        return v(p.x, side * (surface(p.x, p.z) + lift), p.z)

    return lettering(text, v(x, 0, z), (-side, 0, 0), (0, 0, 1), height, material, place)


def stripe(points, surface, side, material, radius=0.0013, lift=0.0006, loop=True, per=3):
    dense = catmull([Vector((p[0], p[1], 0)) for p in points], per, loop)
    if loop:
        dense = dense + [dense[0]]
    path = [v(p.x, side * (surface(p.x, p.y) + lift), p.y) for p in dense]
    return sweep(path, radius, material, segments=4, per=1)


def rounded_polygon(corners, radius, steps=5):
    out = []
    n = len(corners)
    for i in range(n):
        p = Vector(corners[i])
        a = (Vector(corners[i - 1]) - p).normalized()
        b = (Vector(corners[(i + 1) % n]) - p).normalized()
        half = math.acos(max(-1.0, min(1.0, a.dot(b)))) / 2
        reach = radius / math.tan(half)
        start = p + a * reach
        end = p + b * reach
        bisector = (a + b).normalized()
        centre = p + bisector * (radius / math.sin(half))
        a0 = math.atan2(start.y - centre.y, start.x - centre.x)
        a1 = math.atan2(end.y - centre.y, end.x - centre.x)
        delta = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for k in range(steps + 1):
            t = a0 + delta * k / steps
            out.append((centre.x + radius * math.cos(t), centre.y + radius * math.sin(t)))
    return out


def inset_polygon(corners, amount):
    centre = sum((Vector(c) for c in corners), Vector((0.0, 0.0))) / len(corners)
    out = []
    n = len(corners)
    for i in range(n):
        p = Vector(corners[i])
        a = (p - Vector(corners[i - 1])).normalized()
        b = (Vector(corners[(i + 1) % n]) - p).normalized()
        na = Vector((-a.y, a.x))
        nb = Vector((-b.y, b.x))
        if na.dot(centre - p) < 0:
            na = -na
            nb = -nb
        m = (na + nb).normalized()
        out.append(tuple(p + m * (amount / max(0.3, m.dot(na)))))
    return out


def bolt(centre, normal, material, radius=0.0055):
    return disc(centre, normal, radius, 0.005, material, segments=6)


def dome(centre, radius, height, material, axis, segments=24):
    profile = [(0.0, 0.0), (radius, 0.0)]
    for s in (0.97, 0.88, 0.74, 0.55, 0.3):
        profile.append((radius * s, height * (1 - s * s) ** 0.6))
    profile.append((0.0, height))
    return revolve(profile, material, origin=centre, axis=axis, segments=segments, per=1)


def tank(rig):
    rings = []
    for row in TANK_DENSE:
        x, centre, half, up, down = section_frame(row)
        rings.append(ring(v(x, 0, centre), LEFT, UP, ellipse(half, up, down, n=TANK_N, count=24)))
    rig.add(loft(rings, "body"))
    oval = [(0.618, 0.789), (0.644, 0.815), (0.738, 0.857), (0.853, 0.884), (0.955, 0.878), (0.986, 0.835), (0.975, 0.792), (0.93, 0.757), (0.821, 0.75), (0.717, 0.755), (0.652, 0.768)]
    for side in (-1, 1):
        rig.add(stripe(oval, tank_y, side, GOLD))
        for spot in (0.044, 0.054):
            path = []
            for k in range(9):
                x = 0.6 + (0.985 - 0.6) * k / 8
                y = spot * (1.0 - 0.28 * k / 8)
                path.append(v(x, side * y, tank_z(x, y) + 0.0006))
            rig.add(sweep(path, 0.0012, GOLD, segments=4, per=2))
        badge(rig, side)
    cap = v(0.875, 0, tank_z(0.875, 0.0))
    rig.add(revolve([(0.0, -0.01), (0.034, -0.01), (0.036, 0.004), (0.031, 0.012), (0.018, 0.016), (0.0, 0.017)], "chrome", origin=cap, axis=(0, 0, 1), segments=20, per=2))
    rig.add(box(cap + v(0.0, 0, 0.019), (0.04, 0.008, 0.006), "polished", bevel=0.002))


def badge(rig, side):
    wing = [(0.748, 0.86), (0.756, 0.865), (0.853, 0.866), (0.853, 0.815), (0.83, 0.816), (0.8, 0.823), (0.775, 0.835), (0.755, 0.85)]
    rig.add(decal(wing, tank_y, side, "chrome", lift=0.0012, count=18))
    inner = [(0.757, 0.8585), (0.762, 0.8615), (0.851, 0.8625), (0.851, 0.819), (0.83, 0.8195), (0.802, 0.8265), (0.779, 0.838), (0.762, 0.851)]
    rig.add(decal(inner, tank_y, side, GLOSS, lift=0.0026, count=18))
    for z, x0 in ((0.8575, 0.762), (0.849, 0.771), (0.8405, 0.783), (0.832, 0.799), (0.8235, 0.821)):
        feather = [(x0, z - 0.0024), (0.85, z - 0.0027), (0.85, z + 0.0027), (x0 + 0.005, z + 0.0024)]
        rig.add(decal(feather, tank_y, side, GOLD, lift=0.0036, count=8, smooth=False))
    rig.add(decal(rounded_polygon([(0.846, 0.805), (0.951, 0.805), (0.951, 0.858), (0.846, 0.858)], 0.011, 3), tank_y, side, "chrome", lift=0.0012, count=16, smooth=False))
    rig.add(decal(rounded_polygon([(0.851, 0.8095), (0.946, 0.8095), (0.946, 0.8535), (0.851, 0.8535)], 0.008, 3), tank_y, side, CREAM, lift=0.0026, count=16, smooth=False))
    rig.add(decal([(0.887, 0.853), (0.905, 0.853), (0.908, 0.866), (0.902, 0.8625), (0.896, 0.871), (0.89, 0.8625), (0.884, 0.866)], tank_y, side, GOLD, lift=0.0036, count=14, smooth=False))
    rig.add(side_text("ROYAL", 0.8985, 0.8425, 0.0135, tank_y, side, 0.0049, MAROON))
    rig.add(side_text("ENFIELD", 0.8985, 0.8205, 0.0135, tank_y, side, 0.0049, MAROON))


def seat_stations():
    front, back, count = PLEATS
    pitch = (front - back) / count
    xs = [0.56, 0.556, 0.55, 0.542]
    for k in range(count):
        for u in (0.0, 0.2, 0.5, 0.8):
            xs.append(front - pitch * (k + u))
    xs += [back, 0.238, 0.224, 0.21, 0.196, 0.182, 0.168, 0.152, 0.13, 0.1, 0.05, 0.0, -0.05, -0.1, -0.13, -0.155, -0.172, -0.185, -0.194, -0.2]
    return xs


def pleat_drop(x):
    front, back, count = PLEATS
    if not back < x < front:
        return 0.0
    pitch = (front - back) / count
    u = ((front - x) / pitch) % 1.0
    return 0.015 * (1 - math.sin(math.pi * u) ** 0.3)


def seat(rig):
    rings = []
    for x in seat_stations():
        _, top, bottom, half = sample(SEAT_DENSE, x)
        centre = bottom + 0.42 * (top - bottom)
        up = top - centre - pleat_drop(x)
        down = centre - bottom
        rings.append(ring(v(x, 0, centre), LEFT, UP, ellipse(half, up, down, n=SEAT_N, count=16)))
    rig.add(loft(rings, "seat_black"))
    for side in (-1, 1):
        path = []
        for x in (-0.175, -0.15, -0.1, -0.03, 0.04, 0.1, 0.14):
            z = sample(SEAT_DENSE, x)[1] - 0.017
            path.append(v(x, side * (seat_y(x, z) + 0.0015), z))
        for x, z in ((0.165, 0.83), (0.185, 0.8), (0.2, 0.77), (0.212, 0.74)):
            path.append(v(x, side * (seat_y(x, z) + 0.0015), z))
        rig.add(sweep(path, 0.0022, STITCH, segments=4, per=2))
    for side in (-1, 1):
        rig.add(box(v(0.37, side * 0.13, 0.705), (0.3, 0.02, 0.02), "frame_black", bevel=0.005))


def grab_rail(rig):
    path = [v(0.02, 0.138, 0.768), v(-0.12, 0.14, 0.77), v(-0.175, 0.132, 0.79), v(-0.19, 0.12, 0.88), v(-0.2, 0.08, 0.905), v(-0.205, 0.0, 0.91), v(-0.2, -0.08, 0.905), v(-0.19, -0.12, 0.88), v(-0.175, -0.132, 0.79), v(-0.12, -0.14, 0.77), v(0.02, -0.138, 0.768)]
    rig.add(sweep(path, 0.0095, GLOSS, segments=8, per=2))
    for side in (-1, 1):
        for x in (-0.12, -0.04):
            rig.add(disc(v(x, side * 0.149, 0.769), (0, 1, 0), 0.007, 0.006, "chrome", segments=8))


def fender(centre, radius_fn, a0, a1, half, material, steps=22, valance=0.022, crown=0.012):
    grid = []
    for k in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * k / steps)
        r = radius_fn(a)
        row = []
        for j in range(8):
            s = -1 + 2 * j / 7
            drop = valance * abs(s) ** 3
            lift = crown * (1 - s * s)
            rr = r - drop + lift
            row.append(centre + v(math.cos(a) * rr, s * half, math.sin(a) * rr))
        grid.append(row)
    return shell(grid, 0.004, material)


def fenders(rig):
    front = rig.front_axle
    rig.add(fender(front, lambda a: 0.352, 54, 207, 0.066, "body", steps=22, valance=0.03))
    rear = rig.rear_axle

    def rear_radius(a):
        t = min(1.0, max(0.0, (math.degrees(a) - 95) / 62))
        return 0.372 + 0.05 * t * t * (3 - 2 * t)

    rig.add(fender(rear, rear_radius, 32, 162, 0.09, "body", steps=20, valance=0.055, crown=0.004))
    for side in (-1, 1):
        lower = front + v(0.03, side * 0.078, 0.02)
        tip = front + v(math.cos(math.radians(60)) * 0.352, side * 0.068, math.sin(math.radians(60)) * 0.352)
        rig.add(sweep([lower, lower.lerp(tip, 0.5) + v(0.01, 0, 0), tip], 0.0055, "frame_black", segments=8, per=2))
        rig.add(sweep([front + v(-0.03, side * 0.078, 0.05), front + v(-0.17, side * 0.068, 0.18), front + v(math.cos(math.radians(150)) * 0.352, side * 0.068, math.sin(math.radians(150)) * 0.352)], 0.005, "chrome", segments=8, per=3))
        rig.add(sweep([rear + v(0.03, side * 0.1, 0.05), rear + v(-0.12, side * 0.098, 0.2), rear + v(math.cos(math.radians(122)) * 0.4, side * 0.09, math.sin(math.radians(122)) * 0.4)], 0.0065, "frame_black", segments=6, per=2))


def tail(rig):
    lamp = v(-0.408, 0, 0.656)
    rig.add(revolve([(0.0, -0.075), (0.028, -0.072), (0.044, -0.056), (0.05, -0.03), (0.05, -0.007)], GLOSS, origin=lamp, axis=(-1, 0, 0), segments=20, per=2))
    rig.add(lathe([(0.046, -0.008), (0.053, -0.008), (0.056, -0.002), (0.054, 0.004), (0.047, 0.003)], "chrome", origin=lamp, axis=(-1, 0, 0), segments=20, loop=True))
    rig.taillight(lamp_lens(lamp + v(-0.001, 0, 0), (-1, 0, 0), 0.048, "lens_tail", depth=0.024, segments=20))
    rig.add(box(lamp + v(0.075, 0, -0.012), (0.06, 0.05, 0.045), GLOSS, bevel=0.01))
    rig.add(plate([(-0.082, -0.045), (0.082, -0.045), (0.082, 0.04), (-0.082, 0.04)], "trim_black", origin=v(-0.428, 0, 0.548), u=(0, 1, 0), w=(0.12, 0, 1), depth=0.006, round=0.002))
    rig.add(plate([(-0.075, -0.038), (0.075, -0.038), (0.075, 0.033), (-0.075, 0.033)], PLATE, origin=v(-0.4345, 0, 0.548), u=(0, 1, 0), w=(0.12, 0, 1), depth=0.002))
    rig.add(sweep([v(-0.33, 0, 0.56), v(-0.4, 0, 0.56), v(-0.425, 0, 0.58)], 0.008, GLOSS, segments=8, per=2))
    for side in (-1, 1):
        base = v(-0.36, side * 0.06, 0.622)
        tip = v(-0.37, side * 0.125, 0.622)
        rig.add(rod(base, tip, 0.006, "chrome", segments=8))
        rig.add(revolve([(0.0, -0.035), (0.016, -0.03), (0.02, -0.012), (0.02, 0.0), (0.0, 0.0)], "chrome", origin=tip, axis=(-1, 0, 0), segments=14, per=2))
        rig.add(revolve([(0.0, 0.022), (0.012, 0.018), (0.019, 0.006), (0.02, 0.0), (0.0, 0.0)], "lens_amber", origin=tip, axis=(-1, 0, 0), segments=14, per=2))


def frame(rig, steer):
    head_top = steer.at_height(1.0)
    head_low = steer.at_height(0.8)
    rig.add(sweep([head_low - steer.direction * 0.02, head_top + steer.direction * 0.02], 0.03, "frame_black", segments=16, per=1))
    rig.add(sweep([steer.at_height(0.95), v(0.92, 0, 0.83), v(0.75, 0, 0.75), v(0.56, 0, 0.71), v(0.5, 0, 0.62), v(0.47, 0, 0.5), v(0.465, 0, 0.42)], 0.022, "frame_black", segments=10, per=3))
    for side in (-1, 1):
        y = side
        cradle = [steer.at_height(0.86), v(1.02, y * 0.045, 0.66), v(0.99, y * 0.07, 0.42), v(0.955, y * 0.08, 0.25), v(0.88, y * 0.085, 0.19), v(0.72, y * 0.085, 0.178), v(0.53, y * 0.088, 0.19), v(0.465, y * 0.095, 0.27), v(0.46, y * 0.1, 0.39), v(0.475, y * 0.1, 0.54), v(0.52, y * 0.098, 0.68)]
        rig.add(sweep(cradle, 0.016, "frame_black", segments=8, per=2))
        rig.add(sweep([v(0.52, y * 0.098, 0.68), v(0.3, y * 0.1, 0.71), v(0.1, y * 0.1, 0.725), v(-0.12, y * 0.095, 0.72), v(-0.32, y * 0.085, 0.69)], 0.014, "frame_black", segments=10, per=3))
        rig.add(sweep([v(0.455, y * 0.105, 0.42), v(0.3, y * 0.108, 0.55), v(0.1, y * 0.105, 0.725)], 0.013, "frame_black", segments=10, per=2))
        rig.add(sweep([v(0.33, y * 0.12, 0.33), v(0.05, y * 0.13, 0.46), v(-0.29, y * 0.112, 0.595)], 0.011, "frame_black", segments=10, per=2))
        rig.add(plate(rounded_polygon([(0.38, 0.27), (0.56, 0.27), (0.56, 0.36), (0.42, 0.42)], 0.02, 3), "frame_black", origin=v(0, y * 0.108 - (0.006 if y > 0 else 0.0), 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.006))
    rig.add(sweep([v(0.53, -0.088, 0.19), v(0.53, 0.088, 0.19)], 0.014, "frame_black", segments=8, per=1))
    horn = v(1.035, 0, 0.6)
    rig.add(revolve([(0.0, -0.012), (0.034, -0.012), (0.036, 0.004), (0.03, 0.012), (0.0, 0.014)], "engine_black", origin=horn, axis=(1, 0, -0.15), segments=16, per=1))
    rig.add(disc(horn + v(0.016, 0, -0.002), (1, 0, -0.15), 0.012, 0.004, "chrome", segments=10))
    rig.add(box(horn + v(-0.028, 0, 0.01), (0.03, 0.02, 0.012), "engine_black"))


def sprocket_ring(centre, teeth, radius, inner, thickness, material, arms=6, hub=0.036):
    bm = bmesh.new()
    index = slot(material)
    pitch = 2 * math.pi / teeth
    root = radius - 0.008
    rim = []
    for k in range(teeth):
        t = pitch * k
        rim.append((t, root))
        rim.append((t + pitch * 0.5, radius))
    layers = []
    for dy in (thickness / 2, -thickness / 2):
        outer = [bm.verts.new(centre + v(math.cos(t) * r, dy, math.sin(t) * r)) for t, r in rim]
        hole = [bm.verts.new(centre + v(math.cos(t) * inner, dy, math.sin(t) * inner)) for t, _ in rim]
        layers.append((outer, hole))
    n = len(rim)
    (fo, fh), (bo, bh) = layers
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((fo[i], fo[j], fh[j], fh[i])).material_index = index
        bm.faces.new((bo[i], bh[i], bh[j], bo[j])).material_index = index
        bm.faces.new((fo[i], bo[i], bo[j], fo[j])).material_index = index
        bm.faces.new((fh[i], fh[j], bh[j], bh[i])).material_index = index
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for k in range(arms):
        a = 2 * math.pi * (k + 0.5) / arms
        mid = (hub + inner) / 2 + 0.002
        rotation = Matrix.Rotation(-a, 3, "Y")
        merge(bm, box(centre + v(math.cos(a) * mid, 0, math.sin(a) * mid), (inner - hub + 0.008, thickness, 0.016), material, rotation=rotation))
    merge(bm, disc(centre, (0, 1, 0), hub, thickness, material, segments=16))
    return bm


def chain_band(rear, rear_radius, front, front_radius, y):
    points = resample(chain_path(rear, rear_radius, front, front_radius), 48, loop=True, smooth=False)
    rings = []
    for i, p in enumerate(points):
        q = points[(i + 1) % len(points)]
        t = (q - p).normalized()
        normal = v(-t.y, 0, t.x)
        rings.append(ring(v(p.x, y, p.y), LEFT, normal, rounded_rect(0.019, 0.012, 0.003, 6)))
    return loft(rings, "chain", caps=False, loop=True)


def swingarm(rig):
    pivot = v(0.46, 0, 0.39)
    axle = rig.rear_axle
    for side in (-1, 1):
        rig.add(sweep([v(pivot.x, side * 0.122, pivot.z), v(0.24, side * 0.124, 0.36), v(0.015, side * 0.124, axle.z)], [0.02, 0.018, 0.016], "frame_black", segments=10, per=2))
        rig.add(box(v(-0.005, side * 0.124, axle.z), (0.05, 0.016, 0.034), "frame_black", bevel=0.006))
        rig.add(box(v(-0.028, side * 0.134, axle.z), (0.012, 0.012, 0.022), "chrome", bevel=0.003))
    rig.add(sweep([v(pivot.x, -0.14, pivot.z), v(pivot.x, 0.14, pivot.z)], 0.012, "chrome", segments=8, per=1))
    rig.add(sweep([v(0.42, -0.12, 0.38), v(0.42, 0.12, 0.38)], 0.018, "frame_black", segments=10, per=1))
    rig.add(sweep([axle + v(0, -0.15, 0), axle + v(0, 0.15, 0)], 0.009, "chrome", segments=8, per=1))
    for side in (-1, 1):
        low = v(0.045, side * 0.138, 0.365)
        high = v(0.098, side * 0.132, 0.742)
        rig.add(shock(low, high, body_r=0.019, spring_r=0.028, wire_r=0.0045, coils=7, spring=(0.14, 0.58), body="engine_black", spring_material="chrome", eye="engine_black", segments=10))
        axis = (high - low).normalized()
        rig.add(revolve([(0.0, 0.0), (0.033, 0.0), (0.034, 0.12), (0.03, 0.135), (0.0, 0.135)], "chrome", origin=low + axis * 0.235, axis=axis, segments=16, per=1))
    chain_y = 0.095
    front = v(0.525, chain_y, 0.335)
    rig.add(chain_band(v(0, chain_y, axle.z), 0.104, front, 0.042, chain_y))
    rig.add(sprocket_ring(axle + v(0, chain_y, 0), 42, 0.106, 0.074, 0.006, "engine_black"), "Wheel_R")
    rig.add(revolve([(0.0, 0.0), (0.05, 0.0), (0.052, 0.012), (0.04, 0.026), (0.0, 0.026)], "engine_black", origin=axle + v(0, 0.06, 0), axis=(0, 1, 0), segments=16, per=1), "Wheel_R")
    guard = [(0.47, 0.425), (0.44, 0.452), (0.1, 0.465), (-0.04, 0.456), (-0.05, 0.438), (0.1, 0.44), (0.44, 0.418)]
    rig.add(extrude_outline(guard, chain_y - 0.014, chain_y + 0.024, "trim_black", round=0.004))
    skirt = [(0.44, 0.425), (0.1, 0.445), (-0.04, 0.44), (-0.04, 0.418), (0.1, 0.422), (0.44, 0.4)]
    rig.add(extrude_outline(skirt, chain_y + 0.02, chain_y + 0.025, "trim_black", round=0.002))
    rig.add(caliper(axle, 0.135, -0.082, angle=128, span=0.075, height=0.045, width=0.042, material="caliper_black"))
    rig.add(sweep([axle + v(-0.06, -0.09, 0.09), v(0.12, -0.125, 0.43), v(0.42, -0.13, 0.36)], 0.0045, "rubber", segments=6, per=3))
    saree = [v(-0.235, 0.15, 0.565), v(-0.05, 0.158, 0.48), v(0.14, 0.168, 0.39), v(0.212, 0.172, 0.36), v(0.205, 0.176, 0.45), v(0.19, 0.176, 0.6), v(0.14, 0.172, 0.645), v(0.085, 0.168, 0.615), v(0.07, 0.16, 0.565)]
    rig.add(sweep(saree, 0.0085, "frame_black", segments=8, per=2))
    rig.add(sweep([v(0.07, 0.16, 0.565), v(0.06, 0.12, 0.56)], 0.0085, "frame_black", segments=8, per=1))
    for side in (-1, 1):
        peg = v(0.235, side * 0.17, 0.35)
        rig.add(box(peg - v(0, side * 0.045, -0.01), (0.03, 0.03, 0.03), "frame_black", bevel=0.005))
        rig.add(revolve([(0.0, 0.0), (0.012, 0.0), (0.013, 0.008), (0.013, 0.06), (0.0, 0.065)], "rubber", origin=peg - v(0, side * 0.03, 0), axis=(0, side, 0), segments=8, per=1))


def engine(rig):
    case = [(0.455, 0.3), (0.475, 0.24), (0.56, 0.205), (0.75, 0.198), (0.88, 0.218), (0.945, 0.29), (0.955, 0.4), (0.93, 0.47), (0.87, 0.505), (0.66, 0.508), (0.53, 0.5), (0.47, 0.455), (0.448, 0.39)]
    rig.add(extrude_outline(case, -0.104, 0.104, "engine_black", round=0.018, count=40, smooth=True))
    gearbox = rounded_polygon([(0.475, 0.275), (0.6, 0.255), (0.6, 0.475), (0.5, 0.465)], 0.025, 3)
    rig.add(extrude_outline(gearbox, -0.113, -0.1, "engine_black", round=0.006))
    big = v(0.655, 0, 0.372)
    small = v(0.785, 0, 0.402)
    peanut = [(0.844, 0.402), (0.828, 0.443), (0.785, 0.461), (0.738, 0.449), (0.703, 0.452), (0.655, 0.459), (0.596, 0.434), (0.569, 0.372), (0.596, 0.311), (0.655, 0.286), (0.715, 0.309), (0.75, 0.343), (0.785, 0.343), (0.828, 0.36)]
    rig.add(extrude_outline(peanut, -0.123, -0.1, "polished", round=0.011, count=40, smooth=True))
    rig.add(dome(big + v(0, -0.122, 0), 0.071, 0.03, "polished", (0, -1, 0), segments=28))
    rig.add(lathe([(0.071, 0.0), (0.077, 0.0), (0.078, 0.004), (0.073, 0.006)], "polished", origin=big + v(0, -0.122, 0), axis=(0, -1, 0), segments=28, loop=True))
    rig.add(dome(small + v(0, -0.122, 0), 0.04, 0.02, "polished", (0, -1, 0), segments=20))
    rig.add(lathe([(0.04, 0.0), (0.046, 0.0), (0.047, 0.004), (0.042, 0.006)], "polished", origin=small + v(0, -0.122, 0), axis=(0, -1, 0), segments=20, loop=True))

    def on_dome(p):
        d = math.hypot(p.x - big.x, p.z - big.z) / 0.071
        h = 0.03 * max(0.0, 1 - d * d) ** 0.6
        return v(p.x, -(0.122 + h + 0.0008), p.z)

    text = lettering("ROYAL", v(big.x, 0, big.z + 0.009), (1, 0, 0), (0, 0, 1), 0.012, GLOSS, on_dome)
    lettering("ENFIELD", v(big.x, 0, big.z - 0.009), (1, 0, 0), (0, 0, 1), 0.012, GLOSS, on_dome, text)
    rig.add(text)
    for a in (100, 145, 190, 235, 280, 325):
        t = math.radians(a)
        rig.add(bolt(big + v(math.cos(t) * 0.079, -0.124, math.sin(t) * 0.079), (0, 1, 0), "engine_black"))
    for a in (80, 35, -10, -55):
        t = math.radians(a)
        rig.add(bolt(small + v(math.cos(t) * 0.05, -0.124, math.sin(t) * 0.05), (0, 1, 0), "engine_black"))
    for x, z in ((0.49, 0.43), (0.53, 0.47), (0.585, 0.465), (0.49, 0.31), (0.56, 0.235), (0.7, 0.222), (0.83, 0.235), (0.91, 0.29), (0.93, 0.41), (0.885, 0.475)):
        rig.add(bolt(v(x, -0.115 if x < 0.6 else -0.106, z), (0, 1, 0), "chrome", radius=0.005))
    left = [(0.9, 0.36), (0.895, 0.42), (0.84, 0.442), (0.77, 0.447), (0.715, 0.49), (0.68, 0.472), (0.67, 0.4), (0.678, 0.31), (0.73, 0.272), (0.82, 0.265), (0.88, 0.295)]
    rig.add(extrude_outline(left, 0.1, 0.122, "polished", round=0.01, count=36, smooth=True))
    rig.add(dome(v(0.789, 0.122, 0.344), 0.028, 0.012, "chrome", (0, 1, 0), segments=16))
    rig.add(disc(v(0.789, 0.1345, 0.344), (0, 1, 0), 0.011, 0.002, GLOSS, segments=12))
    rig.add(extrude_outline(rounded_polygon([(0.56, 0.285), (0.667, 0.285), (0.667, 0.44), (0.56, 0.44)], 0.02, 3), 0.1, 0.113, "engine_black", round=0.005))
    rig.add(extrude_outline(rounded_polygon([(0.475, 0.29), (0.555, 0.29), (0.555, 0.39), (0.475, 0.39)], 0.02, 3), 0.1, 0.112, "engine_black", round=0.005))
    for x, z in ((0.895, 0.33), (0.875, 0.43), (0.8, 0.442), (0.72, 0.465), (0.7, 0.3), (0.77, 0.272), (0.86, 0.285)):
        rig.add(bolt(v(x, 0.124, z), (0, 1, 0), "engine_black"))
    for x, z in ((0.575, 0.3), (0.65, 0.3), (0.575, 0.425), (0.65, 0.425), (0.49, 0.38), (0.54, 0.3)):
        rig.add(bolt(v(x, 0.115, z), (0, 1, 0), "chrome", radius=0.005))
    tilt = math.radians(4)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    base = v(0.775, 0, 0.5)
    rig.add(finned(base, axis, 0.095, (0.05, 0.05), (0.1, 0.086), 6, "engine_black", "engine_black", shape="square", corner=0.22, pitch_ratio=0.38, count=12))
    head = base + axis * 0.095
    rig.add(finned(head, axis, 0.098, (0.06, 0.058), (0.104, 0.09), 6, "engine_black", "fin_edge", shape="square", corner=0.22, pitch_ratio=0.32, count=12))
    top = head + axis * 0.098
    rig.add(box(top + axis * 0.012, (0.18, 0.15, 0.028), "engine_black", bevel=0.012))
    rig.add(box(top + axis * 0.03 + v(-0.02, 0, 0), (0.1, 0.09, 0.016), "engine_black", bevel=0.006))
    rig.add(rod(top + axis * 0.04 + v(-0.02, -0.03, 0), top + axis * 0.04 + v(-0.02, 0.03, 0), 0.0035, "fin_edge", segments=6))
    rig.add(sweep([v(0.69, 0, 0.636), v(0.668, 0, 0.64)], 0.022, "rubber", segments=12, per=1))
    rig.add(revolve([(0.0, 0.0), (0.028, 0.0), (0.028, 0.006), (0.024, 0.008), (0.024, 0.036), (0.028, 0.038), (0.028, 0.044), (0.0, 0.044)], "brushed", origin=v(0.668, 0, 0.64), axis=(-1, 0, 0), segments=14, per=1))
    rig.add(sweep([v(0.624, 0, 0.64), v(0.61, 0, 0.636)], 0.026, "rubber", segments=12, per=1))
    rig.add(rod(v(0.676, 0, 0.655), v(0.672, 0, 0.688), 0.006, "trim_black", segments=8))
    rig.add(box(v(0.672, 0, 0.694), (0.016, 0.02, 0.012), "trim_black", bevel=0.002))
    rig.add(sweep([v(0.645, -0.026, 0.645), v(0.66, -0.07, 0.67), v(0.75, -0.06, 0.7), v(0.92, -0.05, 0.8), v(0.98, -0.12, 1.02)], 0.003, "rubber", segments=5, per=3))
    rig.add(box(v(0.555, 0, 0.605), (0.13, 0.215, 0.19), "trim_black", bevel=0.012))
    rig.add(box(v(0.32, 0, 0.57), (0.22, 0.2, 0.15), "trim_black", bevel=0.02))
    rig.add(sweep([v(0.86, 0.02, 0.6), v(0.92, 0.05, 0.66), v(0.98, 0.04, 0.74)], 0.004, "rubber", segments=6, per=3))
    rig.add(box(v(0.98, 0.0, 0.47), (0.04, 0.16, 0.05), "engine_black", bevel=0.008))
    return v(0.885, -0.028, 0.627)


def side_panels(rig):
    corners = [(0.205, 0.585), (0.44, 0.66), (0.455, 0.455), (0.41, 0.405)]
    shape = rounded_polygon(corners, 0.032, 5)
    rig.add(extrude_outline(shape, 0.112, 0.142, "body", round=0.012, steps=2), mirror=True)
    line = rounded_polygon(inset_polygon(corners, 0.017), 0.02, 4)
    badge_shape = [(0.302, 0.536), (0.316, 0.553), (0.384, 0.553), (0.398, 0.536), (0.384, 0.519), (0.316, 0.519)]
    for side in (-1, 1):
        rig.add(stripe(line, flat(0.1425), side, GOLD, radius=0.0011, lift=0.0, per=1))
        rig.add(decal([(0.262, 0.548), (0.31, 0.553), (0.31, 0.521), (0.278, 0.53)], flat(0.142), side, CREAM, lift=0.0004, count=8, smooth=False))
        for z, x0 in ((0.5465, 0.268), (0.539, 0.279), (0.5315, 0.29)):
            rig.add(decal([(x0, z - 0.0018), (0.312, z - 0.002), (0.312, z + 0.002), (x0 + 0.004, z + 0.0018)], flat(0.142), side, ORANGE, lift=0.0016, count=8, smooth=False))
        rig.add(decal([(0.39, 0.548), (0.412, 0.543), (0.41, 0.533), (0.39, 0.526)], flat(0.142), side, CREAM, lift=0.0004, count=8, smooth=False))
        rig.add(decal(badge_shape, flat(0.142), side, ORANGE, lift=0.0004, count=12, smooth=False))
        rig.add(side_text("BULLET", 0.35, 0.5425, 0.0095, flat(0.142), side, 0.0026, MAROON))
        rig.add(side_text("350", 0.35, 0.528, 0.0075, flat(0.142), side, 0.0026, MAROON))
        rig.add(disc(v(0.42, side * 0.146, 0.626), (0, 1, 0), 0.012, 0.007, "chrome", segments=12))


def exhaust(rig, port):
    header = [port, v(0.925, -0.045, 0.618), v(0.962, -0.07, 0.565), v(0.975, -0.088, 0.44), v(0.962, -0.105, 0.31), v(0.905, -0.125, 0.248), v(0.78, -0.14, 0.232), v(0.55, -0.152, 0.24), v(0.3, -0.162, 0.252)]
    rig.add(sweep(header, 0.02, "chrome", segments=10, per=3))
    rig.add(revolve([(0.0, -0.005), (0.032, -0.005), (0.034, 0.012), (0.024, 0.03), (0.0, 0.03)], "polished", origin=port + v(-0.012, 0, 0), axis=(1, -0.6, 0), segments=16, per=1))
    start = v(0.33, -0.162, 0.251)
    end = v(-0.33, -0.17, 0.276)
    rig.add(muffler(start, end, [(0.0, 0.021), (0.03, 0.023), (0.075, 0.033), (0.13, 0.046), (0.17, 0.05), (0.62, 0.05), (0.8, 0.048), (0.9, 0.044), (0.955, 0.034), (0.985, 0.024), (1.0, 0.016)], "chrome", end_cap="polished", segments=20, per=2))
    rig.add(box(v(0.15, -0.135, 0.29), (0.03, 0.03, 0.03), "chrome", bevel=0.006))
    rig.add(sweep([v(0.15, -0.125, 0.3), v(0.2, -0.11, 0.34)], 0.007, "frame_black", segments=6, per=1))


def forks(rig, steer):
    axle = rig.front_axle
    for side in (-1, 1):
        off = v(0, side * FORK_HALF, 0)
        top = steer.leg(1.0) + off
        rig.add(fork_leg(top, axle + off, stanchion=0.0205, slider=0.03, slider_len=0.265, upper="chrome", lower="polished", seal="rubber", cap="chrome", segments=16, lug=0.032))
        rig.add(sweep([steer.leg(1.005) + off, steer.leg(0.62) + off], [0.0335, 0.031], GLOSS, segments=16, per=1))
        rig.add(revolve([(0.031, 0.0), (0.0335, 0.004), (0.033, 0.012), (0.03, 0.014)], "chrome", origin=steer.leg(0.62) + off, axis=steer.direction, segments=16, per=1))
        mount = steer.leg(0.45) + off + v(0.028, side * 0.012, 0)
        rotation = Matrix.Rotation(math.radians(-RAKE), 3, "Y")
        rig.add(box(mount, (0.006, 0.012, 0.048), "lens_amber", rotation=rotation, bevel=0.001))
    rotation = Matrix.Rotation(math.radians(-RAKE), 3, "Y")
    for z in (1.0, 0.79):
        middle = steer.at_height(z).lerp(steer.leg(z), 0.5)
        rig.add(box(middle, (0.075, 2 * FORK_HALF + 0.07, 0.028), "engine_black", rotation=rotation, bevel=0.01))
    rig.add(sweep([axle + v(0, -FORK_HALF - 0.04, 0), axle + v(0, FORK_HALF + 0.04, 0)], 0.009, "chrome", segments=8, per=1))
    rig.add(disc(axle + v(0, -FORK_HALF - 0.04, 0), (0, 1, 0), 0.016, 0.01, "chrome", segments=6))
    rig.add(caliper(axle, 0.15, -0.068, angle=154, span=0.085, height=0.05, width=0.05, material="caliper_black"))
    rig.add(sweep([axle + v(-0.12, -0.075, 0.06), steer.leg(0.5) + v(-0.03, -0.12, 0), steer.leg(0.75) + v(-0.04, -0.12, 0), steer.leg(0.95) + v(-0.07, -0.1, 0.03), v(0.93, -0.21, 1.1)], 0.0045, "rubber", segments=6, per=4))


def dial_frame(face):
    up = (v(1, 0, 0) - face * face.x).normalized()
    across = up.cross(face).normalized()
    return across, up


def speedometer(rig, pod, face):
    rig.add(revolve([(0.0, -0.035), (0.052, -0.03), (0.057, -0.006), (0.06, 0.0), (0.06, 0.004), (0.051, 0.005)], [GLOSS, GLOSS, "chrome", "chrome", "chrome"], origin=pod, axis=face, segments=28, per=1))
    rig.add(disc(pod + face * 0.0005, face, 0.051, 0.002, DIAL, segments=28))
    across, up = dial_frame(face)
    surface = pod + face * 0.0017
    numerals = bmesh.new()
    for k, label in enumerate(("0", "20", "40", "60", "80", "100", "120")):
        a = math.radians(225 - 270 * k / 6)
        spot = surface + across * (math.cos(a) * 0.036) + up * (math.sin(a) * 0.036)
        lettering(label, spot, across, up, 0.0065, "gauge", bm=numerals)
    rig.add(numerals)
    for k in range(13):
        a = math.radians(225 - 270 * k / 12)
        inner = surface + across * (math.cos(a) * 0.043) + up * (math.sin(a) * 0.043)
        outer = surface + across * (math.cos(a) * 0.048) + up * (math.sin(a) * 0.048)
        side = across * (-math.sin(a)) + up * math.cos(a)
        bm = bmesh.new()
        corners = [inner - side * 0.0008, outer - side * 0.0008, outer + side * 0.0008, inner + side * 0.0008]
        bm.faces.new([bm.verts.new(p) for p in corners]).material_index = slot("gauge")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        rig.add(bm)
    needle_angle = math.radians(200)
    tip = surface + face * 0.001 + across * (math.cos(needle_angle) * 0.042) + up * (math.sin(needle_angle) * 0.042)
    root = surface + face * 0.001
    side = across * (-math.sin(needle_angle)) + up * math.cos(needle_angle)
    bm = bmesh.new()
    verts = [bm.verts.new(p) for p in (root - side * 0.0016, tip, root + side * 0.0016)]
    face_new = bm.faces.new(verts)
    face_new.material_index = slot(NEEDLE)
    if face_new.normal.dot(face) < 0:
        face_new.normal_flip()
    rig.add(bm)
    rig.add(disc(root + face * 0.001, face, 0.005, 0.003, "chrome", segments=10))
    rig.add(plate(rounded_polygon([(-0.014, -0.006), (0.014, -0.006), (0.014, 0.006), (-0.014, 0.006)], 0.002, 2), "gauge", origin=surface - up * 0.022, u=across, w=up, depth=0.001))


def nacelle(rig, steer):
    lamp_z = 0.928
    centre = v(1.245, 0, lamp_z)
    body, lens = headlamp(centre, (1, 0, 0), 0.09, depth=0.1, shell=GLOSS, bezel="chrome", lens="lens_head", segments=28)
    rig.add(body)
    rig.headlight(lens)
    rig.add(revolve([(0.07, 0.004), (0.073, 0.011), (0.0, 0.012)], "polished", origin=centre, axis=(1, 0, 0), segments=24, per=1))
    stations = [(1.218, 1.026, 0.852, 0.09), (1.185, 1.047, 0.862, 0.1), (1.145, 1.046, 0.884, 0.104), (1.105, 1.03, 0.912, 0.102), (1.072, 1.013, 0.942, 0.09), (1.05, 0.999, 0.968, 0.064), (1.04, 0.99, 0.98, 0.024)]
    rings = []
    for x, top, bottom, hw in stations:
        mid = (top + bottom) / 2
        h = (top - bottom) / 2
        rings.append(ring(v(x, 0, mid), LEFT, UP, ellipse(hw, h, h, n=2.4, count=24)))
    rig.add(loft(rings, GLOSS, along=2))
    for side in (-1, 1):
        eye = v(1.172, side * 0.106, 0.99)
        axis = v(1, side * 0.35, 0.05).normalized()
        rig.add(revolve([(0.0, -0.022), (0.016, -0.02), (0.02, -0.006), (0.021, 0.0), (0.017, 0.004)], "chrome", origin=eye, axis=axis, segments=14, per=1))
        rig.headlight(lamp_lens(eye + axis * 0.002, axis, 0.016, "lens_clear", depth=0.006, segments=14))
        stalk = steer.leg(0.81) + v(0.0, side * (FORK_HALF + 0.03), 0)
        tip = stalk + v(0.0, side * 0.075, 0.0)
        rig.add(rod(stalk, tip, 0.006, "chrome", segments=8))
        rig.add(revolve([(0.0, -0.04), (0.016, -0.034), (0.021, -0.016), (0.021, 0.0), (0.0, 0.0)], "chrome", origin=tip, axis=(1, 0, 0), segments=14, per=2))
        rig.add(revolve([(0.0, 0.024), (0.013, 0.02), (0.02, 0.007), (0.021, 0.0), (0.0, 0.0)], "lens_amber", origin=tip, axis=(1, 0, 0), segments=14, per=2))
    name = steer.leg(0.815)
    rig.add(box(v(name.x + 0.02, 0, 0.815), (0.035, 2 * FORK_HALF - 0.04, 0.05), GLOSS, bevel=0.008))
    rig.add(lettering("ROYAL ENFIELD", v(name.x + 0.0385, 0, 0.815), (0, 1, 0), (0, 0, 1), 0.011, GOLD))
    pod = v(1.116, 0, 1.036)
    face = v(-0.4, 0, 0.92).normalized()
    speedometer(rig, pod, face)
    for side in (-1, 1):
        rig.add(revolve([(0.0, 0.0), (0.02, 0.0), (0.021, 0.01), (0.016, 0.014), (0.0, 0.015)], "chrome", origin=v(1.045, side * 0.075, 1.008), axis=face, segments=12, per=1))


def controls(rig, steer):
    clamp = steer.at_height(1.0) + v(0.012, 0, 0.034)
    rig.add(box(clamp + v(0.0, 0, -0.006), (0.05, 0.12, 0.03), "chrome", bevel=0.008))
    half = []
    for x, y, z in ((0.0, 0.0, 0.0), (-0.01, 0.075, 0.003), (-0.045, 0.165, 0.025), (-0.09, 0.225, 0.04), (-0.122, 0.265, 0.043), (-0.15, 0.39, 0.042)):
        half.append((clamp.x + x, y, clamp.z + z))
    path = [v(x, -y, z) for x, y, z in reversed(half[1:])] + [v(*p) for p in half]
    rig.add(sweep(path, 0.0112, "chrome", segments=10, per=3))
    grips = []
    for side in (-1, 1):
        inner = v(half[4][0], side * 0.268, half[4][2])
        outer = v(half[5][0] + 0.003, side * 0.39, half[5][2])
        rig.add(grip(inner, outer, radius=0.0165, material="rubber", end="chrome"))
        grips.append(inner.lerp(outer, 0.52))
        cube = inner + v(0.004, -side * 0.026, 0.002)
        rig.add(box(cube, (0.045, 0.032, 0.05), "trim_black", bevel=0.008))
        rig.add(disc(cube + v(0, 0, 0.026), (0, 0, 1), 0.01, 0.006, NEEDLE if side < 0 else "trim_black", segments=10))
        pivot = inner + v(0.045, -side * 0.012, 0.004)
        rig.add(box(pivot, (0.03, 0.03, 0.03), "chrome", bevel=0.007))
        rig.add(lever(pivot + v(0.01, side * 0.01, 0), v(inner.x + 0.06, side * 0.37, inner.z - 0.006), material="chrome", width=0.011))
        rig.add(mirror(inner + v(0.03, -side * 0.035, 0.02), v(inner.x - 0.01, side * 0.385, 1.25), radius=0.05, material="chrome", stalk="chrome", glass="mirror", facing=(-1, 0, 0.12)))
        rig.add(sweep([inner + v(0.03, -side * 0.03, -0.01), v(1.0, side * 0.16, 0.99), v(1.05, side * 0.11, 0.92), v(1.04, side * 0.08, 0.84)], 0.0042, "rubber", segments=6, per=4))
    rig.add(box(v(grips[0].x + 0.035, -0.21, 1.1), (0.04, 0.035, 0.03), "trim_black", bevel=0.006))
    rig.add(disc(v(grips[0].x + 0.035, -0.21, 1.117), (0, 0, 1), 0.016, 0.004, "chrome", segments=10))
    pegs = []
    for side in (-1, 1):
        peg = v(0.47, side * 0.215, 0.305)
        rig.add(sweep([peg - v(0, side * 0.1, 0), peg - v(0, side * 0.06, 0)], 0.011, "frame_black", segments=8, per=1))
        rig.add(revolve([(0.0, 0.0), (0.015, 0.0), (0.017, 0.01), (0.017, 0.085), (0.013, 0.095), (0.0, 0.095)], "rubber", origin=peg - v(0, side * 0.06, 0), axis=(0, side, 0), segments=10, per=1))
        pegs.append(peg)
    rig.add(sweep([v(0.46, -0.13, 0.31), v(0.56, -0.15, 0.285), v(0.66, -0.155, 0.27)], [0.008, 0.007, 0.006], "frame_black", segments=8, per=2))
    rig.add(box(v(0.67, -0.157, 0.272), (0.04, 0.03, 0.012), "rubber", bevel=0.004))
    rig.add(rod(v(0.47, -0.128, 0.318), v(0.478, -0.125, 0.39), 0.0045, "chrome", segments=6))
    rig.add(revolve([(0.0, 0.0), (0.011, 0.0), (0.011, 0.04), (0.0, 0.04)], "engine_black", origin=v(0.478, -0.126, 0.39), axis=(0, 0, 1), segments=10, per=1))
    reservoir = v(0.5, -0.132, 0.448)
    rig.add(revolve([(0.0, 0.0), (0.013, 0.0), (0.014, 0.004), (0.014, 0.03), (0.0, 0.03)], FLUID, origin=reservoir, axis=(0, 0, 1), segments=12, per=1))
    rig.add(revolve([(0.0, 0.0), (0.016, 0.0), (0.016, 0.008), (0.012, 0.012), (0.0, 0.012)], "trim_black", origin=reservoir + v(0, 0, 0.03), axis=(0, 0, 1), segments=12, per=1))
    rig.add(sweep([reservoir, v(0.49, -0.13, 0.44), v(0.478, -0.127, 0.43)], 0.003, "rubber", segments=5, per=2))
    rig.add(sweep([v(0.53, 0.13, 0.335), v(0.6, 0.145, 0.322), v(0.665, 0.15, 0.33)], [0.0065, 0.0055, 0.005], "engine_black", segments=6, per=2))
    rig.add(sweep([v(0.665, 0.132, 0.33), v(0.665, 0.172, 0.33)], 0.009, "rubber", segments=8, per=1))
    rig.add(rod(v(0.545, 0.128, 0.333), v(0.565, 0.12, 0.395), 0.0035, "chrome", segments=6))
    rig.add(sweep([v(0.43, 0.105, 0.23), v(0.32, 0.12, 0.2), v(0.2, 0.125, 0.19)], 0.011, "frame_black", segments=8, per=2))
    rig.add(box(v(0.198, 0.128, 0.188), (0.05, 0.034, 0.008), "frame_black", bevel=0.002))
    rig.add(rod(v(0.42, 0.118, 0.226), v(0.36, 0.13, 0.24), 0.0035, "chrome", segments=6))
    for side in (-1, 1):
        rig.add(sweep([v(0.47, side * 0.095, 0.205), v(0.36, side * 0.11, 0.17), v(0.245, side * 0.118, 0.175)], 0.011, "frame_black", segments=8, per=2))
        rig.add(box(v(0.245, side * 0.118, 0.17), (0.05, 0.03, 0.012), "frame_black", bevel=0.003))
    rig.add(sweep([v(0.3, -0.115, 0.172), v(0.3, 0.115, 0.172)], 0.009, "frame_black", segments=8, per=1))
    rig.add(sweep([v(0.25, -0.118, 0.175), v(0.22, -0.17, 0.19)], 0.006, "frame_black", segments=6, per=1))
    return grips, pegs


def tread(rim_r, width, height, groove, count, crown=0.55):
    half = width / 2
    low = (1 - crown) * height
    bm = bmesh.new()

    def block(theta, phi, length, across, slant):
        r = rim_r + low + crown * height * math.sin(phi)
        y = -half * math.cos(phi)
        nr = half * math.sin(phi)
        ny = -crown * height * math.cos(phi)
        size = math.hypot(nr, ny)
        nr, ny = nr / size, ny / size
        radial = v(math.cos(theta), 0, math.sin(theta))
        normal = radial * nr + v(0, ny, 0)
        tangent = v(-math.sin(theta), 0, math.cos(theta))
        lateral = normal.cross(tangent).normalized()
        t2 = tangent * math.cos(slant) + lateral * math.sin(slant)
        l2 = lateral * math.cos(slant) - tangent * math.sin(slant)
        rotation = Matrix((t2, l2, normal)).transposed()
        centre = radial * r + v(0, y, 0) + normal * (groove / 2 - 0.0004)
        merge(bm, box(centre, (length, across, groove), "tyre", rotation=rotation))

    for k in range(count):
        theta = 2 * math.pi * k / count
        step = math.pi / count
        length = 2 * math.pi * (rim_r + height) / count
        block(theta, math.pi * 0.41, length * 0.82, 0.018, math.radians(18))
        block(theta + step, math.pi * 0.59, length * 0.82, 0.018, math.radians(-18))
        block(theta + step * 0.5, math.pi * 0.26, length * 0.74, 0.012, 0.0)
        block(theta + step * 1.5, math.pi * 0.74, length * 0.74, 0.012, 0.0)
    return bm


def sidewall(rim_r, width, height, rim_width, words):
    half = width / 2
    seat_half = rim_width / 2
    crown = 0.55
    low = (1 - crown) * height

    def wall_y(r):
        if r <= rim_r + low:
            t = max(0.0, min(1.0, (r - rim_r - 0.008) / (low - 0.008)))
            return seat_half + 0.005 + (half - seat_half - 0.005) * math.sin(t * math.pi / 2)
        a = math.asin(min(1.0, (r - rim_r - low) / (crown * height)))
        return half * math.cos(a)

    size = 0.0115
    rr = rim_r + 0.4 * height
    y_face = max(wall_y(rr - size / 2), wall_y(rr + size / 2)) + 0.0012
    bm = bmesh.new()
    for side in (-1, 1):
        for word, start in words:
            rects, columns = glyph_rects(word)
            pixel = size / 5
            span = columns * pixel / rr
            for a0, b0, a1, b1 in rects:
                corners = []
                for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
                    along = (a * pixel) / rr
                    theta = math.radians(start) - side * (along - span / 2)
                    radius = rr - size / 2 + b * pixel
                    corners.append(v(math.cos(theta) * radius, side * y_face, math.sin(theta) * radius))
                face = bm.faces.new([bm.verts.new(p) for p in corners])
                face.material_index = slot("tyre")
                if face.normal.y * side < 0:
                    face.normal_flip()
    return bm


def treaded(spec, count, words):
    rim_r = spec["rim"] * INCH / 2
    width = spec["width"]
    height = width * spec["aspect"]
    groove = 0.0024
    base = dict(spec)
    base["aspect"] = (height - groove) / width
    base["extra"] = [tread(rim_r, width, height - groove, groove, count), sidewall(rim_r, width, height - groove, width * 0.68, words)]
    bm, radius = wheel(**base)
    return bm, radius + groove


def build():
    front = dict(rim=19, width=0.1, aspect=0.9, kind="laced", segments=32, spokes=40, cross=3, flange=0.046, hub_width=0.05, rim_metal="chrome", spoke_metal="chrome", hub_metal="engine_black", rotors=[{"side": -1, "radius": 0.15, "inner": 0.088, "offset": 0.068, "holes": 24, "carrier": "engine_black", "hub_radius": 0.03, "bolts": 5}])
    rear = dict(rim=18, width=0.12, aspect=0.8, kind="laced", segments=32, spokes=40, cross=3, flange=0.05, hub_width=0.06, rim_metal="chrome", spoke_metal="chrome", hub_metal="engine_black", rotors=[{"side": -1, "radius": 0.135, "inner": 0.085, "offset": 0.082, "holes": 12, "carrier": "engine_black", "hub_radius": 0.035, "bolts": 5}])
    rig = Rig(WHEELBASE, treaded(front, 26, (("CEAT", 90), ("ZOOM PLUS", 270))), treaded(rear, 26, (("CEAT", 90), ("ZOOM PLUS", 270))))
    steer = rig.steering(RAKE, OFFSET)
    frame(rig, steer)
    swingarm(rig)
    port = engine(rig)
    exhaust(rig, port)
    tank(rig)
    seat(rig)
    grab_rail(rig)
    side_panels(rig)
    fenders(rig)
    tail(rig)
    forks(rig, steer)
    nacelle(rig, steer)
    grips, pegs = controls(rig, steer)
    rig.rider(v(0.36, 0, 0.798), grips, pegs, outfit="classic", helmet="open")
    return rig
