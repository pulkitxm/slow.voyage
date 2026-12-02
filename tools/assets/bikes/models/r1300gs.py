import math

from mathutils import Matrix, Vector

from bikekit import (
    LEFT,
    UP,
    Rig,
    box,
    caliper,
    cover,
    disc,
    ellipse,
    extrude_outline,
    fork_leg,
    grip,
    lever,
    loft,
    loft_path,
    loft_x,
    plate,
    register_material,
    revolve,
    ring,
    rod,
    rounded_rect,
    shell,
    shock,
    slot,
    sweep,
    v,
)

PAINT = "#e6e6e2"

register_material("r1300gs_black", "#161718", roughness=0.55, metallic=0.05)
register_material("r1300gs_gloss", "#0d0e0f", roughness=0.18, metallic=0.35)
register_material("r1300gs_frame", "#1b1c1e", roughness=0.4, metallic=0.4)
register_material("r1300gs_silver", "#b9bdc0", roughness=0.32, metallic=0.75)
register_material("r1300gs_shroud", "#9da2a6", roughness=0.6, metallic=0.0)
register_material("r1300gs_emboss", "#9ea3a7", roughness=0.45, metallic=0.6)
register_material("r1300gs_engine", "#a4a9ad", roughness=0.36, metallic=0.8)
register_material("r1300gs_engine_dark", "#3b3e41", roughness=0.45, metallic=0.6)
register_material("r1300gs_header", "#a17c45", roughness=0.28, metallic=0.9)
register_material("r1300gs_can", "#c3c6c8", roughness=0.3, metallic=0.95)
register_material("r1300gs_blue", "#4a8fd8", roughness=0.4, metallic=0.05)
register_material("r1300gs_blue_mid", "#3a76c4", roughness=0.4, metallic=0.05)
register_material("r1300gs_blue_dark", "#2a5db0", roughness=0.4, metallic=0.05)
register_material("r1300gs_screen", "#686f75", roughness=0.1, metallic=0.2)
register_material("r1300gs_seat", "#1e1f20", roughness=0.75, metallic=0.0)
register_material("r1300gs_seat_top", "#3a3c3e", roughness=0.8, metallic=0.0)
register_material("r1300gs_caliper", "#b0b4b7", roughness=0.3, metallic=0.8)
register_material("r1300gs_rotor", "#9a9ea1", roughness=0.38, metallic=0.85)
register_material("r1300gs_white", "#f2f2ee", roughness=0.4, metallic=0.0)
register_material("r1300gs_red", "#d0281f", roughness=0.4, metallic=0.0)
register_material("r1300gs_led", "#f4f6f2", roughness=0.1, metallic=0.1)
register_material("r1300gs_core", "#0b0c0d", roughness=0.85, metallic=0.1)

WHEELBASE = 1.518
RAKE = 26.2
OFFSET = 0.043
BODY_WHITE = "body"

LAMP = Vector((1.562, 0.0, 0.98))
LAMP_TILT = math.radians(20)


def beak_top(x):
    return 1.08 - 0.4175 * (x - 1.15)


COVER = [
    (0.56, 0.965, 0.905, 0.115, 0.05, 0.035, 0.035),
    (0.64, 0.995, 0.885, 0.165, 0.06, 0.08, 0.075),
    (0.76, 1.028, 0.875, 0.2, 0.075, 0.07, 0.07),
    (0.9, 1.052, 0.88, 0.212, 0.1, 0.03, 0.03),
    (1.04, 1.07, 0.895, 0.215, 0.11, 0.03, 0.03),
    (1.15, 1.08, 0.91, 0.21, 0.11, 0.03, 0.03),
    (1.22, beak_top(1.22), 0.94, 0.195, 0.1, 0.022, 0.025),
    (1.32, beak_top(1.32), 0.935, 0.178, 0.09, 0.018, 0.022),
    (1.42, beak_top(1.42), 0.91, 0.16, 0.08, 0.014, 0.02),
    (1.52, beak_top(1.52), 0.877, 0.142, 0.07, 0.012, 0.018),
    (1.6, beak_top(1.6), 0.851, 0.118, 0.06, 0.01, 0.016),
    (1.665, beak_top(1.665), 0.83, 0.045, 0.02, 0.008, 0.01),
]


def cover_width(x):
    rows = COVER
    if x <= rows[0][0]:
        return rows[0][3]
    for a, b in zip(rows, rows[1:]):
        if a[0] <= x <= b[0]:
            f = (x - a[0]) / (b[0] - a[0])
            return a[3] + (b[3] - a[3]) * f
    return rows[-1][3]


def cover_profile(top, bottom, half, flat, crease, chamfer):
    lower = min(0.025, 0.3 * (top - bottom))
    inset = min(0.012, half * 0.2)
    return [
        (half - inset, bottom),
        (half, bottom + lower),
        (half, top - crease),
        (half - chamfer, top - 0.006),
        (flat, top),
        (-flat, top),
        (-(half - chamfer), top - 0.006),
        (-half, top - crease),
        (-half, bottom + lower),
        (-(half - inset), bottom),
    ]


def paint_faces(bm, chooser):
    bm.normal_update()
    for face in bm.faces:
        name = chooser(face.calc_center_median(), face.normal)
        if name:
            face.material_index = slot(name)
    return bm


def lamp_frame():
    normal = Vector((math.cos(LAMP_TILT), 0, math.sin(LAMP_TILT)))
    up = Vector((-math.sin(LAMP_TILT), 0, math.cos(LAMP_TILT)))
    return normal, up


def lamp_point(s, t, d=0.0):
    normal, up = lamp_frame()
    return LAMP + LEFT * s + up * t + normal * d


