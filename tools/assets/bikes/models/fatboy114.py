import math

import bmesh
from mathutils import Vector

from bikekit import (
    FORWARD,
    INCH,
    LEFT,
    UP,
    Rig,
    box,
    caliper,
    chain,
    disc,
    ellipse,
    extrude_outline,
    finned,
    fork_leg,
    grip,
    lamp_lens,
    lever,
    loft,
    loft_path,
    loft_x,
    merge,
    muffler,
    outline,
    plate,
    register_material,
    revolve,
    ring,
    rod,
    rotor,
    rounded_rect,
    shell,
    sweep,
    triple_clamp,
    tyre,
    v,
)

PAINT = "#0b0b0c"

WHEELBASE = 1.665
FORK_ANGLE = 32.0
FORK_HALF = 0.14
SEAT = v(0.45, 0, 0.705)
GRIP_INNER = v(1.0, 0.3, 1.092)
GRIP_OUTER = v(0.962, 0.43, 1.086)
BOARD = v(1.07, 0.28, 0.258)
CRANK = v(0.92, 0, 0.31)

FACE = register_material("fatboy114_face", "#f4f5f5", roughness=0.34, metallic=0.25)
POCKET = register_material("fatboy114_recess", "#3a3d40", roughness=0.6, metallic=0.2)
WINDOW = register_material("fatboy114_window", "#1d1f21", roughness=0.7, metallic=0.1)
BRIGHT = register_material("fatboy114_bright", "#f2f3f3", roughness=0.2, metallic=0.8)
PULLEY = register_material("fatboy114_satin_pulley", "#aeb2b5", roughness=0.36, metallic=0.8)
BELT = register_material("fatboy114_belt", "#141414", roughness=0.85, metallic=0.0)
GLOSS = register_material("fatboy114_gloss_black", "#0b0c0d", roughness=0.22, metallic=0.25)
CASE = register_material("fatboy114_case", "#1a1c1e", roughness=0.42, metallic=0.5)
SATIN = register_material("fatboy114_satin", "#b3b7b9", roughness=0.3, metallic=0.9)
FIN = register_material("fatboy114_fin_edge", "#e3e6e7", roughness=0.24, metallic=0.85)
INK = register_material("fatboy114_ink", "#050505", roughness=0.4, metallic=0.0)

TANK = [
    (1.235, 0.89, 0.81, 0.05),
    (1.205, 0.912, 0.772, 0.115),
    (1.15, 0.925, 0.742, 0.155),
    (1.06, 0.925, 0.724, 0.17),
    (0.96, 0.91, 0.716, 0.172),
    (0.86, 0.877, 0.713, 0.163),
    (0.77, 0.828, 0.722, 0.138),
    (0.71, 0.792, 0.74, 0.095),
    (0.685, 0.772, 0.75, 0.05),
]


def dome(centre, radius, depth, material, axis=(0, 1, 0), segments=16):
    return revolve([(0.0, 0.0), (radius, 0.0), (radius * 0.97, depth * 0.45), (radius * 0.7, depth * 0.9), (0.0, depth)], material, origin=centre, axis=axis, segments=segments, per=1)


def lerp_table(table, x, column):
    rows = sorted(table, key=lambda r: r[0])
    if x <= rows[0][0]:
        return rows[0][column]
    for a, b in zip(rows, rows[1:]):
        if a[0] <= x <= b[0]:
            f = (x - a[0]) / (b[0] - a[0])
            return a[column] + (b[column] - a[column]) * f
    return rows[-1][column]


def tank_station(row):
    x, top, bottom, half = row
    centre = bottom + 0.42 * (top - bottom)
    return (x, centre, half, top - centre, centre - bottom, 2.5)


def tank_surface_y(x, z):
    top = lerp_table(TANK, x, 1)
    bottom = lerp_table(TANK, x, 2)
    half = lerp_table(TANK, x, 3)
    centre = bottom + 0.42 * (top - bottom)
    reach = (top - centre) if z >= centre else (centre - bottom)
    t = min(0.999, abs(z - centre) / reach)
    return half * (1 - t**2.5) ** (1 / 2.5)


def polar(r, t, angle):
    return (r * math.cos(angle) - t * math.sin(angle), r * math.sin(angle) + t * math.cos(angle))


def lakester(rim_w, hub_w, count=18, inner=0.148, outer=0.199, depth=0.017):
    fy = rim_w * 0.42
    floor = fy - depth
    bm = bmesh.new()
    profile = [
        (0.045, -(hub_w + 0.01)),
        (0.12, -fy),
        (inner, -fy),
        (inner, -floor),
        (outer, -floor),
        (outer, -fy),
        (0.209, -fy),
        (0.209, fy),
        (outer, fy),
        (outer, floor),
        (inner, floor),
        (inner, fy),
        (0.12, fy),
        (0.045, hub_w + 0.01),
    ]
    materials = [FACE, FACE, POCKET, POCKET, POCKET, FACE, FACE, FACE, POCKET, POCKET, POCKET, FACE, FACE, FACE]
    merge(bm, revolve(profile, materials, segments=36, close=True))
    rib = [(inner - 0.002, -0.014), (inner + 0.007, -0.0088), (outer - 0.008, -0.0088), (outer + 0.002, -0.017), (outer + 0.002, 0.017), (outer - 0.008, 0.0088), (inner + 0.007, 0.0088), (inner - 0.002, 0.014)]
    for k in range(count):
        angle = 2 * math.pi * k / count
        pts = [polar(r, t, angle) for r, t in rib]
        for side in (1, -1):
            y0, y1 = sorted((side * (floor - 0.001), side * fy))
            merge(bm, extrude_outline(pts, y0, y1, FACE))
    for side in (1, -1):
        lip = [(0.206, side * (fy - 0.004)), (0.211, side * (fy + 0.007)), (0.225, side * (rim_w / 2 + 0.002)), (0.2286, side * (fy - 0.01))]
        merge(bm, revolve(lip, BRIGHT, segments=36, close=True))
        merge(bm, revolve([(0.0, side * (fy + 0.03)), (0.03, side * (fy + 0.028)), (0.042, side * (fy + 0.012)), (0.046, side * fy), (0.0, side * fy)], "chrome", segments=20, per=1))
    merge(bm, revolve([(0, -hub_w - 0.016), (0.04, -hub_w - 0.016), (0.045, -hub_w), (0.045, hub_w), (0.04, hub_w + 0.016), (0, hub_w + 0.016)], "chrome", segments=24))
    return bm


