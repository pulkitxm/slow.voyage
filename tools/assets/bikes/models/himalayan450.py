import math

from mathutils import Matrix, Vector

from bikekit import (
    LEFT,
    UP,
    Rig,
    box,
    caliper,
    catmull,
    chain,
    cover,
    disc,
    ellipse,
    extrude_outline,
    fork_leg,
    grip,
    headlamp,
    lever,
    loft,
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

PAINT = "#8a8a7e"

register_material("himalayan450_rim", "#1a1b1c", roughness=0.35, metallic=0.75)
register_material("himalayan450_smoke", "#9aa6ad", roughness=0.04, metallic=0.0, alpha=0.26)
register_material("himalayan450_glass", "#e4ecef", roughness=0.03, metallic=0.0, alpha=0.22)
register_material("himalayan450_graphic", "#575a53", roughness=0.5, metallic=0.1)
register_material("himalayan450_hose", "#0d0e0e", roughness=0.75, metallic=0.0)
register_material("himalayan450_header", "#8a6a48", roughness=0.32, metallic=0.85)
register_material("himalayan450_silencer", "#b9bcbd", roughness=0.3, metallic=0.9)
register_material("himalayan450_decal", "#e6e3da", roughness=0.45, metallic=0.0)
register_material("himalayan450_reflector", "#c8261e", roughness=0.2, metallic=0.0)
register_material("himalayan450_spring", "#c9c3ae", roughness=0.3, metallic=0.85)
register_material("himalayan450_plastic", "#202224", roughness=0.7, metallic=0.0)

WHEELBASE = 1.51
RAKE = 26.0
OFFSET = 0.035


def arc_shell(centre, radius, start, end, half, thickness, material, rows=14, cols=7, flare=0.0):
    grid = []
    for i in range(rows + 1):
        a = math.radians(start + (end - start) * i / rows)
        row = []
        for j in range(cols + 1):
            s = -1 + 2 * j / cols
            r = radius - flare * s * s
            row.append(centre + v(math.cos(a) * r, half * s, math.sin(a) * r))
        grid.append(row)
    return shell(grid, thickness, material)


def station(x, top, bottom, half, n=2.6, bias=0.45, y=0.0):
    centre = bottom + bias * (top - bottom)
    return (x, centre, half, top - centre, centre - bottom, n, y)


TANK = [
    (0.6, 0.9, 0.882, 0.04, 0.855, 0.035, 0.81, 0.025, 0.0, 0.012),
    (0.64, 0.94, 0.9, 0.085, 0.85, 0.07, 0.775, 0.05, 0.0, 0.02),
    (0.7, 0.975, 0.915, 0.128, 0.85, 0.088, 0.748, 0.07, 0.0, 0.02),
    (0.77, 1.003, 0.932, 0.158, 0.85, 0.108, 0.73, 0.085, 0.0, 0.02),
    (0.86, 1.028, 0.953, 0.178, 0.86, 0.142, 0.72, 0.1, 0.0, 0.02),
    (0.96, 1.045, 0.968, 0.188, 0.87, 0.168, 0.718, 0.11, 0.0, 0.02),
    (1.05, 1.054, 0.976, 0.19, 0.875, 0.18, 0.722, 0.11, 0.0, 0.02),
    (1.115, 1.056, 0.978, 0.186, 0.876, 0.18, 0.73, 0.105, 0.03, 0.035),
    (1.165, 1.052, 0.975, 0.178, 0.872, 0.172, 0.742, 0.1, 0.13, 0.045),
    (1.205, 1.04, 0.966, 0.165, 0.864, 0.158, 0.76, 0.09, 0.22, 0.055),
    (1.23, 1.022, 0.952, 0.148, 0.856, 0.14, 0.78, 0.08, 0.2, 0.06),
]


def blend(rows, x):
    xs = [r[0] for r in rows]
    if x <= xs[0]:
        return rows[0][1:]
    if x >= xs[-1]:
        return rows[-1][1:]
    i = max(k for k in range(len(xs) - 1) if xs[k] <= x)
    t = (x - xs[i]) / (xs[i + 1] - xs[i])
    p0 = rows[max(i - 1, 0)][1:]
    p1 = rows[i][1:]
    p2 = rows[i + 1][1:]
    p3 = rows[min(i + 2, len(rows) - 1)][1:]
    out = []
    for a, b, c, d in zip(p0, p1, p2, p3):
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t))
    return tuple(out)


def tank_half(x):
    zt, zc, ws, zm, wm, zb, wb, notch, nw = blend(TANK, x)
    top = catmull([(0.0, zt - notch), (nw, zt - notch * 0.8), (nw + (ws - nw) * 0.45, zt), (nw + (ws - nw) * 0.85, zt - 0.02), (ws, zc)], per=2)
    side = catmull([(ws, zc), (ws - 0.018, zc - 0.024), (wm, zm), (wm * 0.82 + wb * 0.18, zm - (zm - zb) * 0.55), (wb, zb + 0.012), (wb * 0.45, zb), (0.0, zb)], per=2)
    return top, side


