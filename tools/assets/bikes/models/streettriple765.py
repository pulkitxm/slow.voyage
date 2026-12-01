import math

from mathutils import Vector

from bikekit import (
    LEFT,
    UP,
    Rig,
    cable,
    caliper,
    chain,
    combine,
    cover,
    disc,
    ellipse,
    extrude_outline,
    fork_leg,
    grip,
    indicator,
    lever,
    loft,
    loft_path,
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
    wheel,
)

PAINT = "#a3121b"

GLOSS = register_material("streettriple765_gloss_black", "#0b0c0d", roughness=0.2, metallic=0.2)
SATIN = register_material("streettriple765_satin_black", "#17181a", roughness=0.5, metallic=0.3)
PANEL = register_material("streettriple765_storm_panel", "#26282b", roughness=0.35, metallic=0.35)
ENGINE = register_material("streettriple765_engine", "#2c2e31", roughness=0.42, metallic=0.55)
CAST = register_material("streettriple765_cast", "#5c6064", roughness=0.4, metallic=0.7)
ARM = register_material("streettriple765_swingarm", "#2a2c2f", roughness=0.38, metallic=0.6)
DISC = register_material("streettriple765_disc", "#c3c6c8", roughness=0.25, metallic=0.95)
SILVER = register_material("streettriple765_silver", "#b7bbbe", roughness=0.3, metallic=0.8)
LINE = register_material("streettriple765_line", "#d3d6d8", roughness=0.3, metallic=0.75)
WHEEL = register_material("streettriple765_wheel", "#111214", roughness=0.3, metallic=0.4)
LIP = register_material("streettriple765_rim_lip", "#a9adb1", roughness=0.2, metallic=0.95)
HEADER = register_material("streettriple765_header", "#a07444", roughness=0.3, metallic=0.85)
CAN = register_material("streettriple765_silencer", "#a2a6a9", roughness=0.36, metallic=0.9)
GOLD = register_material("streettriple765_ohlins_gold", "#c7921f", roughness=0.3, metallic=0.85)
SPRING = register_material("streettriple765_ohlins_spring", "#e9b70c", roughness=0.35, metallic=0.2)
FORK = register_material("streettriple765_fork", "#1a1b1d", roughness=0.35, metallic=0.6)
STANCHION = register_material("streettriple765_stanchion", "#b39a5c", roughness=0.18, metallic=0.9)
LENS = register_material("streettriple765_lens", "#a7b0b6", roughness=0.08, metallic=0.7)
STYLEMA = register_material("streettriple765_stylema", "#9a9ea2", roughness=0.32, metallic=0.75)
BREMBO = register_material("streettriple765_brembo", "#d01a1f", roughness=0.35, metallic=0.1)
SEAT = register_material("streettriple765_seat", "#1c1d1f", roughness=0.8, metallic=0.0)
SEAT_TOP = register_material("streettriple765_seat_top", "#2f3134", roughness=0.85, metallic=0.0)
RADIATOR = register_material("streettriple765_radiator", "#0e0f10", roughness=0.7, metallic=0.3)
REFLECTOR = register_material("streettriple765_reflector", "#e48a12", roughness=0.25, metallic=0.0)

WHEELBASE = 1.399
RAKE = 23.2
OFFSET = 0.029
PIVOT = v(0.585, 0, 0.49)
CANT = math.radians(12)
CYL_AXIS = v(math.sin(CANT), 0, math.cos(CANT))
CYL_FWD = v(math.cos(CANT), 0, -math.sin(CANT))
CYL_BASE = v(0.885, 0, 0.455)

GLYPHS = {
    "R": [[(0, 0), (0, 1), (0.55, 1), (0.72, 0.86), (0.72, 0.64), (0.55, 0.5), (0, 0.5)], [(0.32, 0.5), (0.72, 0)]],
    "S": [[(0.72, 0.88), (0.56, 1), (0.16, 1), (0, 0.86), (0.04, 0.62), (0.66, 0.42), (0.72, 0.18), (0.56, 0), (0.14, 0), (0, 0.12)]],
    "T": [[(0, 1), (0.72, 1)], [(0.36, 1), (0.36, 0)]],
    "E": [[(0.7, 1), (0, 1), (0, 0), (0.7, 0)], [(0, 0.5), (0.55, 0.5)]],
    "I": [[(0.1, 1), (0.1, 0)]],
    "P": [[(0, 0), (0, 1), (0.55, 1), (0.72, 0.86), (0.72, 0.64), (0.55, 0.5), (0, 0.5)]],
    "L": [[(0, 1), (0, 0), (0.62, 0)]],
    "7": [[(0, 1), (0.72, 1), (0.24, 0)]],
    "6": [[(0.66, 1), (0.24, 1), (0, 0.72), (0, 0.2), (0.16, 0), (0.56, 0), (0.72, 0.18), (0.72, 0.4), (0.56, 0.56), (0.16, 0.56), (0, 0.42)]],
    "5": [[(0.7, 1), (0.06, 1), (0, 0.56), (0.5, 0.6), (0.72, 0.42), (0.72, 0.16), (0.52, 0), (0, 0)]],
}
ADVANCE = {"I": 0.4}


def slab(points, ya, yb, material, **options):
    return extrude_outline(points, min(ya, yb), max(ya, yb), material, **options)


