import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from bikekit import (
    LEFT,
    UP,
    Rig,
    caliper,
    chain_path,
    cover,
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
    mirror,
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
from carkit import box, slot

PAINT = "#eceef0"

WHEELBASE = 1.46
RAKE = 26.1
TRAIL = 0.117

GLOSS_BLACK = register_material("bear650_gloss_black", "#0e0f10", roughness=0.32, metallic=0.2)
FRAME = register_material("bear650_frame", "#121314", roughness=0.55, metallic=0.2)
ORANGE = register_material("bear650_orange", "#f0661c", roughness=0.78, metallic=0.0)
STRIPE_BLUE = register_material("bear650_stripe_blue", "#1f3f9c", roughness=0.75, metallic=0.0)
STRIPE_SKY = register_material("bear650_stripe_sky", "#9cc3e6", roughness=0.75, metallic=0.0)
STRIPE_RED = register_material("bear650_stripe_red", "#c4242a", roughness=0.75, metallic=0.0)
BADGE_CREAM = register_material("bear650_badge_cream", "#f3efe4", roughness=0.55, metallic=0.0)
BADGE_INK = register_material("bear650_badge_ink", "#2a1b17", roughness=0.5, metallic=0.0)
SEAT = register_material("bear650_seat", "#2c4676", roughness=0.86, metallic=0.0)
SEAT_DEEP = register_material("bear650_seat_deep", "#1e3157", roughness=0.9, metallic=0.0)
PIPING = register_material("bear650_piping", "#e9ebee", roughness=0.5, metallic=0.0)
CASE = register_material("bear650_case", "#18191a", roughness=0.45, metallic=0.35)
CASE_RELIEF = register_material("bear650_case_relief", "#34373a", roughness=0.25, metallic=0.6)
FIN_EDGE = register_material("bear650_fin_edge", "#b3b7ba", roughness=0.3, metallic=0.9)
FIN_DULL = register_material("bear650_fin_dull", "#55595c", roughness=0.4, metallic=0.75)
FIN_ROOT = register_material("bear650_fin_root", "#0f1011", roughness=0.6, metallic=0.2)
STAINLESS = register_material("bear650_stainless", "#a9a49b", roughness=0.3, metallic=0.95)
MUFFLER = register_material("bear650_muffler", "#151617", roughness=0.55, metallic=0.25)
SHIELD = register_material("bear650_shield", "#232426", roughness=0.4, metallic=0.4)
GUARD = register_material("bear650_guard", "#26282a", roughness=0.62, metallic=0.3)
RIM = register_material("bear650_rim", "#101112", roughness=0.3, metallic=0.55)
RIM_STRIPE = register_material("bear650_rim_stripe", "#e8481f", roughness=0.3, metallic=0.1)
SPOKE = register_material("bear650_spoke", "#b9bcbe", roughness=0.28, metallic=0.95)
HUB = register_material("bear650_hub", "#1a1b1c", roughness=0.4, metallic=0.45)
ROTOR = register_material("bear650_rotor", "#3c4044", roughness=0.6, metallic=0.55)
FORK_INNER = register_material("bear650_fork_inner", "#8a8d90", roughness=0.3, metallic=0.6)
FORK_FOOT = register_material("bear650_fork_foot", "#5c5f62", roughness=0.4, metallic=0.55)
LETTER_BLUE = register_material("bear650_letter_blue", "#22409a", roughness=0.5, metallic=0.0)
TYRE_TEXT = register_material("bear650_tyre_text", "#7a7d80", roughness=0.85, metallic=0.0)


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


TANK_START = 0.566
TANK_END = 1.113
TANK_TOP = [(0.566, 0.83), (0.582, 0.868), (0.62, 0.902), (0.697, 0.941), (0.78, 0.962), (0.854, 0.975), (0.96, 0.982), (1.03, 0.976), (1.075, 0.958), (1.1, 0.925), (1.113, 0.87)]
TANK_BOTTOM = [(0.566, 0.795), (0.585, 0.776), (0.7, 0.766), (0.8, 0.764), (0.95, 0.771), (1.04, 0.784), (1.09, 0.8), (1.113, 0.83)]
TANK_HALF = [(0.566, 0.05), (0.585, 0.088), (0.64, 0.112), (0.74, 0.132), (0.86, 0.148), (0.95, 0.15), (1.02, 0.14), (1.07, 0.116), (1.1, 0.082), (1.113, 0.035)]


def tank_section(x, count=32):
    top = interp(TANK_TOP, x)
    bottom = interp(TANK_BOTTOM, x)
    half = interp(TANK_HALF, x)
    mid = bottom + (top - bottom) * 0.4
    recess = smooth(0.6, 0.68, x) * (1 - smooth(0.8, 0.88, x)) * 0.026
    points = []
    for p in ellipse(half, top - mid, mid - bottom, n=2.6, count=count):
        h = (p.y + (mid - bottom)) / (top - bottom)
        dent = recess * math.exp(-((h - 0.45) / 0.26) ** 2)
        tuck = 1 - 0.3 * smooth(0.25, 0.0, h)
        y = p.x * tuck
        if abs(y) > 1e-6:
            y = math.copysign(max(abs(y) - dent, abs(y) * 0.4), y)
        points.append(Vector((y, p.y + mid)))
    return points


def tank_y(x, z):
    top = interp(TANK_TOP, x)
    bottom = interp(TANK_BOTTOM, x)
    half = interp(TANK_HALF, x)
    mid = bottom + (top - bottom) * 0.4
    up = top - mid
    down = mid - bottom
    dz = z - mid
    r = min(abs(dz) / (up if dz >= 0 else down), 0.999)
    width = half * (1 - r**2.6) ** (1 / 2.6)
    h = (dz + down) / (top - bottom)
    recess = smooth(0.6, 0.68, x) * (1 - smooth(0.8, 0.88, x)) * 0.026
    dent = recess * math.exp(-((h - 0.45) / 0.26) ** 2)
    y = width * (1 - 0.3 * smooth(0.25, 0.0, h))
    return max(y - dent, y * 0.4)


def sheet(grid, material, outward):
    bm = bmesh.new()
    verts = [[bm.verts.new(p) for p in row] for row in grid]
    index = slot(material)
    for i in range(len(grid) - 1):
        for j in range(len(grid[0]) - 1):
            quad = [verts[i][j], verts[i + 1][j], verts[i + 1][j + 1], verts[i][j + 1]]
            normal = (quad[1].co - quad[0].co).cross(quad[3].co - quad[0].co)
            if normal.dot(outward) < 0:
                quad.reverse()
            face = bm.faces.new(quad)
            face.material_index = index
    return bm


def text_mesh(body, size, material, shear=0.0, bold=0.0, spacing=1.0, line=1.0, resolution=2):
    curve = bpy.data.curves.new("bear650_text", "FONT")
    curve.body = body
    curve.size = size
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.space_character = spacing
    curve.space_line = line
    curve.shear = shear
    curve.offset = bold
    curve.resolution_u = resolution
    holder = bpy.data.objects.new("bear650_text", curve)
    bpy.context.scene.collection.objects.link(holder)
    evaluated = holder.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = bpy.data.meshes.new_from_object(evaluated)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bpy.data.objects.remove(holder)
    bpy.data.curves.remove(curve)
    bpy.data.meshes.remove(mesh)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    xs = [vert.co.x for vert in bm.verts]
    ys = [vert.co.y for vert in bm.verts]
    cx = (min(xs) + max(xs)) / 2
    cy = (min(ys) + max(ys)) / 2
    for vert in bm.verts:
        vert.co.x -= cx
        vert.co.y -= cy
    index = slot(material)
    for face in bm.faces:
        face.material_index = index
    return bm, max(xs) - min(xs), max(ys) - min(ys)


def fitted_text(body, width, material, height=None, **options):
    bm, w, h = text_mesh(body, 1.0, material, **options)
    sx = width / w
    sz = height / h if height else sx
    for vert in bm.verts:
        vert.co.x *= sx
        vert.co.y *= sz
    return bm


def wrap(bm, mapper):
    for vert in bm.verts:
        vert.co = mapper(vert.co.x, vert.co.y)
    bm.normal_update()
    return bm


def tank_patch(x0, x1, low, high, side, lift, material, columns=20, rows=6):
    grid = []
    for j in range(rows + 1):
        s = j / rows
        row = []
        for k in range(columns + 1):
            x = x0 + (x1 - x0) * k / columns
            top = interp(TANK_TOP, x) - 0.006
            bottom = interp(TANK_BOTTOM, x) + 0.006
            z0 = min(max(low(x), bottom), top)
            z1 = min(max(high(x), bottom), top)
            z = z1 + (z0 - z1) * s
            row.append(v(x, side * (tank_y(x, z) + lift), z))
        grid.append(row)
    return sheet(grid, material, v(0, side, 0))


def tank_text(body, cx, cz, width, side, lift, material, **options):
    bm = fitted_text(body, width, material, **options)
    direction = 1 if side < 0 else -1
    return wrap(bm, lambda tx, tz: v(cx + direction * tx, side * (tank_y(cx + direction * tx, cz + tz) + lift), cz + tz))


def build_tank(rig):
    stations = [TANK_START + (TANK_END - TANK_START) * (k / 17) for k in range(18)]
    rings = [[v(x, p.x, p.y) for p in tank_section(x)] for x in stations]
    rig.add(loft(rings, "body", along=2))
    cap = v(0.92, 0, interp(TANK_TOP, 0.92) - 0.006)
    rig.add(revolve([(0.0, -0.01), (0.037, -0.01), (0.037, 0.006), (0.034, 0.013), (0.026, 0.017), (0.0, 0.018)], "chrome", origin=cap, axis=(0.02, 0, 1), segments=22, per=1))
    rig.add(disc(cap + v(0, 0, 0.019), (0, 0, 1), 0.011, 0.004, "chrome", segments=10))

    def crest(x):
        return interp(TANK_TOP, x) - 0.014

    edge = 0.8865

    def orange_low(x):
        return edge + (crest(0.7) - 0.002 - edge) * smooth(0.87, 0.7, x) ** 0.8

    for side in (-1, 1):
        rig.add(tank_patch(0.7, 1.094, orange_low, crest, side, 0.0028, ORANGE, columns=26, rows=7))
        rig.add(tank_patch(0.868, 1.098, lambda x: 0.8815, lambda x: 0.8848, side, 0.0028, STRIPE_RED, columns=12, rows=1))
        rig.add(tank_patch(0.868, 1.1, lambda x: 0.859, lambda x: 0.8795, side, 0.0028, STRIPE_BLUE, columns=12, rows=2))
        rig.add(tank_patch(0.868, 1.1, lambda x: 0.842, lambda x: 0.851, side, 0.0028, STRIPE_SKY, columns=12, rows=1))
        rig.add(tank_patch(0.926, 0.99, lambda x: 0.8855, lambda x: 0.9125, side, 0.0042, BADGE_INK, columns=6, rows=2))
        rig.add(tank_patch(0.911, 1.006, lambda x: 0.8625, lambda x: 0.8885, side, 0.0042, BADGE_INK, columns=8, rows=2))
        rig.add(tank_patch(0.9285, 0.9875, lambda x: 0.8875, lambda x: 0.9105, side, 0.0052, BADGE_CREAM, columns=6, rows=2))
        rig.add(tank_patch(0.9135, 1.0035, lambda x: 0.8645, lambda x: 0.8865, side, 0.0052, BADGE_CREAM, columns=8, rows=2))
        rig.add(tank_text("ROYAL", 0.958, 0.899, 0.054, side, 0.0064, BADGE_INK, height=0.0165, bold=0.05))
        rig.add(tank_text("ENFIELD", 0.9585, 0.8755, 0.083, side, 0.0064, BADGE_INK, height=0.017, bold=0.05))


def build_seat(rig):
    def top(x):
        return interp([(-0.07, 0.852), (-0.06, 0.884), (-0.04, 0.9), (-0.005, 0.906), (0.08, 0.902), (0.19, 0.893), (0.3, 0.889), (0.45, 0.88), (0.53, 0.868), (0.585, 0.85)], x)

    def half(x):
        return interp([(-0.07, 0.07), (-0.055, 0.118), (-0.03, 0.13), (0.15, 0.135), (0.35, 0.138), (0.47, 0.13), (0.55, 0.1), (0.585, 0.07)], x)

    def base(x):
        return interp([(-0.07, 0.785), (0.2, 0.775), (0.5, 0.775), (0.585, 0.8)], x)

    xs = [-0.07, -0.064, -0.055] + [-0.04 + (0.585 + 0.04) * k / 14 for k in range(15)]
    rings = []
    for x in xs:
        t = top(x)
        hw = half(x)
        b = base(x)
        up = min(0.04, (t - b) * 0.45)
        mid = t - up
        rings.append(ring(v(x, 0, mid), LEFT, UP, ellipse(hw, up, mid - b, n=4.2, count=24)))
    rig.add(loft(rings, SEAT, along=1))
    edge_xs = [-0.045 + (0.55 + 0.045) * k / 12 for k in range(13)]
    right_edge = [v(x, -half(x) * 0.97, top(x) - 0.01) for x in edge_xs]
    left_edge = [v(x, half(x) * 0.97, top(x) - 0.01) for x in reversed(edge_xs)]
    rear_mid = v(-0.062, 0.0, top(-0.062) - 0.004)
    front_mid = v(0.58, 0.0, top(0.58) - 0.004)
    loop_points = right_edge + [front_mid] + left_edge + [rear_mid, right_edge[0]]
    rig.add(sweep(loop_points, 0.0032, PIPING, segments=5, per=2))
    for k in range(9):
        x = 0.235 + 0.037 * k
        hw = half(x) * 0.93
        points = [v(x, yy, top(x) + 0.0006 - 0.02 * (abs(yy) / hw) ** 6) for yy in (-hw, -hw * 0.5, 0.0, hw * 0.5, hw)]
        rig.add(sweep(points, 0.0032, SEAT_DEEP, segments=4, per=1))
    strap_x = 0.2
    hw = half(strap_x)
    strap = [v(strap_x, -hw - 0.004, base(strap_x) + 0.01), v(strap_x, -hw - 0.004, top(strap_x) - 0.02), v(strap_x, -hw * 0.6, top(strap_x) + 0.003), v(strap_x, 0, top(strap_x) + 0.004), v(strap_x, hw * 0.6, top(strap_x) + 0.003), v(strap_x, hw + 0.004, top(strap_x) - 0.02), v(strap_x, hw + 0.004, base(strap_x) + 0.01)]
    rig.add(loft_path(strap, rounded_rect(0.022, 0.004, 0.0015, 8), SEAT_DEEP, per=2))
    return top


def build_frame(rig, steer):
    head_top = steer.at_height(0.985)
    head_low = steer.at_height(0.79)
    rig.add(sweep([head_low - steer.direction * 0.015, head_top + steer.direction * 0.01], 0.031, FRAME, per=1, segments=16))
    spine = [head_top + v(-0.015, 0, -0.035), v(0.98, 0, 0.84), v(0.78, 0, 0.775), v(0.62, 0, 0.755)]
    rig.add(sweep(spine, 0.022, FRAME, per=4))
    for side in (-1, 1):
        rail = [v(0.64, side * 0.075, 0.755), v(0.45, side * 0.09, 0.757), v(0.15, side * 0.095, 0.765), v(-0.1, side * 0.09, 0.778), v(-0.19, side * 0.07, 0.788)]
        rig.add(sweep(rail, 0.0135, FRAME, per=3, segments=10))
        rear_post = [v(0.6, side * 0.075, 0.755), v(0.56, side * 0.095, 0.6), v(0.52, side * 0.1, 0.45), v(0.505, side * 0.1, 0.33), v(0.53, side * 0.1, 0.22)]
        rig.add(sweep(rear_post, 0.019, FRAME, per=3, segments=10))
        cradle = [head_low + v(0.0, side * 0.03, -0.02), v(1.1, side * 0.065, 0.62), v(1.075, side * 0.085, 0.45), v(1.06, side * 0.09, 0.3), v(1.01, side * 0.095, 0.215), v(0.8, side * 0.1, 0.2), v(0.6, side * 0.1, 0.205), v(0.53, side * 0.1, 0.22)]
        rig.add(sweep(cradle, 0.0165, FRAME, per=3, segments=10))
        stay = [v(0.52, side * 0.1, 0.42), v(0.36, side * 0.098, 0.6), v(0.22, side * 0.095, 0.763)]
        rig.add(sweep(stay, 0.0125, FRAME, per=2))
        rig.add(side_plate([(0.47, 0.34), (0.56, 0.36), (0.56, 0.47), (0.49, 0.46)], 0.11, side, 0.008, FRAME, round=0.002))
    rig.add(sweep([v(0.53, -0.1, 0.22), v(0.53, 0.1, 0.22)], 0.015, FRAME, per=1))
    rig.add(sweep([v(0.585, -0.095, 0.6), v(0.585, 0.095, 0.6)], 0.013, FRAME, per=1))
    rig.add(sweep([v(-0.19, -0.07, 0.788), v(-0.2, 0.0, 0.79), v(-0.19, 0.07, 0.788)], 0.012, FRAME, per=2, segments=8))
    return head_top, head_low


def build_rail(rig):
    path = []
    for side in (-1, 1):
        y = 0.118
        arm = [v(0.17, side * 0.1, 0.77), v(0.08, side * y, 0.775), v(-0.02, side * y, 0.778), v(-0.052, side * y, 0.8), v(-0.062, side * 0.112, 0.86), v(-0.062, side * 0.1, 0.915), v(-0.055, side * 0.07, 0.938)]
        path.append(arm)
    hoop = path[0] + [v(-0.05, 0.0, 0.941)] + list(reversed(path[1]))
    rig.add(sweep(hoop, 0.0105, "chrome", per=3, segments=10))


def build_side_panels(rig):
    rig.add(extrude_outline([(0.15, 0.755), (0.59, 0.755), (0.56, 0.62), (0.51, 0.48), (0.4, 0.52)], -0.088, 0.088, FRAME, round=0.01))
    tri = [(0.13, 0.752), (0.59, 0.752), (0.555, 0.6), (0.515, 0.455)]
    centre = v(0.375, 0, 0.628)
    rx = 0.117
    rz = 0.09
    face = 0.13
    for side in (-1, 1):
        rig.add(side_plate(tri, 0.096, side, 0.012, GLOSS_BLACK, round=0.004))
        rings = []
        for t, scale in ((0.0, 1.0), (0.45, 0.99), (0.75, 0.965), (0.92, 0.925), (1.0, 0.87)):
            y = side * (0.108 + (face - 0.108) * t)
            rings.append(ring(v(centre.x, y, centre.z), (1, 0, 0), (0, 0, 1), ellipse(rx * scale, rz * scale, n=2.25, count=32)))
        if side < 0:
            rings = [list(reversed(r)) for r in rings]
        rig.add(loft(rings, "body"))
        rig.add(crescent(centre, rx * 0.83, rz * 0.83, 0.024, side, face))
        direction = 1 if side < 0 else -1
        y = side * (face + 0.0016)
        label = fitted_text("BEAR 650", 0.098, LETTER_BLUE, height=0.021, shear=0.18, bold=0.035)
        rig.add(wrap(label, lambda tx, tz: v(centre.x - 0.006 + direction * tx, y, 0.6 + tz)))
        small = fitted_text("ROYAL ENFIELD", 0.034, LETTER_BLUE, height=0.0055, resolution=1)
        rig.add(wrap(small, lambda tx, tz: v(centre.x - 0.026 + direction * tx, y, 0.6185 + tz)))


def crescent(centre, rx, rz, thickness, side, face):
    start = math.radians(196)
    end = math.radians(344)
    lim = -math.sin(start)
    outer = []
    inner = []
    steps = 20
    for k in range(steps + 1):
        a = start + (end - start) * k / steps
        x = centre.x + rx * math.cos(a)
        z = centre.z + rz * math.sin(a)
        weight = max(0.0, (-math.sin(a) - lim) / (1 - lim)) ** 0.85
        outer.append((x, z))
        inner.append((x, z + thickness * weight))
    points = outer + list(reversed(inner[1:-1]))
    return side_plate(points, face - 0.0006, side, 0.0016, ORANGE)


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


def superellipse_radius(dx, dz, right, up, down, left, n):
    a = dx / (right if dx >= 0 else left)
    b = dz / (up if dz >= 0 else down)
    return (abs(a) ** n + abs(b) ** n) ** (1 / n)


DOME_STEPS = ((1.0, 0.0), (1.0, 0.85), (0.985, 1.0), (0.94, 1.35), (0.84, 1.65), (0.68, 1.87), (0.45, 1.97), (0.15, 2.0))


def dome(cx, cz, extents, base, skirt, height, side, material, n=2.3, count=32):
    right, up, down, left = extents
    shape = ellipse(right, up, down, left, n=n, count=count)
    rings = []
    for scale, level in DOME_STEPS:
        h = skirt * min(level, 1.0) + height * max(0.0, level - 1.0)
        y = side * (base + h)
        rings.append([v(cx + p.x * scale, y, cz + p.y * scale) for p in shape])
    if side < 0:
        rings = [list(reversed(r)) for r in rings]
    return loft(rings, material, along=1)


def dome_height(x, z, cx, cz, extents, skirt, height, n=2.3):
    s = superellipse_radius(x - cx, z - cz, *extents, n)
    steps = list(reversed(DOME_STEPS))
    level = steps[0][1]
    for (s0, l0), (s1, l1) in zip(steps, steps[1:]):
        if s0 <= s <= s1:
            t = (s - s0) / max(s1 - s0, 1e-9)
            level = l0 + (l1 - l0) * t
            break
    else:
        if s > 1.0:
            level = 0.0
    return skirt * min(level, 1.0) + height * max(0.0, level - 1.0)


CLUTCH = (0.715, 0.372, (0.135, 0.135, 0.14, 0.16))
FRONT_COVER = (0.882, 0.335, (0.065, 0.11, 0.095, 0.06))


def build_engine(rig):
    case = [(0.545, 0.42), (0.59, 0.49), (0.68, 0.522), (0.8, 0.528), (0.9, 0.51), (0.945, 0.45), (0.952, 0.34), (0.925, 0.262), (0.85, 0.225), (0.7, 0.215), (0.6, 0.232), (0.552, 0.3)]
    rig.add(extrude_outline(case, -0.118, 0.118, CASE, round=0.02, count=40, smooth=True))
    cx, cz, extents = CLUTCH
    rig.add(dome(cx, cz, extents, 0.116, 0.03, 0.022, -1, CASE, count=36))
    fx, fz, fext = FRONT_COVER
    rig.add(dome(fx, fz, fext, 0.116, 0.016, 0.012, -1, CASE, count=24))
    shape = ellipse(*extents, n=2.3, count=14)
    for p in shape:
        x = cx + p.x * 0.96
        z = cz + p.y * 0.96
        rig.add(dot(v(x, -(0.1165 + dome_height(x, z, cx, cz, extents, 0.03, 0.022)), z), (0, -1, 0), 0.0055, FIN_EDGE, sides=6))
    for p in ellipse(*fext, n=2.3, count=7):
        x = fx + p.x * 0.93
        z = fz + p.y * 0.93
        rig.add(dot(v(x, -(0.1165 + dome_height(x, z, fx, fz, fext, 0.016, 0.012)), z), (0, -1, 0), 0.005, FIN_EDGE, sides=6))
    script = fitted_text("ROYAL\nENFIELD", 0.115, CASE_RELIEF, height=0.06, bold=0.03, line=0.9, resolution=1)
    origin = v(0.708, 0, 0.405)
    rig.add(wrap(script, lambda tx, tz: v(origin.x + tx, -(0.1175 + dome_height(origin.x + tx, origin.z + tz, cx, cz, extents, 0.03, 0.022) + 0.0012), origin.z + tz)))
    rig.add(cover(v(0.6, -0.148, 0.31), 0.022, 0.008, FIN_EDGE, axis=(0, -1, 0), dome=0.6, segments=12))
    left = [(0.6, 0.47), (0.75, 0.5), (0.87, 0.49), (0.92, 0.44), (0.93, 0.33), (0.9, 0.26), (0.82, 0.235), (0.7, 0.232), (0.63, 0.27), (0.6, 0.35)]
    rig.add(pillow(left, 0.116, 0.055, 1, CASE, count=28))
    rig.add(cover(v(0.77, 0.17, 0.35), 0.075, 0.014, CASE, axis=(0, 1, 0), dome=0.7))
    rig.add(disc(v(0.77, 0.185, 0.35), (0, 1, 0), 0.018, 0.004, FIN_EDGE, segments=12))
    sprocket_cover = [(0.52, 0.43), (0.61, 0.45), (0.635, 0.33), (0.59, 0.28), (0.52, 0.3)]
    rig.add(extrude_outline(sprocket_cover, 0.11, 0.155, CASE, round=0.012, count=24, smooth=True))
    tilt = math.radians(8)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    fore = v(math.cos(tilt), 0, -math.sin(tilt))
    base = v(0.828, 0, 0.52)
    core = (0.088, 0.122)
    fin = (0.118, 0.152)
    rig.add(finned(base, axis, 0.064, core, fin, 4, FIN_ROOT, FIN_DULL, shape="square", corner=0.22, pitch_ratio=0.42, count=16))
    head = base + axis * 0.064
    rig.add(finned(head, axis, 0.098, core, fin, 6, FIN_ROOT, FIN_EDGE, shape="square", corner=0.22, pitch_ratio=0.42, taper=0.985, count=16))
    rocker = head + axis * 0.098
    levels = ((0.0, 0.1, 0.142, 0.03), (0.006, 0.112, 0.156, 0.036), (0.026, 0.113, 0.158, 0.045), (0.044, 0.104, 0.15, 0.05), (0.057, 0.085, 0.132, 0.045), (0.065, 0.055, 0.105, 0.035))
    rig.add(loft([ring(rocker + axis * h, fore, LEFT, rounded_rect(2 * hx, 2 * hy, r, 20)) for h, hx, hy, r in levels], CASE, along=2))
    rig.add(cover(rocker + axis * 0.026 + v(0, -0.157, 0), 0.034, 0.014, FIN_EDGE, axis=(0, -1, 0), dome=0.5, segments=20))
    rig.add(cover(rocker + axis * 0.026 + v(0, 0.158, 0), 0.03, 0.006, CASE, axis=(0, 1, 0), dome=0.5, segments=16))
    for side in (-1, 1):
        for dx in (-0.06, 0.06):
            rig.add(dot(rocker + axis * 0.06 + fore * dx + v(0, side * 0.085, 0), axis, 0.0065, FIN_EDGE, sides=6))
        tb = v(0.69, side * 0.1, 0.68)
        rig.add(side_plate([(tb.x - 0.035, tb.z - 0.04), (tb.x + 0.035, tb.z - 0.04), (tb.x + 0.04, tb.z + 0.045), (tb.x - 0.035, tb.z + 0.045)], 0.085, side, 0.065, "polished", round=0.012))
        rig.add(rod(v(0.69, side * 0.09, 0.68), v(0.75, side * 0.07, 0.675), 0.022, CASE, segments=12))
        rig.add(rod(rocker + v(0.07, side * 0.05, -0.01), rocker + v(0.1, side * 0.05, 0.02), 0.008, "rubber", segments=8))
    rig.add(extrude_outline([(1.03, 0.45), (1.065, 0.45), (1.09, 0.6), (1.055, 0.6)], -0.075, 0.075, "grille", round=0.004))
    for side in (-1, 1):
        rig.add(sweep([v(1.07, side * 0.07, 0.6), v(1.0, side * 0.09, 0.66), v(0.93, side * 0.11, 0.6), v(0.92, side * 0.12, 0.5)], 0.0065, CASE, segments=6))
    rig.add(extrude_outline([(0.3, 0.5), (0.53, 0.48), (0.6, 0.6), (0.6, 0.74), (0.3, 0.74)], -0.085, 0.085, CASE, round=0.02))
    guard = [(0.79, 0.198), (0.86, 0.186), (0.99, 0.19), (1.042, 0.235), (1.062, 0.33), (1.05, 0.428), (1.0, 0.42), (0.935, 0.345), (0.865, 0.275), (0.79, 0.238)]
    rig.add(extrude_outline(guard, -0.16, 0.16, GUARD))
    for side in (-1, 1):
        for row in range(3):
            for k in range(5 - row):
                t = (k + 0.5 * row) / 4.5
                x = 0.855 + 0.17 * t + 0.035 * row
                z = 0.212 + 0.12 * t + 0.035 * row
                rig.add(dot(v(x, side * 0.1612, z), (0, side, 0), 0.0085, "grille", sides=6))
        for x, z in ((0.82, 0.215), (1.035, 0.4)):
            rig.add(dot(v(x, side * 0.1614, z), (0, side, 0), 0.0045, FIN_EDGE, sides=6))
    return head


def build_exhaust(rig):
    right = [
        v(0.958, -0.05, 0.6),
        v(1.005, -0.068, 0.578),
        v(1.036, -0.095, 0.525),
        v(1.048, -0.118, 0.43),
        v(1.04, -0.125, 0.33),
        v(1.0, -0.12, 0.25),
        v(0.92, -0.108, 0.212),
        v(0.8, -0.1, 0.205),
    ]
    left = [
        v(0.958, 0.05, 0.6),
        v(0.99, 0.052, 0.572),
        v(0.995, 0.02, 0.5),
        v(0.985, -0.025, 0.42),
        v(0.98, -0.05, 0.33),
        v(0.955, -0.068, 0.25),
        v(0.89, -0.074, 0.207),
        v(0.8, -0.07, 0.2),
    ]
    rig.add(sweep(right, 0.0195, STAINLESS, segments=10, per=3))
    rig.add(sweep(left, 0.0195, STAINLESS, segments=10, per=3))
    collector = [v(0.82, -0.085, 0.205), v(0.7, -0.095, 0.208), v(0.58, -0.11, 0.215), v(0.47, -0.14, 0.24), v(0.4, -0.158, 0.262)]
    rig.add(sweep(collector, [0.03, 0.03, 0.028, 0.026, 0.026], STAINLESS, segments=14, per=3))
    start = v(0.41, -0.16, 0.258)
    end = v(-0.055, -0.175, 0.455)
    direction = (end - start).normalized()
    rig.add(muffler(start, end, [(0.0, 0.026), (0.1, 0.036), (0.3, 0.056), (0.85, 0.061), (0.95, 0.06), (1.0, 0.051)], MUFFLER, end_cap=MUFFLER, segments=22, per=2))
    rig.add(disc(end + direction * 0.002, direction, 0.03, 0.006, STAINLESS, segments=16))
    rig.add(disc(end + direction * 0.004, direction, 0.022, 0.004, "grille", segments=16))
    lateral = v(0, 1, 0)
    normal = direction.cross(lateral).normalized()
    if normal.z < 0:
        normal = -normal
    outward = v(0, -1, 0) - direction * v(0, -1, 0).dot(direction)
    outward.normalize()
    grid = []
    for i in range(9):
        t = 0.3 + 0.42 * i / 8
        centre = start.lerp(end, t)
        row = []
        for j in range(7):
            a = math.radians(-60 + 130 * j / 6)
            row.append(centre + (normal * math.cos(a) + outward * math.sin(a)) * 0.068)
        grid.append(row)
    rig.add(shell(grid, 0.003, SHIELD))
    for i in range(7):
        for j in range(4):
            t = 0.33 + 0.36 * (i + 0.5 * (j % 2)) / 6
            a = math.radians(-35 + 30 * j)
            p = start.lerp(end, t) + (normal * math.cos(a) + outward * math.sin(a)) * 0.0685
            rig.add(dot(p, normal * math.cos(a) + outward * math.sin(a), 0.0055, "grille", sides=6))
    for t in (0.4, 0.66):
        p = start.lerp(end, t)
        rig.add(rod(p + v(0, 0.04, 0.03), p + v(0, 0.075, 0.05), 0.008, FRAME, segments=6))


def build_fork(rig, steer):
    top_z = 0.995
    low_z = 0.79
    d = steer.direction
    for side in (-1, 1):
        y = side * 0.1
        top = steer.leg(top_z) + v(0, y, 0)
        axle = rig.front_axle + v(0, y, 0)
        joint = steer.leg(0.64) + v(0, y, 0)
        rig.add(revolve([(0.0, 0.0), (0.024, 0.0), (0.03, 0.012), (0.0305, 0.05), (0.03, (top - joint).length - 0.01), (0.026, (top - joint).length + 0.012), (0.0, (top - joint).length + 0.014)], GLOSS_BLACK, origin=joint, axis=d, segments=18, per=1))
        rig.add(rod(axle + d * 0.03, joint + d * 0.01, 0.0215, FORK_INNER, segments=16, caps=False))
        rig.add(revolve([(0.0, -0.03), (0.026, -0.03), (0.03, 0.0), (0.026, 0.05), (0.023, 0.07), (0.0, 0.07)], FORK_FOOT, origin=axle, axis=d, segments=14, per=1))
        rig.add(revolve([(0.0217, 0.0), (0.032, 0.0), (0.032, 0.012), (0.0217, 0.016)], "rubber", origin=joint - d * 0.004, axis=d, segments=16))
        reflector = steer.leg(0.68) + v(0.008, y + side * 0.029, 0)
        rig.add(loft_path([reflector - d * 0.022, reflector + d * 0.022], rounded_rect(0.014, 0.006, 0.002, 10), "lens_amber", per=1, up=LEFT))
        rig.add(rod(axle - LEFT * side * 0.0, axle + v(0, side * 0.028, 0), 0.012, "polished", segments=10))
    for z, t in ((top_z, 0.03), (low_z, 0.032)):
        centre = steer.leg(z).lerp(steer.at_height(z), 0.5)
        rig.add(triple_clamp(centre, steer.direction, 0.1, FRAME, thickness=t, radius=0.032, stem=0.03))
    rig.add(caliper(rig.front_axle, 0.16, -0.078, angle=150, span=0.09, height=0.05, width=0.052, material="caliper_black"))
    return steer.leg(top_z).lerp(steer.at_height(top_z), 0.5)


def fender_profile(width, crown, skirt, wall, count=24):
    half = width / 2
    outer = []
    for k in range(count // 2):
        t = k / (count // 2 - 1)
        a = math.pi * t
        y = half * math.cos(a)
        bump = crown * math.sin(a) ** 0.6
        drop = skirt * max(0.0, abs(math.cos(a)) - 0.72) / 0.28
        outer.append(Vector((y, bump - drop)))
    inner = [Vector((p.x * (1 - wall / half), p.y - wall)) for p in reversed(outer)]
    return outer + inner


def build_fenders(rig):
    fa = rig.front_axle
    grid = []
    for k in range(17):
        t = k / 16
        a = math.radians(74 + (152 - 74) * t)
        r = 0.355 + 0.03 * t
        row = []
        for j in range(9):
            s = (j - 4) / 4
            rr = r - 0.024 * s * s
            row.append(v(fa.x + math.cos(a) * rr, s * 0.066, fa.z + math.sin(a) * rr))
        grid.append(row)
    rig.add(shell(grid, 0.0035, "body"))
    for a, rr in ((92, 0.36), (138, 0.375)):
        p = fa + v(math.cos(math.radians(a)) * rr, 0, math.sin(math.radians(a)) * rr)
        for side in (-1, 1):
            rig.add(sweep([v(p.x, side * 0.062, p.z - 0.01), fa + v(math.cos(math.radians(a)) * 0.2, side * 0.085, math.sin(math.radians(a)) * 0.2), fa + v(-0.02, side * 0.1, 0.04)], 0.0055, FRAME, segments=6, per=2))
    path = [v(0.12, 0, 0.742), v(0.0, 0, 0.754), v(-0.11, 0, 0.758), v(-0.19, 0, 0.752), v(-0.235, 0, 0.742)]
    rig.add(loft_path(path, fender_profile(0.13, 0.012, 0.026, 0.0045, count=16), "body", per=3, up=UP))
    hanger = [v(-0.2, 0, 0.744), v(-0.26, 0, 0.738), v(-0.31, 0, 0.716), v(-0.343, 0, 0.67), v(-0.356, 0, 0.64)]
    rig.add(loft_path(hanger, [rounded_rect(0.1, 0.016, 0.005, 12), rounded_rect(0.09, 0.024, 0.007, 12), rounded_rect(0.078, 0.026, 0.007, 12), rounded_rect(0.07, 0.024, 0.007, 12), rounded_rect(0.07, 0.02, 0.006, 12)], FRAME, per=3, up=UP))
    lean = math.radians(16)
    upright = v(math.sin(lean), 0, math.cos(lean))
    centre = v(-0.37, 0, 0.598)
    back = v(-math.cos(lean), 0, math.sin(lean))
    rig.add(plate([(x * 0.09, z * 0.065) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))], FRAME, origin=centre - back * 0.003, u=(0, 1, 0), w=upright, depth=0.006, round=0.002))
    rig.add(plate([(x * 0.075, z * 0.05) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))], FRAME, origin=centre - back * 0.024, u=(0, 1, 0), w=upright, depth=0.022, round=0.004))
    rig.add(cover(centre + back * 0.003 + upright * 0.02, 0.019, 0.004, "polished", axis=back, dome=0.5, segments=16))
    rig.add(dot(centre + back * 0.0075 + upright * 0.02, back, 0.011, GLOSS_BLACK, sides=12))
    reflector = centre - upright * 0.082 + back * 0.004
    rig.add(loft_path([reflector - v(0, 0.03, 0), reflector + v(0, 0.03, 0)], rounded_rect(0.016, 0.012, 0.004, 10), FRAME, per=1, up=upright))
    rig.add(plate([(-0.026, -0.0055), (0.026, -0.0055), (0.026, 0.0055), (-0.026, 0.0055)], "lens_tail", origin=reflector + back * 0.004, u=(0, 1, 0), w=upright, depth=0.003, round=0.001))