def tank_ring(x):
    top, side = tank_half(x)
    half = top + side[1:]
    loop = list(reversed(half)) + [Vector((-p.x, p.y)) for p in half[1:-1]]
    return ring(v(x, 0, 0), LEFT, UP, loop)


def along_polyline(points, f):
    i = min(int(f), len(points) - 2)
    return points[i].lerp(points[i + 1], f - i)


def tank(rig):
    xs = [0.6 + (1.23 - 0.6) * (0.5 - 0.5 * math.cos(math.pi * k / 19)) for k in range(20)]
    rig.add(loft([tank_ring(x) for x in xs], "body"))
    grid = []
    for i in range(11):
        x = 0.8 + 0.4 * i / 10
        side = tank_half(x)[1]
        reach = 1.2 + 3.2 * (i / 10) ** 0.8
        row = []
        for j in range(5):
            p = along_polyline(side, 0.7 + reach * j / 4)
            row.append(v(x, p.x + 0.0035, p.y))
        grid.append(row)
    rig.add(shell(grid, 0.002, "himalayan450_graphic"), mirror=True)
    zt = blend(TANK, 1.0)[0]
    cap = v(1.0, 0, zt)
    rig.add(disc(cap, UP, 0.045, 0.012, "trim_black", segments=20))
    rig.add(disc(cap + v(0, 0, 0.007), UP, 0.034, 0.004, "brushed", segments=20))


def shrouds(rig):
    path = catmull([(0.975, 0.15), (1.06, 0.195), (1.14, 0.202), (1.195, 0.162), (1.214, 0.125)], per=2)
    normals = []
    for j, p in enumerate(path):
        q0 = path[max(j - 1, 0)]
        q1 = path[min(j + 1, len(path) - 1)]
        n = Vector((q1.y - q0.y, -(q1.x - q0.x))).normalized()
        normals.append(n if n.y > 0 else -n)

    def level(s, inset):
        outer = []
        inner = []
        for j, p in enumerate(path):
            f = j / (len(path) - 1)
            z = (0.52 - 0.07 * f) + ((0.75 + 0.05 * f) - (0.52 - 0.07 * f)) * s
            o = p - normals[j] * inset
            i = p - normals[j] * 0.007
            outer.append(v(o.x, o.y, z))
            inner.append(v(i.x, i.y, z))
        return outer + list(reversed(inner))

    rings = [level(0.0, 0.0)]
    materials = []
    for k in range(7):
        c = 0.12 + 0.12 * k
        rings += [level(c - 0.016, 0.0), level(c + 0.004, 0.006), level(c + 0.022, 0.0)]
        materials += ["himalayan450_plastic", "grille", "grille"]
    rings.append(level(1.0, 0.0))
    materials.append("himalayan450_plastic")
    rig.add(loft(rings, materials), mirror=True)
    core = [(1.0, 0.48), (1.07, 0.49), (1.11, 0.76), (1.04, 0.77)]
    rig.add(extrude_outline(core, -0.15, 0.15, "grille", round=0.004))
    rig.add(extrude_outline([(1.0, 0.48), (1.02, 0.48), (1.06, 0.77), (1.04, 0.77)], -0.165, 0.165, "frame_black", round=0.003))


def frame(rig, steer):
    head_low = steer.at_height(0.86)
    head_high = steer.at_height(1.04)
    rig.add(rod(head_low, head_high, 0.03, "frame_black", segments=14))
    for side in (-1, 1):
        rig.add(sweep([head_high + v(-0.02, side * 0.03, -0.03), v(1.02, side * 0.1, 0.87), v(0.84, side * 0.11, 0.79), v(0.7, side * 0.12, 0.745), v(0.625, side * 0.125, 0.63), v(0.585, side * 0.125, 0.46), v(0.6, side * 0.12, 0.3)], 0.017, "frame_black", segments=8, per=4))
        rig.add(sweep([head_low + v(0.0, side * 0.03, 0.01), v(1.1, side * 0.07, 0.74), v(1.02, side * 0.085, 0.56), v(0.975, side * 0.085, 0.44)], 0.015, "frame_black", segments=8, per=4))
        rig.add(sweep([v(0.68, side * 0.11, 0.73), v(0.4, side * 0.095, 0.78), v(0.1, side * 0.08, 0.79), v(-0.13, side * 0.065, 0.795)], 0.013, "frame_black", segments=8, per=4))
        rig.add(sweep([v(0.585, side * 0.12, 0.52), v(0.42, side * 0.105, 0.63), v(0.22, side * 0.09, 0.76), v(0.15, side * 0.085, 0.785)], 0.012, "frame_black", segments=8, per=4))
    rig.add(extrude_outline([(0.55, 0.28), (0.66, 0.3), (0.68, 0.42), (0.6, 0.5), (0.54, 0.46)], 0.11, 0.122, "frame_black", round=0.003), mirror=True)
    rig.add(rod(v(0.6, -0.125, 0.56), v(0.6, 0.125, 0.56), 0.014, "frame_black", segments=8))
    rig.add(rod(v(0.3, -0.1, 0.785), v(0.3, 0.1, 0.785), 0.011, "frame_black", segments=8))


