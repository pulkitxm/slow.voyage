import math

from mathutils import Matrix, Vector

from bikekit import FORWARD, LEFT, UP, curve, ellipse, ellipsoid, loft, loft_path, plate, ring, shell, sweep, two_bone, vec

OUTFITS = {
    "classic": {"jacket": "leather_brown", "panel": "leather_brown", "trousers": "denim", "boots": "boot_brown", "boot_top": 0.82, "gloves": "glove", "helmet": "helmet_light", "helmet_trim": "trim_black", "visor": "visor", "skin": "skin", "hem": 0.07, "helmet_kind": "open"},
    "cruiser": {"jacket": "leather_black", "panel": "leather_black", "trousers": "denim_dark", "boots": "boot", "boot_top": 0.82, "gloves": "glove", "helmet": "helmet", "helmet_trim": "chrome", "visor": "visor", "skin": "skin", "hem": 0.07, "helmet_kind": "open"},
    "touring": {"jacket": "textile_grey", "panel": "textile_black", "trousers": "textile_black", "boots": "boot", "boot_top": 0.6, "gloves": "glove", "helmet": "helmet_matte", "helmet_trim": "trim_black", "visor": "visor", "skin": "skin", "hem": -0.02, "helmet_kind": "full", "armour": True},
    "sport": {"jacket": "leather_black", "panel": "suit_white", "trousers": "leather_black", "boots": "boot", "boot_top": 0.42, "gloves": "glove", "helmet": "helmet_white", "helmet_trim": "helmet", "visor": "visor_iridium", "skin": "skin", "hem": None, "helmet_kind": "sport", "hump": True, "armour": True},
    "adventure": {"jacket": "textile_sand", "panel": "textile_black", "trousers": "cargo", "boots": "boot", "boot_top": 0.32, "gloves": "glove", "helmet": "helmet_white", "helmet_trim": "textile_black", "visor": "visor", "skin": "skin", "hem": -0.03, "helmet_kind": "adventure", "armour": True},
}

HELMETS = ("open", "full", "sport", "adventure")

BODY = {
    "hip_up": 0.095,
    "hip_half": 0.088,
    "spine": 0.46,
    "shoulder_half": 0.175,
    "upper_arm": 0.295,
    "forearm": 0.265,
    "wrist_to_grip": 0.072,
    "thigh": 0.44,
    "shin": 0.445,
    "ankle_up": 0.085,
    "heel_to_ankle": 0.06,
    "ball": 0.19,
    "arch": 0.12,
    "neck": 0.15,
    "grip_radius": 0.017,
}

TORSO = [
    (-0.08, 0.150, 0.080, 0.120, 2.4),
    (-0.03, 0.172, 0.105, 0.130, 2.4),
    (0.03, 0.176, 0.112, 0.124, 2.4),
    (0.12, 0.162, 0.104, 0.108, 2.3),
    (0.20, 0.164, 0.106, 0.11, 2.3),
    (0.29, 0.172, 0.112, 0.112, 2.4),
    (0.37, 0.184, 0.118, 0.115, 2.5),
    (0.44, 0.19, 0.112, 0.112, 2.7),
    (0.50, 0.178, 0.09, 0.098, 2.8),
    (0.535, 0.130, 0.080, 0.085, 2.4),
    (0.565, 0.072, 0.064, 0.068, 2.0),
]

HELMET_KEYS = {
    "full": [(0.0, 0.165, 0.0, 0.0, 0.0), (0.1, 0.155, 0.07, 0.065, 0.075), (0.25, 0.128, 0.112, 0.118, 0.128), (0.42, 0.082, 0.132, 0.152, 0.158), (0.58, 0.025, 0.137, 0.162, 0.162), (0.72, -0.03, 0.133, 0.163, 0.152), (0.86, -0.085, 0.12, 0.155, 0.132), (1.0, -0.128, 0.102, 0.138, 0.112)],
    "sport": [(0.0, 0.162, 0.0, 0.0, 0.0), (0.1, 0.153, 0.068, 0.062, 0.082), (0.25, 0.127, 0.11, 0.116, 0.142), (0.42, 0.082, 0.13, 0.152, 0.172), (0.58, 0.025, 0.135, 0.163, 0.17), (0.72, -0.03, 0.13, 0.166, 0.155), (0.86, -0.085, 0.116, 0.162, 0.13), (1.0, -0.126, 0.098, 0.148, 0.108)],
    "adventure": [(0.0, 0.165, 0.0, 0.0, 0.0), (0.1, 0.155, 0.07, 0.065, 0.075), (0.25, 0.128, 0.112, 0.118, 0.128), (0.42, 0.082, 0.132, 0.152, 0.158), (0.58, 0.025, 0.137, 0.165, 0.162), (0.72, -0.03, 0.133, 0.172, 0.152), (0.86, -0.085, 0.118, 0.18, 0.132), (1.0, -0.13, 0.1, 0.17, 0.112)],
    "open": [(0.0, 0.16, 0.0, 0.0, 0.0), (0.1, 0.15, 0.068, 0.062, 0.072), (0.25, 0.124, 0.108, 0.112, 0.124), (0.42, 0.08, 0.128, 0.142, 0.152), (0.58, 0.025, 0.133, 0.128, 0.156), (0.72, -0.03, 0.13, 0.07, 0.148), (0.86, -0.08, 0.12, 0.055, 0.13), (1.0, -0.115, 0.108, 0.05, 0.112)],
}