def pulley_detail(offset):
    parts = []
    parts.append(disc(v(0, offset, 0), LEFT, 0.15, 0.007, PULLEY, segments=40, inner=0.03))
    count = 11
    pitch = 2 * math.pi / count
    for k in range(count):
        a = pitch * k
        r0 = 0.06
        r1 = 0.127
        h0 = pitch / 2 - 0.0125 / r0
        h1 = pitch / 2 - 0.0135 / r1
        pts = [(math.cos(a - h0) * r0, math.sin(a - h0) * r0), (math.cos(a - h1) * r1, math.sin(a - h1) * r1), (math.cos(a) * (r1 + 0.002), math.sin(a) * (r1 + 0.002)), (math.cos(a + h1) * r1, math.sin(a + h1) * r1), (math.cos(a + h0) * r0, math.sin(a + h0) * r0)]
        parts.append(extrude_outline(pts, offset + 0.0034, offset + 0.0044, WINDOW))
    parts.append(disc(v(0, offset + 0.004, 0), LEFT, 0.055, 0.006, BRIGHT, segments=24))
    parts.append(disc(v(0, offset + 0.0035, 0), LEFT, 0.1395, 0.004, BRIGHT, segments=40, inner=0.133))
    return parts


def lakester_wheel(width, aspect, rim_w, hub_w, crown, rotors, extra=()):
    rim_r = 18 * INCH / 2
    height = width * aspect
    bm = tyre(rim_r, width, height, segments=40, rim_width=rim_w, crown=crown)
    merge(bm, lakester(rim_w, hub_w))
    for spec in rotors:
        merge(bm, rotor(segments=40, **spec))
    for part in extra:
        merge(bm, part)
    return bm, rim_r + height


def front_wheel():
    return lakester_wheel(0.16, 0.6, 0.1, 0.034, 0.66, [{"radius": 0.15, "inner": 0.108, "offset": 0.064, "holes": 24, "carrier": SATIN, "bolts": 7, "hub_radius": 0.05}])


def rear_wheel():
    return lakester_wheel(0.24, 0.4, 0.2, 0.074, 0.8, [{"radius": 0.146, "inner": 0.105, "offset": -0.1, "holes": 24, "carrier": SATIN, "bolts": 7, "hub_radius": 0.05}], pulley_detail(0.1))


def fork_dir():
    a = math.radians(FORK_ANGLE)
    return Vector((-math.sin(a), 0, math.cos(a)))


def leg_point(rig, z):
    d = fork_dir()
    return rig.front_axle + d * ((z - rig.front_axle.z) / d.z)


def front_end(rig):
    d = fork_dir()
    normal = Vector((d.z, 0, -d.x))
    axle = rig.front_axle
    top_z = 0.985
    for side in (1, -1):
        y = side * FORK_HALF
        top = leg_point(rig, 0.66) + v(0, y, 0)
        bottom = axle + v(0, y, 0)
        rig.add(fork_leg(top, bottom, stanchion=0.027, slider=0.036, slider_len=0.27, upper="chrome", lower=SATIN, seal="chrome", cap="chrome", lug=0.034))
        cover_low = leg_point(rig, 0.6) + v(0, y, 0)
        reach = (leg_point(rig, top_z) - leg_point(rig, 0.6)).length
        rig.add(revolve([(0.0, 0.0), (0.03, 0.0), (0.04, 0.03), (0.041, 0.1), (0.041, reach), (0.0, reach)], "chrome", origin=cover_low, axis=d, segments=20))
        rig.add(revolve([(0.0, side * 0.0), (0.03, 0.0), (0.03, 0.02), (0.024, 0.034), (0.0, 0.036)], "chrome", origin=bottom + v(0, side * 0.034, 0), axis=(0, side, 0), segments=16, per=2))
        reflector_a = axle + d * 0.1 + normal * 0.012 + v(0, side * 0.172, 0)
        reflector_b = axle + d * 0.21 + normal * 0.012 + v(0, side * 0.172, 0)
        rig.add(sweep([reflector_a, reflector_b], 0.0075, "lens_amber", segments=8, per=1))
    centre = leg_point(rig, top_z - 0.02)
    rig.add(triple_clamp(centre + v(-0.03, 0, 0), d, FORK_HALF, "chrome", thickness=0.022, radius=0.036, stem=0.05))
    nacelle = [(1.21, 0.977), (1.32, 0.993), (1.438, 0.989), (1.467, 0.963), (1.448, 0.849), (1.425, 0.821), (1.33, 0.813), (1.29, 0.845)]
    rig.add(nacelle_body(nacelle, 0.175))
    rig.add(loft_x([(1.215, 0.981, 0.12, 0.004, 0.006, 3.0), (1.3, 0.996, 0.15, 0.004, 0.006, 3.0), (1.42, 0.992, 0.15, 0.004, 0.006, 3.0), (1.448, 0.98, 0.12, 0.004, 0.006, 3.0)], "chrome", count=20, along=2))
    face_up = Vector((0.164, 0, 0.986))
    axis = Vector((0.986, 0, -0.164))
    lamp_centre = v(1.457, 0, 0.904)
    rig.add(plate(rounded_rect(0.232, 0.178, 0.07, 32), "chrome", origin=lamp_centre + axis * 0.014, u=LEFT, w=face_up, depth=0.03, round=0.01, steps=1))
    rig.add(disc(lamp_centre + axis * 0.0145, axis, 0.098, 0.004, "chrome", segments=32, inner=0.086))
    rig.headlight(lamp_lens(lamp_centre + axis * 0.0145, axis, 0.088, "lens_head", depth=0.014, segments=32))
    front = lamp_centre + axis * 0.0145
    rig.add(disc(front + axis * 0.009, axis, 0.084, 0.006, "gauge", segments=32, inner=0.068))
    rig.add(disc(front + axis * 0.0125, axis, 0.07, 0.002, "chrome", segments=32, inner=0.066))
    rig.add(disc(front + axis * 0.018, axis, 0.03, 0.004, "chrome", segments=24, inner=0.022))
    rig.add(disc(front + axis * 0.0175, axis, 0.023, 0.003, "gauge", segments=24))
    rig.add(plate(rounded_rect(0.13, 0.012, 0.005, 12), "chrome", origin=front + axis * 0.012, u=LEFT, w=face_up, depth=0.008))
    for k in (-1, 1):
        rig.add(disc(front + axis * 0.016 + face_up * 0.042 * k, axis, 0.016, 0.003, "chrome", segments=16, inner=0.011))
    fender(rig)