GLYPHS = {
    "G": [
        ("r1300gs_blue", [(0.22, 1.0), (1.0, 1.0), (1.0, 0.8), (0.3, 0.8), (0.22, 0.72), (0.22, 0.28), (0.3, 0.2), (0.78, 0.2), (0.78, 0.36), (0.5, 0.36), (0.5, 0.54), (1.0, 0.54), (1.0, 0.0), (0.22, 0.0), (0.0, 0.22), (0.0, 0.78)]),
    ],
    "S": [
        ("r1300gs_blue_mid", [(0.0, 0.48), (0.22, 0.48), (0.22, 0.78), (1.0, 0.78), (1.0, 1.0), (0.14, 1.0), (0.0, 0.86)]),
        ("r1300gs_blue_dark", [(0.3, 0.4), (0.72, 0.4), (0.72, 0.6), (0.3, 0.6)]),
        ("r1300gs_blue_dark", [(0.0, 0.0), (0.86, 0.0), (1.0, 0.14), (1.0, 0.52), (0.78, 0.52), (0.78, 0.22), (0.0, 0.22)]),
    ],
}


def wordmark(left, base, width, height, gap, slant=0.25, mono=None):
    out = []
    for k, letter in enumerate("GS"):
        x0 = left + k * (width + gap)
        for material, points in GLYPHS[letter]:
            shape = [(x0 + (px + slant * pz) * width, base + pz * height) for px, pz in points]
            out.append((mono or material, shape))
    return out


def flipped(points, centre):
    return [(2 * centre - x, z) for x, z in points]


def side_decal(rig, shape, material, y, centre, depth=0.002):
    rig.add(plate(shape, material, origin=(0, -y, 0), u=(1, 0, 0), w=(0, 0, 1), depth=-depth))
    rig.add(plate(flipped(shape, centre), material, origin=(0, y, 0), u=(1, 0, 0), w=(0, 0, 1), depth=depth))


def wheels():
    front = dict(
        rim=19,
        width=0.12,
        aspect=0.7,
        kind="cast",
        rim_width=0.076,
        rim_metal="r1300gs_gloss",
        rim_lip="r1300gs_silver",
        crown=0.6,
        spokes=5,
        shape="y",
        split=0.16,
        curve=0.22,
        fork=0.38,
        root=0.024,
        tip=0.0105,
        thickness=0.016,
        hub_radius=0.05,
        hub_width=0.055,
        segments=48,
        rotors=[
            {"side": 1, "radius": 0.155, "inner": 0.121, "offset": 0.072, "holes": 24, "carrier": "r1300gs_gloss", "bolts": 6, "material": "r1300gs_rotor", "hub_radius": 0.05},
            {"side": -1, "radius": 0.155, "inner": 0.121, "offset": 0.072, "holes": 24, "carrier": "r1300gs_gloss", "bolts": 6, "material": "r1300gs_rotor", "hub_radius": 0.05},
        ],
    )
    bolts = []
    for k in range(5):
        t = 2 * math.pi * k / 5 + 0.3
        bolts.append(disc(v(math.cos(t) * 0.042, -0.085, math.sin(t) * 0.042), LEFT, 0.009, 0.016, "r1300gs_caliper", segments=8))
    bolts.append(disc(v(0, -0.08, 0), LEFT, 0.03, 0.012, "r1300gs_silver", segments=20, inner=0.018))
    rear = dict(
        rim=17,
        width=0.17,
        aspect=0.6,
        kind="cast",
        rim_width=0.114,
        rim_metal="r1300gs_gloss",
        rim_lip="r1300gs_silver",
        crown=0.55,
        spokes=5,
        shape="y",
        split=0.17,
        curve=0.22,
        fork=0.4,
        root=0.028,
        tip=0.012,
        thickness=0.018,
        hub_radius=0.062,
        hub_width=0.07,
        segments=48,
        rotors=[{"side": 1, "radius": 0.1425, "inner": 0.108, "offset": 0.085, "holes": 24, "carrier": None, "material": "r1300gs_rotor"}],
        extra=bolts,
    )
    return front, rear


def frame(rig, steer):
    head_low = steer.at_height(0.78)
    head_high = steer.at_height(1.02)
    rig.add(rod(head_low, head_high, 0.035, "r1300gs_frame", segments=14))
    spine = [(0.5, 0.62), (0.72, 0.68), (1.02, 0.64), (1.2, 0.7), (1.27, 0.82), (1.22, 0.92), (1.0, 0.86), (0.7, 0.84), (0.5, 0.8)]
    rig.add(extrude_outline(spine, -0.15, 0.15, "r1300gs_frame", round=0.02, count=36, smooth=True))
    panel = [(-0.03, 0.885), (0.2, 0.855), (0.42, 0.8), (0.55, 0.755), (0.59, 0.7), (0.57, 0.6), (0.52, 0.52), (0.44, 0.545), (0.3, 0.6), (0.12, 0.7), (-0.01, 0.79)]
    rig.add(extrude_outline(panel, 0.11, 0.148, "r1300gs_silver", round=0.006), mirror=True)
    for a, b in (((0.08, 0.83), (0.47, 0.6)), ((0.1, 0.72), (0.46, 0.75))):
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        n = Vector((-d.y, d.x)) * 0.008
        strip = [(a[0] + n.x, a[1] + n.y), (b[0] + n.x, b[1] + n.y), (b[0] - n.x, b[1] - n.y), (a[0] - n.x, a[1] - n.y)]
        rig.add(extrude_outline(strip, 0.147, 0.152, "r1300gs_emboss", round=0.002), mirror=True)
    rig.add(extrude_outline([(0.5, 0.78), (0.58, 0.75), (0.6, 0.7), (0.52, 0.72)], 0.147, 0.151, "r1300gs_black"), mirror=True)
    rig.add(rod(v(0.3, -0.13, 0.66), v(0.3, 0.13, 0.66), 0.012, "r1300gs_frame", segments=8))
    for side in (-1, 1):
        rig.add(sweep([v(0.27, side * 0.12, 0.66), v(0.29, side * 0.15, 0.55), v(0.34, side * 0.165, 0.45), v(0.45, side * 0.17, 0.38)], 0.012, "r1300gs_frame", segments=8, per=4))
    bracket = [(0.47, 0.3), (0.66, 0.31), (0.68, 0.42), (0.6, 0.52), (0.5, 0.5), (0.45, 0.4)]
    rig.add(extrude_outline(bracket, 0.15, 0.165, "r1300gs_frame", round=0.004, count=24, smooth=True), mirror=True)
    rig.add(rod(v(0.56, -0.17, 0.42), v(0.56, 0.17, 0.42), 0.02, "r1300gs_frame", segments=10))


