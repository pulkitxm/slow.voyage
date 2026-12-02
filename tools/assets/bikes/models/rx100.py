import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from bikekit import (
    LEFT,
    UP,
    Rig,
    box,
    catmull,
    chain,
    cover,
    disc,
    ellipse,
    extrude_outline,
    finned,
    fork_leg,
    grip,
    headlamp,
    lever,
    loft,
    mirror,
    muffler,
    outline,
    plate,
    register_material,
    revolve,
    ring,
    rod,
    shell,
    shock,
    slot,
    sweep,
    v,
)

PAINT = "#5e0f18"

STRIPE = register_material("rx100_pinstripe", "#e6d3a0", roughness=0.3, metallic=0.4)
BADGE = register_material("rx100_badge", "#eef0f0", roughness=0.08, metallic=1.0)
BADGE_BACK = register_material("rx100_badge_back", "#0b0c0d", roughness=0.35, metallic=0.2)
GLOSS = register_material("rx100_gloss", "#0d0e10", roughness=0.18, metallic=0.25)
SPRING = register_material("rx100_spring", "#18191b", roughness=0.35, metallic=0.4)
DIAL = register_material("rx100_dial", "#e9e7df", roughness=0.35, metallic=0.05)
SEAT = register_material("rx100_seat", "#121314", roughness=0.55, metallic=0.0)
LAMP_GREEN = register_material("rx100_lamp_green", "#27c24c", roughness=0.3, metallic=0.0)
LAMP_BLUE = register_material("rx100_lamp_blue", "#2b6cf0", roughness=0.3, metallic=0.0)

WHEELBASE = 1.24
RAKE = 25.0
OFFSET = 0.035
FORK_HALF = 0.075
LAMP = v(1.118, 0, 0.83)

TANK = [
    (0.948, 0.778, 0.69, 0.03, 0.5),
    (0.942, 0.797, 0.662, 0.072, 0.45),
    (0.93, 0.809, 0.643, 0.098, 0.42),
    (0.905, 0.818, 0.633, 0.114, 0.4),
    (0.87, 0.823, 0.629, 0.122, 0.4),
    (0.8, 0.827, 0.627, 0.127, 0.4),
    (0.72, 0.828, 0.627, 0.128, 0.4),
    (0.64, 0.823, 0.628, 0.126, 0.41),
    (0.575, 0.813, 0.632, 0.12, 0.43),
    (0.52, 0.799, 0.643, 0.108, 0.46),
    (0.485, 0.784, 0.657, 0.09, 0.5),
    (0.465, 0.768, 0.675, 0.062, 0.5),
    (0.458, 0.752, 0.695, 0.025, 0.5),
]
TANK_N = 2.6

SEAT_ROWS = [
    (0.5, 0.75, 0.705, 0.05),
    (0.47, 0.766, 0.69, 0.1),
    (0.42, 0.776, 0.678, 0.122),
    (0.34, 0.779, 0.672, 0.128),
    (0.2, 0.78, 0.67, 0.13),
    (0.05, 0.781, 0.672, 0.128),
    (-0.1, 0.782, 0.676, 0.124),
    (-0.18, 0.78, 0.68, 0.118),
    (-0.225, 0.768, 0.688, 0.1),
    (-0.245, 0.74, 0.697, 0.055),
]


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


TANK_DENSE = catmull_rows(TANK, 3)


def tank_section(x):
    rows = TANK_DENSE
    if x >= rows[0][0]:
        return rows[0]
    if x <= rows[-1][0]:
        return rows[-1]
    for a, b in zip(rows, rows[1:]):
        if b[0] <= x <= a[0]:
            f = (a[0] - x) / max(a[0] - b[0], 1e-9)
            return tuple(p + (q - p) * f for p, q in zip(a, b))
    return rows[-1]


def section_frame(row):
    x, top, bottom, half, frac = row
    centre = bottom + frac * (top - bottom)
    return x, centre, half, top - centre, centre - bottom


def tank_y(x, z):
    _, centre, half, up, down = section_frame(tank_section(x))
    h = up if z >= centre else down
    b = min(1.0, abs(z - centre) / max(h, 1e-6))
    return half * max(0.0, 1 - b**TANK_N) ** (1 / TANK_N)


def tank_z(x, y):
    _, centre, half, up, _ = section_frame(tank_section(x))
    a = min(1.0, abs(y) / max(half, 1e-6))
    return centre + up * max(0.0, 1 - a**TANK_N) ** (1 / TANK_N)


def flat(y):
    return lambda x, z: y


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


def stripe(points, surface, side, material, radius=0.0022, lift=0.0008, loop=True, per=3):
    dense = catmull([Vector((p[0], p[1], 0)) for p in points], per, loop)
    if loop:
        dense = dense + [dense[0]]
    path = [v(p.x, side * (surface(p.x, p.y) + lift), p.y) for p in dense]
    return sweep(path, radius, material, segments=5, per=1)


def offset_loop(points, amount):
    dense = catmull([Vector((p[0], p[1], 0)) for p in points], 3, True)
    n = len(dense)
    area = sum(dense[i].x * dense[(i + 1) % n].y - dense[(i + 1) % n].x * dense[i].y for i in range(n))
    sign = 1 if area > 0 else -1
    out = []
    for i in range(n):
        t = (dense[(i + 1) % n] - dense[i - 1]).normalized()
        inward = Vector((-t.y, t.x, 0)) * sign
        p = dense[i] + inward * amount
        out.append((p.x, p.y))
    return out