def nacelle_body(points, half):
    base = outline(points, 32, True)
    cx = sum(p.x for p in base) / len(base)
    cz = sum(p.y for p in base) / len(base)
    rings = []
    for k in range(11):
        theta = math.radians(-90 + 180 * k / 10)
        y = half * math.sin(theta)
        edge = abs(math.sin(theta))
        f = max(0.05, math.cos(theta)) ** 0.18 if k not in (0, 10) else 0.62
        if k in (0, 10):
            y = half * 0.985 * math.copysign(1, y)
        ring_points = []
        for p in base:
            px = cx + (p.x - cx) * f
            pz = cz + (p.y - cz) * f
            if pz < cz:
                pz += 0.045 * edge**2 * (cz - pz) / 0.08
                px -= 0.012 * edge**2
            ring_points.append(v(px, y, pz))
        rings.append(ring_points)
    return loft(rings, "chrome")


def fender(rig):
    axle = rig.front_axle
    profile = [(-0.103, -0.055), (-0.102, -0.02), (-0.095, 0.004), (-0.078, 0.015), (-0.04, 0.021), (0.0, 0.023), (0.04, 0.021), (0.078, 0.015), (0.095, 0.004), (0.102, -0.02), (0.103, -0.055)]
    grid = []
    for k in range(24):
        a = math.radians(48 + (158 - 48) * k / 23)
        r0 = 0.355
        row = []
        for y, dr in profile:
            depth = dr if k > 1 else max(dr, -0.02)
            r = r0 + depth
            row.append(axle + v(math.cos(a) * r, y, math.sin(a) * r))
        grid.append(row)
    rig.add(shell(grid, 0.004, "body"))
    for side in (1, -1):
        for a in (95, 150):
            t = math.radians(a)
            p = axle + v(math.cos(t) * 0.33, side * 0.103, math.sin(t) * 0.33)
            q = leg_point(rig, p.z) + v(0, side * (FORK_HALF - 0.03), 0)
            rig.add(rod(p, q, 0.009, SATIN, segments=8))


def tank(rig):
    rig.add(loft_x([tank_station(r) for r in TANK], "body", count=26, along=3))
    stations = []
    for x in (1.19, 1.16, 1.12, 1.02, 0.92, 0.84, 0.78):
        top = lerp_table(TANK, x, 1)
        half = 0.055 if x > 0.8 else 0.035
        if x > 1.18:
            half = 0.03
        stations.append((x, top - 0.006, half, 0.022, 0.012, 3.4))
    rig.add(loft_x(stations, "chrome", count=20, along=2))
    gx = 1.12
    gz = lerp_table(TANK, gx, 1) + 0.026
    gauge_axis = Vector((-0.45, 0, 0.89)).normalized()
    centre = v(gx, 0, gz)
    rig.add(revolve([(0.0, -0.025), (0.07, -0.025), (0.07, 0.008), (0.066, 0.014), (0.0, 0.014)], "chrome", origin=centre, axis=gauge_axis, segments=28, per=1))
    rig.add(disc(centre + gauge_axis * 0.015, gauge_axis, 0.058, 0.002, "gauge", segments=28))
    rig.add(rod(centre + gauge_axis * 0.0165, centre + gauge_axis * 0.0165 + v(0.0, -0.045, 0.0), 0.0018, "lens_amber", segments=4))
    cap = v(0.99, -0.075, lerp_table(TANK, 0.99, 1) - 0.006)
    rig.add(revolve([(0.0, 0.0), (0.034, 0.0), (0.034, 0.01), (0.028, 0.018), (0.0, 0.02)], "chrome", origin=cap, axis=(0, -0.12, 1), segments=20, per=2))
    badge(rig)


def badge(rig):
    bx = 0.975
    bz = 0.842
    y = tank_surface_y(bx, bz)
    wing = [(-0.102, 0.02), (-0.07, 0.03), (-0.03, 0.028), (0.03, 0.028), (0.07, 0.03), (0.102, 0.02), (0.08, 0.004), (0.04, -0.012), (-0.04, -0.012), (-0.08, 0.004)]
    pts = [(bx + x, bz + z) for x, z in wing]
    rig.add(extrude_outline(pts, y - 0.008, y + 0.004, BRIGHT, count=20, smooth=True), mirror=True)
    for k, (length, dz) in enumerate(((0.06, 0.016), (0.05, 0.006), (0.036, -0.003))):
        for sx in (-1, 1):
            rig.add(box(v(bx + sx * (0.04 + length / 2), y + 0.0045, bz + dz), (length, 0.0015, 0.0022), INK), mirror=True)
    medal = v(bx, y, bz + 0.006)
    rig.add(revolve([(0.0, 0.0), (0.038, 0.0), (0.038, 0.006), (0.034, 0.01), (0.0, 0.01)], BRIGHT, origin=medal - v(0, 0.004, 0), axis=(0, 1, 0), segments=20), mirror=True)
    rig.add(disc(medal + v(0, 0.0065, 0), LEFT, 0.031, 0.0012, INK, segments=20, inner=0.026), mirror=True)
    rig.add(disc(medal + v(0, 0.0065, 0), LEFT, 0.019, 0.0012, INK, segments=16, inner=0.016), mirror=True)
    rig.add(box(medal + v(0, 0.0068, 0), (0.07, 0.0016, 0.014), BRIGHT), mirror=True)
    rig.add(box(medal + v(0, 0.0078, 0), (0.05, 0.0012, 0.004), INK), mirror=True)


