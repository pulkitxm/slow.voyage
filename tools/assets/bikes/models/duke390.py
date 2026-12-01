import math

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

import rider as rider_module
from bikekit import (
    LEFT,
    UP,
    Rig,
    cable,
    caliper,
    chain,
    cover,
    disc,
    extrude_outline,
    finned,
    fork_leg,
    grip,
    indicator,
    lever,
    loft,
    loft_path,
    loft_x,
    mirrored,
    plate,
    register_material,
    resample,
    ring,
    rod,
    rounded_rect,
    shell,
    shock,
    sweep,
    triple_clamp,
    v,
)
from carkit import box, closed, slot

PAINT = "#f26b0f"

FRAME = register_material("duke390_frame", "#ef5b0c", roughness=0.32, metallic=0.25)
WHEEL = register_material("duke390_wheel", "#f45a0a", roughness=0.3, metallic=0.2)
GLOSS = register_material("duke390_gloss_black", "#0d0e0f", roughness=0.22, metallic=0.1)
SATIN = register_material("duke390_satin_black", "#1a1b1d", roughness=0.55, metallic=0.25)
CAST = register_material("duke390_cast", "#1c1d1f", roughness=0.5, metallic=0.35)
GRAPHIC = register_material("duke390_graphic", "#5a1608", roughness=0.35, metallic=0.05)
OUTLINE = register_material("duke390_outline", "#2a0a05", roughness=0.4, metallic=0.05)
RED = register_material("duke390_red", "#9e1218", roughness=0.35, metallic=0.1)
PANEL_RED = register_material("duke390_panel_red", "#6e1015", roughness=0.4, metallic=0.1)
HEADER = register_material("duke390_header", "#aaa79f", roughness=0.33, metallic=0.9)
MUFFLER = register_material("duke390_muffler", "#18191a", roughness=0.6, metallic=0.3)
SPRING = register_material("duke390_spring", "#ecebe6", roughness=0.35, metallic=0.1)
ENGINE = register_material("duke390_engine", "#1f2023", roughness=0.45, metallic=0.45)
CYLINDER = register_material("duke390_cylinder", "#3a3d41", roughness=0.45, metallic=0.6)
FIN_TIP = register_material("duke390_fin_tip", "#9a9fa4", roughness=0.3, metallic=0.85)
GOLD = register_material("duke390_gold", "#c9922e", roughness=0.35, metallic=0.7)
FORK = register_material("duke390_fork", "#2b2c2e", roughness=0.35, metallic=0.6)
SEAT = register_material("duke390_seat", "#242426", roughness=0.92, metallic=0.0)
PILLION = register_material("duke390_pillion", "#1c1d1f", roughness=0.85, metallic=0.0)
WHITE = register_material("duke390_white", "#eeeeea", roughness=0.4, metallic=0.0)
RESERVOIR = register_material("duke390_reservoir", "#c9b37a", roughness=0.3, metallic=0.0)
HELMET = register_material("duke390_helmet", "#f0600e", roughness=0.25, metallic=0.05)
LENS = register_material("duke390_lens", "#a3abb0", roughness=0.08, metallic=0.85)
PROJECTOR = register_material("duke390_projector", "#1b2026", roughness=0.05, metallic=0.5)
JACKET_PANEL = register_material("duke390_jacket_panel", "#d9520c", roughness=0.6, metallic=0.0)

WHEELBASE = 1.357
RAKE = 24.7
OFFSET = 0.032
PIVOT = v(0.585, 0, 0.375)

GLYPHS = {
    "D": [(0, 0, 0.95, 5), (0, 0, 2.1, 0.95), (0, 4.05, 2.1, 5), (2.05, 0.75, 3, 4.25), [(2.1, 0), (3, 0.75), (2.05, 0.95), (2.1, 0.95)], [(2.05, 4.05), (3, 4.25), (2.1, 5), (2.1, 4.05)]],
    "U": [(0, 0, 0.95, 5), (2.05, 0, 3, 5), (0.95, 0, 2.05, 0.95)],
    "K": [(0, 0, 0.95, 5), [(0.95, 2.0), (1.95, 2.0), (3.0, 5.0), (2.0, 5.0)], [(2.0, 0.0), (3.0, 0.0), (1.95, 3.0), (0.95, 3.0)]],
    "E": [(0, 0, 0.95, 5), (0.95, 0, 3, 0.95), (0.95, 2.05, 2.5, 2.95), (0.95, 4.05, 3, 5)],
    "T": [(0, 4.05, 3, 5), (1.05, 0, 1.95, 4.05)],
    "M": [(0, 0, 0.8, 5), (2.2, 0, 3, 5), [(0.8, 3.6), (1.5, 1.9), (1.5, 3.2), (0.8, 5.0)], [(1.5, 1.9), (2.2, 3.6), (2.2, 5.0), (1.5, 3.2)]],
    "3": [(0, 0, 3, 0.95), (0.6, 2.05, 2.1, 2.95), (0, 4.05, 3, 5), (2.1, 0, 3, 5)],
    "9": [(0, 4.05, 3, 5), (0, 2.05, 0.9, 4.05), (0.9, 2.05, 2.1, 2.95), (2.1, 0, 3, 5), (0, 0, 2.1, 0.95)],
    "0": [(0, 0, 0.9, 5), (2.1, 0, 3, 5), (0.9, 0, 2.1, 0.95), (0.9, 4.05, 2.1, 5)],
}


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ccw(points):
    area = sum(points[i - 1][0] * points[i][1] - points[i][0] * points[i - 1][1] for i in range(len(points)))
    return list(points) if area > 0 else list(reversed(points))


def symmetric(half):
    right = [(-u, w) for u, w in reversed(half)]
    return [(u, w) for u, w in half] + right[1:-1]