def build_tail(rig):
    housing = v(-0.2, 0, 0.84)
    rig.add(sweep([v(-0.165, 0, 0.79), v(-0.18, 0, 0.815), v(-0.19, 0, 0.835)], 0.012, FRAME, per=2))
    facing = v(-1, 0, 0.05).normalized()
    rig.add(revolve([(0.0, -0.05), (0.025, -0.048), (0.038, -0.032), (0.042, -0.01), (0.042, 0.0)], FRAME, origin=housing, axis=facing, segments=20, per=1))
    rig.add(revolve([(0.034, 0.0), (0.044, 0.0), (0.044, 0.006), (0.036, 0.009)], "chrome", origin=housing, axis=facing, segments=20))
    rig.taillight(revolve([(0.0, 0.012), (0.02, 0.01), (0.035, 0.005), (0.036, 0.0), (0.0, 0.0)], "lens_tail", origin=housing, axis=facing, segments=20, per=1))
    for side in (-1, 1):
        rig.add(rod(v(-0.175, side * 0.02, 0.828), v(-0.175, side * 0.06, 0.832), 0.007, FRAME, segments=8))
        rig.add(indicator(v(-0.175, side * 0.055, 0.832), v(-0.185, side * 0.115, 0.836), radius=0.013, material="lens_clear", stalk=FRAME))