def seat(rig):
    rider = [
        (0.775, 0.792, 0.765, 0.05),
        (0.735, 0.788, 0.735, 0.095),
        (0.66, 0.758, 0.69, 0.14),
        (0.56, 0.724, 0.668, 0.168),
        (0.46, 0.709, 0.66, 0.178),
        (0.38, 0.718, 0.665, 0.172),
        (0.33, 0.748, 0.68, 0.155),
        (0.3, 0.78, 0.7, 0.13),
        (0.285, 0.792, 0.72, 0.09),
    ]
    rig.add(loft_x([tank_station(r) for r in rider], "seat_black", count=24, along=3))
    pillion = [
        (0.34, 0.785, 0.76, 0.06),
        (0.315, 0.815, 0.755, 0.11),
        (0.25, 0.826, 0.755, 0.135),
        (0.1, 0.826, 0.758, 0.135),
        (0.02, 0.818, 0.762, 0.12),
        (-0.015, 0.8, 0.768, 0.08),
        (-0.025, 0.786, 0.774, 0.04),
    ]
    rig.add(loft_x([tank_station(r) for r in pillion], "seat_black", count=24, along=3))
    welt = [(0.33, 0.764), (0.2, 0.762), (0.05, 0.765)]
    for side in (1, -1):
        rig.add(sweep([v(x, side * 0.128, z) for x, z in welt], 0.004, "trim_black", segments=6, per=3))


def rear_fender(rig):
    axle = rig.rear_axle
    profile = [(-0.17, -0.085), (-0.169, -0.045), (-0.162, -0.014), (-0.142, 0.006), (-0.1, 0.019), (-0.05, 0.025), (0.0, 0.027), (0.05, 0.025), (0.1, 0.019), (0.142, 0.006), (0.162, -0.014), (0.169, -0.045), (0.17, -0.085)]
    grid = []
    for k in range(21):
        a = math.radians(32 + (140 - 32) * k / 20)
        r0 = 0.43 - 0.012 * max(0.0, (math.degrees(a) - 110) / 28)
        row = []
        for y, dr in profile:
            depth = dr
            if math.degrees(a) > 128:
                depth = max(dr, -0.085 + (math.degrees(a) - 128) * 0.004)
            r = r0 + depth
            row.append(axle + v(math.cos(a) * r, y, math.sin(a) * r))
        grid.append(row)
    rig.add(shell(grid, 0.004, "body"))
    bar = rounded_rect(0.022, 0.05, 0.006, 16)
    rig.add(loft_path([v(-0.2, 0.18, 0.634), v(0.0, 0.18, 0.635), v(0.215, 0.18, 0.636)], bar, "chrome", per=1, up=UP), mirror=True)
    rig.add(loft_path([v(0.19, 0.179, 0.637), v(0.29, 0.177, 0.596), v(0.37, 0.175, 0.56)], rounded_rect(0.022, 0.048, 0.006, 16), "chrome", per=1, up=UP), mirror=True)
    rig.add(dome(v(0.362, 0.186, 0.562), 0.018, 0.008, "chrome", segments=12), mirror=True)
    rig.add(loft_path([v(0.355, 0.172, 0.548), v(0.49, 0.168, 0.574)], rounded_rect(0.016, 0.036, 0.006, 16), "chrome", per=1, up=UP), mirror=True)
    for x, z in ((0.395, 0.556), (0.465, 0.569)):
        rig.add(dome(v(x, 0.176, z), 0.0075, 0.005, "chrome", segments=8), mirror=True)
    rig.add(box(v(0.09, 0.1885, 0.634), (0.105, 0.006, 0.019), POCKET), mirror=True)
    rig.add(box(v(0.09, 0.1905, 0.634), (0.097, 0.004, 0.013), "lens_amber"), mirror=True)
    for x in (-0.05, 0.17):
        rig.add(dome(v(x, 0.191, 0.634), 0.008, 0.005, "chrome", segments=8), mirror=True)
    lower = [v(0.02, 0.172, 0.43), v(0.2, 0.17, 0.455), v(0.36, 0.165, 0.475)]
    rig.add(loft_path(lower, rounded_rect(0.016, 0.028, 0.008, 16), "chrome", per=3, up=UP))
    for side in (1, -1):
        base = v(-0.19, side * 0.18, 0.634)
        tip = v(-0.24, side * 0.18, 0.634)
        rig.add(revolve([(0.0, 0.0), (0.018, 0.0), (0.022, 0.012), (0.022, 0.03), (0.021, 0.042), (0.0, 0.042)], "chrome", origin=base, axis=tip - base, segments=14, per=1))
        rig.taillight(lamp_lens(base + (tip - base).normalized() * 0.041, tip - base, 0.019, "lens_tail", depth=0.01, segments=16))
    hanger = [v(-0.26, 0, 0.6), v(-0.31, 0, 0.56), v(-0.33, 0, 0.5)]
    rig.add(sweep(hanger, 0.012, GLOSS, segments=8, per=3))
    plate_centre = v(-0.335, 0, 0.47)
    tilt = Vector((math.sin(math.radians(12)), 0, math.cos(math.radians(12))))
    rig.add(plate(rounded_rect(0.2, 0.1, 0.008, 16), GLOSS, origin=plate_centre + Vector((0.006, 0, 0)), u=LEFT, w=tilt, depth=0.008))
    rig.add(plate(rounded_rect(0.19, 0.092, 0.006, 16), "plate", origin=plate_centre - Vector((0.003, 0, 0)), u=LEFT, w=tilt, depth=0.003))
    rig.taillight(box(v(-0.318, 0, 0.535), (0.012, 0.05, 0.012), "lens_tail"))


