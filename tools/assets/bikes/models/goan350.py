import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from bikekit import (
    INCH,
    LEFT,
    UP,
    Rig,
    box,
    caliper,
    catmull,
    chain,
    disc,
    dot,
    ellipse,
    ellipsoid,
    extrude_outline,
    finned,
    fork_leg,
    grip,
    headlamp,
    lamp_lens,
    lathe,
    laced,
    lever,
    loft,
    loft_x,
    merge,
    mirror,
    register_material,
    revolve,
    ring,
    rod,
    rotor,
    outline,
    shell,
    slot,
    shock,
    spool_hub,
    sprocket,
    sweep,
    triple_clamp,
    v,
    wheel_rim,
)

PAINT = "#2f7f86"

ORANGE = register_material("goan350_orange", "#e2501d", roughness=0.28, metallic=0.1)
PIN = register_material("goan350_pinstripe", "#f1eee3", roughness=0.35, metallic=0.05)
RIM = register_material("goan350_rim", "#de5a1e", roughness=0.26, metallic=0.55)
FIN = register_material("goan350_fin", "#141517", roughness=0.78, metallic=0.1)
FIN_EDGE = register_material("goan350_fin_edge", "#c4c8ca", roughness=0.22, metallic=0.9)
EMBOSS = register_material("goan350_emboss", "#3b3e41", roughness=0.35, metallic=0.5)
REFLECTOR = register_material("goan350_reflector", "#2b2e31", roughness=0.25, metallic=0.85)
WHITEWALL = register_material("goan350_whitewall", "#ebe8dc", roughness=0.75, metallic=0.0)
DARK_ORANGE = register_material("goan350_orange_dark", "#8c280a", roughness=0.4, metallic=0.05)
PAN = register_material("goan350_seat_pan", "#6b4a2c", roughness=0.8, metallic=0.0)

FRONT_TYRE = (19, 0.1, 0.9)
REAR_TYRE = (16, 0.13, 0.9)
WHEELBASE = 1.4
RAKE = 26.0
FORK_OFFSET = 0.05


def table(points, per=8):
    dense = catmull([v(x, z, 0) for x, z in points], per)
    return [(p.x, p.y) for p in dense]


