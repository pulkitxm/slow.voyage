import math

import bmesh
import bpy
from carkit import slot
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from bikekit import (
    INCH,
    LEFT,
    UP,
    Rig,
    box,
    caliper,
    chain,
    cover,
    disc,
    dot,
    ellipse,
    extrude_outline,
    finned,
    fork_leg,
    grip,
    headlamp,
    indicator,
    lever,
    loft,
    loft_path,
    merge,
    mirror,
    muffler,
    register_material,
    revolve,
    ring,
    rod,
    rounded_rect,
    shell,
    sweep,
    triple_clamp,
    v,
)

PAINT = "#3e6450"

WHITE = register_material("scram440_white", "#e6e5de", roughness=0.32, metallic=0.05)
LIME = register_material("scram440_lime", "#b2c84c", roughness=0.42, metallic=0.05)
HEADER = register_material("scram440_header", "#b9b6ae", roughness=0.24, metallic=0.92)
TINT = register_material("scram440_tint", "#9d8461", roughness=0.32, metallic=0.88)
CAT = register_material("scram440_cat", "#b4b7b8", roughness=0.42, metallic=0.88)
SILENCER = register_material("scram440_silencer", "#aaa290", roughness=0.32, metallic=0.9)
SHIELD = register_material("scram440_shield", "#1a1b1c", roughness=0.6, metallic=0.2)
FIN = register_material("scram440_fin", "#a3a6a7", roughness=0.32, metallic=0.85)
GUARD = register_material("scram440_guard", "#bfc3c4", roughness=0.4, metallic=0.85)
BADGE = register_material("scram440_badge", "#b0262b", roughness=0.4, metallic=0.2)

WHEELBASE = 1.46
RAKE = 26.5
OFFSET = 0.048
FRONT_RIM = 20.1
REAR_RIM = 18.0


def two_tone(grid, thickness, outer, inner):
    bm = shell(grid, thickness, outer)
    points = [p for row in grid for p in row]
    centre = sum(points, Vector()) / len(points)
    index = slot(inner)
    for face in bm.faces:
        if face.normal.dot(face.calc_center_median() - centre) < 0:
            face.material_index = index
    return bm


def lettering(text, size, place, material, spacing=1.0, bold=0.0, resolution=2):
    curve = bpy.data.curves.new("scram440_text", "FONT")
    curve.body = text
    curve.size = size
    curve.space_character = spacing
    curve.offset = bold * size
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.resolution_u = resolution
    item = bpy.data.objects.new("scram440_text", curve)
    bpy.context.scene.collection.objects.link(item)
    evaluated = item.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    evaluated.to_mesh_clear()
    bpy.data.objects.remove(item)
    bpy.data.curves.remove(curve)
    index = slot(material)
    for vert in bm.verts:
        vert.co = place(vert.co.x, vert.co.y)
    for face in bm.faces:
        face.material_index = index
    return bm


def wheel_stripe(rim, width, material):
    rim_r = rim * INCH / 2
    bm = bmesh.new()
    for side in (-1, 1):
        y = side * (width / 2 + 0.0035)
        merge(bm, disc(v(0, y, 0), LEFT, rim_r - 0.003, 0.0012, material, segments=40, inner=rim_r - 0.0085))
    return bm


def tread(rim, width, aspect, crown, count, rows):
    rim_r = rim * INCH / 2
    height = width * aspect
    half = width / 2
    low = (1 - crown) * height
    index = slot("tyre")
    bm = bmesh.new()
    for k in range(count):
        for a, length, lateral, tall, shift, every in rows:
            if k % every:
                continue
            theta = 2 * math.pi * (k + shift) / count
            phi = math.pi * a
            r = rim_r + low + crown * height * math.sin(phi)
            y = -half * math.cos(phi)
            n = Vector((half * math.sin(phi), -crown * height * math.cos(phi))).normalized()
            normal = Vector((n.x, n.y, 0))
            side = Vector((-n.y, n.x, 0))
            along = Vector((0, 0, 1))
            spin = Matrix.Rotation(-theta, 3, "Y")
            base = Vector((r, y, 0)) - normal * 0.002
            corners = []
            for lift, scale in ((0.0, 1.0), (tall, 0.86)):
                for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = base + normal * lift + side * (su * lateral / 2 * scale) + along * (sv * length / 2 * scale)
                    corners.append(bm.verts.new(spin @ p))
            for loop in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
                bm.faces.new([corners[i] for i in loop]).material_index = index
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for face in bm.faces:
        face.smooth = False
    return bm


