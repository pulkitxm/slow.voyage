import math

from mathutils import Vector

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
    slot,
    sweep,
    triple_clamp,
    v,
)

PAINT = "#6a1518"

WHEELBASE = 1.398
RAKE = 24.0
TRAIL = 0.106

GLOSS_BLACK = register_material("interceptor650_gloss_black", "#0d0e0f", roughness=0.18, metallic=0.25)
STAINLESS = register_material("interceptor650_stainless", "#c9c8c3", roughness=0.24, metallic=0.95)
GOLD = register_material("interceptor650_gold", "#c2a256", roughness=0.3, metallic=0.85)
SEAT = register_material("interceptor650_seat", "#141414", roughness=0.62, metallic=0.0)
STITCH = register_material("interceptor650_fine_stitch", "#3d3d3a", roughness=0.85, metallic=0.0)
CREAM = register_material("interceptor650_cream", "#ece3cf", roughness=0.35, metallic=0.1)
TONE = register_material("interceptor650_tone", "#e6e1d3", roughness=0.22, metallic=0.05)
BADGE_RED = register_material("interceptor650_badge_red", "#b3171c", roughness=0.3, metallic=0.2)
BADGE_GOLD = register_material("interceptor650_badge_gold", "#d7a630", roughness=0.3, metallic=0.75)
LETTER_WHITE = register_material("interceptor650_letters", "#f2f0ea", roughness=0.4, metallic=0.0)
RIM = register_material("interceptor650_rim", "#141516", roughness=0.3, metallic=0.6)
HUB = register_material("interceptor650_hub", "#1c1d1f", roughness=0.4, metallic=0.5)
SPOKE = register_material("interceptor650_spoke", "#c4c7c9", roughness=0.25, metallic=0.95)
CASE_BLACK = register_material("interceptor650_case_black", "#151617", roughness=0.5, metallic=0.3)
GAITER = register_material("interceptor650_gaiter", "#121212", roughness=0.75, metallic=0.0)
TYRE = register_material("interceptor650_tyre", "#0b0c0c", roughness=0.55, metallic=0.0)
TYRE_WALL = register_material("interceptor650_tyre_wall", "#0d0e0e", roughness=0.45, metallic=0.0)
BARREL = register_material("interceptor650_barrel", "#101112", roughness=0.62, metallic=0.1)
RESERVOIR = register_material("interceptor650_reservoir", "#d9d6cc", roughness=0.4, metallic=0.0)


def side_plate(points, inner, side, depth, material, round=0.0):
    y0 = inner if side > 0 else -inner - depth
    return plate(points, material, origin=(0, y0, 0), u=(1, 0, 0), w=(0, 0, 1), depth=depth, round=round)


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


def spline(table, x):
    if x <= table[0][0]:
        return table[0][1]
    if x >= table[-1][0]:
        return table[-1][1]
    last = len(table) - 1

    def slope(j):
        a = table[max(j - 1, 0)]
        b = table[min(j + 1, last)]
        return (b[1] - a[1]) / (b[0] - a[0])

    i = 0
    while table[i + 1][0] < x:
        i += 1
    (x0, y0), (x1, y1) = table[i], table[i + 1]
    h = x1 - x0
    t = (x - x0) / h
    m0 = slope(i) * h
    m1 = slope(i + 1) * h
    return (2 * t**3 - 3 * t**2 + 1) * y0 + (t**3 - 2 * t**2 + t) * m0 + (-2 * t**3 + 3 * t**2) * y1 + (t**3 - t**2) * m1


def fillet(points, radius, steps=3):
    out = []
    count = len(points)
    for i in range(count):
        p = Vector(points[i])
        a = Vector(points[i - 1])
        b = Vector(points[(i + 1) % count])
        r = min(radius, (a - p).length * 0.45, (b - p).length * 0.45)
        pa = p + (a - p).normalized() * r
        pb = p + (b - p).normalized() * r
        for k in range(steps + 1):
            t = k / steps
            q = pa * (1 - t) ** 2 + p * 2 * t * (1 - t) + pb * t * t
            out.append((q.x, q.y))
    return out


TANK_TOP = [(0.545, 0.812), (0.6, 0.848), (0.7, 0.903), (0.8, 0.936), (0.9, 0.948), (0.98, 0.938), (1.04, 0.912), (1.075, 0.872), (1.093, 0.822), (1.1, 0.8)]
TANK_BOTTOM = [(0.545, 0.735), (0.6, 0.724), (0.8, 0.72), (1.0, 0.722), (1.06, 0.732), (1.09, 0.762), (1.1, 0.785)]
TANK_HALF = [(0.545, 0.08), (0.6, 0.11), (0.7, 0.133), (0.82, 0.146), (0.92, 0.149), (1.0, 0.141), (1.05, 0.122), (1.08, 0.092), (1.094, 0.052), (1.1, 0.014)]
TANK_COUNT = 40
TANK_SQUARE = 2.6
TANK_MID = 0.42
KNEE_DEPTH = 0.026
KNEE_TOP = 0.86


def tank_heights(count=TANK_COUNT):
    return [TANK_MID + (1 - TANK_MID) * p.y if p.y > 0 else TANK_MID + TANK_MID * p.y for p in ellipse(1.0, 1.0, 1.0, n=TANK_SQUARE, count=count)]


def split_height():
    best = None
    for h, p in zip(tank_heights(), ellipse(1.0, 1.0, 1.0, n=TANK_SQUARE, count=TANK_COUNT)):
        if p.x > 0 and (best is None or abs(h - 0.31) < abs(best - 0.31)):
            best = h
    return best


SPLIT = split_height()


def knee_front(h):
    return 0.768 + 0.034 * math.sin(math.pi * min(1.0, max(0.0, (h - SPLIT) / (KNEE_TOP - SPLIT))))


def knee(x, h):
    if h <= SPLIT + 1e-4 or h >= KNEE_TOP:
        return 0.0
    front = knee_front(h)
    return KNEE_DEPTH * (1 - smooth(front - 0.016, front + 0.004, x))