def holed_slab(loops, y0, y1, material):
    bm = bmesh.new()
    index = slot(material)
    flat = [[Vector((x, 0.0, z)) for x, z in loop] for loop in loops]
    triangles = tessellate_polygon(flat)
    points = [p for loop in flat for p in loop]
    near = [bm.verts.new((p.x, y0, p.z)) for p in points]
    far = [bm.verts.new((p.x, y1, p.z)) for p in points]
    for a, b, c in triangles:
        for layer, order in ((near, (a, b, c)), (far, (a, c, b))):
            try:
                bm.faces.new([layer[i] for i in order]).material_index = index
            except ValueError:
                pass
    start = 0
    for loop in flat:
        n = len(loop)
        for k in range(n):
            i = start + k
            j = start + (k + 1) % n
            try:
                bm.faces.new([near[i], near[j], far[j], far[i]]).material_index = index
            except ValueError:
                pass
        start += n
    bm = closed(bm)
    for face in bm.faces:
        face.smooth = False
    return bm


def polygon_ring(origin, corners, per):
    points = []
    n = len(corners)
    for k in range(n):
        a = corners[k]
        b = corners[(k + 1) % n]
        for s in range(per):
            t = s / per
            points.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return [origin + v(0, y, z) for y, z in points]


def side_panel(lower, upper, width, material, rows=16, cols=7, thickness=0.006):
    lo = resample([Vector(p) for p in lower], rows, loop=False)
    hi = resample([Vector(p) for p in upper], rows, loop=False)
    grid = []
    for i in reversed(range(rows)):
        row = []
        for j in range(cols):
            t = j / (cols - 1)
            p = lo[i].lerp(hi[i], t)
            row.append(v(p.x, width(p.x, p.y, t), p.y))
        grid.append(row)
    return shell(grid, thickness, material)


def trees(bm):
    left = BVHTree.FromBMesh(bm)
    right_bm = mirrored(bm)
    right_bm.normal_update()
    right = BVHTree.FromBMesh(right_bm)
    right_bm.free()
    return {1: left, -1: right}


def raycast(tree, x, z, side):
    hit = tree.ray_cast(Vector((x, side * 0.8, z)), Vector((0, -side, 0)))
    if hit[0] is None:
        return None, None
    normal = hit[1] if hit[1].y * side > 0 else -hit[1]
    return hit[0], normal


def decal(tree, corners, material, side, lift=0.0018, steps=2):
    bm = bmesh.new()
    index = slot(material)
    (x0, z0), (x1, z1), (x2, z2), (x3, z3) = corners
    grid = []
    for i in range(steps + 1):
        s = i / steps
        bottom = (x0 + (x1 - x0) * s, z0 + (z1 - z0) * s)
        top = (x3 + (x2 - x3) * s, z3 + (z2 - z3) * s)
        row = []
        for j in range(steps + 1):
            t = j / steps
            point, normal = raycast(tree, bottom[0] + (top[0] - bottom[0]) * t, bottom[1] + (top[1] - bottom[1]) * t, side)
            if point is None:
                bm.free()
                return None
            row.append(bm.verts.new(point + normal * lift))
        grid.append(row)
    for i in range(steps):
        for j in range(steps):
            quad = [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]]
            face = bm.faces.new(quad)
            face.material_index = index
    bm.normal_update()
    for face in bm.faces:
        if face.normal.y * side < 0:
            face.normal_flip()
    return bm


def lettering(rig, tree, text, start, angle, width, height, material, side, gap=0.9, slant=0.32, border=None, steps=2):
    a = math.radians(angle)
    along = (math.cos(a), math.sin(a))
    up = (-math.sin(a), math.cos(a))
    ux = width / 3
    uz = height / 5
    flip = 1 if side < 0 else -1
    cursor = 0.0
    layers = [(material, 0.0, 0.0022)]
    if border:
        layers.insert(0, (border, 0.28, 0.0014))
    for char in text:
        for item in GLYPHS[char]:
            if isinstance(item, tuple):
                x0, y0, x1, y1 = item
                points = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            else:
                points = item
            cx = sum(p[0] for p in points) / 4
            cy = sum(p[1] for p in points) / 4
            for mat, grow, lift in layers:
                corners = []
                for gx, gy in points:
                    dx = gx - cx
                    dy = gy - cy
                    gx2 = gx + (grow if dx > 0 else -grow) * (1 if abs(dx) > 1e-6 else 0)
                    gy2 = gy + (grow if dy > 0 else -grow) * (1 if abs(dy) > 1e-6 else 0)
                    sx = cursor + (gx2 + slant * gy2) * ux
                    sz = gy2 * uz
                    h = start[0] + sx * along[0] + sz * up[0]
                    z = start[1] + sx * along[1] + sz * up[1]
                    corners.append((h * flip, z))
                part = decal(tree, corners, mat, side, lift=lift, steps=steps)
                if part is not None:
                    rig.add(part)
        cursor += (3 + gap) * ux


def sprocket_part(centre, teeth, radius, y, thickness, material):
    pitch = 2 * math.pi / teeth
    root = radius - 0.009
    outer = []
    for k in range(teeth):
        t = pitch * k
        for angle, r in ((t - pitch * 0.3, root), (t - pitch * 0.12, radius), (t + pitch * 0.12, radius), (t + pitch * 0.3, root)):
            outer.append((centre.x + math.cos(angle) * r, centre.z + math.sin(angle) * r))
    loops = [outer]
    for k in range(6):
        base = 2 * math.pi * k / 6 + 0.3
        hole = []
        for s in range(6):
            angle = base - 0.36 + 0.72 * s / 5
            hole.append((centre.x + math.cos(angle) * 0.074, centre.z + math.sin(angle) * 0.074))
        for s in range(3):
            angle = base + 0.22 - 0.44 * s / 2
            hole.append((centre.x + math.cos(angle) * 0.04, centre.z + math.sin(angle) * 0.04))
        loops.append(hole)
    loops.append([(centre.x + math.cos(2 * math.pi * s / 10) * 0.022, centre.z + math.sin(2 * math.pi * s / 10) * 0.022) for s in range(10)])
    bm = holed_slab(loops, y - thickness / 2, y + thickness / 2, material)
    return bm