def wheels():
    front_aspect = (19 * INCH / 2 + 0.09 - FRONT_RIM * INCH / 2) / 0.1
    rear_aspect = (17 * INCH / 2 + 0.108 - REAR_RIM * INCH / 2) / 0.12
    front_rows = [
        (0.5, 0.03, 0.026, 0.0045, 0.0, 1),
        (0.3, 0.026, 0.022, 0.0045, 0.5, 1),
        (0.7, 0.026, 0.022, 0.0045, 0.5, 1),
        (0.12, 0.024, 0.018, 0.004, 0.0, 1),
        (0.88, 0.024, 0.018, 0.004, 0.0, 1),
    ]
    rear_rows = [
        (0.5, 0.032, 0.03, 0.005, 0.0, 1),
        (0.31, 0.028, 0.026, 0.005, 0.5, 1),
        (0.69, 0.028, 0.026, 0.005, 0.5, 1),
        (0.12, 0.026, 0.02, 0.0045, 0.0, 1),
        (0.88, 0.026, 0.02, 0.0045, 0.0, 1),
    ]
    front = dict(
        rim=FRONT_RIM,
        width=0.1,
        aspect=front_aspect,
        kind="laced",
        rim_metal="rim_dark",
        spokes=36,
        cross=3,
        flange=0.042,
        spoke_metal="steel",
        hub_metal="engine_black",
        hub_width=0.05,
        crown=0.55,
        segments=40,
        rotors=[{"side": 1, "radius": 0.15, "inner": 0.1, "offset": 0.066, "wave": 0, "holes": 24, "carrier": "engine_black", "hub_radius": 0.04, "bolts": 5, "segments": 40}],
        extra=[wheel_stripe(FRONT_RIM, 0.068, LIME), tread(FRONT_RIM, 0.1, front_aspect, 0.55, 40, front_rows)],
    )
    rear = dict(
        rim=REAR_RIM,
        width=0.12,
        aspect=rear_aspect,
        kind="laced",
        rim_metal="rim_dark",
        spokes=36,
        cross=3,
        flange=0.05,
        spoke_metal="steel",
        hub_metal="engine_black",
        hub_width=0.06,
        crown=0.52,
        segments=40,
        rotors=[{"side": -1, "radius": 0.12, "inner": 0.08, "offset": 0.075, "holes": 12, "carrier": None, "segments": 40}],
        sprocket_spec={"side": 1, "teeth": 40, "radius": 0.105, "offset": 0.085},
        extra=[wheel_stripe(REAR_RIM, 0.08, LIME), tread(REAR_RIM, 0.12, rear_aspect, 0.52, 38, rear_rows)],
    )
    return front, rear


def tank_profile(half, up, down, ridge, count=32):
    out = []
    for p in ellipse(half, up, down, n=2.9, count=count):
        if p.y > 0:
            t = abs(p.x) / half
            p = Vector((p.x, p.y + ridge * max(0.0, 1 - t / 0.42) - ridge * 0.35 * max(0.0, min(1.0, (t - 0.42) / 0.3)) * (p.y / up)))
        out.append(p)
    return out


def tank_rings():
    stations = [
        (0.565, 0.795, 0.752, 0.06),
        (0.6, 0.858, 0.748, 0.085),
        (0.665, 0.922, 0.746, 0.108),
        (0.74, 0.962, 0.746, 0.126),
        (0.82, 0.985, 0.748, 0.142),
        (0.9, 0.992, 0.752, 0.153),
        (0.965, 0.99, 0.762, 0.155),
        (1.01, 0.978, 0.778, 0.14),
        (1.04, 0.955, 0.795, 0.105),
        (1.055, 0.925, 0.815, 0.06),
    ]
    rings = []
    for x, top, bottom, half in stations:
        height = top - bottom
        centre = bottom + height * 0.55
        ridge = 0.008 * min(1.0, half / 0.1)
        rings.append(ring(v(x, 0, centre), LEFT, UP, tank_profile(half, top - centre - ridge, centre - bottom, ridge)))
    return rings


def project(tree, x, z, side, lift=0.0018):
    for step in range(12):
        hit = tree.ray_cast(v(x - 0.006 * step, side * 0.5, z), v(0, -side, 0))
        if hit[0] is not None:
            return hit[0] + hit[1] * lift * (1 if hit[1].y * side > 0 else -1)
    return v(x, side * 0.1, z)


def decal(tree, quad, side, material, rows=3, cols=4):
    a, b, c, d = quad
    grid = []
    for i in range(rows + 1):
        s = i / rows
        left = (a[0] + (d[0] - a[0]) * s, a[1] + (d[1] - a[1]) * s)
        right = (b[0] + (c[0] - b[0]) * s, b[1] + (c[1] - b[1]) * s)
        row = []
        for j in range(cols + 1):
            t = j / cols
            row.append(project(tree, left[0] + (right[0] - left[0]) * t, left[1] + (right[1] - left[1]) * t, side))
        grid.append(row)
    if side < 0:
        grid = [list(reversed(r)) for r in grid]
    return shell(grid, 0.0008, material)


def numerals():
    z0 = 0.765
    h = 0.104
    slant = 0.045
    strokes = []

    def quad(u0, w0, u1, w1):
        pts = [(u0, w0), (u1, w0), (u1, w1), (u0, w1)]
        strokes.append([(origin + u + slant * w / h, z0 + w) for u, w in pts])

    for origin in (0.596, 0.736):
        quad(0.031, 0.056, 0.063, h)
        quad(0.0, 0.032, 0.134, 0.054)
        quad(0.096, 0.056, 0.126, h)
        quad(0.096, 0.0, 0.126, 0.03)
    origin = 0.876
    quad(0.02, 0.0, 0.05, h)
    quad(0.093, 0.0, 0.123, h)
    quad(0.05, h - 0.022, 0.093, h)
    quad(0.05, 0.0, 0.093, 0.02)
    return strokes


def tank(rig):
    bm = loft(tank_rings(), WHITE, along=3)
    tree = BVHTree.FromBMesh(bm)
    rig.add(bm)
    hit = tree.ray_cast(v(1.0, 0, 1.2), v(0, 0, -1))
    cap = hit[0] if hit[0] is not None else v(1.0, 0, 0.97)
    normal = hit[1] if hit[0] is not None else UP
    rig.add(disc(cap - normal * 0.002, normal, 0.046, 0.006, "trim_black", segments=20))
    rig.add(disc(cap + normal * 0.003, normal, 0.03, 0.002, "alloy", segments=16))
    strokes = numerals()
    lo = min(p[0] for s in strokes for p in s)
    hi = max(p[0] for s in strokes for p in s)
    for side in (-1, 1):
        for stroke in strokes:
            quad = stroke if side < 0 else [(lo + hi - x, z) for x, z in [stroke[1], stroke[0], stroke[3], stroke[2]]]
            rig.add(decal(tree, quad, side, "body", rows=5, cols=2))
    return tree