def tank_section(x, count=TANK_COUNT):
    top = spline(TANK_TOP, x)
    bottom = spline(TANK_BOTTOM, x)
    half = spline(TANK_HALF, x)
    mid = bottom + (top - bottom) * TANK_MID
    points = []
    for p, h in zip(ellipse(half, top - mid, mid - bottom, n=TANK_SQUARE, count=count), tank_heights(count)):
        tuck = 1 - 0.3 * smooth(0.22, 0.0, h)
        y = p.x * tuck
        if abs(y) > 1e-6:
            y = math.copysign(max(abs(y) - knee(x, h), abs(y) * 0.4), y)
        points.append(Vector((y, p.y + mid)))
    return points


def tank_surface(x, z):
    best = None
    for p in tank_section(x, 96):
        if p.x > 0:
            d = abs(p.y - z)
            if best is None or d < best[0]:
                best = (d, p.x)
    return best[1]


def tank_stations():
    xs = [0.548 + (1.08 - 0.548) * k / 29 for k in range(30)]
    return xs + [1.088, 1.094, 1.098, 1.1]


def build_tank(rig):
    stations = tank_stations()
    rings = [[v(x, p.x, p.y) for p in tank_section(x)] for x in stations]
    bm = loft(rings, "body", along=1)
    tone = slot(TONE)
    for face in bm.faces:
        c = face.calc_center_median()
        if c.x < stations[0] + 1e-4 or c.x > stations[-1] - 1e-4:
            continue
        top = spline(TANK_TOP, c.x)
        bottom = spline(TANK_BOTTOM, c.x)
        if (c.z - bottom) / (top - bottom) < SPLIT - 1e-3:
            face.material_index = tone
    rig.add(bm)
    heights = tank_heights()
    column = min((j for j, p in enumerate(ellipse(1.0, 1.0, 1.0, n=TANK_SQUARE, count=TANK_COUNT)) if p.x > 0), key=lambda j: abs(heights[j] - SPLIT))
    stripe = []
    for x in stations[:-1]:
        p = tank_section(x)[column]
        stripe.append(v(x, p.x + 0.0012, p.y))
    rig.add(sweep(stripe, 0.0024, GOLD, segments=6, per=1), mirror=True)
    cap = v(0.9, 0, 0.948)
    rig.add(revolve([(0.0, -0.01), (0.04, -0.01), (0.04, 0.004), (0.037, 0.012), (0.03, 0.016), (0.0, 0.017)], "chrome", origin=cap, axis=(0.05, 0, 1), segments=24, per=1))
    rig.add(disc(cap + v(0.0, 0, 0.017), (0, 0, 1), 0.012, 0.004, "chrome", segments=12))
    for side in (-1, 1):
        rig.add(badge(side))


def surface_grid(outline_rows, side, lift, columns=7):
    grid = []
    for z, x0, x1 in outline_rows:
        row = []
        for k in range(columns):
            x = x0 + (x1 - x0) * k / (columns - 1)
            y = tank_surface(x, z) + lift
            row.append(v(x, side * y, z))
        grid.append(row)
    if side < 0:
        grid = [list(reversed(row)) for row in grid]
    return grid


def badge_rows(cx, cz, w, h, scale=1.0, rows=10):
    out = []
    for k in range(rows + 1):
        t = 0.5 - 0.5 * math.cos(math.pi * k / rows)
        z = cz + h * scale * (0.5 - t)
        s = 2 * t - 1
        round_part = math.sqrt(max(0.0, 1 - s * s))
        point = 1 - 0.35 * max(0.0, -s) ** 1.5
        half = max(0.003, w * scale * 0.5 * round_part * point)
        out.append((z, cx - half, cx + half))
    return out


def text_band(cx, cz, width, height, rows=3):
    return [(cz + height * (0.5 - k / rows), cx - width / 2, cx + width / 2) for k in range(rows + 1)]


def badge(side):
    cx = 0.94
    cz = 0.83
    bm = shell(surface_grid(badge_rows(cx, cz, 0.11, 0.08), side, 0.0022, 9), 0.003, "chrome")
    merge(bm, shell(surface_grid(badge_rows(cx, cz - 0.001, 0.11, 0.08, 0.86), side, 0.0042, 9), 0.002, CREAM))
    merge(bm, shell(surface_grid(text_band(cx - 0.002, cz + 0.011, 0.05, 0.012), side, 0.0056), 0.0015, BADGE_RED))
    merge(bm, shell(surface_grid(text_band(cx + 0.001, cz - 0.009, 0.072, 0.014), side, 0.0056), 0.0015, BADGE_RED))
    merge(bm, shell(surface_grid(text_band(cx, cz + 0.028, 0.014, 0.008, 2), side, 0.0056, 3), 0.0015, BADGE_GOLD))
    return bm


def build_seat(rig):
    def top(x):
        return interp([(-0.108, 0.83), (-0.09, 0.85), (-0.06, 0.858), (0.1, 0.853), (0.3, 0.84), (0.45, 0.832), (0.565, 0.818)], x)

    def half(x):
        return interp([(-0.108, 0.05), (-0.095, 0.105), (-0.06, 0.128), (0.1, 0.138), (0.3, 0.145), (0.45, 0.14), (0.565, 0.095)], x)

    up = 0.05
    square = 3.4
    xs = [-0.108 + (0.568 + 0.108) * (k / 16) for k in range(17)]
    xs = [-0.108, -0.1, -0.09] + [x for x in xs if x > -0.085]
    rings = []
    for x in xs:
        t = top(x)
        hw = half(x)
        down = max(0.03, t - up - 0.728)
        rings.append(ring(v(x, 0, t - up), LEFT, UP, ellipse(hw, up, down, n=square, count=24)))
    rig.add(loft(rings, SEAT, along=1))

    def surface(x, y):
        hw = half(x)
        r = min(0.999, abs(y) / hw)
        return top(x) - up + up * (1 - r**square) ** (1 / square)

    for side in (-1, 1):
        points = [v(x, side * (half(x) * 0.965 + 0.001), top(x) - 0.02) for x in xs[3:-1]]
        rig.add(sweep(points, 0.0011, STITCH, segments=4, per=2))
    pitch = 0.068
    for k in range(-4, 14):
        for direction in (-1, 1):
            points = []
            for s in range(9):
                yy = -0.14 + 0.28 * s / 8
                x = pitch * k + direction * yy - 0.05
                if x < -0.07 or x > 0.53:
                    continue
                if abs(yy) > half(x) * 0.84:
                    continue
                points.append(v(x, yy, surface(x, yy) + 0.0004))
            if len(points) >= 2:
                rig.add(sweep(points, 0.0008, STITCH, segments=3, per=1))


