import math

import bmesh
import bpy

from bikekit import (
    LEFT,
    UP,
    Rig,
    cable,
    chain_path,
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
    mirror,
    muffler,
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

PAINT = "#111214"

GOLD = register_material("bullet350ci_gold", "#c9a14b", roughness=0.3, metallic=0.75)
CREAM = register_material("bullet350ci_cream", "#e6d9b8", roughness=0.4, metallic=0.05)
IRON = register_material("bullet350ci_iron", "#232527", roughness=0.62, metallic=0.25)
PLATE = register_material("bullet350ci_plate", "#17191b", roughness=0.5, metallic=0.1)

WHEELBASE = 1.37
RAKE = 25.0
OFFSET = 0.05
CRANK = v(0.82, 0, 0.33)
GEARBOX = v(0.565, 0, 0.355)
PIVOT = v(0.455, 0, 0.345)
TILT = math.radians(4.0)
AXIS = v(math.sin(TILT), 0, math.cos(TILT))
CHAIN_Y = 0.058
REAR_SPROCKET = 0.11
FRONT_SPROCKET = 0.045
PEG_Z = 0.24

TANK_FRONT = 0.99
TANK_REAR = 0.5
TANK = [
    (0.00, 0.905, 0.825, 0.04),
    (0.04, 0.938, 0.768, 0.1),
    (0.12, 0.952, 0.744, 0.138),
    (0.28, 0.958, 0.740, 0.154),
    (0.48, 0.956, 0.747, 0.156),
    (0.66, 0.947, 0.759, 0.146),
    (0.82, 0.933, 0.774, 0.126),
    (0.93, 0.916, 0.789, 0.1),
    (1.00, 0.896, 0.806, 0.05),
]
TANK_N = 2.6


def table(rows, u):
    u = min(max(u, 0.0), 1.0)
    for a, b in zip(rows, rows[1:]):
        if a[0] <= u <= b[0]:
            f = (u - a[0]) / (b[0] - a[0])
            f = f * f * (3 - 2 * f)
            return [p + (q - p) * f for p, q in zip(a[1:], b[1:])]
    return list(rows[-1][1:])


def tank_point(u, theta, lift=0.0):
    top, bottom, half = table(TANK, u)
    centre = (top + bottom) / 2
    tall = (top - bottom) / 2
    c = math.cos(theta)
    s = math.sin(theta)
    y = (half + lift) * math.copysign(abs(c) ** (2 / TANK_N), c)
    z = centre + (tall + lift) * math.copysign(abs(s) ** (2 / TANK_N), s)
    return v(TANK_FRONT - (TANK_FRONT - TANK_REAR) * u, y, z)


def knob(centre, radius, depth, material, axis=(0, 1, 0), segments=12):
    return revolve([(0.0, 0.0), (radius, 0.0), (radius, depth * 0.55), (radius * 0.72, depth * 0.95), (0.0, depth)], material, origin=centre, axis=axis, segments=segments)


def bolt(centre, normal, radius, material="chrome"):
    centre = v(*centre)
    normal = v(*normal).normalized()
    return rod(centre - normal * 0.002, centre + normal * 0.004, radius, material, segments=6)


def tank_half(x, z):
    u = (TANK_FRONT - x) / (TANK_FRONT - TANK_REAR)
    top, bottom, half = table(TANK, u)
    centre = (top + bottom) / 2
    tall = (top - bottom) / 2
    d = min(abs(z - centre) / tall, 0.995)
    return half * (1 - d**TANK_N) ** (1 / TANK_N)


def lettering(text, size, material, place):
    curve = bpy.data.curves.new("bullet350ci_lettering", "FONT")
    curve.body = text
    curve.size = size
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.resolution_u = 2
    holder = bpy.data.objects.new("bullet350ci_lettering", curve)
    bpy.context.scene.collection.objects.link(holder)
    graph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(holder.evaluated_get(graph))
    bpy.data.objects.remove(holder)
    bpy.data.curves.remove(curve)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bpy.data.meshes.remove(mesh)
    index = slot(material)
    for face in bm.faces:
        face.material_index = index
        face.smooth = False
    for vert in bm.verts:
        vert.co = place(vert.co.x, vert.co.y)
    return bm


def tank_side(rig, side):
    cx = 0.785
    cz = 0.853
    for scale in (1.0, 0.94):
        points = []
        for k in range(44):
            t = 2 * math.pi * k / 44
            c = math.cos(t)
            s = math.sin(t)
            hx = 0.16 * scale
            hz = (0.059 + 0.008 * c) * scale - (0.0 if scale == 1.0 else 0.003)
            x = cx + hx * math.copysign(abs(c) ** (2 / 2.7), c)
            z = cz + hz * math.copysign(abs(s) ** (2 / 2.7), s)
            points.append(v(x, side * (tank_half(x, z) + 0.0012), z))
        rig.add(sweep(points + points[:2], 0.0016, GOLD, segments=4, per=1, caps=False))
    for text, dx, dz in (("ROYAL", -0.034, 0.02), ("ENFIELD", 0.022, -0.021)):

        def place(tx, ty, dx=dx, dz=dz):
            x = cx + side * -(dx + tx)
            z = cz + dz + ty
            return v(x, side * (tank_half(x, z) + 0.0016), z)

        rig.add(lettering(text, 0.046, GOLD, place))


def tank(rig):
    rings = []
    count = 28
    for k in range(17):
        u = 0.5 - 0.5 * math.cos(math.pi * k / 16)
        rings.append([tank_point(u, 2 * math.pi * s / count) for s in range(count)])
    rig.add(loft(rings, "body", along=2))
    for side in (1, -1):
        tank_side(rig, side)
    rig.add(knob(tank_point(0.34, math.pi / 2), 0.034, 0.016, "chrome", axis=(0, 0, 1), segments=16))


def fender(rig, axle, radius, start, end, half, depth, rows, valance):
    profile = [(-half, -depth), (-half, -depth * 0.55), (-half * 0.99, -0.004), (-half * 0.9, 0.012), (-half * 0.6, 0.022), (0.0, 0.026), (half * 0.6, 0.022), (half * 0.9, 0.012), (half * 0.99, -0.004), (half, -depth * 0.55), (half, -depth)]
    grid = []
    for k in range(rows + 1):
        a = math.radians(start + (end - start) * k / rows)
        d = v(math.cos(a), 0, math.sin(a))
        lip = valance(k / rows)
        row = []
        for y, dr in profile:
            dr2 = dr if abs(dr) < 0.03 else -depth * lip * (1.0 if abs(dr) >= depth * 0.99 else 0.55)
            row.append(axle + d * (radius + dr2) + v(0, y, 0))
        grid.append(row)
    rig.add(shell(grid, 0.004, "body"))
    for side in (-1, 1):
        points = []
        for k in range(rows + 1):
            a = math.radians(start + (end - start) * (0.02 + 0.96 * k / rows))
            d = v(math.cos(a), 0, math.sin(a))
            points.append(axle + d * (radius - 0.012) + v(0, side * (half + 0.0012), 0))
        rig.add(sweep(points, 0.002, GOLD, segments=4, per=1))
        points = []
        for k in range(rows + 1):
            a = math.radians(start + (end - start) * (0.02 + 0.96 * k / rows))
            d = v(math.cos(a), 0, math.sin(a))
            points.append(axle + d * (radius + 0.0205) + v(0, side * half * 0.62, 0))
        rig.add(sweep(points, 0.0015, GOLD, segments=4, per=1))


def kidney(front, front_r, rear, rear_r, dip):
    points = []
    for deg in (-80, -45, 0, 45, 80):
        a = math.radians(deg)
        points.append((front.x + math.cos(a) * front_r, front.z + math.sin(a) * front_r))
    mid = front.lerp(rear, 0.5)
    points.append((mid.x + 0.06, mid.z + (front_r + rear_r) / 2 - dip))
    points.append((mid.x - 0.05, mid.z + (front_r + rear_r) / 2 - dip * 0.8))
    for deg in (100, 135, 180, 225, 260):
        a = math.radians(deg)
        points.append((rear.x + math.cos(a) * rear_r, rear.z + math.sin(a) * rear_r))
    points.append((mid.x, mid.z - (front_r + rear_r) / 2 + 0.002))
    return points


def engine(rig):
    c = CRANK
    case = [(0.13, 0.065), (0.14, -0.03), (0.11, -0.1), (0.05, -0.14), (-0.04, -0.14), (-0.1, -0.11), (-0.135, -0.04), (-0.135, 0.065), (-0.03, 0.065)]
    rig.add(extrude_outline([(c.x + x, c.z + z) for x, z in case], -0.068, 0.068, "alloy", round=0.012, count=36, smooth=False))
    timing = [(0.1, 0.02), (0.095, -0.045), (0.06, -0.08), (0.0, -0.092), (-0.06, -0.08), (-0.1, -0.045), (-0.13, 0.02), (-0.16, 0.09), (-0.172, 0.145), (-0.155, 0.188), (-0.112, 0.2), (-0.078, 0.178), (-0.055, 0.125), (-0.015, 0.078), (0.05, 0.062)]
    rig.add(extrude_outline([(c.x + x, c.z + z) for x, z in timing], -0.104, -0.064, "polished", round=0.016, count=48, smooth=True))
    boss = c + v(-0.118, 0, 0.152)
    rig.add(knob(v(boss.x, -0.103, boss.z), 0.036, 0.016, "polished", axis=(0, -1, 0), segments=16))
    rig.add(knob(v(c.x + 0.005, -0.103, c.z - 0.01), 0.05, 0.01, "polished", axis=(0, -1, 0), segments=18))
    chest = [(0.11, -0.065), (0.11, -0.115), (0.07, -0.135), (-0.08, -0.135), (-0.1, -0.1), (-0.06, -0.07)]
    rig.add(extrude_outline([(c.x + x, c.z + z) for x, z in chest], -0.09, -0.066, "alloy", round=0.008, count=24, smooth=True))
    for x, z in ((0.075, -0.05), (0.02, -0.075), (-0.06, -0.06), (-0.12, 0.08), (-0.15, 0.16), (-0.065, 0.14), (0.06, 0.04), (-0.03, 0.065)):
        rig.add(bolt((c.x + x, -0.104, c.z + z), (0, -1, 0), 0.0065))
    base = c + AXIS * 0.065
    rig.add(finned(base, AXIS, 0.19, (0.05, 0.045), (0.088, 0.078), 10, IRON, IRON, shape="square", corner=0.25, pitch_ratio=0.32, taper=0.97, count=16))
    head = base + AXIS * 0.19
    rig.add(finned(head, AXIS, 0.075, (0.06, 0.056), (0.092, 0.082), 5, "alloy", "polished", shape="square", corner=0.3, pitch_ratio=0.4, taper=1.0, count=16))
    rocker = head + AXIS * 0.075
    rig.add(loft([ring(rocker + AXIS * h, v(1, 0, 0), LEFT, rounded_rect(2 * w, 2 * d, 0.02, 16)) for h, w, d in ((0.0, 0.085, 0.07), (0.026, 0.085, 0.07), (0.04, 0.072, 0.058))], "alloy"))
    for dx in (-0.034, 0.036):
        top = rocker + AXIS * 0.038 + v(dx, 0, 0)
        rig.add(revolve([(0.0, 0.0), (0.024, 0.0), (0.024, 0.012), (0.02, 0.019), (0.0, 0.021)], "polished", origin=top, axis=AXIS, segments=14))
    tube_low = v(boss.x + 0.026, -0.064, boss.z + 0.02)
    tube_high = head + v(-0.09, -0.064, 0.022)
    rig.add(rod(tube_low, tube_high, 0.0135, "chrome", segments=10))
    rig.add(rod(tube_high, tube_high + AXIS * 0.014, 0.017, "chrome", segments=10))
    rig.add(plate([(0.024, 0.02), (-0.024, 0.02), (-0.024, -0.02), (0.024, -0.02)], "trim_black", origin=base + v(0.01, -0.068, 0.012), u=(1, 0, 0), w=(0, 0, -1), depth=0.006, round=0.002))
    port = head + v(0.075, -0.012, 0.035)
    carb = v(0.662, -0.012, 0.6)
    rig.add(sweep([head + v(-0.065, -0.008, 0.035), carb + v(0.03, 0, 0)], 0.017, "alloy", segments=10, per=1))
    rig.add(rod(carb + v(0.035, 0, 0), carb + v(-0.03, 0, 0), 0.024, "alloy", segments=12))
    rig.add(revolve([(0.0, 0.0), (0.017, 0.0), (0.017, 0.045), (0.02, 0.048), (0.02, 0.056), (0.0, 0.058)], "alloy", origin=carb, axis=(0, 0, 1), segments=12))
    rig.add(revolve([(0.0, 0.0), (0.02, 0.0), (0.021, 0.04), (0.0, 0.045)], "alloy", origin=carb + v(0.005, 0, -0.005), axis=(0, 0, -1), segments=12))
    rig.add(sweep([carb + v(-0.03, 0, 0), v(0.6, -0.01, 0.595), v(0.565, -0.005, 0.585)], 0.02, "rubber", segments=10, per=2))
    rig.add(cable([carb + v(0, 0, 0.058), carb + v(0.02, 0.02, 0.12), v(0.82, 0.03, 0.8), v(0.9, 0.08, 0.95)], 0.0035, "rubber"))
    rig.add(extrude_outline([(0.565, 0.645), (0.44, 0.645), (0.44, 0.5), (0.565, 0.5)], -0.068, 0.068, "trim_black", round=0.012))
    rig.add(plate([(0.035, 0.02), (-0.035, 0.02), (-0.035, -0.02), (0.035, -0.02)], "chrome", origin=v(0.5, -0.069, 0.585), u=(1, 0, 0), w=(0, 0, -1), depth=0.002))
    g = GEARBOX
    shell_outline = [(0.096, 0.074), (0.064, 0.104), (-0.064, 0.104), (-0.096, 0.064), (-0.096, -0.074), (-0.064, -0.1), (0.064, -0.1), (0.096, -0.064)]
    rig.add(extrude_outline([(g.x + x, g.z + z) for x, z in shell_outline], -0.072, 0.056, "alloy", round=0.012, count=32, smooth=True))
    lid = [(p.x, p.y) for p in ellipse(0.088, 0.086, n=2.7, count=32)]
    rig.add(extrude_outline([(g.x + x, g.z + z) for x, z in lid], -0.102, -0.07, "polished", round=0.014, count=32, smooth=False))
    kick = g + v(-0.036, -0.102, 0.05)
    rig.add(knob(kick, 0.026, 0.02, "polished", axis=(0, -1, 0), segments=14))
    shift = g + v(0.038, -0.102, -0.056)
    rig.add(knob(shift, 0.016, 0.012, "polished", axis=(0, -1, 0), segments=10))
    for k in range(6):
        a = 2 * math.pi * (k + 0.5) / 6
        rig.add(bolt((g.x + math.cos(a) * 0.075, -0.102, g.z + math.sin(a) * 0.073), (0, -1, 0), 0.006))
    rig.add(extrude_outline([(0.71, 0.45), (0.635, 0.44), (0.625, 0.27), (0.71, 0.26)], -0.074, 0.074, "frame_black", round=0.004))
    rear = v(g.x, 0, g.z)
    rig.add(extrude_outline(kidney(c, 0.078, rear, 0.098, 0.016), 0.062, 0.105, "polished", round=0.02, count=44, smooth=True))
    rig.add(knob(v(g.x, 0.104, g.z), 0.06, 0.012, "polished", axis=(0, 1, 0), segments=20))
    rig.add(knob(v(c.x, 0.104, c.z + 0.005), 0.03, 0.008, "chrome", axis=(0, 1, 0), segments=14))
    for k in range(7):
        a = 2 * math.pi * k / 7
        rig.add(bolt((g.x + math.cos(a) * 0.075, 0.103, g.z + math.sin(a) * 0.075), (0, 1, 0), 0.006))
    return port, kick, shift


def frame(rig, steer):
    lo = steer.at_height(0.715)
    hi = steer.at_height(0.93)
    rig.add(rod(lo, hi, 0.03, "frame_black", segments=12))
    rig.add(sweep([hi + v(-0.01, 0, -0.02), v(0.85, 0, 0.765), v(0.62, 0, 0.705), v(0.55, 0, 0.63), v(0.52, 0, 0.48)], 0.021, "frame_black", segments=10, per=4))
    rig.add(sweep([lo + v(0, 0, 0.03), lo + v(-0.03, 0, -0.08), v(1.0, 0, 0.42), v(0.97, 0, 0.27)], 0.021, "frame_black", segments=10, per=4))
    rig.add(plate([(1.0, 0.38), (0.975, 0.24), (0.92, 0.24), (0.94, 0.38)], "frame_black", origin=(0, 0.07, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.006), mirror=True)
    rig.add(plate([(0.6, 0.48), (0.52, 0.5), (0.44, 0.38), (0.45, 0.28), (0.55, 0.245), (0.62, 0.27)], "frame_black", origin=(0, 0.05, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.006), mirror=True)
    rig.add(sweep([v(0.62, 0.02, 0.71), v(0.5, 0.1, 0.705), v(0.2, 0.105, 0.698), v(-0.05, 0.1, 0.705), v(-0.21, 0.09, 0.71)], 0.013, "frame_black", segments=8, per=4), mirror=True)
    rig.add(sweep([v(0.48, 0.09, 0.3), v(0.3, 0.1, 0.5), v(0.12, 0.105, 0.69)], 0.013, "frame_black", segments=8, per=3), mirror=True)
    rig.add(sweep([v(-0.02, 0.1, 0.42), v(-0.15, 0.095, 0.52), v(-0.22, 0.09, 0.66)], 0.009, "frame_black", segments=6, per=3), mirror=True)
    pivot = PIVOT
    rig.add(rod(pivot + v(0, -0.115, 0), pivot + v(0, 0.115, 0), 0.016, "frame_black", segments=10))
    for side in (-1, 1):
        rig.add(sweep([pivot + v(0, side * 0.1, 0), v(0.25, side * 0.1, 0.335), v(0.0, side * 0.1, rig.rear_radius)], 0.017, "frame_black", segments=10, per=2))
        rig.add(plate([(0.035, 0.022), (-0.035, 0.022), (-0.035, -0.022), (0.035, -0.022)], "frame_black", origin=v(0, side * 0.1 + side * 0.005, rig.rear_radius), u=(1, 0, 0), w=(0, 0, side), depth=0.01, round=0.003))
    rig.add(rod(v(0.36, -0.1, 0.34), v(0.36, 0.1, 0.34), 0.012, "frame_black", segments=8))
    for side in (-1, 1):
        rig.add(sweep([v(1.04, side * 0.025, 0.58), v(1.06, side * 0.15, 0.55), v(1.055, side * 0.2, 0.45), v(1.01, side * 0.195, 0.31), v(0.94, side * 0.12, 0.24), v(0.91, side * 0.03, 0.235)], 0.013, "chrome", segments=10, per=4))
    return pivot


def nacelle(rig, steer, lamp):
    stations = [
        (1.2, 0.932, 0.1, 0.1, 0.098),
        (1.165, 0.934, 0.116, 0.092, 0.11),
        (1.115, 0.94, 0.124, 0.078, 0.12),
        (1.065, 0.945, 0.12, 0.068, 0.115),
        (1.025, 0.95, 0.106, 0.06, 0.098),
        (1.0, 0.955, 0.086, 0.052, 0.065),
    ]
    rings = [ring(v(x, 0, z), LEFT, UP, ellipse(w, up, down, n=2.9, count=32)) for x, z, w, up, down in stations]
    rig.add(loft(rings, "body", along=2))
    rows = []
    for k in range(9):
        a = math.radians(28 + 124 * k / 8)
        row = []
        for x, r in ((1.19, 0.1), (1.207, 0.103), (1.222, 0.104), (1.232, 0.102)):
            row.append(v(x, math.cos(a) * r * 1.0, lamp.z + math.sin(a) * r * 1.0))
        rows.append(row)
    rig.add(shell(rows, 0.003, "body"))
    panel = [(0.075, 0.072), (-0.07, 0.06), (-0.07, -0.06), (0.075, -0.072)]
    tilt = math.radians(7)
    top = v(1.095, 0, 1.012)
    u = v(math.cos(tilt), 0, math.sin(tilt))
    rig.add(plate(panel, "body", origin=top, u=u, w=(0, 1, 0), depth=0.008, round=0.003, count=24, smooth=False))
    rig.add(plate(panel, "chrome", origin=top - v(0, 0, 0.002), u=u, w=(0, 1, 0), depth=0.003, round=0.0, count=24, smooth=False))
    face = top + v(0, 0, 0.009)
    normal = v(-math.sin(tilt), 0, math.cos(tilt))
    speedo = face + u * -0.02
    rig.add(disc(speedo, normal, 0.04, 0.012, "chrome", segments=22))
    rig.add(disc(speedo + normal * 0.002, normal, 0.034, 0.012, "gauge", segments=22))
    rig.add(plate([(0.002, 0.028), (-0.002, 0.028), (-0.002, 0.0), (0.002, 0.0)], CREAM, origin=speedo + normal * 0.0085, u=v(0, 1, 0), w=u, depth=0.001))
    ammeter = face + u * 0.045 + v(0, -0.035, 0)
    rig.add(disc(ammeter, normal, 0.016, 0.01, "chrome", segments=14))
    rig.add(disc(ammeter + normal * 0.002, normal, 0.012, 0.01, "gauge", segments=14))
    rig.add(disc(face + u * 0.045 + v(0, 0.035, 0), normal, 0.012, 0.014, "chrome", segments=10))
    pilot = v(1.165, 0, 1.03)
    rig.add(revolve([(0.0, 0.0), (0.016, 0.0), (0.016, 0.012), (0.0, 0.012)], "chrome", origin=pilot - v(0, 0, 0.006), axis=(0, 0, 1), segments=12))
    rig.headlight(lamp_lens(pilot + v(0.0, 0, 0.006), (0.4, 0, 1), 0.012, "lens_clear", segments=12))


def front_end(rig, steer):
    for side in (-1, 1):
        axle = rig.front_axle + v(0, side * 0.088, 0)
        top = steer.leg(1.01) + v(0, side * 0.088, 0)
        rig.add(fork_leg(top, axle, stanchion=0.018, slider=0.026, slider_len=0.32, upper="chrome", lower="polished", seal="polished", cap="chrome"))
        d = steer.direction
        s0 = axle + d * ((0.585 - rig.front_axle.z) / d.z)
        s1 = axle + d * ((0.93 - rig.front_axle.z) / d.z)
        rig.add(revolve([(0.0, 0.0), (0.03, 0.0), (0.034, 0.012), (0.034, (s1 - s0).length), (0.0, (s1 - s0).length)], "body", origin=s0, axis=d, segments=16))
        rig.add(revolve([(0.0, 0.0), (0.036, 0.0), (0.036, 0.006), (0.0, 0.006)], "chrome", origin=s0 + d * 0.004, axis=d, segments=16))
        mount = axle + d * ((0.9 - rig.front_axle.z) / d.z)
        rig.add(indicator(mount + v(0.0, side * 0.03, 0.0), mount + v(0.006, side * 0.09, 0.0), radius=0.019))
    for z in (0.8, 1.0):
        rig.add(triple_clamp(steer.leg(z).lerp(steer.at_height(z), 0.45), steer.direction, 0.088, "frame_black" if z < 0.9 else "chrome", thickness=0.022, radius=0.03))
    lamp = v(1.215, 0, 0.932)
    nacelle(rig, steer, lamp)
    body, lens = headlamp(lamp, (1, 0, -0.06), 0.09, depth=0.03, shell="body", bezel="chrome")
    rig.add(body)
    rig.headlight(lens)
    fender(rig, rig.front_axle, 0.355, 32, 214, 0.064, 0.055, 24, lambda t: 0.35 + 0.65 * math.sin(math.pi * min(1.0, t * 1.2)) ** 0.5)
    for side in (-1, 1):
        rig.add(sweep([rig.front_axle + v(0.0, side * 0.094, 0.0), rig.front_axle + v(0.24, side * 0.075, 0.18)], 0.006, "chrome", segments=6, per=1))
        rig.add(sweep([rig.front_axle + v(0.01, side * 0.094, 0.0), rig.front_axle + v(-0.2, side * 0.072, 0.24)], 0.006, "chrome", segments=6, per=1))
    rig.add(rod(rig.front_axle + v(-0.055, -0.088, -0.02), rig.front_axle + v(-0.15, -0.09, 0.08), 0.007, "alloy", segments=6))
    front_plate(rig)
    return lamp


def front_plate(rig):
    axle = rig.front_axle
    inner = []
    outer = []
    for k in range(9):
        a = math.radians(56 + 44 * k / 8)
        inner.append((axle.x + math.cos(a) * 0.372, axle.z + math.sin(a) * 0.372))
        outer.append((axle.x + math.cos(a) * 0.46, axle.z + math.sin(a) * 0.46))
    points = inner + outer[::-1]
    rig.add(plate(points, PLATE, origin=(0, -0.002, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.004))
    for side in (-1, 1):
        trim = [v(x, side * 0.0022, z) for x, z in outer[1:-1]]
        rig.add(sweep(trim, 0.0012, CREAM, segments=4, per=1))
        a = math.radians(78)
        cx = axle.x + math.cos(a) * 0.414
        cz = axle.z + math.sin(a) * 0.414

        def place(tx, ty, side=side, cx=cx, cz=cz):
            return v(cx - side * tx, side * 0.0024, cz + ty)

        rig.add(lettering("MDS 350", 0.042, CREAM, place))


def bars(rig, steer):
    clamp = steer.at_height(1.025)
    grips = []
    for side in (-1, 1):
        inner = v(0.875, side * 0.245, 1.075)
        outer = v(0.83, side * 0.36, 1.07)
        grips.append((inner, outer))
    path = [grips[0][1], grips[0][0], v(0.935, -0.19, 1.06), clamp + v(0.0, -0.1, 0.02), clamp + v(0.0, 0.1, 0.02), v(0.935, 0.19, 1.06), grips[1][0], grips[1][1]]
    rig.add(sweep(path, 0.0112, "chrome", segments=10, per=4))
    for side in (-1, 1):
        rig.add(rod(clamp + v(0, side * 0.045, -0.025), clamp + v(0, side * 0.045, 0.02), 0.012, "chrome", segments=8))
    centres = []
    for inner, outer in grips:
        side = 1 if inner.y > 0 else -1
        axis = (outer - inner).normalized()
        rig.add(grip(inner + axis * 0.012, outer, radius=0.017, material="rubber"))
        rig.add(revolve([(0.0, 0.0), (0.024, 0.0), (0.026, 0.035), (0.0, 0.035)], "trim_black", origin=inner - axis * 0.025, axis=axis, segments=10))
        pivot = inner + v(0.03, side * -0.005, 0.0)
        rig.add(lever(pivot, outer + v(0.07, side * 0.005, -0.015), material="chrome"))
        rig.add(mirror(inner + v(0.01, side * -0.02, 0.02), inner + v(-0.005, side * 0.05, 0.215), radius=0.048, material="chrome"))
        rig.add(cable([pivot + v(0, 0, 0.01), pivot + v(0.08, -side * 0.05, -0.08), v(1.15, side * 0.05, 0.84), v(1.15, side * 0.08, 0.7)], 0.0035, "rubber"))
        centres.append(inner.lerp(outer, 0.45))
    return centres


def seat(rig):
    rails = [v(0.535, 0, 0.765), v(0.47, 0, 0.755), v(0.3, 0, 0.752), v(0.14, 0, 0.756), v(0.05, 0, 0.772), v(-0.08, 0, 0.776), v(-0.205, 0, 0.775)]
    profiles = [rounded_rect(0.15, 0.06, 0.025, 24), rounded_rect(0.24, 0.095, 0.04, 24), rounded_rect(0.28, 0.1, 0.045, 24), rounded_rect(0.275, 0.1, 0.045, 24), rounded_rect(0.262, 0.114, 0.04, 24), rounded_rect(0.256, 0.118, 0.034, 24), rounded_rect(0.25, 0.116, 0.028, 24)]
    rig.add(loft_path(rails, profiles, "seat_black", per=4, up=UP))
    piping = [v(x, 0, z) for x, z in ((0.47, 0.705), (0.3, 0.703), (0.14, 0.707), (0.05, 0.716), (-0.08, 0.719), (-0.2, 0.719))]
    for side in (-1, 1):
        rig.add(sweep([p + v(0, side * 0.12, 0) for p in piping], 0.006, "trim_black", segments=5, per=3))
    hoop = [v(0.0, -0.125, 0.708), v(-0.17, -0.12, 0.716), v(-0.24, -0.1, 0.722), v(-0.262, 0.0, 0.724), v(-0.24, 0.1, 0.722), v(-0.17, 0.12, 0.716), v(0.0, 0.125, 0.708)]
    rig.add(sweep(hoop, 0.0095, "chrome", segments=8, per=4))


def side_box(rig, side):
    outline_points = [(0.42, 0.69), (0.165, 0.69), (0.18, 0.62), (0.22, 0.5), (0.26, 0.455), (0.32, 0.443), (0.385, 0.455), (0.415, 0.5)]
    y0 = 0.1 if side > 0 else -0.17
    rig.add(plate(outline_points, "body", origin=(0, y0, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.07, round=0.02, count=40, smooth=True))
    centre = v(0.3, 0, 0.565)
    face = side * 0.1704
    inset = []
    for x, z in outline_points:
        inset.append(v(centre.x + (x - centre.x) * 0.84, face, centre.z + (z - centre.z) * 0.8))
    dense = resample(inset, 40, loop=True, smooth=True)
    rig.add(sweep(dense + dense[:2], 0.0017, GOLD, segments=4, per=1, caps=False))
    badge = v(0.31, side * 0.171, 0.555)
    rig.add(plate([(0.04, 0.0), (0.026, 0.016), (-0.026, 0.016), (-0.04, 0.0), (-0.026, -0.016), (0.026, -0.016)], "chrome", origin=badge - v(0, side * 0.001, 0), u=(1, 0, 0), w=(0, 0, side), depth=0.0025, count=18, smooth=True))
    for text, dz, size in (("BULLET", 0.0045, 0.016), ("350", -0.0085, 0.013)):

        def place(tx, ty, dz=dz):
            return v(badge.x - side * tx, side * 0.1732, badge.z + dz + ty)

        rig.add(lettering(text, size, GOLD if dz < 0 else "trim_black", place))
    rig.add(bolt((0.37, side * 0.17, 0.64), (0, side, 0), 0.01))


def rear_end(rig):
    axle = rig.rear_axle
    fender(rig, axle, 0.37, 36, 182, 0.075, 0.07, 24, lambda t: 0.25 + 0.75 * math.sin(math.pi * min(1.0, 0.1 + t)) ** 0.4)
    tail = axle + v(math.cos(math.radians(163)) * 0.405, 0, math.sin(math.radians(163)) * 0.405)
    housing = tail + v(-0.045, 0, 0.012)
    rig.add(plate([(0.0, -0.03), (0.0, 0.03), (-0.06, 0.03), (-0.06, -0.03)], "frame_black", origin=tail + v(0.0, -0.002, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.004))
    rig.add(loft([ring(housing + v(dx, 0, 0), LEFT, UP, rounded_rect(w, h, 0.02, 20)) for dx, w, h in ((0.025, 0.08, 0.05), (0.0, 0.1, 0.065), (-0.03, 0.1, 0.065), (-0.035, 0.09, 0.056))], "chrome"))
    rig.taillight(plate([(-0.042, -0.026), (0.042, -0.026), (0.042, 0.026), (-0.042, 0.026)], "lens_tail", origin=housing + v(-0.035, 0, 0), u=(0, -1, 0), w=(0, 0, 1), depth=0.008, round=0.003, count=20, smooth=True))
    number = housing + v(-0.015, 0, -0.1)
    lean = v(0.15, 0, 1).normalized()
    rig.add(loft([ring(number + v(dx, 0, 0), LEFT, lean, rounded_rect(0.215, 0.135, 0.01, 16)) for dx in (0.03, -0.004)], "frame_black"))
    rig.add(plate([(-0.1, -0.06), (0.1, -0.06), (0.1, 0.06), (-0.1, 0.06)], PLATE, origin=number + v(-0.006, 0, 0), u=(0, -1, 0), w=lean, depth=0.004, round=0.001))

    def place(tx, ty):
        return number + v(-0.0075, 0, 0) + v(0, -tx, 0) + lean * ty

    rig.add(lettering("MDS 350", 0.045, CREAM, place))
    for side in (-1, 1):
        rig.add(indicator(tail + v(0.05, side * 0.07, -0.01), tail + v(0.04, side * 0.15, 0.0), radius=0.019))
        rig.add(sweep([v(0.1, side * 0.118, 0.665), v(-0.1, side * 0.1, 0.62), v(-0.24, side * 0.085, 0.5), v(-0.31, side * 0.08, 0.42)], 0.008, "chrome", segments=6, per=3))
    for side in (-1, 1):
        lower = v(0.02, side * 0.118, rig.rear_radius + 0.04)
        upper = v(0.1, side * 0.118, 0.665)
        rig.add(shock(lower, upper, body_r=0.017, spring_r=0.027, wire_r=0.0045, coils=7, spring=(0.12, 0.6), body="chrome", spring_material="chrome", eye="frame_black"))
        d = (upper - lower).normalized()
        rig.add(revolve([(0.0, 0.0), (0.035, 0.0), (0.036, 0.012), (0.036, 0.15), (0.03, 0.16), (0.0, 0.16)], "chrome", origin=upper - d * 0.175, axis=d, segments=16))


def exhaust(rig, port):
    clamp = v(0.56, -0.162, 0.213)
    header = [port, port + v(0.04, -0.03, -0.015), v(0.99, -0.09, 0.56), v(1.02, -0.115, 0.44), v(1.01, -0.13, 0.32), v(0.96, -0.142, 0.235), v(0.87, -0.152, 0.2), v(0.7, -0.158, 0.2), clamp + v(0.01, 0, 0)]
    rig.add(sweep(header, 0.019, "chrome", segments=12, per=3))
    tail = v(-0.355, -0.168, 0.29)
    rig.add(muffler(clamp - v(0.004, 0, 0), tail, [(0.0, 0.0225), (0.05, 0.024), (0.15, 0.044), (0.21, 0.048), (0.82, 0.048), (0.91, 0.043), (0.97, 0.027), (1.0, 0.02)], "chrome", end_cap="polished", segments=20))
    rig.add(rod(clamp + v(0.022, 0, -0.001), clamp + v(-0.018, 0, 0.001), 0.027, "chrome", segments=14))
    for dz in (-1, 1):
        rig.add(rod(clamp + v(0.002, -0.02, dz * 0.022), clamp + v(0.002, -0.036, dz * 0.022), 0.006, "steel", segments=6))
    d = (tail - clamp).normalized()
    rig.add(rod(tail - d * 0.004, tail + d * 0.035, 0.011, "chrome", segments=10))
    rig.add(disc(tail + d * 0.036, d, 0.008, 0.002, "trim_black", segments=10))
    rig.add(sweep([v(0.04, -0.122, 0.345), v(0.035, -0.15, 0.32), v(0.03, -0.165, 0.305)], 0.007, "frame_black", segments=6, per=2))


def stand(rig):
    for side in (-1, 1):
        rig.add(sweep([v(0.5, side * 0.098, 0.2), v(0.4, side * 0.105, 0.185), v(0.25, side * 0.112, 0.19)], 0.011, "frame_black", segments=8, per=3))
        rig.add(rod(v(0.25, side * 0.112, 0.19), v(0.235, side * 0.13, 0.205), 0.012, "frame_black", segments=8))
    rig.add(rod(v(0.5, -0.1, 0.2), v(0.5, 0.1, 0.2), 0.012, "frame_black", segments=8))
    rig.add(rod(v(0.32, -0.108, 0.186), v(0.32, 0.108, 0.186), 0.01, "frame_black", segments=8))
    rig.add(rod(v(0.3, 0.108, 0.187), v(0.29, 0.16, 0.19), 0.008, "frame_black", segments=6))


def controls(rig, kick, shift):
    pegs = [v(0.62, side * 0.205, PEG_Z) for side in (-1, 1)]
    for peg in pegs:
        side = 1 if peg.y > 0 else -1
        rig.add(rod(v(peg.x, side * 0.07, peg.z), v(peg.x, side * 0.15, peg.z), 0.011, "frame_black", segments=8))
        rig.add(revolve([(0.0, 0.0), (0.018, 0.0), (0.02, 0.01), (0.02, 0.085), (0.017, 0.095), (0.0, 0.095)], "rubber", origin=v(peg.x, side * 0.14, peg.z), axis=(0, side, 0), segments=12))
    toe = v(0.71, -0.128, 0.272)
    rig.add(sweep([shift + v(0, -0.012, 0), shift + v(0.05, -0.02, -0.02), toe], 0.0065, "chrome", segments=6, per=2))
    rig.add(rod(toe, toe + v(0, -0.045, 0), 0.0095, "rubber", segments=8))
    kick_tip = v(0.635, -0.135, 0.3)
    rig.add(sweep([kick + v(0, -0.02, 0), kick + v(0.05, -0.03, -0.05), kick_tip], 0.0085, "chrome", segments=6, per=2))
    rig.add(rod(kick_tip, kick_tip + v(-0.02, -0.04, 0.035), 0.01, "rubber", segments=8))
    brake_pivot = v(0.565, 0.112, 0.225)
    rig.add(sweep([brake_pivot, v(0.65, 0.13, 0.215), v(0.715, 0.14, 0.222)], 0.007, "chrome", segments=6, per=2))
    rig.add(rod(v(0.705, 0.135, 0.222), v(0.73, 0.18, 0.222), 0.012, "rubber", segments=8))
    rig.add(rod(brake_pivot, v(0.06, 0.098, 0.285), 0.005, "chrome", segments=6))
    rig.add(rod(v(0.06, 0.098, 0.285), v(0.03, 0.09, 0.34), 0.006, "frame_black", segments=6))
    rig.add(rod(v(0.07, 0.09, 0.33), v(0.2, 0.1, 0.338), 0.006, "frame_black", segments=6))
    for side in (-1, 1):
        rig.add(rod(v(0.14, side * 0.105, 0.34), v(0.14, side * 0.2, 0.34), 0.008, "frame_black", segments=6))
        rig.add(rod(v(0.14, side * 0.16, 0.34), v(0.14, side * 0.215, 0.34), 0.015, "rubber", segments=8))
    return pegs


def final_drive(rig):
    front = v(GEARBOX.x, CHAIN_Y, GEARBOX.z)
    loop = resample(chain_path(rig.rear_axle, REAR_SPROCKET, front, FRONT_SPROCKET), 56, loop=True, smooth=False)
    links = [ring(v(p.x, CHAIN_Y, p.y), LEFT, v(-(q - p).y, 0, (q - p).x).normalized(), rounded_rect(0.018, 0.011, 0.003, 6)) for p, q in zip(loop, loop[1:] + loop[:1])]
    rig.add(loft(links, "chain", caps=False, loop=True))
    r0 = rig.rear_axle
    slope = (front.z + FRONT_SPROCKET - (r0.z + REAR_SPROCKET)) / front.x
    across = [(0.03, 0.004), (0.036, 0.012), (0.06, 0.016), (0.08, 0.012), (0.088, 0.0), (0.09, -0.022)]
    grid = []
    for k in range(9):
        x = -0.03 + (0.5 + 0.03) * k / 8
        z = r0.z + REAR_SPROCKET + slope * x + 0.018
        grid.append([v(x, y, z + dz) for y, dz in across])
    rig.add(shell(grid, 0.0025, "frame_black"))


def build():
    rig = Rig(
        WHEELBASE,
        front=dict(rim=19, width=0.0826, aspect=0.95, kind="laced", spokes=40, cross=3, crown=0.6, rim_width=0.052, hub_width=0.05, drum={"side": -1, "radius": 0.098, "fins": 0, "small": 0.05}, spoke_metal="chrome", hub_metal="alloy"),
        rear=dict(rim=19, width=0.0826, aspect=0.98, kind="laced", spokes=40, cross=3, crown=0.6, rim_width=0.052, hub_width=0.05, drum={"side": 1, "radius": 0.1, "fins": 3, "small": 0.045}, spoke_metal="chrome", hub_metal="alloy", sprocket_spec={"side": 1, "teeth": 40, "radius": REAR_SPROCKET, "offset": CHAIN_Y}),
    )
    steer = rig.steering(RAKE, OFFSET)
    frame(rig, steer)
    port, kick, shift = engine(rig)
    exhaust(rig, port)
    tank(rig)
    front_end(rig, steer)
    grips = bars(rig, steer)
    seat(rig)
    for side in (-1, 1):
        side_box(rig, side)
    rear_end(rig)
    final_drive(rig)
    stand(rig)
    rig.add(knob(v(1.03, 0.05, 0.62), 0.045, 0.03, "trim_black", axis=(1, 0, 0.2), segments=14))
    pegs = controls(rig, kick, shift)
    rig.rider(v(0.33, 0, 0.802), grips, pegs, outfit="classic", helmet="open")
    return rig