def wheels():
    front = dict(
        rim=17,
        width=0.11,
        aspect=0.7,
        kind="cast",
        rim_width=0.076,
        rim_metal=WHEEL,
        spokes=5,
        shape="y",
        split=0.2,
        fork=0.52,
        curve=0.26,
        root=0.036,
        tip=0.017,
        thickness=0.016,
        hub_radius=0.046,
        hub_width=0.05,
        crown=0.62,
        rotors=[{"side": -1, "radius": 0.16, "inner": 0.124, "offset": 0.066, "holes": 36, "carrier": None}],
    )
    rear = dict(
        rim=17,
        width=0.15,
        aspect=0.6,
        kind="cast",
        rim_width=0.102,
        rim_metal=WHEEL,
        spokes=5,
        shape="y",
        split=0.19,
        fork=0.52,
        curve=0.26,
        root=0.04,
        tip=0.019,
        thickness=0.018,
        hub_radius=0.055,
        hub_width=0.065,
        crown=0.5,
        rotors=[{"side": -1, "radius": 0.115, "inner": 0.08, "offset": 0.074, "holes": 12, "carrier": None}],
    )
    return front, rear


def front_end(rig, steer):
    for side in (-1, 1):
        y = side * 0.098
        top = steer.leg(1.0) + v(0, y, 0)
        axle = rig.front_axle + v(0, y, 0)
        rig.add(fork_leg(top, axle, stanchion=0.021, slider=0.029, slider_len=0.33, usd=True, upper=FORK, lower="polished", cap=SATIN, segments=16, lug=0.03))
        d = (top - axle).normalized()
        rig.add(rod(axle + d * 0.33, axle + d * 0.36, 0.0305, RED, segments=16))
        rig.add(rod(top - d * 0.004, top + d * 0.01, 0.011, GOLD, segments=8))
    for z, thick in ((0.985, 0.028), (0.8, 0.036)):
        centre = steer.leg(z).lerp(steer.at_height(z), 0.5)
        rig.add(triple_clamp(centre, steer.direction, 0.098, CAST, thickness=thick, radius=0.036))
    rig.add(rod(steer.at_height(0.78), steer.at_height(0.975), 0.03, SATIN, segments=12))
    rig.add(caliper(rig.front_axle, 0.16, -0.066, angle=145, span=0.1, height=0.055, width=0.05, material="caliper_black"))
    rows = []
    r0 = rig.front_radius + 0.02
    for k in range(12):
        deg = 54 + 58 * k / 11
        a = math.radians(deg)
        skirt = 0.05 - 0.018 * smooth((deg - 88) / 24)
        lip = 0.006 * smooth((60 - deg) / 6)
        cross = [(-0.064, r0 - skirt), (-0.066, r0 - 0.004), (-0.05, r0 + 0.01), (0.0, r0 + 0.016 - lip), (0.05, r0 + 0.01), (0.066, r0 - 0.004), (0.064, r0 - skirt)]
        rows.append([rig.front_axle + v(math.cos(a) * rr, y, math.sin(a) * rr) for y, rr in cross])
    rig.add(shell(rows, 0.0045, GLOSS))
    for side in (-1, 1):
        pts = [(1.325, 0.5), (1.37, 0.5), (1.39, 0.585), (1.33, 0.6)]
        rig.add(extrude_outline(pts, side * 0.068 - 0.003, side * 0.068 + 0.003, GLOSS, round=0.002))
    rig.add(cable([rig.front_axle + v(-0.11, -0.085, 0.07), v(1.2, -0.11, 0.62), v(1.1, -0.12, 0.86), v(1.0, -0.17, 1.04)], 0.004, "rubber", per=4))


def headlamp(rig):
    tilt = math.radians(27)
    normal = v(math.cos(tilt), 0, math.sin(tilt))
    up = v(-math.sin(tilt), 0, math.cos(tilt))
    centre = v(1.27, 0, 0.835)
    house = symmetric([(0, -0.118), (0.028, -0.104), (0.076, -0.02), (0.1, 0.05), (0.104, 0.088), (0.086, 0.104), (0.03, 0.098), (0, 0.094)])
    rig.add(plate(house, GLOSS, origin=centre, u=LEFT, w=up, depth=0.12, round=0.006, steps=1))
    back = symmetric([(0, -0.09), (0.06, -0.04), (0.085, 0.05), (0.07, 0.09), (0, 0.085)])
    rig.add(plate(back, SATIN, origin=centre - normal * 0.115, u=LEFT, w=up, depth=0.06))
    lens = symmetric([(0, -0.104), (0.016, -0.096), (0.05, -0.016), (0.063, 0.05), (0.058, 0.074), (0.03, 0.07), (0, 0.064)])
    rig.headlight(plate(lens, LENS, origin=centre + normal * 0.008, u=LEFT, w=up, depth=0.01, round=0.003, steps=1))
    for side in (-1, 1):
        spot = centre + normal * 0.0085 + LEFT * (side * 0.029) + up * 0.018
        rig.add(disc(spot, normal, 0.024, 0.003, "chrome", segments=16))
        rig.headlight(disc(spot + normal * 0.0012, normal, 0.019, 0.003, PROJECTOR, segments=16))
        upper = ccw([(side * 0.066, 0.046), (side * 0.078, 0.042), (side * 0.099, 0.084), (side * 0.087, 0.092)])
        rig.headlight(plate(upper, "lens_head", origin=centre + normal * 0.003, u=LEFT, w=up, depth=0.006))
        lower = ccw([(side * 0.068, 0.026), (side * 0.08, 0.02), (side * 0.034, -0.094), (side * 0.024, -0.088)])
        rig.headlight(plate(lower, "lens_head", origin=centre + normal * 0.003, u=LEFT, w=up, depth=0.006))
        rig.add(indicator(v(1.165, side * 0.1, 0.935), v(1.18, side * 0.175, 0.94), radius=0.011, material="lens_smoke", stalk=GLOSS))
        wing = [(1.12, 0.95), (1.235, 0.94), (1.31, 0.79), (1.33, 0.73), (1.27, 0.71), (1.15, 0.77)]
        rig.add(extrude_outline(wing, side * 0.103 - 0.004, side * 0.103 + 0.004, GLOSS, round=0.002))
    rig.add(plate(ccw([(-0.004, -0.098), (0.004, -0.098), (0.004, 0.062), (-0.004, 0.062)]), SATIN, origin=centre + normal * 0.0105, u=LEFT, w=up, depth=0.004))