def build_frame(rig, steer):
    head_top = steer.at_height(0.93)
    head_low = steer.at_height(0.76)
    rig.add(sweep([head_low - steer.direction * 0.02, head_top + steer.direction * 0.015], 0.032, "frame_black", per=1, segments=16))
    spine = [head_top + v(-0.02, 0, -0.03), v(0.9, 0, 0.84), v(0.68, 0, 0.74), v(0.56, 0, 0.705)]
    rig.add(sweep(spine, 0.024, "frame_black", per=4))
    for side in (-1, 1):
        y = side * 0.085
        rail = [v(0.56, y, 0.71), v(0.3, side * 0.1, 0.715), v(0.0, side * 0.1, 0.725), v(-0.18, side * 0.095, 0.745), v(-0.24, side * 0.07, 0.75)]
        rig.add(sweep(rail, 0.0135, "frame_black", per=3, segments=10))
        rear_post = [v(0.565, side * 0.085, 0.715), v(0.54, side * 0.1, 0.6), v(0.51, side * 0.1, 0.46), v(0.505, side * 0.1, 0.36), v(0.525, side * 0.1, 0.26), v(0.56, side * 0.1, 0.205)]
        rig.add(sweep(rear_post, 0.016, "frame_black", per=3, segments=10))
        cradle = [head_low + v(0.01, side * 0.03, -0.02), v(1.0, side * 0.07, 0.6), v(0.985, side * 0.085, 0.42), v(0.975, side * 0.09, 0.26), v(0.93, side * 0.095, 0.2), v(0.75, side * 0.1, 0.19), v(0.6, side * 0.1, 0.195), v(0.56, side * 0.1, 0.205)]
        rig.add(sweep(cradle, 0.016, "frame_black", per=3, segments=10))
        stay = [v(0.25, side * 0.1, 0.716), v(0.36, side * 0.102, 0.53), v(0.49, side * 0.1, 0.385)]
        rig.add(sweep(stay, 0.0135, "frame_black", per=2, segments=10))
        brace = [v(0.2, side * 0.1, 0.72), v(0.14, side * 0.11, 0.69)]
        rig.add(sweep(brace, 0.015, "frame_black", per=1))
        rig.add(side_plate([(0.5, 0.37), (0.58, 0.39), (0.58, 0.46), (0.505, 0.46)], 0.106, side, 0.008, "frame_black", round=0.002))
    rig.add(sweep([v(0.56, -0.1, 0.205), v(0.56, 0.1, 0.205)], 0.015, "frame_black", per=1))
    rig.add(sweep([v(0.54, -0.095, 0.6), v(0.54, 0.095, 0.6)], 0.013, "frame_black", per=1))
    for side in (-1, 1):
        hoop = [v(-0.03, side * 0.1, 0.74), v(-0.085, side * 0.104, 0.8), v(-0.118, side * 0.104, 0.858), v(-0.148, side * 0.1, 0.852), v(-0.158, side * 0.096, 0.8), v(-0.16, side * 0.094, 0.752)]
        rig.add(sweep(hoop, 0.0085, "frame_black", per=3, segments=8))
    rig.add(sweep([v(-0.152, -0.098, 0.835), v(-0.165, 0.0, 0.835), v(-0.152, 0.098, 0.835)], 0.0085, "frame_black", per=3, segments=8))
    return head_top, head_low


PANEL = [(0.266, 0.7), (0.522, 0.7), (0.478, 0.505), (0.35, 0.505)]


def build_side_panels(rig):
    shape = fillet(PANEL, 0.022, 3)
    gusset = fillet([(0.345, 0.515), (0.49, 0.515), (0.478, 0.43), (0.46, 0.395), (0.44, 0.395), (0.39, 0.45)], 0.01, 2)
    for side in (-1, 1):
        y0 = side * 0.09
        y1 = side * 0.117
        rig.add(extrude_outline(shape, min(y0, y1), max(y0, y1), GLOSS_BLACK, round=0.008))
        rig.add(extrude_outline(gusset, min(side * 0.088, side * 0.106), max(side * 0.088, side * 0.106), "frame_black", round=0.003))
        rig.add(disc(v(0.405, side * 0.107, 0.47), (0, side, 0), 0.012, 0.004, "polished", segments=12))
        centre = v(0.4, side * 0.1185, 0.625)
        rig.add(disc(centre, (0, side, 0), 0.02, 0.003, BADGE_GOLD, segments=20))
        rig.add(disc(centre + v(0, side * 0.0018, 0), (0, side, 0), 0.0135, 0.002, GLOSS_BLACK, segments=20))
        rig.add(side_plate([(0.345, 0.619), (0.455, 0.619), (0.455, 0.631), (0.345, 0.631)], 0.118, side, 0.0035, LETTER_WHITE))
        for x0, x1 in ((0.322, 0.345), (0.455, 0.478)):
            rig.add(side_plate([(x0, 0.6225), (x1, 0.6225), (x1, 0.6275), (x0, 0.6275)], 0.118, side, 0.0035, BADGE_RED))
    rig.add(extrude_outline([(0.29, 0.7), (0.53, 0.7), (0.5, 0.48), (0.38, 0.48)], -0.088, 0.088, "frame_black", round=0.01))
    rig.add(extrude_outline([(0.31, 0.5), (0.49, 0.5), (0.475, 0.415), (0.34, 0.4)], -0.075, 0.075, CASE_BLACK, round=0.008))
    reservoir = v(0.3, -0.122, 0.47)
    rig.add(rod(reservoir - v(0, 0, 0.02), reservoir + v(0, 0, 0.018), 0.015, RESERVOIR, segments=12))
    rig.add(disc(reservoir + v(0, 0, 0.021), (0, 0, 1), 0.016, 0.006, "engine_black", segments=12))
    rig.add(side_plate([(0.285, 0.43), (0.315, 0.43), (0.315, 0.455), (0.285, 0.455)], 0.106, -1, 0.006, "frame_black"))
    rig.add(sweep([reservoir - v(0, 0, 0.02), reservoir + v(0.03, -0.005, -0.07), v(0.38, -0.135, 0.37)], 0.004, "rubber", segments=5, per=3))