def lookup(tab, x):
    if x <= tab[0][0]:
        return tab[0][1]
    for (x0, y0), (x1, y1) in zip(tab, tab[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / max(x1 - x0, 1e-9)
    return tab[-1][1]


def power(value, exponent):
    return math.copysign(abs(value) ** exponent, value)


def tyre(rim_radius, width, height, band, segments=40):
    half = width / 2
    seat = width * 0.34
    crown = 0.55
    low = (1 - crown) * height
    side = [(rim_radius - 0.003, seat), (rim_radius + 0.008, seat + 0.005)]
    for k in range(1, 5):
        t = k / 4
        side.append((rim_radius + 0.008 + (low - 0.008) * t, seat + 0.005 + (half - seat - 0.005) * math.sin(t * math.pi / 2)))
    top = []
    for k in range(1, 12):
        a = math.pi * k / 12
        top.append((rim_radius + low + crown * height * math.sin(a), half * math.cos(a)))
    profile = [(r, -y) for r, y in side] + [(r, -y) for r, y in top] + [(r, y) for r, y in reversed(side)]
    materials = []
    for i in range(len(profile)):
        a = profile[i]
        b = profile[(i + 1) % len(profile)]
        mid = (a[0] + b[0]) / 2
        name = "tyre" if mid > rim_radius + low + crown * height * 0.42 else "tyre_wall"
        if rim_radius + band[0] * height < mid < rim_radius + band[1] * height:
            name = WHITEWALL
        if i == len(profile) - 1:
            name = "tyre_wall"
        materials.append(name)
    return lathe(profile, materials, segments=segments, loop=True)


def spoked_wheel(size, spokes, hub_width, flange, discs, sprocket_spec=None, band=(0.1, 0.48)):
    rim, width, aspect = size
    rim_r = rim * INCH / 2
    height = width * aspect
    rim_w = width * 0.62
    bm = tyre(rim_r, width, height, band)
    merge(bm, wheel_rim(rim_r, rim_w, RIM, segments=40, depth=0.02, lip=RIM))
    for side in (-1, 1):
        y = side * (rim_w / 2 - 0.004)
        merge(bm, lathe([(rim_r - 0.024, y - 0.0012), (rim_r + 0.001, y - 0.0012), (rim_r + 0.001, y + 0.0012), (rim_r - 0.024, y + 0.0012)], RIM, segments=32, loop=True))
    merge(bm, spool_hub(hub_width, flange, flange * 0.96, "engine_black"))
    merge(bm, shoulder_laced(rim_r, spokes, 3, flange, hub_width, rim_w / 2 - 0.0058, rim_r - 0.013))
    for spec in discs:
        merge(bm, rotor(**{**spec, "carrier": None}))
        merge(bm, rotor_carrier(spec["offset"], spec["hub_radius"], spec["inner"], spec["bolts"]))
    if sprocket_spec:
        merge(bm, sprocket(**sprocket_spec))
    return bm, rim_r + height


def shoulder_laced(rim_r, spokes, cross, flange, spread, shoulder_y, shoulder_r, radius=0.0021):
    bm = bmesh.new()
    step = 2 * math.pi / spokes
    for i in range(spokes):
        side = 1 if i % 2 else -1
        j = i // 2
        lead = 1 if j % 2 else -1
        rim_angle = step * i
        hub_angle = rim_angle + lead * cross * 2 * step
        inner = -0.003 if j % 2 else 0.003
        hub = v(math.cos(hub_angle) * flange, side * (spread + inner), math.sin(hub_angle) * flange)
        outer = v(math.cos(rim_angle) * shoulder_r, side * shoulder_y, math.sin(rim_angle) * shoulder_r)
        merge(bm, rod(hub, outer, radius, "steel", segments=5, caps=False))
        d = (hub - outer).normalized()
        merge(bm, rod(outer + d * 0.012, outer - d * 0.002, radius * 1.8, "steel", segments=4, caps=False))
    return bm


def rotor_carrier(offset, hub_radius, inner, bolts):
    side = 1 if offset > 0 else -1
    bm = disc(v(0, offset, 0), LEFT, inner + 0.004, 0.006, "engine_black", segments=36, inner=hub_radius)
    face = offset + side * 0.0032
    middle = (hub_radius + inner) / 2
    for k in range(bolts):
        t = 2 * math.pi * (k + 0.5) / bolts
        merge(bm, dot(v(math.cos(t) * middle, face, math.sin(t) * middle), (0, side, 0), (inner - hub_radius) * 0.3, "tyre", sides=12))
        t = 2 * math.pi * k / bolts
        merge(bm, disc(v(math.cos(t) * (inner + 0.001), offset, math.sin(t) * (inner + 0.001)), LEFT, 0.0055, 0.011, "chrome", segments=8))
    tone = offset - side * 0.012
    merge(bm, disc(v(0, tone, 0), LEFT, hub_radius + 0.016, 0.003, "steel", segments=32, inner=hub_radius + 0.002))
    for k in range(20):
        t = 2 * math.pi * k / 20
        merge(bm, dot(v(math.cos(t) * (hub_radius + 0.01), tone + side * 0.0017, math.sin(t) * (hub_radius + 0.01)), (0, side, 0), 0.0028, "tyre", sides=4))
    return bm


class Tank:
    def __init__(self):
        self.x0 = 0.548
        self.x1 = 1.046
        self.n = 2.5
        self.top = table([(0.548, 0.768), (0.57, 0.805), (0.62, 0.853), (0.70, 0.894), (0.80, 0.92), (0.88, 0.929), (0.95, 0.925), (1.0, 0.909), (1.03, 0.878), (1.046, 0.836)])
        self.bottom = table([(0.548, 0.748), (0.6, 0.728), (0.8, 0.72), (0.95, 0.724), (1.02, 0.742), (1.046, 0.77)])
        self.width = table([(0.548, 0.07), (0.58, 0.1), (0.64, 0.13), (0.73, 0.148), (0.83, 0.152), (0.92, 0.146), (0.99, 0.13), (1.03, 0.11), (1.046, 0.08)])

    def section(self, x):
        top = lookup(self.top, x)
        bottom = lookup(self.bottom, x)
        half = lookup(self.width, x)
        centre = bottom + (top - bottom) * 0.42
        reach = 0.035
        s = min(x - self.x0, self.x1 - x)
        scale = math.sqrt(max(0.0, 1 - (1 - s / reach) ** 2)) if s < reach else 1.0
        return centre, (top - centre) * scale, (centre - bottom) * scale, half * scale

    def point(self, x, t, lift=0.0):
        centre, up, down, half = self.section(x)
        c = math.cos(t)
        s = math.sin(t)
        e = 2 / self.n
        y = half * power(c, e)
        z = centre + (up if s >= 0 else down) * power(s, e)
        p = v(x, y, z)
        if lift:
            h = 1e-3
            du = self.point(min(x + h, self.x1), t) - self.point(max(x - h, self.x0), t)
            dv = self.point(x, t + h) - self.point(x, t - h)
            normal = du.cross(dv)
            if normal.length > 1e-12:
                normal.normalize()
                if normal.dot(p - v(x, 0, centre)) < 0:
                    normal = -normal
                p = p + normal * lift
        return p

    def angle_for(self, x, z):
        centre, up, down, half = self.section(x)
        if z >= centre:
            ratio = min(1.0, (z - centre) / max(up, 1e-6))
            return math.asin(ratio ** (self.n / 2))
        ratio = min(1.0, (centre - z) / max(down, 1e-6))
        return -math.asin(ratio ** (self.n / 2))

    def angle_for_width(self, x, y):
        _, _, _, half = self.section(x)
        ratio = min(1.0, max(0.0, y / max(half, 1e-6)))
        return math.acos(ratio ** (self.n / 2))

    def body(self, stations=22, count=26):
        rings = []
        for k in range(stations + 1):
            x = self.x0 + (self.x1 - self.x0) * (0.5 - 0.5 * math.cos(math.pi * k / stations))
            rings.append([self.point(x, 2 * math.pi * j / count) for j in range(count)])
        return loft(rings, "body", caps=True)

    def patch(self, x0, x1, bounds, material, lift, columns=15, rows=5, thickness=0.0012):
        grid = []
        for i in range(columns + 1):
            x = x0 + (x1 - x0) * i / columns
            t0, t1 = bounds(x)
            if t1 < t0:
                t0 = t1 = (t0 + t1) / 2
            grid.append([self.point(x, t0 + (t1 - t0) * j / rows, lift) for j in range(rows + 1)])
        return shell(grid, thickness, material)


PANEL_TOP = table([(0.605, 0.79), (0.62, 0.825), (0.69, 0.872), (0.80, 0.912), (0.90, 0.925), (0.975, 0.918)])


def panel_low(x):
    return 0.788 + 0.024 * (x - 0.605) / 0.37


def side_panel_bounds(tank, grow):
    x_start = 0.605 - grow
    x_end = 0.975 + grow

    def bounds(x):
        low = panel_low(x) - grow
        high = lookup(PANEL_TOP, x) + grow
        reach = 0.03
        s = x_end - x
        if s < reach:
            mid = (low + high) / 2
            f = math.sqrt(max(0.0, 1 - (1 - s / reach) ** 2))
            low = mid + (low - mid) * f
            high = mid + (high - mid) * f
        t_low = tank.angle_for(x, low)
        t_high = min(tank.angle_for(x, high), tank.angle_for_width(x, 0.088 - grow))
        return t_low, t_high

    return x_start, x_end, bounds


def stripe_bounds(tank, front, rear):
    def bounds(x):
        f = (x - 0.59) / 0.44
        t = tank.angle_for_width(x, rear + (front - rear) * max(0.0, min(1.0, f)) ** 0.8)
        return t, math.pi - t

    return bounds


class SidePanel:
    def __init__(self, points, y0, y1, rise, count=32):
        self.shape = outline(points, count)
        self.centre = sum(self.shape, Vector((0, 0))) / len(self.shape)
        self.y0 = y0
        self.y1 = y1
        self.rise = rise
        self.stations = [(1.0, y0), (1.0, y1 - 0.007), (0.99, y1 - 0.0015), (0.96, y1 + rise * 0.3), (0.88, y1 + rise * 0.6), (0.7, y1 + rise * 0.86), (0.4, y1 + rise * 0.98), (0.0, y1 + rise)]

    def body(self, material):
        rings = []
        for k, y in self.stations[:-1]:
            rings.append([v(self.centre.x + (p.x - self.centre.x) * k, y, self.centre.y + (p.y - self.centre.y) * k) for p in self.shape])
        return loft(rings, material, caps=True)

    def scale_of(self, x, z):
        d = Vector((x, z)) - self.centre
        if d.length < 1e-9:
            return 0.0
        best = None
        for i in range(len(self.shape)):
            a = self.shape[i] - self.centre
            b = self.shape[(i + 1) % len(self.shape)] - self.centre
            e = b - a
            den = d.x * e.y - d.y * e.x
            if abs(den) < 1e-12:
                continue
            t = (a.x * e.y - a.y * e.x) / den
            u = (a.x * d.y - a.y * d.x) / den
            if t > 0 and -1e-6 <= u <= 1 + 1e-6:
                best = t if best is None else min(best, t)
        return 1.0 / best if best else 1.0

    def surface(self, x, z):
        k = self.scale_of(x, z)
        stations = self.stations[2:]
        for (k0, y0), (k1, y1) in zip(stations, stations[1:]):
            if k1 <= k <= k0:
                return y0 + (y1 - y0) * (k0 - k) / max(k0 - k1, 1e-9)
        return stations[0][1] if k > stations[0][0] else stations[-1][1]

    def place(self, side, origin, lift=0.0009):
        def at(u, w):
            x = origin[0] - side * u
            z = origin[1] + w
            return v(x, side * (self.surface(x, z) + lift), z)

        return at


def fender_point(axle, a, s, crown, edge, w, n=3.0, lift=0.0):
    psi = s * math.pi / 2
    y = w * power(math.sin(psi), 2 / n)
    r = edge + (crown - edge) * abs(math.cos(psi)) ** (2 / n) + lift
    return v(axle.x + math.cos(a) * r, y, axle.z + math.sin(a) * r)


def fender(axle, a0, a1, crown, edge, w, material="body", span=1.0, lift=0.0, rows=24, cols=12, thickness=0.004, n=3.0):
    grid = []
    for i in range(rows + 1):
        a = math.radians(a0 + (a1 - a0) * i / rows)
        grid.append([fender_point(axle, a, -span + 2 * span * j / cols, crown, edge, w, n, lift) for j in range(cols + 1)])
    return shell(grid, thickness, material)


def fender_span(w, half, n=3.0):
    return math.asin(min(0.99, (half / w) ** (n / 2))) * 2 / math.pi


def fender_stripes(rig, axle, a0, a1, crown, edge, w, half):
    rig.add(fender(axle, a0, a1, crown, edge, w, PIN, span=fender_span(w, half + 0.006), lift=0.0035, rows=14, cols=3, thickness=0.001))
    rig.add(fender(axle, a0 + 0.6, a1 - 0.6, crown, edge, w, ORANGE, span=fender_span(w, half), lift=0.005, rows=14, cols=3, thickness=0.001))


def cable_route(points, radius, material):
    return sweep(points, radius, material, segments=6, per=4)


def text_shape(body, size, shear=0.0, spacing=1.0):
    curve = bpy.data.curves.new("goan350_text", "FONT")
    curve.body = body
    curve.size = size
    curve.shear = shear
    curve.space_character = spacing
    curve.resolution_u = 2
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    obj = bpy.data.objects.new("goan350_text", curve)
    bpy.context.scene.collection.objects.link(obj)
    mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    obj.to_mesh_clear()
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(curve)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    return bm


def strokes(segments, width):
    bm = bmesh.new()
    for a, b in segments:
        a = Vector((a[0], a[1], 0))
        b = Vector((b[0], b[1], 0))
        d = b - a
        if d.length < 1e-6:
            continue
        n = Vector((-d.y, d.x, 0)).normalized() * width / 2
        pieces = max(1, math.ceil(d.length / 0.014))
        low = [bm.verts.new(a + d * (k / pieces) - n) for k in range(pieces + 1)]
        high = [bm.verts.new(a + d * (k / pieces) + n) for k in range(pieces + 1)]
        for k in range(pieces):
            bm.faces.new([low[k], low[k + 1], high[k + 1], high[k]])
    return bm


def decal(bm, place, material):
    index = slot(material)
    for vert in bm.verts:
        vert.co = place(vert.co.x, vert.co.y)
    for face in bm.faces:
        face.material_index = index
        face.smooth = True
    return bm


def on_tank(tank, side, lift, origin=(0.0, 0.0)):
    def place(u, w):
        x = origin[0] - side * u
        z = origin[1] + w
        p = tank.point(x, tank.angle_for(x, z), lift)
        return v(p.x, side * p.y, p.z)

    return place


def inside_panel(x, z, margin):
    return 0.62 < x < 0.968 and panel_low(x) + margin < z < lookup(PANEL_TOP, x) - margin


def tank_graphics(rig, tank):
    lines = []
    for k in range(7):
        z = 0.803 + 0.0105 * k
        x0 = 0.611
        while not inside_panel(x0, z, 0.007) and x0 < 0.8:
            x0 += 0.002
        if x0 < 0.79:
            lines.append(((x0, z), (0.805, z)))
    petals = []
    centre = (0.905, 0.854)
    for k in range(18):
        a = 2 * math.pi * k / 18
        for r0, r1, spread in ((0.03, 0.05, 0.16), (0.055, 0.075, 0.11)):
            pts = [(centre[0] + math.cos(a + spread * (1 - 2 * j / 6)) * (r0 + (r1 - r0) * math.sin(math.pi * j / 6) ** 0.7), centre[1] + math.sin(a + spread * (1 - 2 * j / 6)) * (r0 + (r1 - r0) * math.sin(math.pi * j / 6) ** 0.7)) for j in range(7)]
            petals.extend(zip(pts, pts[1:]))
    for radius in (0.026, 0.08):
        pts = [(centre[0] + math.cos(2 * math.pi * j / 40) * radius, centre[1] + math.sin(2 * math.pi * j / 40) * radius) for j in range(41)]
        petals.extend(zip(pts, pts[1:]))
    petals = [(a, b) for a, b in petals if inside_panel(a[0], a[1], 0.006) and inside_panel(b[0], b[1], 0.006)]
    for side in (-1, 1):
        for segments, width in ((lines, 0.0052), (petals, 0.003)):
            local = [((-side * a[0], a[1]), (-side * b[0], b[1])) for a, b in segments]
            rig.add(decal(strokes(local, width), on_tank(tank, side, 0.0053), DARK_ORANGE))
        for text, dz in (("ROYAL", 0.011), ("ENFIELD", -0.011)):
            rig.add(decal(text_shape(text, 0.024, spacing=1.05), on_tank(tank, side, 0.0062, (0.912, 0.877 + dz)), PIN))


def dome(centre, radius, depth, material, axis=(0, 1, 0), segments=20):
    profile = [(0, 0), (radius, 0), (radius, depth * 0.55), (radius * 0.86, depth * 0.86), (radius * 0.5, depth), (0, depth)]
    return revolve(profile, material, origin=centre, axis=axis, segments=segments, per=1)


def slash_muffler(start, end, radii, cut, material, cap, segments=20):
    start = Vector(start)
    end = Vector(end)
    axis = end - start
    length = axis.length
    d = axis.normalized()
    side = d.cross(UP).normalized()
    up = side.cross(d).normalized()
    rings = []
    for index, (t, r) in enumerate(radii):
        centre = start + d * length * t
        points = []
        for k in range(segments):
            a = 2 * math.pi * k / segments
            p = centre + (side * math.cos(a) + up * math.sin(a)) * r
            if index == len(radii) - 1:
                p = p + d * cut * math.sin(a)
            points.append(p)
        rings.append(points)
    return loft(rings, material, caps=True, cap_material=cap)


def exhaust(rig, start, end, segments=20):
    axis = end - start
    length = axis.length
    d = axis.normalized()
    side = d.cross(UP).normalized()
    up = side.cross(d).normalized()

    def at(x):
        return (start.x - x) / (start.x - end.x)

    def centre(t):
        return start + d * length * t

    body = [(0.0, 0.019), (at(0.37), 0.026), (at(0.33), 0.042), (at(0.29), 0.051), (at(0.27), 0.052), (at(-0.115), 0.052), (at(-0.12), 0.048), (at(-0.13), 0.047), (1.0, 0.047)]
    rig.add(slash_muffler(start, end, body, 0.027, "chrome", "engine_black", segments=segments))
    rows = 16
    cols = 12
    grid = []
    for i in range(rows + 1):
        a = math.radians(25 + 172 * i / rows)
        u = max(0.0, (math.degrees(a) - 80) / 117)
        back = at(-0.122 + 0.1 * u ** 1.35)
        front = at(0.282 - 0.008 * u)
        radius = 0.0565
        row = []
        for j in range(cols + 1):
            t = front + (back - front) * j / cols
            row.append(centre(t) + (side * math.cos(a) + up * math.sin(a)) * radius)
        grid.append(row)
    rig.add(shell(grid, 0.0035, "polished"))
    for x in (0.2, -0.02):
        rig.add(dot(centre(at(x)) + (side * math.cos(math.radians(165)) + up * math.sin(math.radians(165))) * 0.0572, side * math.cos(math.radians(165)) + up * math.sin(math.radians(165)), 0.006, "chrome", sides=8))
    mount = centre(at(0.12)) + up * 0.05
    rig.add(rod(mount, v(0.13, -0.135, 0.5), 0.007, "frame_black", segments=6))


def build():
    front_bm, front_r = spoked_wheel(FRONT_TYRE, 40, 0.05, 0.05, [{"radius": 0.15, "inner": 0.1, "offset": -0.072, "holes": 36, "carrier": "engine_black", "hub_radius": 0.042, "bolts": 6}], band=(0.05, 0.27))
    rear_bm, rear_r = spoked_wheel(REAR_TYRE, 40, 0.06, 0.055, [{"radius": 0.135, "inner": 0.092, "offset": -0.078, "holes": 24, "carrier": "engine_black", "hub_radius": 0.045, "bolts": 5}], {"teeth": 40, "radius": 0.105, "offset": 0.092}, band=(0.06, 0.6))
    rig = Rig(WHEELBASE, (front_bm, front_r), (rear_bm, rear_r), name="goan350")
    fa = rig.front_axle
    ra = rig.rear_axle
    steer = rig.steering(RAKE, FORK_OFFSET)

    def leg(z, side):
        return steer.leg(z) + v(0, side * 0.095, 0)

    for side in (-1, 1):
        rig.add(fork_leg(leg(1.06, side), fa + v(0, side * 0.095, 0), stanchion=0.0205, slider=0.031, slider_len=0.31, upper="chrome", lower="polished", cap="frame_black"))
        rig.add(sweep([leg(0.98, side), leg(0.615, side)], 0.033, "body", per=1, segments=16))
        rig.add(disc(leg(0.612, side), steer.direction, 0.034, 0.012, "chrome", segments=16))
        rig.add(sweep([leg(0.53, side) + v(0, side * 0.029, 0), leg(0.44, side) + v(0, side * 0.029, 0)], 0.009, "lens_amber", per=1, segments=8))
    for z in (1.055,):
        rig.add(triple_clamp(steer.leg(z).lerp(steer.at_height(z), 0.45), steer.direction, 0.095, "frame_black", thickness=0.028, radius=0.032))
    rig.add(sweep([steer.at_height(0.76), steer.at_height(1.06)], 0.03, "frame_black", per=1, segments=14))
    rig.add(caliper(fa, 0.15, -0.072, angle=152, span=0.085, height=0.05, width=0.05, material="caliper_black"))
    rig.add(rod(fa + v(0, -0.095, 0), fa + v(-0.11, -0.08, 0.05), 0.012, "frame_black", segments=6))

    front_fender = (0.358, 0.286, 0.063)
    rig.add(fender(fa, 50, 162, *front_fender, rows=18, cols=10))
    rig.add(fender(fa, 160, 206, 0.356, 0.3, 0.061, material="trim_black", rows=8, cols=8))
    fender_stripes(rig, fa, 52, 160, *front_fender, 0.02)
    for side in (-1, 1):
        for a, dx in ((70, 0.025), (148, -0.035)):
            tip = fender_point(fa, math.radians(a), side * 0.96, *front_fender)
            rig.add(sweep([fa + v(dx, side * 0.07, 0.025), tip + v(0, side * 0.004, 0)], 0.006, "frame_black", per=1, segments=6))
            rig.add(dot(tip + v(0, side * 0.0045, 0), (0, side, 0), 0.0055, "chrome", sides=8))

    nacelle = [
        (1.032, 0.95, 0.066, 0.05, 0.074, 2.4),
        (1.07, 0.948, 0.094, 0.078, 0.096, 2.6),
        (1.13, 0.945, 0.1, 0.086, 0.098, 2.6),
        (1.18, 0.942, 0.097, 0.086, 0.094, 2.5),
        (1.2, 0.941, 0.092, 0.082, 0.09, 2.4),
    ]
    rig.add(loft_x(nacelle, "body", count=28, along=3))
    lamp_centre = v(1.262, 0, 0.94)
    lamp, lens = headlamp(lamp_centre, (1, 0, 0), 0.084, depth=0.085, shell="chrome", bezel="polished", lens="lens_head", segments=28)
    lens.free()
    rig.add(lamp)
    rig.add(revolve([(0.0, 0.004), (0.05, 0.002), (0.078, -0.006), (0.078, -0.01), (0.0, -0.01)], REFLECTOR, origin=lamp_centre, axis=(1, 0, 0), segments=28, per=1))
    rig.add(box(lamp_centre + v(0.005, 0, 0), (0.004, 0.13, 0.008), "chrome", bevel=0.001))
    rig.add(lathe([(0.03, 0.0), (0.036, 0.0), (0.036, 0.008), (0.03, 0.008)], "chrome", origin=lamp_centre + v(0.002, 0, 0.013), axis=(1, 0, 0), segments=20))
    rig.headlight(lamp_lens(lamp_centre + v(0.004, 0, 0.013), (1, 0, 0), 0.031, "lens_head", depth=0.012, segments=20))
    rig.headlight(lathe([(0.062, 0.0), (0.07, 0.0), (0.07, 0.004), (0.062, 0.004)], "lens_head", origin=lamp_centre + v(0.001, 0, 0), axis=(1, 0, 0), segments=28))
    visor = []
    for i in range(15):
        a = math.radians(8 + 164 * i / 14)
        reach = 0.006 + 0.026 * math.sin(a) ** 2.2
        radius = 0.091 + 0.004 * math.sin(a) ** 4
        visor.append([lamp_centre + v(-0.014 + (reach + 0.014) * k / 4, math.cos(a) * radius, math.sin(a) * (radius + 0.006 * k / 4)) for k in range(5)])
    rig.add(shell(visor, 0.0035, "polished"))
    rig.add(box(v(1.234, 0, 0.858), (0.006, 0.07, 0.014), "chrome", bevel=0.002))
    face = v(-0.45, 0, 1.0).normalized()
    for centre, radius in ((v(1.048, 0.014, 1.088), 0.047), (v(1.05, -0.072, 1.1), 0.026)):
        rig.add(revolve([(0.0, -0.045), (radius * 0.7, -0.044), (radius * 0.97, -0.03), (radius, -0.004), (radius, 0.0)], "trim_black", origin=centre, axis=face, segments=20, per=1))
        rig.add(lathe([(radius * 0.86, 0.0), (radius * 1.04, 0.0), (radius * 1.04, 0.004), (radius * 0.92, 0.007), (radius * 0.86, 0.005)], "chrome", origin=centre, axis=face, segments=20, loop=True))
        rig.add(disc(centre + face * 0.001, face, radius * 0.87, 0.002, "gauge", segments=20))
    rig.add(dot(v(1.048, 0.014, 1.088) + face * 0.0025 + v(0.012, -0.01, 0.005), face, 0.008, "lens_clear", sides=8))
    rig.add(rod(v(1.048, 0.014, 1.088) + face * 0.0025, v(1.048, 0.014, 1.088) + face * 0.0025 + v(-0.012, 0.025, -0.005), 0.0015, "lens_amber", segments=4))
    for side in (-1, 1):
        rig.add(rod(v(1.13, side * 0.1, 0.866), v(1.13, side * 0.185, 0.866), 0.007, "trim_black", segments=6))
        rig.add(revolve([(0, -0.03), (0.016, -0.026), (0.022, -0.01), (0.022, 0.0), (0, 0.0)], "chrome", origin=v(1.135, side * 0.2, 0.866), axis=(1, 0, 0), segments=14, per=1))
        rig.add(disc(v(1.136, side * 0.2, 0.866), (1, 0, 0), 0.019, 0.004, "lens_clear", segments=14))

    pivot = v(0.52, 0, 0.44)
    for side in (-1, 1):
        rig.add(sweep([v(1.0, side * 0.03, 0.8), v(0.99, side * 0.065, 0.66), v(0.975, side * 0.078, 0.45), v(0.955, side * 0.082, 0.3), v(0.89, side * 0.085, 0.235), v(0.66, side * 0.085, 0.235), v(0.57, side * 0.088, 0.28), v(0.535, side * 0.092, 0.4), v(0.53, side * 0.09, 0.56), v(0.52, side * 0.075, 0.72)], 0.016, "frame_black", per=3, segments=8))
        rig.add(sweep([v(0.53, side * 0.075, 0.725), v(0.38, side * 0.088, 0.715), v(0.24, side * 0.11, 0.695), v(0.142, side * 0.122, 0.68)], 0.015, "frame_black", per=4, segments=10))
        rig.add(sweep([v(0.55, side * 0.09, 0.32), v(0.38, side * 0.105, 0.4), v(0.225, side * 0.115, 0.48), v(0.19, side * 0.12, 0.56), v(0.16, side * 0.124, 0.665)], 0.014, "frame_black", per=3, segments=10))
        arm = [v(pivot.x, side * 0.1, pivot.z), v(0.3, side * 0.11, 0.395), v(0.05, side * 0.118, 0.335), v(-0.02, side * 0.118, ra.z)]
        rig.add(loft_x([(arm[0].x, arm[0].z, 0.016, 0.026, 0.026, 3.0, arm[0].y), (arm[1].x, arm[1].z, 0.016, 0.026, 0.026, 3.0, arm[1].y), (arm[2].x, arm[2].z, 0.014, 0.022, 0.022, 3.0, arm[2].y), (arm[3].x, arm[3].z, 0.014, 0.02, 0.02, 3.0, arm[3].y)], "frame_black", count=12, along=2))
        rig.add(shock(v(0.058, side * 0.135, 0.4), v(0.142, side * 0.135, 0.672), body_r=0.021, spring_r=0.029, wire_r=0.0048, coils=8, spring=(0.12, 0.66), body="engine_black", spring_material="chrome", segments=8))
    rig.add(rod(v(pivot.x, -0.13, pivot.z), v(pivot.x, 0.13, pivot.z), 0.014, "steel", segments=10))
    rig.add(sweep([v(1.02, 0, 0.95), v(0.9, 0, 0.86), v(0.7, 0, 0.78), v(0.53, 0, 0.73)], 0.024, "frame_black", per=3, segments=10))
    rig.add(rod(v(-0.01, -0.13, ra.z), v(-0.01, 0.13, ra.z), 0.011, "steel", segments=8))
    rig.add(caliper(ra, 0.135, -0.078, angle=100, span=0.07, height=0.042, width=0.045, material="caliper_black"))

    rig.add(chain(ra, 0.105, v(0.585, 0, 0.4), 0.04, 0.092, detail="band", pitch=0.03))
    rig.add(disc(v(0.585, 0.092, 0.4), LEFT, 0.04, 0.008, "steel", segments=16))
    guard = [(0.06, 0.37), (0.3, 0.43), (0.55, 0.47), (0.58, 0.44), (0.32, 0.405), (0.08, 0.35)]
    rig.add(extrude_outline(guard, 0.095, 0.105, "frame_black", round=0.003, count=24, smooth=True))
    rig.add(extrude_outline([(0.54, 0.36), (0.6, 0.35), (0.65, 0.4), (0.62, 0.47), (0.55, 0.46)], 0.1, 0.13, "engine_black", round=0.01, count=20, smooth=True))

    case = [(0.87, 0.535), (0.925, 0.495), (0.942, 0.415), (0.922, 0.33), (0.87, 0.292), (0.74, 0.283), (0.63, 0.298), (0.572, 0.335), (0.56, 0.405), (0.585, 0.468), (0.645, 0.505), (0.73, 0.532)]
    rig.add(extrude_outline(case, -0.1, 0.1, "engine_black", round=0.025, count=44, smooth=True))
    rig.add(extrude_outline([(0.64, 0.33), (0.7, 0.3), (0.86, 0.302), (0.915, 0.34), (0.92, 0.4), (0.875, 0.43), (0.8, 0.39), (0.72, 0.35)], -0.118, -0.098, "engine_black", round=0.008, count=32, smooth=True))
    clutch = v(0.678, -0.098, 0.418)
    rig.add(disc(clutch, (0, -1, 0), 0.084, 0.03, "engine_black", segments=32))
    rig.add(dome(clutch + v(0, -0.015, 0), 0.074, 0.024, "engine_black", axis=(0, -1, 0), segments=32))
    rig.add(lathe([(0.0735, 0.0), (0.079, 0.0), (0.079, 0.004), (0.0735, 0.004)], "fin_edge", origin=clutch + v(0, -0.0125, 0), axis=(0, -1, 0), segments=32))
    for k in range(8):
        a = 2 * math.pi * k / 8 + 0.3
        rig.add(dot(v(clutch.x + math.cos(a) * 0.079, clutch.y - 0.0168, clutch.z + math.sin(a) * 0.079), (0, -1, 0), 0.0042, "fin_edge", sides=6))
    for text, dz in (("ROYAL", 0.0095), ("ENFIELD", -0.0095)):
        emboss = text_shape(text, 0.0175, spacing=1.05)
        rig.add(decal(emboss, lambda u, w, dz=dz: v(clutch.x + u, clutch.y - 0.0398, clutch.z + dz + w), EMBOSS))
    magneto = v(0.8, -0.1, 0.462)
    rig.add(disc(magneto, (0, -1, 0), 0.058, 0.026, "engine_black", segments=28))
    rig.add(dome(magneto + v(0, -0.013, 0), 0.05, 0.018, "engine_black", axis=(0, -1, 0), segments=28))
    rig.add(lathe([(0.049, 0.0), (0.054, 0.0), (0.054, 0.003), (0.049, 0.003)], "fin_edge", origin=magneto + v(0, -0.011, 0), axis=(0, -1, 0), segments=28))
    rig.add(dome(v(0.885, -0.117, 0.372), 0.034, 0.016, "engine_black", axis=(0, -1, 0)))
    for x, z in ((0.6, 0.33), (0.6, 0.47), (0.905, 0.47), (0.915, 0.35), (0.76, 0.3), (0.85, 0.31), (0.73, 0.515)):
        rig.add(dot(v(x, -0.1015, z), (0, -1, 0), 0.0055, "fin_edge", sides=6))
    rig.add(rod(v(0.6, -0.092, 0.455), v(0.6, -0.092, 0.512), 0.012, "engine_black", segments=10))
    rig.add(disc(v(0.6, -0.092, 0.517), UP, 0.016, 0.011, "chrome", segments=12))
    rig.add(box(v(0.548, -0.1, 0.49), (0.03, 0.026, 0.045), "trim_black", bevel=0.007))
    rig.add(dot(v(0.548, -0.1135, 0.5), (0, -1, 0), 0.008, "lens_clear", sides=8))
    rig.add(cable_route([v(0.548, -0.1, 0.465), v(0.565, -0.105, 0.44), v(0.6, -0.105, 0.43)], 0.0035, "rubber"))
    rig.add(extrude_outline([(0.53, 0.33), (0.6, 0.315), (0.62, 0.36), (0.6, 0.42), (0.54, 0.43)], -0.115, -0.09, "engine_black", round=0.01, count=20, smooth=True))
    rig.add(rod(v(0.64, -0.075, 0.565), v(0.64, 0.07, 0.565), 0.034, "engine_black", segments=14))
    rig.add(box(v(0.73, 0, 0.27), (0.3, 0.16, 0.04), "engine_black", bevel=0.012))
    rig.add(extrude_outline([(0.62, 0.36), (0.72, 0.318), (0.87, 0.325), (0.932, 0.375), (0.93, 0.455), (0.87, 0.51), (0.76, 0.5), (0.66, 0.45)], 0.098, 0.12, "engine_black", round=0.01, count=36, smooth=True))
    rig.add(dome(v(0.835, 0.119, 0.428), 0.052, 0.012, "engine_black", axis=(0, 1, 0), segments=24))
    rig.add(lathe([(0.05, 0.0), (0.055, 0.0), (0.055, 0.003), (0.05, 0.003)], "fin_edge", origin=v(0.835, 0.121, 0.428), axis=(0, 1, 0), segments=24))
    for x, z in ((0.65, 0.4), (0.74, 0.335), (0.9, 0.35), (0.91, 0.46), (0.79, 0.49)):
        rig.add(dot(v(x, 0.1205, z), (0, 1, 0), 0.0055, "fin_edge", sides=6))
    tilt = math.radians(6)
    up = v(math.sin(tilt), 0, math.cos(tilt))
    base = v(0.785, 0, 0.525)
    rig.add(finned(base, up, 0.1, (0.05, 0.048), (0.1, 0.086), 8, FIN, FIN_EDGE, shape="square", corner=0.3, pitch_ratio=0.16, count=16))
    head_base = base + up * 0.1
    rig.add(finned(head_base, up, 0.095, (0.056, 0.054), (0.104, 0.09), 7, FIN, FIN_EDGE, shape="square", corner=0.3, pitch_ratio=0.18, taper=0.97, count=16))
    rot = Matrix.Rotation(tilt, 3, "Y")
    rocker = head_base + up * 0.112
    rig.add(box(rocker, (0.17, 0.12, 0.04), "engine_black", rotation=rot, bevel=0.014))
    for k in range(5):
        rig.add(box(rocker + up * 0.022 + v(-0.06 + 0.03 * k, 0, 0), (0.008, 0.1, 0.01), FIN, rotation=rot, bevel=0.003))
        rig.add(box(rocker + up * 0.0275 + v(-0.06 + 0.03 * k, 0, 0), (0.004, 0.096, 0.002), FIN_EDGE, rotation=rot, bevel=0.0))
    for dx in (-0.072, 0.072):
        for dy in (-0.05, 0.05):
            rig.add(disc(rocker + up * 0.02 + v(dx, dy, 0), up, 0.0065, 0.008, "chrome", segments=8))
    rig.add(sweep([head_base + up * 0.05 + v(-0.07, 0.0, 0), v(0.63, 0.0, 0.63), v(0.58, 0.0, 0.62)], 0.03, "engine_black", per=3, segments=12))
    port = head_base + up * 0.045 + v(0.095, -0.03, 0)

    header = [port, port + v(0.05, -0.02, -0.01), v(1.0, -0.075, 0.6), v(1.02, -0.098, 0.49), v(1.012, -0.11, 0.36), v(0.965, -0.122, 0.28), v(0.88, -0.132, 0.25), v(0.6, -0.142, 0.252), v(0.4, -0.148, 0.262)]
    rig.add(sweep(header, 0.0185, "chrome", per=4, segments=10))
    exhaust(rig, v(0.405, -0.148, 0.262), v(-0.225, -0.16, 0.312), segments=18)

    tank = Tank()
    rig.add(tank.body())
    for grow, material, lift in ((0.007, PIN, 0.0025), (0.0, ORANGE, 0.0045)):
        x0, x1, bounds = side_panel_bounds(tank, grow)
        rig.add(tank.patch(x0, x1, bounds, material, lift), mirror=True)
    rig.add(tank.patch(0.585, 1.03, stripe_bounds(tank, 0.031, 0.044), PIN, 0.0025, columns=20, rows=6))
    rig.add(tank.patch(0.59, 1.025, stripe_bounds(tank, 0.024, 0.037), ORANGE, 0.0045, columns=20, rows=6))
    tank_graphics(rig, tank)
    rig.add(dome(tank.point(0.84, math.pi / 2), 0.03, 0.012, "chrome", axis=(0, 0, 1)))

    panel = SidePanel([(0.475, 0.688), (0.3, 0.685), (0.262, 0.673), (0.244, 0.646), (0.242, 0.59), (0.252, 0.535), (0.279, 0.49), (0.323, 0.463), (0.39, 0.454), (0.445, 0.461), (0.474, 0.484), (0.487, 0.53), (0.489, 0.62), (0.486, 0.668)], 0.078, 0.12, 0.017)
    rig.add(panel.body("body"), mirror=True)
    for side in (-1, 1):
        rig.add(decal(text_shape("Goan Classic", 0.03, shear=0.28), panel.place(side, (0.367, 0.583)), PIN))
        rig.add(decal(text_shape("3 5 0", 0.0125, spacing=1.2), panel.place(side, (0.367, 0.556)), PIN))
    screw = panel.surface(0.455, 0.664)
    rig.add(dome(v(0.455, screw, 0.664), 0.0095, 0.005, "chrome", axis=(0, 1, 0), segments=12), mirror=True)
    rig.add(ellipsoid(v(0.575, 0.105, 0.628), (0.074, 0.042, 0.098), "body", count=16, rows=9), mirror=True)
    rig.add(box(v(0.37, 0, 0.58), (0.24, 0.15, 0.2), "engine_black", bevel=0.02))
    rig.add(box(v(0.61, 0, 0.64), (0.12, 0.17, 0.14), "engine_black", bevel=0.03))

    seat_top = table([(0.16, 0.796), (0.18, 0.816), (0.22, 0.824), (0.28, 0.811), (0.35, 0.786), (0.43, 0.776), (0.5, 0.783), (0.565, 0.796)])
    seat_bottom = table([(0.16, 0.738), (0.19, 0.716), (0.3, 0.713), (0.42, 0.726), (0.5, 0.742), (0.565, 0.76)])
    seat_half = table([(0.16, 0.11), (0.2, 0.158), (0.28, 0.16), (0.36, 0.14), (0.45, 0.095), (0.53, 0.062), (0.565, 0.042)])
    seat_rings = []
    for k in range(19):
        x = 0.16 + (0.565 - 0.16) * (0.5 - 0.5 * math.cos(math.pi * k / 18))
        if x - 0.16 < 0.05:
            f = math.sqrt(max(0.0, 1 - (1 - (x - 0.16) / 0.05) ** 2))
        elif 0.565 - x < 0.025:
            f = math.sqrt(max(0.0, 1 - (1 - (0.565 - x) / 0.025) ** 2))
        else:
            f = 1.0
        top = lookup(seat_top, x)
        bottom = lookup(seat_bottom, x)
        upper = min(0.034, (top - bottom) * 0.5)
        centre = top - upper
        seat_rings.append(ring(v(x, 0, centre), LEFT, UP, ellipse(lookup(seat_half, x) * f + 0.002, upper * f + 0.001, (centre - bottom) * f + 0.001, n=3.0, count=24)))
    rig.add(loft(seat_rings, "seat_black", caps=True))
    rig.add(extrude_outline([(0.185, 0.726), (0.2, 0.705), (0.3, 0.702), (0.43, 0.716), (0.52, 0.735), (0.535, 0.75), (0.43, 0.73), (0.3, 0.72)], -0.112, 0.112, PAN, round=0.005, count=24, smooth=True))
    rig.add(extrude_outline([(0.25, 0.706), (0.262, 0.682), (0.47, 0.682), (0.52, 0.71), (0.5, 0.728), (0.43, 0.716), (0.3, 0.703)], -0.098, 0.098, "frame_black", round=0.006, count=20, smooth=True))

    rear_fender = (0.337, 0.262, 0.096)
    rig.add(fender(ra, 36, 173, *rear_fender, rows=22, cols=10))
    fender_stripes(rig, ra, 38, 170, *rear_fender, 0.024)
    for side in (-1, 1):
        rig.add(sweep([v(-0.04, side * 0.118, 0.37), v(-0.12, side * 0.118, 0.52), v(-0.18, side * 0.112, 0.625)], 0.009, "frame_black", per=3, segments=8))
        rig.add(rod(v(-0.17, side * 0.112, 0.61), v(-0.195, side * 0.112, 0.655), 0.014, "frame_black", segments=10))
    rig.add(sweep([v(-0.215, 0, 0.575), v(-0.25, 0, 0.58)], 0.012, "frame_black", per=1, segments=8))
    rig.add(sweep([v(-0.255, 0, 0.51), v(-0.27, 0, 0.555)], 0.01, "frame_black", per=1, segments=8))
    tail_centre = v(-0.335, 0, 0.585)
    rig.add(revolve([(0.0, 0.11), (0.014, 0.104), (0.026, 0.085), (0.032, 0.055), (0.033, 0.02), (0.034, 0.0)], "trim_black", origin=tail_centre, axis=(1, 0, 0), segments=18, per=2))
    rig.add(lathe([(0.03, 0.0), (0.037, 0.0), (0.037, -0.006), (0.034, -0.01), (0.03, -0.008)], "chrome", origin=tail_centre, axis=(1, 0, 0), segments=18, loop=True))
    rig.taillight(lamp_lens(tail_centre, (-1, 0, 0), 0.031, "lens_tail", depth=0.012, segments=18))
    rig.add(sweep([v(-0.3, 0, 0.395), v(-0.34, 0, 0.46), v(-0.33, 0, 0.53)], 0.008, "frame_black", per=3, segments=8))
    rig.add(rod(v(-0.3, -0.12, 0.528), v(-0.3, 0.12, 0.528), 0.006, "frame_black", segments=6))
    for side in (-1, 1):
        centre = v(-0.33, side * 0.13, 0.528)
        rig.add(revolve([(0.0, 0.065), (0.012, 0.06), (0.019, 0.04), (0.021, 0.012), (0.022, 0.0)], "trim_black", origin=centre, axis=(1, 0, 0), segments=14, per=2))
        rig.add(lathe([(0.018, 0.0), (0.024, 0.0), (0.024, -0.005), (0.018, -0.006)], "chrome", origin=centre, axis=(1, 0, 0), segments=14, loop=True))
        rig.add(lamp_lens(centre, (-1, 0, 0), 0.019, "lens_amber", depth=0.008, segments=14))
    rig.add(box(v(-0.36, 0, 0.42), (0.008, 0.17, 0.12), "trim_black", rotation=Matrix.Rotation(math.radians(-12), 3, "Y"), bevel=0.003))
    rig.add(dome(v(-0.366, 0, 0.42), 0.028, 0.004, "chrome", axis=(-1, 0, 0.2)))

    clamp_z = 1.07
    grips = []
    axes = {}
    for side in (-1, 1):
        bar = [v(1.035, side * 0.08, clamp_z - 0.005), v(1.02, side * 0.105, clamp_z + 0.03), v(0.985, side * 0.115, 1.14), v(0.958, side * 0.14, 1.177), v(0.935, side * 0.21, 1.184), v(0.905, side * 0.285, 1.18), v(0.835, side * 0.4, 1.172)]
        rig.add(sweep(bar, 0.0115, "chrome", per=4, segments=8))
        inner = v(0.9, side * 0.293, 1.18)
        outer = v(0.838, side * 0.398, 1.172)
        rig.add(grip(inner, outer, radius=0.017))
        axis = (outer - inner).normalized()
        axes[side] = tuple(axis)
        grips.append(inner.lerp(outer, 0.5))
        rig.add(box(v(0.905, side * 0.268, 1.184), (0.046, 0.042, 0.048), "trim_black", bevel=0.008))
        rig.add(dot(v(0.903, side * 0.268, 1.2085), UP, 0.0065, "lens_tail" if side < 0 else "fin_edge", sides=8))
        rig.add(dot(v(0.903, side * 0.2895, 1.186), (0, side, 0), 0.007, "fin_edge", sides=8))
        rig.add(lever(v(0.93, side * 0.28, 1.19), v(0.875, side * 0.39, 1.178), "alloy"))
        rig.add(mirror(v(0.915, side * 0.255, 1.2), v(0.88, side * 0.455, 1.37), radius=0.05, material="chrome", stalk="chrome"))
        rig.add(sweep([v(0.915, side * 0.25, 1.172), v(0.99, side * 0.21, 1.15), v(1.07, side * 0.13, 1.06), v(1.07, side * 0.1, 0.95), v(1.03, side * 0.07, 0.86)], 0.0045, "rubber", per=4, segments=6))
    rig.add(sweep([v(1.03, 0.07, 0.86), v(1.0, 0.06, 0.76), v(0.95, 0.03, 0.66), v(0.86, -0.04, 0.6), v(0.8, -0.1, 0.52)], 0.0045, "rubber", per=4, segments=6))
    hose = [v(1.03, -0.07, 0.86)] + [steer.leg(z) + v(-0.028, -0.132, 0) for z in (0.76, 0.6, 0.47)] + [fa + v(-0.115, -0.1, 0.075)]
    rig.add(sweep(hose, 0.0042, "rubber", per=4, segments=6))
    rig.add(box(v(0.93, -0.245, 1.21), (0.035, 0.03, 0.025), "trim_black", bevel=0.006))
    rig.add(rod(v(1.03, -0.09, clamp_z), v(1.03, 0.09, clamp_z), 0.012, "chrome", segments=8))

    pegs = [v(0.585, side * 0.205, 0.3) for side in (-1, 1)]
    for peg in pegs:
        s = math.copysign(1, peg.y)
        rig.add(rod(peg - v(0, s * 0.11, 0), peg + v(0, s * 0.04, 0), 0.015, "rubber", segments=8))
        rig.add(box(v(0.585, s * 0.11, 0.3), (0.05, 0.03, 0.06), "frame_black", bevel=0.008))
    rig.add(sweep([v(0.58, -0.15, 0.32), v(0.66, -0.165, 0.3), v(0.73, -0.17, 0.28)], 0.007, "frame_black", per=2, segments=6))
    rig.add(box(v(0.735, -0.18, 0.282), (0.04, 0.035, 0.012), "rubber", bevel=0.004))
    rig.add(sweep([v(0.6, 0.15, 0.37), v(0.67, 0.17, 0.33), v(0.72, 0.18, 0.31)], 0.007, "frame_black", per=2, segments=6))
    rig.add(rod(v(0.72, 0.16, 0.31), v(0.72, 0.21, 0.31), 0.009, "rubber", segments=6))

    rig.rider(v(0.355, 0, 0.775), grips, pegs, outfit="classic", helmet="open", grip_axes={-1: axes[-1], 1: axes[1]})
    return rig