ROWS = (0.0, 0.04, 0.1, 0.17, 0.25, 0.33, 0.42, 0.5, 0.58, 0.65, 0.72, 0.79, 0.86, 0.93, 1.0)


def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Head:
    def __init__(self, centre, forward, up, kind):
        self.centre = centre
        self.forward = forward
        self.up = up
        self.left = up.cross(forward).normalized()
        self.kind = kind
        keys = HELMET_KEYS[kind]
        self.z = curve([(k[0], k[1]) for k in keys])
        self.hw = curve([(k[0], k[2]) for k in keys])
        self.f = curve([(k[0], k[3]) for k in keys])
        self.b = curve([(k[0], k[4]) for k in keys])
        self.n = 2.25 if kind != "sport" else 2.1

    def local(self, theta, s, grow=1.0):
        c = math.cos(theta)
        sn = math.sin(theta)
        reach = self.f(s) if c >= 0 else self.b(s)
        x = reach * math.copysign(abs(c) ** (2 / self.n), c) * grow
        y = self.hw(s) * math.copysign(abs(sn) ** (2 / self.n), sn) * grow
        z = self.z(s)
        if self.kind != "open":
            drop = {"full": 0.028, "sport": 0.032, "adventure": 0.04}[self.kind]
            z -= drop * max(0.0, c) ** 3 * smoothstep(0.6, 1.0, s)
        z -= 0.012 * max(0.0, -c) ** 2 * smoothstep(0.7, 1.0, s)
        return x, y, z

    def point(self, theta, s, grow=1.0):
        x, y, z = self.local(theta, s, grow)
        return self.centre + self.forward * x + self.left * y + self.up * z


def helmet(head, outfit):
    parts = []
    count = 32
    rings = [[head.point(2 * math.pi * j / count, s) for j in range(count)] for s in ROWS]
    parts.append(loft(rings, outfit["helmet"], caps=True, cap_material="lining"))
    kind = head.kind
    if kind in ("full", "sport", "adventure"):
        top, low = (0.46, 0.69) if kind != "sport" else (0.45, 0.66)
        spread = math.radians(64)
        grid = []
        for i in range(6):
            s = top + (low - top) * i / 5
            grid.append([head.point(-spread + 2 * spread * j / 10, s, 1.04) for j in range(11)])
        parts.append(shell(grid, 0.003, outfit["visor"]))
        trim = []
        for i in range(2):
            s = low + 0.012 + 0.02 * i
            trim.append([head.point(-spread * 1.05 + 2 * spread * 1.05 * j / 10, s, 1.02) for j in range(11)])
        parts.append(shell(trim, 0.003, outfit["helmet_trim"]))
    if kind == "adventure":
        spread = math.radians(52)
        grid = []
        for i in range(4):
            u = i / 3
            row = []
            for j in range(11):
                theta = -spread + 2 * spread * j / 10
                root = head.point(theta, 0.37, 1.02)
                reach = 0.1 * math.cos(theta) ** 0.6
                row.append(root + head.forward * reach * u + head.up * (0.012 * u - 0.03 * u * u))
            grid.append(row)
        parts.append(shell(grid, 0.004, outfit["helmet_trim"]))
    if kind == "sport":
        tail = head.point(math.pi, 0.36, 1.02)
        parts.append(ellipsoid(tail + head.up * 0.01, (0.05, 0.065, 0.016), outfit["helmet_trim"], count=14, rows=6, axes=(head.forward, head.left, head.up)))
    if kind == "open":
        face = head.centre + head.forward * 0.07 + head.up * -0.04
        parts.append(ellipsoid(face, (0.06, 0.068, 0.092), outfit["skin"], count=16, rows=8, axes=(head.forward, head.left, head.up)))
        parts.append(ellipsoid(face + head.forward * 0.058 + head.up * 0.0, (0.018, 0.012, 0.024), outfit["skin"], count=8, rows=4, axes=(head.forward, head.left, head.up)))
        grid = []
        for i in range(3):
            z = 0.018 - 0.026 * i / 2
            row = []
            for j in range(9):
                theta = math.radians(-58 + 116 * j / 8)
                row.append(face + head.forward * (math.cos(theta) * 0.064) + head.left * (math.sin(theta) * 0.072) + head.up * z)
            grid.append(row)
        parts.append(shell(grid, 0.003, outfit["visor"]))
        spread = math.radians(48)
        grid = []
        for i in range(3):
            u = i / 2
            row = []
            for j in range(9):
                theta = -spread + 2 * spread * j / 8
                root = head.point(theta, 0.5, 1.01)
                row.append(root + head.forward * 0.055 * u * math.cos(theta) + head.up * (0.004 * u))
            grid.append(row)
        parts.append(shell(grid, 0.003, outfit["helmet_trim"]))
    return parts