def dome(points, inner, depth, side, material, count=40, cap=0.6):
    shape = outline([Vector(p) for p in points], count, True)
    centre = sum(shape, Vector((0, 0))) / len(shape)
    rings = []
    for t, scale in ((0.0, 1.0), (0.2, 1.0), (0.42, 0.985), (0.62, 0.95), (0.78, 0.89), (0.9, 0.8), (0.97, 0.7), (1.0, cap)):
        y = side * (inner + depth * t)
        rings.append([v(centre.x + (p.x - centre.x) * scale, y, centre.y + (p.y - centre.y) * scale) for p in shape])
    if side < 0:
        rings = [list(reversed(r)) for r in rings]
    return loft(rings, material), centre


def script(rig, x0, x1, z, y, side):
    heights = [0.016, 0.011, 0.009, 0.013, 0.011, 0.0, 0.016, 0.01, 0.012, 0.014, 0.009, 0.011, 0.015]
    step = (x1 - x0) / len(heights)
    for k, h in enumerate(heights):
        if h <= 0:
            continue
        x = x0 + step * (k + 0.5)
        lean = 0.003
        rig.add(side_plate([(x - step * 0.3, z - h / 2), (x + step * 0.25, z - h / 2), (x + step * 0.3 + lean, z + h / 2), (x - step * 0.25 + lean, z + h / 2)], y, side, 0.0018, "brushed"))


def build_engine(rig):
    case = [(0.53, 0.47), (0.6, 0.49), (0.9, 0.49), (0.945, 0.44), (0.95, 0.3), (0.925, 0.22), (0.86, 0.19), (0.66, 0.185), (0.57, 0.215), (0.528, 0.29)]
    rig.add(extrude_outline(case, -0.112, 0.112, CASE_BLACK, round=0.015, count=40, smooth=True))
    rig.add(extrude_outline([(0.6, 0.2), (0.88, 0.2), (0.865, 0.168), (0.62, 0.168)], -0.09, 0.09, CASE_BLACK, round=0.005))
    egg = [(0.52, 0.45), (0.6, 0.468), (0.72, 0.472), (0.82, 0.462), (0.89, 0.437), (0.913, 0.34), (0.89, 0.258), (0.8, 0.224), (0.68, 0.22), (0.57, 0.245), (0.512, 0.33)]
    right, centre = dome(egg, 0.108, 0.046, -1, "chrome")
    rig.add(right)
    top = 0.108 + 0.046
    script(rig, 0.6, 0.748, 0.36, top, -1)
    rig.add(cover(v(0.68, -top + 0.002, 0.262), 0.022, 0.008, "polished", axis=(0, -1, 0), dome=0.7, segments=16))
    for a in range(0, 360, 30):
        r = math.radians(a)
        p = v(centre.x + math.cos(r) * 0.203, -0.11, centre.y + math.sin(r) * 0.122)
        rig.add(dot(p + v(0, -0.002, 0), (0, -1, 0), 0.0055, "polished", sides=6))
    left_egg = [(0.6, 0.462), (0.75, 0.474), (0.87, 0.466), (0.915, 0.42), (0.92, 0.32), (0.89, 0.248), (0.8, 0.224), (0.7, 0.226), (0.63, 0.27), (0.598, 0.36)]
    left, _ = dome(left_egg, 0.108, 0.042, 1, "chrome")
    rig.add(left)
    sprocket_cover = [(0.53, 0.42), (0.6, 0.44), (0.62, 0.33), (0.58, 0.28), (0.53, 0.3)]
    rig.add(extrude_outline(sprocket_cover, 0.1, 0.14, CASE_BLACK, round=0.012, count=24, smooth=True))
    tilt = math.radians(8)
    axis = v(math.sin(tilt), 0, math.cos(tilt))
    base = v(0.8, 0, 0.485)
    rig.add(finned(base, axis, 0.084, (0.09, 0.128), (0.138, 0.166), 4, BARREL, "fin_edge", shape="square", corner=0.42, pitch_ratio=0.28, count=24))
    head = base + axis * 0.084
    rig.add(finned(head, axis, 0.094, (0.096, 0.134), (0.14, 0.168), 6, "alloy", "polished", shape="square", corner=0.42, pitch_ratio=0.36, taper=0.97, count=24))
    rocker = head + axis * 0.094
    forward = v(math.cos(tilt), 0, -math.sin(tilt))
    rings = []
    for h, hx, hy in ((0.0, 0.122, 0.16), (0.01, 0.122, 0.16), (0.02, 0.118, 0.156), (0.029, 0.108, 0.146), (0.036, 0.092, 0.13), (0.041, 0.068, 0.106), (0.044, 0.04, 0.078)):
        rings.append(ring(rocker + axis * h, forward, LEFT, rounded_rect(2 * hx, 2 * hy, min(hx, hy) * 0.9, 28)))
    rig.add(loft(rings, "polished", along=1))
    for side in (-1, 1):
        rig.add(rod(rocker + axis * 0.012 + v(0.0, side * 0.03, 0), rocker + axis * 0.012 + v(0.0, side * 0.13, 0), 0.006, "polished", segments=8))
        rig.add(rod(head + axis * 0.03 + v(0.08, side * 0.05, 0), head + axis * 0.03 + v(0.12, side * 0.05, 0.03), 0.008, "rubber", segments=8))
        tb = v(0.665, side * 0.1, 0.625)
        rig.add(side_plate([(tb.x - 0.04, tb.z - 0.045), (tb.x + 0.04, tb.z - 0.045), (tb.x + 0.045, tb.z + 0.05), (tb.x - 0.04, tb.z + 0.05)], 0.085, side, 0.06, "polished", round=0.012))
        rig.add(rod(v(0.665, side * 0.09, 0.625), v(0.72, side * 0.07, 0.62), 0.022, "engine_black", segments=12))
    cooler = [(0.0, 0.0), (0.05, 0.0), (0.05, 0.13), (0.0, 0.13)]
    origin = v(1.0, -0.09, 0.47)
    rig.add(plate(cooler, "grille", origin=origin, u=(math.sin(math.radians(14)), 0, math.cos(math.radians(14))), w=(-math.cos(math.radians(14)), 0, math.sin(math.radians(14))), depth=0.0))
    rig.add(extrude_outline([(1.005, 0.47), (1.05, 0.47), (1.08, 0.6), (1.035, 0.6)], -0.09, 0.09, "grille", round=0.004))
    for side in (-1, 1):
        rig.add(sweep([v(1.06, side * 0.08, 0.6), v(1.0, side * 0.1, 0.66), v(0.92, side * 0.12, 0.6), v(0.9, side * 0.13, 0.48)], 0.007, "engine_black", segments=6))
    rig.add(extrude_outline([(0.3, 0.53), (0.53, 0.53), (0.53, 0.69), (0.3, 0.69)], -0.085, 0.085, "engine_black", round=0.02))
    return head + axis * 0.05