def text_mesh(body, width, height, material, depth=0.0016, bold=0.0):
    font = bpy.data.fonts.load("<builtin>", check_existing=True)
    curve = bpy.data.curves.new("rx100_text", "FONT")
    curve.body = body
    curve.font = font
    curve.size = 1.0
    curve.extrude = 0.05
    curve.offset = bold
    curve.resolution_u = 2
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    item = bpy.data.objects.new("rx100_text", curve)
    bpy.context.scene.collection.objects.link(item)
    graph = bpy.context.evaluated_depsgraph_get()
    graph.update()
    evaluated = item.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    evaluated.to_mesh_clear()
    bpy.data.objects.remove(item)
    bpy.data.curves.remove(curve)
    xs = [p.co.x for p in bm.verts]
    ys = [p.co.y for p in bm.verts]
    cx = (max(xs) + min(xs)) / 2
    cy = (max(ys) + min(ys)) / 2
    sx = width / max(max(xs) - min(xs), 1e-6)
    sy = height / max(max(ys) - min(ys), 1e-6)
    for p in bm.verts:
        p.co = Vector(((p.co.x - cx) * sx, (p.co.y - cy) * sy, p.co.z / 0.05 * depth / 2))
    index = slot(material)
    for face in bm.faces:
        face.material_index = index
        face.smooth = False
    return bm


def lettering(rig, body, centre, width, height, surface, material, lift=0.0012, depth=0.0016, slant=0.0, bold=0.02, rim=0.0):
    layers = [(body, width, height, material, lift + (depth * 0.6 if rim else 0.0), bold)]
    if rim:
        layers.append((body, width + 2 * rim, height + 2 * rim, BADGE_BACK, lift, bold + rim / height * 0.7))
    for text, w0, h0, mat, base, weight in layers:
        for side in (-1, 1):
            bm = text_mesh(text, w0, h0, mat, depth, weight)
            for p in bm.verts:
                u, w, e = p.co
                u = u + slant * w
                x = centre[0] + (u if side < 0 else -u)
                z = centre[1] + w
                p.co = Vector((x, side * (surface(x, z) + base + depth / 2 + e), z))
            rig.add(bm)


def tank(rig):
    rings = []
    for row in TANK_DENSE:
        x, centre, half, up, down = section_frame(row)
        rings.append(ring(v(x, 0, centre), LEFT, UP, ellipse(half, up, down, n=TANK_N, count=28)))
    rig.add(loft(rings, "body"))
    outer = [(0.49, 0.655), (0.478, 0.684), (0.49, 0.716), (0.55, 0.752), (0.65, 0.779), (0.77, 0.797), (0.88, 0.803), (0.92, 0.788), (0.93, 0.745), (0.924, 0.69), (0.905, 0.655), (0.84, 0.643), (0.7, 0.643), (0.56, 0.645)]
    inner = offset_loop(outer, 0.008)
    for side in (-1, 1):
        rig.add(stripe(outer, tank_y, side, STRIPE, radius=0.0021))
        rig.add(stripe(inner, tank_y, side, STRIPE, radius=0.0014, per=1))
    lettering(rig, "YAMAHA", (0.735, 0.722), 0.15, 0.032, tank_y, BADGE, lift=0.0008, depth=0.0024, bold=0.035, rim=0.0025)
    cap = v(0.735, 0, tank_z(0.735, 0.0))
    rig.add(revolve([(0.0, -0.01), (0.04, -0.01), (0.041, 0.003), (0.036, 0.009), (0.02, 0.012), (0.0, 0.013)], "chrome", origin=cap, axis=(0, 0, 1), segments=20, per=2))
    rig.add(box(cap + v(0.0, 0, 0.015), (0.05, 0.012, 0.006), "polished", bevel=0.002))


def seat(rig):
    rows = catmull_rows(SEAT_ROWS, 4)
    rings = []
    for x, top, bottom, half in rows:
        pleat = 0.0
        if 0.02 < x < 0.44:
            pleat = 0.0042 * math.cos(2 * math.pi * (x - 0.44) / 0.034)
        centre = bottom + 0.42 * (top - bottom)
        rings.append(ring(v(x, 0, centre), LEFT, UP, ellipse(half, top - centre + pleat, centre - bottom, n=3.0, count=20)))
    rig.add(loft(rings, SEAT))
    rig.add(box(v(0.12, 0, 0.666), (0.66, 0.23, 0.014), "trim_black", bevel=0.004))
    for side in (-1, 1):
        path = [v(x, side * 0.131, 0.676) for x in (0.46, 0.3, 0.1, -0.1, -0.2)]
        rig.add(sweep(path, 0.0028, "chrome", segments=5, per=2))


def grab_rail(rig):
    half = [(0.1, 0.132, 0.662), (-0.05, 0.134, 0.662), (-0.2, 0.132, 0.668), (-0.255, 0.122, 0.715), (-0.283, 0.1, 0.79), (-0.29, 0.05, 0.812), (-0.292, 0.0, 0.815)]
    path = [v(x, y, z) for x, y, z in half] + [v(x, -y, z) for x, y, z in reversed(half[:-1])]
    rig.add(sweep(path, 0.0105, "chrome", segments=10, per=3))
    for side in (-1, 1):
        rig.add(rod(v(0.08, side * 0.132, 0.662), v(0.08, side * 0.096, 0.655), 0.008, "chrome", segments=8))
        rig.add(rod(v(-0.2, side * 0.132, 0.668), v(-0.2, side * 0.09, 0.66), 0.008, "chrome", segments=8))