def bodywork(rig):
    rings = [ring(v(x, 0, 0), LEFT, UP, cover_profile(top, bottom, half, flat, crease, chamfer)) for x, top, bottom, half, flat, crease, chamfer in COVER]
    bm = loft(rings, BODY_WHITE)

    def chooser(c, n):
        if n.z < -0.6:
            return "r1300gs_black"
        if c.x < 0.77 and n.z > 0.3 and abs(n.y) > 0.3:
            return "r1300gs_gloss"
        return None

    rig.add(paint_faces(bm, chooser))
    rig.add(disc(v(0.9, 0, 1.054), UP, 0.05, 0.008, "r1300gs_black", segments=20))
    rig.add(disc(v(0.9, 0, 1.06), UP, 0.036, 0.004, "r1300gs_silver", segments=20))
    upper = [(0.57, 0.912), (1.13, 0.918), (1.13, 0.72), (0.57, 0.86)]
    rig.add(extrude_outline(upper, 0.12, 0.192, "r1300gs_gloss", round=0.004), mirror=True)
    lower = [(0.57, 0.862), (1.12, 0.722), (1.12, 0.68), (0.9, 0.66), (0.72, 0.7), (0.58, 0.76)]
    rig.add(extrude_outline(lower, 0.12, 0.172, "r1300gs_black", round=0.004), mirror=True)
    tooth = [(1.0, 0.902), (1.12, 0.92), (1.1, 0.79)]
    rig.add(extrude_outline(tooth, 0.12, 0.2, BODY_WHITE, round=0.003), mirror=True)
    width, height, gap = 0.1, 0.088, 0.016
    left = 0.845
    marks = wordmark(left, 0.94, width, height, gap)
    centre = left + (2 * width + gap + 0.25 * width) / 2
    for material, shape in marks:
        cx = sum(p[0] for p in shape) / len(shape)
        side_decal(rig, shape, material, cover_width(cx) + 0.001, centre)
    roundel = v(1.1, 0, 0.995)
    y = cover_width(roundel.x) + 0.001
    for side in (-1, 1):
        base = v(roundel.x, side * y, roundel.z)
        normal = v(0, side, 0)
        rig.add(disc(base, normal, 0.03, 0.004, "r1300gs_black", segments=20))
        rig.add(disc(base + normal * 0.002, normal, 0.026, 0.002, "r1300gs_silver", segments=20))
        for k in range(4):
            a0 = math.pi / 2 * k
            pts = [(0.0, 0.0)] + [(math.cos(a0 + math.pi / 2 * j / 4) * 0.021, math.sin(a0 + math.pi / 2 * j / 4) * 0.021) for j in range(5)]
            rig.add(plate(pts, "r1300gs_blue" if k % 2 == 0 else "r1300gs_white", origin=base + normal * 0.003, u=(1, 0, 0), w=(0, 0, 1), depth=0.002 * side))