def hand(grip, axis, wrist, material, k):
    gr = BODY["grip_radius"]
    a = axis.normalized()
    e1 = wrist - grip
    e1 = e1 - a * e1.dot(a)
    e1.normalize()
    turn = a if (Matrix.Rotation(math.radians(90), 3, a) @ e1).x > 0 else -a

    def around(degrees, distance, lateral=0.0):
        return grip + (Matrix.Rotation(math.radians(degrees), 3, turn) @ e1) * distance + a * lateral

    parts = []
    palm = around(18, gr + 0.02)
    knuckle = around(78, gr + 0.021)
    back = (Matrix.Rotation(math.radians(45), 3, turn) @ e1).normalized()
    profiles = [ellipse(0.032 * k, 0.021 * k, count=14), ellipse(0.045 * k, 0.021 * k, count=14), ellipse(0.046 * k, 0.015 * k, count=14)]
    parts.append(loft_path([wrist, palm, knuckle], profiles, material, per=3, up=back))
    fingers = ((-0.033, 184), (-0.011, 199), (0.011, 190), (0.033, 150))
    for offset, sweep_degrees in fingers:
        lateral = offset * k
        points = [around(70, gr + 0.024, lateral * 1.05)]
        steps = 5
        for step in range(steps + 1):
            angle = 92 + (sweep_degrees - 12) * step / steps
            points.append(around(angle, gr + 0.0095 * k, lateral))
        parts.append(sweep(points, lambda t: (0.0098 - 0.0018 * t) * k, material, segments=7, per=1))
    thumb = [palm + (-a) * 0.026 * k, around(-15, gr + 0.012, -0.05 * k), around(-55, gr + 0.011, -0.05 * k), around(-95, gr + 0.01, -0.045 * k)]
    parts.append(sweep(thumb, lambda t: (0.0115 - 0.002 * t) * k, material, segments=7, per=2))
    return parts


def foot_frame(toe_out, pitch, side):
    heading = Vector((math.cos(toe_out), side * math.sin(toe_out), 0))
    forward = heading * math.cos(pitch) - UP * math.sin(pitch)
    up = UP * math.cos(pitch) + heading * math.sin(pitch)
    left = up.cross(forward).normalized()
    return forward, up, left


def boot(heel, forward, up, left, outfit, k):
    stations = [(-0.012, 0.028, 0.06), (0.01, 0.042, 0.105), (0.06, 0.047, 0.13), (0.12, 0.049, 0.1), (0.19, 0.053, 0.072), (0.24, 0.046, 0.058), (0.272, 0.034, 0.045), (0.288, 0.012, 0.03)]
    rings = []
    floor = 0.014 * k
    for along, half, top in stations:
        top *= k
        centre_z = (top + floor) / 2
        origin = heel + forward * along * k + up * centre_z
        rings.append(ring(origin, left, up, ellipse(half * k, top - centre_z, centre_z - floor, n=2.4, count=16)))
    parts = [loft(rings, outfit["boots"], along=2)]
    sole = [(-0.014, 0.0), (0.0, 0.03), (0.06, 0.04), (0.12, 0.042), (0.19, 0.054), (0.25, 0.046), (0.29, 0.02), (0.296, 0.0), (0.29, -0.02), (0.25, -0.046), (0.19, -0.054), (0.12, -0.042), (0.06, -0.04), (0.0, -0.03)]
    sole = [(x * k, y * k) for x, y in sole]
    parts.append(plate(sole, "sole", origin=heel + up * (floor + 0.002), u=forward, w=left, depth=floor + 0.002, count=28, smooth=True))
    return parts