def fender(centre, radius_fn, a0, a1, half, material, steps=22, valance=0.018, crown=0.01, rows=8):
    grid = []
    for k in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * k / steps)
        r = radius_fn(a)
        row = []
        for j in range(rows):
            s = -1 + 2 * j / (rows - 1)
            rr = r - valance * abs(s) ** 3 + crown * (1 - s * s)
            row.append(centre + v(math.cos(a) * rr, s * half, math.sin(a) * rr))
        grid.append(row)
    return shell(grid, 0.003, material)


def blinker(rig, tip, axis):
    rig.add(revolve([(0.0, -0.05), (0.016, -0.045), (0.027, -0.025), (0.031, -0.007), (0.0325, 0.0), (0.0, 0.0)], "chrome", origin=tip, axis=axis, segments=14, per=1))
    rig.add(revolve([(0.0, 0.027), (0.019, 0.023), (0.029, 0.013), (0.0335, 0.002), (0.0335, 0.0), (0.0, 0.0)], "lens_amber", origin=tip, axis=axis, segments=14, per=1))


def fenders(rig, steer):
    front = rig.front_axle
    rig.add(fender(front, lambda a: 0.318, 48, 192, 0.046, "chrome", steps=26))
    lean = steer.direction
    for side in (-1, 1):
        y = side * (FORK_HALF - 0.008)
        under = front + v(math.cos(math.radians(70)) * 0.309, side * 0.04, math.sin(math.radians(70)) * 0.309)
        rig.add(sweep([front + lean * 0.05 + v(0.022, y, 0), front + v(0.075, side * 0.055, 0.17), under], 0.0045, "chrome", segments=6, per=2))
        back = front + v(math.cos(math.radians(160)) * 0.316, y, math.sin(math.radians(160)) * 0.316)
        rig.add(sweep([front + v(-0.03, y, 0.06), front + v(-0.17, y, 0.14), back], 0.0045, "chrome", segments=6, per=2))
    bridge = steer.leg(0.52)
    rig.add(box(v(bridge.x + 0.01, 0, bridge.z + 0.07), (0.05, 2 * FORK_HALF - 0.02, 0.012), "chrome", rotation=Matrix.Rotation(math.radians(-RAKE), 3, "Y"), bevel=0.003))
    rear = rig.rear_axle

    def rear_radius(a):
        t = min(1.0, max(0.0, (math.degrees(a) - 100) / 58))
        return 0.332 + 0.085 * t * t * (3 - 2 * t)

    rig.add(fender(rear, rear_radius, 40, 152, 0.052, "chrome", steps=24))
    holder = [(-0.1, -0.005), (0.1, -0.005), (0.1, 0.118), (-0.1, 0.118)]
    tilt = v(0.05, 0, 1)
    rig.add(plate(holder, GLOSS, origin=v(-0.372, 0, 0.476), u=(0, 1, 0), w=tilt, depth=0.008, round=0.002))
    rig.add(plate([(-0.09, 0.0), (0.09, 0.0), (0.09, 0.1), (-0.09, 0.1)], "plate", origin=v(-0.38, 0, 0.483), u=(0, 1, 0), w=tilt, depth=0.003, round=0.001))
    rig.add(plate([(-0.065, 0.0), (0.065, 0.0), (0.055, -0.115), (-0.055, -0.115)], "rubber", origin=v(-0.374, 0, 0.476), u=(0, 1, 0), w=v(0.12, 0, 1), depth=0.005, round=0.002))
    rig.add(sweep([v(-0.18, 0, 0.6), v(-0.3, 0, 0.62), v(-0.36, 0, 0.6), v(-0.372, 0, 0.56)], 0.012, GLOSS, segments=8, per=2))


def tail(rig):
    lamp = v(-0.375, 0, 0.66)
    rig.add(box(lamp + v(0.035, 0, 0.0), (0.07, 0.17, 0.082), GLOSS, bevel=0.012))
    rig.add(box(lamp + v(-0.002, 0, 0.0), (0.012, 0.172, 0.084), "chrome", bevel=0.004))
    rig.taillight(plate(rounded_polygon([(-0.08, -0.037), (0.08, -0.037), (0.08, 0.037), (-0.08, 0.037)], 0.012, 3), "lens_tail", origin=lamp + v(-0.008, 0, 0), u=(0, 1, 0), w=(0, 0, 1), depth=0.014, round=0.005))
    rig.add(box(v(-0.27, 0, 0.635), (0.17, 0.05, 0.03), GLOSS, bevel=0.006))
    for side in (-1, 1):
        base = v(-0.3, side * 0.07, 0.668)
        tip = v(-0.33, side * 0.15, 0.672)
        rig.add(rod(base, tip + v(0.04, 0, 0), 0.006, "chrome", segments=8))
        blinker(rig, tip, (-1, 0, 0))