def cockpit(rig):
    back = lamp_point(0, 0.1, -0.035)
    low = lamp_point(0, -0.105, -0.035)
    cowl = [(1.2, 0.93), (1.2, 1.12), (1.32, 1.12), (1.43, 1.1), (back.x, back.z), (low.x, low.z), (1.45, 0.9), (1.3, 0.92)]
    rig.add(extrude_outline(cowl, -0.112, 0.112, "r1300gs_black", round=0.008))
    outer = [(0.112, -0.105), (0.112, 0.07), (0.082, 0.1), (-0.082, 0.1), (-0.112, 0.07), (-0.112, -0.105)]
    pocket = [(0.09, -0.088), (0.09, 0.052), (0.06, 0.082), (-0.06, 0.082), (-0.09, 0.052), (-0.09, -0.088)]
    rings = [
        [lamp_point(s, t, -0.045) for s, t in outer],
        [lamp_point(s, t, 0.0) for s, t in outer],
        [lamp_point(s * 1.0, t, 0.0) for s, t in pocket],
        [lamp_point(s * 0.97, t * 0.97, -0.03) for s, t in pocket],
    ]
    rig.add(loft(rings, ["r1300gs_black", "r1300gs_black", "r1300gs_gloss"], cap_material="r1300gs_gloss"))
    normal, up = lamp_frame()
    lens = plate(rounded_rect(0.046, 0.046, 0.008, 12), "lens_clear", origin=lamp_point(0, 0, -0.028), u=LEFT, w=up, depth=-0.012)
    rig.headlight(lens)
    rig.headlight(disc(lamp_point(0, 0, -0.014), normal, 0.016, 0.004, "lens_head", segments=16))
    for sy in (-1, 1):
        for sz in (-1, 1):
            path = [lamp_point(sy * s, sz * t, -0.02) for s, t in ((0.03, 0.022), (0.052, 0.036), (0.068, 0.052), (0.074, 0.066))]
            rig.headlight(sweep(path, 0.0085, "lens_head", segments=8, per=3))
    deflector = [(1.29, 1.0), (1.47, 0.95), (1.45, 1.1), (1.37, 1.19), (1.3, 1.16)]
    rig.add(extrude_outline(deflector, 0.112, 0.122, "r1300gs_black", round=0.003), mirror=True)
    screen = []
    for i in range(7):
        t = i / 6
        row = []
        base_x = 1.445 - 0.215 * t
        z = 1.09 + 0.35 * t
        half = 0.125 + 0.05 * t
        for j in range(7):
            s = -1 + 2 * j / 6
            row.append(v(base_x - 0.045 * s * s, half * s, z))
        screen.append(row)
    rig.add(shell(screen, 0.004, "r1300gs_screen"))
    edge = [v(1.445 - 0.215 * k / 6 - 0.045, 0.125 + 0.05 * k / 6, 1.09 + 0.35 * k / 6) for k in range(7)]
    rig.add(sweep(edge, 0.004, "r1300gs_black", segments=5, per=1), mirror=True)
    tft = v(1.33, 0, 1.16)
    tilt = math.radians(28)
    face = v(-math.cos(tilt), 0, math.sin(tilt))
    upward = v(math.sin(tilt), 0, math.cos(tilt))
    rig.add(plate(rounded_rect(0.18, 0.115, 0.012, 20), "r1300gs_black", origin=tft, u=(0, 1, 0), w=upward, depth=-0.04, round=0.006))
    rig.add(plate(rounded_rect(0.158, 0.094, 0.008, 16), "gauge", origin=tft + face * 0.041, u=(0, 1, 0), w=upward, depth=-0.002))
    rig.add(extrude_outline([(1.24, 1.08), (1.36, 1.1), (1.34, 1.16), (1.25, 1.15)], -0.06, 0.06, "r1300gs_black", round=0.006))


def radiators(rig):
    turn = Matrix.Rotation(math.radians(25), 3, "Z")
    centre = v(1.27, 0.19, 0.725)
    rig.add(box(centre, (0.04, 0.18, 0.3), "r1300gs_core", rotation=turn, bevel=0.004), mirror=True)
    face = turn @ v(1, 0, 0)
    for k in range(12):
        z = 0.595 + k * 0.0236
        rig.add(box(v(centre.x, centre.y, z) + face * 0.021, (0.004, 0.17, 0.005), "r1300gs_engine_dark", rotation=turn), mirror=True)
    rig.add(box(centre + face * 0.022 + v(0, 0, 0.152), (0.006, 0.18, 0.01), "r1300gs_black", rotation=turn), mirror=True)
    shroud = [(0.0, 0.86), (0.155, 0.895), (0.335, 0.912), (0.235, 0.86), (0.145, 0.79), (0.085, 0.655), (0.025, 0.675), (0.005, 0.75)]
    angle = math.radians(14)
    u = v(math.cos(angle), -math.sin(angle), 0)
    origin = v(1.095, 0.322, 0)
    normal = UP.cross(u).normalized()
    rig.add(plate(shroud, "r1300gs_shroud", origin=origin, u=u, w=UP, depth=0.012, round=0.004), mirror=True)
    crease = [(0.01, 0.825), (0.24, 0.872), (0.24, 0.866), (0.01, 0.819)]
    rig.add(plate(crease, "r1300gs_emboss", origin=origin + normal * 0.0122, u=u, w=UP, depth=0.0015), mirror=True)
    for px, pz in ((0.2, 0.885), (0.06, 0.69)):
        rig.add(disc(origin + u * px + v(0, 0, pz) + normal * 0.013, normal, 0.006, 0.003, "r1300gs_silver", segments=8), mirror=True)
    small = wordmark(0.02, 0.765, 0.045, 0.034, 0.008, mono="r1300gs_black")
    middle = 0.02 + (0.045 * 2 + 0.008 + 0.25 * 0.045) / 2
    for material, shape in small:
        for side in (-1, 1):
            o = v(origin.x, side * origin.y, 0)
            uu = v(u.x, side * u.y, 0)
            nn = UP.cross(uu).normalized() if side > 0 else -UP.cross(uu).normalized()
            pts = shape if side < 0 else flipped(shape, middle)
            if side > 0:
                rig.add(plate(pts, material, origin=o + nn * 0.0125, u=uu, w=UP, depth=0.0015))
            else:
                rig.add(plate(pts, material, origin=o + nn * 0.0125, u=uu, w=UP, depth=-0.0015))
    inner = [(1.12, 0.66), (1.2, 0.64), (1.3, 0.8), (1.36, 0.86), (1.16, 0.86)]
    rig.add(extrude_outline(inner, 0.19, 0.3, "r1300gs_black", round=0.004), mirror=True)