MUFFLER_START = (0.275, 0.195, 0.322)
MUFFLER_END = (-0.26, 0.24, 0.47)


def build_exhaust(rig):
    for side in (-1, 1):
        start = v(MUFFLER_START[0], side * MUFFLER_START[1], MUFFLER_START[2])
        end = v(MUFFLER_END[0], side * MUFFLER_END[1], MUFFLER_END[2])
        direction = (end - start).normalized()
        header = [
            v(0.925, side * 0.055, 0.6),
            v(0.975, side * 0.075, 0.585),
            v(1.02, side * 0.1, 0.53),
            v(1.035, side * 0.12, 0.42),
            v(1.03, side * 0.13, 0.3),
            v(1.0, side * 0.14, 0.215),
            v(0.94, side * 0.15, 0.18),
            v(0.8, side * 0.155, 0.172),
            v(0.62, side * 0.16, 0.18),
            v(0.48, side * 0.168, 0.212),
            v(0.38, side * 0.18, 0.262),
            start - direction * 0.035,
            start + direction * 0.006,
        ]
        rig.add(sweep(header, 0.0205, "chrome", segments=12, per=3))
        rig.add(muffler(start, end, [(0.0, 0.0225), (0.025, 0.024), (0.15, 0.046), (0.175, 0.048), (0.955, 0.048), (0.985, 0.0455), (1.0, 0.041)], STAINLESS, end_cap=STAINLESS, segments=24, per=2))
        rig.add(disc(end + direction * 0.001, direction, 0.024, 0.004, "engine_black", segments=16))
        rig.add(revolve([(0.0215, 0.0), (0.0235, 0.004), (0.0235, 0.012), (0.0215, 0.016)], "polished", origin=start + direction * 0.002, axis=direction, segments=16))
        rig.add(sweep([v(0.1, side * 0.13, 0.48), v(0.04, side * 0.19, 0.46), v(0.0, side * 0.212, 0.446)], 0.008, "frame_black", per=2))
    rig.add(sweep([v(0.96, -0.12, 0.185), v(0.96, 0.12, 0.185)], 0.012, "chrome", per=1))


def build_fork(rig, steer):
    top_z = 0.945
    low_z = 0.775
    d = steer.direction
    for side in (-1, 1):
        y = side * 0.098
        top = steer.leg(top_z) + v(0, y, 0)
        low = steer.leg(low_z) + v(0, y, 0)
        axle = rig.front_axle + v(0, y, 0)
        rig.add(rod(top + d * 0.012, low - d * 0.01, 0.0205, "frame_black", segments=16))
        rig.add(rod(top + d * 0.012, top + d * 0.03, 0.017, "chrome", segments=14))
        gaiter_top = low - d * 0.012
        gaiter_bottom = gaiter_top - d * 0.195
        span = (gaiter_top - gaiter_bottom).length
        folds = 10
        profile = [(0.0, 0.0), (0.03, 0.0)]
        for k in range(folds * 2 + 1):
            t = k / (folds * 2)
            r = (0.027 if k % 2 == 0 else 0.0355) - 0.004 * t
            profile.append((r, 0.006 + t * (span - 0.012)))
        profile += [(0.024, span), (0.0, span)]
        rig.add(revolve(profile, GAITER, origin=gaiter_bottom, axis=d, segments=16))
        slider_len = (gaiter_bottom - axle).length + 0.012
        rig.add(revolve([(0.0, -0.03), (0.022, -0.03), (0.029, -0.01), (0.03, 0.06), (0.0295, slider_len - 0.012), (0.026, slider_len), (0.0, slider_len)], GLOSS_BLACK, origin=axle, axis=d, segments=16, per=1))
        rig.add(rod(axle, axle + v(0, side * 0.02, 0), 0.012, "polished", segments=10))
        ear_a = steer.leg(0.905) + v(0, y, 0)
        ear_b = steer.leg(0.79) + v(0, y, 0)
        rig.add(rod(ear_a, ear_b, 0.025, "chrome", segments=16))
        rig.add(sweep([ear_b.lerp(ear_a, 0.35), ear_b.lerp(ear_a, 0.4) + v(0.06, side * 0.02, -0.005), v(1.205, side * 0.098, 0.86)], 0.008, "chrome", per=2, segments=8))
    for z, t in ((top_z, 0.028), (low_z, 0.03)):
        centre = steer.leg(z).lerp(steer.at_height(z), 0.5)
        rig.add(triple_clamp(centre, steer.direction, 0.098, "polished" if z == top_z else "frame_black", thickness=t, radius=0.03, stem=0.03))
    rig.add(caliper(rig.front_axle, 0.16, -0.075, angle=162, span=0.085, height=0.048, width=0.05, material="caliper_gold"))
    return steer.leg(top_z).lerp(steer.at_height(top_z), 0.5)


