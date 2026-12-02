import math

import bmesh
import bpy
from mathutils import Matrix

from bikekit import (
    LEFT,
    UP,
    Rig,
    box,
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
    slot,
    sweep,
    triple_clamp,
    v,
)

PAINT = "#1aa0c8"

register_material("continental650_black", "#0c0d0f", roughness=0.22, metallic=0.35)
register_material("continental650_pin", "#e9e8e2", roughness=0.3, metallic=0.1)
register_material("continental650_satin", "#c4c2bc", roughness=0.26, metallic=1.0)
register_material("continental650_rim", "#141517", roughness=0.3, metallic=0.6)
register_material("continental650_gold", "#c79a3a", roughness=0.3, metallic=0.8)
register_material("continental650_rib", "#0a0a0a", roughness=0.8, metallic=0.0)
register_material("continental650_finblack", "#111213", roughness=0.62, metallic=0.15)
register_material("continental650_lip", "#d9dcde", roughness=0.18, metallic=1.0)
register_material("continental650_script", "#8f9396", roughness=0.42, metallic=1.0)
register_material("continental650_dial", "#f2f1ea", roughness=0.4, metallic=0.0)
register_material("continental650_needle", "#d4221a", roughness=0.35, metallic=0.0)
register_material("continental650_lcd", "#5d6b63", roughness=0.2, metallic=0.1)

WHEELBASE = 1.398
RAKE = 24.0
OFFSET = 0.033
FORK_Y = 0.095
SPLIT_X = 0.925
SPLIT_Z = 0.85
SPLIT_TILT = math.radians(21.0)
CAP = (0.862, -0.012)


def hermite(table, x):
    xs = [p[0] for p in table]
    if x <= xs[0]:
        return table[0][1]
    if x >= xs[-1]:
        return table[-1][1]
    i = max(k for k in range(len(xs) - 1) if xs[k] <= x)
    x0, y0 = table[i]
    x1, y1 = table[i + 1]

    def slope(k):
        a = table[max(0, k - 1)]
        b = table[min(len(table) - 1, k + 1)]
        return (b[1] - a[1]) / (b[0] - a[0])

    h = x1 - x0
    t = (x - x0) / h
    m0 = slope(i) * h
    m1 = slope(i + 1) * h
    t2 = t * t
    t3 = t2 * t
    return (2 * t3 - 3 * t2 + 1) * y0 + (t3 - 2 * t2 + t) * m0 + (-2 * t3 + 3 * t2) * y1 + (t3 - t2) * m1


TANK_TOP = [(0.528, 0.836), (0.536, 0.855), (0.555, 0.871), (0.59, 0.888), (0.65, 0.91), (0.74, 0.927), (0.84, 0.937), (0.93, 0.938), (1.0, 0.933), (1.05, 0.921), (1.08, 0.905), (1.098, 0.88), (1.108, 0.85), (1.112, 0.822)]
TANK_BOTTOM = [(0.528, 0.776), (0.54, 0.762), (0.57, 0.753), (0.66, 0.747), (0.9, 0.747), (1.0, 0.752), (1.06, 0.765), (1.09, 0.782), (1.104, 0.8), (1.112, 0.818)]
TANK_HALF = [(0.528, 0.07), (0.54, 0.09), (0.57, 0.106), (0.64, 0.122), (0.74, 0.14), (0.84, 0.15), (0.94, 0.148), (1.01, 0.13), (1.06, 0.098), (1.09, 0.066), (1.104, 0.04), (1.112, 0.01)]


def smooth_bump(x, a, b, edge):
    if x <= a - edge or x >= b + edge:
        return 0.0
    if a <= x <= b:
        return 1.0
    t = (x - (a - edge)) / edge if x < a else ((b + edge) - x) / edge
    return t * t * (3 - 2 * t)


def tank_profile(half, up, down, count):
    points = []
    for k in range(count):
        t = 2 * math.pi * k / count
        c = math.cos(t)
        s = math.sin(t)
        e = 2 / (3.4 if s > 0 else 2.3)
        points.append((half * math.copysign(abs(c) ** e, c), (up if s > 0 else down) * math.copysign(abs(s) ** e, s)))
    return points


def tank_ring(xc, count=40):
    top = hermite(TANK_TOP, xc)
    bottom = hermite(TANK_BOTTOM, xc)
    half = max(0.006, hermite(TANK_HALF, xc))
    zc = bottom + (top - bottom) * 0.56
    up = max(0.004, top - zc)
    down = max(0.004, zc - bottom)
    tilt = SPLIT_TILT * math.exp(-(((xc - SPLIT_X) / 0.11) ** 2))
    knee = 0.036 * smooth_bump(xc, 0.585, 0.72, 0.035)
    points = []
    for py, pz in tank_profile(half, up, down, count):
        y = py
        z = zc + pz
        if abs(y) > half * 0.45:
            band = smooth_bump(z, 0.79, 0.872, 0.018)
            y -= math.copysign(knee * band * min(1.0, (abs(y) - half * 0.45) / (half * 0.2)), y)
        if z < bottom + 0.02:
            y *= 0.92 + 0.08 * (z - bottom) / 0.02
        x = xc + (z - SPLIT_Z) * math.tan(tilt)
        points.append(v(x, y, z))
    return points