def engine(rig):
    case = [(0.55, 0.3), (0.55, 0.47), (0.6, 0.55), (0.7, 0.565), (0.8, 0.535), (0.9, 0.52), (0.955, 0.47), (0.965, 0.36), (0.93, 0.29), (0.85, 0.262), (0.7, 0.258), (0.6, 0.27)]
    rig.add(extrude_outline(case, -0.1, 0.1, "engine_black", round=0.02, count=40, smooth=True))
    tilt = math.radians(9)
    axis = Vector((math.sin(tilt), 0, math.cos(tilt)))
    fwd = Vector((math.cos(tilt), 0, -math.sin(tilt)))
    rot = Matrix.Rotation(tilt, 3, "Y")
    base = v(0.87, 0, 0.5)
    hx = 0.082
    hy = 0.088
    rings = []
    for h, half_x, half_y, r in ((0.0, hx, hy, 0.024), (0.118, hx, hy, 0.024), (0.12, hx + 0.003, hy + 0.003, 0.026), (0.128, hx + 0.003, hy + 0.003, 0.026), (0.13, hx, hy, 0.024), (0.17, hx, hy, 0.024), (0.172, 0.072, 0.078, 0.03), (0.205, 0.07, 0.076, 0.03), (0.215, 0.06, 0.066, 0.026)):
        rings.append(ring(base + axis * h, fwd, LEFT, rounded_rect(2 * half_x, 2 * half_y, r, 20)))
    rig.add(loft(rings, "engine_black"))
    for side in (-1, 1):
        for f in (-0.045, 0.0, 0.045):
            centre = base + axis * 0.095 + fwd * f + LEFT * side * (hy + 0.004)
            rig.add(box(centre, (0.014, 0.012, 0.18), "engine_black", rotation=rot))
        for f in (-0.032, 0.0, 0.032):
            centre = base + axis * 0.192 + fwd * f + LEFT * side * 0.078
            rig.add(box(centre, (0.011, 0.012, 0.045), "engine_black", rotation=rot))
    for y in (-0.042, 0.0, 0.042):
        centre = base + axis * 0.09 + fwd * (hx + 0.004) + LEFT * y
        rig.add(box(centre, (0.012, 0.014, 0.17), "engine_black", rotation=rot))
    rig.add(cover(v(0.705, -0.1, 0.4), 0.088, 0.034, "engine_black", axis=(0, -1, 0), dome=0.5))
    rig.add(disc(v(0.705, -0.135, 0.4), (0, 1, 0), 0.07, 0.003, "engine_black", segments=24, inner=0.064))
    rig.add(cover(v(0.83, -0.1, 0.38), 0.045, 0.024, "engine_black", axis=(0, -1, 0), dome=0.4, segments=20))
    rig.add(cover(v(0.69, 0.1, 0.42), 0.095, 0.03, "engine_black", axis=(0, 1, 0), dome=0.45))
    rig.add(extrude_outline([(0.56, 0.3), (0.66, 0.31), (0.69, 0.4), (0.62, 0.45), (0.56, 0.42)], 0.1, 0.125, "engine_black", round=0.008, count=20, smooth=True))
    rig.add(extrude_outline([(0.6, 0.55), (0.72, 0.56), (0.76, 0.63), (0.64, 0.66)], -0.06, 0.06, "engine_black", round=0.015, count=16, smooth=True))
    rig.add(rod(v(0.66, 0, 0.62), v(0.79, 0, 0.6), 0.03, "brushed", segments=12))
    skid = [(0.66, 0.255), (0.95, 0.27), (1.0, 0.31), (1.005, 0.345), (0.985, 0.34), (0.94, 0.295), (0.67, 0.278)]
    rig.add(extrude_outline(skid, -0.11, 0.11, "alloy", round=0.006, count=24, smooth=True))
    for p in ((0.62, 0.5), (0.74, 0.52), (0.86, 0.5), (0.92, 0.45), (0.93, 0.34), (0.8, 0.29), (0.66, 0.29), (0.58, 0.36), (0.63, 0.42)):
        rig.add(disc(v(p[0], -0.103, p[1]), (0, 1, 0), 0.008, 0.006, "fin_edge", segments=6))
    head = base + axis * 0.15
    rig.add(sweep([v(1.0, 0.05, 0.62), v(1.02, 0.07, 0.675), v(1.0, 0.095, 0.705), head + fwd * 0.03 + LEFT * 0.1, head + LEFT * (hy - 0.004)], 0.012, "himalayan450_hose", segments=8, per=3))
    rig.add(sweep([v(1.0, -0.06, 0.52), v(0.99, -0.1, 0.49), v(0.95, -0.112, 0.46), v(0.9, -0.1, 0.45)], 0.011, "himalayan450_hose", segments=8, per=3))
    return base + axis * 0.13 + fwd * (hx + 0.005)


def can_profile(width, height, count=24):
    out = []
    for p in ellipse(width / 2, height / 2, n=3.4, count=count):
        squeeze = 1.0 - 0.22 * max(0.0, p.y) / (height / 2)
        out.append(Vector((p.x * squeeze, p.y)))
    return out