def frame(rig):
    d = fork_dir()
    normal = Vector((d.z, 0, -d.x))
    neck_low = leg_point(rig, 0.8) - normal * 0.085
    neck_high = leg_point(rig, 1.0) - normal * 0.085
    rig.add(rod(neck_low - d * 0.02, neck_high, 0.036, GLOSS, segments=14))
    rig.add(sweep([neck_high - d * 0.03, v(1.1, 0, 0.82), v(0.9, 0, 0.735), v(0.72, 0, 0.7)], 0.028, GLOSS, segments=10, per=4))
    for side in (1, -1):
        s = side
        path = [
            neck_low + v(0, s * 0.03, 0.04),
            v(1.215, s * 0.052, 0.6),
            v(1.17, s * 0.066, 0.32),
            v(1.11, s * 0.08, 0.175),
            v(0.95, s * 0.09, 0.15),
            v(0.62, s * 0.095, 0.15),
            v(0.54, s * 0.11, 0.22),
            v(0.545, s * 0.12, 0.42),
            v(0.63, s * 0.12, 0.62),
            v(0.72, s * 0.08, 0.7),
        ]
        rig.add(sweep(path, 0.021, GLOSS, segments=10, per=4))
        rig.add(sweep([v(0.66, s * 0.11, 0.665), v(0.3, s * 0.135, 0.65), v(-0.12, s * 0.15, 0.62)], 0.015, GLOSS, segments=8, per=3))
    cover_shape = [(0.48, 0.64), (0.6, 0.66), (0.675, 0.665), (0.67, 0.55), (0.63, 0.49), (0.585, 0.48)]
    rig.add(extrude_outline(cover_shape, 0.075, 0.142, GLOSS, round=0.012, count=28, smooth=True), mirror=True)
    rig.add(dome(v(0.61, 0.142, 0.6), 0.013, 0.005, "chrome", segments=12), mirror=True)
    tilt = math.atan2(0.045, 0.28)
    lean = Vector((-math.sin(tilt), 0, math.cos(tilt)))
    ahead = Vector((math.cos(tilt), 0, math.sin(tilt)))
    cooler = v(1.19, 0, 0.45)
    rig.add(plate(rounded_rect(0.05, 0.19, 0.01, 12), CASE, origin=cooler - LEFT * 0.05, u=ahead, w=lean, depth=0.1))
    for k in range(9):
        c = cooler + lean * (-0.08 + 0.02 * k)
        rig.add(box(c, (0.056, 0.104, 0.006), CASE, rotation=None))
    for side in (1, -1):
        rig.add(sweep([v(1.17, side * 0.03, 0.36), v(1.13, side * 0.03, 0.3), v(1.09, side * 0.045, 0.26)], 0.007, "rubber", segments=6, per=3))
    rig.add(box(v(1.12, 0, 0.73), (0.12, 0.09, 0.05), GLOSS, bevel=0.012))


def swingarm(rig):
    axle = rig.rear_axle
    pivot = v(0.57, 0, 0.3)
    for side in (1, -1):
        y = side * 0.158
        lower = [axle + v(0.02, y, -0.01), v(0.3, side * 0.152, 0.305), pivot + v(0, side * 0.135, 0)]
        rig.add(loft_path(lower, rounded_rect(0.026, 0.05, 0.01, 12), GLOSS, per=3, up=UP))
        upper = [axle + v(0.04, y, 0.02), v(0.25, side * 0.155, 0.39), v(0.43, side * 0.145, 0.48)]
        rig.add(loft_path(upper, rounded_rect(0.024, 0.034, 0.01, 12), GLOSS, per=3, up=UP))
        rig.add(rod(v(0.43, side * 0.145, 0.48), pivot + v(0, side * 0.135, 0.02), 0.019, GLOSS, segments=10))
        rig.add(revolve([(0.0, 0.0), (0.028, 0.0), (0.028, 0.012), (0.02, 0.02), (0.0, 0.022)], "chrome", origin=axle + v(0, side * 0.168, 0), axis=(0, side, 0), segments=16, per=2))
        rig.add(dome(pivot + v(0, side * 0.145, 0), 0.03, 0.012, "chrome", axis=(0, side, 0)))
    rig.add(rod(pivot + v(0, -0.14, 0), pivot + v(0, 0.14, 0), 0.022, GLOSS, segments=12))
    rig.add(caliper(axle, 0.146, -0.1, angle=212, span=0.075, height=0.045, width=0.05, material="caliper_black"))
    rig.add(caliper(rig.front_axle, 0.15, 0.064, angle=162, span=0.09, height=0.05, width=0.052, material="caliper_black"))
    rig.add(chain(axle + v(0, 0.1, 0), 0.152, v(0.63, 0.1, 0.31), 0.05, 0.1, material=BELT, pitch=0.035, width=0.026, height=0.007, detail="band"))
    rig.add(disc(v(0.63, 0.1, 0.31), LEFT, 0.048, 0.03, PULLEY, segments=20))


def cylinder_axes(sign):
    lean = math.radians(22.5 * sign)
    axis = Vector((math.sin(lean), 0, math.cos(lean)))
    front = Vector((math.cos(lean), 0, -math.sin(lean)))
    return axis, front