def front_end(rig, steer):
    axle = rig.front_axle
    for side in (-1, 1):
        top = steer.leg(1.0) + v(0, side * 0.112, 0)
        foot = axle + v(0, side * 0.112, 0)
        rig.add(fork_leg(top, foot, stanchion=0.021, slider=0.03, slider_len=0.33, upper="r1300gs_gloss", lower="r1300gs_engine_dark", seal="r1300gs_black", cap="r1300gs_black", lug=0.032))
        d = (top - foot).normalized()
        joint = foot + d * 0.33
        rig.add(revolve([(0.0, -0.022), (0.034, -0.022), (0.036, -0.012), (0.036, 0.016), (0.03, 0.024), (0.0, 0.024)], "r1300gs_silver", origin=joint, axis=d, segments=18))
        rig.add(box(foot + d * 0.16 + v(0.032, side * 0.006, 0), (0.006, 0.018, 0.04), "lens_amber", rotation=Matrix.Rotation(-math.radians(RAKE), 3, "Y")))
        rig.add(caliper(axle, 0.155, side * 0.072, angle=163, span=0.1, height=0.05, width=0.05, material="r1300gs_caliper"))
        rig.add(box(axle + v(-0.135, side * 0.098, 0.05), (0.035, 0.003, 0.012), "r1300gs_red", rotation=Matrix.Rotation(math.radians(-60), 3, "Y")))
    bridge_z = 0.62
    left = steer.leg(bridge_z) + v(-0.02, 0.112, 0)
    right = steer.leg(bridge_z) + v(-0.02, -0.112, 0)
    rig.add(sweep([right, (right + left) / 2 + v(-0.05, 0, 0.02), left], 0.022, "r1300gs_frame", segments=10, per=3))
    for side in (-1, 1):
        rig.add(sweep([steer.leg(bridge_z) + v(-0.04, side * 0.1, 0), v(1.2, side * 0.09, 0.6), v(1.07, side * 0.08, 0.58)], 0.02, "r1300gs_frame", segments=10, per=3))
    rig.add(shock(v(1.3, 0, 0.64), v(1.19, 0, 0.93), body_r=0.02, spring_r=0.033, wire_r=0.005, coils=7, spring=(0.2, 0.75), body="r1300gs_black", spring_material="r1300gs_silver"))
    c = steer.at_height(1.0)
    rig.add(plate(rounded_rect(0.3, 0.09, 0.04, 24), "r1300gs_frame", origin=c + v(0.02, 0, 0), u=(0, 1, 0), w=(1, 0, 0), depth=0.03, round=0.008))
    rig.add(arc_shell(axle, 0.365, 68, 156, 0.078, 0.004, "r1300gs_black", rows=16, cols=6, flare=0.012))
    rig.add(arc_shell(axle, 0.37, 95, 150, 0.03, 0.004, "r1300gs_black", rows=8, cols=2, y=0.1), mirror=True)
    for side in (-1, 1):
        top = steer.leg(0.66) + v(0.035, side * 0.112, 0)
        bottom = steer.leg(0.43) + v(0.04, side * 0.112, 0)
        skirt = [(0.0, -0.03), (0.0, 0.03), ((bottom - top).length, 0.026), ((bottom - top).length + 0.02, -0.02)]
        rig.add(plate(skirt, "r1300gs_black", origin=top, u=(bottom - top).normalized(), w=LEFT, depth=0.012, round=0.004))


def arc_shell(centre, radius, start, end, half, thickness, material, rows=14, cols=6, flare=0.0, y=0.0):
    grid = []
    for i in range(rows + 1):
        a = math.radians(start + (end - start) * i / rows)
        row = []
        for j in range(cols + 1):
            s = -1 + 2 * j / cols
            r = radius - flare * s * s
            row.append(centre + v(math.cos(a) * r, y + half * s, math.sin(a) * r))
        grid.append(row)
    return shell(grid, thickness, material)


def engine(rig):
    case = [(0.47, 0.42), (0.52, 0.32), (0.7, 0.29), (1.02, 0.29), (1.1, 0.36), (1.12, 0.48), (1.07, 0.64), (0.92, 0.7), (0.68, 0.72), (0.5, 0.64)]
    rig.add(extrude_outline(case, -0.13, 0.13, "r1300gs_engine_dark", round=0.02, count=40, smooth=True))
    sump = [(0.72, 0.245), (1.06, 0.245), (1.14, 0.3), (1.12, 0.33), (0.74, 0.3)]
    rig.add(extrude_outline(sump, -0.12, 0.12, "r1300gs_silver", round=0.006, count=20, smooth=True))
    axis = v(0.93, 0, 0.535)
    for side in (-1, 1):
        rig.add(rod(axis + v(0, side * 0.12, 0), axis + v(0, side * 0.25, 0), 0.072, "r1300gs_engine", segments=20))
        for k in range(3):
            y = 0.15 + k * 0.032
            rig.add(rod(axis + v(0, side * y, 0), axis + v(0, side * (y + 0.008), 0), 0.08, "r1300gs_engine", segments=20))
    head = [(0.79, 0.46), (0.815, 0.44), (1.05, 0.44), (1.075, 0.465), (1.07, 0.625), (1.045, 0.648), (0.82, 0.648), (0.79, 0.62)]
    rig.add(extrude_outline(head, 0.24, 0.36, "r1300gs_engine", round=0.006), mirror=True)
    valve = [(0.8, 0.52), (1.062, 0.5), (1.064, 0.622), (1.04, 0.642), (0.826, 0.642), (0.8, 0.618)]
    rig.add(extrude_outline(valve, 0.355, 0.392, "r1300gs_silver", round=0.006), mirror=True)
    guard = [(0.785, 0.455), (1.05, 0.44), (1.082, 0.47), (1.078, 0.515), (0.785, 0.585)]
    rig.add(extrude_outline(guard, 0.35, 0.402, "r1300gs_black", round=0.005), mirror=True)
    rig.add(extrude_outline([(0.84, 0.54), (1.0, 0.505), (1.002, 0.513), (0.842, 0.548)], 0.402, 0.405, "r1300gs_silver"), mirror=True)
    for bx, bz in ((0.83, 0.625), (1.04, 0.625), (0.95, 0.63)):
        rig.add(disc(v(bx, 0.393, bz), LEFT, 0.008, 0.008, "r1300gs_engine", segments=8), mirror=True)
    for side in (-1, 1):
        rig.add(sweep([v(0.88, side * 0.29, 0.64), v(0.84, side * 0.23, 0.7), v(0.76, side * 0.15, 0.72)], 0.024, "r1300gs_engine_dark", segments=10, per=3))
    outer = [(0.56, 0.725), (0.83, 0.725), (0.85, 0.585), (0.73, 0.445), (0.58, 0.52)]
    window = [(0.62, 0.68), (0.78, 0.685), (0.79, 0.6), (0.71, 0.52), (0.63, 0.565)]
    rings = [
        [v(x, 0.14, z) for x, z in outer],
        [v(x, 0.2, z) for x, z in outer],
        [v(x, 0.2, z) for x, z in window],
        [v(x, 0.178, z) for x, z in window],
    ]
    rig.add(loft(rings, ["r1300gs_black", "r1300gs_black", "r1300gs_gloss"], cap_material="r1300gs_engine"), mirror=True)
    for k in range(3):
        z = 0.575 + k * 0.03
        rig.add(box(v(0.71, 0.18, z), (0.12, 0.004, 0.008), "r1300gs_engine_dark"), mirror=True)
    rig.add(cover(v(0.98, 0, 0.47), 0.06, 0.03, "r1300gs_engine", axis=(1, 0, 0), dome=0.5, segments=20))