SHROUD_OUTLINE = [(0.918, 0.69), (0.94, 0.668), (1.085, 0.668), (1.115, 0.712), (1.07, 0.806), (0.945, 0.806), (0.918, 0.79)]


def shroud_y(x, z):
    t = max(0.0, (x - 0.99) / 0.13)
    top = max(0.0, (z - 0.776) / 0.03)
    return 0.215 - 0.055 * t * t - 0.045 * top * top - 0.004 * max(0.0, (0.95 - x) / 0.03)


def shroud_edges(z):
    pts = SHROUD_OUTLINE
    xs = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if (a[1] - z) * (b[1] - z) <= 0 and a[1] != b[1]:
            xs.append(a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]))
    return min(xs), max(xs)


def shrouds(rig):
    rows = []
    for i in range(9):
        z = 0.6685 + (0.8055 - 0.6685) * i / 8
        x0, x1 = shroud_edges(z)
        rows.append([v(x0 + (x1 - x0) * j / 7, shroud_y(x0 + (x1 - x0) * j / 7, z), z) for j in range(8)])
    rig.add(shell(rows, 0.01, "body"), mirror=True)
    for side in (-1, 1):

        def place(u, w, side=side):
            x = 1.003 - side * u
            z = 0.744 + w
            return v(x, side * (shroud_y(x, z) + 0.0012), z)

        def lower(u, w, side=side):
            x = 1.006 - side * u
            z = 0.716 + w
            return v(x, side * (shroud_y(x, z) + 0.0012), z)

        rig.add(lettering("ROYAL", 0.03, place, LIME, spacing=0.95, bold=0.035))
        rig.add(lettering("ENFIELD", 0.03, lower, LIME, spacing=0.95, bold=0.035))


def seat_top(x):
    pts = [(-0.04, 0.905), (-0.028, 0.918), (0.06, 0.921), (0.17, 0.918), (0.25, 0.892), (0.32, 0.858), (0.40, 0.838), (0.47, 0.833), (0.54, 0.838), (0.6, 0.852), (0.645, 0.872)]
    for a, b in zip(pts, pts[1:]):
        if a[0] <= x <= b[0]:
            t = (x - a[0]) / (b[0] - a[0])
            t = t * t * (3 - 2 * t)
            return a[1] + (b[1] - a[1]) * t
    return pts[0][1] if x < pts[0][0] else pts[-1][1]


def seat(rig):
    stations = [
        (-0.04, 0.85, 0.092),
        (-0.028, 0.845, 0.112),
        (0.06, 0.842, 0.12),
        (0.17, 0.83, 0.124),
        (0.25, 0.8, 0.13),
        (0.32, 0.765, 0.14),
        (0.40, 0.755, 0.15),
        (0.47, 0.755, 0.15),
        (0.54, 0.765, 0.135),
        (0.6, 0.79, 0.105),
        (0.645, 0.83, 0.06),
    ]
    rings = []
    for x, bottom, half in stations:
        top = seat_top(x)
        centre = bottom + (top - bottom) * 0.45
        rings.append(ring(v(x, 0, centre), LEFT, UP, ellipse(half, top - centre, centre - bottom, n=3.6, count=28)))
    rig.add(loft(rings, "seat_black", along=2))
    for x in (0.0, 0.06, 0.12, 0.29, 0.35, 0.41, 0.47, 0.53):
        top = seat_top(x)
        half = 0.112 if x < 0.2 else 0.13
        rig.add(sweep([v(x, -half, top - 0.016), v(x, 0, top - 0.0002), v(x, half, top - 0.016)], 0.0018, "rubber", segments=4, per=3))


def tail(rig):
    stations = [
        (0.16, 0.8, 0.77, 0.1),
        (0.05, 0.836, 0.775, 0.1),
        (-0.07, 0.842, 0.78, 0.088),
        (-0.17, 0.828, 0.785, 0.068),
        (-0.228, 0.81, 0.79, 0.04),
        (-0.24, 0.802, 0.792, 0.022),
    ]
    rings = []
    for x, top, bottom, half in stations:
        centre = (top + bottom) / 2
        rings.append(ring(v(x, 0, centre), LEFT, UP, ellipse(half, top - centre, centre - bottom, n=2.6, count=20)))
    rig.add(loft(rings, "body", along=2))
    rig.add(box(v(-0.112, 0, 0.872), (0.06, 0.13, 0.05), "trim_black", bevel=0.01))
    rig.taillight(box(v(-0.141, 0, 0.873), (0.006, 0.105, 0.032), "lens_tail", bevel=0.002))
    top = v(-0.19, 0, 0.785)
    end = v(-0.355, 0, 0.555)
    rig.add(sweep([top, end], 0.016, "trim_black", segments=8, per=1))
    d = (end - top).normalized()
    across = Vector((0, 1, 0))
    face = d.cross(across).normalized()
    if face.x > 0:
        face = -face
    rig.add(box(top + d * 0.09 + face * 0.016, (0.035, 0.05, 0.006), "lens_tail", rotation=Matrix((d, across, face)).transposed()))
    lean = math.radians(16)
    normal = Vector((-math.cos(lean), 0, math.sin(lean)))
    rise = Vector((math.sin(lean), 0, math.cos(lean)))
    frame = Matrix((normal, across, rise)).transposed()
    centre = end + v(-0.012, 0, 0.045)
    rig.add(box(centre, (0.006, 0.17, 0.11), "plate", rotation=frame))
    rig.add(box(centre - normal * 0.006, (0.006, 0.18, 0.12), "trim_black", rotation=frame))
    for side in (-1, 1):
        rig.add(indicator(v(-0.225, side * 0.03, 0.775), v(-0.26, side * 0.115, 0.77), radius=0.015))