def cockpit(rig, steer):
    clamp_point = steer.at_height(1.0) + v(-0.01, 0, 0.03)
    grips = [v(0.945, side * 0.355, 1.04) for side in (-1, 1)]
    bar = [grips[0] + v(0, 0.07, 0), v(0.975, -0.2, 1.035), clamp_point, v(0.975, 0.2, 1.035), grips[1] - v(0, 0.07, 0)]
    rig.add(sweep(bar, 0.0115, SATIN, segments=10, per=4))
    for side in (-1, 1):
        rig.add(box(clamp_point + v(0, side * 0.04, -0.015), (0.04, 0.03, 0.04), CAST))
    for g in grips:
        side = 1 if g.y > 0 else -1
        out = v(0, side, 0)
        rig.add(grip(g - out * 0.065, g + out * 0.065, radius=0.017, material="rubber", end=SATIN))
        rig.add(box(g - out * 0.1 + v(0.004, 0, 0.004), (0.055, 0.045, 0.05), GLOSS, bevel=0.006))
        rig.add(box(g - out * 0.1 + v(-0.022, 0, 0.012), (0.012, 0.03, 0.022), SATIN))
        rig.add(lever(g - out * 0.08 + v(0.03, 0, 0), g + out * 0.06 + v(0.06, 0, -0.01), material=SATIN, width=0.012))
        base = g - out * 0.11 + v(0.02, 0, 0.02)
        head = v(0.93, side * 0.32, 1.215)
        rig.add(sweep([base, base + v(0.0, side * 0.01, 0.07), head - v(0, side * 0.01, 0.03), head], 0.0055, GLOSS, segments=6, per=3))
        glass = [(-0.062, -0.022), (0.05, -0.036), (0.066, 0.028), (-0.048, 0.04)]
        if side < 0:
            glass = [(-u, w) for u, w in glass]
        rig.add(plate(glass, GLOSS, origin=head + v(0.01, 0, 0), u=LEFT, w=UP, depth=0.022, round=0.006, steps=1))
        rig.add(plate([(u * 0.88, w * 0.82) for u, w in glass], "mirror", origin=head + v(-0.0125, 0, 0), u=LEFT, w=UP, depth=0.002))
    reservoir = v(0.99, -0.2, 1.085)
    rig.add(box(reservoir, (0.04, 0.045, 0.03), SATIN, bevel=0.004))
    rig.add(box(reservoir + v(0.006, 0, 0.018), (0.034, 0.04, 0.006), GLOSS))
    rig.add(rod(reservoir + v(0, 0.0, -0.015), v(0.985, -0.21, 1.05), 0.008, SATIN, segments=6))
    tft_normal = v(-0.55, 0, 0.83).normalized()
    tft_up = v(0.83, 0, 0.55).normalized()
    centre = v(1.1, 0, 1.035)
    rig.add(plate(rounded_rect(0.14, 0.085, 0.012, 16), GLOSS, origin=centre, u=LEFT, w=tft_up, depth=0.03, round=0.008, steps=1))
    rig.add(plate(rounded_rect(0.125, 0.07, 0.008, 16), "gauge", origin=centre + tft_normal * 0.002, u=LEFT, w=tft_up, depth=0.002))
    rig.add(rod(centre - tft_normal * 0.01, steer.at_height(0.99), 0.01, SATIN, segments=6))
    return grips


def frame(rig, steer):
    tube = 0.0125
    for s in (-1, 1):
        top_head = steer.at_height(0.9) + v(0, s * 0.04, 0)
        low_head = steer.at_height(0.795) + v(0, s * 0.045, 0)
        upper = [top_head, v(0.995, s * 0.085, 0.76), v(0.94, s * 0.106, 0.69), v(0.8, s * 0.115, 0.668), v(0.625, s * 0.118, 0.664)]
        lower = [low_head, v(0.985, s * 0.098, 0.67), v(0.88, s * 0.112, 0.608), v(0.61, s * 0.118, 0.512)]
        leg = [v(0.628, s * 0.118, 0.676), v(0.613, s * 0.118, 0.52), v(0.597, s * 0.118, 0.42), v(0.59, s * 0.117, 0.29)]
        rig.add(sweep(upper, tube, FRAME, segments=10, per=4))
        rig.add(sweep(lower, tube, FRAME, segments=10, per=4))
        rig.add(sweep(leg, 0.014, FRAME, segments=10, per=3))
        rig.add(rod(v(0.675, s * 0.117, 0.665), v(0.695, s * 0.117, 0.54), 0.011, FRAME, segments=8))
        rig.add(rod(v(0.885, s * 0.112, 0.67), v(0.8, s * 0.114, 0.58), 0.011, FRAME, segments=8))
        boss = [(0.55, 0.345), (0.6, 0.325), (0.632, 0.37), (0.625, 0.43), (0.585, 0.445), (0.555, 0.41)]
        rig.add(extrude_outline(boss, s * 0.118 - 0.012, s * 0.118 + 0.012, FRAME, round=0.006))
        rig.add(disc(v(PIVOT.x, s * 0.132, PIVOT.z), LEFT, 0.016, 0.008, SATIN, segments=10))
        hanger = [(0.915, 0.36), (0.94, 0.32), (0.97, 0.34), (0.975, 0.66), (0.935, 0.665)]
        rig.add(extrude_outline(hanger, s * 0.1 - 0.005, s * 0.1 + 0.005, SATIN, round=0.003))
    rig.add(rod(v(0.625, -0.118, 0.664), v(0.625, 0.118, 0.664), 0.011, FRAME, segments=8))
    rig.add(rod(v(0.61, -0.118, 0.512), v(0.61, 0.118, 0.512), 0.011, FRAME, segments=8))
    rig.add(rod(v(PIVOT.x, -0.135, PIVOT.z), v(PIVOT.x, 0.135, PIVOT.z), 0.009, "steel", segments=8))
    for s in (-1, 1):
        rig.add(sweep([v(0.62, s * 0.105, 0.668), v(0.4, s * 0.09, 0.75), v(0.1, s * 0.072, 0.85), v(-0.06, s * 0.06, 0.87)], 0.011, SATIN, segments=8, per=3))
        rig.add(sweep([v(0.605, s * 0.115, 0.53), v(0.47, s * 0.105, 0.6), v(0.33, s * 0.095, 0.68)], 0.012, SATIN, segments=8, per=3))