def frame(rig, steer):
    rig.add(sweep([steer.at_height(0.63), steer.at_height(0.87)], 0.026, "frame_black", segments=16, per=1))
    spine = [steer.at_height(0.8), v(0.86, 0, 0.69), v(0.7, 0, 0.612), v(0.53, 0, 0.59), v(0.45, 0, 0.53), v(0.435, 0, 0.42)]
    rig.add(sweep(spine, 0.024, "frame_black", segments=12, per=3))
    rig.add(sweep([steer.at_height(0.68), v(0.93, 0, 0.56), v(0.86, 0, 0.45), v(0.83, 0, 0.42)], 0.02, "frame_black", segments=12, per=3))
    for side in (-1, 1):
        rig.add(sweep([v(0.53, side * 0.04, 0.6), v(0.42, side * 0.09, 0.643), v(0.1, side * 0.095, 0.652), v(-0.15, side * 0.09, 0.66), v(-0.26, side * 0.065, 0.665)], 0.012, "frame_black", segments=8, per=3))
        rig.add(sweep([v(0.44, side * 0.08, 0.41), v(0.27, side * 0.092, 0.53), v(0.09, side * 0.097, 0.65)], 0.011, "frame_black", segments=8, per=2))
        gusset = rounded_polygon([(0.385, 0.31), (0.49, 0.32), (0.48, 0.45), (0.4, 0.42)], 0.015, 3)
        rig.add(plate(gusset, "frame_black", origin=v(0, side * 0.082 - (0.006 if side > 0 else 0.0), 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.006))
        rig.add(disc(v(0.865, side * 0.03, 0.6), (0, side, 0), 0.014, 0.004, "lens_amber", segments=12))
    rig.add(sweep([v(0.3, -0.092, 0.52), v(0.3, 0.092, 0.52)], 0.01, "frame_black", segments=8, per=1))
    rig.add(sweep([v(0.83, -0.06, 0.42), v(0.83, 0.06, 0.42)], 0.012, "frame_black", segments=8, per=1))


def swingarm(rig):
    pivot = v(0.43, 0, 0.36)
    axle = rig.rear_axle
    for side in (-1, 1):
        rig.add(sweep([v(pivot.x, side * 0.088, pivot.z), v(0.22, side * 0.09, 0.33), v(0.01, side * 0.09, axle.z)], [0.017, 0.015, 0.013], "frame_black", segments=10, per=2))
        rig.add(box(v(-0.005, side * 0.09, axle.z), (0.05, 0.012, 0.03), "frame_black", bevel=0.005))
        rig.add(box(v(-0.03, side * 0.098, axle.z), (0.012, 0.01, 0.02), "chrome", bevel=0.003))
    rig.add(sweep([v(pivot.x, -0.1, pivot.z), v(pivot.x, 0.1, pivot.z)], 0.01, "chrome", segments=8, per=1))
    rig.add(sweep([v(0.36, -0.09, 0.35), v(0.36, 0.09, 0.35)], 0.014, "frame_black", segments=8, per=1))
    rig.add(sweep([axle + v(0, -0.11, 0), axle + v(0, 0.11, 0)], 0.008, "chrome", segments=8, per=1))
    for side in (-1, 1):
        low = v(-0.004, side * 0.1, 0.33)
        high = v(0.09, side * 0.104, 0.638)
        rig.add(shock(low, high, body_r=0.016, spring_r=0.024, wire_r=0.004, coils=8, spring=(0.14, 0.62), body="chrome", spring_material=SPRING, eye="engine_black"))
        axis = (high - low).normalized()
        length = (high - low).length
        rig.add(revolve([(0.0, 0.0), (0.03, 0.0), (0.031, 0.01), (0.031, length * 0.4), (0.026, length * 0.42), (0.0, length * 0.42)], "chrome", origin=low + axis * length * 0.48, axis=axis, segments=18, per=1))
    chain_y = 0.068
    front = v(0.6, chain_y, 0.3)
    rig.add(chain(v(0, chain_y, axle.z), 0.084, front, 0.034, chain_y, detail="band"))
    guard = [(0.5, 0.375), (0.2, 0.392), (0.02, 0.4), (-0.02, 0.385), (0.02, 0.372), (0.2, 0.37), (0.5, 0.352)]
    rig.add(extrude_outline(guard, chain_y - 0.012, chain_y + 0.018, GLOSS, round=0.004))
    rig.add(sweep([v(0.0, -0.09, 0.292), v(-0.02, -0.095, 0.265), v(-0.048, -0.097, 0.25)], 0.006, "polished", segments=6, per=2))
    rig.add(sweep([v(-0.048, -0.1, 0.25), v(0.2, -0.12, 0.25), v(0.5, -0.13, 0.255)], 0.0045, "chrome", segments=6, per=2))
    rig.add(sweep([v(0.03, -0.088, 0.315), v(0.25, -0.1, 0.33)], 0.005, "frame_black", segments=6, per=1))


def badge(rig, centre, width, height, face):
    rig.add(plate(ellipse(width / 2 + 0.0028, height / 2 + 0.0028, n=2.6, count=32), "chrome", origin=v(centre[0], face, centre[1]), u=(1, 0, 0), w=(0, 0, 1), depth=0.006, round=0.0015))
    rig.add(plate(ellipse(width / 2, height / 2, n=2.6, count=32), BADGE_BACK, origin=v(centre[0], face - 0.001, centre[1]), u=(1, 0, 0), w=(0, 0, 1), depth=0.004))
    bm = text_mesh("YAMAHA", width * 0.76, height * 0.52, BADGE, 0.0012, 0.02)
    for p in bm.verts:
        u, w, e = p.co
        p.co = Vector((centre[0] + u, face - 0.0016 - e, centre[1] + w))
    rig.add(bm)


def engine(rig):
    case = [(0.48, 0.36), (0.5, 0.275), (0.56, 0.228), (0.72, 0.222), (0.8, 0.25), (0.83, 0.32), (0.82, 0.4), (0.76, 0.44), (0.62, 0.45), (0.52, 0.43)]
    rig.add(extrude_outline(case, -0.09, 0.09, "alloy", round=0.015, count=40, smooth=True))
    right = rounded_polygon([(0.505, 0.415), (0.505, 0.262), (0.545, 0.232), (0.7, 0.232), (0.772, 0.27), (0.772, 0.38), (0.735, 0.418)], 0.018, 3)
    rig.add(extrude_outline(right, -0.112, -0.088, "polished", round=0.007))
    rig.add(box(v(0.585, -0.1128, 0.338), (0.15, 0.004, 0.006), "chrome", bevel=0.0018))
    rig.add(box(v(0.585, -0.1124, 0.331), (0.15, 0.003, 0.0025), "engine_black"))
    rig.add(box(v(0.56, -0.1124, 0.262), (0.09, 0.003, 0.0025), "engine_black"))
    hub = v(0.7, -0.112, 0.31)
    rig.add(cover(hub, 0.077, 0.026, "polished", axis=(0, -1, 0), dome=0.55, segments=32))
    rig.add(revolve([(0.079, 0.0), (0.08, 0.004), (0.079, 0.008), (0.076, 0.008)], "chrome", origin=hub, axis=(0, -1, 0), segments=32, per=1))
    badge(rig, (0.698, 0.306), 0.114, 0.036, -0.1395)
    for a in (40, 105, 170, 235):
        t = math.radians(a)
        rig.add(disc(hub + v(math.cos(t) * 0.088, -0.0015, math.sin(t) * 0.088), (0, 1, 0), 0.0055, 0.006, "chrome", segments=6))
    rig.add(cover(v(0.785, -0.09, 0.39), 0.028, 0.012, "polished", axis=(0, -1, 0), dome=0.6, segments=14))
    rig.add(sweep([v(0.785, -0.1, 0.4), v(0.8, -0.08, 0.5), v(0.75, -0.06, 0.6)], 0.0035, "rubber", segments=5, per=3))
    rig.add(revolve([(0.0, 0.0), (0.03, 0.0), (0.032, 0.012), (0.024, 0.022), (0.0, 0.024)], "engine_black", origin=v(0.905, -0.035, 0.545), axis=(1, -0.4, 0.1), segments=16, per=1))
    rig.add(rod(v(0.522, -0.112, 0.298), v(0.522, -0.142, 0.298), 0.013, "polished", segments=10))
    rig.add(sweep([v(0.522, -0.142, 0.298), v(0.5, -0.147, 0.37), v(0.512, -0.15, 0.448)], [0.009, 0.0075, 0.007], "chrome", segments=8, per=3))
    rig.add(revolve([(0.0, 0.0), (0.011, 0.0), (0.012, 0.01), (0.012, 0.062), (0.009, 0.07), (0.0, 0.07)], "rubber", origin=v(0.508, -0.15, 0.442), axis=(1, 0, 0.42), segments=10, per=1))
    left = rounded_polygon([(0.558, 0.392), (0.548, 0.286), (0.585, 0.252), (0.765, 0.25), (0.805, 0.29), (0.805, 0.372), (0.775, 0.398)], 0.02, 3)
    rig.add(extrude_outline(left, 0.088, 0.108, "alloy", round=0.007))
    inner = rounded_polygon([(0.59, 0.376), (0.584, 0.296), (0.605, 0.272), (0.76, 0.27), (0.785, 0.296), (0.785, 0.36), (0.765, 0.38)], 0.018, 3)
    rig.add(extrude_outline(inner, 0.1, 0.116, "polished", round=0.005))
    rig.add(box(v(0.685, 0.1165, 0.328), (0.17, 0.003, 0.004), "chrome", bevel=0.0012))
    sprocket_cover = rounded_polygon([(0.49, 0.385), (0.48, 0.3), (0.51, 0.262), (0.575, 0.258), (0.575, 0.392)], 0.018, 3)
    rig.add(extrude_outline(sprocket_cover, 0.078, 0.1, GLOSS, round=0.006))
    tilt = math.radians(20)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    fwd = v(math.cos(tilt), 0, -math.sin(tilt))
    base = v(0.68, 0, 0.4)
    rig.add(finned(base, axis, 0.11, (0.04, 0.036), (0.08, 0.068), 8, "alloy", "fin_edge", shape="square", corner=0.14, pitch_ratio=0.36, count=16))
    top = base + axis * 0.11
    rotation = Matrix.Rotation(tilt, 3, "Y")
    rig.add(box(top + axis * 0.015, (0.172, 0.142, 0.03), "polished", rotation=rotation, bevel=0.006))
    rig.add(box(top + axis * 0.0015, (0.15, 0.12, 0.004), "engine_black", rotation=rotation))
    for k in (-1, 1):
        rig.add(box(top + axis * 0.031 + fwd * (k * 0.045), (0.012, 0.13, 0.003), "alloy", rotation=rotation, bevel=0.001))
    plug = top + axis * 0.03 + fwd * 0.03
    lead = (axis + fwd * 0.7).normalized()
    rig.add(rod(plug - lead * 0.004, plug + lead * 0.012, 0.0075, "steel", segments=8))
    rig.add(revolve([(0.0, 0.0), (0.012, 0.0), (0.013, 0.012), (0.011, 0.036), (0.0075, 0.042), (0.0, 0.042)], "rubber", origin=plug + lead * 0.01, axis=lead, segments=10, per=1))
    cap_end = plug + lead * 0.05
    rig.add(sweep([cap_end, cap_end + v(0.0, 0.01, 0.035), v(0.75, 0.02, 0.62), v(0.64, 0.02, 0.6)], 0.0045, "rubber", segments=6, per=3))
    rig.add(sweep([base + v(-0.06, 0, 0.06), v(0.56, 0, 0.5), v(0.5, 0, 0.52)], 0.025, "rubber", segments=12, per=2))
    rig.add(revolve([(0.0, 0.0), (0.026, 0.0), (0.028, 0.06), (0.022, 0.07), (0.0, 0.07)], "alloy", origin=v(0.585, 0, 0.495), axis=(-1, 0, 0.15), segments=16, per=1))
    rig.add(box(v(0.37, 0, 0.53), (0.22, 0.17, 0.13), GLOSS, bevel=0.02))
    rig.add(box(v(0.39, 0, 0.405), (0.17, 0.15, 0.1), GLOSS, bevel=0.012))
    rig.add(sweep([v(0.86, 0.02, 0.62), v(0.9, 0.05, 0.72), v(0.94, 0.04, 0.8)], 0.004, "rubber", segments=6, per=3))
    return base + axis * 0.035 + fwd * 0.08


def side_panels(rig):
    corners = [(0.19, 0.615), (0.49, 0.62), (0.49, 0.458), (0.4, 0.47), (0.21, 0.545)]
    shape = rounded_polygon(corners, 0.022, 4)
    rig.add(extrude_outline(shape, 0.104, 0.128, "body", round=0.009, steps=2), mirror=True)
    surface = flat(0.128)
    lettering(rig, "RX100", (0.37, 0.556), 0.13, 0.034, surface, BADGE, lift=0.0004, depth=0.0016, slant=0.18, bold=0.03, rim=0.0022)
    for side in (-1, 1):
        for z in (0.551, 0.561):
            rig.add(decal([(0.235, z - 0.0018), (0.292, z - 0.0018), (0.292, z + 0.0018), (0.235, z + 0.0018)], surface, side, BADGE, lift=0.0, count=8, smooth=False))
            rig.add(decal([(0.45, z - 0.0018), (0.482, z - 0.0018), (0.482, z + 0.0018), (0.45, z + 0.0018)], surface, side, BADGE, lift=0.0, count=8, smooth=False))
    louvre = rounded_polygon([(0.49, 0.605), (0.56, 0.605), (0.555, 0.462), (0.49, 0.462)], 0.01, 2)
    rig.add(extrude_outline(louvre, 0.098, 0.118, GLOSS, round=0.004), mirror=True)
    for k in range(7):
        z = 0.473 + k * 0.02
        rig.add(box(v(0.523, 0.119, z), (0.06, 0.006, 0.008), "chrome", bevel=0.002), mirror=True)


def exhaust(rig, port):
    header = [port, port + v(0.03, -0.012, -0.02), v(0.845, -0.03, 0.36), v(0.858, -0.042, 0.27), v(0.82, -0.056, 0.205), v(0.76, -0.068, 0.186), v(0.62, -0.085, 0.184), v(0.53, -0.095, 0.187)]
    rig.add(sweep(header, 0.0215, "chrome", segments=12, per=4))
    rig.add(revolve([(0.0, -0.004), (0.028, -0.004), (0.03, 0.012), (0.023, 0.022), (0.0, 0.022)], "alloy", origin=port, axis=v(1, 0, -0.36), segments=14, per=1))
    start = v(0.535, -0.095, 0.187)
    end = v(-0.32, -0.13, 0.217)
    rig.add(muffler(start, end, [(0.0, 0.0215), (0.025, 0.023), (0.075, 0.035), (0.1, 0.038), (0.9, 0.038), (0.95, 0.035), (0.985, 0.026), (1.0, 0.017)], "chrome", end_cap="polished", segments=22, per=2))
    rig.add(revolve([(0.0225, -0.004), (0.0245, 0.0), (0.0245, 0.008), (0.0225, 0.012)], "polished", origin=start + (end - start).normalized() * 0.012, axis=end - start, segments=16, per=1))
    rig.add(rod(end, end + (end - start).normalized() * 0.018, 0.009, "steel", segments=10))
    rig.add(box(v(0.05, -0.12, 0.22), (0.04, 0.04, 0.012), "chrome", bevel=0.004))
    rig.add(sweep([v(0.05, -0.11, 0.225), v(0.06, -0.1, 0.31)], 0.006, "frame_black", segments=6, per=1))


def forks(rig, steer):
    axle = rig.front_axle
    for side in (-1, 1):
        off = v(0, side * FORK_HALF, 0)
        top = steer.leg(0.88) + off
        rig.add(fork_leg(top, axle + off, stanchion=0.0165, slider=0.025, slider_len=0.285, upper="chrome", lower="polished", seal="rubber", cap="chrome", segments=14, lug=0.028))
        rig.add(sweep([steer.leg(0.875) + off, steer.leg(0.705) + off], [0.025, 0.024], "chrome", segments=16, per=1))
        rig.add(revolve([(0.024, 0.0), (0.026, 0.004), (0.025, 0.01), (0.017, 0.013)], "chrome", origin=steer.leg(0.705) + off, axis=-steer.direction, segments=16, per=1))
        low = axle + off + steer.direction * 0.272
        high = steer.leg(0.7) + off
        length = (high - low).length
        folds = 11
        profile = [(0.019, 0.0), (0.026, 0.006)]
        for k in range(folds):
            t = 0.012 + (length - 0.03) * (k + 0.5) / folds
            profile += [(0.0285, t), (0.0225, t + (length - 0.03) * 0.5 / folds)]
        profile += [(0.024, length - 0.008), (0.019, length)]
        rig.add(revolve(profile, "rubber", origin=low, axis=steer.direction, segments=12, per=1))
    rotation = Matrix.Rotation(math.radians(-RAKE), 3, "Y")
    for z, material in ((0.875, "chrome"), (0.655, "frame_black")):
        middle = steer.at_height(z).lerp(steer.leg(z), 0.5)
        rig.add(box(middle, (0.07, 2 * FORK_HALF + 0.055, 0.022), material, rotation=rotation, bevel=0.008))
    rig.add(sweep([axle + v(0, -FORK_HALF - 0.03, 0), axle + v(0, FORK_HALF + 0.03, 0)], 0.008, "chrome", segments=8, per=1))
    rig.add(sweep([axle + v(0.02, -0.06, 0.07), steer.leg(0.5) + v(-0.02, -0.1, 0), steer.leg(0.8) + v(-0.04, -0.11, 0), v(0.88, -0.24, 0.97)], 0.004, "rubber", segments=6, per=4))
    rig.add(box(axle + v(0.05, -0.058, 0.03), (0.07, 0.008, 0.016), "alloy", rotation=Matrix.Rotation(math.radians(-25), 3, "Y"), bevel=0.003))
    up = steer.direction
    out = v(up.z, 0, -up.x)
    board = steer.leg(0.71) + out * 0.052
    rig.add(plate(rounded_polygon([(-0.096, -0.062), (0.096, -0.062), (0.096, 0.034), (-0.096, 0.034)], 0.008, 2), GLOSS, origin=board, u=(0, 1, 0), w=up, depth=0.007, round=0.002))
    rig.add(plate([(-0.088, -0.056), (0.088, -0.056), (0.088, 0.008), (-0.088, 0.008)], "plate", origin=board + out * 0.0015, u=(0, 1, 0), w=up, depth=0.002))
    for side in (-1, 1):
        rig.add(rod(board + v(0, side * 0.06, 0) - out * 0.006, steer.leg(0.71) + v(0, side * FORK_HALF, 0), 0.006, "engine_black", segments=6))
    bm = text_mesh("YAMAHA", 0.09, 0.016, BADGE, 0.0012, 0.02)
    for p in bm.verts:
        a, b, e = p.co
        p.co = board + v(0, a, 0) + up * (0.021 + b) + out * (0.0012 + e)
    rig.add(bm)


def lamp(rig, steer):
    body, lens = headlamp(LAMP, (1, 0, 0), 0.07, depth=0.075, shell=GLOSS, bezel="chrome", lens="lens_head", segments=28)
    rig.add(body)
    rig.headlight(lens)
    rig.add(revolve([(0.058, 0.004), (0.06, 0.009), (0.0, 0.01)], "polished", origin=LAMP, axis=(1, 0, 0), segments=24, per=1))
    for side in (-1, 1):
        ear = steer.leg(0.79) + v(0, side * (FORK_HALF + 0.024), 0)
        mount = LAMP + v(-0.035, side * 0.072, 0)
        rig.add(sweep([ear, ear.lerp(mount, 0.5) + v(0.01, side * 0.004, 0.01), mount], 0.008, "chrome", segments=8, per=2))
        rig.add(disc(mount, (0, side, 0), 0.012, 0.006, "chrome", segments=10))
        stalk = mount + v(0.0, side * 0.006, 0.0)
        tip = LAMP + v(-0.012, side * 0.142, -0.004)
        rig.add(sweep([stalk, stalk.lerp(tip, 0.5) + v(-0.02, 0, 0), tip + v(-0.05, 0, 0)], 0.007, "chrome", segments=8, per=2))
        blinker(rig, tip, (1, 0, 0))
    pod = steer.at_height(0.935) + v(0.06, 0, 0.0)
    tiltback = Matrix.Rotation(math.radians(-35), 3, "Y")
    face = (tiltback @ v(0, 0, 1)).normalized()
    ahead = (tiltback @ v(1, 0, 0)).normalized()
    main = pod + v(0, 0.022, 0)
    rig.add(box(main, (0.092, 0.118, 0.07), GLOSS, rotation=tiltback, bevel=0.007))
    rig.add(box(pod + v(-0.004, -0.066, -0.012), (0.07, 0.05, 0.06), GLOSS, rotation=tiltback, bevel=0.006))
    centre = main + face * 0.035
    rig.add(box(centre, (0.078, 0.1, 0.004), "chrome", rotation=tiltback, bevel=0.0015))
    rig.add(box(centre + face * 0.0015, (0.07, 0.092, 0.004), "gauge", rotation=tiltback))
    dial = centre + ahead * 0.01 + face * 0.0035
    rig.add(disc(dial, face, 0.03, 0.002, DIAL, segments=24))
    rig.add(disc(dial + face * 0.001, face, 0.024, 0.002, "gauge", segments=20))
    rig.add(box(dial + face * 0.002 + ahead * 0.008 + v(0, 0.006, 0), (0.022, 0.003, 0.002), "lens_ember", rotation=tiltback @ Matrix.Rotation(math.radians(40), 3, "Z")))
    for k, mat in enumerate((LAMP_GREEN, LAMP_BLUE, "lens_amber", "lens_ember")):
        rig.add(disc(centre - ahead * 0.026 + v(0, -0.027 + 0.018 * k, 0) + face * 0.003, face, 0.0055, 0.003, mat, segments=8))
    rig.add(sweep([pod + v(-0.02, 0.03, -0.03), steer.at_height(0.86) + v(0.05, 0.02, 0), v(1.0, 0.04, 0.72)], 0.004, "rubber", segments=6, per=3))


def controls(rig, steer):
    clamp = steer.at_height(0.875) + v(0.005, 0, 0.03)
    for side in (-1, 1):
        rig.add(box(clamp + v(0.0, side * 0.035, 0.0), (0.03, 0.025, 0.028), "chrome", bevel=0.006))
    half = [(0.0, 0.0, 0.0), (0.0, 0.07, 0.006), (-0.03, 0.15, 0.03), (-0.095, 0.205, 0.042), (-0.155, 0.245, 0.044), (-0.18, 0.365, 0.042)]
    path = [v(clamp.x + x, -y, clamp.z + z) for x, y, z in reversed(half[1:])] + [v(clamp.x + x, y, clamp.z + z) for x, y, z in half]
    rig.add(sweep(path, 0.011, "chrome", segments=10, per=3))
    grips = []
    for side in (-1, 1):
        inner = v(clamp.x + half[4][0], side * 0.258, clamp.z + half[4][2])
        outer = v(clamp.x + half[5][0], side * 0.37, clamp.z + half[5][2])
        rig.add(grip(inner, outer, radius=0.0165, material="rubber", end="chrome"))
        grips.append(inner.lerp(outer, 0.52))
        cube = inner + v(0.0, -side * 0.024, 0.0)
        rig.add(box(cube, (0.04, 0.03, 0.042), "trim_black", bevel=0.008))
        pivot = inner + v(0.04, -side * 0.01, 0.004)
        rig.add(box(pivot, (0.026, 0.026, 0.026), "chrome", bevel=0.006))
        rig.add(lever(pivot + v(0.008, side * 0.01, 0), v(inner.x + 0.055, side * 0.36, inner.z - 0.008), material="chrome", width=0.01))
        rig.add(mirror(inner + v(0.03, -side * 0.04, 0.02), v(inner.x - 0.005, side * 0.3, 1.04), radius=0.042, material="chrome", stalk="chrome", glass="mirror", facing=(-1, 0, 0.12)))
        rig.add(sweep([inner + v(0.03, -side * 0.03, -0.01), v(1.0, side * 0.12, 0.88), v(1.03, side * 0.06, 0.78)], 0.004, "rubber", segments=6, per=4))
    pegs = []
    for side in (-1, 1):
        peg = v(0.52, side * 0.165, 0.245)
        rig.add(sweep([peg - v(0, side * 0.085, 0), peg - v(0, side * 0.055, 0)], 0.01, "frame_black", segments=8, per=1))
        rig.add(revolve([(0.0, 0.0), (0.014, 0.0), (0.016, 0.008), (0.016, 0.075), (0.012, 0.085), (0.0, 0.085)], "rubber", origin=peg - v(0, side * 0.055, 0), axis=(0, side, 0), segments=10, per=1))
        pegs.append(peg)
        rig.add(sweep([v(0.44, side * 0.08, 0.36), v(0.48, side * 0.08, 0.28), v(0.52, side * 0.08, 0.245)], 0.011, "frame_black", segments=8, per=2))
    rig.add(sweep([v(0.48, -0.1, 0.27), v(0.56, -0.12, 0.25), v(0.64, -0.125, 0.235)], [0.007, 0.006, 0.005], "chrome", segments=8, per=2))
    rig.add(box(v(0.65, -0.127, 0.236), (0.035, 0.03, 0.01), "rubber", bevel=0.003))
    rig.add(sweep([v(0.565, 0.112, 0.292), v(0.615, 0.138, 0.288), v(0.655, 0.145, 0.296)], [0.007, 0.006, 0.005], "chrome", segments=8, per=2))
    rig.add(sweep([v(0.655, 0.125, 0.296), v(0.655, 0.168, 0.296)], 0.008, "rubber", segments=8, per=1))
    for side in (-1, 1):
        rig.add(sweep([v(0.43, side * 0.075, 0.2), v(0.34, side * 0.1, 0.16), v(0.25, side * 0.11, 0.17)], 0.01, "frame_black", segments=8, per=2))
    rig.add(sweep([v(0.25, -0.11, 0.17), v(0.25, 0.11, 0.17)], 0.008, "frame_black", segments=8, per=1))
    return grips, pegs


def tread(rig):
    rim = 18 * 0.0254 / 2
    height = 0.0635 * 0.9
    half = 0.0635 / 2
    low = 0.45 * height
    for a in (0.44, 0.56, 0.29, 0.71):
        phi = math.pi * a
        r = rim + low + 0.55 * height * math.sin(phi) - 0.0005
        y = -half * math.cos(phi)
        profile = [(r - 0.003, y - 0.0032), (r + 0.0012, y - 0.0032), (r + 0.0012, y + 0.0032), (r - 0.003, y + 0.0032)]
        rig.add(revolve(profile, "tyre", origin=rig.front_axle, axis=(0, 1, 0), segments=40, per=1), "Wheel_F")


def build():
    rig = Rig(
        WHEELBASE,
        front=dict(rim=18, width=0.0635, aspect=0.9, kind="laced", segments=40, spokes=36, cross=3, hub_width=0.045, rim_metal="chrome", spoke_metal="chrome", hub_metal="polished", drum={"side": -1, "radius": 0.072, "fins": 0, "small": 0.035}),
        rear=dict(rim=18, width=0.07, aspect=0.9, kind="laced", segments=40, knobs={"count": 46, "size": (0.005, 0.017, 0.022), "rows": (0.5, 0.31, 0.69)}, spokes=36, cross=3, hub_width=0.05, rim_metal="chrome", spoke_metal="chrome", hub_metal="polished", drum={"side": -1, "radius": 0.075, "fins": 0, "small": 0.04}, sprocket_spec={"side": 1, "teeth": 40, "radius": 0.084, "offset": 0.068}),
    )
    tread(rig)
    steer = rig.steering(RAKE, OFFSET)
    frame(rig, steer)
    swingarm(rig)
    port = engine(rig)
    exhaust(rig, port)
    tank(rig)
    seat(rig)
    grab_rail(rig)
    side_panels(rig)
    fenders(rig, steer)
    tail(rig)
    forks(rig, steer)
    lamp(rig, steer)
    grips, pegs = controls(rig, steer)
    rig.rider(v(0.24, 0, 0.778), grips, pegs, outfit="classic", helmet="open")
    return rig