def exhaust(rig, port):
    header = [port, port + v(0.025, -0.02, -0.04), v(0.985, -0.05, 0.47), v(0.965, -0.06, 0.37), v(0.93, -0.07, 0.3), v(0.86, -0.08, 0.262), v(0.76, -0.095, 0.255), v(0.7, -0.105, 0.265)]
    rig.add(sweep(header, 0.021, "himalayan450_header", segments=12, per=5))
    box_y = -0.108
    box_z = 0.275
    stations = ((0.71, 0.05, 0.045, 0.018), (0.685, 0.1, 0.08, 0.026), (0.48, 0.104, 0.085, 0.026), (0.455, 0.07, 0.06, 0.022))
    rig.add(loft([ring(v(x, box_y, box_z), LEFT, UP, rounded_rect(w, h, r, 16)) for x, w, h, r in stations], "himalayan450_header"))
    for x in (0.53, 0.58, 0.63):
        rig.add(box(v(x, box_y - 0.052, box_z), (0.012, 0.006, 0.066), "bronze"))
    start = v(0.42, -0.16, 0.352)
    end = v(0.04, -0.18, 0.49)
    rig.add(sweep([v(0.47, box_y - 0.02, box_z + 0.02), v(0.445, -0.14, 0.315), start + (start - end).normalized() * 0.01], 0.026, "himalayan450_header", segments=10, per=3))
    along = (end - start).normalized()
    up = UP - along * UP.dot(along)
    up.normalize()
    side = along.cross(up).normalized()
    sections = ((0.0, 0.062, 0.06), (0.1, 0.098, 0.112), (0.5, 0.108, 0.132), (0.93, 0.108, 0.134), (1.0, 0.1, 0.124))
    rings = [ring(start.lerp(end, t), side, up, can_profile(w, h)) for t, w, h in sections]
    rig.add(loft(rings, "himalayan450_silencer", along=2))
    grid = []
    for i in range(8):
        row = []
        for j in range(4, 15):
            reach = 0.6 + 0.16 * (j - 4) / 10
            t = 0.05 + (reach - 0.05) * i / 7
            w = 0.098 + 0.01 * min(1.0, (t - 0.1) / 0.4) if t > 0.1 else 0.07 + 0.28 * t
            h = 0.112 + 0.02 * min(1.0, (t - 0.1) / 0.4) if t > 0.1 else 0.065 + 0.47 * t
            p = can_profile(w, h)[j]
            p = p * (1.0 + 0.009 / max(p.length, 0.01))
            row.append(start.lerp(end, t) + side * p.x + up * p.y)
        grid.append(row)
    rig.add(shell(grid, 0.003, "brushed"))
    tail = end + along * 0.002
    rig.add(loft([ring(tail, side, up, can_profile(0.098, 0.12)), ring(tail + along * 0.026, side, up, can_profile(0.08, 0.098))], "engine_black"))
    rig.add(disc(tail + along * 0.028 - up * 0.012, along, 0.02, 0.008, "grille", segments=12))
    rig.add(sweep([v(0.25, -0.13, 0.43), v(0.3, -0.1, 0.52)], 0.01, "frame_black", per=1))