def swingarm(rig):
    outer = [(0.615, 0.345), (0.625, 0.4), (0.6, 0.432), (0.5, 0.452), (0.37, 0.49), (0.32, 0.497), (0.27, 0.478), (0.12, 0.406), (0.03, 0.364), (-0.03, 0.35), (-0.05, 0.322), (-0.035, 0.29), (0.03, 0.278), (0.2, 0.288), (0.4, 0.31), (0.55, 0.325), (0.6, 0.33)]
    rear_hole = [(0.095, 0.344), (0.285, 0.36), (0.29, 0.44), (0.25, 0.443)]
    front_hole = [(0.34, 0.362), (0.515, 0.378), (0.49, 0.428), (0.38, 0.456), (0.345, 0.448)]
    arm = holed_slab([outer, rear_hole, front_hole], -0.136, -0.097, CAST)
    rig.add(arm, mirror=True)
    for side in (-1, 1):
        y = side * 0.117
        rig.add(box(v(-0.012, y + side * 0.024, 0.312), (0.05, 0.012, 0.03), "alloy"))
        rig.add(disc(v(0.0, y + side * 0.032, 0.306), LEFT, 0.015, 0.006, "chrome", segments=10))
        rig.add(box(v(0.018, y + side * 0.026, 0.312), (0.012, 0.016, 0.018), "chrome"))
    rig.add(box(v(0.5, 0, 0.36), (0.07, 0.2, 0.05), CAST, bevel=0.01))
    rig.add(rod(v(0.33, -0.1, 0.48), v(0.33, -0.06, 0.48), 0.016, CAST, segments=10))
    guard = [(0.1, 0.42), (0.3, 0.452), (0.52, 0.42), (0.53, 0.435), (0.31, 0.47), (0.1, 0.437)]
    rig.add(extrude_outline(guard, 0.062, 0.1, SATIN, round=0.004))
    rig.add(extrude_outline([(0.12, 0.38), (0.5, 0.39), (0.5, 0.425), (0.12, 0.425)], 0.06, 0.066, SATIN))
    rig.add(shock(v(0.335, -0.072, 0.485), v(0.605, -0.072, 0.648), body_r=0.024, spring_r=0.042, wire_r=0.0075, coils=6, spring=(0.2, 0.78), body="polished", spring_material=SPRING, eye=SATIN))
    rig.add(rod(v(0.565, -0.072, 0.624), v(0.6, -0.072, 0.645), 0.022, RED, segments=10))
    rig.add(rod(v(0.5, -0.1, 0.505), v(0.5, -0.1, 0.545), 0.016, RESERVOIR, segments=10))
    rig.add(disc(v(0.5, -0.1, 0.548), UP, 0.017, 0.008, SATIN, segments=10))
    rig.add(chain(v(0.0, 0, rig.rear_radius), 0.1, v(0.645, 0, 0.355), 0.036, 0.085, detail="links"))
    rig.add(caliper(rig.rear_axle, 0.115, -0.074, angle=62, span=0.06, height=0.045, width=0.04, material="caliper_black"))
    rows = []
    r0 = rig.rear_radius + 0.016
    for k in range(12):
        deg = 34 + 78 * k / 11
        a = math.radians(deg)
        skirt = 0.055 - 0.03 * smooth((deg - 70) / 40)
        cross = [(-0.086, r0 - skirt), (-0.09, r0 - 0.004), (-0.07, r0 + 0.014), (0.0, r0 + 0.02), (0.07, r0 + 0.014), (0.09, r0 - 0.004), (0.086, r0 - skirt)]
        rows.append([rig.rear_axle + v(math.cos(a) * rr, y, math.sin(a) * rr) for y, rr in cross])
    rig.add(shell(rows, 0.006, SATIN))
    rig.add(extrude_outline([(0.23, 0.45), (0.3, 0.47), (0.31, 0.53), (0.27, 0.55)], 0.088, 0.098, SATIN, round=0.003))