def build_fenders(rig, steer):
    def arc(centre, radius, a0, a1, width, steps, drop=0.0):
        grid = []
        for k in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * k / steps)
            row = []
            for j in range(7):
                s = (j - 3) / 3
                r = radius - drop * s * s
                row.append(v(centre.x + math.cos(a) * r, s * width / 2, centre.z + math.sin(a) * r))
            grid.append(row)
        return grid

    fa = rig.front_axle
    rig.add(shell(arc(fa, 0.344, 64, 156, 0.125, 18, 0.02), 0.0035, "chrome"))
    d = steer.direction
    for side in (-1, 1):
        for a in (74, 132):
            r = 0.333
            p = fa + v(math.cos(math.radians(a)) * r, 0, math.sin(math.radians(a)) * r)
            rig.add(sweep([v(p.x, side * 0.058, p.z), fa + v(math.cos(math.radians(a)) * 0.2, side * 0.085, math.sin(math.radians(a)) * 0.2), fa + v(0.0, side * 0.095, 0.035)], 0.0045, "polished", segments=6, per=2))
        a = math.radians(100)
        p = fa + v(math.cos(a) * 0.336, side * 0.05, math.sin(a) * 0.336)
        leg = fa + d * 0.19 + v(0, side * 0.098, 0)
        rig.add(loft_path([p, p.lerp(leg, 0.5) + v(0, side * 0.01, 0), leg - v(0, side * 0.026, 0)], rounded_rect(0.022, 0.006, 0.0025, 10), "polished", per=2, up=UP))
    ra = rig.rear_axle
    rig.add(shell(arc(ra, 0.342, 40, 128, 0.12, 16, 0.02), 0.0035, "chrome"))
    rig.add(plate([(-0.03, -0.065), (0.05, -0.07), (0.06, 0.07), (-0.02, 0.07)], "frame_black", origin=v(-0.26, 0, 0.7), u=(0, 1, 0), w=(1, 0, -1.6), depth=0.006))


def build_tail(rig):
    housing = v(-0.25, 0, 0.775)
    rig.add(sweep([v(-0.14, 0, 0.745), v(-0.2, 0, 0.752), v(-0.225, 0, 0.765)], 0.016, "frame_black", per=2))
    shapes = ((0.03, 0.07, 0.048), (0.012, 0.096, 0.058), (0.0, 0.1, 0.062), (-0.006, 0.1, 0.062), (-0.008, 0.093, 0.056))
    rig.add(loft([ring(housing + v(dx, 0, 0), LEFT, UP, rounded_rect(w, h, 0.014, 24)) for dx, w, h in shapes], "chrome", along=1))
    lens = loft([ring(housing + v(dx, 0, 0), LEFT, UP, rounded_rect(w, h, 0.013, 24)) for dx, w, h in ((-0.004, 0.092, 0.055), (-0.03, 0.092, 0.056), (-0.048, 0.088, 0.052), (-0.054, 0.078, 0.044))], "lens_tail", along=1)
    rig.taillight(lens)
    rig.add(plate([(-0.02, 0.0), (0.02, 0.0), (0.02, 0.06), (-0.02, 0.06)], "frame_black", origin=v(-0.262, -0.003, 0.69), u=(1, 0, 0), w=(0, 0, 1), depth=0.006))
    plate_origin = v(-0.285, 0, 0.67)
    dirv = Vector((-0.45, 0, -1)).normalized()
    rig.add(plate([(-0.09, 0.0), (0.09, 0.0), (0.09, 0.11), (-0.09, 0.11)], "frame_black", origin=plate_origin, u=(0, 1, 0), w=dirv, depth=0.006, round=0.002))
    rig.add(plate([(-0.083, 0.006), (0.083, 0.006), (0.083, 0.104), (-0.083, 0.104)], GLOSS_BLACK, origin=plate_origin + Vector((-1, 0, 0.45)).normalized() * 0.0065, u=(0, 1, 0), w=dirv, depth=0.002))
    outward = Vector((-1, 0, 0.45)).normalized()
    rig.add(disc(plate_origin + dirv * 0.055 + outward * 0.009, outward, 0.03, 0.002, "chrome", segments=20))
    rig.add(disc(plate_origin + dirv * 0.055 + outward * 0.0105, outward, 0.024, 0.002, GLOSS_BLACK, segments=20))
    for side in (-1, 1):
        rig.add(indicator(v(-0.235, side * 0.05, 0.73), v(-0.245, side * 0.15, 0.73), radius=0.015, stalk="chrome"))


GRIP_RISE = 0.02