def grab_rail(rig):
    for side in (-1, 1):
        rig.add(sweep([v(0.11, side * 0.118, 0.835), v(0.07, side * 0.126, 0.888), v(-0.02, side * 0.128, 0.895), v(-0.085, side * 0.11, 0.905), v(-0.11, side * 0.05, 0.928), v(-0.115, 0, 0.93)], 0.011, "frame_black", segments=8, per=4))
        rig.add(box(v(0.1, side * 0.118, 0.81), (0.04, 0.012, 0.06), "frame_black", bevel=0.004))
        rig.add(extrude_outline([(0.04, 0.85), (0.19, 0.83), (0.2, 0.765), (0.1, 0.735), (0.03, 0.77)], side * 0.107 - 0.005, side * 0.107 + 0.005, "frame_black", round=0.003, count=20, smooth=True))
        for x, z in ((0.08, 0.81), (0.15, 0.79)):
            rig.add(dot(v(x, side * 0.113, z), v(0, side, 0), 0.007, "alloy"))


def side_panels(rig):
    outline_xz = [(0.302, 0.734), (0.608, 0.734), (0.55, 0.58), (0.36, 0.586), (0.314, 0.66)]
    plaque = [(0.36, 0.664), (0.565, 0.664), (0.575, 0.696), (0.37, 0.696)]
    for side in (-1, 1):
        y0, y1 = (0.12, 0.138) if side > 0 else (-0.138, -0.12)
        face = side * 0.1385
        rig.add(extrude_outline(outline_xz, y0, y1, "body", round=0.005, count=28, smooth=False))
        shape = [(0.935 - x, z) for x, z in plaque] if side > 0 else plaque
        lo, hi = sorted((face + side * 0.0012, face - side * 0.0004))
        rig.add(extrude_outline(shape, lo, hi, LIME))

        def place(u, w, side=side):
            return v(0.4675 - side * (u + 0.3 * w), side * 0.1415, 0.6795 + w)

        rig.add(lettering("SCRAM 440", 0.027, place, "trim_black", spacing=0.9, bold=0.03))
        for z in (0.618, 0.632):
            rig.add(extrude_outline([(0.44, z), (0.475, z), (0.475, z + 0.006), (0.44, z + 0.006)], face - 0.0008, face + 0.0008, "trim_black"))
        for x, z in ((0.325, 0.72), (0.585, 0.72), (0.54, 0.6), (0.38, 0.6)):
            rig.add(dot(v(x, face + side * 0.001, z), v(0, side, 0), 0.006, "trim_black"))


def frame(rig, steer):
    head_top = steer.at_height(1.0)
    head_low = steer.at_height(0.82)
    rig.add(rod(head_low - steer.direction * 0.02, head_top + steer.direction * 0.01, 0.032, "frame_black", segments=16))
    pivot = v(0.52, 0, 0.4)
    for side in (-1, 1):
        y = side * 0.075
        rig.add(sweep([head_top + v(-0.02, side * 0.02, -0.03), v(0.9, y, 0.86), v(0.7, side * 0.09, 0.78), v(0.58, side * 0.1, 0.72), v(0.54, side * 0.1, 0.58), v(pivot.x, side * 0.1, pivot.z + 0.04)], 0.016, "frame_black", segments=8, per=5))
        rig.add(sweep([v(0.62, side * 0.095, 0.75), v(0.35, side * 0.1, 0.765), v(0.1, side * 0.1, 0.775), v(-0.12, side * 0.07, 0.785)], 0.013, "frame_black", segments=8, per=4))
        rig.add(sweep([v(0.5, side * 0.1, 0.48), v(0.36, side * 0.11, 0.6), v(0.2, side * 0.105, 0.72), v(0.1, side * 0.1, 0.772)], 0.012, "frame_black", segments=8, per=3))
        rig.add(sweep([v(0.64, side * 0.1, 0.74), v(0.6, side * 0.11, 0.6), v(0.57, side * 0.11, 0.45)], 0.013, "frame_black", segments=8, per=3))
        rig.add(sweep([head_low + v(0.0, 0, -0.02), v(1.03, side * 0.03, 0.62), v(1.04, side * 0.07, 0.42), v(1.0, side * 0.08, 0.27), v(0.9, side * 0.08, 0.215), v(0.68, side * 0.085, 0.225), v(0.57, side * 0.1, 0.3), v(pivot.x + 0.02, side * 0.1, pivot.z - 0.02)], 0.016, "frame_black", segments=8, per=5))
        plate_pts = [(0.47, 0.35), (0.6, 0.33), (0.63, 0.5), (0.58, 0.58), (0.5, 0.52)]
        y0 = side * 0.1
        rig.add(extrude_outline(plate_pts, min(y0, y0 + side * 0.012), max(y0, y0 + side * 0.012), "frame_black", round=0.003, count=20, smooth=True))
    rig.add(rod(v(pivot.x, -0.13, pivot.z), v(pivot.x, 0.13, pivot.z), 0.012, "steel", segments=10))
    return pivot