def engine(rig):
    case = [(0.58, 0.34), (0.59, 0.265), (0.635, 0.23), (0.75, 0.212), (0.88, 0.218), (0.94, 0.252), (0.965, 0.33), (0.955, 0.42), (0.9, 0.465), (0.78, 0.48), (0.67, 0.505), (0.6, 0.47)]
    rig.add(extrude_outline(case, -0.105, 0.105, ENGINE, round=0.02, count=40, smooth=True))
    rig.add(cover(v(0.71, -0.105, 0.405), 0.1, 0.045, ENGINE, axis=(0, -1, 0), dome=0.5))
    rig.add(cover(v(0.71, -0.15, 0.405), 0.07, 0.008, GLOSS, axis=(0, -1, 0), dome=0.3))
    rig.add(box(v(0.712, -0.157, 0.405), (0.11, 0.006, 0.014), CAST))
    rig.add(disc(v(0.66, -0.155, 0.37), LEFT, 0.016, 0.004, GOLD, segments=12))
    rig.add(cover(v(0.9, -0.105, 0.33), 0.045, 0.03, ENGINE, axis=(0, -1, 0), dome=0.4))
    rig.add(cover(v(0.74, 0.105, 0.37), 0.1, 0.035, ENGINE, axis=(0, 1, 0), dome=0.45))
    rig.add(extrude_outline([(0.6, 0.3), (0.7, 0.3), (0.72, 0.4), (0.62, 0.42)], 0.1, 0.125, ENGINE, round=0.006))
    tilt = math.radians(13)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    base = v(0.84, 0, 0.455)
    rig.add(finned(base, axis, 0.15, (0.07, 0.064), (0.08, 0.072), 7, CYLINDER, FIN_TIP, shape="square", corner=0.2, pitch_ratio=0.22))
    head = base + axis * 0.15
    rig.add(finned(head, axis, 0.085, (0.08, 0.072), (0.084, 0.075), 2, ENGINE, shape="square", corner=0.25, pitch_ratio=0.4))
    top = head + axis * 0.085
    rig.add(finned(top, axis, 0.035, (0.075, 0.068), (0.075, 0.068), 1, GLOSS, shape="square", corner=0.35, taper=0.85))
    rig.add(box(v(0.71, 0, 0.625), (0.17, 0.2, 0.09), GLOSS, bevel=0.015))
    rig.add(cover(v(0.74, -0.06, 0.672), 0.022, 0.012, GLOSS, axis=(0, 0, 1), dome=0.5))
    rig.add(sweep([v(0.79, 0, 0.6), v(0.75, 0, 0.62)], 0.03, ENGINE, segments=12, per=1))
    rig.add(box(v(1.06, 0, 0.56), (0.05, 0.27, 0.22), "grille", rotation=None))
    rig.add(box(v(1.035, 0, 0.56), (0.02, 0.29, 0.24), SATIN))
    rig.add(cable([v(1.03, -0.09, 0.665), v(0.98, -0.085, 0.67), v(0.93, -0.07, 0.635), v(0.92, -0.05, 0.6)], 0.014, "rubber", per=3))
    rig.add(cable([v(1.03, 0.1, 0.46), v(0.99, 0.1, 0.43), v(0.95, 0.09, 0.42), v(0.92, 0.07, 0.41)], 0.014, "rubber", per=3))
    rig.add(cable([v(1.03, -0.1, 0.47), v(0.985, -0.11, 0.45), v(0.95, -0.115, 0.38)], 0.011, "rubber", per=3))
    return head + axis * 0.04 + v(0.075, -0.02, -0.01)


def exhaust(rig, port):
    path = [port, port + v(0.03, -0.01, -0.06), v(0.985, -0.04, 0.44), v(0.98, -0.045, 0.32), v(0.95, -0.045, 0.255), v(0.86, -0.04, 0.228), v(0.78, -0.03, 0.222)]
    rig.add(sweep(path, [0.019, 0.02, 0.021, 0.022, 0.023, 0.024, 0.025], HEADER, segments=12, per=4))
    body = []
    for x, lo, hi, l, r in ((0.79, 0.215, 0.245, 0.025, -0.06), (0.74, 0.205, 0.262, 0.055, -0.075), (0.6, 0.203, 0.27, 0.06, -0.08), (0.53, 0.208, 0.27, 0.055, -0.078)):
        corners = [(r, (lo + hi) / 2), (r + 0.012, lo), (l - 0.012, lo), (l, (lo + hi) / 2), (l - 0.012, hi), (r + 0.012, hi)]
        body.append(polygon_ring(v(x, 0, 0), list(reversed(corners)), 3))
    rig.add(loft(body, HEADER, along=2))
    stations = [
        (0.56, 0.2, 0.29, 0.06, -0.075, 0.2, 0.29),
        (0.47, 0.198, 0.293, 0.05, -0.095, 0.198, 0.293),
        (0.36, 0.2, 0.29, 0.03, -0.11, 0.2, 0.29),
        (0.29, 0.205, 0.282, 0.01, -0.118, 0.215, 0.28),
        (0.22, 0.215, 0.27, -0.01, -0.118, 0.235, 0.266),
    ]
    rings = []
    for x, lo, hi, l, r, lo2, hi2 in stations:
        corners = [(r, lo + 0.02), (r + 0.02, lo), (l - 0.02, lo), (l, lo + 0.02), (l, hi - 0.015), (l - 0.025, hi), (r + 0.025, hi), (r, hi - 0.015)]
        ring_points = polygon_ring(v(x, 0, 0), list(reversed(corners)), 2)
        if x < 0.25:
            ring_points = [p + v(0.05 * (0.27 - p.z) / 0.055, 0, 0) for p in ring_points]
        rings.append(ring_points)
    rig.add(loft(rings, MUFFLER, along=1))
    outlet = [(-0.02, -0.01), (0.02, -0.012), (0.024, 0.008), (-0.018, 0.012)]
    rig.add(plate(ccw(outlet), "grille", origin=v(0.315, -0.119, 0.245), u=(1, 0, 0), w=UP, depth=0.004))
    rig.add(plate(ccw([(-0.026, -0.016), (0.026, -0.017), (0.03, 0.012), (-0.024, 0.016)]), SATIN, origin=v(0.315, -0.117, 0.245), u=(1, 0, 0), w=UP, depth=0.003))


def tank(rig):
    stations = [
        (0.575, 0.845, 0.06, 0.835, 0.08, 0.8, 0.1, 0.76, 0.08),
        (0.6, 0.905, 0.085, 0.89, 0.11, 0.82, 0.13, 0.75, 0.1),
        (0.65, 0.955, 0.1, 0.94, 0.128, 0.85, 0.145, 0.74, 0.11),
        (0.71, 0.985, 0.11, 0.97, 0.135, 0.865, 0.148, 0.74, 0.12),
        (0.77, 1.0, 0.11, 0.982, 0.135, 0.87, 0.146, 0.75, 0.12),
        (0.85, 0.983, 0.105, 0.966, 0.13, 0.87, 0.142, 0.76, 0.11),
        (0.93, 0.955, 0.09, 0.94, 0.115, 0.86, 0.13, 0.77, 0.1),
        (0.995, 0.92, 0.06, 0.905, 0.09, 0.85, 0.105, 0.785, 0.075),
    ]
    rings = []
    for x, top, ht, cz, hc, bz, hb, lz, hl in stations:
        corners = [(hb, bz), (hc, cz), (ht, top), (0.0, top + 0.004), (-ht, top), (-hc, cz), (-hb, bz), (-hl, lz), (0.0, lz - 0.01), (hl, lz)]
        rings.append(polygon_ring(v(x, 0, 0), corners, 3))
    bm = loft(rings, "body", along=2)
    black = slot(GLOSS)
    bm.normal_update()
    for face in bm.faces:
        c = face.calc_center_median()
        if c.x > 0.775 and face.normal.z > 0.75:
            face.material_index = black
        if c.x > 0.97:
            face.material_index = black
    rig.add(bm)
    rig.add(cover(v(0.83, 0, 0.995), 0.035, 0.01, SATIN, axis=(0.15, 0, 1), dome=0.3))