def solve_lean(pelvis, grips, k, hunch):
    best = None
    reach = 0.87 * (BODY["upper_arm"] + BODY["forearm"]) * k
    for step in range(-15, 76):
        theta = math.radians(step)
        along = Vector((math.sin(theta), 0, math.cos(theta)))
        back = Vector((-math.cos(theta), 0, math.sin(theta)))
        shoulders = pelvis + along * BODY["spine"] * k + back * hunch * math.sin(theta) * 0.3
        cost = 0.0
        for grip in grips:
            side = 1 if grip.y > 0 else -1
            joint = shoulders + LEFT * side * BODY["shoulder_half"] * k
            wrist = grip + (joint - grip).normalized() * BODY["wrist_to_grip"] * k
            cost += abs((wrist - joint).length - reach)
        cost += 0.0015 * abs(step - 12)
        if best is None or cost < best[0]:
            best = (cost, theta)
    return best[1]


def dress(seat, grips, pegs, outfit="classic", helmet_kind=None, height=1.75, lean=None, foot=None, toe_out=10.0, grip_axes=None, colors=None, head_pitch=6.0, hunch=None):
    if isinstance(outfit, str):
        outfit = dict(OUTFITS[outfit])
    else:
        outfit = dict(outfit)
    outfit.update(colors or {})
    kind = helmet_kind or outfit.get("helmet_kind", "full")
    k = height / 1.75
    seat = vec(seat)
    right_grip, left_grip = sorted((vec(g) for g in grips), key=lambda p: p.y)
    right_peg, left_peg = sorted((vec(p) for p in pegs), key=lambda p: p.y)
    pelvis = seat + UP * BODY["hip_up"] * k
    hunch = 0.03 * k if hunch is None else hunch
    theta = math.radians(lean) if lean is not None else solve_lean(pelvis, (right_grip, left_grip), k, hunch)
    along = Vector((math.sin(theta), 0, math.cos(theta)))
    ahead = Vector((math.cos(theta), 0, -math.sin(theta)))
    back = -ahead
    bow = hunch * math.sin(max(theta, 0.0))

    def spine(h):
        h *= k
        if h < 0:
            return pelvis + UP * h + back * 0.3 * -h
        return pelvis + along * h + back * bow * math.sin(math.pi * min(1.0, h / (0.5 * k)))

    parts = []
    heights = [t[0] for t in TORSO]
    centres = [spine(h) for h in heights]
    rings = []
    clothes = 0.008 * k
    for i, (h, half, front, rear, n) in enumerate(TORSO):
        before = centres[max(0, i - 1)]
        after = centres[min(len(centres) - 1, i + 1)]
        tangent = (after - before).normalized()
        forward = LEFT.cross(tangent).normalized()
        rings.append(ring(centres[i], LEFT, forward, ellipse(half * k + clothes, front * k + clothes, rear * k + clothes, n=n, count=22)))
    hem = outfit.get("hem")
    materials = []
    for i in range(len(TORSO) - 1):
        middle = (heights[i] + heights[i + 1]) / 2
        materials.append(outfit["trousers"] if hem is not None and middle < hem else outfit["jacket"])
    parts.append(loft(rings, materials, along=2))
    shoulder_line = spine(BODY["spine"])
    neck_base = spine(0.565)
    if outfit.get("hump"):
        parts.append(ellipsoid(spine(0.4) + back * 0.1 * k, (0.075 * k, 0.1 * k, 0.15 * k), outfit["jacket"], count=16, rows=8, axes=(back, LEFT, along)))
    pose = {"lean": math.degrees(theta), "pelvis": pelvis, "shoulders": shoulder_line}
    axes = grip_axes or {}
    for side, grip in ((-1, right_grip), (1, left_grip)):
        joint = shoulder_line + LEFT * side * BODY["shoulder_half"] * k
        wrist_target = grip + (joint - grip).normalized() * BODY["wrist_to_grip"] * k
        elbow, wrist = two_bone(joint, wrist_target, BODY["upper_arm"] * k, BODY["forearm"] * k, Vector((-0.35, side * 0.75, -0.55)))
        sleeve = outfit["jacket"]
        parts.append(sweep([joint, joint.lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.5), wrist], [0.058 * k, 0.051 * k, 0.045 * k, 0.044 * k, 0.037 * k], sleeve, segments=14, per=3))
        parts.append(ellipsoid(joint + UP * 0.008 * k, (0.062 * k, 0.06 * k, 0.058 * k), outfit["panel"], count=16, rows=8))
        if outfit.get("armour"):
            parts.append(ellipsoid(elbow + (elbow - joint.lerp(wrist, 0.5)).normalized() * 0.008 * k, (0.047 * k, 0.047 * k, 0.047 * k), outfit["panel"], count=12, rows=6))
        forearm = (wrist - elbow).normalized()
        parts.append(sweep([wrist - forearm * 0.075 * k, wrist + forearm * 0.005 * k], [0.046 * k, 0.04 * k], outfit["gloves"], segments=14, per=1))
        axis = vec(axes.get(side, Vector((0, side, 0))))
        parts.extend(hand(grip, axis, wrist, outfit["gloves"], k))
        pose[f"elbow_{side}"] = elbow
        pose[f"wrist_{side}"] = wrist
    for side, peg in ((-1, right_peg), (1, left_peg)):
        hip = pelvis + LEFT * side * BODY["hip_half"] * k
        mode = foot or ("arch" if peg.x > pelvis.x + 0.3 else "ball")
        contact = peg + UP * 0.013
        reach = (BODY["thigh"] + BODY["shin"]) * k * 0.97
        base = 4 if mode == "ball" else -6
        for pitch_degrees in range(base, 56, 4):
            forward, up, left = foot_frame(math.radians(toe_out), math.radians(pitch_degrees), side)
            heel = contact - forward * BODY[mode] * k
            ankle = heel + forward * BODY["heel_to_ankle"] * k + up * BODY["ankle_up"] * k
            if (ankle - hip).length <= reach:
                break
        knee, ankle_end = two_bone(hip, ankle, BODY["thigh"] * k, BODY["shin"] * k, Vector((1.0, side * 0.32, 0.55)))
        heel = heel + (ankle_end - ankle)
        ankle = ankle_end
        trousers = [hip, hip.lerp(knee, 0.5), knee, knee.lerp(ankle, 0.35), knee.lerp(ankle, 0.7), ankle]
        radii = [0.09 * k, 0.075 * k, 0.058 * k, 0.056 * k, 0.048 * k, 0.046 * k]
        parts.append(sweep(trousers, radii, outfit["trousers"], segments=16, per=3))
        top = outfit["boot_top"]
        shaft_top = knee.lerp(ankle, top)
        tall = top < 0.7
        shaft_r = (0.056 - 0.01 * top + (0.006 if tall else -0.004)) * k
        parts.append(sweep([shaft_top, shaft_top.lerp(ankle, 0.5), ankle + (ankle - knee).normalized() * 0.02 * k], [shaft_r, shaft_r * 0.92, 0.05 * k], outfit["boots"], segments=16, per=2))
        if outfit.get("armour"):
            parts.append(ellipsoid(knee + (knee - hip.lerp(ankle, 0.5)).normalized() * 0.03 * k, (0.05 * k, 0.045 * k, 0.05 * k), outfit["panel"], count=12, rows=6))
        parts.extend(boot(heel, forward, up, left, outfit, k))
        pose[f"knee_{side}"] = knee
        pose[f"ankle_{side}"] = ankle
    neck_dir = (along * 0.6 + UP).normalized()
    centre = neck_base + neck_dir * BODY["neck"] * k
    pitch = math.radians(head_pitch)
    head_forward = Vector((math.cos(pitch), 0, -math.sin(pitch)))
    head_up = Vector((math.sin(pitch), 0, math.cos(pitch)))
    head = Head(centre, head_forward, head_up, kind)
    parts.append(sweep([neck_base - neck_dir * 0.03 * k, centre - head_up * 0.07 * k], 0.05 * k, outfit["skin"] if kind == "open" else "lining", segments=12, per=1))
    parts.append(sweep([neck_base - along * 0.02 * k, neck_base + neck_dir * 0.035 * k], [0.082 * k, 0.07 * k], outfit["jacket"], segments=16, per=1))
    parts.extend(helmet(head, outfit))
    pose["head"] = centre
    return parts, pose