def swingarm(rig, pivot):
    axle = rig.rear_axle
    for side in (-1, 1):
        y = side * 0.11
        path = [v(pivot.x, side * 0.095, pivot.z), v(pivot.x - 0.12, y, pivot.z - 0.02), v(0.08, y, axle.z + 0.01), v(-0.01, y, axle.z)]
        rig.add(loft_path(path, [rounded_rect(0.032, 0.062, 0.008, 16), rounded_rect(0.032, 0.058, 0.008, 16), rounded_rect(0.03, 0.05, 0.008, 16), rounded_rect(0.03, 0.045, 0.008, 16)], "frame_black", per=4, up=UP))
        rig.add(box(v(-0.005, side * 0.124, axle.z), (0.05, 0.008, 0.035), "alloy", bevel=0.003))
    rig.add(rod(v(pivot.x - 0.1, -0.11, pivot.z - 0.02), v(pivot.x - 0.1, 0.11, pivot.z - 0.02), 0.02, "frame_black", segments=10))
    rig.add(rod(v(0, -0.135, axle.z), v(0, 0.135, axle.z), 0.011, "steel", segments=10))
    rig.add(rod(v(0.43, 0, 0.37), v(0.4, 0, 0.5), 0.024, "engine_black", segments=10))
    rig.add(rod(v(0.4, 0, 0.5), v(0.38, 0, 0.64), 0.012, "steel", segments=8))
    rig.add(extrude_outline([(0.4, 0.33), (0.47, 0.31), (0.52, 0.37), (0.45, 0.38)], -0.02, 0.02, "frame_black", round=0.004))
    rig.add(caliper(axle, 0.12, -0.082, angle=100, span=0.06, height=0.04, width=0.04, material="caliper_gold"))
    rig.add(chain(axle + v(0, 0.085, 0), 0.105, v(0.585, 0.085, 0.41), 0.04, 0.085, pitch=0.03, detail="band"))
    rig.add(extrude_outline([(0.1, 0.42), (0.5, 0.43), (0.5, 0.45), (0.1, 0.44)], 0.07, 0.1, "trim_black", round=0.004))


def emblem(rig, centre, side, radius):
    out = v(0, side, 0)
    rig.add(disc(centre, out, radius, 0.004, "alloy", segments=20))
    rig.add(disc(centre + out * 0.0025, out, radius * 0.82, 0.002, "engine_black", segments=20))
    face = centre.y + side * 0.0045
    rig.add(box(v(centre.x, face, centre.z + radius * 0.05), (radius * 1.5, 0.0015, radius * 0.22), "alloy"))

    def place(u, w):
        return v(centre.x - side * u, face + side * 0.0012, centre.z + w)

    rig.add(lettering("RE", radius * 1.05, place, "polished", spacing=0.85, bold=0.06))


def engine(rig):
    case = [(0.5, 0.44), (0.5, 0.33), (0.56, 0.25), (0.68, 0.215), (0.86, 0.215), (0.95, 0.24), (0.99, 0.31), (0.985, 0.43), (0.93, 0.5), (0.8, 0.525), (0.64, 0.52), (0.55, 0.5)]
    rig.add(extrude_outline(case, -0.1, 0.1, "engine_black", round=0.02, count=48, smooth=True))
    clutch = [(0.585, 0.46), (0.6, 0.33), (0.68, 0.29), (0.86, 0.29), (0.97, 0.33), (0.975, 0.45), (0.9, 0.56), (0.7, 0.56)]
    rig.add(extrude_outline(clutch, -0.122, -0.1, "engine_black", round=0.01, count=40, smooth=True))
    centre = v(0.72, -0.122, 0.417)
    rig.add(revolve([(0.0, 0.0), (0.108, 0.0), (0.112, 0.006), (0.1, 0.018), (0.07, 0.026), (0.0, 0.028)], "engine_black", origin=centre, axis=(0, -1, 0), segments=28, per=2))
    rig.add(revolve([(0.112, -0.002), (0.117, 0.002), (0.117, 0.008), (0.112, 0.01)], "engine_black", origin=centre, axis=(0, -1, 0), segments=28))
    emblem(rig, v(0.72, -0.149, 0.417), -1, 0.045)
    for k in range(10):
        a = 2 * math.pi * k / 10 + 0.2
        rig.add(dot(v(0.72 + math.cos(a) * 0.125, -0.1235, 0.417 + math.sin(a) * 0.125), v(0, -1, 0), 0.006, "alloy"))
    gear = [(0.86, 0.3), (0.96, 0.3), (0.985, 0.36), (0.94, 0.4), (0.87, 0.37)]
    rig.add(extrude_outline(gear, -0.132, -0.12, "engine_black", round=0.004, count=20, smooth=True))
    rig.add(cover(v(0.91, -0.132, 0.34), 0.028, 0.01, "engine_black", axis=(0, -1, 0), dome=0.5, segments=14))
    rig.add(disc(v(0.85, -0.12, 0.27), LEFT, 0.024, 0.02, "engine_black", segments=14))
    mag = v(0.66, 0.1, 0.39)
    rig.add(cover(mag, 0.095, 0.03, "engine_black", axis=(0, 1, 0), dome=0.5, segments=24))
    rig.add(revolve([(0.095, -0.002), (0.1, 0.002), (0.1, 0.008), (0.095, 0.01)], "engine_black", origin=mag, axis=(0, 1, 0), segments=24))
    emblem(rig, v(0.66, 0.131, 0.39), 1, 0.042)
    for k in range(8):
        a = 2 * math.pi * k / 8 + 0.3
        rig.add(dot(v(0.66 + math.cos(a) * 0.088, 0.111, 0.39 + math.sin(a) * 0.088), v(0, 1, 0), 0.005, "alloy"))
    rig.add(extrude_outline([(0.5, 0.45), (0.62, 0.47), (0.64, 0.36), (0.55, 0.34)], 0.1, 0.12, "engine_black", round=0.008, count=20, smooth=True))
    tilt = math.radians(8)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    base = v(0.84, 0, 0.5)
    rig.add(finned(base, axis, 0.15, (0.058, 0.055), (0.1, 0.092), 9, "engine_black", FIN, shape="square", corner=0.25, pitch_ratio=0.38, count=20))
    head = base + axis * 0.15
    rig.add(finned(head, axis, 0.06, (0.062, 0.06), (0.1, 0.09), 3, "engine_black", FIN, shape="square", corner=0.25, pitch_ratio=0.45, taper=0.96, count=20))
    top = head + axis * 0.06
    rig.add(box(top + axis * 0.02, (0.13, 0.13, 0.04), "engine_black", rotation=Matrix.Rotation(tilt, 3, "Y"), bevel=0.012))
    rig.add(box(top + axis * 0.045 + v(0.02, 0, 0), (0.05, 0.06, 0.02), "engine_black", rotation=Matrix.Rotation(tilt, 3, "Y"), bevel=0.006))
    rig.add(sweep([head + v(-0.06, 0, 0.03), head + v(-0.12, 0, 0.02), v(0.66, 0, 0.665)], 0.028, "alloy", segments=12, per=3))
    rig.add(box(v(0.64, 0, 0.665), (0.05, 0.07, 0.06), "engine_black", bevel=0.01))
    rig.add(rod(head + v(0.0, -0.06, 0.04), head + v(0.0, -0.1, 0.07), 0.01, "rubber", segments=8))
    rig.add(extrude_outline([(0.52, 0.27), (0.6, 0.24), (0.64, 0.3), (0.6, 0.36), (0.53, 0.35)], -0.118, -0.1, "engine_black", round=0.006, count=20, smooth=True))
    rig.add(rod(v(0.62, -0.05, 0.6), v(0.62, -0.05, 0.53), 0.025, "engine_black", segments=12))
    sump_guard(rig)
    return head + axis * 0.03 + v(0.06, 0, 0)