def build_lamps(rig, steer):
    centre = v(1.292, 0, 0.92)
    facing = Vector((1, 0, 0.02)).normalized()
    rig.add(revolve([(0.0, -0.135), (0.03, -0.134), (0.052, -0.127), (0.069, -0.115), (0.081, -0.099), (0.088, -0.078), (0.0915, -0.055), (0.092, -0.03), (0.09, -0.012)], GLOSS_BLACK, origin=centre, axis=facing, segments=28, per=1))
    rig.add(revolve([(0.083, 0.006), (0.084, -0.014), (0.094, -0.016), (0.0955, -0.004), (0.0945, 0.006), (0.089, 0.0105), (0.084, 0.009)], "chrome", origin=centre, axis=facing, segments=32, per=1))
    rig.headlight(revolve([(0.0, 0.009), (0.05, 0.008), (0.078, 0.004), (0.0835, 0.0), (0.0, 0.0)], "lens_head", origin=centre, axis=facing, segments=28, per=1))
    rig.headlight(loft_path([centre + facing * 0.0105 + v(0, -0.068, 0.0), centre + facing * 0.0105 + v(0, 0.068, 0.0)], rounded_rect(0.003, 0.011, 0.0045, 10), "lens_clear", per=1, up=UP))
    rig.add(revolve([(0.0, 0.0105), (0.02, 0.0095), (0.024, 0.004)], "lens_clear", origin=centre + v(0, 0, -0.03), axis=facing, segments=14, per=1))
    rig.add(revolve([(0.0, 0.0105), (0.02, 0.0095), (0.024, 0.004)], "lens_clear", origin=centre + v(0, 0, 0.03), axis=facing, segments=14, per=1))
    for side in (-1, 1):
        lug = steer.leg(0.9) + v(0, side * 0.1, 0)
        rig.add(sweep([lug + v(0, side * 0.03, 0), centre + v(-0.03, side * 0.094, -0.005)], 0.008, FRAME, per=1, segments=8))
        high = steer.leg(0.965) + v(0, side * 0.1, 0)
        rig.add(sweep([high + v(0.0, side * 0.03, 0.0), high + v(0.03, side * 0.05, 0.002), high + v(0.06, side * 0.07, 0.0)], 0.006, FRAME, per=2, segments=6))
        base = high + v(0.06, side * 0.07, 0.0)
        rig.add(loft_path([base, base + v(0.005, side * 0.06, 0.0), base + v(0.008, side * 0.1, 0.0)], [rounded_rect(0.014, 0.014, 0.005, 12), rounded_rect(0.02, 0.016, 0.006, 12), rounded_rect(0.018, 0.014, 0.006, 12)], "trim_black", per=2))
        rig.add(loft_path([base + v(0.008, side * 0.02, 0), base + v(0.013, side * 0.098, 0)], rounded_rect(0.009, 0.012, 0.003, 12), "lens_clear", per=1))