def numerals(rig, centre, height, y):
    stroke = height * 0.18
    w = height * 0.5
    gap = height * 0.22
    x = centre.x - (w * 0.5 + gap + w * 0.5 + gap + w) / 2
    z = centre.z

    def bar(cx, cz, sx, sz):
        rig.add(box(v(cx, y, cz), (sx, 0.0016, sz), INK))

    for start in (x, x + w * 0.5 + gap):
        bar(start + w * 0.25, z, stroke, height)
        bar(start + w * 0.1, z + height * 0.38, w * 0.3, stroke * 0.9)
        bar(start + w * 0.25, z - height * 0.5 + stroke * 0.45, w * 0.55, stroke * 0.9)
    four = x + 2 * (w * 0.5 + gap)
    bar(four + w * 0.72, z, stroke, height)
    bar(four + w * 0.15, z + height * 0.2, stroke, height * 0.6)
    bar(four + w * 0.5, z - height * 0.08, w, stroke)


def engine(rig):
    crank = CRANK
    case = [(0.47, 0.42), (0.53, 0.44), (0.7, 0.44), (0.78, 0.39), (0.92, 0.41), (1.06, 0.37), (1.1, 0.3), (1.06, 0.21), (0.93, 0.165), (0.62, 0.17), (0.5, 0.21), (0.46, 0.3)]
    rig.add(extrude_outline(case, -0.095, 0.095, CASE, round=0.02, count=32, smooth=True))
    rig.add(extrude_outline([(0.47, 0.41), (0.53, 0.435), (0.7, 0.435), (0.73, 0.3), (0.6, 0.2), (0.48, 0.27)], -0.12, 0.12, CASE, round=0.02, count=28, smooth=True))
    for sign in (-1, 1):
        axis, front = cylinder_axes(sign)
        base = crank + axis * 0.1
        rig.add(finned(base, axis, 0.15, (0.05, 0.054), (0.075, 0.08), 10, "engine_black", FIN, shape="square", corner=0.3, pitch_ratio=0.34, count=12, front=front))
        head = base + axis * 0.15
        rig.add(finned(head, axis, 0.066, (0.06, 0.064), (0.082, 0.084), 4, "engine_black", FIN, shape="square", corner=0.35, pitch_ratio=0.42, taper=0.97, count=12, front=front))
        rocker = head + axis * 0.066
        shape = rounded_rect(0.2, 0.172, 0.055, 24)
        rings = []
        for t, scale in ((0.0, 0.94), (0.012, 0.98), (0.016, 1.0), (0.038, 1.0), (0.05, 0.9), (0.058, 0.66)):
            rings.append(ring(rocker + axis * t, front, LEFT, [p * scale for p in shape]))
        rig.add(loft(rings, [CASE, CASE, BRIGHT, BRIGHT, BRIGHT], along=1))
        rig.add(rod(rocker + axis * 0.03 + front * 0.03 + v(0, -0.087, 0), rocker + axis * 0.03 + front * 0.03 + v(0, -0.093, 0), 0.016, BRIGHT, segments=12))
        lifter = crank + v(0.012 * sign, -0.072, 0.13)
        port = crank + axis * 0.255 - front * 0.07 * sign + v(0, -0.075, 0)
        for dy in (-0.012, 0.012):
            rig.add(rod(lifter + v(0, dy, 0), port + v(0, dy, 0), 0.0085, "chrome", segments=8))
    tear = []
    for k in range(17):
        a = math.radians(-35 + (250 * k / 16))
        tear.append((0.924 + math.cos(a + math.pi / 2) * 0.071, 0.348 + math.sin(a + math.pi / 2) * 0.071))
    tear = [(0.924, 0.48)] + tear
    rig.add(extrude_outline(tear, -0.128, -0.096, BRIGHT, round=0.012, steps=2, count=40, smooth=True))
    rig.add(disc(v(0.925, -0.129, 0.345), LEFT, 0.036, 0.003, "chrome", segments=24))
    rig.add(disc(v(0.925, -0.1305, 0.345), LEFT, 0.032, 0.001, INK, segments=24, inner=0.029))
    rig.add(box(v(0.925, -0.088, 0.448), (0.075, 0.03, 0.03), BRIGHT, bevel=0.006))
    for x, z in ((0.8, 0.2), (0.88, 0.18), (0.98, 0.185), (1.05, 0.22), (0.79, 0.3), (0.97, 0.42), (0.88, 0.42), (0.6, 0.255), (0.7, 0.255)):
        rig.add(dome(v(x, -0.097, z), 0.007, 0.006, BRIGHT, axis=(0, -1, 0), segments=6))
    for k in range(8):
        a = math.radians(-60 + 300 * k / 7)
        rig.add(dome(v(0.924 + math.cos(a - math.pi / 2) * 0.062, -0.128, 0.348 + math.sin(a - math.pi / 2) * 0.062), 0.0045, 0.004, "chrome", axis=(0, -1, 0), segments=6))
    rig.add(extrude_outline([(0.55, 0.27), (0.73, 0.27), (0.765, 0.33), (0.74, 0.4), (0.58, 0.4), (0.535, 0.335)], -0.13, -0.11, "chrome", round=0.008, count=28, smooth=True))
    filt = v(1.05, -0.06, 0.25)
    out = Vector((0.92, 0, -0.39)).normalized()
    rig.add(revolve([(0.0, 0.0), (0.038, 0.0), (0.04, 0.01), (0.04, 0.085), (0.034, 0.095), (0.0, 0.096)], "chrome", origin=filt, axis=out, segments=20, per=1))
    ac = v(0.93, -0.06, 0.59)
    oval = ellipse(0.12, 0.076, n=2.25, count=32)
    rings = [ring(ac + v(0, -dy, 0), FORWARD, UP, [p * s for p in oval]) for dy, s in ((0.0, 0.9), (0.022, 0.97), (0.058, 0.97), (0.062, 1.03), (0.072, 1.035), (0.076, 0.99), (0.09, 0.95), (0.096, 0.86), (0.098, 0.7))]
    rig.add(loft(rings, [CASE, CASE, FIN, BRIGHT, BRIGHT, "chrome", "chrome", "chrome"], along=1))
    for k in range(22):
        t = 2 * math.pi * k / 22
        p = oval[0]
        rx, rz = 0.12 * 0.985, 0.076 * 0.985
        c = math.cos(t)
        s = math.sin(t)
        rr = (abs(c) ** 2.25 / rx**2.25 + abs(s) ** 2.25 / rz**2.25) ** (-1 / 2.25)
        point = ac + v(c * rr, -0.04, s * rr)
        rig.add(box(point, (0.006, 0.036, 0.006), BRIGHT))
    face = ac + v(0, -0.098, 0)
    rig.add(plate(rounded_rect(0.13, 0.042, 0.014, 20), BRIGHT, origin=face + v(0, -0.004, 0), u=FORWARD, w=UP, depth=0.007, round=0.002))
    numerals(rig, face + v(0, 0, 0), 0.026, face.y - 0.0045)
    primary = [(0.47, 0.3), (0.5, 0.39), (0.62, 0.42), (0.8, 0.39), (0.96, 0.4), (1.03, 0.33), (1.0, 0.25), (0.86, 0.22), (0.62, 0.17), (0.5, 0.2)]
    rig.add(extrude_outline(primary, 0.095, 0.165, "chrome", round=0.03, steps=2, count=40, smooth=True))
    rig.add(dome(v(0.62, 0.165, 0.29), 0.1, 0.025, "chrome", segments=28))
    rig.add(dome(v(0.95, 0.165, 0.32), 0.06, 0.018, "chrome", segments=20))
    rig.add(extrude_outline([(0.74, 0.345), (0.86, 0.35), (0.87, 0.385), (0.75, 0.38)], 0.16, 0.172, "chrome", round=0.004, count=16, smooth=True))
    rig.add(dome(v(1.1, 0.11, 0.6), 0.04, 0.03, "chrome", axis=(0.2, 1, 0)))
    return crank