def exhaust(rig):
    for side in (-1, 1):
        rig.add(sweep([v(1.0, side * 0.29, 0.46), v(1.075, side * 0.25, 0.42), v(1.085, side * 0.19, 0.33), v(1.03, side * 0.15, 0.27), v(0.86, side * 0.08, 0.26), v(0.66, side * 0.02, 0.29)], 0.022, "r1300gs_header", segments=12, per=4))
    cat = [(0.46, 0.27), (0.7, 0.265), (0.73, 0.3), (0.7, 0.36), (0.48, 0.365), (0.44, 0.32)]
    rig.add(extrude_outline(cat, -0.13, 0.08, "r1300gs_black", round=0.02, count=24, smooth=True))
    rig.add(sweep([v(0.47, -0.12, 0.31), v(0.38, -0.17, 0.35), v(0.27, -0.2, 0.415)], 0.032, "r1300gs_black", segments=12, per=4))
    start = v(0.25, -0.205, 0.425)
    end = v(-0.11, -0.205, 0.595)
    d = (end - start).normalized()
    length = (end - start).length
    lateral = v(0, 1, 0)
    upward = d.cross(lateral).normalized()
    if upward.z < 0:
        upward = -upward
    profile = ellipse(0.055, 0.075, n=3.2, count=16)
    stations = [(0.0, 0.55, 0.0), (0.05, 0.95, 0.0), (0.12, 1.0, 0.0), (0.82, 0.96, 0.0), (0.97, 0.9, 0.06), (0.985, 0.7, 0.06)]
    rings = []
    for t, scale, cut in stations:
        centre = start + d * (t * length)
        rings.append([centre + lateral * (a * scale) + upward * (b * scale) + d * (cut * b / 0.075) for a, b in profile])
    rig.add(loft(rings, ["r1300gs_black", "r1300gs_can", "r1300gs_can", "r1300gs_can", "r1300gs_black"], cap_material="r1300gs_black"))
    grid = []
    for t in (0.18, 0.35, 0.55, 0.74):
        centre = start + d * (t * length)
        row = []
        for k in range(6):
            angle = math.radians(25 + 15 * k)
            c = math.cos(angle)
            row.append(centre + lateral * (0.06 * math.copysign(abs(c) ** 0.625, c)) + upward * (0.081 * math.sin(angle) ** 0.625))
        grid.append(row)
    rig.add(shell(grid, 0.004, "r1300gs_black"))


def rear_end(rig):
    axle = rig.rear_axle
    pivot = v(0.56, 0.12, 0.42)
    stations = [v(pivot.x, 0.12, pivot.z), v(0.4, 0.125, 0.39), v(0.2, 0.125, 0.355), v(0.05, 0.12, 0.33)]
    profiles = [rounded_rect(0.05, 0.11, 0.02, 20), rounded_rect(0.055, 0.115, 0.022, 20), rounded_rect(0.055, 0.1, 0.022, 20), rounded_rect(0.05, 0.09, 0.02, 20)]
    rig.add(loft_path(stations, profiles, "r1300gs_frame", per=3, up=UP))
    rig.add(revolve([(0.0, 0.06), (0.06, 0.06), (0.09, 0.075), (0.095, 0.11), (0.08, 0.135), (0.03, 0.145), (0.0, 0.145)], "r1300gs_frame", origin=axle, axis=(0, 1, 0), segments=24, per=2))
    rig.add(disc(axle + v(0, 0.147, 0), LEFT, 0.04, 0.006, "r1300gs_silver", segments=16))
    rig.add(rod(v(0.5, 0.1, 0.33), v(0.07, 0.1, 0.25), 0.012, "r1300gs_frame", segments=8))
    rig.add(caliper(axle, 0.1425, 0.085, angle=60, span=0.07, height=0.04, width=0.045, material="r1300gs_caliper"))
    rig.add(shock(v(0.27, 0.1, 0.4), v(0.42, 0.09, 0.71), body_r=0.02, spring_r=0.03, wire_r=0.005, coils=7, spring=(0.18, 0.72), body="r1300gs_black", spring_material="r1300gs_black"))
    path = []
    for angle in (78, 98, 118, 138, 152):
        a = math.radians(angle)
        path.append(axle + v(math.cos(a) * 0.375, 0, math.sin(a) * 0.375))
    path += [v(-0.35, 0, 0.42), v(-0.355, 0, 0.3)]
    rig.add(loft_path(path, rounded_rect(0.045, 0.15, 0.012, 12), "r1300gs_black", per=3, up=LEFT))
    for side in (-1, 1):
        rig.add(sweep([v(0.05, side * 0.13, 0.36), v(0.04, side * 0.1, 0.62), v(0.02, side * 0.075, 0.68)], 0.012, "r1300gs_black", segments=8, per=3))
    rig.add(extrude_outline([(-0.05, 0.62), (0.08, 0.6), (0.12, 0.42), (0.04, 0.4)], 0.13, 0.15, "r1300gs_frame", round=0.004))