def build_rear(rig):
    pivot = v(0.49, 0, 0.4)
    ra = rig.rear_axle
    for side in (-1, 1):
        y = side * 0.105
        arm = [v(pivot.x, y, pivot.z), v(0.32, y, 0.38), v(0.12, y, 0.345), v(ra.x - 0.03, y, ra.z)]
        rig.add(loft_path(arm, [rounded_rect(0.028, 0.065, 0.01, 16), rounded_rect(0.028, 0.06, 0.01, 16), rounded_rect(0.028, 0.05, 0.01, 16), rounded_rect(0.026, 0.04, 0.01, 16)], FRAME, per=3, up=UP))
        rig.add(rod(ra + v(-0.035, y, 0), ra + v(0.0, y + side * 0.016, 0), 0.012, "polished", segments=8))
    rig.add(rod(v(pivot.x, -0.125, pivot.z), v(pivot.x, 0.125, pivot.z), 0.015, "polished", segments=10))
    rig.add(sweep([v(0.42, -0.105, 0.39), v(0.42, 0.105, 0.39)], 0.018, FRAME, per=1))
    for side in (-1, 1):
        lower = v(0.05, side * 0.118, 0.375)
        upper = v(0.205, side * 0.112, 0.735)
        rig.add(shock(lower, upper, body_r=0.019, spring_r=0.03, wire_r=0.0058, coils=7, spring=(0.1, 0.66), body=FRAME, spring_material=SPOKE, rod_material="chrome", eye=FRAME, reservoir={"side": (-0.55, side * 0.83, 0.0), "radius": 0.0175, "length": 0.07, "material": "brushed"}))
        axis = (upper - lower).normalized()
        top = upper - axis * 0.06 + v(-0.55, side * 0.83, 0.0) * 0.0405
        rig.add(disc(top + axis * 0.002, axis, 0.0185, 0.006, FRAME, segments=12))
        rig.add(rod(top - axis * 0.01, upper - axis * 0.045 + v(0, side * 0.012, 0), 0.007, FRAME, segments=6))
    rig.add(chain_band(ra + v(0, 0.1, 0), 0.1, v(0.575, 0.1, 0.345), 0.042, 0.1))
    rig.add(loft_path([v(0.45, 0.12, 0.415), v(0.25, 0.125, 0.4), v(0.07, 0.125, 0.37)], rounded_rect(0.01, 0.045, 0.004, 12), FRAME, per=3, up=UP))
    rig.add(caliper(ra, 0.135, -0.085, angle=108, span=0.07, height=0.042, width=0.045, material="caliper_black"))
    rig.add(sweep([ra + v(0.03, -0.085, 0.12), ra + v(0.2, -0.1, 0.07), v(0.45, -0.115, 0.38)], 0.006, FRAME, per=2, segments=6))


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