def spline(keys, per):
    out = []
    count = len(keys)
    for i in range(count - 1):
        p0 = keys[max(i - 1, 0)]
        p1 = keys[i]
        p2 = keys[i + 1]
        p3 = keys[min(i + 2, count - 1)]
        for k in range(per):
            t = k / per
            out.append(tuple(0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    out.append(tuple(keys[-1]))
    return out


def station_at(stations, x):
    ordered = sorted(stations, key=lambda st: st[0])
    if x <= ordered[0][0]:
        return ordered[0]
    for a, b in zip(ordered, ordered[1:]):
        if a[0] <= x <= b[0]:
            f = (x - a[0]) / max(1e-9, b[0] - a[0])
            return tuple(p + (q - p) * f for p, q in zip(a, b))
    return ordered[-1]


def body(stations, material, count=28):
    rings = []
    for st in stations:
        x, zc, half, top, bottom, n = st[:6]
        rings.append(ring(v(x, 0, zc), LEFT, UP, ellipse(half, top, bottom, n=n, count=count)))
    return loft(rings, material)


def section(station, angle):
    x, zc, half, top, bottom, n = station[:6]
    c = math.cos(angle)
    s = math.sin(angle)
    a = half * math.copysign(abs(c) ** (2 / n), c)
    b = (top if s >= 0 else bottom) * math.copysign(abs(s) ** (2 / n), s)
    return v(x, a, zc + b), v(x, 0, zc)


def patch(stations, x0, x1, a0, a1, material, lift=0.003, columns=8, thickness=0.002, rows=None):
    xs = sorted(st[0] for st in stations)
    span = (xs[-1] - xs[0]) / max(1, len(xs) - 1)
    rows = rows or max(2, int(round((x1 - x0) / span)) + 1)
    grid = []
    for i in range(rows):
        st = station_at(stations, x0 + (x1 - x0) * i / (rows - 1))
        line = []
        for j in range(columns + 1):
            point, centre = section(st, math.radians(a0 + (a1 - a0) * j / columns))
            offset = point - centre
            if offset.length > 1e-6:
                point = centre + offset * (1 + lift / offset.length)
            line.append(point)
        grid.append(line)
    return shell(grid, thickness, material)


def upper_profile(half, top, n, arc=18, flat=4):
    out = []
    for k in range(arc + 1):
        t = math.pi * k / arc
        c = math.cos(t)
        s = math.sin(t)
        out.append(Vector((half * math.copysign(abs(c) ** (2 / n), c), max(1e-5, top) * abs(s) ** (2 / n))))
    for k in range(1, flat):
        out.append(Vector((-half + 2 * half * k / flat, 0.0)))
    return out


def lower_profile(half, bottom, n, arc=12, flat=4):
    out = []
    for k in range(flat):
        out.append(Vector((half - 2 * half * k / flat, 0.0)))
    for k in range(arc):
        t = math.pi + math.pi * k / arc
        c = math.cos(t)
        s = math.sin(t)
        out.append(Vector((half * math.copysign(abs(c) ** (2 / n), c), -max(1e-5, bottom) * abs(s) ** (2 / n))))
    return out


def split_body(stations, upper, lower):
    top_rings = []
    low_rings = []
    for x, zc, half, top, bottom, ledge, nu, nl in stations:
        top_rings.append(ring(v(x, 0, zc), LEFT, UP, upper_profile(half, top, nu)))
        low_rings.append(ring(v(x, 0, zc), LEFT, UP, lower_profile(max(0.003, half - ledge), bottom, nl)))
    return loft(top_rings, upper), loft(low_rings, lower)


def split_point(stations, x, z, lift=0.0025):
    _, zc, half, top, bottom, ledge, nu, nl = station_at(stations, x)
    if z >= zc:
        f = min(0.995, (z - zc) / max(1e-5, top))
        y = half * (1 - f ** nu) ** (1 / nu)
        gy = (y / half) ** (nu - 1) / half
        gz = f ** (nu - 1) / top
    else:
        h = half - ledge
        f = min(0.995, (zc - z) / max(1e-5, bottom))
        y = h * (1 - f ** nl) ** (1 / nl)
        gy = (y / h) ** (nl - 1) / h
        gz = -(f ** (nl - 1)) / bottom
    normal = v(0, gy, gz).normalized()
    return v(x, y, z) + normal * lift, normal


def write(rig, text, place, size, material, radius=0.0016, slant=0.25, aspect=1.0):
    cursor = 0.0
    for letter in text:
        if letter == " ":
            cursor += 0.6
            continue
        for stroke in GLYPHS[letter]:
            points = [place((cursor + gx * aspect + gz * slant) * size, gz * size) for gx, gz in stroke]
            rig.add(sweep(points, radius, material, segments=4, per=1))
        cursor += ADVANCE.get(letter, 0.95) * aspect


def split_spokes(rim_r, hub_r, thickness, pairs=5, phase=0.0, dish=0.0):
    parts = []
    reach = rim_r - 0.022
    fork_r = hub_r + 0.042

    def arm(a0, a1, r0, r1, w0, w1, bend):
        points = []
        for k in range(5):
            t = k / 4
            angle = a0 + (a1 - a0) * t + bend * t * (1 - t) * 2
            r = r0 + (r1 - r0) * t
            points.append(Vector((math.cos(angle) * r, dish * t, math.sin(angle) * r)))
        profiles = [rounded_rect(w0 + (w1 - w0) * k / 4, thickness, 0.004, 8) for k in range(5)]
        parts.append(loft_path(points, profiles, WHEEL, per=1, up=LEFT))

    for n in range(pairs):
        base = phase + 2 * math.pi * n / pairs
        arm(base, base, hub_r * 0.85, fork_r + 0.014, 0.058, 0.064, 0.0)
        for sign in (-1, 1):
            arm(base + sign * 0.06, base + sign * 0.17 + 0.05, fork_r, reach, 0.032, 0.028, 0.02)
    return combine(*parts)


def carrier(offset, inner, hub_r, arms=6, buttons=10):
    parts = [disc(Vector((0, offset, 0)), LEFT, inner + 0.003, 0.006, SATIN, segments=32, inner=inner - 0.012)]
    parts.append(disc(Vector((0, offset, 0)), LEFT, hub_r, 0.008, SATIN, segments=16))
    for k in range(arms):
        a = 2 * math.pi * (k + 0.5) / arms
        parts.append(loft_path([Vector((math.cos(a) * hub_r * 0.8, offset, math.sin(a) * hub_r * 0.8)), Vector((math.cos(a) * (inner - 0.008), offset, math.sin(a) * (inner - 0.008)))], [rounded_rect(0.022, 0.006, 0.002, 8), rounded_rect(0.016, 0.006, 0.002, 8)], SATIN, per=1, up=LEFT))
    for k in range(buttons):
        a = 2 * math.pi * k / buttons
        parts.append(disc(Vector((math.cos(a) * inner, offset, math.sin(a) * inner)), LEFT, 0.0055, 0.009, LIP, segments=6))
    return combine(*parts)


def cast_wheel(rim, width, aspect, rim_width, hub_r, hub_w, thickness, crown, rotors, sprocket_spec=None, phase=0.0):
    rim_r = rim * 0.0254 / 2
    hub = revolve([(0, -hub_w - 0.012), (0.02, -hub_w - 0.012), (hub_r, -hub_w), (hub_r, hub_w), (0.02, hub_w + 0.012), (0, hub_w + 0.012)], WHEEL, segments=24)
    lips = [disc(Vector((0, side * (rim_width / 2 + 0.0045), 0)), LEFT, rim_r + 0.005, 0.002, LIP, segments=48, inner=rim_r - 0.004) for side in (-1, 1)]
    spokes = split_spokes(rim_r, hub_r, thickness, phase=phase)
    carriers = []
    specs = []
    for spec in rotors:
        spec = dict(spec)
        carriers.append(carrier(spec["offset"] * spec["side"], spec["inner"], spec.pop("carrier_hub"), spec.pop("arms"), spec.pop("buttons")))
        spec["carrier"] = None
        specs.append(spec)
    return wheel(rim=rim, width=width, aspect=aspect, kind="none", rim_width=rim_width, rim_metal=WHEEL, crown=crown, hub_width=hub_w, rotors=specs, sprocket_spec=sprocket_spec, extra=[hub, spokes] + lips + carriers)


def tank_stations():
    keys = [
        (0.50, 0.83, 0.105, 0.022, 0.03, 0.006, 2.4, 2.2),
        (0.535, 0.852, 0.122, 0.072, 0.045, 0.022, 2.6, 2.2),
        (0.59, 0.866, 0.135, 0.108, 0.058, 0.034, 2.8, 2.2),
        (0.67, 0.876, 0.152, 0.126, 0.066, 0.04, 3.0, 2.3),
        (0.76, 0.882, 0.176, 0.127, 0.068, 0.034, 3.0, 2.3),
        (0.85, 0.886, 0.196, 0.114, 0.064, 0.024, 3.0, 2.3),
        (0.93, 0.886, 0.205, 0.087, 0.055, 0.014, 3.0, 2.3),
        (0.99, 0.884, 0.188, 0.058, 0.045, 0.01, 2.8, 2.2),
        (1.035, 0.88, 0.135, 0.032, 0.034, 0.008, 2.6, 2.2),
        (1.065, 0.876, 0.055, 0.01, 0.018, 0.004, 2.4, 2.2),
    ]
    return spline(keys, 2)


def tank(rig):
    stations = tank_stations()
    upper, lower = split_body(stations, "body", PANEL)
    rig.add(upper)
    rig.add(lower)
    rig.add(disc(v(0.8, 0, 1.006), UP, 0.04, 0.006, LINE, segments=20, inner=0.03))
    rig.add(disc(v(0.8, 0, 1.006), UP, 0.031, 0.004, SATIN, segments=16))
    for side in (-1, 1):
        rs(rig, stations, side)
        badge(rig, stations, side)


def rs(rig, stations, side):
    size = 0.074
    start = 0.578
    length = 0.15

    def place(u, w):
        x = start + u if side < 0 else start + length - u
        point, _ = split_point(stations, x, 0.878 + w, 0.0025)
        return v(point.x, side * point.y, point.z)

    write(rig, "RS", place, size, LINE, radius=0.0022, slant=0.32, aspect=1.05)


def badge(rig, stations, side):
    point, normal = split_point(stations, 0.86, 0.955, 0.0)
    w = v(1, 0, 0).cross(normal).normalized()
    if side < 0:
        point = v(point.x, -point.y, point.z)
        normal = v(0, -normal.y, normal.z)
        w = v(0, -w.y, w.z)
    tri = [(-0.034, 0.016), (0.034, 0.016), (0.0, -0.026)]
    rig.add(plate(tri, LINE, origin=point, u=(1, 0, 0), w=w, depth=0.0035 * side))
    inner = [(-0.026, 0.011), (0.026, 0.011), (0.0, -0.019)]
    rig.add(plate(inner, GLOSS, origin=point + normal * 0.0035, u=(1, 0, 0), w=w, depth=0.0012 * side))


def shroud_edges(x):
    t = (x - 0.73) / (1.19 - 0.73)
    up = 0.866 - 0.141 * t
    low = 0.792 - 0.07 * t ** 0.8
    y_low = 0.182 + 0.03 * t
    y_up = 0.168 + 0.035 * t
    return up, low, y_low, y_up


def shroud_y(x, z):
    up, low, y_low, y_up = shroud_edges(x)
    t = min(1.0, max(0.0, (z - low) / max(1e-4, up - low)))
    return y_low + (y_up - y_low) * t + 0.012 * math.sin(math.pi * t)


def shrouds(rig):
    grid = []
    edge = []
    under = []
    for i in range(14):
        x = 0.73 + (1.19 - 0.73) * i / 13
        up, low, y_low, y_up = shroud_edges(x)
        if i == 13:
            low = up - 0.004
        row = []
        for k in range(6):
            t = k / 5
            z = low + (up - low) * t
            row.append(v(x, shroud_y(x, z), z))
        grid.append(row)
        edge.append(v(x, y_low + 0.0075, low + 0.002))
        if x < 1.13:
            under.append([v(x, y_low - 0.012 - 0.01 * s, low - 0.075 * (1 - (x - 0.73) / 0.5) * s - 0.004) for s in (0.0, 0.5, 1.0)])
    rig.add(shell(grid, 0.006, "body"), mirror=True)
    rig.add(sweep(edge[1:-1], 0.0022, LINE, segments=4, per=1), mirror=True)
    rig.add(shell(under, 0.005, PANEL), mirror=True)
    for side in (-1, 1):
        street(rig, side)


def street(rig, side):
    start = 0.925
    length = 0.15

    def place(u, w):
        x = start + u if side < 0 else start + length - u
        up, low, _, _ = shroud_edges(x)
        z = low + (up - low) * (0.2 + 0.62 * w / 0.022)
        return v(x, side * (shroud_y(x, z) + 0.0085), z)

    write(rig, "STREET", place, 0.022, LINE, radius=0.0013, slant=0.3)


def frame(rig, steer):
    head_low = steer.at_height(0.78)
    head_high = steer.at_height(0.95)
    rig.add(rod(head_low, head_high, 0.034, SATIN, segments=16))
    for side in (-1, 1):
        points = [head_low + v(-0.04, side * 0.06, 0.07), v(0.93, side * 0.13, 0.755), v(0.77, side * 0.15, 0.70), v(0.65, side * 0.152, 0.63)]
        rig.add(loft_path(points, [rounded_rect(0.04, 0.10, 0.012, 16), rounded_rect(0.045, 0.12, 0.014, 16), rounded_rect(0.045, 0.12, 0.014, 16), rounded_rect(0.05, 0.13, 0.014, 16)], SATIN, per=4, up=UP))
        pivot_plate = [(0.53, 0.66), (0.70, 0.66), (0.70, 0.57), (0.65, 0.38), (0.61, 0.34), (0.54, 0.36), (0.51, 0.46)]
        rig.add(slab(pivot_plate, side * 0.13, side * 0.162, SATIN, round=0.008, count=36, smooth=True))
        rig.add(disc(v(PIVOT.x, side * 0.166, PIVOT.z), LEFT, 0.018, 0.01, SILVER, segments=12))
    rig.add(rod(v(0.61, -0.15, 0.62), v(0.61, 0.15, 0.62), 0.025, SATIN, segments=10))


def subframe(rig):
    outer = [(0.53, 0.70), (0.53, 0.775), (0.33, 0.79), (0.31, 0.775), (0.35, 0.755), (0.47, 0.70)]
    insets = [[(0.505, 0.712), (0.505, 0.765), (0.42, 0.772)], [(0.40, 0.755), (0.395, 0.775), (0.35, 0.778)]]
    for side in (-1, 1):
        rig.add(slab(outer, side * 0.118, side * 0.132, CAST, round=0.004, steps=1))
        for inset in insets:
            rig.add(slab(inset, side * 0.131, side * 0.135, GLOSS))
        rig.add(sweep([v(0.33, side * 0.118, 0.755), v(0.26, side * 0.128, 0.68), v(0.205, side * 0.136, 0.615)], 0.012, SATIN, segments=8, per=2))
        hanger = [(0.215, 0.63), (0.195, 0.6), (0.165, 0.55), (0.14, 0.555), (0.18, 0.625)]
        rig.add(slab(hanger, side * 0.134, side * 0.146, SILVER))
        rig.add(rod(v(0.155, side * 0.146, 0.565), v(0.155, side * 0.195, 0.565), 0.009, SILVER, segments=8))
    rail = [v(0.5, 0, 0.75), v(0.36, 0, 0.765), v(0.16, 0, 0.79), v(-0.04, 0, 0.84)]
    rig.add(loft_path(rail, [rounded_rect(0.2, 0.04, 0.016, 16), rounded_rect(0.22, 0.05, 0.02, 16), rounded_rect(0.18, 0.045, 0.018, 16), rounded_rect(0.12, 0.035, 0.014, 16)], SATIN, per=2, up=UP))


def seat(rig):
    keys = [
        (0.545, 0.828, 0.06, 0.006, 0.02, 2.4),
        (0.50, 0.828, 0.11, 0.018, 0.025, 2.6),
        (0.42, 0.81, 0.145, 0.03, 0.03, 2.9),
        (0.32, 0.814, 0.152, 0.034, 0.035, 2.9),
        (0.24, 0.835, 0.14, 0.034, 0.04, 2.8),
        (0.18, 0.865, 0.11, 0.03, 0.04, 2.6),
        (0.15, 0.885, 0.07, 0.02, 0.03, 2.4),
    ]
    stations = spline(keys, 3)
    rig.add(body(stations, SEAT, 28))
    rig.add(patch(stations, 0.19, 0.52, 55, 125, SEAT_TOP, lift=0.0015, columns=8))


def tail_stations():
    keys = [
        (0.27, 0.78, 0.13, 0.05, 0.03, 0.006, 2.8, 2.2),
        (0.16, 0.832, 0.128, 0.09, 0.042, 0.008, 3.0, 2.2),
        (0.06, 0.872, 0.118, 0.088, 0.048, 0.008, 3.0, 2.2),
        (-0.04, 0.902, 0.102, 0.063, 0.044, 0.008, 3.0, 2.2),
        (-0.11, 0.925, 0.08, 0.037, 0.03, 0.007, 2.8, 2.2),
        (-0.145, 0.938, 0.05, 0.018, 0.015, 0.005, 2.6, 2.2),
        (-0.162, 0.945, 0.012, 0.004, 0.004, 0.002, 2.4, 2.2),
    ]
    return spline(keys, 2)


def tail(rig):
    stations = tail_stations()
    upper, lower = split_body(stations, "body", GLOSS)
    rig.add(upper)
    rig.add(lower)
    hump = [
        (-0.115, 0.958, 0.012, 0.004, 0.012, 2.4),
        (-0.08, 0.966, 0.05, 0.012, 0.014, 2.8),
        (0.02, 0.97, 0.066, 0.016, 0.016, 3.0),
        (0.10, 0.962, 0.07, 0.014, 0.016, 3.0),
        (0.16, 0.93, 0.03, 0.004, 0.02, 2.6),
    ]
    rig.add(body(spline(hump, 2), GLOSS, 20))
    line = []
    for k in range(9):
        x = 0.22 - 0.36 * k / 8
        st = station_at(stations, x)
        point, _ = split_point(stations, x, st[1] + st[3] * 0.62, 0.003)
        line.append(point)
    rig.add(sweep(line, 0.0018, LINE, segments=4, per=1), mirror=True)
    for side in (-1, 1):
        def place(u, w, side=side):
            x = 0.05 + u if side < 0 else 0.05 + 0.13 - u
            point, _ = split_point(stations, x, station_at(stations, x)[1] + 0.008 + w, 0.003)
            return v(point.x, side * point.y, point.z)

        write(rig, "765", place, 0.042, GLOSS, radius=0.003, slant=0.3)
    lens_w = v(-0.35, 0, 0.94).normalized()
    rig.add(plate(rounded_rect(0.105, 0.05, 0.016, 20), GLOSS, origin=v(-0.098, 0, 0.872), u=LEFT, w=lens_w, depth=0.026, round=0.005))
    rig.taillight(plate(rounded_rect(0.092, 0.04, 0.014, 20), "lens_tail", origin=v(-0.12, 0, 0.864), u=LEFT, w=lens_w, depth=0.012, round=0.004))
    arm = [v(0.02, 0, 0.85), v(-0.08, 0, 0.82), v(-0.17, 0, 0.77), v(-0.215, 0, 0.745)]
    rig.add(loft_path(arm, [rounded_rect(0.09, 0.03, 0.01, 12), rounded_rect(0.07, 0.026, 0.01, 12), rounded_rect(0.055, 0.024, 0.008, 12), rounded_rect(0.05, 0.022, 0.008, 12)], SATIN, per=3, up=UP))
    tilt = v(math.sin(math.radians(25)), 0, math.cos(math.radians(25)))
    base = v(-0.292, 0, 0.592)
    rig.add(plate([(-0.085, -0.005), (0.085, -0.005), (0.085, 0.172), (-0.085, 0.172)], SATIN, origin=base + v(0.004, 0, 0), u=LEFT, w=tilt, depth=0.004))
    rig.add(plate([(-0.08, 0), (0.08, 0), (0.08, 0.16), (-0.08, 0.16)], GLOSS, origin=base, u=LEFT, w=tilt, depth=0.003))
    for side in (-1, 1):
        rig.add(indicator(v(-0.2, side * 0.025, 0.752), v(-0.205, side * 0.1, 0.752), radius=0.011))
    rig.add(plate([(-0.03, 0), (0.03, 0), (0.03, 0.018), (-0.03, 0.018)], REFLECTOR, origin=base + v(-0.002, 0, -0.022), u=LEFT, w=tilt, depth=0.003))


def bolts(rig, centre, radius, count, phase=0.0, size=0.0055):
    for k in range(count):
        a = phase + 2 * math.pi * k / count
        rig.add(disc(centre + v(math.cos(a) * radius, 0, math.sin(a) * radius), LEFT, size, 0.006, SILVER, segments=6))


def cyl(s, f):
    return CYL_BASE + CYL_AXIS * s + CYL_FWD * f


def engine(rig):
    case = [(0.60, 0.555), (0.595, 0.34), (0.63, 0.26), (0.70, 0.225), (0.93, 0.215), (0.965, 0.25), (0.975, 0.42), (0.93, 0.5), (0.80, 0.55), (0.66, 0.59)]
    rig.add(slab(case, -0.14, 0.14, ENGINE, round=0.012, steps=1, count=28, smooth=True))
    sump = [(0.68, 0.24), (0.70, 0.185), (0.78, 0.165), (0.90, 0.17), (0.94, 0.2), (0.93, 0.25), (0.70, 0.26)]
    rig.add(slab(sump, -0.11, 0.11, SATIN, round=0.015, steps=1, count=20, smooth=True))
    block = [(p.x, p.z) for p in (cyl(0.0, -0.11), cyl(0.0, 0.105), cyl(0.15, 0.1), cyl(0.15, -0.1))]
    rig.add(slab(block, -0.15, 0.15, ENGINE, round=0.008, steps=1))
    head = [(p.x, p.z) for p in (cyl(0.145, -0.108), cyl(0.145, 0.11), cyl(0.215, 0.112), cyl(0.215, -0.104))]
    rig.add(slab(head, -0.148, 0.148, SATIN, round=0.008, steps=1))
    cam = [(p.x, p.z) for p in (cyl(0.21, -0.1), cyl(0.21, 0.104), cyl(0.24, 0.09), cyl(0.255, 0.03), cyl(0.25, -0.07))]
    rig.add(slab(cam, -0.13, 0.13, ENGINE, round=0.01, steps=1, count=20, smooth=True))
    for k in range(5):
        f = -0.075 + 0.037 * k
        rig.add(slab([(p.x, p.z) for p in (cyl(0.235, f - 0.005), cyl(0.235, f + 0.005), cyl(0.262, f + 0.004), cyl(0.262, f - 0.004))], -0.12, 0.12, SATIN, round=0.002, steps=1))
    for k in range(4):
        s = 0.025 + 0.032 * k
        rig.add(rod(cyl(s, -0.095) + v(0, -0.152, 0), cyl(s, 0.09) + v(0, -0.152, 0), 0.005, SATIN, segments=4), mirror=True)
    for k in range(3):
        s = 0.16 + 0.02 * k
        rig.add(rod(cyl(s, -0.09) + v(0, -0.15, 0), cyl(s, 0.095) + v(0, -0.15, 0), 0.0045, ENGINE, segments=4), mirror=True)
    clutch = v(0.70, -0.14, 0.47)
    rig.add(cover(clutch, 0.098, 0.04, ENGINE, axis=(0, -1, 0), dome=0.55, segments=24))
    rig.add(disc(clutch + v(0, -0.036, 0), LEFT, 0.06, 0.004, SATIN, segments=20, inner=0.052))
    rig.add(plate([(-0.03, 0.02), (0.03, 0.02), (0, -0.027)], SILVER, origin=clutch + v(0, -0.041, 0), u=(1, 0, 0), w=UP, depth=-0.003))
    rig.add(plate([(-0.022, 0.0145), (0.022, 0.0145), (0, -0.0195)], GLOSS, origin=clutch + v(0, -0.044, 0), u=(1, 0, 0), w=UP, depth=-0.0012))
    bolts(rig, clutch + v(0, -0.02, 0), 0.09, 8, 0.3)
    rig.add(cover(v(0.81, -0.14, 0.31), 0.052, 0.026, ENGINE, axis=(0, -1, 0), dome=0.5, segments=16))
    rig.add(cover(v(0.905, -0.14, 0.28), 0.04, 0.02, SATIN, axis=(0, -1, 0), dome=0.4, segments=14))
    rig.add(cover(v(0.69, 0.14, 0.44), 0.095, 0.035, ENGINE, axis=(0, 1, 0), dome=0.5, segments=18))
    rig.add(plate([(-0.026, 0.017), (0.026, 0.017), (0, -0.023)], SILVER, origin=v(0.69, 0.176, 0.44), u=(1, 0, 0), w=UP, depth=0.003))
    rig.add(slab([(0.58, 0.44), (0.66, 0.44), (0.68, 0.36), (0.6, 0.33)], 0.14, 0.165, SATIN, round=0.006, count=20, smooth=True))


def radiator(rig):
    lean = math.radians(16)
    rise = v(math.sin(lean), 0, math.cos(lean))
    front = v(math.cos(lean), 0, -math.sin(lean))
    centre = v(1.085, 0, 0.56)

    def surface(y, h, depth):
        return centre + rise * h + front * (depth - 0.09 * (y / 0.2) ** 2) + v(0, y, 0)

    cols = 9
    face = []
    for i in range(6):
        h = -0.15 + 0.3 * i / 5
        half = 0.2 if h < 0.08 else 0.2 - (h - 0.08) * 0.5
        face.append([surface(-half + 2 * half * j / (cols - 1), h, 0.02) for j in range(cols)])
    rig.add(shell(face, 0.045, RADIATOR))
    for k in range(10):
        h = -0.135 + 0.27 * k / 9
        half = 0.19 if h < 0.08 else 0.19 - (h - 0.08) * 0.5
        rig.add(sweep([surface(-half + 2 * half * j / 4, h, 0.067) for j in range(5)], 0.0025, SATIN, segments=4, per=2, caps=False))
    for side in (-1, 1):
        rig.add(sweep([surface(side * 0.2, -0.15, 0.04), surface(side * 0.2, 0.08, 0.04), surface(side * 0.165, 0.15, 0.04)], 0.014, GLOSS, segments=6, per=3))
    rig.add(sweep([surface(-0.2, -0.155, 0.04), surface(0.0, -0.155, 0.04), surface(0.2, -0.155, 0.04)], 0.011, GLOSS, segments=6, per=3))
    rig.add(sweep([cyl(0.2, 0.1) + v(0, 0.06, 0), cyl(0.2, 0.16) + v(0, 0.07, 0.01), surface(0.09, 0.1, 0.0)], 0.016, SATIN, segments=8, per=3))
    rig.add(sweep([cyl(0.04, 0.1) + v(0, -0.08, 0), surface(-0.12, -0.12, 0.0)], 0.014, SATIN, segments=8, per=1))


def exhaust(rig):
    port = cyl(0.17, 0.115)
    for y in (-0.075, 0.0, 0.075):
        points = [v(port.x - 0.01, y, port.z), v(port.x + 0.025, y, port.z - 0.05), v(1.035, y * 0.95, 0.44), v(1.012, y * 0.85, 0.3), v(0.96, y * 0.55, 0.205), v(0.87, y * 0.2, 0.172), v(0.8, -0.01, 0.165)]
        rig.add(sweep(points, 0.021, HEADER, segments=10, per=3))
    rig.add(sweep([v(0.82, -0.01, 0.165), v(0.72, -0.03, 0.175), v(0.64, -0.07, 0.205)], [0.04, 0.045, 0.042], HEADER, segments=14, per=3))
    rig.add(slab([(0.58, 0.15), (0.80, 0.14), (0.82, 0.25), (0.60, 0.26)], -0.11, 0.09, SATIN, round=0.02, count=24, smooth=True))
    path = [v(0.65, -0.075, 0.2), v(0.5, -0.125, 0.235), v(0.38, -0.155, 0.27), v(0.245, -0.165, 0.325)]
    profiles = [facet(0.08, 0.07), facet(0.11, 0.1), facet(0.15, 0.165), facet(0.15, 0.18)]
    rig.add(loft_path(path, profiles, CAN, per=3, up=UP))
    tip = path[-1]
    back = (path[-1] - path[-2]).normalized()
    rig.add(loft_path([tip - back * 0.004, tip + back * 0.045], [facet(0.156, 0.186), facet(0.14, 0.165)], GLOSS, per=1, up=UP))
    side_axis = UP.cross(back).normalized()
    up_axis = back.cross(side_axis).normalized()
    rig.add(plate(rounded_rect(0.034, 0.11, 0.014, 16), "grille", origin=tip + back * 0.046, u=side_axis, w=up_axis, depth=-0.003))
    rig.add(plate([(-0.016, 0.011), (0.016, 0.011), (0.0, -0.016)], SILVER, origin=tip + back * 0.022 + side_axis * 0.076 + up_axis * 0.02, u=back, w=up_axis, depth=0.002))


def facet(width, height):
    w = width / 2
    h = height / 2
    return [(w, -h * 0.15), (w * 0.92, h * 0.45), (w * 0.55, h), (-w * 0.55, h), (-w * 0.92, h * 0.45), (-w, -h * 0.15), (-w * 0.7, -h), (w * 0.7, -h)]


def belly(rig):
    keys = [
        (0.68, 0.245, 0.115, 0.06, 0.08, 2.6),
        (0.76, 0.238, 0.142, 0.072, 0.09, 3.0),
        (0.90, 0.228, 0.148, 0.066, 0.085, 3.0),
        (1.0, 0.212, 0.122, 0.05, 0.065, 2.8),
        (1.065, 0.18, 0.065, 0.022, 0.03, 2.4),
        (1.10, 0.16, 0.018, 0.005, 0.008, 2.2),
    ]
    stations = spline(keys, 3)
    rig.add(body(stations, "body", 24))
    rig.add(patch(stations, 0.68, 1.0, -88, -42, GLOSS, columns=5), mirror=True)
    rig.add(patch(stations, 0.72, 1.02, -40, -37, LINE, columns=1), mirror=True)


def swingarm(rig):
    main = [(0.62, 0.565), (0.45, 0.515), (0.28, 0.455), (0.12, 0.392), (0.02, 0.352), (-0.04, 0.342), (-0.045, 0.29), (0.03, 0.286), (0.14, 0.31), (0.30, 0.37), (0.46, 0.42), (0.58, 0.425)]
    brace = [(0.55, 0.43), (0.45, 0.36), (0.32, 0.31), (0.2, 0.29), (0.08, 0.288), (0.08, 0.306), (0.2, 0.31), (0.32, 0.33), (0.45, 0.385)]
    for side in (-1, 1):
        rig.add(slab(main, side * 0.122, side * 0.156, ARM, round=0.008, steps=1, count=40, smooth=True))
        rig.add(slab(brace, side * 0.126, side * 0.15, ARM, round=0.005, steps=1, count=24, smooth=True))
        rig.add(slab([(-0.04, 0.30), (0.03, 0.30), (0.035, 0.335), (-0.04, 0.335)], side * 0.118, side * 0.162, SILVER, round=0.004, count=16))
        rig.add(disc(v(0, side * 0.164, rig.rear_radius), LEFT, 0.016, 0.008, SILVER, segments=10))
    rig.add(rod(v(0.47, -0.13, 0.43), v(0.47, 0.13, 0.43), 0.026, ARM, segments=10))
    hug = []
    r = rig.rear_radius + 0.018
    for k in range(10):
        a = math.radians(40 + 45 * k / 9)
        hug.append([v(math.cos(a) * r, y, rig.rear_radius + math.sin(a) * r) for y in (-0.095, -0.06, 0.0, 0.06, 0.095)])
    rig.add(shell(hug, 0.004, SATIN))


def suspension(rig):
    rig.add(shock(v(0.44, 0, 0.385), v(0.495, 0, 0.665), body_r=0.024, spring_r=0.035, wire_r=0.0058, coils=6, spring=(0.12, 0.62), body=GOLD, spring_material=SPRING, rod_material="chrome", eye=SILVER, reservoir={"side": v(-0.2, -1, 0).normalized(), "radius": 0.02, "length": 0.11, "material": GOLD}))
    rig.add(rod(v(0.44, 0, 0.385), v(0.56, 0, 0.40), 0.014, SATIN, segments=8))


def front_end(rig, steer):
    top = 0.955
    bottom = 0.78
    spacing = 0.103
    for side in (-1, 1):
        leg_top = steer.leg(top + 0.012) + v(0, side * spacing, 0)
        axle = rig.front_axle + v(0, side * spacing, 0)
        rig.add(fork_leg(leg_top, axle, stanchion=0.0215, slider=0.029, slider_len=0.31, usd=True, upper=FORK, lower=STANCHION, cap=SATIN, segments=12))
        d = (leg_top - axle).normalized()
        rig.add(disc(axle + d * 0.17 + v(-0.03, side * 0.03, 0.0), LEFT, 0.02, 0.004, REFLECTOR, segments=12))
        rig.add(caliper(rig.front_axle, 0.155, side * 0.082, angle=160, span=0.12, height=0.062, width=0.05, material=STYLEMA))
        a = math.radians(160)
        rc = 0.155 + 0.012
        mount = rig.front_axle + v(math.cos(a) * rc, side * 0.108, math.sin(a) * rc)
        rig.add(plate(rounded_rect(0.07, 0.012, 0.004, 12), BREMBO, origin=mount, u=v(math.sin(a), 0, -math.cos(a)), w=v(math.cos(a), 0, math.sin(a)), depth=0.002 * side))
        rig.add(rod(axle + d * 0.03 + v(-0.02, side * 0.01, 0), rig.front_axle + v(math.cos(a) * 0.14, side * 0.09, math.sin(a) * 0.14), 0.011, FORK, segments=8))
    for z, t in ((top, 0.026), (bottom, 0.035)):
        rig.add(triple_clamp(steer.leg(z).lerp(steer.at_height(z), 0.45), steer.direction, spacing, SATIN, thickness=t, radius=0.035))
    fender = []
    for k in range(10):
        a = math.radians(50 + 74 * k / 9)
        row = []
        for j in range(5):
            y = -0.068 + 0.034 * j
            r = rig.front_radius + 0.026 - 0.016 * (y / 0.068) ** 2
            row.append(rig.front_axle + v(math.cos(a) * r, y, math.sin(a) * r))
        fender.append(row)
    rig.add(shell(fender, 0.004, GLOSS))
    for side in (-1, 1):
        rig.add(plate([(-0.07, -0.015), (0.05, -0.012), (0.07, 0.018), (-0.06, 0.024)], GLOSS, origin=rig.front_axle + v(0.0, side * 0.072, 0.245), u=(1, 0, 0), w=UP, depth=0.006 * side))
    clamp = steer.at_height(top + 0.012)
    centre = clamp + v(-0.025, 0, 0.03)
    grips = []
    bar = [v(centre.x - 0.075, side * 0.27, centre.z + 0.006) for side in (-1, 1)]
    rig.add(sweep([bar[0], centre + v(-0.02, -0.12, 0.0), centre, centre + v(-0.02, 0.12, 0.0), bar[1]], 0.011, SATIN, segments=10, per=4))
    levers = {}
    for side in (-1, 1):
        rig.add(rod(clamp + v(0, side * 0.04, -0.01), clamp + v(-0.012, side * 0.04, 0.03), 0.014, SATIN, segments=8))
        inner = v(centre.x - 0.077, side * 0.265, centre.z + 0.006)
        outer = v(centre.x - 0.083, side * 0.375, centre.z + 0.008)
        rig.add(grip(inner, outer, radius=0.017, material="rubber", end=SATIN))
        grips.append(inner.lerp(outer, 0.5))
        rig.add(rod(inner + v(0, -side * 0.005, 0), inner + v(0, -side * 0.05, 0), 0.024, GLOSS, segments=10))
        rig.add(lever(inner + v(0.03, -side * 0.03, 0.0), inner + v(0.07, side * 0.1, -0.02), material=SATIN))
        levers[side] = inner + v(0.03, -side * 0.035, 0.01)
        base = inner + v(0.01, -side * 0.04, 0.02)
        head = inner + v(0.05, side * 0.085, 0.13)
        rig.add(sweep([base, base + v(0.012, side * 0.03, 0.06), head - v(0, side * 0.03, 0.0)], 0.0065, SATIN, segments=6, per=3))
        tilt = v(0, -side * 0.25, 1).normalized()
        rig.add(plate(rounded_rect(0.115, 0.068, 0.028, 20), GLOSS, origin=head + v(0.014, 0, 0), u=LEFT, w=tilt, depth=0.028, round=0.008, count=20))
        rig.add(plate(rounded_rect(0.102, 0.056, 0.024, 20), "mirror", origin=head + v(-0.0145, 0, 0), u=LEFT, w=tilt, depth=0.002))
    rig.add(rod(levers[-1] + v(0, 0, 0.005), levers[-1] + v(0, 0, 0.05), 0.017, GLOSS, segments=10))
    lower = steer.at_height(0.75) + v(0.06, 0, 0)
    rig.add(cable([levers[-1], levers[-1] + v(0.09, 0.05, -0.04), clamp + v(0.09, -0.02, -0.12), lower], 0.004, SATIN, per=4))
    for side in (-1, 1):
        a = math.radians(160)
        cal = rig.front_axle + v(math.cos(a) * 0.19, side * 0.085, math.sin(a) * 0.19 + 0.02)
        rig.add(cable([lower, lower + v(0.0, side * 0.07, -0.05), steer.leg(0.55) + v(-0.05, side * 0.09, 0), cal], 0.0035, SATIN, per=4))
    rig.add(cable([levers[1], levers[1] + v(0.08, -0.04, -0.06), clamp + v(-0.02, 0.09, -0.16), v(1.02, 0.12, 0.72), v(0.95, 0.15, 0.62)], 0.004, SATIN, per=4))
    tft = steer.at_height(0.955) + v(0.11, 0, 0.0)
    normal = v(-0.8, 0, 0.6).normalized()
    upward = normal.cross(LEFT).normalized() * -1
    rig.add(plate(rounded_rect(0.15, 0.1, 0.018, 20), GLOSS, origin=tft, u=LEFT, w=upward, depth=-0.032))
    rig.add(plate(rounded_rect(0.13, 0.08, 0.012, 20), "gauge", origin=tft + normal * 0.001, u=LEFT, w=upward, depth=-0.002))
    rig.add(rod(tft + v(0.02, 0, -0.02), steer.at_height(0.86), 0.012, SATIN, segments=6))
    return grips


def lamp_outline(scale=1.0):
    slope = math.tan(math.radians(22))
    length = 0.135
    points_low = []
    points_top = []
    for k in range(6):
        a = -length / 2 + length * k / 5
        h = 0.068 + 0.03 * k / 5
        c = a * slope
        points_low.append((a, c - h / 2))
        points_top.append((a, c + h / 2))
    tip = (length / 2 + 0.014, length / 2 * slope + 0.004)
    shape = points_low + [tip] + list(reversed(points_top))
    return [(px * scale, py * scale) for px, py in shape]


def headlamps(rig, steer):
    centre = v(1.375, 0.089, 0.812)
    yaw = math.radians(14)
    facing = v(math.cos(yaw), math.sin(yaw), 0.2).normalized()
    up_axis = (UP - facing * facing.z).normalized()
    out = up_axis.cross(facing).normalized()
    rig.add(plate(lamp_outline(1.2), GLOSS, origin=centre, u=out, w=up_axis, depth=0.045, round=0.014, count=26, smooth=True), mirror=True)
    rig.add(plate(lamp_outline(0.95), GLOSS, origin=centre - facing * 0.04 - up_axis * 0.006, u=out, w=up_axis, depth=0.055, round=0.016, steps=1, count=22, smooth=True), mirror=True)
    rig.headlight(plate(lamp_outline(1.0), LENS, origin=centre + facing * 0.01, u=out, w=up_axis, depth=0.012, round=0.005, steps=2, count=32, smooth=True), mirror=True)
    rig.add(disc(centre + facing * 0.012 + out * 0.012 + up_axis * 0.004, facing, 0.03, 0.004, SATIN, segments=16, inner=0.022), mirror=True)
    slope = math.tan(math.radians(22))
    drl = []
    for k in range(6):
        a = -0.06 + 0.11 * k / 5
        h = 0.068 + 0.03 * (a + 0.0675) / 0.135
        drl.append(centre + out * a + up_axis * (a * slope + h / 2 - 0.009) + facing * 0.014)
    rig.headlight(sweep(drl, 0.0045, "lens_clear", segments=6, per=2), mirror=True)
    corner = centre + out * 0.08 + up_axis * (0.08 * slope - 0.03) - facing * 0.03
    rig.add(indicator(v(corner.x, 0.15, 0.758), v(corner.x - 0.005, 0.205, 0.758), radius=0.009), mirror=True)
    rig.add(sweep([centre - facing * 0.04 + out * 0.07 + up_axis * (-0.01), v(corner.x, 0.15, 0.758)], 0.008, GLOSS, segments=6, per=1), mirror=True)
    rows = []
    for i in range(6):
        t = i / 5
        rows.append([flyscreen(t, j / 4 - 1) for j in range(9)])
    rig.add(shell(rows, 0.004, "body"))
    rig.add(rod(steer.at_height(0.86), v(1.33, 0, 0.82), 0.02, SATIN, segments=8))

    def place(u, w):
        y = 0.03 + u
        t = (w + 0.012) / 0.105
        q = y / (0.12 - 0.04 * t)
        point = flyscreen(t, q)
        return point + v(0.007, 0, 0)

    write(rig, "RS", place, 0.022, LINE, radius=0.0012, slant=0.3)


def flyscreen(t, q):
    half = 0.12 - 0.04 * t
    return v(1.385 - 0.012 * t - 0.085 * q * q, half * q, 0.886 + 0.105 * t - 0.022 * q * q)


def controls(rig):
    pegs = []
    hanger = [(0.6, 0.47), (0.53, 0.5), (0.43, 0.455), (0.39, 0.4), (0.42, 0.37), (0.48, 0.39), (0.57, 0.425)]
    guard = [(0.37, 0.42), (0.45, 0.47), (0.5, 0.455), (0.46, 0.41), (0.39, 0.39)]
    for side in (-1, 1):
        rig.add(slab(hanger, side * 0.163, side * 0.175, SILVER, round=0.003, steps=1, count=28, smooth=True))
        rig.add(slab(guard, side * 0.175, side * 0.181, SILVER, round=0.002, steps=1, count=20, smooth=True))
        for k in range(2):
            x = 0.41 + 0.035 * k
            rig.add(slab([(x, 0.415), (x + 0.022, 0.43), (x + 0.018, 0.44), (x - 0.004, 0.425)], side * 0.18, side * 0.183, GLOSS))
        peg = v(0.415, side * 0.205, 0.385)
        rig.add(rod(v(0.415, side * 0.17, 0.385), v(0.415, side * 0.245, 0.385), 0.011, SILVER, segments=8))
        rig.add(rod(v(0.415, side * 0.205, 0.385), v(0.415, side * 0.242, 0.385), 0.0125, "rubber", segments=8))
        pegs.append(peg)
    rig.add(lever(v(0.445, -0.19, 0.39), v(0.56, -0.2, 0.36), material=SILVER))
    rig.add(lever(v(0.445, 0.19, 0.39), v(0.56, 0.205, 0.42), material=SILVER))
    rig.add(rod(v(0.56, 0.205, 0.42), v(0.56, 0.205, 0.44), 0.007, SILVER, segments=6))
    rig.add(rod(v(0.56, 0.2, 0.44), v(0.615, 0.175, 0.475), 0.0045, SILVER, segments=6))
    rig.add(rod(v(0.575, 0.194, 0.449), v(0.6, 0.183, 0.465), 0.009, GLOSS, segments=8))
    rig.add(chain(rig.rear_axle + v(0, 0.112, 0), 0.105, v(0.66, 0.112, 0.385), 0.04, 0.112, detail="band"))
    rig.add(caliper(rig.rear_axle, 0.11, -0.085, angle=95, span=0.06, height=0.04, width=0.04, material=STYLEMA))
    return pegs


def build():
    front = cast_wheel(17, 0.12, 0.7, 0.089, 0.05, 0.06, 0.02, 0.58, [{"side": s, "radius": 0.155, "inner": 0.108, "offset": 0.082, "holes": 36, "material": DISC, "carrier_hub": 0.045, "arms": 6, "buttons": 10} for s in (-1, 1)], phase=math.radians(90))
    rear = cast_wheel(17, 0.18, 0.55, 0.14, 0.06, 0.08, 0.026, 0.5, [{"side": -1, "radius": 0.11, "inner": 0.07, "offset": 0.085, "holes": 24, "material": DISC, "carrier_hub": 0.038, "arms": 5, "buttons": 5}], {"side": 1, "teeth": 46, "radius": 0.105, "offset": 0.112, "material": SATIN}, phase=math.radians(90))
    rig = Rig(WHEELBASE, front=front, rear=rear, name="streettriple765")
    steer = rig.steering(rake=RAKE, offset=OFFSET)
    frame(rig, steer)
    subframe(rig)
    engine(rig)
    radiator(rig)
    exhaust(rig)
    belly(rig)
    swingarm(rig)
    suspension(rig)
    tank(rig)
    shrouds(rig)
    seat(rig)
    tail(rig)
    headlamps(rig, steer)
    grips = front_end(rig, steer)
    pegs = controls(rig)
    rig.rider(v(0.40, 0, 0.835), grips, pegs, outfit="sport", helmet="sport", lean=30)
    return rig