def seat_and_tail(rig):
    seat = [
        (0.63, 0.945, 0.86, 0.09, 2.6),
        (0.56, 0.885, 0.79, 0.125, 3.0),
        (0.46, 0.872, 0.78, 0.16, 3.2),
        (0.36, 0.89, 0.79, 0.16, 3.2),
        (0.27, 0.925, 0.81, 0.145, 3.0),
        (0.22, 0.935, 0.83, 0.13, 2.8),
    ]
    stations = []
    for x, top, bottom, half, n in seat:
        centre = (top + bottom) / 2
        stations.append((x, centre, half, top - centre, centre - bottom, n))
    bm = loft_x(stations, "r1300gs_seat", count=28, along=3)
    rig.add(paint_faces(bm, lambda c, n: "r1300gs_seat_top" if c.z > 0.875 and abs(c.y) < 0.11 and c.x < 0.4 else None))
    pillion = [
        (0.245, 0.97, 0.915, 0.105, 3.0),
        (0.16, 0.988, 0.915, 0.12, 3.4),
        (0.04, 0.995, 0.92, 0.12, 3.4),
        (-0.05, 0.99, 0.935, 0.108, 3.0),
        (-0.09, 0.978, 0.945, 0.085, 2.6),
    ]
    stations = []
    for x, top, bottom, half, n in pillion:
        centre = (top + bottom) / 2
        stations.append((x, centre, half, top - centre, centre - bottom, n))
    bm = loft_x(stations, "r1300gs_seat", count=24, along=2)
    rig.add(paint_faces(bm, lambda c, n: "r1300gs_seat_top" if n.z > 0.7 else None))
    base = [(0.27, 0.86), (0.25, 0.925), (-0.08, 0.948), (-0.1, 0.915), (0.0, 0.87)]
    rig.add(extrude_outline(base, -0.1, 0.1, "r1300gs_black", round=0.008))
    for side in (-1, 1):
        rail = [v(0.02, side * 0.112, 0.99), v(-0.12, side * 0.104, 1.012), v(-0.28, side * 0.09, 1.025), v(-0.37, side * 0.075, 1.03), v(-0.392, side * 0.03, 1.03), v(-0.392, 0.0, 1.03)]
        rig.add(sweep(rail, 0.012, "r1300gs_black", segments=8, per=3))
        rig.add(sweep([v(-0.06, side * 0.105, 0.95), v(-0.2, side * 0.095, 0.975), v(-0.33, side * 0.075, 0.995)], 0.01, "r1300gs_black", segments=8, per=3))
        rig.add(rod(v(-0.2, side * 0.096, 0.975), v(-0.19, side * 0.1, 1.012), 0.008, "r1300gs_black", segments=6))
        rig.add(sweep([v(0.02, side * 0.1, 0.83), v(-0.12, side * 0.09, 0.9), v(-0.26, side * 0.08, 0.982)], 0.011, "r1300gs_frame", segments=8, per=3))
    deck = [(-0.07, 0.085), (-0.33, 0.06), (-0.36, 0.035), (-0.36, -0.035), (-0.33, -0.06), (-0.07, -0.085)]
    rig.add(plate(deck, "r1300gs_black", origin=(0, 0, 1.012), u=(1, 0, 0), w=(0, 1, 0), depth=-0.008, round=0.002))
    for x in (-0.14, -0.22, -0.3):
        rig.add(box(v(x, 0, 1.02), (0.03, 0.09 - (x + 0.14) * 0.1, 0.004), "r1300gs_gloss"))
    rig.taillight(box(v(-0.385, 0, 1.008), (0.014, 0.1, 0.016), "lens_tail", bevel=0.003))
    arm = [v(-0.14, 0, 0.955), v(-0.27, 0, 0.88), v(-0.35, 0, 0.79), v(-0.375, 0, 0.75)]
    rig.add(loft_path(arm, rounded_rect(0.02, 0.05, 0.006, 12), "r1300gs_black", per=3, up=LEFT))
    tilt = math.radians(22)
    upward = v(-math.sin(tilt), 0, math.cos(tilt))
    rig.add(plate(rounded_rect(0.17, 0.12, 0.01, 16), "plate", origin=v(-0.405, 0, 0.68), u=(0, -1, 0), w=upward, depth=0.004))
    rig.add(plate(rounded_rect(0.19, 0.14, 0.012, 16), "r1300gs_black", origin=v(-0.4, 0, 0.68), u=(0, -1, 0), w=upward, depth=0.005))
    for side in (-1, 1):
        root = v(-0.36, side * 0.03, 0.775)
        rig.add(rod(root, root + v(0, side * 0.05, 0), 0.007, "r1300gs_black", segments=6))
        rig.taillight(box(root + v(-0.004, side * 0.075, 0), (0.016, 0.05, 0.014), "lens_tail", bevel=0.003))