def rounded_box(centre, sx, sy, sz, material):
    rings = []
    for h in (-sz / 2, -sz / 2 + 0.006, sz / 2 - 0.006, sz / 2):
        shrink = 0.006 if abs(abs(h) - sz / 2) < 1e-9 else 0.0
        rings.append(ring(centre + v(0, 0, h), LEFT, v(1, 0, 0), rounded_rect(sy - shrink, sx - shrink, 0.008, 16)))
    return loft(rings, material)


def build_cockpit(rig, steer, clamp):
    d = steer.direction
    mount = clamp + d * 0.045
    for side in (-1, 1):
        rig.add(rod(clamp + v(-0.005, side * 0.04, 0.0), mount + v(-0.005, side * 0.04, 0.0), 0.013, FRAME, segments=10))
        rig.add(rounded_box(mount + v(-0.005, side * 0.04, 0.005), 0.04, 0.035, 0.025, FRAME))
    bar = []
    for side in (-1, 1):
        bar.append([
            mount + v(-0.005, side * 0.04, 0.01),
            mount + v(-0.01, side * 0.13, 0.018),
            mount + v(-0.04, side * 0.21, 0.05),
            mount + v(-0.085, side * 0.27, 0.075),
            mount + v(-0.11, side * 0.32, 0.08),
            mount + v(-0.12, side * 0.42, 0.082),
        ])
    path = list(reversed(bar[0])) + bar[1][1:]
    rig.add(sweep(path, 0.011, "chrome", segments=10, per=3))
    rig.add(sweep([mount + v(-0.04, -0.195, 0.05), mount + v(-0.035, 0.0, 0.055), mount + v(-0.04, 0.195, 0.05)], 0.008, "chrome", per=1, segments=10))
    rig.add(rounded_box(mount + v(-0.035, 0, 0.055), 0.04, 0.05, 0.022, FRAME))
    grips = []
    for side in (-1, 1):
        inner = mount + v(-0.112, side * 0.325, 0.08)
        outer = mount + v(-0.12, side * 0.44, 0.082)
        rig.add(grip(inner, outer, radius=0.017, material="rubber", end=FRAME))
        grips.append(inner.lerp(outer, 0.45))
        cube = mount + v(-0.108, side * 0.3, 0.08)
        rig.add(rounded_box(cube, 0.045, 0.04, 0.05, FRAME))
        rig.add(lever(cube + v(0.025, side * 0.01, 0.0), cube + v(0.06, side * 0.18, -0.015), material=FRAME, width=0.012))
        stalk_base = mount + v(-0.095, side * 0.29, 0.1)
        rig.add(mirror(stalk_base, stalk_base + v(-0.06, side * 0.11, 0.2), radius=0.045, material=FRAME, stalk=FRAME, glass="mirror", facing=(-1, 0, 0.1)))
    reservoir = mount + v(-0.08, -0.24, 0.11)
    rig.add(rod(reservoir - v(0, 0, 0.02), reservoir + v(0, 0, 0.018), 0.018, FRAME, segments=12))
    rig.add(sweep([rig.front_axle + v(-0.13, -0.09, 0.08), rig.front_axle + v(-0.1, -0.13, 0.3), steer.leg(0.8) + v(0.02, -0.135, 0.02), steer.leg(0.98) + v(0.0, -0.16, 0.06), reservoir + v(0.03, 0.0, -0.03)], 0.0045, "rubber", segments=5))
    pod = clamp + v(0.055, -0.065, 0.09)
    face = Vector((-math.cos(math.radians(30)), 0, math.sin(math.radians(30)))).normalized()
    rig.add(revolve([(0.0, -0.045), (0.035, -0.043), (0.05, -0.025), (0.052, 0.0), (0.0, 0.0)], FRAME, origin=pod, axis=face, segments=24, per=1))
    rig.add(revolve([(0.044, 0.0), (0.053, 0.0), (0.053, 0.006), (0.046, 0.009)], "chrome", origin=pod, axis=face, segments=24))
    rig.add(disc(pod + face * 0.003, face, 0.045, 0.003, "gauge", segments=24))
    rig.add(sweep([clamp + v(0.02, -0.02, 0.02), clamp + v(0.05, -0.05, 0.04), pod - face * 0.04], 0.009, FRAME, per=2, segments=8))
    return grips