def tank(rig):
    stations = []
    x = 0.528
    while x < 1.112:
        stations.append(x)
        step = 0.012 if x < 0.56 or x > 1.05 else 0.017 if x < 0.76 else 0.022
        x += step
    stations.append(1.112)
    stations = [s for s in stations if abs(s - SPLIT_X) > 0.012]
    stations += [SPLIT_X - 0.0035, SPLIT_X + 0.0035]
    stations.sort()
    rings = [tank_ring(s) for s in stations]
    materials = []
    for a, b in zip(stations, stations[1:]):
        mid = (a + b) / 2
        if abs(mid - SPLIT_X) < 0.003:
            materials.append("continental650_pin")
        elif mid > SPLIT_X:
            materials.append("continental650_black")
        else:
            materials.append("body")
    rig.add(loft(rings, materials, caps=True))
    cap_centre = v(CAP[0], CAP[1], hermite(TANK_TOP, CAP[0]) - 0.004)
    rig.add(revolve([(0.0, 0.016), (0.03, 0.015), (0.04, 0.008), (0.042, 0.0), (0.0, 0.0)], "chrome", origin=cap_centre, axis=UP, segments=24, per=2))
    rig.add(revolve([(0.0, 0.022), (0.016, 0.021), (0.018, 0.014), (0.0, 0.014)], "chrome", origin=cap_centre, axis=UP, segments=12))
    rig.add(box(cap_centre + v(-0.046, 0, 0.009), (0.016, 0.034, 0.011), "chrome", bevel=0.003))
    rig.add(rod(cap_centre + v(-0.046, -0.02, 0.009), cap_centre + v(-0.046, 0.02, 0.009), 0.004, "steel", segments=8))
    rig.add(box(cap_centre + v(0.012, 0, 0.022), (0.03, 0.008, 0.005), "chrome", bevel=0.002))
    for side in (-1, 1):
        bx = 0.952
        bz = 0.835
        half = hermite(TANK_HALF, bx)
        centre = v(bx + (bz - SPLIT_Z) * math.tan(SPLIT_TILT), side * (half - 0.004), bz)
        rig.add(disc(centre, (0, side, 0), 0.036, 0.008, "chrome", segments=24))
        rig.add(disc(centre + v(0, side * 0.0045, 0), (0, side, 0), 0.03, 0.002, "trim_black", segments=24))
        rig.add(disc(centre + v(0, side * 0.0058, 0), (0, side, 0), 0.016, 0.001, "chrome", segments=6))


def seat(rig):
    stations = [
        (0.565, 0.79, 0.752, 0.07),
        (0.54, 0.806, 0.75, 0.1),
        (0.49, 0.815, 0.75, 0.122),
        (0.42, 0.821, 0.75, 0.135),
        (0.33, 0.832, 0.752, 0.14),
        (0.25, 0.846, 0.754, 0.138),
        (0.18, 0.86, 0.756, 0.132),
        (0.14, 0.868, 0.758, 0.126),
    ]
    rings = [ring(v(x, 0, (top + bottom) / 2), LEFT, UP, rounded_rect(2 * half, top - bottom, min(0.035, (top - bottom) * 0.45), 24)) for x, top, bottom, half in stations]
    rig.add(loft(rings, "seat_black", along=2))
    for k in range(7):
        x = 0.47 - k * 0.045
        top = None
        for a, b in zip(stations, stations[1:]):
            if b[0] <= x <= a[0]:
                f = (a[0] - x) / (a[0] - b[0])
                top = a[1] + (b[1] - a[1]) * f
                half = a[3] + (b[3] - a[3]) * f
        if top is None:
            continue
        rig.add(sweep([v(x, -half * 0.72, top - 0.004), v(x, 0, top + 0.0015), v(x, half * 0.72, top - 0.004)], 0.0022, "continental650_rib", segments=4, per=2))
    cowl = [
        (0.178, 0.8, 0.761, 0.112),
        (0.164, 0.856, 0.762, 0.113),
        (0.138, 0.892, 0.763, 0.11),
        (0.1, 0.906, 0.764, 0.104),
        (0.06, 0.9, 0.765, 0.095),
        (0.022, 0.882, 0.766, 0.084),
        (-0.008, 0.858, 0.767, 0.075),
        (-0.028, 0.828, 0.768, 0.066),
        (-0.04, 0.797, 0.769, 0.056),
    ]

    def hump(x, top, bottom, half):
        base = bottom + 0.014
        return ring(v(x, 0, base), LEFT, UP, ellipse(half, top - base, 0.014, n=2.25, count=28))

    rig.add(loft([hump(*s) for s in cowl], "body", along=2))
    lip = []
    for k in range(9):
        a = math.pi * k / 8
        lip.append(v(0.168 - 0.006 * math.sin(a), -math.cos(a) * 0.112, 0.79 + math.sin(a) * 0.075))
    rig.add(sweep(lip, 0.0055, "body", segments=8, per=2))
    rig.add(loft([ring(v(x, 0, 0.758), LEFT, UP, rounded_rect(2 * h, 0.01, 0.004, 16)) for x, _, _, h in cowl[::2]], "continental650_pin", along=2))