def build_cockpit(rig, steer, clamp):
    d = steer.direction
    mount = clamp + d * 0.04
    gz = GRIP_RISE
    grips = []
    for side in (-1, 1):
        rig.add(rod(clamp + v(-0.01, side * 0.035, 0.0), clamp + v(-0.01, side * 0.035, 0.0) + d * 0.045, 0.012, "polished", segments=10))
    bar = []
    for side in (-1, 1):
        bar.append([
            mount + v(-0.01, side * 0.035, 0.0),
            mount + v(-0.02, side * 0.12, 0.008),
            mount + v(-0.055, side * 0.2, 0.016),
            mount + v(-0.1, side * 0.255, gz),
            mount + v(-0.13, side * 0.3, gz),
            mount + v(-0.14, side * 0.38, gz),
        ])
    path = list(reversed(bar[0])) + bar[1][1:]
    rig.add(sweep(path, 0.011, "chrome", segments=12, per=4))
    rig.add(sweep([mount + v(-0.04, -0.16, 0.012), mount + v(-0.035, 0.0, 0.022), mount + v(-0.04, 0.16, 0.012)], 0.008, "chrome", per=1, segments=10))
    for side in (-1, 1):
        inner = mount + v(-0.135, side * 0.31, gz)
        outer = mount + v(-0.14, side * 0.43, gz)
        rig.add(grip(inner, outer, radius=0.017, material="rubber", end="chrome"))
        grips.append(inner.lerp(outer, 0.45))
        cube = mount + v(-0.13, side * 0.285, gz)
        rig.add(rounded_box(cube, 0.045, 0.04, 0.05, "engine_black"))
        rig.add(lever(cube + v(0.02, side * 0.01, 0.0), cube + v(0.02, side * 0.18, -0.015) + v(0.04, 0, 0), material="polished", width=0.012))
        stalk_base = mount + v(-0.11, side * 0.27, gz - 0.002)
        rig.add(mirror(stalk_base, stalk_base + v(-0.04, side * 0.095, 0.2), radius=0.048, material="chrome", stalk="chrome", glass="mirror", facing=(-1, 0, 0.1)))
    reservoir = mount + v(-0.09, -0.22, gz + 0.03)
    rig.add(rod(reservoir - v(0, 0, 0.025), reservoir + v(0, 0, 0.02), 0.019, "engine_black", segments=12))
    rig.add(disc(reservoir + v(0, 0, 0.022), (0, 0, 1), 0.02, 0.006, "polished", segments=12))
    rig.add(sweep([rig.front_axle + v(-0.13, -0.09, 0.08), rig.front_axle + v(-0.1, -0.13, 0.3), steer.leg(0.8) + v(0.02, -0.14, 0.02), steer.leg(0.95) + v(0.0, -0.16, 0.06), reservoir + v(0.03, 0.0, -0.03)], 0.0045, "rubber", segments=5))
    for side in (-1, 1):
        centre = clamp + v(0.085, side * 0.058, 0.06)
        face = Vector((-0.55, 0, 0.85)).normalized()
        rig.add(revolve([(0.0, -0.06), (0.03, -0.058), (0.044, -0.035), (0.046, 0.0), (0.0, 0.0)], "engine_black", origin=centre, axis=face, segments=22, per=1))
        rig.add(revolve([(0.04, 0.0), (0.05, 0.0), (0.05, 0.008), (0.042, 0.012)], "chrome", origin=centre, axis=face, segments=22))
        rig.add(disc(centre + face * 0.004, face, 0.04, 0.003, "gauge", segments=22))
        rig.add(disc(centre + face * 0.0065, face, 0.03, 0.0015, CREAM, segments=18))
    rig.add(sweep([clamp + v(0.075, -0.058, 0.02), clamp + v(0.02, 0, 0.01), clamp + v(0.075, 0.058, 0.02)], 0.01, "engine_black", per=1, segments=8))
    return grips


def rounded_box(centre, sx, sy, sz, material):
    rings = []
    for h in (-sz / 2, -sz / 2 + 0.006, sz / 2 - 0.006, sz / 2):
        shrink = 0.006 if abs(abs(h) - sz / 2) < 1e-9 else 0.0
        rings.append(ring(centre + v(0, 0, h), LEFT, v(1, 0, 0), rounded_rect(sy - shrink, sx - shrink, 0.008, 16)))
    return loft(rings, material)


def build_lamps(rig, steer):
    centre = v(1.3, 0, 0.865)
    facing = Vector((1, 0, -0.03)).normalized()
    rig.add(revolve([(0.0, -0.125), (0.048, -0.118), (0.076, -0.098), (0.092, -0.066), (0.097, -0.036), (0.097, -0.02)], GLOSS_BLACK, origin=centre, axis=facing, segments=28, per=2))
    rig.add(revolve([(0.088, 0.004), (0.098, -0.026), (0.104, -0.02), (0.105, 0.004), (0.102, 0.014), (0.093, 0.018), (0.087, 0.012)], "chrome", origin=centre, axis=facing, segments=32, per=1))
    rig.headlight(revolve([(0.0, 0.012), (0.05, 0.011), (0.084, 0.007), (0.089, 0.0), (0.0, 0.0)], "lens_head", origin=centre, axis=facing, segments=28, per=1))
    across = Vector((0, 1, 0))
    upward = facing.cross(across).normalized() * -1
    pitch = 0.011
    for i in range(-6, 7):
        for j in range(-6, 7):
            a = i * pitch + (pitch * 0.5 if j % 2 else 0.0)
            b = j * pitch * 0.87
            r = math.hypot(a, b)
            if r > 0.078:
                continue
            lift = 0.012 - 0.001 * r / 0.05 if r < 0.05 else 0.011 - 0.004 * (r - 0.05) / 0.034
            rig.add(dot(centre + facing * (lift + 0.0006) + across * a + upward * b, facing, 0.0034, "lens_clear", sides=4))
    rig.add(disc(centre + facing * 0.0125, facing, 0.012, 0.003, "polished", segments=12))
    for side in (-1, 1):
        rig.add(rod(centre + v(-0.05, side * 0.085, 0), v(1.205, side * 0.098, 0.86), 0.008, "chrome", segments=8))
        rig.add(indicator(v(1.22, side * 0.115, 0.845), v(1.235, side * 0.19, 0.845), radius=0.017, stalk="chrome"))