def build_controls(rig):
    pegs = []
    for side in (-1, 1):
        peg = v(0.58, side * 0.2, 0.29)
        rig.add(loft_path([peg - v(0, side * 0.085, 0), peg + v(0, side * 0.05, 0)], rounded_rect(0.032, 0.022, 0.006, 12), "alloy", per=1))
        for k in range(4):
            rig.add(dot(peg + v(-0.012 + 0.008 * k, side * (0.01 * k - 0.02), 0.0115), (0, 0, 1), 0.004, "grille", sides=4))
        rig.add(side_plate([(0.45, 0.4), (0.5, 0.45), (0.6, 0.36), (0.6, 0.28), (0.55, 0.27)], 0.105, side, 0.01, FRAME, round=0.003))
        pegs.append(peg + v(0, side * 0.01, 0.0))
        rig.add(side_plate([(0.2, 0.48), (0.3, 0.5), (0.47, 0.34), (0.44, 0.31), (0.3, 0.4), (0.21, 0.44)], 0.112, side, 0.008, FRAME, round=0.003))
        p_peg = v(0.24, side * 0.17, 0.46)
        rig.add(sweep([p_peg - v(0, side * 0.04, 0), p_peg + v(0, side * 0.04, 0)], 0.012, "rubber", per=1, segments=8))
    rig.add(sweep([v(0.57, -0.14, 0.32), v(0.66, -0.155, 0.3), v(0.72, -0.16, 0.29)], 0.008, FRAME, per=2, segments=8))
    rig.add(loft_path([v(0.72, -0.14, 0.29), v(0.72, -0.19, 0.29)], rounded_rect(0.03, 0.012, 0.004, 10), "alloy", per=1))
    rig.add(sweep([v(0.6, 0.17, 0.34), v(0.65, 0.175, 0.335), v(0.69, 0.175, 0.33)], 0.007, FRAME, per=2, segments=8))
    rig.add(rod(v(0.69, 0.17, 0.33), v(0.69, 0.21, 0.33), 0.011, "rubber", segments=8))
    rig.add(sweep([v(0.6, 0.115, 0.225), v(0.5, 0.135, 0.235), v(0.36, 0.15, 0.27)], 0.011, FRAME, per=2, segments=8))
    return pegs