def swingarm(rig):
    pivot = v(0.585, 0, 0.42)
    axle = rig.rear_axle
    for side in (-1, 1):
        y = side * 0.11
        rings = []
        for t, hgt, wid in ((0.0, 0.085, 0.05), (0.3, 0.1, 0.052), (0.75, 0.08, 0.048), (1.0, 0.06, 0.042)):
            c = v(pivot.x, y, pivot.z).lerp(v(axle.x - 0.02, y, axle.z + 0.005), t)
            rings.append(ring(c, LEFT, Vector((-0.16, 0, 0.99)).normalized(), rounded_rect(wid, hgt, 0.012, 16)))
        rig.add(loft(rings, "frame_black", along=2))
        rig.add(disc(v(axle.x - 0.005, side * 0.135, axle.z), LEFT, 0.022, 0.012, "alloy", segments=12))
    rig.add(rod(v(0.47, -0.11, 0.405), v(0.47, 0.11, 0.405), 0.025, "frame_black", segments=10))
    rig.add(rod(v(pivot.x, -0.14, pivot.z), v(pivot.x, 0.14, pivot.z), 0.018, "alloy", segments=10))
    rig.add(plate([(0.05, 0.375), (0.42, 0.41), (0.44, 0.44), (0.1, 0.42), (0.04, 0.395)], "frame_black", origin=(0, 0.14, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.004, round=0.001))
    rig.add(plate([(0.07, 0.34), (0.4, 0.375), (0.38, 0.39), (0.08, 0.36)], "frame_black", origin=(0, 0.075, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.05, round=0.003))
    rig.add(shock(v(0.53, 0, 0.5), v(0.27, 0, 0.6), body_r=0.022, spring_r=0.035, wire_r=0.006, coils=7, spring=(0.12, 0.85), spring_material="himalayan450_spring", body="engine_black"))
    rig.add(plate([(0.44, 0.37), (0.56, 0.38), (0.58, 0.4), (0.46, 0.43)], "frame_black", origin=(0, -0.03, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.06, round=0.004))
    rig.add(chain(v(0.0, 0.085, axle.z), 0.112, v(0.62, 0.085, 0.37), 0.04, 0.085, detail="band"))
    rig.add(caliper(axle, 0.135, -0.085, angle=125, span=0.07, height=0.04, width=0.045, material="engine_black"))
    rig.add(rod(v(0.02, -0.1, axle.z + 0.06), v(0.25, -0.1, axle.z + 0.08), 0.007, "frame_black", segments=6))


def fork(rig, steer):
    top_z = 1.065
    for side in (-1, 1):
        y = side * 0.095
        top = steer.leg(top_z) + v(0, y, 0)
        axle = rig.front_axle + v(0, y, 0)
        rig.add(fork_leg(top, axle, stanchion=0.0215, slider=0.029, slider_len=0.3, usd=True, upper="frame_black", lower="chrome", cap="engine_black"))
        d = steer.direction
        normal = steer.normal
        guard = []
        for t in (0.04, 0.12, 0.2, 0.28, 0.33):
            c = axle + d * t + normal * 0.014
            guard.append(ring(c, LEFT, normal, ellipse(0.03, 0.018, 0.012, n=2.4, count=16)))
        rig.add(loft(guard, "trim_black", along=2))
    d = steer.direction
    normal = steer.normal
    outer = rig.front_axle + v(0, 0.1245, 0)
    for k in range(9):
        w0 = 0.07 + 0.0165 * k
        rig.add(plate([(0.003, w0), (0.012, w0), (0.012, w0 + 0.0115), (0.003, w0 + 0.0115)], "himalayan450_decal", origin=outer, u=normal, w=d, depth=0.0025), mirror=True)
    rig.add(plate([(-0.016, 0.085), (-0.003, 0.085), (-0.003, 0.14), (-0.016, 0.14)], "lens_amber", origin=outer, u=normal, w=d, depth=0.004, round=0.002, count=12, smooth=True), mirror=True)
    for z, thick in ((0.915, 0.035), (1.045, 0.03)):
        centre = steer.leg(z).lerp(steer.at_height(z), 0.6)
        rig.add(triple_clamp(centre, steer.direction, 0.095, "engine_black", thickness=thick, radius=0.036))
    rig.add(caliper(rig.front_axle, 0.16, -0.06, angle=168, span=0.085, height=0.05, width=0.05, material="engine_black"))
    rig.add(sweep([rig.front_axle + v(-0.18, -0.07, 0.04), v(1.2, -0.1, 0.62), v(1.12, -0.07, 0.9)], 0.005, "rubber", per=4))


def fenders(rig, steer):
    axle = rig.front_axle
    rig.add(arc_shell(axle, rig.front_radius + 0.024, 64, 192, 0.066, 0.004, "himalayan450_plastic", rows=18, cols=6, flare=0.012))
    ax, az = axle.x, axle.z
    rig.add(extrude_outline([(ax - 0.1, az + 0.24), (ax - 0.02, az + 0.25), (ax - 0.03, az + 0.3), (ax - 0.1, az + 0.29)], 0.066, 0.072, "himalayan450_plastic", round=0.002), mirror=True)
    beak = [
        (1.27, 0.876, 0.818, 0.07, 2.4, 0.5),
        (1.35, 0.874, 0.812, 0.088, 2.4, 0.5),
        (1.47, 0.866, 0.81, 0.082, 2.4, 0.5),
        (1.58, 0.84, 0.804, 0.06, 2.3, 0.5),
        (1.675, 0.81, 0.798, 0.024, 2.2, 0.5),
    ]
    rig.add(loft_x([station(*p) for p in beak], "body", count=24, along=3))
    rig.add(loft_x([station(1.6, 0.805, 0.797, 0.03, 2.2, 0.5), station(1.665, 0.801, 0.795, 0.016, 2.2, 0.5)], "himalayan450_reflector", count=12, along=1))
    rear = rig.rear_axle
    rig.add(arc_shell(rear, rig.rear_radius + 0.03, 30, 76, 0.085, 0.004, "himalayan450_plastic", rows=10, cols=6, flare=0.01))


def tail(rig):
    cowl = [
        (0.29, 0.866, 0.785, 0.118, 2.6, 0.5),
        (0.18, 0.872, 0.8, 0.112, 2.6, 0.5),
        (0.04, 0.876, 0.825, 0.1, 2.6, 0.5),
        (-0.07, 0.874, 0.842, 0.082, 2.5, 0.5),
        (-0.13, 0.87, 0.85, 0.055, 2.4, 0.5),
        (-0.155, 0.866, 0.854, 0.025, 2.2, 0.5),
    ]
    rig.add(loft_x([station(*p) for p in cowl], "body", count=28, along=3))
    rig.add(loft_x([station(0.24, 0.8, 0.765, 0.1, 2.4, 0.5), station(0.0, 0.83, 0.8, 0.085, 2.4, 0.5), station(-0.17, 0.855, 0.825, 0.05, 2.4, 0.5)], "trim_black", count=20, along=2))
    pillion = [
        (0.31, 0.875, 0.865, 0.06, 2.6, 0.5),
        (0.295, 0.915, 0.865, 0.1, 3.0, 0.4),
        (0.22, 0.938, 0.868, 0.112, 3.0, 0.35),
        (0.08, 0.94, 0.872, 0.112, 3.0, 0.35),
        (-0.02, 0.93, 0.876, 0.1, 2.8, 0.4),
        (-0.06, 0.905, 0.878, 0.06, 2.6, 0.5),
    ]
    rig.add(loft_x([station(*p) for p in pillion], "seat_black", count=24, along=2))
    rider = [
        (0.265, 0.868, 0.82, 0.09, 2.6, 0.4),
        (0.31, 0.858, 0.772, 0.14, 3.0, 0.35),
        (0.4, 0.838, 0.766, 0.156, 3.0, 0.35),
        (0.48, 0.828, 0.766, 0.152, 3.0, 0.35),
        (0.56, 0.834, 0.772, 0.13, 2.8, 0.35),
        (0.62, 0.852, 0.79, 0.1, 2.6, 0.35),
        (0.66, 0.872, 0.822, 0.066, 2.4, 0.4),
        (0.69, 0.886, 0.856, 0.03, 2.2, 0.5),
    ]
    rig.add(loft_x([station(*p) for p in rider], "seat_black", count=28, along=3))
    panel = [(0.5, 0.645), (0.6, 0.655), (0.705, 0.69), (0.712, 0.718), (0.6, 0.722), (0.475, 0.716), (0.465, 0.68)]
    rig.add(extrude_outline(panel, 0.128, 0.142, "body", round=0.005, count=24, smooth=True), mirror=True)
    rig.add(extrude_outline([(0.5, 0.682), (0.55, 0.695), (0.585, 0.712), (0.515, 0.712)], 0.14, 0.145, "trim_black"), mirror=True)
    rig.add(extrude_outline([(0.3, 0.6), (0.6, 0.6), (0.68, 0.7), (0.66, 0.76), (0.32, 0.78)], -0.095, 0.095, "himalayan450_plastic", round=0.01, count=20, smooth=True))
    hugger = [(-0.06, 0.84), (0.02, 0.83), (-0.04, 0.8), (-0.3, 0.7), (-0.345, 0.73), (-0.2, 0.825)]
    rig.add(extrude_outline(hugger, -0.045, 0.045, "himalayan450_plastic", round=0.006, count=20, smooth=True))
    tilt = Matrix.Rotation(math.radians(22), 3, "Y")
    rig.add(box(v(-0.343, 0, 0.7), (0.014, 0.214, 0.118), "himalayan450_plastic", rotation=tilt, bevel=0.004))
    rig.add(box(v(-0.352, 0, 0.7), (0.004, 0.2, 0.1), "plate", rotation=tilt))
    rig.add(rod(v(-0.36, 0, 0.652), v(-0.366, 0, 0.628), 0.006, "trim_black", segments=6))
    rig.add(disc(v(-0.37, 0, 0.618), (-1, 0, 0), 0.022, 0.008, "himalayan450_reflector", segments=16))
    for side in (-1, 1):
        unit = v(-0.262, side * 0.14, 0.785)
        rig.add(rod(v(-0.255, side * 0.035, 0.79), unit - v(0, side * 0.03, 0), 0.0075, "trim_black", segments=6))
        rig.add(box(unit, (0.036, 0.062, 0.028), "trim_black", bevel=0.005))
        rig.taillight(box(unit + v(-0.0185, side * 0.006, 0), (0.004, 0.05, 0.022), "lens_clear"))
        rig.taillight(box(unit + v(-0.004, side * 0.0315, 0), (0.026, 0.004, 0.022), "lens_clear"))


def rack(rig):
    for side in (-1, 1):
        rig.add(sweep([v(-0.27, side * 0.06, 0.962), v(-0.22, side * 0.1, 0.962), v(-0.06, side * 0.11, 0.958), v(0.02, side * 0.12, 0.93), v(0.12, side * 0.125, 0.885), v(0.19, side * 0.122, 0.848)], 0.011, "frame_black", segments=8, per=4))
        rig.add(sweep([v(-0.07, side * 0.11, 0.955), v(-0.04, side * 0.105, 0.9), v(-0.02, side * 0.1, 0.87)], 0.009, "frame_black", segments=8, per=3))
        rig.add(sweep([v(-0.2, side * 0.1, 0.96), v(-0.19, side * 0.085, 0.9), v(-0.17, side * 0.07, 0.86)], 0.009, "frame_black", segments=8, per=3))
    rig.add(sweep([v(-0.27, -0.06, 0.962), v(-0.285, 0, 0.962), v(-0.27, 0.06, 0.962)], 0.011, "frame_black", segments=8, per=4))
    rig.add(plate([(-0.25, -0.075), (-0.07, -0.09), (-0.07, 0.09), (-0.25, 0.075)], "frame_black", origin=(0, 0, 0.962), u=(1, 0, 0), w=(0, 1, 0), depth=0.006, round=0.002))
    for x in (-0.21, -0.14, -0.07):
        rig.add(rod(v(x, -0.105, 0.963), v(x, 0.105, 0.963), 0.006, "frame_black", segments=6))


def cockpit(rig, steer):
    lamp_centre = v(1.443, 0, 1.035)
    axis = Vector((1, 0, -0.05)).normalized()
    rings = []
    for x, w, h, r in ((1.37, 0.14, 0.15, 0.06), (1.4, 0.186, 0.19, 0.085), (1.425, 0.19, 0.194, 0.088)):
        rings.append(ring(v(x, 0, lamp_centre.z + (1.425 - x) * 0.05), LEFT, UP, rounded_rect(w, h, r, 24)))
    rig.add(loft(rings, "himalayan450_plastic"))
    body, glass = headlamp(lamp_centre, axis, 0.086, depth=0.05, shell="trim_black", bezel="trim_black", lens="himalayan450_glass")
    rig.add(body)
    rig.headlight(glass)
    rig.add(revolve([(0.0, -0.032), (0.035, -0.026), (0.065, -0.012), (0.081, -0.001)], "polished", origin=lamp_centre, axis=axis, segments=28, per=2))
    rig.headlight(lathe_ring(lamp_centre + axis * 0.004, 0.071, 0.079, "lens_head", axis=axis))
    rig.add(box(lamp_centre + axis * 0.002, (0.008, 0.128, 0.022), "brushed"))
    rig.headlight(box(lamp_centre + axis * 0.007, (0.003, 0.118, 0.01), "lens_head"))
    rig.add(disc(lamp_centre + axis * 0.004 + v(0, 0, -0.04), axis, 0.018, 0.006, "polished", segments=14))
    for side in (-1, 1):
        base = v(1.36, side * 0.21, 0.93)
        rig.add(rod(base - v(0, side * 0.04, 0), base, 0.007, "trim_black", segments=6))
        rig.add(box(base + v(0.01, side * 0.015, 0), (0.045, 0.03, 0.02), "trim_black", bevel=0.003))
        rig.add(box(base + v(0.034, side * 0.015, 0), (0.004, 0.028, 0.016), "lens_clear"))
        rig.add(rod(v(1.405, side * 0.085, 1.07), v(1.37, side * 0.09, 1.19), 0.006, "trim_black", segments=6))
    lean = math.tan(math.radians(20))
    screen = []
    for i in range(8):
        t = i / 7
        half = 0.118 - 0.03 * t
        row = []
        for j in range(9):
            sj = -1 + 2 * j / 8
            z = 1.085 + 0.205 * t - (0.03 * sj * sj + 0.03 * sj ** 6) * t ** 3
            x = 1.418 - (z - 1.085) * lean - 0.016 * sj * sj
            row.append(v(x, half * sj, z))
        screen.append(row)
    rig.add(shell(screen, 0.004, "himalayan450_smoke"))
    dash = v(1.275, 0, 1.17)
    facing = Vector((-0.9, 0, 0.44)).normalized()
    rig.add(disc(dash, facing, 0.068, 0.035, "trim_black", segments=24))
    rig.add(disc(dash + facing * 0.018, facing, 0.054, 0.003, "gauge", segments=24))
    rig.add(rod(dash - facing * 0.02, v(1.27, 0, 1.06), 0.015, "trim_black", segments=8))
    clamp = steer.at_height(1.06)
    for side in (-1, 1):
        rig.add(rod(clamp + v(0, side * 0.035, 0), clamp + v(-0.005, side * 0.035, 0.08), 0.014, "engine_black", segments=8))
    grips = []
    bar = [v(1.03, -0.33, 1.15), v(1.07, -0.24, 1.155), v(1.105, -0.12, 1.155), v(1.115, 0, 1.155), v(1.105, 0.12, 1.155), v(1.07, 0.24, 1.155), v(1.03, 0.33, 1.15)]
    rig.add(sweep(bar, 0.012, "frame_black", segments=10, per=4))
    rig.add(box(v(1.115, 0, 1.17), (0.05, 0.12, 0.012), "trim_black", bevel=0.004))
    for side in (-1, 1):
        inner = v(1.03, side * 0.32, 1.15)
        outer = v(1.012, side * 0.418, 1.15)
        rig.add(grip(inner, outer, radius=0.017, material="rubber", end="trim_black"))
        grips.append(inner.lerp(outer, 0.45))
        rig.add(box(v(1.04, side * 0.295, 1.155), (0.05, 0.04, 0.045), "trim_black", bevel=0.006))
        rig.add(lever(v(1.065, side * 0.29, 1.165), v(1.045, side * 0.42, 1.145), material="trim_black"))
        rig.add(mirror(v(1.05, side * 0.27, 1.175), v(0.98, side * 0.355, 1.38), radius=0.045, material="trim_black", stalk="frame_black", facing=(-1, 0, 0.1)))
    rig.add(rod(v(1.06, -0.27, 1.175), v(1.045, -0.25, 1.215), 0.018, "trim_black", segments=10))
    return grips


def guards(rig):
    y = 0.235
    loop = [v(1.0, 0.15, 0.58), v(1.0, 0.215, 0.66), v(1.0, y, 0.75), v(0.995, y, 0.9), v(1.035, y, 0.968), v(1.15, y, 0.975), v(1.3, 0.232, 0.97), v(1.36, 0.226, 0.945), v(1.375, 0.22, 0.88), v(1.35, 0.216, 0.8), v(1.28, 0.218, 0.762), v(1.1, 0.226, 0.745), v(1.0, y, 0.75)]
    rig.add(sweep(loop, 0.012, "frame_black", segments=8, per=3), mirror=True)
    rig.add(sweep([v(1.3, 0.232, 0.97), v(1.32, 0.17, 0.99), v(1.3, 0.1, 0.995)], 0.011, "frame_black", segments=8, per=3), mirror=True)
    rig.add(sweep([v(0.995, y, 0.9), v(0.97, 0.2, 0.93), v(0.94, 0.16, 0.94)], 0.011, "frame_black", segments=8, per=3), mirror=True)
    badge = [(1.075, 0.88), (1.232, 0.886), (1.258, 0.9), (1.232, 0.914), (1.075, 0.91)]
    rig.add(extrude_outline(badge, 0.232, 0.246, "trim_black", round=0.003), mirror=True)
    x = 1.093
    for k in range(12):
        rig.add(extrude_outline([(x, 0.8915), (x + 0.0072, 0.8918), (x + 0.0072, 0.9025), (x, 0.9022)], 0.245, 0.2475, "polished"), mirror=True)
        x += 0.0094 + (0.007 if k == 4 else 0.0)
    rig.add(extrude_outline([(1.218, 0.8955), (1.246, 0.898), (1.246, 0.9), (1.218, 0.8985)], 0.245, 0.2475, "polished"), mirror=True)


def controls(rig):
    rig.add(extrude_outline([(0.5, 0.33), (0.6, 0.34), (0.62, 0.42), (0.56, 0.44)], 0.135, 0.145, "frame_black", round=0.003), mirror=True)
    pegs = []
    for side in (-1, 1):
        peg = v(0.53, side * 0.21, 0.355)
        pegs.append(peg)
        rig.add(box(peg, (0.05, 0.1, 0.022), "trim_black", bevel=0.004))
        rig.add(box(v(0.24, side * 0.2, 0.475), (0.04, 0.08, 0.018), "trim_black", bevel=0.004))
        rig.add(sweep([v(0.33, side * 0.135, 0.56), v(0.26, side * 0.16, 0.49), v(0.24, side * 0.16, 0.475)], 0.011, "frame_black", per=3))
    rig.add(lever(v(0.6, 0.15, 0.37), v(0.72, 0.16, 0.37), material="frame_black", width=0.016))
    rig.add(lever(v(0.6, -0.15, 0.34), v(0.73, -0.15, 0.32), material="frame_black", width=0.016))
    rig.add(sweep([v(0.58, 0.13, 0.27), v(0.46, 0.152, 0.252), v(0.34, 0.16, 0.24)], 0.011, "frame_black", per=3))
    rig.add(box(v(0.335, 0.162, 0.238), (0.04, 0.03, 0.008), "frame_black"))
    return pegs


def lathe_ring(centre, inner, outer, material, axis=(1, 0, 0)):
    return disc(centre, axis, outer, 0.004, material, segments=28, inner=inner)


def build():
    knob_front = {"count": 68, "size": (0.01, 0.022, 0.022), "rows": (0.5, 0.3, 0.7)}
    knob_rear = {"count": 62, "size": (0.011, 0.032, 0.025), "rows": (0.5, 0.26, 0.74)}
    rig = Rig(
        WHEELBASE,
        front=dict(rim=21, width=0.09, aspect=0.9, kind="laced", spokes=40, cross=3, crown=0.5, knobs=knob_front, rim_metal="himalayan450_rim", spoke_metal="steel", hub_metal="frame_black", flange=0.042, hub_width=0.052, rotors=[{"side": -1, "radius": 0.16, "inner": 0.068, "holes": 24, "carrier": None, "offset": 0.062}]),
        rear=dict(rim=17, width=0.14, aspect=0.8, kind="laced", spokes=40, cross=3, crown=0.45, knobs=knob_rear, rim_metal="himalayan450_rim", spoke_metal="steel", hub_metal="frame_black", flange=0.05, hub_width=0.06, rotors=[{"side": -1, "radius": 0.135, "inner": 0.066, "holes": 24, "carrier": None, "offset": 0.078}], sprocket_spec={"side": 1, "teeth": 45, "radius": 0.112, "offset": 0.085, "material": "frame_black"}),
    )
    rig.add(disc(rig.front_axle + v(0, -0.048, 0), LEFT, 0.071, 0.026, "frame_black", segments=24), "Wheel_F")
    rig.add(disc(rig.rear_axle + v(0, -0.062, 0), LEFT, 0.068, 0.03, "frame_black", segments=24), "Wheel_R")
    steer = rig.steering(RAKE, OFFSET)
    frame(rig, steer)
    fork(rig, steer)
    fenders(rig, steer)
    tank(rig)
    shrouds(rig)
    guards(rig)
    port = engine(rig)
    exhaust(rig, port)
    swingarm(rig)
    tail(rig)
    rack(rig)
    grips = cockpit(rig, steer)
    pegs = controls(rig)
    rig.rider(v(0.47, 0, 0.83), grips, pegs, outfit="adventure", helmet="adventure")
    return rig