def sump_guard(rig):
    grid = []
    for k in range(8):
        t = k / 7
        x = 0.72 + 0.31 * t
        z = 0.198 + 0.1 * max(0.0, (t - 0.68) / 0.32) ** 1.6
        grid.append([v(x, (j - 3) * 0.036, z - 0.01 * (abs(j - 3) / 3) ** 2) for j in range(7)])
    rig.add(shell(grid, 0.005, GUARD))
    for j in (-2, -1, 0, 1, 2):
        y = j * 0.036
        rig.add(sweep([v(0.74, y, 0.194), v(0.95, y, 0.194), v(1.01, y, 0.24), v(1.03, y, 0.29)], 0.0045, GUARD, segments=5, per=3))
    for side in (-1, 1):
        y = side * 0.112
        rig.add(extrude_outline([(0.74, 0.2), (0.96, 0.2), (1.035, 0.29), (1.035, 0.36), (0.99, 0.35), (0.9, 0.26), (0.74, 0.245)], y - 0.003, y + 0.003, GUARD, round=0.0015, count=20))
        for x in (0.8, 0.86, 0.92):
            rig.add(box(v(x, side * 0.1155, 0.226), (0.034, 0.0015, 0.014), "engine_black"))


def exhaust(rig, port):
    down = [
        port + v(-0.02, -0.03, 0),
        port + v(0.055, -0.06, -0.035),
        v(0.995, -0.09, 0.5),
        v(0.995, -0.1, 0.34),
        v(0.975, -0.1, 0.27),
    ]
    rig.add(sweep(down, 0.021, TINT, segments=12, per=5))
    under = [
        v(0.975, -0.1, 0.27),
        v(0.94, -0.105, 0.245),
        v(0.88, -0.11, 0.24),
        v(0.6, -0.12, 0.245),
        v(0.48, -0.15, 0.27),
        v(0.38, -0.165, 0.305),
    ]
    rig.add(sweep(under, 0.021, HEADER, segments=12, per=4))
    rig.add(muffler(v(0.88, -0.112, 0.242), v(0.62, -0.12, 0.245), [(0.0, 0.022), (0.08, 0.03), (0.2, 0.031), (0.8, 0.031), (0.92, 0.03), (1.0, 0.022)], CAT, segments=14, per=1))
    rig.add(revolve([(0.023, 0.0), (0.027, 0.0), (0.027, 0.012), (0.023, 0.012)], "steel", origin=v(0.6, -0.121, 0.246), axis=(-1, 0, 0), segments=12))
    start = v(0.38, -0.165, 0.305)
    end = v(-0.14, -0.175, 0.535)
    silencer(rig, start, end)
    rig.add(sweep([v(0.2, -0.13, 0.45), v(0.12, -0.16, 0.43)], 0.01, "frame_black", per=1))