def exhaust(rig):
    front_header = [v(1.1, -0.03, 0.54), v(1.155, -0.08, 0.5), v(1.18, -0.12, 0.42), v(1.15, -0.15, 0.3), v(1.05, -0.165, 0.25), v(0.9, -0.17, 0.245), v(0.78, -0.175, 0.245)]
    rig.add(sweep(front_header, 0.026, "chrome", segments=12, per=4))
    rig.add(sweep([v(1.172, -0.1, 0.47), v(1.183, -0.122, 0.42), v(1.16, -0.148, 0.32)], 0.031, "chrome", segments=12, per=3))
    rear_header = [v(0.775, -0.07, 0.55), v(0.8, -0.14, 0.5), v(0.812, -0.19, 0.425), v(0.785, -0.205, 0.372), v(0.7, -0.21, 0.364), v(0.6, -0.21, 0.37)]
    rig.add(sweep(rear_header, 0.026, "chrome", segments=12, per=4))
    rig.add(sweep([v(0.812, -0.188, 0.44), v(0.79, -0.204, 0.378), v(0.7, -0.21, 0.365), v(0.63, -0.21, 0.368)], 0.031, "chrome", segments=12, per=3))
    upper_start = v(0.6, -0.21, 0.37)
    upper_end = v(-0.15, -0.215, 0.36)
    radii = [(0.0, 0.03), (0.18, 0.032), (0.26, 0.045), (0.965, 0.045), (0.985, 0.043), (0.995, 0.038), (1.0, 0.032)]
    rig.add(muffler(upper_start, upper_end, radii, "chrome", end_cap="chrome", segments=18))
    lower_start = v(0.8, -0.175, 0.245)
    lower_end = v(-0.01, -0.18, 0.245)
    rig.add(muffler(lower_start, lower_end, [(0.0, 0.03), (0.33, 0.032), (0.4, 0.043), (0.965, 0.043), (0.985, 0.041), (0.995, 0.036), (1.0, 0.031)], "chrome", end_cap="chrome", segments=18))
    for start, end in ((upper_start, upper_end), (lower_start, lower_end)):
        axis = (end - start).normalized()
        rig.add(disc(end + axis * 0.0005, axis, 0.0225, 0.002, INK, segments=16))
        rig.add(disc(end + axis * 0.001, axis, 0.026, 0.002, BRIGHT, segments=16, inner=0.0225))
    rig.add(box(v(0.48, -0.248, 0.372), (0.09, 0.004, 0.007), "gauge"))
    rig.add(box(v(0.52, -0.216, 0.247), (0.09, 0.004, 0.007), "gauge"))
    rig.add(rod(v(0.36, -0.12, 0.33), v(0.36, -0.21, 0.33), 0.012, GLOSS, segments=8))
    rig.add(rod(v(0.36, -0.21, 0.33), v(0.36, -0.2, 0.25), 0.01, GLOSS, segments=8))


def oval_mirror(rig, base, head, side):
    elbow = base + v(-0.005, side * 0.03, 0.07)
    rig.add(sweep([base, elbow, head + v(0.012, -side * 0.015, -0.035)], 0.0055, "chrome", segments=8, per=3))
    pts = []
    for k in range(24):
        a = 2 * math.pi * k / 24
        c = math.cos(a)
        s = math.sin(a)
        pts.append((c * 0.065, s * 0.04 * (1 + 0.22 * c)))
    rig.add(plate([(x * side, z) for x, z in pts], "chrome", origin=head + v(0.006, 0, 0), u=LEFT, w=UP, depth=0.014, round=0.005, steps=1))
    rig.add(plate([(x * side * 0.92, z * 0.9) for x, z in pts], "mirror", origin=head + v(-0.009, 0, 0), u=LEFT, w=UP, depth=0.002))