def build_rear(rig):
    pivot = v(0.53, 0, 0.405)
    ra = rig.rear_axle
    for side in (-1, 1):
        y = side * 0.105
        rig.add(loft_path([v(pivot.x, y, pivot.z), v(0.3, y, 0.37), v(ra.x + 0.03, y, ra.z + 0.005), v(ra.x - 0.03, y, ra.z)], rounded_rect(0.026, 0.05, 0.012, 16), "frame_black", per=3, up=UP))
        rig.add(rod(ra + v(-0.035, y, 0), ra + v(0.0, y + side * 0.012, 0), 0.012, "polished", segments=8))
    rig.add(rod(v(pivot.x, -0.12, pivot.z), v(pivot.x, 0.12, pivot.z), 0.015, "polished", segments=10))
    rig.add(sweep([v(0.42, -0.105, 0.39), v(0.42, 0.105, 0.39)], 0.016, "frame_black", per=1))
    for side in (-1, 1):
        lower = v(0.075, side * 0.115, 0.4)
        upper = v(0.18, side * 0.115, 0.69)
        rig.add(shock(lower, upper, body_r=0.019, spring_r=0.03, wire_r=0.0058, coils=7, spring=(0.12, 0.62), body="chrome", spring_material="chrome", rod_material="chrome", eye="chrome", reservoir={"side": (-1.0, 0, 0.35), "radius": 0.024, "length": 0.1, "material": GOLD}))
    rig.add(chain_band(ra + v(0, 0.1, 0), 0.1, v(0.585, 0.1, 0.345), 0.042, 0.1))
    rig.add(loft_path([v(0.47, 0.115, 0.4), v(0.25, 0.12, 0.43), v(0.08, 0.12, 0.425)], rounded_rect(0.012, 0.05, 0.005, 12), "frame_black", per=3, up=UP))
    rig.add(caliper(ra, 0.12, -0.08, angle=118, span=0.07, height=0.042, width=0.045, material="engine_black"))


def chain_band(rear, rear_radius, front, front_radius, y):
    loop = resample(chain_path(rear, rear_radius, front, front_radius), 60, loop=True, smooth=False)
    rings = []
    count = len(loop)
    for i, p in enumerate(loop):
        q = loop[(i + 1) % count]
        o = loop[i - 1]
        t = (q - o).normalized()
        n = Vector((-t.y, t.x))
        rings.append(ring(Vector((p.x, y, p.y)), LEFT, Vector((n.x, 0, n.y)), rounded_rect(0.019, 0.011, 0.003, 8)))
    return loft(rings, "chain", caps=False, loop=True)


def build_controls(rig):
    pegs = []
    for side in (-1, 1):
        peg = v(0.39, side * 0.2, 0.36)
        rig.add(sweep([peg - v(0, side * 0.09, 0), peg + v(0, side * 0.045, 0)], 0.016, "rubber", per=1, segments=10))
        rig.add(side_plate(fillet([(0.36, 0.33), (0.43, 0.34), (0.48, 0.4), (0.47, 0.44), (0.42, 0.43)], 0.012, 2), 0.106, side, 0.012, "polished", round=0.003))
        pegs.append(peg + v(0, side * 0.01, 0.0))
        p_peg = v(0.07, side * 0.16, 0.47)
        rig.add(sweep([p_peg - v(0, side * 0.035, 0), p_peg + v(0, side * 0.035, 0)], 0.012, "rubber", per=1, segments=8))
    rig.add(sweep([v(0.43, -0.14, 0.37), v(0.53, -0.152, 0.35), v(0.62, -0.158, 0.325)], 0.008, "polished", per=2, segments=8))
    rig.add(rod(v(0.62, -0.15, 0.325), v(0.62, -0.19, 0.325), 0.012, "rubber", segments=8))
    rig.add(sweep([v(0.55, 0.17, 0.36), v(0.6, 0.175, 0.35), v(0.64, 0.175, 0.345)], 0.007, "polished", per=2, segments=8))
    rig.add(rod(v(0.64, 0.17, 0.345), v(0.64, 0.21, 0.345), 0.011, "rubber", segments=8))
    return pegs


def hub_carrier(offset, radius, bolts):
    bm = disc(v(0, offset, 0), LEFT, radius, 0.008, HUB, segments=32, inner=0.028)
    for k in range(bolts):
        t = 2 * math.pi * k / bolts
        merge(bm, disc(v(math.cos(t) * (radius - 0.008), offset, math.sin(t) * (radius - 0.008)), LEFT, 0.0055, 0.012, "polished", segments=8))
    return bm


def build():
    rig = Rig(
        WHEELBASE,
        front=dict(
            rim=18,
            width=0.1,
            aspect=0.9,
            kind="laced",
            rim_metal=RIM,
            spoke_metal=SPOKE,
            hub_metal=HUB,
            spokes=36,
            cross=3,
            flange=0.07,
            hub_radius=0.074,
            hub_width=0.055,
            crown=0.6,
            segments=36,
            tread=TYRE,
            wall=TYRE_WALL,
            rotors=[{"side": -1, "radius": 0.16, "inner": 0.105, "offset": 0.075, "holes": 30, "carrier": None}],
            extra=[hub_carrier(-0.075, 0.11, 6)],
        ),
        rear=dict(
            rim=18,
            width=0.13,
            aspect=0.7,
            kind="laced",
            rim_metal=RIM,
            spoke_metal=SPOKE,
            hub_metal=HUB,
            spokes=36,
            cross=3,
            flange=0.068,
            hub_radius=0.072,
            hub_width=0.06,
            crown=0.5,
            segments=36,
            tread=TYRE,
            wall=TYRE_WALL,
            rotors=[{"side": -1, "radius": 0.12, "inner": 0.075, "offset": 0.08, "holes": 18, "carrier": None}],
            sprocket_spec={"side": 1, "teeth": 46, "radius": 0.1, "offset": 0.1},
            extra=[hub_carrier(-0.08, 0.08, 5)],
        ),
        name="interceptor650",
    )
    offset = rig.front_radius * math.sin(math.radians(RAKE)) - TRAIL * math.cos(math.radians(RAKE))
    steer = rig.steering(RAKE, offset)
    build_frame(rig, steer)
    build_tank(rig)
    build_seat(rig)
    build_side_panels(rig)
    build_engine(rig)
    build_exhaust(rig)
    clamp = build_fork(rig, steer)
    build_fenders(rig, steer)
    build_tail(rig)
    build_lamps(rig, steer)
    build_rear(rig)
    grips = build_cockpit(rig, steer, clamp)
    pegs = build_controls(rig)
    rig.rider(v(0.3, 0, 0.835), grips, pegs, outfit="classic", helmet="open")
    return rig