def rim_stripes(radius, side, arcs):
    bm = None
    for start, span in arcs:
        pts = []
        steps = 8
        for k in range(steps + 1):
            a = math.radians(start + span * k / steps)
            pts.append((math.cos(a) * (radius - 0.004), math.sin(a) * (radius - 0.004)))
        for k in range(steps, -1, -1):
            a = math.radians(start + span * k / steps)
            pts.append((math.cos(a) * (radius - 0.012), math.sin(a) * (radius - 0.012)))
        part = plate(pts, RIM_STRIPE, origin=(0, side * 0.0, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.0015)
        if bm is None:
            bm = part
        else:
            merge(bm, part)
    return bm


def wheel_stripes(rig, group, axle, rim_r, half, arcs):
    for side in (-1, 1):
        part = rim_stripes(rim_r, side, arcs)
        for vert in part.verts:
            vert.co.y = vert.co.y + side * (half + 0.0035) - (0.0015 if side > 0 else 0.0)
            vert.co += axle
        rig.add(part, group)


def crown_frame(rim_r, width, height, crown, phi):
    half = width / 2
    low = (1 - crown) * height
    a = crown * height
    point = Vector((rim_r + low + a * math.sin(phi), -half * math.cos(phi), 0.0))
    normal = Vector((half * math.sin(phi), -a * math.cos(phi), 0.0)).normalized()
    return point, normal


def tread(rim_r, width, height, crown, pitches, rows, depth=0.0085, sink=0.003, taper=0.86):
    bm = bmesh.new()
    for k in range(pitches):
        for phi_fraction, lateral, length, shift in rows[k % len(rows)]:
            point, normal = crown_frame(rim_r, width, height, crown, math.pi * phi_fraction)
            across = Vector((-normal.y, normal.x, 0.0))
            frame = Matrix((Vector((0, 0, -1)), across, normal)).transposed()
            theta = 2 * math.pi * (k + shift) / pitches
            spin = Matrix.Rotation(-theta, 3, "Y")
            centre = spin @ (point + normal * (depth / 2 - sink))
            merge(bm, box(centre, (length, lateral, depth), "tyre", rotation=spin @ frame, taper=taper))
    return bm


def wall_y(r, rim_r, width, height, crown, rim_width):
    half = width / 2
    seat = rim_width / 2
    low = (1 - crown) * height
    if r <= rim_r + low:
        t = min(max((r - rim_r - 0.008) / (low - 0.008), 0.0), 1.0)
        return seat + 0.005 + (half - seat - 0.005) * math.sin(t * math.pi / 2)
    s = min((r - rim_r - low) / (crown * height), 1.0)
    return half * math.cos(math.asin(s))


def sidewall_text(rim_r, width, height, crown, rim_width, labels, radius, size):
    bm = bmesh.new()
    for side in (-1, 1):
        for body, angle, letter_width in labels:
            part = fitted_text(body, letter_width, TYRE_TEXT, height=size, bold=0.02, resolution=1)
            base = math.radians(angle)
            direction = -1 if side < 0 else 1

            def place(tx, tz, base=base, direction=direction, side=side):
                r = radius + tz
                alpha = base + direction * tx / radius
                return v(math.cos(alpha) * r, side * (wall_y(r, rim_r, width, height, crown, rim_width) + 0.0012), math.sin(alpha) * r)

            merge(bm, wrap(part, place))
    return bm


def carrier(inner, hub, offset, arms):
    axis = Vector((0, 1, 0))
    bm = disc(Vector((0, offset + 0.001, 0)), axis, inner + 0.004, 0.006, HUB, segments=24, inner=inner - 0.011)
    merge(bm, disc(Vector((0, offset + 0.001, 0)), axis, hub + 0.008, 0.008, HUB, segments=12))
    for k in range(arms):
        a = 2 * math.pi * (k + 0.5) / arms
        direction = Vector((math.cos(a), 0, math.sin(a)))
        merge(bm, rod(direction * (hub + 0.004) + axis * (offset + 0.001), direction * (inner - 0.008) + axis * (offset + 0.001), 0.0065, HUB, segments=6))
        b = 2 * math.pi * k / arms
        merge(bm, disc(Vector((math.cos(b) * (inner - 0.004), offset + 0.001, math.sin(b) * (inner - 0.004))), axis, 0.0055, 0.01, "chrome", segments=6))
    return bm


def build():
    front_rim = 19 * 0.0127
    rear_rim = 17 * 0.0127
    front_rows = [
        [(0.43, 0.025, 0.036, 0.0), (0.57, 0.025, 0.036, 0.0), (0.2, 0.029, 0.034, 0.15), (0.8, 0.029, 0.034, 0.15)],
        [(0.5, 0.038, 0.03, 0.05), (0.24, 0.027, 0.032, 0.2), (0.76, 0.027, 0.032, 0.2)],
    ]
    rear_rows = [
        [(0.42, 0.035, 0.038, 0.0), (0.58, 0.035, 0.038, 0.0), (0.2, 0.037, 0.036, 0.15), (0.8, 0.037, 0.036, 0.15)],
        [(0.5, 0.052, 0.032, 0.05), (0.24, 0.035, 0.034, 0.2), (0.76, 0.035, 0.034, 0.2)],
    ]
    front_extra = [
        tread(front_rim, 0.1, 0.09, 0.6, 32, front_rows),
        sidewall_text(front_rim, 0.1, 0.09, 0.6, 0.062, (("NYLOREX", 40, 0.085), ("MRF", 130, 0.036), ("NYLOREX", 220, 0.085), ("MRF", 310, 0.036)), front_rim + 0.033, 0.0125),
    ]
    rear_extra = [
        tread(rear_rim, 0.14, 0.112, 0.5, 32, rear_rows),
        sidewall_text(rear_rim, 0.14, 0.112, 0.5, 0.09, (("NYLOREX", 40, 0.09), ("MRF", 130, 0.04), ("NYLOREX", 220, 0.09), ("MRF", 310, 0.04)), rear_rim + 0.038, 0.014),
    ]
    rig = Rig(
        WHEELBASE,
        front=dict(
            rim=19,
            width=0.1,
            aspect=0.9,
            kind="laced",
            rim_width=0.062,
            rim_metal=RIM,
            spoke_metal=SPOKE,
            hub_metal=HUB,
            spokes=36,
            cross=3,
            flange=0.05,
            hub_radius=0.04,
            hub_width=0.055,
            crown=0.6,
            segments=36,
            rotors=[{"side": -1, "radius": 0.16, "inner": 0.125, "offset": 0.078, "holes": 24, "wave": 0, "material": ROTOR, "carrier": None, "bolts": 6}],
            extra=front_extra + [carrier(0.125, 0.042, -0.078, 6)],
        ),
        rear=dict(
            rim=17,
            width=0.14,
            aspect=0.8,
            kind="laced",
            rim_width=0.09,
            rim_metal=RIM,
            spoke_metal=SPOKE,
            hub_metal=HUB,
            spokes=36,
            cross=3,
            flange=0.055,
            hub_width=0.06,
            crown=0.5,
            segments=36,
            rotors=[{"side": -1, "radius": 0.135, "inner": 0.1, "offset": 0.085, "holes": 24, "material": ROTOR, "carrier": None, "bolts": 5}],
            sprocket_spec={"side": 1, "teeth": 42, "radius": 0.1, "offset": 0.1},
            extra=rear_extra + [carrier(0.1, 0.042, -0.085, 5)],
        ),
        name="bear650",
    )
    wheel_stripes(rig, "Wheel_F", rig.front_axle, 19 * 0.0127, 0.031, ((55, 70), (235, 70)))
    wheel_stripes(rig, "Wheel_R", rig.rear_axle, 17 * 0.0127, 0.045, ((20, 60), (190, 70)))
    offset = rig.front_radius * math.sin(math.radians(RAKE)) - TRAIL * math.cos(math.radians(RAKE))
    steer = rig.steering(RAKE, offset)
    build_frame(rig, steer)
    build_tank(rig)
    build_seat(rig)
    build_rail(rig)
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
    rig.rider(v(0.33, 0, 0.885), grips, pegs, outfit="classic", helmet="full")
    return rig