def controls(rig):
    risers = []
    for side in (1, -1):
        low = v(1.16, side * 0.05, 0.955)
        high = v(1.145, side * 0.05, 1.02)
        rig.add(rod(low, high, 0.017, "chrome", segments=12))
        risers.append(high)
    centre = v(1.145, 0, 1.024)
    rig.add(box(centre + v(0, 0, 0.004), (0.045, 0.135, 0.03), "chrome", bevel=0.008))
    left = [GRIP_INNER, v(1.045, 0.27, 1.1), v(1.105, 0.205, 1.104), v(1.135, 0.12, 1.06), v(1.143, 0.06, 1.027), centre]
    right = [v(p.x, -p.y, p.z) for p in reversed(left)]
    rig.add(sweep(left + right[1:], 0.0155, "chrome", segments=10, per=3))
    outward = (GRIP_OUTER - GRIP_INNER).normalized()
    for side in (1, -1):
        inner = v(GRIP_INNER.x, side * GRIP_INNER.y, GRIP_INNER.z)
        outer = v(GRIP_OUTER.x, side * GRIP_OUTER.y, GRIP_OUTER.z)
        out = v(outward.x, side * outward.y, outward.z)
        rig.add(grip(inner + out * 0.04, outer, radius=0.018, end="chrome"))
        rig.add(plate(rounded_rect(0.05, 0.05, 0.016, 16), "trim_black", origin=inner + out * 0.004, u=FORWARD, w=UP, depth=0.036 * side, round=0.008))
        housing = inner + out * 0.022
        rig.add(box(housing + v(0.006, 0, -0.022), (0.03, 0.03, 0.012), "trim_black", bevel=0.004))
        perch = inner - out * 0.03
        rig.add(box(perch + v(0.022, 0, 0.004), (0.052, 0.03, 0.03), "chrome", bevel=0.007))
        if side < 0:
            rig.add(box(perch + v(0.012, 0, 0.03), (0.05, 0.034, 0.022), "chrome", bevel=0.007))
            rig.add(box(perch + v(0.012, -0.0175, 0.03), (0.034, 0.002, 0.012), "gauge"))
        else:
            rig.add(revolve([(0.0, 0.0), (0.018, 0.0), (0.018, 0.028), (0.0, 0.028)], "chrome", origin=perch + v(0.02, 0, 0.012), axis=(0, 0, 1), segments=12))
        pivot = perch + v(0.045, 0, 0.0)
        rig.add(lever(pivot, pivot + out * 0.17 + v(-0.005, 0, -0.012), material="chrome", width=0.015))
        oval_mirror(rig, perch + v(0.01, 0, 0.02), v(1.06, side * 0.385, 1.235), side)
        base = v(1.12, side * 0.18, 1.085)
        tip = v(1.175, side * 0.215, 1.065)
        rig.add(sweep([base, base.lerp(tip, 0.5)], 0.008, "chrome", segments=8, per=1))
        rig.add(revolve([(0.0, -0.035), (0.02, -0.028), (0.025, -0.01), (0.025, 0.0), (0.0, 0.0)], "chrome", origin=tip, axis=tip - base, segments=16, per=2))
        rig.add(lamp_lens(tip, tip - base, 0.024, "lens_amber", depth=0.012, segments=16))
    for side in (1, -1):
        cable_path = [v(1.03, side * 0.27, 1.09), v(1.1, side * 0.15, 1.04), v(1.2, side * 0.1, 0.92), v(1.24, side * 0.08, 0.8)]
        rig.add(sweep(cable_path, 0.0045, "rubber", segments=6, per=4))


def floorboards(rig):
    for side in (1, -1):
        c = v(BOARD.x, side * BOARD.y, BOARD.z)
        rig.add(box(c + v(0, 0, -0.012), (0.3, 0.125, 0.018), "rubber", bevel=0.006))
        rig.add(box(c + v(0, 0, -0.026), (0.31, 0.135, 0.012), "chrome", bevel=0.004))
        for k in range(6):
            rig.add(box(c + v(-0.125 + k * 0.05, 0, -0.001), (0.012, 0.11, 0.006), "trim_black"))
        rig.add(rod(c + v(0.02, -side * 0.06, -0.03), v(1.08, side * 0.08, 0.18), 0.014, GLOSS, segments=8))
    rig.add(sweep([v(1.04, -0.15, 0.255), v(1.12, -0.2, 0.295), v(1.21, -0.235, 0.33)], 0.012, "chrome", segments=10, per=3))
    rig.add(box(v(1.235, -0.245, 0.334), (0.06, 0.075, 0.02), "rubber", bevel=0.005))
    rig.add(box(v(1.235, -0.245, 0.322), (0.066, 0.08, 0.008), "chrome", bevel=0.003))
    rig.add(sweep([v(1.0, 0.16, 0.31), v(1.12, 0.2, 0.34), v(1.25, 0.23, 0.36)], 0.008, "chrome", segments=8, per=3))
    rig.add(rod(v(1.25, 0.2, 0.36), v(1.25, 0.3, 0.36), 0.012, "rubber", segments=8))
    rig.add(sweep([v(1.0, 0.16, 0.31), v(0.9, 0.2, 0.35), v(0.86, 0.22, 0.37)], 0.008, "chrome", segments=8, per=3))
    rig.add(rod(v(0.86, 0.2, 0.37), v(0.86, 0.29, 0.37), 0.012, "rubber", segments=8))


def build():
    rig = Rig(WHEELBASE, front=front_wheel(), rear=rear_wheel())
    front_end(rig)
    frame(rig)
    swingarm(rig)
    engine(rig)
    exhaust(rig)
    tank(rig)
    seat(rig)
    rear_fender(rig)
    controls(rig)
    floorboards(rig)
    grips = []
    for side in (1, -1):
        mid = GRIP_INNER.lerp(GRIP_OUTER, 0.5)
        grips.append(v(mid.x, side * mid.y, mid.z))
    pegs = [v(BOARD.x - 0.02, side * BOARD.y, BOARD.z) for side in (1, -1)]
    outward = (GRIP_OUTER - GRIP_INNER).normalized()
    axes = {-1: (outward.x, -outward.y, outward.z), 1: (outward.x, outward.y, outward.z)}
    rig.rider(SEAT, grips, pegs, outfit="cruiser", helmet="open", grip_axes=axes)
    return rig