def silencer(rig, start, end):
    axis = end - start
    length = axis.length
    d = axis.normalized()
    side = Vector((0, -1, 0))
    upn = d.cross(side).normalized()
    if upn.z < 0:
        upn = -upn
    across = d.cross(upn).normalized()
    cut = 0.82
    stations = [(0.0, 0.027), (0.05, 0.036), (0.14, 0.043), (0.4, 0.047), (cut - 0.005, 0.051)]
    rings = []
    for t, r in stations:
        rings.append(ring(start + axis * t, across, upn, ellipse(r, r, count=20)))
    rig.add(loft(rings, SILENCER, along=1))
    rig.add(revolve([(0.051, 0.0), (0.0545, 0.003), (0.0545, 0.011), (0.051, 0.014)], "polished", origin=start + axis * (cut - 0.012), axis=d, segments=20))
    tail = []
    for t, r in ((cut - 0.006, 0.053), (cut + 0.03, 0.054), (0.9, 0.052), (0.97, 0.048), (1.0, 0.046)):
        profile = ellipse(r, r, count=20)
        slope = 0.6 * max(0.0, (t - 0.9) / 0.1)
        pts = [start + axis * t + across * p.x + upn * p.y - d * (slope * (p.y + r)) for p in profile]
        tail.append(pts)
    rig.add(loft(tail, "engine_black", along=1, cap_material="trim_black"))
    grid = []
    for i in range(7):
        t = 0.08 + 0.6 * i / 6
        centre = start + axis * t
        r = 0.04 + 0.009 * min(1.0, t / 0.5) + 0.006
        row = []
        for j in range(6):
            a_ = math.radians(5 + 105 * j / 5)
            row.append(centre + (side * math.cos(a_) + upn * math.sin(a_)) * r)
        grid.append(row)
    rig.add(shell(grid, 0.004, SHIELD))


def forks(rig, steer):
    spacing = 0.1
    for side in (-1, 1):
        top = steer.leg(1.03) + v(0, side * spacing, 0)
        axle = rig.front_axle + v(0, side * spacing, 0)
        rig.add(fork_leg(top, axle, stanchion=0.0205, slider=0.031, slider_len=0.33, upper="engine_black", lower="engine_black", seal="rubber", cap="engine_black"))
        d = (top - axle).normalized()
        g0 = axle + d * 0.35
        g1 = steer.leg(0.84) + v(0, side * spacing, 0)
        length = (g1 - g0).length
        ribs = 11
        profile = []
        for k in range(ribs * 2 + 1):
            profile.append((0.031 if k % 2 == 0 else 0.026, length * k / (ribs * 2)))
        rig.add(revolve(profile, "rubber", origin=g0, axis=d, segments=14))
    for z, thick in ((1.03, 0.03), (0.84, 0.035)):
        centre = steer.leg(z).lerp(steer.at_height(z), 0.5)
        rig.add(triple_clamp(centre, steer.direction, spacing, "engine_black", thickness=thick, radius=0.034, stem=0.03))
    rig.add(caliper(rig.front_axle, 0.15, 0.08, angle=200, span=0.075, height=0.045, width=0.05, material="caliper_gold"))
    arc = []
    r = rig.front_radius + 0.035
    for k in range(13):
        a = math.radians(55 + 120 * k / 12)
        row = []
        for j in range(5):
            y = (j - 2) * 0.034
            dip = 0.014 * ((j - 2) / 2) ** 2
            row.append(v(WHEELBASE + math.cos(a) * (r - dip), y, rig.front_radius + math.sin(a) * (r - dip)))
        arc.append(row)
    rig.add(two_tone(arc, 0.004, "body", "trim_black"))
    for side in (-1, 1):
        leg = rig.front_axle + v(0, side * 0.1, 0)
        d = steer.direction
        rig.add(sweep([leg + d * 0.27 + v(0.02, -side * 0.03, 0), v(WHEELBASE - 0.03, side * 0.07, rig.front_radius + r - 0.01)], 0.008, "engine_black", per=1))


COWL = [
    (0.93, 1.136, 1.258, 0.126, 0.016),
    (0.99, 1.14, 1.27, 0.127, 0.016),
    (1.04, 1.146, 1.28, 0.125, 0.018),
    (1.075, 1.155, 1.29, 0.117, 0.018),
    (1.1, 1.163, 1.28, 0.086, 0.016),
    (1.125, 1.175, 1.27, 0.056, 0.014),
    (1.152, 1.192, 1.256, 0.043, 0.012),
    (1.172, 1.208, 1.24, 0.036, 0.01),
]


def cowl(rig, steer):
    rings = []
    for z, back, front, half, r in COWL:
        rings.append(ring(v((back + front) / 2, 0, z), v(1, 0, 0), LEFT, rounded_rect(front - back, 2 * half, r, count=28)))
    rig.add(loft(rings, "body", along=2))
    cheek = [(1.128, 0.835), (1.248, 0.835), (1.258, 0.94), (1.136, 0.94)]
    rig.add(extrude_outline(cheek, 0.115, 0.127, "body", round=0.004, count=16, smooth=False), mirror=True)
    for side in (-1, 1):
        rig.add(dot(v(1.165, side * 0.1275, 0.88), v(0, side, 0), 0.006, "alloy"))
        rig.add(dot(v(1.195, side * 0.1275, 1.06), v(0, side, 0), 0.006, "alloy"))
    tilt = Matrix.Rotation(math.radians(-38), 3, "Y")
    rig.add(box(v(1.266, 0, 1.128), (0.006, 0.05, 0.034), "trim_black", rotation=tilt, bevel=0.002))
    rig.add(box(v(1.2695, 0, 1.13), (0.004, 0.04, 0.022), BADGE, rotation=tilt))
    centre = v(1.295, 0, 0.972)
    body, lens = headlamp(centre, (1, 0, -0.03), 0.09, depth=0.075, shell="trim_black", bezel="trim_black", lens="lens_clear")
    rig.add(body)
    rig.headlight(lens)
    rig.add(revolve([(0.09, -0.03), (0.096, -0.02), (0.097, 0.006), (0.092, 0.012)], "trim_black", origin=centre, axis=(1, 0, -0.03), segments=28))
    rig.add(box(centre + v(0.016, 0, 0.002), (0.008, 0.15, 0.02), "alloy", bevel=0.004))
    rig.add(disc(centre + v(0.02, 0, 0.002), (1, 0, 0), 0.024, 0.006, "polished", segments=16))
    for side in (-1, 1):
        rig.add(indicator(v(1.2, side * 0.126, 1.03), v(1.205, side * 0.205, 1.03), radius=0.017))
    pod = v(1.178, 0, 1.17)
    facing = v(-0.6, 0, 0.8).normalized()
    rig.add(cover(pod, 0.05, 0.04, "trim_black", axis=(-facing.x, 0, -facing.z), dome=0.6, segments=20))
    rig.add(disc(pod + facing * 0.002, facing, 0.042, 0.004, "gauge", segments=20))
    rig.add(cover(pod + v(-0.012, 0.075, -0.012), 0.03, 0.028, "trim_black", axis=(-facing.x, 0, -facing.z), dome=0.6, segments=16))
    rig.add(rod(pod - facing * 0.03, steer.at_height(1.05), 0.012, "trim_black", segments=8))