def frame(rig, steer):
    head_top = steer.at_height(0.955)
    head_low = steer.at_height(0.74)
    rig.add(rod(head_low, head_top, 0.03, "frame_black", segments=16))
    rig.add(sweep([steer.at_height(0.93), v(0.96, 0, 0.79), v(0.75, 0, 0.745), v(0.56, 0, 0.738)], 0.016, "frame_black", segments=10, per=4))
    down = [
        steer.at_height(0.8) + v(0, 0.03, 0),
        v(1.03, 0.06, 0.62),
        v(1.01, 0.075, 0.42),
        v(0.985, 0.085, 0.26),
        v(0.94, 0.09, 0.185),
        v(0.86, 0.09, 0.165),
        v(0.62, 0.09, 0.165),
        v(0.53, 0.09, 0.2),
        v(0.49, 0.09, 0.3),
        v(0.485, 0.09, 0.42),
        v(0.515, 0.092, 0.6),
        v(0.535, 0.095, 0.7),
        v(0.56, 0.095, 0.742),
    ]
    rig.add(sweep(down, 0.0145, "frame_black", segments=8, per=2), mirror=True)
    rail = [v(0.66, 0.06, 0.755), v(0.56, 0.095, 0.742), v(0.35, 0.1, 0.745), v(0.1, 0.1, 0.755), v(-0.12, 0.096, 0.765), v(-0.2, 0.08, 0.768), v(-0.235, 0.04, 0.768), v(-0.242, 0.0, 0.768)]
    rig.add(sweep(rail, 0.0125, "frame_black", segments=8, per=2), mirror=True)
    rig.add(sweep([v(0.19, 0.1, 0.748), v(0.3, 0.098, 0.56), v(0.43, 0.092, 0.4)], 0.0125, "frame_black", segments=10, per=3), mirror=True)
    rig.add(sweep([v(-0.05, 0.096, 0.76), v(0.08, 0.098, 0.66), v(0.17, 0.1, 0.705)], 0.01, "frame_black", segments=8, per=3), mirror=True)
    pivot_plate = [(0.43, 0.47), (0.5, 0.5), (0.53, 0.44), (0.52, 0.34), (0.47, 0.32), (0.42, 0.36)]
    rig.add(extrude_outline(pivot_plate, 0.082, 0.102, "frame_black", round=0.004, count=24, smooth=True), mirror=True)
    rig.add(rod(v(0.475, -0.125, 0.4), v(0.475, 0.125, 0.4), 0.012, "chrome", segments=10))
    rig.add(box(v(0.39, 0, 0.6), (0.24, 0.16, 0.2), "continental650_black", bevel=0.02))


def side_panels(rig):
    outline_points = [(0.255, 0.712), (0.545, 0.712), (0.54, 0.64), (0.51, 0.54), (0.455, 0.44), (0.415, 0.398), (0.385, 0.396), (0.36, 0.43), (0.31, 0.56), (0.268, 0.67)]
    rig.add(extrude_outline(outline_points, 0.09, 0.118, "continental650_black", round=0.008, steps=1, count=40, smooth=True), mirror=True)
    for side in (-1, 1):
        centre = v(0.405, side * 0.1185, 0.625)
        rig.add(disc(centre, (0, side, 0), 0.03, 0.004, "continental650_gold", segments=20))
        rig.add(disc(centre + v(0, side * 0.0025, 0), (0, side, 0), 0.021, 0.002, "trim_black", segments=20))
        rig.add(disc(centre + v(0, side * 0.0035, 0.002), (0, side, 0), 0.011, 0.001, "continental650_gold", segments=12))


def domed(points, centre, y0, side, depth, material, count=40, steps=((1.0, 0.0), (1.0, 0.22), (0.975, 0.48), (0.92, 0.7), (0.82, 0.86), (0.64, 0.96), (0.36, 1.0))):
    base = outline(points, count, smooth=True)
    cx, cz = centre
    rings = []
    for scale, along in steps:
        rings.append([v(cx + (p.x - cx) * scale, y0 + side * depth * along, cz + (p.y - cz) * scale) for p in base])
    return loft(rings, material, caps=True), base


def script(text, origin, size, material, side=-1, depth=0.0012):
    curve = bpy.data.curves.new("continental650_script", "FONT")
    curve.body = text
    curve.size = size
    curve.extrude = depth
    curve.resolution_u = 2
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.shear = 0.18
    holder = bpy.data.objects.new("continental650_script", curve)
    bpy.context.scene.collection.objects.link(holder)
    evaluated = holder.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = bpy.data.meshes.new_from_object(evaluated)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bpy.data.objects.remove(holder)
    bpy.data.curves.remove(curve)
    bpy.data.meshes.remove(mesh)
    turn = Matrix(((1, 0, 0), (0, 0, side), (0, -side, 0))) if side < 0 else Matrix(((-1, 0, 0), (0, 0, side), (0, -side, 0)))
    bmesh.ops.transform(bm, matrix=Matrix.Translation(origin) @ turn.to_4x4(), verts=bm.verts)
    index = slot(material)
    for face in bm.faces:
        face.material_index = index
        face.smooth = False
    return bm