def shrouds(rig):
    lower = [(0.62, 0.715), (0.8, 0.69), (0.96, 0.658), (1.12, 0.618), (1.24, 0.586), (1.305, 0.565)]
    upper = [(0.6, 0.86), (0.75, 0.875), (0.85, 0.89), (0.93, 0.89), (1.03, 0.858), (1.14, 0.79), (1.235, 0.72), (1.29, 0.64), (1.31, 0.575)]

    def width(x, z, t):
        base = 0.12 + 0.04 * smooth((x - 0.6) / 0.25) + 0.008 * smooth((x - 0.85) / 0.3)
        flare = 0.01 * (1 - t) * smooth((x - 1.0) / 0.25)
        crease = 0.01 * math.sin(math.pi * clamp(t / 0.85))
        return base + flare + crease - 0.006 * t * t

    left = side_panel(lower, upper, width, "body", rows=20, cols=8, thickness=0.006)
    side_trees = trees(left)
    rig.add(left, mirror=True)
    for side in (-1, 1):
        tree = side_trees[side]
        for vent in ([(1.0, 0.715), (1.018, 0.71), (1.072, 0.78), (1.055, 0.786)], [(1.03, 0.712), (1.045, 0.708), (1.09, 0.765), (1.076, 0.77)]):
            part = decal(tree, vent, GLOSS, side, steps=1)
            if part is not None:
                rig.add(part)
        if side < 0:
            lettering(rig, tree, "DUKE", (0.8, 0.79), -20, 0.08, 0.09, GRAPHIC, side, gap=0.42, slant=0.34, border=OUTLINE)
            lettering(rig, tree, "390", (1.115, 0.648), -20, 0.026, 0.028, GLOSS, side, gap=0.6, slant=0.25)
        else:
            lettering(rig, tree, "DUKE", (-1.215, 0.648), 20, 0.08, 0.09, GRAPHIC, side, gap=0.42, slant=0.55, border=OUTLINE)
            lettering(rig, tree, "390", (-1.235, 0.61), 20, 0.024, 0.026, GLOSS, side, gap=0.6, slant=0.25)
    cowl_lower = [(0.93, 0.45), (1.1, 0.49), (1.25, 0.55)]
    cowl_upper = [(0.93, 0.7), (1.1, 0.66), (1.25, 0.6)]
    cowl = side_panel(cowl_lower, cowl_upper, lambda x, z, t: 0.148 - 0.01 * t, GLOSS, rows=6, cols=4, thickness=0.005)
    cowl_trees = trees(cowl)
    rig.add(cowl, mirror=True)
    for side in (-1, 1):
        start = (1.07, 0.574) if side < 0 else (-1.15, 0.574)
        lettering(rig, cowl_trees[side], "KTM", start, 0, 0.022, 0.024, WHITE, side, gap=0.35, slant=0.25, steps=1)
    for side in (-1, 1):
        grid = []
        for k in range(5):
            t = k / 4
            z0 = 0.58 + 0.13 * t
            row = [v(1.24 - 0.05 * t, side * (0.15 - 0.005 * t), z0), v(1.25 - 0.04 * t, side * 0.12, z0 + 0.02), v(1.235 - 0.03 * t, side * 0.095, z0 + 0.04)]
            grid.append(row)
        rig.add(shell(grid, 0.004, GLOSS))


