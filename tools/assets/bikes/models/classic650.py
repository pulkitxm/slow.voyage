import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

from bikekit import (
    FORWARD,
    LEFT,
    UP,
    Rig,
    caliper,
    catmull,
    chain_path,
    disc,
    dot,
    extrude_outline,
    finned,
    grip,
    indicator,
    lamp_lens,
    lever,
    loft,
    loft_path,
    merge,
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
from carkit import slot

PAINT = "#17918d"

WHEELBASE = 1.475
RAKE = 25.5
TRAIL = 0.104

CREAM = register_material("classic650_panel", "#f3f1ea", roughness=0.3, metallic=0.02)
GOLD = register_material("classic650_gold", "#c9a14f", roughness=0.28, metallic=0.8)
GOLD_EDGE = register_material("classic650_gold_edge", "#3a2a12", roughness=0.45, metallic=0.3)
SEAT = register_material("classic650_seat", "#3a241c", roughness=0.62, metallic=0.0)
SEAT_PAN = register_material("classic650_seat_pan", "#141414", roughness=0.7, metallic=0.0)
RIM = register_material("classic650_rim", "#c3c6c8", roughness=0.22, metallic=0.95)
HUB = register_material("classic650_hub", "#1a1b1c", roughness=0.4, metallic=0.5)
SPOKE = register_material("classic650_spoke", "#d2d5d6", roughness=0.2, metallic=0.95)
CASE = register_material("classic650_alloy_case", "#b7bcbf", roughness=0.34, metallic=0.85)
FIN_CORE = register_material("classic650_fin_core", "#6c7174", roughness=0.4, metallic=0.8)
FIN_EDGE = register_material("classic650_fin_bright", "#cfd3d5", roughness=0.24, metallic=0.92)
GRIP = register_material("classic650_grip", "#3d2a20", roughness=0.7, metallic=0.0)
BADGE_TEXT = register_material("classic650_badge_text", "#2b2b2b", roughness=0.4, metallic=0.2)
COOLER = register_material("classic650_cooler", "#17181a", roughness=0.55, metallic=0.35)
COOLER_DOT = register_material("classic650_cooler_dot", "#80868a", roughness=0.35, metallic=0.85)
REFLECTOR = register_material("classic650_reflector", "#23272a", roughness=0.16, metallic=0.9)
LED = register_material("classic650_led", "#c9d1d6", roughness=0.08, metallic=0.55)
EMBOSS = register_material("classic650_emboss", "#5f6468", roughness=0.3, metallic=0.95)
LCD = register_material("classic650_lcd", "#2e3a36", roughness=0.15, metallic=0.2)

FONT_FILES = (
    "Georgia Bold.ttf",
    "georgiab.ttf",
    "DejaVuSerif-Bold.ttf",
    "LiberationSerif-Bold.ttf",
    "NotoSerif-Bold.ttf",
    "Times New Roman Bold.ttf",
    "timesbd.ttf",
)
FONT = {}


def font_roots():
    home = os.path.expanduser("~")
    roots = [os.path.join(home, "Library", "Fonts"), os.path.join(home, ".fonts"), os.path.join(home, ".local", "share", "fonts")]
    if sys.platform == "darwin":
        roots += [os.path.join(os.sep, "System", "Library", "Fonts"), os.path.join(os.sep, "Library", "Fonts")]
    elif os.name == "nt":
        roots.append(os.path.join(os.environ.get("WINDIR", os.path.join("C:" + os.sep, "Windows")), "Fonts"))
    else:
        roots += [os.path.join(os.sep, "usr", "share", "fonts"), os.path.join(os.sep, "usr", "local", "share", "fonts")]
    return roots


def serif_font():
    if "serif" in FONT:
        return FONT["serif"]
    found = {}
    for root in font_roots():
        if not os.path.isdir(root):
            continue
        for folder, _, files in os.walk(root):
            for name in files:
                if name in FONT_FILES and name not in found:
                    found[name] = os.path.join(folder, name)
    path = next((found[name] for name in FONT_FILES if name in found), None)
    FONT["serif"] = bpy.data.fonts.load(path, check_existing=True) if path else None
    return FONT["serif"]


def interp(table, x):
    if x <= table[0][0]:
        return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            t = t * t * (3 - 2 * t)
            return y0 + (y1 - y0) * t
    return table[-1][1]


def split_profile(half, top, bottom, n_top=2.2, n_bottom=3.0, count=32):
    out = []
    for s in range(count):
        t = 2 * math.pi * s / count
        c = math.cos(t)
        sn = math.sin(t)
        n = n_top if sn >= 0 else n_bottom
        a = half * math.copysign(abs(c) ** (2 / n), c)
        b = (top if sn >= 0 else bottom) * math.copysign(abs(sn) ** (2 / n), sn)
        out.append(Vector((a, b)))
    return out


def side_plate(points, inner, side, depth, material, round=0.0, count=None, smooth=False):
    y0 = inner if side > 0 else -inner - depth
    return plate(points, material, origin=(0, y0, 0), u=(1, 0, 0), w=(0, 0, 1), depth=depth, round=round, count=count, smooth=smooth)


def text_mesh(body, material, spacing=1.0, line=1.0, offset=0.0, resolution=2):
    curve = bpy.data.curves.new("classic650_text", "FONT")
    curve.body = body
    font = serif_font()
    if font:
        curve.font = font
    curve.size = 1.0
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.space_character = spacing
    curve.space_line = line
    curve.resolution_u = resolution
    curve.offset = offset
    item = bpy.data.objects.new("classic650_text", curve)
    bpy.context.scene.collection.objects.link(item)
    evaluated = item.evaluated_get(bpy.context.evaluated_depsgraph_get())
    bm = bmesh.new()
    bm.from_mesh(evaluated.to_mesh())
    evaluated.to_mesh_clear()
    bpy.data.objects.remove(item)
    bpy.data.curves.remove(curve)
    index = slot(material)
    for face in bm.faces:
        face.material_index = index
    return bm


def lettering(body, width, material, mapper, facing, edge=None, edge_offset=0.035, edge_lift=0.0007, spacing=1.0, line=1.0, resolution=1, edge_resolution=1):
    main = text_mesh(body, material, spacing, line, resolution=resolution)
    xs = [vert.co.x for vert in main.verts]
    ys = [vert.co.y for vert in main.verts]
    cx = (min(xs) + max(xs)) / 2
    cy = (min(ys) + max(ys)) / 2
    scale = width / (max(xs) - min(xs))
    layers = [(main, edge_lift if edge else 0.0)]
    if edge:
        layers.insert(0, (text_mesh(body, edge, spacing, line, offset=edge_offset, resolution=edge_resolution), 0.0))
    out = bmesh.new()
    for bm, lift in layers:
        for vert in bm.verts:
            vert.co = mapper((vert.co.x - cx) * scale, (vert.co.y - cy) * scale, lift)
        bm.normal_update()
        flip = [face for face in bm.faces if face.normal.dot(facing(face.calc_center_median())) < 0]
        if flip:
            bmesh.ops.reverse_faces(bm, faces=flip)
        for face in bm.faces:
            face.smooth = False
        merge(out, bm)
    return out


TANK_TOP = [(0.565, 0.80), (0.585, 0.85), (0.62, 0.9), (0.68, 0.944), (0.76, 0.968), (0.85, 0.975), (0.93, 0.967), (0.985, 0.946), (1.02, 0.91), (1.042, 0.862), (1.052, 0.815)]
TANK_BOTTOM = [(0.565, 0.792), (0.59, 0.774), (0.65, 0.764), (0.8, 0.76), (0.95, 0.764), (1.01, 0.776), (1.04, 0.792), (1.052, 0.812)]
TANK_HALF = [(0.565, 0.04), (0.59, 0.088), (0.64, 0.124), (0.72, 0.148), (0.82, 0.16), (0.92, 0.156), (0.99, 0.138), (1.025, 0.105), (1.052, 0.035)]
TANK_WAIST = 0.4
TANK_REAR = 0.565
TANK_FRONT = 1.052


def tank_section(x):
    top = interp(TANK_TOP, x)
    bottom = interp(TANK_BOTTOM, x)
    centre = bottom + (top - bottom) * TANK_WAIST
    return centre, interp(TANK_HALF, x), top - centre, centre - bottom


def tank_y(x, z):
    centre, half, up, down = tank_section(x)
    dz = z - centre
    h = up if dz >= 0 else down
    n = 2.2 if dz >= 0 else 3.0
    r = min(abs(dz) / max(h, 1e-6), 0.999)
    return half * (1 - r**n) ** (1 / n)


def tank_point(x, z, side, lift=0.0):
    lift += 0.011 * max(0.0, (z - 0.89) / 0.056) ** 1.5 + 0.004 * max(0.0, (0.8 - z) / 0.03) + 0.005 * max(0.0, (x - 0.97) / 0.05)
    y = tank_y(x, z)
    e = 0.003
    dydx = (tank_y(x + e, z) - tank_y(x - e, z)) / (2 * e)
    dydz = (tank_y(x, z + e) - tank_y(x, z - e)) / (2 * e)
    normal = Vector((-dydx, 1.0, -dydz)).normalized()
    normal.y *= side
    return Vector((x, side * y, z)) + normal * lift


PANEL_REAR = [(0.8, 0.808), (0.806, 0.792), (0.818, 0.787), (0.86, 0.812), (0.9, 0.842), (0.916, 0.856), (0.928, 0.884)]
PANEL_FRONT = [(0.8, 0.95), (0.81, 0.976), (0.83, 0.993), (0.86, 1.0), (0.89, 0.997), (0.908, 0.986), (0.92, 0.966), (0.928, 0.935)]
PANEL_LOW = 0.8
PANEL_HIGH = 0.928


def panel_grid(side, lift, inset=0.0, rows=9, cols=9):
    grid = []
    for i in range(rows):
        z = PANEL_LOW + inset + (PANEL_HIGH - PANEL_LOW - 2 * inset) * i / (rows - 1)
        x0 = interp(PANEL_REAR, z) + inset
        x1 = interp(PANEL_FRONT, z) - inset
        row = [tank_point(x0 + (x1 - x0) * j / (cols - 1), z, side, lift) for j in range(cols)]
        grid.append(row if side > 0 else list(reversed(row)))
    return grid


def panel_border(side, lift, inset):
    points = []
    steps = 10
    zs = [PANEL_LOW + inset + (PANEL_HIGH - PANEL_LOW - 2 * inset) * k / steps for k in range(steps + 1)]
    for z in zs:
        points.append(tank_point(interp(PANEL_REAR, z) + inset, z, side, lift))
    for k in range(1, 6):
        z = PANEL_HIGH - inset
        x0 = interp(PANEL_REAR, z) + inset
        x1 = interp(PANEL_FRONT, z) - inset
        points.append(tank_point(x0 + (x1 - x0) * k / 5, z, side, lift))
    for z in reversed(zs[:-1]):
        points.append(tank_point(interp(PANEL_FRONT, z) - inset, z, side, lift))
    for k in range(1, 5):
        z = PANEL_LOW + inset
        x0 = interp(PANEL_REAR, z) + inset
        x1 = interp(PANEL_FRONT, z) - inset
        points.append(tank_point(x1 - (x1 - x0) * k / 5, z, side, lift))
    points.append(points[0])
    return points


def build_tank(rig):
    rings = []
    for k in range(18):
        t = k / 17
        x = TANK_REAR + (TANK_FRONT - TANK_REAR) * (0.5 - 0.5 * math.cos(math.pi * t))
        centre, half, up, down = tank_section(x)
        rings.append(ring(v(x, 0, centre), LEFT, UP, split_profile(max(half, 0.008), max(up, 0.006), max(down, 0.006), count=28)))
    rig.add(loft(rings, "body", along=2))
    cap = v(0.84, 0, interp(TANK_TOP, 0.84))
    rig.add(revolve([(0.0, -0.01), (0.042, -0.01), (0.042, 0.003), (0.038, 0.01), (0.028, 0.014), (0.0, 0.015)], "chrome", origin=cap, axis=(0.06, 0, 1), segments=24, per=1))
    rig.add(disc(cap + v(0.0, 0, 0.015), (0, 0, 1), 0.014, 0.004, "polished", segments=12))
    for side in (-1, 1):
        rig.add(shell(panel_grid(side, 0.0042), 0.0012, CREAM))
        rig.add(sweep(panel_border(side, 0.0048, 0.0), 0.0016, GOLD, segments=4, per=1))

        def tank_letter(u, w, lift, side=side):
            return tank_point(0.916 - side * u, 0.863 + w, side, 0.0056 + lift)

        def outward(p, side=side):
            return Vector((0, side, 0))

        rig.add(lettering("ROYAL\nENFIELD", 0.118, GOLD, tank_letter, outward, edge=GOLD_EDGE, edge_offset=0.04, spacing=1.0, line=0.86))
        low = []
        for k in range(16):
            x = 0.6 + (1.03 - 0.6) * k / 15
            z = interp(TANK_BOTTOM, x) + 0.016 + 0.01 * max(0.0, (x - 0.95) / 0.08)
            low.append(tank_point(x, z, side, 0.0028))
        rig.add(sweep(low, 0.0013, GOLD, segments=3, per=1))


def build_seat(rig):
    stations = [
        (0.565, 0.792, 0.04, 0.014, 0.018),
        (0.535, 0.80, 0.075, 0.024, 0.024),
        (0.47, 0.8, 0.125, 0.034, 0.03),
        (0.39, 0.802, 0.158, 0.038, 0.032),
        (0.31, 0.815, 0.172, 0.042, 0.034),
        (0.25, 0.834, 0.166, 0.046, 0.036),
        (0.212, 0.848, 0.148, 0.046, 0.036),
        (0.19, 0.843, 0.118, 0.036, 0.034),
    ]
    rings = []
    pans = []
    for x, top, half, up, down in stations:
        rings.append(ring(v(x, 0, top - up), LEFT, UP, split_profile(half, up, down, n_top=3.0, n_bottom=4.0, count=24)))
        pans.append(ring(v(x, 0, top - up - down - 0.004), LEFT, UP, split_profile(half * 0.93, 0.01, 0.01, n_top=4.0, n_bottom=4.0, count=24)))
    rig.add(loft(rings, SEAT, along=2))
    rig.add(loft(pans, SEAT_PAN, along=1))
    for side in (-1, 1):
        seam = []
        for x, top, half, up, down in stations[1:-1]:
            seam.append(v(x, side * half * 0.965, top - up + 0.004))
        rig.add(sweep(seam, 0.0022, SEAT_PAN, segments=4, per=3))
    return v(0.36, 0, 0.802)


def build_frame(rig, steer):
    rig.add(rod(steer.at_height(0.775), steer.at_height(1.0), 0.03, "body", segments=16))
    spine = [steer.at_height(0.95) + v(-0.02, 0, -0.01), v(0.95, 0, 0.83), v(0.75, 0, 0.765), v(0.57, 0, 0.72)]
    rig.add(sweep(spine, 0.026, "body", segments=12, per=3))
    for side in (-1, 1):
        down = [
            steer.at_height(0.84) + v(-0.01, side * 0.025, 0),
            v(1.085, side * 0.05, 0.68),
            v(1.075, side * 0.06, 0.5),
            v(1.06, side * 0.072, 0.32),
            v(1.02, side * 0.092, 0.215),
            v(0.94, side * 0.098, 0.18),
            v(0.75, side * 0.1, 0.175),
            v(0.6, side * 0.1, 0.19),
            v(0.545, side * 0.1, 0.25),
            v(0.535, side * 0.1, 0.4),
            v(0.55, side * 0.092, 0.56),
            v(0.575, side * 0.075, 0.715),
        ]
        rig.add(sweep(down, 0.017, "body", segments=8, per=3))
        rail = [v(0.6, side * 0.07, 0.725), v(0.42, side * 0.08, 0.715), v(0.2, side * 0.079, 0.7), v(0.0, side * 0.077, 0.7), v(-0.16, side * 0.073, 0.712), v(-0.26, side * 0.066, 0.716)]
        rig.add(sweep(rail, 0.0145, "body", segments=8, per=3))
        stay = [v(0.54, side * 0.1, 0.46), v(0.4, side * 0.105, 0.56), v(0.25, side * 0.112, 0.64), v(0.172, side * 0.116, 0.672)]
        rig.add(sweep(stay, 0.0135, "body", segments=8, per=2))
        rig.add(sweep([v(0.172, side * 0.116, 0.672), v(0.19, side * 0.095, 0.69), v(0.205, side * 0.08, 0.7)], 0.013, "body", segments=8, per=2))
        strut = [v(-0.33, side * 0.118, 0.6), v(-0.1, side * 0.158, 0.53), v(0.1, side * 0.178, 0.468), v(0.24, side * 0.178, 0.425)]
        rig.add(sweep(strut, 0.0115, "body", segments=8, per=2))
        hanger = [v(0.24, side * 0.178, 0.425), v(0.33, side * 0.15, 0.445), v(0.46, side * 0.106, 0.47)]
        rig.add(sweep(hanger, 0.012, "body", segments=8, per=2))
        rig.add(side_plate([(0.5, 0.37), (0.585, 0.385), (0.585, 0.47), (0.505, 0.48)], 0.104, side, 0.008, "body", round=0.002))
    rig.add(sweep([v(0.6, -0.1, 0.19), v(0.6, 0.1, 0.19)], 0.015, "body", per=1))
    rig.add(sweep([v(0.55, -0.092, 0.56), v(0.55, 0.092, 0.56)], 0.013, "body", per=1))
    rig.add(sweep([v(0.12, -0.078, 0.7), v(0.12, 0.078, 0.7)], 0.012, "body", per=1))
    rig.add(sweep([v(-0.26, -0.066, 0.716), v(-0.29, 0.0, 0.716), v(-0.26, 0.066, 0.716)], 0.012, "body", per=3))


def inset_loop(points, distance, count=40):
    shape = outline([Vector(p) for p in points], count, True)
    n = len(shape)
    area = sum(shape[i].x * shape[(i + 1) % n].y - shape[(i + 1) % n].x * shape[i].y for i in range(n))
    turn = 1 if area > 0 else -1
    out = []
    for i in range(n):
        t = (shape[(i + 1) % n] - shape[i - 1]).normalized()
        inward = Vector((-t.y, t.x)) * turn
        out.append(shape[i] + inward * distance)
    return out


SIDE_PANEL = [(0.272, 0.645), (0.29, 0.672), (0.5, 0.672), (0.54, 0.664), (0.565, 0.64), (0.577, 0.6), (0.575, 0.54), (0.562, 0.492), (0.542, 0.462), (0.516, 0.451), (0.49, 0.456), (0.4, 0.51), (0.3, 0.568), (0.276, 0.595)]


def build_side_panels(rig):
    badge = v(0.511, 0, 0.506)
    for side in (-1, 1):
        rig.add(side_plate(SIDE_PANEL, 0.09, side, 0.038, "body", round=0.013, count=36, smooth=True))
        y = side * 0.1295
        loop = [v(p.x, y, p.y) for p in inset_loop(SIDE_PANEL, 0.017, 40)]
        rig.add(sweep(loop + loop[:1], 0.0013, GOLD, segments=3, per=1))
        rig.add(side_plate([(badge.x - 0.039, badge.z - 0.015), (badge.x + 0.039, badge.z - 0.015), (badge.x + 0.039, badge.z + 0.015), (badge.x - 0.039, badge.z + 0.015)], 0.127, side, 0.004, CREAM, round=0.0015))
        rig.add(side_plate([(badge.x - 0.043, badge.z - 0.019), (badge.x + 0.043, badge.z - 0.019), (badge.x + 0.043, badge.z + 0.019), (badge.x - 0.043, badge.z + 0.019)], 0.126, side, 0.003, "chrome", round=0.001))

        def outward(p, side=side):
            return Vector((0, side, 0))

        def badge_letter(u, w, lift, side=side, dz=0.005):
            return v(badge.x - side * u, side * (0.1312 + lift), badge.z + dz + w)

        def badge_small(u, w, lift, side=side):
            return badge_letter(u, w, lift, side, -0.0085)

        rig.add(lettering("CLASSIC", 0.056, BADGE_TEXT, badge_letter, outward, spacing=1.08))
        rig.add(lettering("650 TWIN", 0.03, GOLD, badge_small, outward, spacing=1.1))
    rig.add(extrude_outline([(0.3, 0.46), (0.55, 0.46), (0.56, 0.72), (0.3, 0.72)], -0.09, 0.09, "engine_black", round=0.02))
    rig.add(extrude_outline([(0.545, 0.47), (0.6, 0.48), (0.68, 0.52), (0.7, 0.6), (0.69, 0.75), (0.6, 0.765), (0.55, 0.74)], -0.078, 0.078, "engine_black", round=0.015))
    rig.add(rounded_box(v(0.585, -0.086, 0.56), 0.05, 0.02, 0.07, "engine_black"))


PILLOW = ((0.0, 1.0), (0.32, 0.99), (0.58, 0.96), (0.78, 0.9), (0.91, 0.82), (0.975, 0.72), (1.0, 0.62))


def pillow(points, inner, depth, side, material, count=30, shape=None):
    shape = shape or outline([Vector(p) for p in points], count, True)
    centre = sum(shape, Vector((0, 0))) / len(shape)
    rings = []
    for t, scale in PILLOW:
        y = side * (inner + depth * t)
        rings.append([v(centre.x + (p.x - centre.x) * scale, y, centre.y + (p.y - centre.y) * scale) for p in shape])
    if side < 0:
        rings = [list(reversed(r)) for r in rings]
    return loft(rings, material)


def boundary_fraction(shape, centre, point):
    d = point - centre
    if d.length < 1e-9:
        return 0.0
    best = None
    n = len(shape)
    for i in range(n):
        a = shape[i] - centre
        b = shape[(i + 1) % n] - centre
        e = b - a
        den = d.x * e.y - d.y * e.x
        if abs(den) < 1e-12:
            continue
        s = (a.x * e.y - a.y * e.x) / den
        r = (a.x * d.y - a.y * d.x) / den
        if s > 0 and -1e-9 <= r <= 1 + 1e-9:
            best = s if best is None else min(best, s)
    return 1.0 / best if best else 1.0


def pillow_depth(shape, point):
    centre = sum(shape, Vector((0, 0))) / len(shape)
    rho = boundary_fraction(shape, centre, point)
    table = list(reversed(PILLOW))
    if rho <= table[0][1]:
        return table[0][0]
    for (t0, s0), (t1, s1) in zip(table, table[1:]):
        if rho <= s1:
            return t0 + (t1 - t0) * (rho - s0) / (s1 - s0)
    return 0.0


def hull(points):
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


def teardrop(big, big_r, small, small_r, count=44):
    points = []
    for k in range(48):
        t = 2 * math.pi * k / 48
        points.append((big[0] + math.cos(t) * big_r, big[1] + math.sin(t) * big_r))
        points.append((small[0] + math.cos(t) * small_r, small[1] + math.sin(t) * small_r))
    return outline([Vector(p) for p in hull(points)], count, True)


def build_engine(rig):
    case = [(0.53, 0.47), (0.6, 0.49), (0.74, 0.5), (0.9, 0.5), (0.955, 0.45), (0.965, 0.3), (0.935, 0.228), (0.86, 0.2), (0.66, 0.198), (0.565, 0.222), (0.528, 0.29)]
    rig.add(extrude_outline(case, -0.125, 0.125, CASE, round=0.02, count=40, smooth=True))
    primary = teardrop((0.795, 0.335), 0.108, (0.63, 0.378), 0.066, 38)
    inner, depth = 0.12, 0.062
    rig.add(pillow(None, inner, depth, -1, "chrome", shape=primary))
    rig.add(sweep([v(p.x, -inner - 0.002, p.y) for p in primary] + [v(primary[0].x, -inner - 0.002, primary[0].y)], 0.006, "polished", segments=4, per=1))
    centre = sum(primary, Vector((0, 0))) / len(primary)
    text_centre = Vector((0.722, 0.372))

    def cover_letter(u, w, lift):
        p = Vector((text_centre.x + u, text_centre.y + w))
        return v(p.x, -(inner + depth * pillow_depth(primary, p) + 0.003 + lift), p.y)

    def cover_out(p):
        return Vector((0, -1, 0))

    rig.add(lettering("ROYAL\nENFIELD", 0.16, "polished", cover_letter, cover_out, edge=EMBOSS, edge_offset=0.045, edge_lift=0.0012, spacing=1.0, line=0.86))
    for k in range(7):
        p = primary[int(len(primary) * k / 7)]
        rig.add(disc(v(p.x, -inner - 0.008, p.y), (0, 1, 0), 0.0055, 0.004, "polished", segments=6))
    left = [(0.6, 0.462), (0.75, 0.48), (0.875, 0.475), (0.92, 0.435), (0.925, 0.32), (0.9, 0.248), (0.82, 0.228), (0.7, 0.228), (0.63, 0.27), (0.6, 0.35)]
    rig.add(pillow(left, 0.12, 0.058, 1, "chrome", count=26))
    sprocket_cover = [(0.53, 0.42), (0.6, 0.44), (0.625, 0.33), (0.585, 0.28), (0.53, 0.3)]
    rig.add(extrude_outline(sprocket_cover, 0.11, 0.152, CASE, round=0.012, count=24, smooth=True))
    tilt = math.radians(8)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    base = v(0.8, 0, 0.485)
    rig.add(finned(base, axis, 0.135, (0.092, 0.15), (0.138, 0.19), 11, FIN_CORE, FIN_EDGE, shape="square", corner=0.2, pitch_ratio=0.34, count=16))
    head = base + axis * 0.135
    rig.add(finned(head, axis, 0.075, (0.095, 0.155), (0.136, 0.193), 5, FIN_CORE, FIN_EDGE, shape="square", corner=0.2, pitch_ratio=0.36, taper=0.97, count=16))
    rocker = head + axis * 0.075
    across = v(math.cos(tilt), 0, -math.sin(tilt))
    rig.add(loft([ring(rocker + axis * h, across, LEFT, rounded_rect(2 * hx, 2 * hy, r, 24)) for h, hx, hy, r in ((0.0, 0.116, 0.176, 0.03), (0.02, 0.116, 0.176, 0.03), (0.033, 0.102, 0.164, 0.03), (0.04, 0.08, 0.142, 0.025))], "polished", along=1))
    for k in range(-2, 3):
        rig.add(rod(rocker + axis * 0.039 + across * (k * 0.028) + v(0, -0.12, 0), rocker + axis * 0.039 + across * (k * 0.028) + v(0, 0.12, 0), 0.004, "chrome", segments=6))
    for side in (-1, 1):
        tb = v(0.645, side * 0.1, 0.628)
        rig.add(side_plate([(tb.x - 0.045, tb.z - 0.048), (tb.x + 0.04, tb.z - 0.048), (tb.x + 0.045, tb.z + 0.05), (tb.x - 0.045, tb.z + 0.05)], 0.082, side, 0.06, "chrome", round=0.012))
        for k in range(4):
            z = tb.z - 0.03 + k * 0.02
            rig.add(side_plate([(tb.x - 0.04, z), (tb.x + 0.04, z), (tb.x + 0.04, z + 0.006), (tb.x - 0.04, z + 0.006)], 0.142, side, 0.003, "polished"))
        rig.add(rod(v(0.66, side * 0.085, 0.63), v(0.73, side * 0.07, 0.62), 0.022, "engine_black", segments=12))
        cap = head + axis * 0.06 + v(0.13, side * 0.098, 0.0)
        rig.add(rod(cap - v(0.02, 0, 0.0), cap + v(0.012, 0, 0.022), 0.011, "rubber", segments=10))
        rig.add(sweep([cap + v(0.012, 0, 0.022), cap + v(0.01, side * 0.01, 0.06), v(0.97, side * 0.06, 0.735), v(0.9, side * 0.045, 0.75)], 0.0042, "rubber", segments=5, per=3))
    rig.add(rounded_box(v(0.9, 0, 0.745), 0.06, 0.07, 0.03, "engine_black"))
    horn = v(1.045, 0.075, 0.7)
    rig.add(revolve([(0.0, 0.0), (0.034, 0.0), (0.034, 0.008), (0.028, 0.016), (0.0, 0.02)], "engine_black", origin=horn, axis=(1, 0.3, 0), segments=14, per=1))
    rig.add(disc(horn + v(0.02, 0.006, 0), (1, 0.3, 0), 0.026, 0.004, "chrome", segments=16, inner=0.018))
    rig.add(rod(horn, v(1.07, 0.05, 0.69), 0.005, "engine_black", segments=6))
    tilt_c = math.radians(4)
    cu = v(math.sin(tilt_c), 0, math.cos(tilt_c))
    front = v(math.cos(tilt_c), 0, -math.sin(tilt_c))
    origin = v(1.112, 0, 0.45)
    rig.add(plate([(-0.055, 0.0), (0.055, 0.0), (0.055, 0.2), (-0.055, 0.2)], COOLER, origin=origin, u=(0, 1, 0), w=cu, depth=0.032, round=0.005))
    rig.add(plate([(-0.06, -0.004), (0.06, -0.004), (0.06, 0.204), (-0.06, 0.204)], "engine_black", origin=origin - front * 0.006, u=(0, 1, 0), w=cu, depth=0.022, round=0.003))
    for row in range(12):
        for col in range(5):
            p = origin + front * 0.0008 + cu * (0.022 + 0.0142 * row) + v(0, -0.036 + 0.018 * col + (0.009 if row % 2 else 0.0), 0)
            if abs(p.y) < 0.046:
                rig.add(dot(p, front, 0.0048, COOLER_DOT, sides=6))
    for side in (-1, 1):
        rig.add(sweep([origin + cu * 0.19 + v(-0.03, side * 0.04, 0), v(1.03, side * 0.08, 0.62), v(0.98, side * 0.13, 0.55), v(0.93, side * 0.135, 0.46)], 0.006, "engine_black", segments=6, per=3))
    rig.add(extrude_outline([(0.6, 0.2), (0.88, 0.2), (0.87, 0.185), (0.62, 0.185)], -0.1, 0.1, CASE, round=0.005))
    return head + axis * 0.05


def build_exhaust(rig):
    for side in (-1, 1):
        header = [
            v(0.965, side * 0.055, 0.635),
            v(1.008, side * 0.088, 0.612),
            v(1.042, side * 0.13, 0.54),
            v(1.056, side * 0.152, 0.43),
            v(1.046, side * 0.16, 0.3),
            v(1.012, side * 0.163, 0.215),
            v(0.94, side * 0.166, 0.182),
            v(0.8, side * 0.168, 0.178),
            v(0.65, side * 0.172, 0.19),
            v(0.53, side * 0.177, 0.226),
            v(0.42, side * 0.181, 0.262),
            v(0.3, side * 0.184, 0.284),
            v(0.235, side * 0.185, 0.289),
        ]
        rig.add(sweep(header, 0.0205, "chrome", segments=10, per=2))
        start = v(0.245, side * 0.185, 0.289)
        end = v(-0.405, side * 0.19, 0.328)
        rig.add(muffler(start, end, [(0.0, 0.0215), (0.035, 0.0225), (0.05, 0.03), (0.15, 0.053), (0.165, 0.054), (0.88, 0.054), (0.895, 0.053), (0.975, 0.036), (1.0, 0.024)], "chrome", end_cap="polished", segments=22, per=1))
        direction = (end - start).normalized()
        rig.add(disc(end + direction * 0.001, direction, 0.017, 0.004, "engine_black", segments=12))
        rig.add(disc(start + direction * 0.012, direction, 0.0275, 0.016, "polished", segments=16, inner=0.018))
        rig.add(disc(start + direction * 0.105, direction, 0.0545, 0.008, "polished", segments=16, inner=0.045))
        rig.add(sweep([v(0.1, side * 0.15, 0.37), v(0.15, side * 0.14, 0.41), v(0.2, side * 0.13, 0.43)], 0.008, "chrome", per=2))
    rig.add(sweep([v(0.97, -0.16, 0.19), v(0.97, 0.16, 0.19)], 0.011, "chrome", per=1))


def build_fork(rig, steer):
    top_z = 0.965
    low_z = 0.78
    d = steer.direction
    for side in (-1, 1):
        y = side * 0.1
        axle = rig.front_axle + v(0, y, 0)
        slider_top = axle + d * 0.29
        rig.add(revolve([(0.0, -0.03), (0.022, -0.03), (0.03, -0.008), (0.031, 0.05), (0.03, 0.27), (0.027, 0.29), (0.0, 0.29)], "polished", origin=axle, axis=d, segments=14, per=1))
        rig.add(rod(axle + v(0, 0, 0), axle + v(0, side * 0.03, 0), 0.012, "polished", segments=10))
        rig.add(revolve([(0.022, 0.0), (0.029, 0.0), (0.026, 0.012), (0.0215, 0.016)], "rubber", origin=slider_top, axis=d, segments=14))
        rig.add(rod(slider_top, slider_top + d * 0.03, 0.0215, "chrome", segments=14))
        shroud_low = slider_top + d * 0.028
        shroud_top = steer.leg(top_z) + v(0, y, 0)
        span = (shroud_top - shroud_low).length
        rig.add(revolve([(0.0, 0.0), (0.03, 0.0), (0.033, 0.012), (0.033, span - 0.01), (0.031, span), (0.0, span)], "body", origin=shroud_low, axis=d, segments=16, per=1))
    for z, material, t in ((top_z, "polished", 0.026), (low_z, "body", 0.03)):
        centre = steer.leg(z).lerp(steer.at_height(z), 0.5)
        rig.add(triple_clamp(centre, d, 0.1, material, thickness=t, radius=0.034, stem=0.03))
    rig.add(caliper(rig.front_axle, 0.16, -0.078, angle=152, span=0.085, height=0.05, width=0.05, material="caliper_black"))
    rig.add(rod(rig.front_axle + v(0, -0.14, 0), rig.front_axle + v(0, 0.14, 0), 0.009, "polished", segments=8))
    return steer.leg(top_z).lerp(steer.at_height(top_z), 0.5)


def fender_rows(path, axle, width, valance, crown, per, round_crown=False):
    dense = catmull([vec3 for vec3 in path], per)
    half = width / 2
    if round_crown:
        columns = [(-half * 0.975, -valance), (-half * 0.99, -valance * 0.5)]
        columns += [(-half * math.cos(math.radians(a)), crown * math.sin(math.radians(a))) for a in (0, 18, 36, 54, 72)]
        columns.append((0.0, crown))
    else:
        columns = [(-half, -valance), (-half, -valance * 0.6), (-half + 0.003, -0.014), (-half * 0.85, 0.003), (-half * 0.55, crown * 0.75), (-half * 0.25, crown * 0.96), (0.0, crown)]
    columns = columns + [(-y, r) for y, r in reversed(columns[:-1])]
    grid = []
    count = len(dense)
    for i, p in enumerate(dense):
        a = dense[max(i - 1, 0)]
        b = dense[min(i + 1, count - 1)]
        tangent = Vector((b.x - a.x, b.z - a.z)).normalized()
        normal = Vector((-tangent.y, tangent.x))
        if normal.dot(Vector((p.x - axle.x, p.z - axle.z))) < 0:
            normal = -normal
        grid.append([v(p.x + normal.x * dr, y, p.z + normal.y * dr) for y, dr in columns])
    return grid, dense


def arc_points(axle, radius, a0, a1, count):
    return [v(axle.x + math.cos(math.radians(a0 + (a1 - a0) * k / (count - 1))) * radius(a0 + (a1 - a0) * k / (count - 1)), 0, axle.z + math.sin(math.radians(a0 + (a1 - a0) * k / (count - 1))) * radius(a0 + (a1 - a0) * k / (count - 1))) for k in range(count)]


def build_fenders(rig):
    fa = rig.front_axle
    front_path = arc_points(fa, lambda a: interp([(50, 0.342), (90, 0.336), (140, 0.338), (168, 0.345)], a), 50, 168, 10)
    grid, dense = fender_rows(front_path, fa, 0.15, 0.06, 0.012, 2)
    rig.add(shell(grid, 0.0035, "body"))
    for side in (-1, 1):
        rig.add(sweep([fa + v(-0.29, side * 0.08, 0.02), fa + v(-0.15, side * 0.09, 0.012), fa + v(0.0, side * 0.1, 0.0)], 0.0065, "body", segments=6, per=2))
        rig.add(sweep([fa + v(-0.22, side * 0.08, 0.225), fa + v(-0.12, side * 0.095, 0.2), fa + v(-0.075, side * 0.1, 0.17)], 0.006, "body", segments=6, per=2))
    rig.add(rod(fa + v(-0.16, -0.1, 0.325), fa + v(-0.16, 0.1, 0.325), 0.012, "body", segments=8))
    ra = rig.rear_axle
    rear_path = arc_points(ra, lambda a: interp([(46, 0.39), (70, 0.392), (90, 0.398), (112, 0.41), (130, 0.43), (144, 0.455)], a), 46, 144, 11)
    grid, dense = fender_rows(rear_path, ra, 0.2, 0.078, 0.05, 2, round_crown=True)
    rig.add(shell(grid, 0.004, "body"))
    return dense


def build_tail(rig):
    housing = v(-0.405, 0, 0.695)
    rig.add(revolve([(0.0, 0.11), (0.03, 0.108), (0.046, 0.092), (0.052, 0.045), (0.053, 0.0), (0.0, 0.0)], "engine_black", origin=housing, axis=(1, 0, 0), segments=22, per=1))
    rig.add(revolve([(0.044, 0.0), (0.056, 0.0), (0.058, -0.006), (0.054, -0.013), (0.044, -0.011)], "chrome", origin=housing, axis=(1, 0, 0), segments=24))
    rig.taillight(lamp_lens(housing - v(0.004, 0, 0), (-1, 0, 0), 0.045, "lens_tail", depth=0.016, segments=22))
    rig.add(plate([(-0.03, 0.0), (0.03, 0.0), (0.026, 0.13), (-0.026, 0.13)], "engine_black", origin=v(-0.392, 0.0, 0.52), u=(0, 1, 0), w=(0.16, 0, 1), depth=0.01, round=0.003))
    holder = [(-0.105, 0.0), (0.105, 0.0), (0.105, 0.115), (-0.105, 0.115)]
    rig.add(plate(holder, "engine_black", origin=v(-0.395, 0.0, 0.452), u=(0, 1, 0), w=(0.22, 0, 1), depth=0.012, round=0.004))
    rig.add(plate([(-0.095, 0.006), (0.095, 0.006), (0.095, 0.109), (-0.095, 0.109)], "trim_black", origin=v(-0.398, 0.0, 0.452), u=(0, 1, 0), w=(0.22, 0, 1), depth=0.004))
    reflector = v(-0.41, 0, 0.47)
    rig.add(disc(reflector + v(-0.004, 0, 0), (1, 0, 0), 0.027, 0.006, "lens_tail", segments=16))
    rig.add(disc(reflector, (1, 0, 0), 0.031, 0.006, "chrome", segments=16))
    for side in (-1, 1):
        base = v(-0.338, side * 0.098, 0.612)
        tip = base + v(-0.012, side * 0.05, 0.0)
        rig.add(rod(base, tip, 0.0065, "chrome", segments=8))
        rig.add(revolve([(0.0, 0.026), (0.012, 0.024), (0.0175, 0.012), (0.0185, 0.0), (0.0, 0.0)], "chrome", origin=tip, axis=(1, 0, 0), segments=12, per=1))
        rig.add(lamp_lens(tip, (-1, 0, 0), 0.0182, "lens_amber", depth=0.014, segments=14))


def build_rear(rig):
    pivot = v(0.535, 0, 0.4)
    ra = rig.rear_axle
    for side in (-1, 1):
        y = side * 0.11
        rig.add(loft_path([v(pivot.x, y, pivot.z), v(0.3, y, 0.372), v(ra.x + 0.03, y, ra.z + 0.003), v(ra.x - 0.035, y, ra.z)], rounded_rect(0.026, 0.05, 0.011, 16), "body", per=3, up=UP))
        rig.add(rod(ra + v(-0.04, y, 0), ra + v(0.0, y + side * 0.014, 0), 0.012, "polished", segments=8))
        lower = v(0.065, side * 0.13, 0.362)
        upper = v(0.172, side * 0.13, 0.662)
        rig.add(shock(lower, upper, body_r=0.019, spring_r=0.027, wire_r=0.0055, coils=6, spring=(0.14, 0.7), body="chrome", spring_material="chrome", rod_material="chrome", eye="engine_black"))
    rig.add(rod(v(pivot.x, -0.125, pivot.z), v(pivot.x, 0.125, pivot.z), 0.014, "polished", segments=10))
    rig.add(sweep([v(0.42, -0.11, 0.392), v(0.42, 0.11, 0.392)], 0.016, "body", per=1))
    rig.add(chain_band(ra + v(0, 0.082, 0), 0.1, v(0.585, 0.082, 0.345), 0.042, 0.082))
    rig.add(loft_path([v(0.5, 0.082, 0.455), v(0.3, 0.085, 0.47), v(0.1, 0.088, 0.45)], rounded_rect(0.012, 0.05, 0.005, 12), "engine_black", per=3, up=UP))
    rig.add(caliper(ra, 0.15, -0.08, angle=115, span=0.07, height=0.042, width=0.045, material="caliper_black"))


def chain_band(rear, rear_radius, front, front_radius, y):
    loop = resample(chain_path(rear, rear_radius, front, front_radius), 44, loop=True, smooth=False)
    rings = []
    count = len(loop)
    for i, p in enumerate(loop):
        q = loop[(i + 1) % count]
        o = loop[i - 1]
        t = (q - o).normalized()
        n = Vector((-t.y, t.x))
        rings.append(ring(Vector((p.x, y, p.y)), LEFT, Vector((n.x, 0, n.y)), rounded_rect(0.019, 0.011, 0.003, 6)))
    return loft(rings, "chain", caps=False, loop=True)


def build_lamps(rig, steer):
    centre = v(1.3, 0, 0.945)
    facing = Vector((1, 0, -0.02)).normalized()
    stations = [
        (1.13, 0.965, 0.06, 0.055, 0.06),
        (1.16, 0.962, 0.1, 0.082, 0.085),
        (1.21, 0.955, 0.116, 0.094, 0.094),
        (1.26, 0.952, 0.11, 0.098, 0.09),
        (1.292, 0.95, 0.098, 0.097, 0.086),
    ]
    rings = [ring(v(x, 0, z), LEFT, UP, split_profile(h, u, dn, n_top=2.4, n_bottom=2.2, count=28)) for x, z, h, u, dn in stations]
    rig.add(loft(rings, "body", along=2))
    rig.add(revolve([(0.0, -0.028), (0.09, -0.028), (0.098, -0.016), (0.1, 0.0), (0.101, 0.022), (0.098, 0.03), (0.092, 0.031), (0.089, 0.024), (0.089, 0.008), (0.07, -0.004), (0.045, -0.014), (0.02, -0.019), (0.0, -0.02)], ["polished"] * 8 + [REFLECTOR] * 4, origin=centre, axis=facing, segments=28, per=1))
    up = facing.cross(LEFT).normalized()
    for dz, r in ((0.042, 0.03), (-0.042, 0.03)):
        cup = centre + up * dz - facing * 0.004
        rig.add(revolve([(0.0, -0.012), (r, 0.004), (r + 0.004, 0.006), (r + 0.004, 0.0), (0.0, -0.016)], "polished", origin=cup, axis=facing, segments=20, per=1))
        rig.headlight(lamp_lens(cup + facing * 0.002, facing, 0.011, LED, depth=0.006, segments=12))
        for k in range(5):
            a = math.pi * (0.15 + 0.7 * k / 4) * (1 if dz > 0 else -1)
            spot = cup + facing * 0.004 + LEFT * math.cos(a) * r * 0.72 + up * math.sin(a) * r * 0.72
            rig.headlight(dot(spot, facing, 0.0042, LED, sides=6))
    bar = centre + facing * 0.006
    rig.add(plate([(-0.086, -0.007), (0.086, -0.007), (0.086, 0.007), (-0.086, 0.007)], "polished", origin=bar + facing * 0.006, u=LEFT, w=up, depth=0.012, round=0.003))
    rig.add(disc(bar + facing * 0.004, facing, 0.022, 0.01, "polished", segments=20, inner=0.0))
    rig.add(disc(bar + facing * 0.0095, facing, 0.014, 0.002, REFLECTOR, segments=16))
    visor = []
    for k in range(13):
        a = math.radians(34 + 112 * k / 12)
        radial = v(0, math.cos(a), math.sin(a))
        reach = 0.002 + 0.042 * math.sin(a) ** 4
        base = centre + facing * 0.024 + radial * 0.1015
        profile = [(-0.006, 0.0), (reach, 0.003), (reach + 0.002, 0.0045), (reach, 0.006), (-0.006, 0.004)]
        visor.append(ring(base, FORWARD, radial, outline([Vector(p) for p in profile], 10, True)))
    rig.add(loft(visor, "polished"))
    for side in (-1, 1):
        pilot = v(1.258, side * 0.11, 1.006)
        rig.add(revolve([(0.0, -0.04), (0.02, -0.036), (0.026, -0.016), (0.027, 0.0), (0.0, 0.0)], "body", origin=pilot, axis=(1, 0, 0), segments=12, per=1))
        rig.add(disc(pilot + v(0.003, 0, 0), (1, 0, 0), 0.025, 0.006, "polished", segments=12, inner=0.017))
        rig.add(disc(pilot + v(-0.001, 0, 0), (1, 0, 0), 0.0175, 0.003, REFLECTOR, segments=12))
        rig.headlight(lamp_lens(pilot + v(0.001, 0, 0), (1, 0, 0), 0.017, "lens_clear", depth=0.008, segments=12))
        hood = []
        for k in range(9):
            a = math.radians(10 + 160 * k / 8)
            radial = v(0, math.cos(a), math.sin(a))
            reach = 0.006 + 0.022 * math.sin(a) ** 1.5
            base = pilot + radial * 0.026
            profile = [(-0.012, 0.0), (reach, 0.001), (reach + 0.002, 0.003), (reach, 0.005), (-0.012, 0.005)]
            hood.append(ring(base, FORWARD, radial, outline([Vector(p) for p in profile], 10, True)))
        rig.add(loft(hood, "body"))
        stalk = steer.leg(0.84) + v(0.0, side * 0.13, 0)
        rig.add(indicator(stalk, stalk + v(0.035, side * 0.075, 0.0), radius=0.02, material="lens_amber", stalk="chrome"))
    rig.add(plate([(-0.072, 0.0), (0.072, 0.0), (0.068, 0.085), (-0.068, 0.085)], "body", origin=v(1.262, 0, 0.785), u=(0, 1, 0), w=(0.12, 0, 1), depth=0.07, round=0.008))
    tilt = Vector((0.12, 0, 1)).normalized()
    face = Vector((1, 0, -0.12)).normalized()

    def plate_letter(u, w, lift):
        return v(1.262, u, 0.785) + tilt * (0.042 + w) + face * (0.0008 + lift)

    def plate_out(p):
        return face

    rig.add(lettering("ROYAL ENFIELD", 0.1, GOLD, plate_letter, plate_out, spacing=1.05))


def build_cockpit(rig, steer, clamp):
    d = steer.direction
    mount = clamp + d * 0.035
    for side in (-1, 1):
        rig.add(rod(clamp + v(-0.01, side * 0.04, 0.0), mount + v(-0.01, side * 0.04, 0.02), 0.013, "chrome", segments=10))
    bar = [
        v(0.965, -0.44, 1.078),
        v(0.968, -0.36, 1.078),
        v(0.985, -0.29, 1.074),
        v(1.035, -0.22, 1.068),
        v(mount.x - 0.012, -0.12, mount.z + 0.026),
        v(mount.x, 0.0, mount.z + 0.024),
        v(mount.x - 0.012, 0.12, mount.z + 0.026),
        v(1.035, 0.22, 1.068),
        v(0.985, 0.29, 1.074),
        v(0.968, 0.36, 1.078),
        v(0.965, 0.44, 1.078),
    ]
    rig.add(sweep(bar[1:-1], 0.0112, "chrome", segments=10, per=3))
    rig.add(rod(mount + v(-0.005, -0.03, 0.024), mount + v(-0.005, 0.03, 0.024), 0.02, "chrome", segments=10))
    grips = []
    for side in (-1, 1):
        inner = v(0.968, side * 0.315, 1.077)
        outer = v(0.965, side * 0.435, 1.078)
        rig.add(grip(inner, outer, radius=0.0175, material=GRIP, end="chrome"))
        grips.append(inner.lerp(outer, 0.45))
        cube = v(0.975, side * 0.29, 1.075)
        rig.add(rounded_box(cube, 0.045, 0.04, 0.045, "engine_black"))
        rig.add(lever(cube + v(0.025, side * 0.012, 0.0), cube + v(0.025, side * 0.17, -0.015), material="polished", width=0.012))
        stem = cube + v(0.0, side * -0.012, 0.022)
        head = v(0.98, side * 0.345, 1.275)
        rig.add(round_mirror(stem, head, 0.046, Vector((-1, 0, 0.1))))
    reservoir = v(1.0, -0.215, 1.115)
    rig.add(rod(reservoir - v(0, 0, 0.022), reservoir + v(0, 0, 0.02), 0.019, "engine_black", segments=12))
    rig.add(disc(reservoir + v(0, 0, 0.022), (0, 0, 1), 0.02, 0.006, "polished", segments=12))
    rig.add(sweep([rig.front_axle + v(-0.13, -0.11, 0.08), rig.front_axle + v(-0.1, -0.135, 0.3), steer.leg(0.82) + v(0.03, -0.14, 0.0), steer.leg(0.95) + v(0.0, -0.16, 0.06), reservoir + v(0.03, 0.0, -0.03)], 0.0045, "rubber", segments=5))
    for side in (-1, 1):
        rig.add(sweep([v(0.98, side * 0.27, 1.07), v(1.06, side * 0.2, 1.0), v(1.12, side * 0.12, 0.92), v(1.12, side * 0.07, 0.86)], 0.0042, "rubber", segments=5, per=3))
    pod = v(1.212, 0, 1.058)
    face = Vector((-0.45, 0, 0.89)).normalized()
    near = Vector((-0.89, 0, -0.45)).normalized()
    rig.add(revolve([(0.0, -0.06), (0.04, -0.057), (0.05, -0.03), (0.052, 0.0), (0.0, 0.0)], "polished", origin=pod, axis=face, segments=20, per=1))
    rig.add(revolve([(0.045, 0.0), (0.055, 0.0), (0.056, 0.009), (0.052, 0.014), (0.046, 0.012)], "chrome", origin=pod, axis=face, segments=20, per=1))
    rig.add(disc(pod + face * 0.004, face, 0.047, 0.003, "gauge", segments=20))
    rig.add(disc(pod + face * 0.0062, face, 0.039, 0.0012, CREAM, segments=20, inner=0.035))
    for k in range(9):
        a = math.radians(-135 + 270 * k / 8)
        tick = pod + face * 0.0062 - near * math.cos(a) * 0.031 + LEFT * math.sin(a) * 0.031
        rig.add(dot(tick, face, 0.0022, CREAM, sides=4))
    rig.add(plate([(-0.011, -0.006), (0.011, -0.006), (0.011, 0.006), (-0.011, 0.006)], LCD, origin=pod + face * 0.0045 + near * 0.017, u=LEFT, w=-near, depth=0.0025))
    rig.add(rod(pod + face * 0.006, pod + face * 0.006 - near * 0.026 + LEFT * 0.012, 0.0013, "lens_amber", segments=4))
    rig.add(disc(pod + face * 0.0068, face, 0.0045, 0.002, "chrome", segments=10))
    return grips


def rounded_box(centre, sx, sy, sz, material):
    rings = []
    for h in (-sz / 2, -sz / 2 + 0.006, sz / 2 - 0.006, sz / 2):
        shrink = 0.006 if abs(abs(h) - sz / 2) < 1e-9 else 0.0
        rings.append(ring(centre + v(0, 0, h), LEFT, v(1, 0, 0), rounded_rect(sy - shrink, sx - shrink, 0.008, 16)))
    return loft(rings, material)


def build_controls(rig):
    pegs = []
    for side in (-1, 1):
        peg = v(0.515, side * 0.205, 0.305)
        rig.add(sweep([peg - v(0, side * 0.1, 0), peg + v(0, side * 0.045, 0)], 0.016, "rubber", per=1, segments=10))
        rig.add(side_plate([(0.48, 0.28), (0.55, 0.29), (0.56, 0.36), (0.5, 0.37)], 0.1, side, 0.01, "body", round=0.003))
        rig.add(side_plate([(0.465, 0.292), (0.545, 0.282), (0.6, 0.318), (0.605, 0.36), (0.55, 0.385), (0.48, 0.37), (0.455, 0.33)], 0.138, side, 0.009, "body", round=0.003, count=16, smooth=True))
        rig.add(rod(v(0.58, side * 0.1, 0.35), v(0.58, side * 0.14, 0.35), 0.012, "body", segments=8))
        pegs.append(peg)
        p_peg = v(0.24, side * 0.19, 0.425)
        rig.add(sweep([p_peg - v(0, side * 0.035, 0), p_peg + v(0, side * 0.045, 0)], 0.012, "rubber", per=1, segments=8))
    rig.add(disc(v(0.53, -0.152, 0.318), (0, 1, 0), 0.016, 0.012, "polished", segments=12))
    rig.add(sweep([v(0.53, -0.158, 0.318), v(0.6, -0.17, 0.3), v(0.665, -0.178, 0.278)], [0.0095, 0.008, 0.008], "polished", per=2, segments=8))
    rig.add(plate([(-0.022, -0.012), (0.022, -0.012), (0.022, 0.012), (-0.022, 0.012)], "rubber", origin=v(0.678, -0.215, 0.282), u=(1, 0, -0.15), w=(0, 1, 0), depth=0.018, round=0.004))
    rig.add(rod(v(0.665, -0.178, 0.278), v(0.67, -0.215, 0.28), 0.008, "polished", segments=8))
    rig.add(rod(v(0.48, -0.15, 0.335), v(0.48, -0.15, 0.4), 0.011, "engine_black", segments=10))
    rig.add(rod(v(0.48, -0.15, 0.335), v(0.545, -0.155, 0.325), 0.004, "polished", segments=6))
    shaft = v(0.585, 0.158, 0.375)
    rig.add(disc(shaft, (0, 1, 0), 0.013, 0.014, "polished", segments=12))
    rig.add(sweep([shaft + v(0, 0.006, 0), v(0.65, 0.17, 0.35), v(0.705, 0.18, 0.325)], [0.0085, 0.0075, 0.007], "polished", per=2, segments=8))
    rig.add(rod(v(0.705, 0.175, 0.325), v(0.705, 0.235, 0.325), 0.011, "rubber", segments=8))
    rig.add(rod(shaft + v(-0.01, 0.004, -0.01), v(0.53, 0.16, 0.33), 0.0045, "polished", segments=6))
    return pegs


def build_stands(rig):
    for side in (-1, 1):
        rig.add(sweep([v(0.605, side * 0.1, 0.198), v(0.53, side * 0.11, 0.17), v(0.44, side * 0.12, 0.145), v(0.37, side * 0.128, 0.138)], 0.0115, "alloy", segments=8, per=3))
        rig.add(plate([(-0.03, -0.012), (0.03, -0.012), (0.03, 0.012), (-0.03, 0.012)], "alloy", origin=v(0.36, side * 0.128, 0.134), u=(1, 0, 0), w=(0, 1, 0), depth=0.008, round=0.002))
        rig.add(side_plate([(0.59, 0.18), (0.63, 0.19), (0.63, 0.23), (0.6, 0.235)], 0.096, side, 0.008, "alloy", round=0.002))
    rig.add(rod(v(0.605, -0.105, 0.198), v(0.605, 0.105, 0.198), 0.012, "alloy", segments=10))
    rig.add(sweep([v(0.47, -0.117, 0.152), v(0.45, 0.0, 0.146), v(0.47, 0.117, 0.152)], 0.009, "alloy", segments=8, per=3))
    rig.add(sweep([v(0.44, 0.12, 0.145), v(0.42, 0.16, 0.16), v(0.41, 0.19, 0.175)], 0.007, "alloy", segments=8, per=2))
    rig.add(rod(v(0.41, 0.185, 0.175), v(0.41, 0.215, 0.177), 0.01, "rubber", segments=8))
    rig.add(rod(v(0.58, 0.07, 0.205), v(0.5, 0.115, 0.165), 0.004, "steel", segments=6))
    stand = [v(0.575, 0.118, 0.215), v(0.48, 0.135, 0.212), v(0.37, 0.152, 0.222), v(0.31, 0.16, 0.232)]
    rig.add(disc(stand[0], (0, 1, 0), 0.018, 0.012, "engine_black", segments=12))
    rig.add(sweep(stand, [0.012, 0.011, 0.01, 0.009], "engine_black", segments=8, per=3))
    rig.add(plate([(-0.022, -0.014), (0.022, -0.014), (0.022, 0.014), (-0.022, 0.014)], "engine_black", origin=v(0.3, 0.162, 0.226), u=(1, 0, 0.12), w=(0, 1, 0), depth=0.006, round=0.002))
    rig.add(rod(v(0.52, 0.128, 0.213), v(0.515, 0.17, 0.205), 0.005, "engine_black", segments=6))


def round_mirror(base, head, radius, facing):
    facing = facing.normalized()
    bm = sweep([base, base + v(0.002, (head.y - base.y) * 0.25, 0.05), base.lerp(head, 0.6) + v(0.0, 0.0, 0.01), head - facing * 0.012], 0.0062, "polished", segments=8, per=3)
    merge(bm, revolve([(0.0, -0.02), (radius * 0.75, -0.018), (radius * 0.97, -0.008), (radius * 1.02, 0.0), (radius * 1.03, 0.004), (radius * 0.96, 0.006), (0.0, 0.006)], "polished", origin=head, axis=-facing, segments=16, per=1))
    merge(bm, disc(head + facing * 0.006, facing, radius * 0.94, 0.0016, "mirror", segments=16))
    return bm


def front_carrier(rig, offset):
    fa = rig.front_axle
    y = -offset
    points = []
    arms = 6
    for k in range(arms * 4):
        t = 2 * math.pi * k / (arms * 4)
        phase = k % 4
        r = 0.094 if phase in (0, 1) else 0.062
        points.append((math.cos(t - math.pi / (arms * 4)) * r, math.sin(t - math.pi / (arms * 4)) * r))
    bm = plate(points, HUB, origin=fa + v(0, y - 0.0035, 0), u=FORWARD, w=UP, depth=0.007, count=arms * 10, smooth=True)
    merge(bm, revolve([(0.04, -0.006), (0.064, -0.006), (0.064, 0.006), (0.04, 0.006)], HUB, origin=fa + v(0, y, 0), axis=LEFT, segments=18, per=1, close=True))
    for k in range(arms):
        t = 2 * math.pi * k / arms
        merge(bm, dot(fa + v(math.cos(t) * 0.077, y - 0.0042, math.sin(t) * 0.077), (0, -1, 0), 0.0072, SPOKE, sides=10))
        spot = fa + v(math.cos(t) * 0.104, y, math.sin(t) * 0.104)
        merge(bm, plate([(-0.011, -0.008), (0.011, -0.008), (0.011, 0.008), (-0.011, 0.008)], "alloy", origin=spot + v(0, -0.0024, 0), u=v(-math.sin(t), 0, math.cos(t)), w=v(math.cos(t), 0, math.sin(t)), depth=0.0048))
        merge(bm, disc(spot + v(0, -0.004, 0), (0, 1, 0), 0.0065, 0.009, "polished", segments=8))
    rig.add(bm, "Wheel_F")


def build():
    rig = Rig(
        WHEELBASE,
        front=dict(
            rim=19,
            width=0.1,
            aspect=0.9,
            kind="laced",
            rim_metal=RIM,
            spoke_metal=SPOKE,
            hub_metal=HUB,
            spokes=40,
            cross=3,
            flange=0.058,
            hub_radius=0.05,
            hub_width=0.055,
            crown=0.58,
            segments=32,
            rotors=[{"side": -1, "radius": 0.16, "inner": 0.113, "offset": 0.075, "holes": 36, "carrier": None, "material": "alloy"}],
        ),
        rear=dict(
            rim=18,
            width=0.14,
            aspect=0.7,
            kind="laced",
            rim_metal=RIM,
            spoke_metal=SPOKE,
            hub_metal=HUB,
            spokes=40,
            cross=3,
            flange=0.062,
            hub_width=0.062,
            crown=0.5,
            segments=32,
            rotors=[{"side": -1, "radius": 0.15, "inner": 0.1, "offset": 0.082, "holes": 30, "carrier": HUB, "hub_radius": 0.05, "bolts": 5}],
            sprocket_spec={"side": 1, "teeth": 46, "radius": 0.1, "offset": 0.082},
        ),
        name="classic650",
    )
    offset = rig.front_radius * math.sin(math.radians(RAKE)) - TRAIL * math.cos(math.radians(RAKE))
    steer = rig.steering(RAKE, offset)
    build_frame(rig, steer)
    build_tank(rig)
    seat = build_seat(rig)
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
    build_stands(rig)
    front_carrier(rig, 0.075)
    rig.rider(seat, grips, pegs, outfit="classic", helmet="open")
    return rig