def engine(rig, steer):
    case = [(0.5, 0.3), (0.52, 0.46), (0.6, 0.505), (0.8, 0.515), (0.92, 0.5), (0.95, 0.42), (0.935, 0.29), (0.88, 0.215), (0.72, 0.19), (0.56, 0.2)]
    rig.add(extrude_outline(case, -0.15, 0.15, "engine_black", round=0.02, count=40, smooth=True))
    rig.add(box(v(0.73, 0, 0.19), (0.3, 0.2, 0.04), "engine_black", bevel=0.01))
    right = [(0.512, 0.367), (0.53, 0.425), (0.57, 0.46), (0.64, 0.482), (0.72, 0.489), (0.8, 0.483), (0.86, 0.467), (0.905, 0.435), (0.93, 0.39), (0.932, 0.34), (0.91, 0.29), (0.865, 0.255), (0.79, 0.237), (0.7, 0.234), (0.615, 0.246), (0.552, 0.278), (0.52, 0.32)]
    rig.add(extrude_outline(right, -0.16, -0.146, "polished", round=0.004, count=48, smooth=True))
    dome, base = domed(right, (0.735, 0.362), -0.158, -1, 0.046, "polished", count=48)
    rig.add(dome)
    for p in base[::4]:
        bolt = v(0.735 + (p.x - 0.735) * 0.95, -0.169, 0.362 + (p.y - 0.362) * 0.95)
        rig.add(disc(bolt, (0, -1, 0), 0.0055, 0.005, "steel", segments=6))
    rig.add(script("ROYAL ENFIELD", v(0.672, -0.2034, 0.39), 0.022, "continental650_script", depth=0.0015))
    rig.add(cover(v(0.835, -0.199, 0.3), 0.017, 0.006, "continental650_gold", axis=(0, -1, 0), dome=0.5, segments=12))
    alternator = [(0.648, 0.47), (0.76, 0.468), (0.85, 0.452), (0.895, 0.41), (0.905, 0.35), (0.885, 0.29), (0.84, 0.264), (0.7, 0.262), (0.656, 0.29), (0.645, 0.38)]
    rig.add(extrude_outline(alternator, 0.146, 0.158, "polished", round=0.004, count=40, smooth=True))
    lobe, base = domed(alternator, (0.77, 0.365), 0.156, 1, 0.04, "polished", count=40)
    rig.add(lobe)
    for p in base[::4]:
        rig.add(disc(v(0.77 + (p.x - 0.77) * 0.95, 0.166, 0.365 + (p.y - 0.365) * 0.95), (0, 1, 0), 0.0055, 0.005, "steel", segments=6))
    rig.add(cover(v(0.77, 0.195, 0.365), 0.038, 0.012, "chrome", axis=(0, 1, 0), dome=0.6, segments=20))
    gearbox = [(0.522, 0.462), (0.618, 0.468), (0.632, 0.4), (0.628, 0.3), (0.585, 0.262), (0.535, 0.28), (0.512, 0.37)]
    rig.add(extrude_outline(gearbox, 0.146, 0.156, "polished", round=0.004, count=28, smooth=True))
    gear, _ = domed(gearbox, (0.572, 0.37), 0.154, 1, 0.024, "polished", count=28, steps=((1.0, 0.0), (1.0, 0.3), (0.95, 0.65), (0.84, 0.9), (0.6, 1.0)))
    rig.add(gear)
    rig.add(cover(v(0.565, 0.178, 0.32), 0.022, 0.006, "steel", axis=(0, 1, 0), dome=0.5, segments=12))
    tilt = math.radians(7)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    fore = v(math.cos(tilt), 0, -math.sin(tilt))
    for side in (-1, 1):
        base_point = v(0.795, side * 0.0735, 0.49)
        rig.add(finned(base_point, axis, 0.115, (0.055, 0.04), (0.096, 0.0635), 8, "continental650_finblack", "continental650_lip", shape="square", corner=0.42, pitch_ratio=0.2, count=16))
    rig.add(box(v(0.802, 0, 0.547), (0.085, 0.07, 0.115), "continental650_finblack", rotation=Matrix.Rotation(tilt, 3, "Y")))
    head = v(0.795, 0, 0.49) + axis * 0.115 + v(0.012, 0, 0)
    rig.add(finned(head, axis, 0.1, (0.1, 0.13), (0.14, 0.162), 5, "continental650_finblack", "continental650_lip", shape="square", corner=0.3, pitch_ratio=0.22, count=24))
    lid = head + axis * 0.1
    box_profile = rounded_rect(0.215, 0.3, 0.03, 24)
    rig.add(loft([ring(lid - axis * 0.004, fore, LEFT, box_profile), ring(lid + axis * 0.012, fore, LEFT, box_profile), ring(lid + axis * 0.018, fore, LEFT, [p * 0.94 for p in box_profile])], "continental650_finblack"))
    rocker = lid + axis * 0.018
    for side in (-1, 1):
        hump = rocker + v(0, side * 0.071, 0)
        rig.add(loft([ring(hump + axis * h, fore, LEFT, rounded_rect(0.165 * w, 0.112 * w, 0.04 * w, 20)) for h, w in ((-0.002, 1.0), (0.01, 0.98), (0.017, 0.88), (0.021, 0.62))], "polished"))
        for k in (-1, 1):
            rig.add(disc(hump + fore * (k * 0.07) + v(0, side * 0.045, 0) + axis * 0.004, axis, 0.006, 0.006, "steel", segments=6))
        rig.add(rod(lid + fore * -0.085 + v(0, side * 0.071, -0.01), lid + fore * -0.12 + v(0, side * 0.071, 0.02), 0.011, "rubber", segments=8))
    for side in (-1, 1):
        rig.add(box(v(0.665, side * 0.135, 0.63), (0.06, 0.04, 0.075), "brushed", bevel=0.012))
        rig.add(rod(v(0.705, side * 0.07, 0.63), v(0.62, side * 0.095, 0.66), 0.024, "engine_black", segments=12))
        rig.add(sweep([v(0.86, side * 0.06, 0.7), v(0.9, side * 0.07, 0.75), v(0.86, side * 0.09, 0.762)], 0.0045, "rubber", segments=6, per=3))
    rig.add(box(v(1.06, 0, 0.655), (0.03, 0.18, 0.13), "continental650_black", bevel=0.006))
    rig.add(box(v(1.0765, 0, 0.655), (0.004, 0.16, 0.11), "grille"))
    for side in (-1, 1):
        rig.add(sweep([v(1.05, side * 0.07, 0.595), v(1.0, side * 0.06, 0.55), v(0.955, side * 0.05, 0.47), v(0.93, side * 0.04, 0.44)], 0.0075, "rubber", segments=8, per=3))
    horn = v(1.135, -0.03, 0.705)
    rig.add(revolve([(0.0, -0.012), (0.034, -0.012), (0.036, 0.004), (0.03, 0.014), (0.012, 0.016), (0.0, 0.016)], "continental650_black", origin=horn, axis=(1, 0, 0.15), segments=18))
    rig.add(disc(horn + v(0.017, 0, 0.002), (1, 0, 0.15), 0.01, 0.002, "chrome", segments=10))
    rig.add(sweep([horn + v(-0.01, 0, 0.03), steer.at_height(0.8) + v(-0.01, -0.02, 0)], 0.004, "continental650_black", segments=6, per=1))