def front_end(rig, steer):
    cowl(rig, steer)
    clamp = steer.at_height(1.05)
    bars = [v(0.93, -0.42, 1.105), v(0.955, -0.33, 1.1), v(1.035, -0.2, 1.085), clamp + v(0.005, -0.05, 0.03), clamp + v(0.005, 0.05, 0.03), v(1.035, 0.2, 1.085), v(0.955, 0.33, 1.1), v(0.93, 0.42, 1.105)]
    rig.add(sweep(bars, 0.0112, "frame_black", segments=8, per=4))
    for side in (-1, 1):
        rig.add(box(clamp + v(0.0, side * 0.04, 0.012), (0.04, 0.03, 0.04), "frame_black", bevel=0.006))
    grips = []
    for side in (-1, 1):
        inner = v(0.948, side * 0.345, 1.101)
        outer = v(0.93, side * 0.45, 1.106)
        rig.add(grip(inner, outer, radius=0.017, end="trim_black"))
        grips.append(inner.lerp(outer, 0.45))
        rig.add(box(v(0.955, side * 0.305, 1.1), (0.05, 0.04, 0.045), "trim_black", bevel=0.01))
        rig.add(lever(v(0.985, side * 0.29, 1.1), v(0.93, side * 0.42, 1.09)))
        rig.add(mirror(v(0.965, side * 0.27, 1.13), v(0.935, side * 0.34, 1.33), radius=0.046, stalk="trim_black"))
    rig.add(box(v(0.98, -0.25, 1.13), (0.04, 0.035, 0.022), "trim_black", bevel=0.006))
    rig.add(sweep([v(1.0, -0.26, 1.09), v(1.08, -0.12, 1.0), v(1.12, -0.06, 0.8), v(1.43, -0.11, 0.42)], 0.004, "rubber", segments=5, per=4))
    rig.add(sweep([v(0.98, 0.26, 1.09), v(1.06, 0.12, 0.98), v(1.05, 0.05, 0.85)], 0.004, "rubber", segments=5, per=4))
    return grips


def controls(rig):
    pegs = [v(0.565, side * 0.2, 0.335) for side in (-1, 1)]
    for peg in pegs:
        s = math.copysign(1, peg.y)
        rig.add(sweep([peg - v(0, s * 0.075, 0), peg + v(0, s * 0.045, 0)], 0.015, "rubber", segments=8, per=1))
        rig.add(extrude_outline([(0.54, 0.31), (0.6, 0.32), (0.62, 0.42), (0.57, 0.43)], s * 0.11 - 0.008, s * 0.11 + 0.008, "frame_black", round=0.003))
    rig.add(sweep([v(0.57, -0.13, 0.33), v(0.66, -0.15, 0.3), v(0.74, -0.18, 0.32)], 0.008, "frame_black", per=2))
    rig.add(sweep([v(0.57, 0.13, 0.36), v(0.67, 0.15, 0.36), v(0.73, 0.18, 0.37)], 0.007, "frame_black", per=2))
    for side in (-1, 1):
        base = v(0.18, side * 0.12, 0.45)
        rig.add(extrude_outline([(0.13, 0.42), (0.24, 0.43), (0.28, 0.55), (0.22, 0.56)], side * 0.12 - 0.006, side * 0.12 + 0.006, "frame_black", round=0.003))
        rig.add(sweep([base, base + v(0, side * 0.08, 0)], 0.013, "rubber", segments=8, per=1))
    return pegs


def build():
    front, rear = wheels()
    rig = Rig(WHEELBASE, front, rear, name="scram440")
    steer = rig.steering(RAKE, OFFSET)
    pivot = frame(rig, steer)
    swingarm(rig, pivot)
    port = engine(rig)
    exhaust(rig, port)
    forks(rig, steer)
    tank(rig)
    shrouds(rig)
    seat(rig)
    tail(rig)
    grab_rail(rig)
    side_panels(rig)
    grips = front_end(rig, steer)
    pegs = controls(rig)
    rig.rider(v(0.43, 0, seat_top(0.43) - 0.004), grips, pegs, outfit="classic", helmet="full", colors={"jacket": "textile_black", "panel": "textile_black", "helmet": "helmet_matte"})
    return rig
