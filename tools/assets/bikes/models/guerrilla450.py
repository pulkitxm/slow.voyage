import math

import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from bikekit import (
    LEFT,
    UP,
    Rig,
    capsule,
    caliper,
    chain,
    cover,
    disc,
    dot,
    ellipsoid,
    extrude_outline,
    finned,
    fork_leg,
    grip,
    headlamp,
    lever,
    loft,
    loft_path,
    loft_x,
    mirror,
    plate,
    register_material,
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

PAINT = "#d9a21b"

GLOSS = register_material("guerrilla450_gloss_black", "#0b0c0e", roughness=0.18, metallic=0.15)
SATIN = register_material("guerrilla450_satin_black", "#17181a", roughness=0.5, metallic=0.25)
WHEEL = register_material("guerrilla450_wheel", "#111214", roughness=0.32, metallic=0.4)
PURPLE = register_material("guerrilla450_purple", "#6b3fd4", roughness=0.35, metallic=0.1)
HEADER = register_material("guerrilla450_header", "#94815f", roughness=0.5, metallic=0.7)
SILENCER = register_material("guerrilla450_silencer", "#a4a7a9", roughness=0.52, metallic=0.45)
SHIELD = register_material("guerrilla450_shield", "#7f8386", roughness=0.55, metallic=0.45)
CAP = register_material("guerrilla450_cap", "#151617", roughness=0.55, metallic=0.3)
SEAT = register_material("guerrilla450_seat", "#242527", roughness=0.78, metallic=0.0)
ENGINE = register_material("guerrilla450_engine", "#1b1c1e", roughness=0.55, metallic=0.4)
EMBOSS = register_material("guerrilla450_emboss", "#2d2f31", roughness=0.4, metallic=0.5)
BOLT = register_material("guerrilla450_bolt", "#c4c7c9", roughness=0.25, metallic=0.9)
ACCENT = register_material("guerrilla450_accent", "#8c9194", roughness=0.35, metallic=0.75)
LENS = register_material("guerrilla450_lens", "#1a1e22", roughness=0.12, metallic=0.25)
DRL = register_material("guerrilla450_drl", "#dfe6ea", roughness=0.25, metallic=0.1)
RADIATOR = register_material("guerrilla450_radiator", "#0e0f10", roughness=0.6, metallic=0.3)
MESH = register_material("guerrilla450_mesh", "#3a3d40", roughness=0.55, metallic=0.5)
CAT = register_material("guerrilla450_cat", "#3d3f41", roughness=0.6, metallic=0.55)

WHEELBASE = 1.44
RAKE = 21.8
OFFSET = 0.03

TANK_SPLIT = (0.7, 0.672, 1.1)

STROKES = {
    "G": [[(3, 4.1), (2.3, 5), (0.7, 5), (0, 4.2), (0, 0.8), (0.7, 0), (2.3, 0), (3, 0.8), (3, 2.4), (1.6, 2.4)]],
    "U": [[(0, 5), (0, 0.9), (0.8, 0), (2.2, 0), (3, 0.9), (3, 5)]],
    "E": [[(3, 5), (0, 5), (0, 0), (3, 0)], [(0, 2.5), (2.3, 2.5)]],
    "R": [[(0, 0), (0, 5), (2.2, 5), (3, 4.3), (3, 3.2), (2.2, 2.5), (0, 2.5)], [(1.4, 2.5), (3, 0)]],
    "I": [[(0.6, 0), (0.6, 5)]],
    "L": [[(0, 5), (0, 0), (3, 0)]],
    "A": [[(0, 0), (1.5, 5), (3, 0)], [(0.6, 1.8), (2.4, 1.8)]],
    "O": [[(0.8, 0), (2.2, 0), (3, 0.9), (3, 4.1), (2.2, 5), (0.8, 5), (0, 4.1), (0, 0.9), (0.8, 0)]],
    "Y": [[(0, 5), (1.5, 2.4), (3, 5)], [(1.5, 2.4), (1.5, 0)]],
    "N": [[(0, 0), (0, 5), (3, 0), (3, 5)]],
    "F": [[(3, 5), (0, 5), (0, 0)], [(0, 2.6), (2.3, 2.6)]],
    "D": [[(0, 0), (0, 5), (1.9, 5), (3, 3.9), (3, 1.1), (1.9, 0), (0, 0)]],
    "4": [[(2.3, 0), (2.3, 5), (0, 1.6), (3, 1.6)]],
    "5": [[(3, 5), (0.3, 5), (0.1, 2.9), (2.2, 3.1), (3, 2.2), (3, 0.8), (2.2, 0), (0, 0.3)]],
    "0": [[(0.8, 0), (2.2, 0), (3, 0.9), (3, 4.1), (2.2, 5), (0.8, 5), (0, 4.1), (0, 0.9), (0.8, 0)]],
}
ADVANCE = {"I": 1.2}


def split_x(z):
    x0, z0, slope = TANK_SPLIT
    return x0 + slope * (z - z0)


def raycast_side(tree, x, z, side=1):
    hit = tree.ray_cast(Vector((x, side * 0.6, z)), Vector((0, -side, 0)))
    if hit[0] is None:
        return None, None
    normal = hit[1] if hit[1].y * side > 0 else -hit[1]
    return hit[0], normal


def decal_dot(tree, x, z, radius, material, sides=6, lift=0.0012, side=1, steep=0.3):
    point, normal = raycast_side(tree, x, z, side)
    if point is None or normal.y * side < steep:
        return None
    return dot(point + normal * lift, normal, radius, material, sides)


def decal_patch(tree, points, material, lift=0.0016, columns=1, rows=1, side=1):
    grid = []
    (x0, z0), (x1, z1), (x2, z2), (x3, z3) = points
    normals = []
    for i in range(columns + 1):
        s = i / columns
        bottom = (x0 + (x1 - x0) * s, z0 + (z1 - z0) * s)
        top = (x3 + (x2 - x3) * s, z3 + (z2 - z3) * s)
        row = []
        for j in range(rows + 1):
            t = j / rows
            x = bottom[0] + (top[0] - bottom[0]) * t
            z = bottom[1] + (top[1] - bottom[1]) * t
            point, normal = raycast_side(tree, x, z, side)
            if point is None:
                return None
            row.append(point + normal * lift)
            normals.append(normal)
        grid.append(row)
    bm = bmesh.new()
    verts = [[bm.verts.new(p) for p in row] for row in grid]
    index = slot(material)
    for i in range(columns):
        for j in range(rows):
            face = bm.faces.new((verts[i][j], verts[i + 1][j], verts[i + 1][j + 1], verts[i][j + 1]))
            face.material_index = index
    bm.normal_update()
    average = sum(normals, Vector()) / len(normals)
    for face in bm.faces:
        if face.normal.dot(average) < 0:
            face.normal_flip()
    return bm


def text_width(text, height, squeeze=1.0, gap=0.9):
    unit = height / 5
    total = 0.0
    for char in text:
        total += 2.0 if char == " " else ADVANCE.get(char, 3.0) * squeeze + gap
    return (total - gap) * unit


def stroke_quads(text, start, angle, height, weight, squeeze=1.0, italic=0.0, gap=0.9, serif=False, wobble=0.0):
    unit = height / 5
    a = math.radians(angle)
    along = Vector((math.cos(a), math.sin(a)))
    up = Vector((-math.sin(a), math.cos(a)))
    origin = Vector(start)
    quads = []
    cursor = 0.0
    for index, char in enumerate(text):
        if char == " ":
            cursor += 2.0
            continue
        rise = wobble * (1 if index % 2 else -1)
        lines = [list(line) for line in STROKES[char]]
        if serif:
            for line in STROKES[char]:
                if line[0] == line[-1]:
                    continue
                for end, other in ((line[0], line[1]), (line[-1], line[-2])):
                    dx = other[0] - end[0]
                    dy = other[1] - end[1]
                    if end[1] in (0, 5) and abs(dx) <= 0.35 * abs(dy):
                        lines.append([(end[0] - 0.75, end[1]), (end[0] + 0.75, end[1])])
        half = weight * unit / 2
        for line in lines:
            points = [origin + along * ((cursor + x * squeeze + italic * y) * unit) + up * ((y + rise) * unit) for x, y in line]
            for p, q in zip(points, points[1:]):
                d = q - p
                if d.length < 1e-7:
                    continue
                d.normalize()
                n = Vector((-d.y, d.x))
                p0 = p - d * half
                q0 = q + d * half
                quads.append([p0 - n * half, q0 - n * half, q0 + n * half, p0 + n * half])
        cursor += ADVANCE.get(char, 3.0) * squeeze + gap
    return quads


def decal_text(rig, tree, quads, material, side, lift=0.0024, step=0.012):
    flip = 1 if side < 0 else -1
    for quad in quads:
        corners = [(p.x * flip, p.y) for p in quad]
        length = (quad[1] - quad[0]).length
        part = decal_patch(tree, corners, material, lift=lift, columns=max(1, int(length / step)), side=side)
        if part is not None:
            rig.add(part)


def centred_text(rig, tree, text, centre, height, weight, material, side, serif=False, gap=0.9, squeeze=1.0, lift=0.0024):
    width = text_width(text, height, squeeze, gap)
    h = centre[0] if side < 0 else -centre[0]
    quads = stroke_quads(text, (h - width / 2, centre[1] - height / 2), 0.0, height, weight, squeeze=squeeze, gap=gap, serif=serif)
    decal_text(rig, tree, quads, material, side, lift=lift)


def convex_hull(points):
    pts = sorted(set((round(p[0], 6), round(p[1], 6)) for p in points))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def axes_matrix(a, b, c):
    return Matrix((a, b, c)).transposed()


def tread_blocks(rim, width, aspect, crown, count, rows, protrude=0.002, sink=0.004):
    rim_r = rim * 0.0254 / 2
    height = width * aspect
    half = width / 2
    low = (1 - crown) * height
    rise = crown * height
    bm = bmesh.new()
    index = slot("tyre")
    for phi_fraction, lateral, length, phase in rows:
        phi = math.pi * phi_fraction
        r = rim_r + low + rise * math.sin(phi)
        y = -half * math.cos(phi)
        normal = Vector((half * math.sin(phi), -rise * math.cos(phi), 0.0)).normalized()
        tangent = Vector((-normal.y, normal.x, 0.0))
        centre_local = Vector((r, y, 0.0)) + normal * ((protrude - sink) / 2)
        for k in range(count):
            theta = 2 * math.pi * (k + phase) / count
            spin = Matrix.Rotation(-theta, 3, "Y")
            frame = spin @ axes_matrix(normal, tangent, Vector((0, 0, 1)))
            centre = spin @ centre_local
            hx = (protrude + sink) / 2
            hy = lateral / 2
            hz = length / 2
            corners = []
            for sx, sy, sz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
                taper = 0.86 if sx > 0 else 1.0
                corners.append(bm.verts.new(centre + frame @ Vector((sx * hx, sy * hy * taper, sz * hz * taper))))
            for quad in ((1, 2, 6, 5), (0, 1, 5, 4), (2, 3, 7, 6), (4, 5, 6, 7), (0, 3, 2, 1)):
                face = bm.faces.new([corners[i] for i in quad])
                face.material_index = index
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def rim_stripe(rim_radius, half_width, material, inner=0.0055, steps=48):
    bm = bmesh.new()
    index = slot(material)
    for side in (-1, 1):
        y = side * half_width
        outer_verts = []
        inner_verts = []
        for k in range(steps):
            a = 2 * math.pi * k / steps
            outer_verts.append(bm.verts.new((math.cos(a) * (rim_radius - 0.001), y, math.sin(a) * (rim_radius - 0.001))))
            inner_verts.append(bm.verts.new((math.cos(a) * (rim_radius - 0.001 - inner), y, math.sin(a) * (rim_radius - 0.001 - inner))))
        for k in range(steps):
            n = (k + 1) % steps
            quad = [outer_verts[k], outer_verts[n], inner_verts[n], inner_verts[k]]
            if side < 0:
                quad.reverse()
            bm.faces.new(quad).material_index = index
    return bm


def tone_ring(side, offset, radius, inner):
    return disc(Vector((0, side * offset, 0)), LEFT, radius, 0.003, BOLT, segments=24, inner=inner)


def tank(rig):
    stations = [
        (0.62, 0.745, 0.06, 0.035, 0.035, 2.2),
        (0.69, 0.765, 0.115, 0.065, 0.06, 2.4),
        (0.78, 0.775, 0.17, 0.095, 0.11, 2.6),
        (0.88, 0.78, 0.19, 0.112, 0.125, 2.8),
        (0.98, 0.785, 0.19, 0.115, 0.125, 2.8),
        (1.06, 0.79, 0.178, 0.1, 0.12, 2.7),
        (1.12, 0.795, 0.15, 0.088, 0.11, 2.5),
        (1.155, 0.8, 0.085, 0.06, 0.08, 2.3),
    ]
    bm = loft_x(stations, "body", count=28, along=3)
    black = slot(GLOSS)
    for face in bm.faces:
        c = face.calc_center_median()
        if c.x > split_x(c.z) or c.z < TANK_SPLIT[1]:
            face.material_index = black
    tree = BVHTree.FromBMesh(bm)
    rig.add(bm)
    for row in range(15):
        z = 0.7 + row * 0.0135
        for col in range(18):
            x = split_x(z) - 0.012 - col * 0.0158 - (0.0079 if row % 2 else 0.0)
            if x < 0.635:
                continue
            reach = split_x(z) - x
            radius = 0.0068 * (1 - reach / 0.27) ** 1.4 if reach < 0.27 else 0.0
            if radius < 0.0011:
                continue
            part = decal_dot(tree, x, z, radius, PURPLE, sides=8 if radius > 0.005 else 6, lift=0.0012, side=1)
            if part is not None:
                rig.add(part, mirror=True)
    height = 0.078
    squeeze = 0.8
    gap = 0.45
    angle = math.degrees(math.atan2(1.0, TANK_SPLIT[2]))
    length = text_width("GUERRILLA", height, squeeze, gap)
    z0 = 0.655
    start = Vector((split_x(z0) - 0.008, z0))
    direction = Vector((math.cos(math.radians(angle)), math.sin(math.radians(angle))))
    end = start + direction * length
    right = stroke_quads("GUERRILLA", start, angle, height, 1.05, squeeze=squeeze, italic=0.18, gap=gap, wobble=0.08)
    decal_text(rig, tree, right, GLOSS, -1, lift=0.0024)
    left = stroke_quads("GUERRILLA", (-end.x, end.y), -angle, height, 1.05, squeeze=squeeze, italic=0.18, gap=gap, wobble=0.08)
    decal_text(rig, tree, left, GLOSS, 1, lift=0.0024)
    for side in (-1, 1):
        centred_text(rig, tree, "ROYAL", (1.035, 0.832), 0.02, 0.5, PURPLE, side, serif=True, gap=0.8)
        centred_text(rig, tree, "ENFIELD", (1.03, 0.803), 0.02, 0.5, PURPLE, side, serif=True, gap=0.8)
    rig.add(revolve([(0.0, 0.0), (0.036, 0.0), (0.036, 0.008), (0.03, 0.012), (0.0, 0.013)], SATIN, origin=(0.95, 0, 0.895), axis=(0, 0, 1), segments=16))


def seat(rig):
    path = [v(0.71, 0, 0.775), v(0.62, 0, 0.752), v(0.50, 0, 0.74), v(0.38, 0, 0.75), v(0.30, 0, 0.79), v(0.20, 0, 0.82), v(0.06, 0, 0.828), v(-0.04, 0, 0.82)]
    profiles = [
        rounded_rect(0.12, 0.05, 0.022, 24),
        rounded_rect(0.24, 0.07, 0.03, 24),
        rounded_rect(0.30, 0.085, 0.036, 24),
        rounded_rect(0.29, 0.09, 0.036, 24),
        rounded_rect(0.24, 0.07, 0.03, 24),
        rounded_rect(0.22, 0.075, 0.03, 24),
        rounded_rect(0.20, 0.075, 0.03, 24),
        rounded_rect(0.14, 0.055, 0.025, 24),
    ]
    rig.add(loft_path(path, profiles, SEAT, per=3, up=UP))
    rig.add(loft_path([v(0.34, 0, 0.775), v(0.30, 0, 0.792)], rounded_rect(0.26, 0.01, 0.004, 24), SATIN, per=2, up=UP))


def slim_indicator(rig, centre, side, facing, length=0.055, radius=0.011):
    inner = centre - v(0, side * length / 2, 0)
    outer = centre + v(0, side * length / 2, 0)
    rig.add(capsule(inner, outer, radius, radius * 0.9, SATIN, squash=1.0, segments=10, rings=2))
    rig.add(ellipsoid(centre + facing * (radius * 0.72), (0.0045, length * 0.5, radius * 0.78), "lens_clear", count=12, rows=4))
    return inner


def tail(rig):
    stations = [
        (0.33, 0.745, 0.09, 0.03, 0.035, 2.4),
        (0.26, 0.765, 0.112, 0.048, 0.048, 2.6),
        (0.12, 0.785, 0.112, 0.048, 0.042, 2.6),
        (0.0, 0.797, 0.1, 0.04, 0.036, 2.6),
        (-0.1, 0.808, 0.075, 0.03, 0.026, 2.4),
        (-0.17, 0.815, 0.035, 0.014, 0.012, 2.2),
    ]
    bm = loft_x(stations, "body", count=24, along=3)
    black = slot(SATIN)
    for face in bm.faces:
        c = face.calc_center_median()
        if abs(c.y) < 0.055 and c.z < 0.79:
            face.material_index = black
    rig.add(bm)
    rail = [v(0.25, 0.098, 0.71), v(0.2, 0.121, 0.748), v(0.08, 0.126, 0.768), v(-0.04, 0.118, 0.782), v(-0.1, 0.09, 0.786), v(-0.12, 0.06, 0.78)]
    rig.add(sweep(rail, 0.0085, SATIN, segments=8, per=4), mirror=True)
    rig.add(sweep([v(0.02, 0.122, 0.775), v(0.04, 0.105, 0.74)], 0.007, SATIN, segments=6, per=1), mirror=True)
    rig.add(loft_x([(-0.1, 0.775, 0.06, 0.02, 0.02, 2.6), (-0.15, 0.773, 0.048, 0.018, 0.016, 2.6), (-0.19, 0.768, 0.036, 0.014, 0.012, 2.5)], SATIN, count=16, along=1))
    rig.taillight(loft_path([v(-0.158, -0.042, 0.787), v(-0.158, 0.042, 0.787)], rounded_rect(0.018, 0.011, 0.005, 12), "lens_tail", per=1, up=v(-0.3, 0, 1)))
    bracket = [v(-0.17, 0, 0.765), v(-0.24, 0, 0.752), v(-0.295, 0, 0.73), v(-0.325, 0, 0.7)]
    rig.add(loft_path(bracket, rounded_rect(0.05, 0.012, 0.005, 12), SATIN, per=3, up=UP))
    holder = [(-0.088, -0.062), (0.088, -0.062), (0.088, 0.058), (-0.088, 0.058)]
    tilt = math.radians(12)
    rig.add(plate(holder, SATIN, origin=v(-0.335, 0, 0.64), u=(0, 1, 0), w=(-math.sin(tilt), 0, math.cos(tilt)), depth=0.006, round=0.002))
    rig.add(disc(v(-0.352, 0, 0.552), (-1, 0, 0.1), 0.019, 0.008, SATIN, segments=14))
    rig.add(disc(v(-0.357, 0, 0.552), (-1, 0, 0.1), 0.016, 0.004, "lens_tail", segments=14))
    for side in (-1, 1):
        inner = slim_indicator(rig, v(-0.262, side * 0.118, 0.736), side, v(-1, 0, 0), length=0.05, radius=0.01)
        rig.add(rod(v(-0.262, side * 0.02, 0.742), inner, 0.006, SATIN, segments=6))


def side_panels(rig):
    outline_points = [(0.46, 0.585), (0.66, 0.6), (0.7, 0.64), (0.62, 0.66), (0.47, 0.645)]
    for side in (-1, 1):
        y0, y1 = (0.1, 0.122) if side > 0 else (-0.122, -0.1)
        panel = extrude_outline(outline_points, y0, y1, "body", round=0.008, count=24, smooth=True)
        tree = BVHTree.FromBMesh(panel)
        rig.add(panel)
        width = text_width("GUERRILLA", 0.017, 0.9, 0.5) + 0.006 + text_width("450", 0.022, 0.9, 0.5)
        h0 = 0.585 - width / 2 if side < 0 else -0.585 - width / 2
        quads = stroke_quads("GUERRILLA", (h0, 0.613), 0.0, 0.017, 0.9, squeeze=0.9, italic=0.2, gap=0.5)
        decal_text(rig, tree, quads, GLOSS, side, lift=0.0015)
        h1 = h0 + text_width("GUERRILLA", 0.017, 0.9, 0.5) + 0.006
        quads = stroke_quads("450", (h1, 0.611), 0.0, 0.022, 1.0, squeeze=0.9, italic=0.2, gap=0.5)
        decal_text(rig, tree, quads, PURPLE, side, lift=0.0015)
    cover_outline = [(0.5, 0.6), (0.485, 0.655), (0.33, 0.715), (0.14, 0.752), (-0.06, 0.772), (-0.06, 0.735), (0.04, 0.685), (0.14, 0.645), (0.24, 0.605), (0.33, 0.572), (0.43, 0.566)]
    rig.add(extrude_outline(cover_outline, 0.086, 0.099, SATIN, round=0.004, count=32, smooth=True), mirror=True)
    grid = []
    axle = rig.rear_axle
    for k in range(9):
        a = math.radians(48 + 66 * k / 8)
        row = []
        for j in range(5):
            y = (j - 2) * 0.044
            r = rig.rear_radius + 0.08 - abs(y) * 0.12
            row.append(v(axle.x + math.cos(a) * r, y, axle.z + math.sin(a) * r))
        grid.append(row)
    rig.add(shell(grid, 0.004, SATIN))


def frame(rig, steer):
    head_top = steer.at_height(0.93)
    head_bottom = steer.at_height(0.76)
    rig.add(rod(head_bottom - steer.direction * 0.02, head_top + steer.direction * 0.01, 0.028, SATIN, segments=14))
    spar = [head_top + v(-0.02, 0.03, -0.03), v(1.0, 0.088, 0.715), v(0.82, 0.105, 0.668), v(0.64, 0.115, 0.612), v(0.565, 0.12, 0.565), v(0.535, 0.122, 0.51)]
    rig.add(sweep(spar, 0.014, SATIN, segments=10, per=3), mirror=True)
    down = [head_bottom + v(-0.01, 0.03, 0.0), v(1.06, 0.07, 0.62), v(1.03, 0.085, 0.47), v(1.0, 0.09, 0.38)]
    rig.add(sweep(down, 0.015, SATIN, segments=10, per=4), mirror=True)
    upper = [v(0.62, 0.115, 0.615), v(0.45, 0.105, 0.69), v(0.25, 0.1, 0.74), v(0.05, 0.085, 0.775), v(-0.12, 0.06, 0.775)]
    rig.add(sweep(upper, 0.012, SATIN, segments=8, per=4), mirror=True)
    lower = [v(0.52, 0.12, 0.52), v(0.38, 0.115, 0.6), v(0.2, 0.105, 0.69), v(0.05, 0.09, 0.765)]
    rig.add(sweep(lower, 0.011, SATIN, segments=8, per=4), mirror=True)
    pivot_plate = [(0.455, 0.39), (0.53, 0.36), (0.6, 0.42), (0.6, 0.55), (0.55, 0.6), (0.49, 0.575), (0.45, 0.5)]
    rig.add(extrude_outline(pivot_plate, 0.105, 0.128, SATIN, round=0.006, count=24, smooth=True), mirror=True)
    rig.add(rod(v(0.49, -0.135, 0.47), v(0.49, 0.135, 0.47), 0.012, BOLT, segments=10))
    rig.add(rod(v(0.62, -0.12, 0.6), v(0.62, 0.12, 0.6), 0.012, SATIN, segments=8))
    rig.add(rod(v(0.24, -0.1, 0.735), v(0.24, 0.1, 0.735), 0.01, SATIN, segments=8))
    rig.add(rod(v(0.29, -0.03, 0.56), v(0.27, -0.03, 0.66), 0.008, SATIN, segments=6), mirror=True)
    rig.add(rod(v(0.27, -0.03, 0.66), v(0.24, -0.06, 0.73), 0.008, SATIN, segments=6), mirror=True)


def engine(rig):
    case = [(0.55, 0.4), (0.565, 0.3), (0.61, 0.235), (0.69, 0.205), (0.9, 0.205), (0.965, 0.23), (0.995, 0.3), (0.99, 0.38), (0.95, 0.435), (0.86, 0.45), (0.76, 0.475), (0.65, 0.5), (0.58, 0.48)]
    rig.add(extrude_outline(case, -0.1, 0.1, ENGINE, round=0.02, count=40, smooth=True))
    big = (0.7, 0.318, 0.1)
    small = (0.808, 0.343, 0.058)
    lobes = []
    for cx, cz, r in (big, small):
        for k in range(40):
            a = 2 * math.pi * k / 40
            lobes.append((cx + math.cos(a) * r, cz + math.sin(a) * r))
    pear = convex_hull(lobes)
    clutch_bm = extrude_outline(pear, -0.128, -0.1, ENGINE, round=0.012, count=44, smooth=True)
    tree = BVHTree.FromBMesh(clutch_bm)
    rig.add(clutch_bm)
    centred_text(rig, tree, "ROYAL", (big[0], 0.346), 0.02, 0.7, EMBOSS, -1, serif=True, gap=0.8, lift=0.0018)
    centred_text(rig, tree, "ENFIELD", (big[0] - 0.002, 0.314), 0.02, 0.7, EMBOSS, -1, serif=True, gap=0.8, lift=0.0018)
    centre = (sum(p[0] for p in pear) / len(pear), sum(p[1] for p in pear) / len(pear))
    for k in range(13):
        p = pear[int(k * len(pear) / 13)]
        dx = centre[0] - p[0]
        dz = centre[1] - p[1]
        length = math.hypot(dx, dz)
        rig.add(dot(v(p[0] + dx / length * 0.017, -0.1287, p[1] + dz / length * 0.017), (0, -1, 0), 0.0042, BOLT, sides=6))
    rig.add(cover(v(small[0], -0.128, small[1]), 0.036, 0.006, ENGINE, axis=(0, -1, 0), dome=0.5, segments=16))
    rig.add(disc(v(small[0], -0.1342, small[1]), (0, -1, 0), 0.012, 0.003, ACCENT, segments=6))
    rig.add(cover(v(0.93, -0.1, 0.29), 0.04, 0.02, ENGINE, axis=(0, -1, 0), dome=0.6, segments=14))
    rig.add(cover(v(0.6, -0.1, 0.26), 0.022, 0.016, ACCENT, axis=(0, -1, 0), dome=0.5, segments=12))
    rig.add(cover(v(0.74, 0.1, 0.36), 0.1, 0.03, ENGINE, axis=(0, 1, 0), dome=0.5, segments=24))
    rig.add(extrude_outline([(0.54, 0.34), (0.62, 0.33), (0.66, 0.38), (0.62, 0.45), (0.55, 0.44)], 0.1, 0.13, ENGINE, round=0.01, count=20, smooth=True))
    tilt = math.radians(8)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    base = v(0.87, 0, 0.44)
    rig.add(finned(base, axis, 0.125, (0.056, 0.062), (0.0585, 0.0645), 3, ENGINE, ACCENT, shape="square", corner=0.3, pitch_ratio=0.07, count=20))
    head = base + axis * 0.125
    rig.add(finned(head, axis, 0.07, (0.066, 0.07), (0.0675, 0.0715), 1, ENGINE, ACCENT, shape="square", corner=0.22, pitch_ratio=0.08, count=20))
    top = head + axis * 0.07
    rig.add(finned(top, axis, 0.022, (0.062, 0.066), (0.062, 0.066), 1, ENGINE, shape="square", corner=0.35, pitch_ratio=0.5, taper=0.85, count=20))
    for dx in (-0.024, 0.026):
        rig.add(rod(head + v(dx, -0.07, 0.008), head + v(dx + 0.006, -0.07, 0.078), 0.0115, ENGINE, segments=8))
    rig.add(rod(top + axis * 0.02, top + axis * 0.045, 0.012, ACCENT, segments=10))
    for k in range(3):
        rig.add(dot(head + v(-0.05 + k * 0.05, -0.0722, 0.035), (0, -1, 0), 0.0045, BOLT, sides=6))
    rig.add(loft_x([(0.6, 0.585, 0.06, 0.05, 0.05, 3.0), (0.68, 0.6, 0.085, 0.07, 0.07, 3.2), (0.8, 0.605, 0.085, 0.06, 0.07, 3.2), (0.86, 0.61, 0.06, 0.04, 0.05, 3.0)], ENGINE, count=16, along=2))
    rig.add(box(v(0.98, 0, 0.66), (0.12, 0.13, 0.05), ENGINE))
    rig.add(rod(v(0.84, 0, 0.6), v(0.74, 0, 0.625), 0.03, ACCENT, segments=12))
    for y, points in ((-0.09, [v(0.97, -0.06, 0.665), v(0.86, -0.09, 0.64), v(0.74, -0.095, 0.655), v(0.62, -0.085, 0.64)]), (0.09, [v(0.97, 0.06, 0.665), v(0.86, 0.09, 0.64), v(0.74, 0.095, 0.655), v(0.62, 0.085, 0.64)])):
        rig.add(sweep(points, 0.006, "rubber", segments=6, per=3))
    rig.add(sweep([v(1.07, -0.06, 0.69), v(1.0, -0.065, 0.66), v(0.95, -0.06, 0.63)], 0.012, "rubber", segments=8, per=3))
    rig.add(sweep([v(1.06, 0.07, 0.44), v(1.0, 0.085, 0.4), v(0.96, 0.09, 0.36)], 0.011, "rubber", segments=8, per=3))
    for z in (0.23, 0.215):
        rig.add(rod(v(0.79, -0.02, z), v(0.79, 0.02, z), 0.012, BOLT, segments=6))


def radiator(rig):
    lean = math.radians(15)
    n = Vector((math.cos(lean), 0, -math.sin(lean)))
    w = Vector((math.sin(lean), 0, math.cos(lean)))
    y = Vector((0, 1, 0))
    c = v(1.1, 0, 0.565)
    frame = axes_matrix(n, y, w)
    rig.add(box(c, (0.05, 0.26, 0.29), RADIATOR, rotation=frame))
    face = c + n * 0.025
    rig.add(box(face + w * 0.143, (0.008, 0.268, 0.012), SATIN, rotation=frame))
    rig.add(box(face - w * 0.143, (0.008, 0.268, 0.012), SATIN, rotation=frame))
    for k in range(13):
        t = -0.13 + 0.26 * k / 12
        rig.add(box(face + w * t, (0.003, 0.25, 0.0025), MESH, rotation=frame))
    for k in range(11):
        s = -0.12 + 0.24 * k / 10
        rig.add(box(face + y * s, (0.003, 0.0025, 0.27), MESH, rotation=frame))
    rig.add(revolve([(0.0, 0.0), (0.016, 0.0), (0.016, 0.014), (0.012, 0.018), (0.0, 0.018)], BOLT, origin=c - n * 0.01 + w * 0.145 + y * -0.09, axis=w, segments=12))
    for side in (-1, 1):
        rows = []
        for k in range(7):
            s = k / 6
            t = -0.01 + 0.185 * s
            back = -0.09 - 0.1 * s * s
            outward = 0.152 + 0.012 * s
            profile = [(0.032, 0.112), (0.034, 0.138), (0.006, outward), (-0.05, outward + 0.004), (back, outward - 0.002)]
            rows.append([c + n * a + y * (side * b) + w * t for a, b in profile])
        part = shell(rows, 0.004, GLOSS)
        rig.add(part)


def exhaust(rig):
    port = v(0.97, -0.03, 0.58)
    pipe = [port, v(1.0, -0.045, 0.5), v(1.012, -0.05, 0.38), v(0.995, -0.055, 0.265), v(0.94, -0.06, 0.205), v(0.85, -0.06, 0.19)]
    rig.add(sweep(pipe, 0.021, HEADER, segments=12, per=5))
    rig.add(loft_x([(0.87, 0.19, 0.035, 0.025, 0.025, 2.0, -0.055), (0.84, 0.19, 0.07, 0.03, 0.028, 4.0, -0.03), (0.62, 0.19, 0.07, 0.03, 0.028, 4.0, -0.03), (0.59, 0.19, 0.035, 0.022, 0.022, 2.0, -0.06)], CAT, count=16, along=1))
    for x in (0.8, 0.7):
        rig.add(box(v(x, -0.1, 0.19), (0.008, 0.004, 0.05), SATIN))
    front = v(0.47, -0.155, 0.262)
    rear = v(0.045, -0.165, 0.42)
    link = [v(0.6, -0.065, 0.19), v(0.55, -0.11, 0.205), v(0.5, -0.145, 0.235), front + v(0.005, 0, 0)]
    rig.add(sweep(link, 0.024, CAP, segments=12, per=3))
    section = [(0.05, -0.044), (0.05, 0.044), (0.012, 0.06), (-0.042, 0.052), (-0.05, 0.0), (-0.042, -0.052), (0.012, -0.06)]
    stations = [(0.0, 0.5, 0.52), (0.06, 0.9, 0.9), (0.14, 0.97, 0.97), (0.92, 1.0, 1.0), (0.925, 0.94, 0.94), (1.0, 0.92, 0.92)]
    rings = []
    for t, sy, sz in stations:
        centre = front.lerp(rear, t)
        profile = [(-a * sy, b * sz) for a, b in section]
        profile.reverse()
        rings.append(ring(centre, LEFT, UP, profile))
    rig.add(loft(rings, [SILENCER, SILENCER, SILENCER, CAP, CAP], caps=True, cap_material=CAP))
    rig.add(disc(rear + v(-0.004, 0.005, 0.012), (-1, 0, 0), 0.019, 0.006, "rubber", segments=12))
    can_axis = (rear - front).normalized()
    rig.add(box(front.lerp(rear, 0.4) + v(0, -0.0525, -0.004), (0.2, 0.006, 0.074), SHIELD, rotation=axes_matrix(can_axis, LEFT, can_axis.cross(LEFT))))
    for t in (0.3, 0.62):
        rig.add(dot(front.lerp(rear, t) + v(0, -0.0558, 0.012), (0, -1, 0), 0.0055, BOLT, sides=8))
    rig.add(rod(front.lerp(rear, 0.62) + v(0, 0.04, 0.05), v(0.24, -0.11, 0.6), 0.008, SATIN, segments=6))


def swingarm(rig, pivot):
    axle = rig.rear_axle
    for side in (-1, 1):
        y = side * 0.115
        path = [v(pivot.x, y, pivot.z), v(pivot.x - 0.2, y, (pivot.z * 0.6 + axle.z * 0.4)), v(axle.x + 0.02, y, axle.z)]
        rig.add(loft_path(path, [rounded_rect(0.036, 0.09, 0.012, 12), rounded_rect(0.034, 0.075, 0.012, 12), rounded_rect(0.03, 0.05, 0.01, 12)], SATIN, per=3, up=UP))
        rig.add(rod(v(axle.x, side * 0.095, axle.z), v(axle.x, side * 0.138, axle.z), 0.012, BOLT, segments=8))
    rig.add(rod(v(pivot.x - 0.08, -0.115, pivot.z - 0.02), v(pivot.x - 0.08, 0.115, pivot.z - 0.02), 0.018, SATIN, segments=8))
    guard = [v(pivot.x - 0.06, 0.142, pivot.z + 0.035), v(0.25, 0.145, 0.405), v(0.06, 0.142, 0.36)]
    rig.add(loft_path(guard, [rounded_rect(0.03, 0.006, 0.002, 8), rounded_rect(0.06, 0.006, 0.002, 8), rounded_rect(0.045, 0.006, 0.002, 8)], SATIN, per=3, up=LEFT))
    rig.add(loft_path([guard[0] + v(0, -0.015, 0.012), guard[1] + v(0, -0.02, 0.028), guard[2] + v(0, -0.02, 0.022)], rounded_rect(0.045, 0.004, 0.002, 8), SATIN, per=3, up=UP))
    lower = v(0.47, 0, 0.452)
    upper = v(0.29, 0, 0.552)
    rig.add(shock(lower, upper, body_r=0.019, spring_r=0.033, wire_r=0.0052, coils=7, spring=(0.14, 0.8), body=ENGINE, spring_material=BOLT, eye=SATIN))
    rig.add(rod(lower, v(pivot.x - 0.08, 0, pivot.z - 0.02), 0.012, SATIN, segments=6))
    grid = []
    for k in range(10):
        a = math.radians(12 + 62 * k / 9)
        row = []
        for j in range(5):
            y = (j - 2) * 0.05
            r = rig.rear_radius + 0.03 - abs(y) * 0.1
            row.append(v(axle.x + math.cos(a) * r, y, axle.z + math.sin(a) * r))
        grid.append(row)
    rig.add(shell(grid, 0.004, SATIN))
    rig.add(rod(v(axle.x + 0.24, 0.1, axle.z + 0.08), v(axle.x + 0.25, 0.115, axle.z + 0.08), 0.008, SATIN, segments=6))


def front_end(rig, steer):
    axle = rig.front_axle
    top_z = 0.935
    lower_z = 0.79
    slider_top = 0.6
    for side in (-1, 1):
        y = side * 0.098
        foot = axle + v(0, y, 0)
        top = steer.leg(top_z) + v(0, y, 0)
        slider_len = (steer.leg(slider_top) - axle).length
        rig.add(fork_leg(top, foot, stanchion=0.0215, slider=0.03, slider_len=slider_len, upper=SATIN, lower=SATIN, seal="rubber", cap=SATIN, segments=14))
        d = steer.direction
        pleats = []
        length = (steer.leg(lower_z) - steer.leg(slider_top)).length - 0.01
        count = 7
        for k in range(count * 2 + 1):
            pleats.append((0.036 if k % 2 == 0 else 0.03, length * k / (count * 2)))
        rig.add(revolve([(0.0, -0.002)] + pleats + [(0.0, length + 0.002)], "rubber", origin=steer.leg(slider_top) + v(0, y, 0) + d * 0.005, axis=d, segments=14))
        rig.add(plate([(-0.008, -0.03), (0.008, -0.03), (0.008, 0.03), (-0.008, 0.03)], "lens_amber", origin=steer.leg(0.45) + v(0.032, y, 0), u=(0, 1, 0), w=d, depth=0.004))
    for z, thick in ((top_z - 0.01, 0.024), (lower_z, 0.032)):
        rig.add(triple_clamp(steer.leg(z) + v(-0.015, 0, 0), steer.direction, 0.098, SATIN, thickness=thick, radius=0.03))
    front = rig.front_radius + 0.016
    grid = []
    for k in range(12):
        a = math.radians(38 + 112 * k / 11)
        row = []
        for j in range(7):
            psi = math.radians(-72 + 144 * j / 6)
            r = front - 0.042 * (1 - math.cos(psi))
            row.append(v(axle.x + math.cos(a) * r, 0.069 * math.sin(psi), axle.z + math.sin(a) * r))
        grid.append(row)
    rig.add(shell(grid, 0.004, GLOSS))
    for side in (-1, 1):
        stay_top = axle + v(math.cos(math.radians(100)) * (front - 0.02), side * 0.07, math.sin(math.radians(100)) * (front - 0.02))
        rig.add(sweep([axle + v(-0.03, side * 0.08, 0.09), axle + v(-0.035, side * 0.078, 0.18), stay_top], 0.006, GLOSS, segments=6, per=2))
    rig.add(caliper(axle, 0.155, 0.075, angle=140, span=0.085, height=0.045, width=0.05, material=SATIN))
    rig.add(rod(axle + v(-0.02, 0.068, 0.0), axle + v(-0.07, 0.078, 0.11), 0.008, SATIN, segments=6))
    rig.add(box(axle + v(-0.045, -0.074, 0.045), (0.018, 0.012, 0.024), SATIN))
    lamp_centre = v(1.325, 0, 0.865)
    lamp_axis = v(1, 0, -0.04).normalized()
    lamp_up = v(0.04, 0, 1).normalized()
    body, lens = headlamp(lamp_centre, lamp_axis, 0.09, depth=0.085, shell=GLOSS, bezel=GLOSS, lens=LENS, segments=28)
    rig.add(body)
    rig.headlight(lens)
    ring_points = []
    for k in range(25):
        a = math.radians(-60 + 300 * k / 24)
        ring_points.append(lamp_centre + lamp_axis * 0.0118 + lamp_up * (math.sin(a) * 0.071) + v(0, math.cos(a) * 0.071, 0))
    rig.add(sweep(ring_points, 0.0032, DRL, segments=5, per=1))
    projector = lamp_centre + lamp_up * 0.022
    rig.add(disc(projector + lamp_axis * 0.0165, lamp_axis, 0.027, 0.004, BOLT, segments=20, inner=0.019))
    rig.add(disc(projector + lamp_axis * 0.016, lamp_axis, 0.0195, 0.003, GLOSS, segments=20))
    for k, width in enumerate((0.1, 0.086, 0.064)):
        rig.add(box(lamp_centre + lamp_axis * 0.0135 - lamp_up * (0.022 + k * 0.015), (0.003, width, 0.0035), ACCENT))
    for side in (-1, 1):
        mount = steer.leg(0.86) + v(0, side * 0.098, 0)
        rig.add(sweep([mount + v(0, side * 0.025, 0), lamp_centre + v(-0.04, side * 0.07, 0.0), lamp_centre + v(-0.02, side * 0.083, 0.0)], 0.009, SATIN, segments=6, per=3))
        indicator_centre = v(lamp_centre.x - 0.075, side * 0.178, lamp_centre.z + 0.03)
        inner = slim_indicator(rig, indicator_centre, side, v(1, 0, 0), length=0.055, radius=0.0105)
        rig.add(rod(steer.leg(indicator_centre.z) + v(0.0, side * 0.115, 0), inner, 0.006, SATIN, segments=6))
    dash = steer.leg(1.03) + v(0.07, 0, 0.0)
    dash_axis = v(-0.45, 0, 0.9).normalized()
    rig.add(revolve([(0.0, -0.03), (0.045, -0.028), (0.054, -0.005), (0.054, 0.006), (0.0, 0.006)], SATIN, origin=dash, axis=dash_axis, segments=24))
    rig.add(disc(dash + dash_axis * 0.007, dash_axis, 0.045, 0.002, "gauge", segments=24))
    rig.add(rod(dash - dash_axis * 0.025, steer.leg(top_z) + v(0.02, 0, 0.0), 0.01, SATIN, segments=6))
    clamp = steer.at_height(1.02) + v(0.01, 0, 0)
    grips = [v(1.04, side * 0.362, 1.06) for side in (-1, 1)]
    bar = [v(1.035, -0.425, 1.062), v(1.045, -0.3, 1.06), v(1.085, -0.15, 1.045), clamp + v(0, -0.04, 0), clamp + v(0, 0.04, 0), v(1.085, 0.15, 1.045), v(1.045, 0.3, 1.06), v(1.035, 0.425, 1.062)]
    rig.add(sweep(bar, 0.011, SATIN, segments=10, per=4))
    for side in (-1, 1):
        rig.add(rod(steer.at_height(top_z) + v(0.0, side * 0.04, 0), clamp + v(0, side * 0.04, -0.005), 0.014, SATIN, segments=8))
        rig.add(box(clamp + v(0, side * 0.04, 0.006), (0.04, 0.032, 0.022), SATIN))
        inner = v(1.046, side * 0.3, 1.06)
        outer = v(1.036, side * 0.428, 1.062)
        rig.add(grip(inner, outer, radius=0.017, material="rubber", end=SATIN))
        rig.add(box(v(1.05, side * 0.276, 1.06), (0.05, 0.036, 0.045), SATIN))
        rig.add(dot(v(1.076, side * 0.27, 1.068), (1, 0, 0.2), 0.006, ACCENT if side < 0 else "lens_tail", sides=6))
        rig.add(lever(v(1.075, side * 0.275, 1.065), v(1.095, side * 0.42, 1.05), material=SATIN))
        base = v(1.06, side * 0.29, 1.085)
        elbow = base + v(-0.004, side * 0.004, 0.115)
        rig.add(sweep([base, base + v(-0.002, 0, 0.06), elbow], 0.0058, SATIN, segments=6, per=2))
        rig.add(mirror(elbow, v(1.045, side * 0.34, 1.255), radius=0.05, material=GLOSS, stalk=SATIN, facing=(-1, 0, 0.1)))
        if side < 0:
            rig.add(revolve([(0.0, 0.0), (0.024, 0.0), (0.024, 0.03), (0.0, 0.03)], SATIN, origin=(1.085, -0.24, 1.075), axis=(0, 0, 1), segments=12))
    rig.add(sweep([v(1.075, 0.27, 1.06), v(1.13, 0.2, 0.98), v(1.12, 0.13, 0.86), v(1.02, 0.11, 0.72), v(0.92, 0.105, 0.52)], 0.0035, "rubber", segments=5, per=4))
    rig.add(sweep([v(1.075, -0.27, 1.06), v(1.13, -0.19, 0.98), v(1.11, -0.11, 0.85), v(0.96, -0.075, 0.7), v(0.84, -0.06, 0.63)], 0.0035, "rubber", segments=5, per=4))
    rig.add(sweep([v(1.09, 0.25, 1.045), v(1.16, 0.15, 0.95), steer.leg(0.72) + v(0.03, 0.128, 0), steer.leg(0.5) + v(0.02, 0.128, 0), axle + v(-0.06, 0.1, 0.11)], 0.004, "rubber", segments=5, per=4))
    rig.add(disc(v(1.05, 0.05, 0.39), (1, 0, -0.25), 0.032, 0.02, SATIN, segments=16))
    rig.add(rod(v(1.04, 0.05, 0.39), v(1.02, 0.08, 0.42), 0.005, SATIN, segments=6))
    return grips


def controls(rig):
    pegs = []
    for side in (-1, 1):
        y = side * 0.165
        peg = v(0.53, y, 0.375)
        pegs.append(peg)
        rig.add(plate([(0.5, 0.36), (0.58, 0.35), (0.6, 0.42), (0.54, 0.5), (0.48, 0.47)], SATIN, origin=(0, side * 0.128 - (0.008 if side < 0 else 0.0), 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.008, round=0.002))
        rig.add(sweep([v(0.53, side * 0.128, 0.375), v(0.53, side * 0.215, 0.375)], 0.014, "rubber", segments=8, per=1))
    rig.add(lever(v(0.55, -0.14, 0.4), v(0.68, -0.15, 0.34), material=SATIN, width=0.014))
    rig.add(lever(v(0.55, 0.15, 0.39), v(0.66, 0.16, 0.37), material=SATIN, width=0.012))
    rig.add(rod(v(0.56, 0.11, 0.27), v(0.3, 0.155, 0.235), 0.011, SATIN, segments=8))
    rig.add(box(v(0.29, 0.158, 0.232), (0.05, 0.032, 0.008), SATIN))
    rig.add(box(v(0.56, 0.11, 0.275), (0.04, 0.02, 0.03), SATIN))
    return pegs


def build():
    front_tread = tread_blocks(17, 0.12, 0.7, 0.6, 36, [(0.5, 0.026, 0.026, 0.0), (0.32, 0.022, 0.022, 0.5), (0.68, 0.022, 0.022, 0.5), (0.15, 0.016, 0.024, 0.0), (0.85, 0.016, 0.024, 0.0)])
    rear_tread = tread_blocks(17, 0.16, 0.6, 0.5, 36, [(0.5, 0.034, 0.03, 0.0), (0.32, 0.03, 0.026, 0.5), (0.68, 0.03, 0.026, 0.5), (0.15, 0.022, 0.03, 0.0), (0.85, 0.022, 0.03, 0.0)])
    rim_r = 17 * 0.0127
    rig = Rig(
        WHEELBASE,
        front=dict(rim=17, width=0.12, aspect=0.7, kind="cast", spokes=5, shape="twin", split=0.3, root=0.019, tip=0.0095, thickness=0.012, hub_radius=0.05, rim_metal=WHEEL, crown=0.6, hub_width=0.055, rotors=[{"side": 1, "radius": 0.155, "inner": 0.1, "offset": 0.075, "holes": 36, "carrier": WHEEL, "bolts": 5}], extra=[front_tread, rim_stripe(rim_r, 0.12 * 0.34 + 0.0045, PURPLE), tone_ring(-1, 0.062, 0.062, 0.051)]),
        rear=dict(rim=17, width=0.16, aspect=0.6, kind="cast", spokes=5, shape="twin", split=0.3, root=0.021, tip=0.0105, thickness=0.013, hub_radius=0.055, rim_metal=WHEEL, crown=0.5, hub_width=0.07, rotors=[{"side": -1, "radius": 0.135, "inner": 0.085, "offset": 0.088, "holes": 30, "carrier": WHEEL, "bolts": 5, "hub_radius": 0.04}], sprocket_spec={"side": 1, "teeth": 41, "radius": 0.098, "offset": 0.115, "material": SATIN}, extra=[rear_tread, rim_stripe(rim_r, 0.16 * 0.34 + 0.0045, PURPLE), tone_ring(-1, 0.074, 0.06, 0.05)]),
        name="guerrilla450",
    )
    steer = rig.steering(rake=RAKE, offset=OFFSET)
    pivot = v(0.49, 0, 0.47)
    frame(rig, steer)
    engine(rig)
    radiator(rig)
    exhaust(rig)
    swingarm(rig, pivot)
    rig.add(chain(rig.rear_axle + v(0, 0.115, 0), 0.094, v(0.58, 0.115, 0.38), 0.038, 0.115, detail="band"))
    rig.add(caliper(rig.rear_axle, 0.135, -0.088, angle=300, span=0.07, height=0.04, width=0.045, material=SATIN))
    tank(rig)
    seat(rig)
    tail(rig)
    side_panels(rig)
    grips = front_end(rig, steer)
    pegs = controls(rig)
    rig.rider(v(0.52, 0, 0.785), grips, pegs, outfit="classic", helmet="full")
    return rig