def exhaust(rig):
    path = [
        v(0.93, 0.07, 0.64),
        v(0.985, 0.072, 0.618),
        v(1.032, 0.078, 0.56),
        v(1.052, 0.086, 0.47),
        v(1.05, 0.094, 0.37),
        v(1.03, 0.106, 0.27),
        v(0.98, 0.122, 0.2),
        v(0.9, 0.138, 0.18),
        v(0.75, 0.145, 0.178),
        v(0.55, 0.15, 0.19),
        v(0.38, 0.164, 0.225),
        v(0.24, 0.178, 0.278),
        v(0.19, 0.185, 0.3),
    ]
    rig.add(sweep(path, 0.0215, "continental650_satin", segments=10, per=2), mirror=True)
    for side in (-1, 1):
        rig.add(rod(v(0.93, side * 0.07, 0.64) - v(0.012, 0, -0.004), v(0.93, side * 0.07, 0.64) + v(0.012, 0, -0.004), 0.029, "brushed", segments=12))
    start = v(0.19, 0.185, 0.3)
    end = v(-0.3, 0.198, 0.52)
    radii = [(0.0, 0.023), (0.05, 0.025), (0.22, 0.042), (0.3, 0.047), (0.94, 0.05), (0.985, 0.049), (1.0, 0.032)]
    rig.add(muffler(start, end, radii, "continental650_satin", end_cap="polished", segments=18, per=2), mirror=True)
    direction = (end - start).normalized()
    rig.add(disc(end - direction * 0.002, direction, 0.019, 0.004, "trim_black", segments=16), mirror=True)
    rig.add(sweep([v(0.86, 0.14, 0.18), v(0.86, 0.0, 0.165), v(0.86, -0.14, 0.18)], 0.013, "continental650_satin", segments=8, per=3))
    rig.add(sweep([v(0.55, 0.15, 0.23), v(0.5, 0.17, 0.265)], 0.006, "steel", segments=6, per=1), mirror=True)


def rear_end(rig):
    rr = rig.rear_radius + 0.035
    grid = []
    for k in range(16):
        a = math.radians(36 + 100 * k / 15)
        row = []
        for j in range(7):
            s = (j - 3) / 3
            y = s * 0.078
            r = rr - 0.012 * s * s
            row.append(v(math.cos(a) * r, y, rig.rear_radius + math.sin(a) * r))
        grid.append(row)
    rig.add(shell(grid, 0.004, "continental650_black"))
    lean = math.radians(22)
    face_up = v(math.sin(lean), 0, math.cos(lean))
    plate_centre = v(-0.272, 0, 0.688)
    rig.add(sweep([v(-0.242, 0.0, 0.768), v(-0.25, 0, 0.75), plate_centre + face_up * 0.05 + v(0.008, 0, 0)], 0.009, "frame_black", segments=8, per=3))
    holder = rounded_rect(0.205, 0.105, 0.008, 20)
    rig.add(plate([(p[0], p[1]) for p in holder], "continental650_black", origin=plate_centre, u=LEFT, w=face_up, depth=0.008, round=0.002))
    out = face_up.cross(LEFT).normalized()
    badge = plate_centre + out * 0.0085
    rig.add(disc(badge, out, 0.034, 0.0012, "continental650_pin", segments=24, inner=0.027))
    rig.add(disc(badge, out, 0.017, 0.0012, "continental650_pin", segments=12, inner=0.012))
    for k in (-1, 1):
        rig.add(box(badge + v(0, k * 0.052, 0), (0.002, 0.03, 0.006), "continental650_pin"))
    body = rounded_rect(0.14, 0.07, 0.016, 24)
    rig.add(plate([(p[0], p[1]) for p in body], "chrome", origin=v(-0.228, 0, 0.8), u=LEFT, w=UP, depth=0.052, round=0.012))
    lens = rounded_rect(0.122, 0.058, 0.01, 20)
    rig.taillight(plate([(p[0], p[1]) for p in lens], "lens_tail", origin=v(-0.278, 0, 0.8), u=LEFT, w=UP, depth=0.016, round=0.004))
    rig.add(sweep([v(-0.236, -0.06, 0.834), v(-0.296, 0.0, 0.836), v(-0.236, 0.06, 0.834)], 0.004, "chrome", segments=6, per=3))
    rig.add(sweep([v(-0.235, 0.0, 0.768), v(-0.236, 0.0, 0.79)], 0.012, "frame_black", segments=8, per=1))
    for side in (-1, 1):
        rig.add(indicator(v(-0.21, side * 0.05, 0.768), v(-0.21, side * 0.155, 0.768), radius=0.017))