def tail(rig):
    stations = [
        (-0.112, 0.94, 0.908, 0.03),
        (-0.085, 0.94, 0.888, 0.062),
        (0.0, 0.932, 0.86, 0.085),
        (0.12, 0.915, 0.8, 0.1),
        (0.24, 0.85, 0.712, 0.11),
        (0.33, 0.815, 0.638, 0.116),
        (0.45, 0.8, 0.645, 0.12),
        (0.58, 0.79, 0.66, 0.122),
        (0.66, 0.79, 0.675, 0.118),
        (0.7, 0.77, 0.7, 0.09),
    ]
    loft_stations = [(x, (top + bot) / 2, hw, (top - bot) / 2, (top - bot) / 2, 4.5) for x, top, bot, hw in stations]
    bm = loft_x(loft_stations, SATIN, count=20, along=1)
    side_trees = trees(bm)
    rig.add(bm)
    for side in (-1, 1):
        tree = side_trees[side]
        for corners, mat in (([(0.37, 0.69), (0.63, 0.705), (0.64, 0.735), (0.44, 0.712)], PANEL_RED), ([(0.47, 0.733), (0.64, 0.745), (0.645, 0.757), (0.5, 0.745)], RED), ([(0.3, 0.758), (0.63, 0.768), (0.63, 0.776), (0.3, 0.768)], "body")):
            part = decal(tree, corners, mat, side, steps=2)
            if part is not None:
                rig.add(part)
    seat_line = [v(0.215, 0, 0.83), v(0.3, 0, 0.815), v(0.4, 0, 0.805), v(0.5, 0, 0.8), v(0.58, 0, 0.802)]
    seat_profiles = [rounded_rect(0.2, 0.055, 0.022, 20), rounded_rect(0.25, 0.065, 0.028, 20), rounded_rect(0.27, 0.065, 0.03, 20), rounded_rect(0.26, 0.065, 0.03, 20), rounded_rect(0.2, 0.06, 0.026, 20)]
    rig.add(loft_path(seat_line, seat_profiles, SEAT, per=3, up=UP))
    band_line = [p + v(0, 0, -0.03) for p in seat_line]
    band_profiles = [rounded_rect(0.206, 0.022, 0.008, 20), rounded_rect(0.256, 0.022, 0.008, 20), rounded_rect(0.276, 0.022, 0.008, 20), rounded_rect(0.266, 0.022, 0.008, 20), rounded_rect(0.206, 0.022, 0.008, 20)]
    rig.add(loft_path(band_line, band_profiles, SATIN, per=3, up=UP))
    pillion_line = [v(-0.088, 0, 0.944), v(0.0, 0, 0.944), v(0.12, 0, 0.938), v(0.2, 0, 0.928), v(0.245, 0, 0.905), v(0.262, 0, 0.878)]
    pillion_profiles = [rounded_rect(0.12, 0.044, 0.016, 20), rounded_rect(0.17, 0.046, 0.018, 20), rounded_rect(0.2, 0.046, 0.018, 20), rounded_rect(0.2, 0.046, 0.018, 20), rounded_rect(0.18, 0.042, 0.016, 20), rounded_rect(0.14, 0.03, 0.012, 20)]
    rig.add(loft_path(pillion_line, pillion_profiles, PILLION, per=3, up=UP))
    rig.add(loft_path([v(0.07, -0.098, 0.93), v(0.07, -0.07, 0.968), v(0.07, 0.07, 0.968), v(0.07, 0.098, 0.93)], rounded_rect(0.022, 0.005, 0.002, 8), SATIN, per=2, up=(1, 0, 0)))
    lamp_rings = []
    for x, top, bot, hw in ((-0.142, 0.934, 0.926, 0.012), (-0.128, 0.941, 0.913, 0.028), (-0.1, 0.943, 0.905, 0.05)):
        lamp_rings.append(ring(v(x, 0, (top + bot) / 2), LEFT, UP, rounded_rect(hw * 2, top - bot, min(hw, (top - bot) / 2) * 0.6, 16)))
    rig.taillight(loft(lamp_rings, "lens_tail", along=1))
    hanger_outer = [(0.03, 0.866), (-0.1, 0.852), (-0.25, 0.818), (-0.285, 0.808), (-0.302, 0.787), (-0.335, 0.66), (-0.33, 0.632), (-0.308, 0.638), (-0.288, 0.712), (-0.265, 0.772), (-0.2, 0.786), (-0.08, 0.808), (0.03, 0.82)]
    slot_hole = [(-0.04, 0.826), (-0.17, 0.806), (-0.17, 0.818), (-0.04, 0.84)]
    rig.add(holed_slab([hanger_outer, slot_hole], -0.028, 0.028, SATIN))
    tilt = math.radians(12)
    holder_up = v(-math.sin(tilt), 0, math.cos(tilt))
    rig.add(plate(rounded_rect(0.1, 0.06, 0.008, 12), SATIN, origin=v(-0.33, 0, 0.7), u=LEFT, w=holder_up, depth=0.008))
    rig.add(plate(rounded_rect(0.05, 0.016, 0.004, 12), "lens_tail", origin=v(-0.337, 0, 0.745), u=LEFT, w=holder_up, depth=0.003))
    for side in (-1, 1):
        rig.add(indicator(v(-0.24, side * 0.026, 0.8), v(-0.245, side * 0.105, 0.803), radius=0.011, material="lens_smoke", stalk=GLOSS))


def controls(rig):
    pegs = []
    for side in (-1, 1):
        s = side
        hanger = [(0.43, 0.37), (0.5, 0.39), (0.58, 0.44), (0.6, 0.4), (0.53, 0.33), (0.46, 0.31)]
        rig.add(extrude_outline(hanger, s * 0.138 - 0.006, s * 0.138 + 0.006, CAST, round=0.003))
        peg = v(0.47, s * 0.175, 0.33)
        rig.add(sweep([v(0.47, s * 0.135, 0.33), v(0.47, s * 0.215, 0.33)], 0.011, "rubber", segments=8, per=1))
        rig.add(lever(v(0.5, s * 0.15, 0.34), v(0.63, s * 0.16, 0.3), material=SATIN, width=0.014))
        pegs.append(peg)
        bracket = [(0.235, 0.665), (0.2, 0.67), (0.115, 0.52), (0.135, 0.5), (0.165, 0.52), (0.215, 0.6)]
        rig.add(extrude_outline(bracket, s * 0.125 - 0.006, s * 0.125 + 0.006, CAST, round=0.003))
        rig.add(sweep([v(0.13, s * 0.13, 0.515), v(0.13, s * 0.19, 0.515)], 0.01, "rubber", segments=8, per=1))
    return pegs


def small_helmet(original, scale):
    def build(head, outfit):
        parts = original(head, outfit)
        for part in parts:
            for vert in part.verts:
                vert.co = head.centre + (vert.co - head.centre) * scale
        return parts

    return build


def build():
    front, rear = wheels()
    rig = Rig(WHEELBASE, front, rear, name="duke390")
    rig.add(sprocket_part(rig.rear_axle, 45, 0.104, 0.085, 0.006, GLOSS), "Wheel_R")
    for k in range(6):
        angle = 2 * math.pi * k / 6 + 0.3 + math.pi / 6
        rig.add(disc(rig.rear_axle + v(math.cos(angle) * 0.032, 0.089, math.sin(angle) * 0.032), LEFT, 0.005, 0.004, "chrome", segments=6), "Wheel_R")
    steer = rig.steering(RAKE, OFFSET)
    front_end(rig, steer)
    headlamp(rig)
    grips = cockpit(rig, steer)
    frame(rig, steer)
    swingarm(rig)
    port = engine(rig)
    exhaust(rig, port)
    tank(rig)
    shrouds(rig)
    tail(rig)
    pegs = controls(rig)
    colors = {
        "jacket": "leather_black",
        "panel": JACKET_PANEL,
        "trousers": "denim",
        "boots": "boot",
        "helmet": HELMET,
        "helmet_trim": "helmet",
        "visor": "visor_iridium",
        "armour": False,
        "boot_top": 0.6,
    }
    original = rider_module.helmet
    rider_module.helmet = small_helmet(original, 0.84)
    try:
        rig.rider(v(0.43, 0, 0.83), [g + v(0, math.copysign(0.02, g.y), 0) for g in grips], pegs, outfit="touring", helmet="full", colors=colors, lean=33, head_pitch=12.0)
    finally:
        rider_module.helmet = original
    return rig