def controls(rig, steer):
    clamp = v(1.08, 0, 1.12)
    grips = []
    bar = []
    for side in (-1, 1):
        bar.append([v(0.925, side * 0.41, 1.175), v(0.95, side * 0.33, 1.17), v(1.02, side * 0.2, 1.15), v(1.07, side * 0.07, 1.13)])
    path = list(reversed(bar[0])) + [clamp] + bar[1]
    rig.add(sweep(path, 0.0125, "r1300gs_black", segments=10, per=3))
    for side in (-1, 1):
        rig.add(rod(v(1.075, side * 0.04, 1.03), v(1.075, side * 0.04, 1.125), 0.016, "r1300gs_black", segments=10))
        inner = v(0.95, side * 0.33, 1.17)
        outer = v(0.922, side * 0.45, 1.176)
        rig.add(grip(inner, outer, radius=0.017, material="rubber", end="r1300gs_black"))
        grips.append(inner.lerp(outer, 0.5))
        rig.add(box(v(0.965, side * 0.31, 1.17), (0.05, 0.04, 0.045), "r1300gs_black", bevel=0.008))
        guard = [v(0.92, side * 0.46, 1.17), v(0.99, side * 0.47, 1.165), v(1.03, side * 0.42, 1.16), v(1.02, side * 0.33, 1.165)]
        rig.add(loft_path(guard, [ellipse(0.032, 0.018, count=12)] * 4, "r1300gs_black", per=3, up=UP))
        strip = [v(1.0, side * 0.468, 1.165), v(1.035, side * 0.425, 1.162), v(1.04, side * 0.37, 1.163)]
        rig.add(sweep(strip, 0.0065, "r1300gs_led", segments=6, per=3))
        reservoir = v(1.0, side * 0.24, 1.2)
        rig.add(box(reservoir, (0.045, 0.04, 0.03), "r1300gs_black", rotation=Matrix.Rotation(math.radians(-15), 3, "Y"), bevel=0.004))
        rig.add(box(reservoir + v(0, 0, 0.017), (0.04, 0.035, 0.005), "r1300gs_silver", bevel=0.001))
        rig.add(rod(reservoir + v(0.0, 0, -0.015), v(0.985, side * 0.29, 1.172), 0.006, "r1300gs_black", segments=6))
        base = v(0.99, side * 0.285, 1.185)
        head = v(0.955, side * 0.45, 1.395)
        rig.add(sweep([base, base + v(-0.008, side * 0.06, 0.08), head + v(0.01, -side * 0.04, -0.02)], 0.0075, "r1300gs_black", segments=8, per=3))
        u_axis = v(0.08, side, 0.12).normalized()
        w_axis = v(0.04, 0, 1).normalized()
        drop = [(0.075, 0.012), (0.05, 0.035), (0.0, 0.04), (-0.055, 0.03), (-0.07, 0.0), (-0.045, -0.03), (0.0, -0.035), (0.055, -0.022)]
        rig.add(plate(drop, "r1300gs_black", origin=head, u=u_axis, w=w_axis, depth=0.028 * side, round=0.008, count=20, smooth=True))
        rig.add(plate([(x * 0.9, z * 0.85) for x, z in drop], "mirror", origin=head + v(-0.004, 0, 0), u=u_axis, w=w_axis, depth=-0.002 * side, count=20, smooth=True))
        rig.add(lever(v(1.0, side * 0.3, 1.165), v(0.99, side * 0.44, 1.15), material="r1300gs_silver", width=0.01))
    return grips


def pegs_and_stands(rig):
    points = []
    for side in (-1, 1):
        peg = v(0.6, side * 0.215, 0.34)
        points.append(peg)
        rig.add(box(peg, (0.05, 0.1, 0.022), "r1300gs_black", bevel=0.004))
        rig.add(rod(v(0.6, side * 0.16, 0.34), v(0.6, side * 0.17, 0.34), 0.015, "r1300gs_frame", segments=8))
        rig.add(rod(v(0.19, side * 0.15, 0.59), v(0.19, side * 0.215, 0.59), 0.012, "r1300gs_black", segments=8))
        rig.add(disc(v(0.19, side * 0.15, 0.59), LEFT, 0.022, 0.012, "r1300gs_silver", segments=12))
    rig.add(lever(v(0.6, -0.17, 0.4), v(0.75, -0.2, 0.34), material="r1300gs_black", width=0.014))
    rig.add(lever(v(0.6, 0.17, 0.4), v(0.72, 0.2, 0.36), material="r1300gs_black", width=0.012))
    for side in (-1, 1):
        rig.add(sweep([v(0.62, side * 0.13, 0.27), v(0.5, side * 0.135, 0.22), v(0.36, side * 0.14, 0.2)], 0.012, "r1300gs_frame", segments=8, per=3))
        rig.add(box(v(0.35, side * 0.15, 0.195), (0.05, 0.04, 0.012), "r1300gs_frame", bevel=0.003))
    rig.add(rod(v(0.6, -0.13, 0.265), v(0.6, 0.13, 0.265), 0.014, "r1300gs_frame", segments=8))
    rig.add(rod(v(0.48, -0.135, 0.215), v(0.48, 0.135, 0.215), 0.01, "r1300gs_frame", segments=6))
    rig.add(sweep([v(0.64, 0.15, 0.3), v(0.5, 0.19, 0.27), v(0.36, 0.2, 0.27)], 0.011, "r1300gs_frame", segments=8, per=3))
    rig.add(box(v(0.35, 0.2, 0.265), (0.05, 0.03, 0.01), "r1300gs_frame", bevel=0.003))
    return points


def build():
    front, rear = wheels()
    rig = Rig(WHEELBASE, front, rear)
    steer = rig.steering(RAKE, OFFSET)
    frame(rig, steer)
    bodywork(rig)
    cockpit(rig)
    radiators(rig)
    front_end(rig, steer)
    engine(rig)
    exhaust(rig)
    rear_end(rig)
    seat_and_tail(rig)
    grips = controls(rig, steer)
    feet = pegs_and_stands(rig)
    rig.rider(v(0.45, 0, 0.875), grips, feet, outfit="adventure", helmet="adventure")
    return rig