def headlamp_unit(rig, centre, axis, radius):
    depth = 0.105
    rig.add(revolve([(0.0, -depth), (radius * 0.5, -depth * 0.95), (radius * 0.85, -depth * 0.7), (radius, -depth * 0.3), (radius * 1.02, 0.0)], "continental650_black", origin=centre, axis=axis, segments=32, per=2))
    rig.add(revolve([(radius * 0.9, 0.003), (radius * 1.0, -0.004), (radius * 1.075, -0.002), (radius * 1.09, 0.008), (radius * 1.05, 0.016), (radius * 0.93, 0.014)], "chrome", origin=centre, axis=axis, segments=32))
    rig.add(revolve([(radius * 0.93, 0.004), (radius * 0.62, -0.012), (radius * 0.3, -0.022), (radius * 0.29, -0.006), (0.0, -0.006)], "chrome", origin=centre, axis=axis, segments=24))
    rig.headlight(revolve([(0.0, 0.0), (radius * 0.2, 0.0), (radius * 0.24, 0.002), (radius * 0.52, 0.006), (radius * 0.56, 0.008), (radius * 0.9, 0.004), (radius * 0.93, 0.0)], "lens_head", origin=centre, axis=axis, segments=32))
    rig.add(revolve([(radius * 0.52, 0.0065), (radius * 0.56, 0.0085), (radius * 0.6, 0.008), (radius * 0.56, 0.0055)], "chrome", origin=centre, axis=axis, segments=32))
    rig.add(revolve([(0.0, 0.006), (radius * 0.18, 0.005), (radius * 0.22, 0.0), (0.0, 0.0)], "continental650_black", origin=centre, axis=axis, segments=16))
    rig.add(cover(centre + axis * 0.004, radius * 0.12, 0.012, "chrome", axis=axis, dome=0.6, segments=16))


def chassis(rig, steer):
    for side in (-1, 1):
        y = side * FORK_Y
        rig.add(fork_leg(steer.leg(0.99) + v(0, y, 0), rig.front_axle + v(0, y, 0), stanchion=0.0205, slider=0.03, slider_len=0.27, upper="chrome", lower="continental650_black", cap="chrome"))
        top = steer.leg(0.725) + v(0, y, 0)
        bottom = rig.front_axle + steer.direction * 0.255 + v(0, y, 0)

        def bellow(t):
            r = 0.026 + 0.0045 * (0.5 + 0.5 * math.cos(2 * math.pi * 7.5 * t))
            if t < 0.06:
                r *= 0.85 + 0.15 * t / 0.06
            return [p * r for p in ellipse(1.0, 1.0, count=12)]

        rig.add(loft_path([top, top.lerp(bottom, 0.5), bottom], bellow, "rubber", per=13))
    for z in (0.955, 0.742):
        rig.add(triple_clamp(steer.leg(z).lerp(steer.at_height(z), 0.45), steer.direction, FORK_Y, "continental650_black", thickness=0.028, radius=0.034))
    rig.add(caliper(rig.front_axle, 0.16, -0.075, angle=152, span=0.085, height=0.05, width=0.05, material="continental650_gold"))
    fa = rig.front_axle
    grid = []
    fr = rig.front_radius + 0.024
    for k in range(14):
        a = math.radians(72 + 84 * k / 13)
        row = []
        for j in range(7):
            s = (j - 3) / 3
            r = fr - 0.012 * s * s
            row.append(v(fa.x + math.cos(a) * r, s * 0.064, fa.z + math.sin(a) * r))
        grid.append(row)
    rig.add(shell(grid, 0.004, "continental650_black"))
    for side in (-1, 1):
        rig.add(sweep([v(fa.x + math.cos(math.radians(120)) * (fr - 0.004), side * 0.064, fa.z + math.sin(math.radians(120)) * (fr - 0.004)), fa + steer.direction * 0.17 + v(0, side * (FORK_Y - 0.022), 0)], 0.006, "continental650_black", segments=6, per=1))
    lamp_centre = v(1.29, 0, 0.866)
    lamp_axis = v(1, 0, -0.04).normalized()
    headlamp_unit(rig, lamp_centre, lamp_axis, 0.094)
    for side in (-1, 1):
        y = side * FORK_Y
        ear = lamp_centre + v(-0.035, side * 0.097, 0)
        rig.add(sweep([steer.leg(0.84) + v(0.01, y, 0), steer.leg(0.84) + v(0.07, y * 1.02, 0.01), ear], 0.007, "continental650_black", segments=6, per=3))
        rig.add(rod(ear, ear + v(0, side * 0.012, 0), 0.011, "continental650_black", segments=10))
        rig.add(indicator(ear + v(0, side * 0.01, 0), lamp_centre + v(-0.035, side * 0.172, 0), radius=0.022))
    gauge_axis = v(-0.45, 0, 0.89).normalized()
    across = LEFT
    dial_up = across.cross(gauge_axis).normalized()
    for side in (-1, 1):
        centre = steer.at_height(1.045) + v(0.076, side * 0.057, 0.0)
        rig.add(revolve([(0.0, -0.062), (0.032, -0.06), (0.045, -0.04), (0.047, -0.004), (0.0, -0.004)], "continental650_black", origin=centre, axis=gauge_axis, segments=18))
        rig.add(revolve([(0.04, 0.002), (0.046, -0.006), (0.051, -0.004), (0.052, 0.004), (0.048, 0.008), (0.041, 0.006)], "chrome", origin=centre, axis=gauge_axis, segments=24))
        rig.add(disc(centre + gauge_axis * 0.001, gauge_axis, 0.042, 0.003, "gauge", segments=20))
        rig.add(disc(centre + gauge_axis * 0.0028, gauge_axis, 0.037, 0.0008, "continental650_dial", segments=24, inner=0.033))
        for k in range(9):
            a = math.radians(-135 + 270 * k / 8)
            d = dial_up * math.cos(a) + across * math.sin(a)
            rig.add(rod(centre + gauge_axis * 0.003 + d * 0.026, centre + gauge_axis * 0.003 + d * 0.032, 0.0011, "continental650_dial", segments=4))
        a = math.radians(-100 if side > 0 else -120)
        d = dial_up * math.cos(a) + across * math.sin(a)
        rig.add(rod(centre + gauge_axis * 0.004 - d * 0.006, centre + gauge_axis * 0.004 + d * 0.03, 0.0014, "continental650_needle", segments=4))
        rig.add(disc(centre + gauge_axis * 0.0045, gauge_axis, 0.005, 0.002, "chrome", segments=8))
        if side > 0:
            rig.add(box(centre + gauge_axis * 0.003 - dial_up * 0.017, (0.003, 0.026, 0.01), "continental650_lcd", rotation=Matrix.Rotation(math.atan2(0.45, 0.89), 3, "Y")))
    rig.add(rod(steer.at_height(0.955), steer.at_height(1.045) + v(0.068, 0, -0.03), 0.008, "continental650_black", segments=6))
    rig.add(rod(steer.at_height(1.045) + v(0.07, -0.06, -0.035), steer.at_height(1.045) + v(0.07, 0.06, -0.035), 0.007, "continental650_black", segments=6))
    grips = []
    for side in (-1, 1):
        y = side * FORK_Y
        clamp = steer.leg(0.972) + v(0, y, 0)
        rig.add(rod(clamp - steer.direction * 0.016, clamp + steer.direction * 0.016, 0.031, "continental650_black", segments=14))
        inner = v(1.05, side * 0.245, 0.978)
        outer = v(0.995, side * 0.37, 0.972)
        rig.add(sweep([clamp + v(0, side * 0.02, 0), clamp.lerp(inner, 0.5) + v(0, 0, 0.004), inner], 0.011, "continental650_black", segments=8, per=3))
        rig.add(grip(inner, outer, radius=0.017))
        grips.append(inner.lerp(outer, 0.52))
        housing = inner + v(0.012, -side * 0.03, 0.012)
        rig.add(box(housing, (0.045, 0.05, 0.04), "continental650_black", bevel=0.008))
        rig.add(lever(inner + v(0.03, -side * 0.01, 0.006), outer + v(0.075, side * 0.0, 0.0)))
        rig.add(mirror(inner + v(0.0, -side * 0.035, 0.02), v(0.995, side * 0.36, 1.085), radius=0.048))
        rig.add(sweep([housing + v(0.02, -side * 0.01, -0.012), housing + v(0.09, -side * 0.03, -0.03), v(1.17, side * 0.12, 0.88), v(1.12, side * 0.075, 0.8), v(1.06, side * 0.05, 0.76)], 0.0035, "rubber", segments=6, per=4))
    for side in (-1, 1):
        rig.add(sweep([steer.leg(0.94) + v(-0.02, side * 0.05, 0), v(1.03, side * 0.06, 0.88), v(0.98, side * 0.05, 0.8)], 0.004, "rubber", segments=6, per=4))
    return grips


def swingarm(rig):
    pivot = v(0.475, 0, 0.4)
    axle = rig.rear_axle
    for side in (-1, 1):
        y = side * 0.105
        path = [v(pivot.x, y * 0.92, pivot.z), pivot.lerp(axle, 0.5) + v(0, y, 0.006), v(axle.x - 0.02, y, axle.z)]
        rig.add(loft_path(path, rounded_rect(0.032, 0.05, 0.012, 16), "frame_black", per=4, up=UP))
        rig.add(rod(v(axle.x, y, axle.z), v(axle.x, y + side * 0.018, axle.z), 0.016, "steel", segments=10))
        rig.add(shock(v(0.055, side * 0.116, axle.z + 0.04), v(0.17, side * 0.116, 0.705), body_r=0.02, spring_r=0.03, wire_r=0.0048, coils=8, spring=(0.14, 0.7), body="engine_black", spring_material="chrome", reservoir={"side": (-1, 0, 0.2), "radius": 0.021, "length": 0.11, "material": "continental650_gold"}, segments=10))
    rig.add(rod(v(0.36, -0.105, 0.38), v(0.36, 0.105, 0.38), 0.016, "frame_black", segments=10))
    loop = chain_path(v(0, 0.085, axle.z), 0.104, v(0.53, 0.085, 0.37), 0.042)
    samples = resample(loop, 56, loop=True, smooth=False)
    rings = []
    for i, p in enumerate(samples):
        q = samples[(i + 1) % len(samples)]
        o = samples[i - 1]
        t = (q - o).normalized()
        rings.append(ring(v(p.x, 0.085, p.y), LEFT, v(-t.y, 0, t.x), rounded_rect(0.02, 0.011, 0.003, 6)))
    rig.add(loft(rings, "chain", caps=False, loop=True))
    rig.add(caliper(axle, 0.12, -0.072, angle=215, span=0.07, height=0.042, width=0.045, material="caliper_black"))
    guard = [(0.12, 0.455), (0.36, 0.43), (0.42, 0.41), (0.38, 0.395), (0.12, 0.43)]
    rig.add(extrude_outline(guard, 0.075, 0.1, "continental650_black", round=0.004, count=20, smooth=True))


def footwork(rig):
    pegs = []
    hanger = [(0.262, 0.478), (0.31, 0.49), (0.372, 0.37), (0.36, 0.322), (0.318, 0.318)]
    heel = [(0.272, 0.465), (0.305, 0.474), (0.35, 0.39), (0.318, 0.37)]
    for side in (-1, 1):
        y0 = side * 0.112
        y1 = side * 0.122
        rig.add(extrude_outline(hanger, min(y0, y1), max(y0, y1), "brushed", round=0.002))
        h0 = side * 0.123
        h1 = side * 0.129
        rig.add(extrude_outline(heel, min(h0, h1), max(h0, h1), "polished", round=0.0015))
        for bx, bz in ((0.29, 0.462), (0.33, 0.395)):
            rig.add(disc(v(bx, side * 0.1305, bz), (0, side, 0), 0.0065, 0.004, "steel", segments=6))
        peg = v(0.335, side * 0.2, 0.335)
        rig.add(rod(v(0.335, side * 0.12, 0.335), v(0.335, side * 0.15, 0.335), 0.01, "brushed", segments=8))
        rig.add(revolve([(0.0, 0.0), (0.013, 0.0), (0.015, 0.006), (0.015, 0.072), (0.012, 0.078), (0.0, 0.078)], "rubber", origin=v(0.335, side * 0.148, 0.335), axis=(0, side, 0), segments=10))
        pegs.append(peg + v(0, -side * 0.005, 0))
        rig.add(sweep([v(0.35, side * 0.14, 0.35), v(0.45, side * 0.155, 0.335), v(0.53, side * 0.17, 0.318)], 0.007, "brushed", segments=6, per=3))
        rig.add(sweep([v(0.53, side * 0.16, 0.318), v(0.53, side * 0.19, 0.318)], 0.012, "rubber", segments=8, per=1))
    return pegs


def build():
    rig = Rig(
        WHEELBASE,
        front=dict(rim=18, width=0.1, aspect=0.9, kind="laced", spokes=36, cross=3, rim_metal="continental650_rim", spoke_metal="chrome", hub_metal="continental650_black", flange=0.045, hub_width=0.048, segments=40, rotors=[{"side": -1, "radius": 0.16, "inner": 0.125, "offset": 0.072, "holes": 36, "carrier": "continental650_black", "bolts": 6, "hub_radius": 0.042}]),
        rear=dict(rim=18, width=0.13, aspect=0.7, kind="laced", spokes=36, cross=3, rim_metal="continental650_rim", spoke_metal="chrome", hub_metal="continental650_black", flange=0.055, hub_width=0.055, segments=40, rotors=[{"side": -1, "radius": 0.12, "inner": 0.075, "offset": 0.072, "holes": 24, "carrier": "continental650_black", "bolts": 5, "hub_radius": 0.04}], sprocket_spec={"side": 1, "teeth": 42, "radius": 0.104, "offset": 0.085}),
    )
    steer = rig.steering(RAKE, OFFSET)
    frame(rig, steer)
    tank(rig)
    seat(rig)
    side_panels(rig)
    engine(rig, steer)
    exhaust(rig)
    rear_end(rig)
    grips = chassis(rig, steer)
    swingarm(rig)
    pegs = footwork(rig)
    rig.rider(v(0.37, 0, 0.828), grips, pegs, outfit="classic", helmet="open")
    return rig
