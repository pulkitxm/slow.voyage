import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cars"))
sys.path.insert(0, HERE)

import bmesh
import bpy
from mathutils import Matrix, Vector

from carkit import PALETTE, SLOTS, Model, box, closed, curve, hexahedron, lathe, material_named, slot

INCH = 0.0254
UP = Vector((0, 0, 1))
FORWARD = Vector((1, 0, 0))
LEFT = Vector((0, 1, 0))

EXTRA = {
    "engine": {"color": "#8d9194", "roughness": 0.4, "metallic": 0.7},
    "engine_black": {"color": "#1f2123", "roughness": 0.5, "metallic": 0.45},
    "fin_edge": {"color": "#b9bdbf", "roughness": 0.3, "metallic": 0.85},
    "frame_black": {"color": "#141516", "roughness": 0.45, "metallic": 0.35},
    "helmet": {"color": "#121314", "roughness": 0.3, "metallic": 0.1},
    "helmet_light": {"color": "#e9e6dc", "roughness": 0.3, "metallic": 0.05},
    "visor": {"color": "#07090c", "roughness": 0.05, "metallic": 0.5},
    "jacket": {"color": "#4a3122", "roughness": 0.65, "metallic": 0.0},
    "jacket_dark": {"color": "#18191b", "roughness": 0.6, "metallic": 0.0},
    "jacket_grey": {"color": "#5a5f5c", "roughness": 0.8, "metallic": 0.0},
    "denim": {"color": "#27364d", "roughness": 0.92, "metallic": 0.0},
    "boot": {"color": "#1d1713", "roughness": 0.55, "metallic": 0.0},
    "glove": {"color": "#121212", "roughness": 0.7, "metallic": 0.0},
    "whitewall": {"color": "#ecebe4", "roughness": 0.8, "metallic": 0.0},
    "tyre_wall": {"color": "#1c1d1d", "roughness": 0.82, "metallic": 0.0},
    "rubber": {"color": "#111212", "roughness": 0.9, "metallic": 0.0},
    "chain": {"color": "#3a3b3c", "roughness": 0.45, "metallic": 0.8},
    "alloy": {"color": "#b4b9bc", "roughness": 0.34, "metallic": 0.85},
    "polished": {"color": "#d8dbdc", "roughness": 0.16, "metallic": 0.95},
    "brushed": {"color": "#9fa4a7", "roughness": 0.42, "metallic": 0.9},
    "bronze": {"color": "#8a6a3a", "roughness": 0.4, "metallic": 0.8},
    "caliper_gold": {"color": "#c69a33", "roughness": 0.35, "metallic": 0.6},
    "caliper_black": {"color": "#1a1b1c", "roughness": 0.45, "metallic": 0.3},
    "gauge": {"color": "#0b0c0d", "roughness": 0.2, "metallic": 0.2},
    "lining": {"color": "#0e0e0f", "roughness": 0.9, "metallic": 0.0},
    "skin": {"color": "#b98263", "roughness": 0.6, "metallic": 0.0},
    "sole": {"color": "#0b0b0b", "roughness": 0.85, "metallic": 0.0},
    "leather_brown": {"color": "#4b2e1d", "roughness": 0.55, "metallic": 0.0},
    "leather_black": {"color": "#141414", "roughness": 0.45, "metallic": 0.0},
    "leather_tan": {"color": "#8a5a33", "roughness": 0.55, "metallic": 0.0},
    "textile_black": {"color": "#1f2124", "roughness": 0.85, "metallic": 0.0},
    "textile_grey": {"color": "#5a6066", "roughness": 0.85, "metallic": 0.0},
    "textile_sand": {"color": "#9a8a68", "roughness": 0.85, "metallic": 0.0},
    "cargo": {"color": "#45473c", "roughness": 0.9, "metallic": 0.0},
    "denim_dark": {"color": "#1c2433", "roughness": 0.92, "metallic": 0.0},
    "suit_white": {"color": "#e2e1dc", "roughness": 0.45, "metallic": 0.0},
    "suit_red": {"color": "#a3161b", "roughness": 0.45, "metallic": 0.0},
    "boot_brown": {"color": "#3b2416", "roughness": 0.55, "metallic": 0.0},
    "helmet_white": {"color": "#ebe9e3", "roughness": 0.22, "metallic": 0.05},
    "helmet_matte": {"color": "#26282a", "roughness": 0.7, "metallic": 0.0},
    "helmet_red": {"color": "#a8161c", "roughness": 0.22, "metallic": 0.05},
    "visor_iridium": {"color": "#1b2a48", "roughness": 0.05, "metallic": 0.85},
    "seat_black": {"color": "#161616", "roughness": 0.7, "metallic": 0.0},
    "seat_brown": {"color": "#4a2c1b", "roughness": 0.65, "metallic": 0.0},
    "seat_tan": {"color": "#9a6b3f", "roughness": 0.65, "metallic": 0.0},
}


def register_material(name, color, roughness=0.5, metallic=0.0, alpha=1.0):
    recipe = {"color": color, "roughness": roughness, "metallic": metallic}
    if alpha < 1.0:
        recipe["alpha"] = alpha
    if name in PALETTE:
        if PALETTE[name] != recipe:
            raise ValueError(f"material {name} already registered with {PALETTE[name]}")
        return name
    PALETTE[name] = recipe
    SLOTS.append(name)
    return name


for _name, _recipe in EXTRA.items():
    register_material(_name, _recipe["color"], _recipe["roughness"], _recipe["metallic"], _recipe.get("alpha", 1.0))


def v(x, y=0.0, z=0.0):
    return Vector((x, y, z))


def vec(p):
    return p.copy() if isinstance(p, Vector) else Vector(p)


def _centripetal(p0, p1, p2, p3, t):
    def knot(ti, a, b):
        return ti + max((b - a).length, 1e-6) ** 0.5

    t0 = 0.0
    t1 = knot(t0, p0, p1)
    t2 = knot(t1, p1, p2)
    t3 = knot(t2, p2, p3)
    u = t1 + (t2 - t1) * t
    a1 = p0 * ((t1 - u) / (t1 - t0)) + p1 * ((u - t0) / (t1 - t0))
    a2 = p1 * ((t2 - u) / (t2 - t1)) + p2 * ((u - t1) / (t2 - t1))
    a3 = p2 * ((t3 - u) / (t3 - t2)) + p3 * ((u - t2) / (t3 - t2))
    b1 = a1 * ((t2 - u) / (t2 - t0)) + a2 * ((u - t0) / (t2 - t0))
    b2 = a2 * ((t3 - u) / (t3 - t1)) + a3 * ((u - t1) / (t3 - t1))
    return b1 * ((t2 - u) / (t2 - t1)) + b2 * ((u - t1) / (t2 - t1))


def catmull(points, per=6, loop=False):
    points = [vec(p) for p in points]
    count = len(points)
    if per <= 1 or count < 2:
        return points
    if count == 2 and not loop:
        return [points[0].lerp(points[1], s / per) for s in range(per + 1)]
    if loop:
        padded = [points[-1], *points, points[0], points[1]]
        spans = count
    else:
        padded = [points[0] * 2 - points[1], *points, points[-1] * 2 - points[-2]]
        spans = count - 1
    out = []
    for i in range(spans):
        p0, p1, p2, p3 = padded[i : i + 4]
        for s in range(per):
            out.append(_centripetal(p0, p1, p2, p3, s / per))
    if not loop:
        out.append(points[-1])
    return out


spline = catmull


def resample(points, count, loop=True, smooth=True):
    dense = catmull(points, 8, loop) if smooth else [vec(p) for p in points]
    chain = dense + ([dense[0]] if loop else [])
    lengths = [0.0]
    for a, b in zip(chain, chain[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    total = lengths[-1]
    steps = count if loop else count - 1
    out = []
    j = 0
    for k in range(count):
        target = total * k / steps
        while j < len(lengths) - 2 and lengths[j + 1] < target:
            j += 1
        span = max(lengths[j + 1] - lengths[j], 1e-12)
        out.append(chain[j].lerp(chain[j + 1], (target - lengths[j]) / span))
    return out


def signed_area(points):
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))


def normalize_loop(points):
    points = [Vector((p[0], p[1])) for p in points]
    if signed_area(points) < 0:
        points.reverse()
    centre = sum(points, Vector((0, 0))) / len(points)
    start = min(range(len(points)), key=lambda i: abs(math.atan2(points[i].y - centre.y, points[i].x - centre.x)))
    return points[start:] + points[:start]


def ellipse(right, up, down=None, left=None, n=2.0, count=24):
    down = up if down is None else down
    left = right if left is None else left
    out = []
    for s in range(count):
        t = 2 * math.pi * s / count
        c = math.cos(t)
        sn = math.sin(t)
        a = (right if c >= 0 else left) * math.copysign(abs(c) ** (2 / n), c)
        b = (up if sn >= 0 else down) * math.copysign(abs(sn) ** (2 / n), sn)
        out.append(Vector((a, b)))
    return out


def circle(radius, count=16):
    return ellipse(radius, radius, count=count)


def rounded_rect(width, height, radius, count=24):
    hw = width / 2
    hh = height / 2
    r = max(1e-5, min(radius, hw, hh))
    dense = [Vector((hw, 0.0))]
    corners = ((hw - r, hh - r, 0.0), (-hw + r, hh - r, 0.5 * math.pi), (-hw + r, -hh + r, math.pi), (hw - r, -hh + r, 1.5 * math.pi))
    for cx, cy, start in corners:
        for k in range(9):
            a = start + 0.5 * math.pi * k / 8
            dense.append(Vector((cx + r * math.cos(a), cy + r * math.sin(a))))
    dense.append(Vector((hw, -1e-6)))
    return resample(dense[:-1], count, loop=True, smooth=False)


def outline(points, count=32, smooth=True):
    return normalize_loop(resample(normalize_loop(points), count, loop=True, smooth=smooth))


def ring(origin, u, w, profile):
    origin = vec(origin)
    u = vec(u)
    w = vec(w)
    return [origin + u * p[0] + w * p[1] for p in profile]


def _unique(items):
    out = []
    for item in items:
        if item not in out:
            out.append(item)
    return out


def subdivided(bm, levels=1):
    mesh = bpy.data.meshes.new("subdivision")
    bm.to_mesh(mesh)
    bm.free()
    item = bpy.data.objects.new("subdivision", mesh)
    bpy.context.scene.collection.objects.link(item)
    modifier = item.modifiers.new("subdivision", "SUBSURF")
    modifier.levels = levels
    modifier.render_levels = levels
    graph = bpy.context.evaluated_depsgraph_get()
    graph.update()
    out = bmesh.new()
    out.from_object(item, graph)
    bpy.data.objects.remove(item)
    bpy.data.meshes.remove(mesh)
    return closed(out)


def loft(rings, material, caps=True, along=1, loop=False, subdivide=0, cap_material=None, crease=0.0):
    rings = [[vec(p) for p in r] for r in rings]
    count = len(rings[0])
    spans = len(rings) - (0 if loop else 1)
    materials = list(material) if isinstance(material, (list, tuple)) else [material] * spans
    if along > 1 and len(rings) > 1:
        columns = [catmull([r[j] for r in rings], along, loop) for j in range(count)]
        rings = [[column[i] for column in columns] for i in range(len(columns[0]))]
        materials = [m for m in materials for _ in range(along)]
    bm = bmesh.new()
    verts = []
    for r in rings:
        centre = sum(r, Vector()) / len(r)
        if max((p - centre).length for p in r) < 1e-7:
            single = bm.verts.new(centre)
            verts.append([single] * count)
        else:
            verts.append([bm.verts.new(p) for p in r])
    total = len(verts) - (0 if loop else 1)
    for i in range(total):
        a = verts[i]
        b = verts[(i + 1) % len(verts)]
        index = slot(materials[min(i, len(materials) - 1)])
        for s in range(count):
            t = (s + 1) % count
            quad = _unique([a[s], a[t], b[t], b[s]])
            if len(quad) < 3:
                continue
            try:
                bm.faces.new(quad).material_index = index
            except ValueError:
                pass
    boundary = []
    if caps and not loop:
        for row, fallback in ((verts[0], materials[0]), (verts[-1], materials[-1])):
            if len(set(row)) < 3:
                continue
            try:
                bm.faces.new(row).material_index = slot(cap_material or fallback)
                boundary.append(row)
            except ValueError:
                pass
    if crease and boundary:
        layer = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
        for row in boundary:
            for s in range(count):
                edge = bm.edges.get((row[s], row[(s + 1) % count]))
                if edge:
                    edge[layer] = crease
    bm = closed(bm)
    if subdivide:
        bm = subdivided(bm, subdivide)
    return bm


def loft_x(stations, material, count=24, along=2, caps=True, subdivide=0):
    rings = []
    for station in stations:
        x, z, half, top, bottom = station[:5]
        n = station[5] if len(station) > 5 else 2.0
        y0 = station[6] if len(station) > 6 else 0.0
        rings.append(ring(v(x, y0, z), LEFT, UP, ellipse(half, top, bottom, n=n, count=count)))
    return loft(rings, material, caps=caps, along=along, subdivide=subdivide)


def path_frames(points, up=None):
    count = len(points)
    tangents = []
    for i in range(count):
        a = points[max(0, i - 1)]
        b = points[min(count - 1, i + 1)]
        t = b - a
        tangents.append(t.normalized() if t.length > 1e-9 else (tangents[-1] if tangents else FORWARD.copy()))
    frames = []
    if up is not None:
        hint = vec(up).normalized()
        previous = None
        for t in tangents:
            b = hint - t * hint.dot(t)
            if b.length < 1e-6:
                b = previous if previous is not None else t.orthogonal()
            b.normalize()
            a = b.cross(t).normalized()
            b = t.cross(a).normalized()
            previous = b
            frames.append((t, a, b))
        return frames
    helper = UP if abs(tangents[0].z) < 0.9 else FORWARD
    a = helper.cross(tangents[0]).normalized()
    for t in tangents:
        a = a - t * a.dot(t)
        if a.length < 1e-6:
            a = helper.cross(t)
        a.normalize()
        b = t.cross(a).normalized()
        frames.append((t, a, b))
    return frames


def _blend_profiles(p, q, f):
    return [Vector((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)) for a, b in zip(p, q)]


def loft_path(points, profiles, material, per=4, up=None, caps=True, subdivide=0, cap_material=None):
    controls = [vec(p) for p in points]
    path = catmull(controls, per)
    frames = path_frames(path, up)
    spans = len(controls) - 1
    is_single = not callable(profiles) and not isinstance(profiles[0], list) and isinstance(profiles[0][0], (int, float))
    rings = []
    last = len(path) - 1
    for k, point in enumerate(path):
        t = k / last if last else 0.0
        if callable(profiles):
            profile = profiles(t)
        elif is_single:
            profile = profiles
        else:
            i = min(k // per, spans - 1) if per > 1 else min(k, spans - 1)
            f = (k - i * per) / per if per > 1 else 0.0
            if k == last:
                i, f = spans - 1, 1.0
            profile = _blend_profiles(profiles[i], profiles[i + 1], f)
        _, a, b = frames[k]
        rings.append(ring(point, a, b, profile))
    if isinstance(material, (list, tuple)):
        material = [m for m in material for _ in range(max(1, per))]
    return loft(rings, material, caps=caps, subdivide=subdivide, cap_material=cap_material)


def sweep(points, radius, material, segments=12, per=6, caps=True, up=None):
    controls = [vec(p) for p in points]
    spans = max(1, len(controls) - 1)
    if callable(radius):
        size = radius
    elif isinstance(radius, (list, tuple)):
        values = list(radius)

        def size(t):
            x = t * spans
            i = min(int(x), spans - 1)
            return values[i] + (values[i + 1] - values[i]) * (x - i)

    else:

        def size(t):
            return radius

    unit = circle(1.0, segments)
    return loft_path(controls, lambda t: [p * size(t) for p in unit], material, per=per, up=up, caps=caps)


tube = sweep


def rod(a, b, radius, material, segments=6, caps=True):
    a = vec(a)
    b = vec(b)
    axis = b - a
    length = axis.length
    if caps:
        profile = [(0, 0), (radius, 0), (radius, length), (0, length)]
    else:
        profile = [(radius, 0), (radius, length)]
    return lathe(profile, material, origin=a, axis=axis, segments=segments, loop=False)


def revolve(profile, material, origin=(0, 0, 0), axis=(0, 1, 0), segments=24, per=1, close=False):
    points = [Vector((p[0], p[1])) for p in profile]
    materials = list(material) if isinstance(material, (list, tuple)) else None
    if per > 1:
        points = catmull(points, per, close)
        if materials:
            materials = [m for m in materials for _ in range(per)]
            materials += [materials[-1]] * (len(points) - len(materials))
    points = [(max(0.0, p.x), p.y) for p in points]
    return lathe(points, materials or material, origin=origin, axis=axis, segments=segments, loop=close)


def dot(centre, normal, radius, material, sides=6):
    centre = vec(centre)
    _, a, b = path_frames([centre - vec(normal), centre + vec(normal)])[0]
    bm = bmesh.new()
    verts = [bm.verts.new(centre + (a * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * radius) for k in range(sides)]
    face = bm.faces.new(verts)
    face.material_index = slot(material)
    if face.normal.dot(vec(normal)) < 0:
        face.normal_flip()
    return bm


def disc(centre, axis, radius, thickness, material, segments=24, inner=0.0):
    profile = [(inner, 0), (radius, 0), (radius, thickness), (inner, thickness)]
    return lathe(profile, material, origin=vec(centre) - vec(axis).normalized() * thickness / 2, axis=axis, segments=segments)


def ellipsoid(centre, radii, material, count=16, rows=8, axes=None):
    centre = vec(centre)
    if isinstance(radii, (int, float)):
        radii = (radii, radii, radii)
    ax = [vec(a).normalized() for a in axes] if axes else [FORWARD, LEFT, UP]
    rings = []
    for k in range(rows + 1):
        phi = math.pi * k / rows
        z = -math.cos(phi)
        r = math.sin(phi)
        rings.append([centre + ax[0] * (radii[0] * r * math.cos(t)) + ax[1] * (radii[1] * r * math.sin(t)) + ax[2] * (radii[2] * z) for t in (2 * math.pi * s / count for s in range(count))])
    return loft(rings, material, caps=False)


def capsule(a, b, r0, r1, material, squash=1.0, segments=12, rings=4):
    a = vec(a)
    b = vec(b)
    axis = b - a
    length = axis.length
    axis.normalize()
    side = LEFT - axis * axis.y
    if side.length < 1e-4:
        side = FORWARD - axis * axis.x
    side.normalize()
    depth = axis.cross(side)
    stations = []
    for k in range(rings + 1):
        angle = math.pi / 2 * (1 - k / rings)
        stations.append((-r0 * math.sin(angle), r0 * math.cos(angle)))
    for k in range(rings + 1):
        angle = math.pi / 2 * k / rings
        stations.append((length + r1 * math.sin(angle), r1 * math.cos(angle)))
    loops = []
    for along, radius in stations:
        centre = a + axis * along
        loops.append([centre + (side * math.cos(t) * squash + depth * math.sin(t)) * radius for t in (2 * math.pi * s / segments for s in range(segments))])
    return loft(loops, material, caps=False)


def plate(points, material, origin=(0, 0, 0), u=(1, 0, 0), w=(0, 0, 1), depth=0.02, round=0.0, steps=2, count=None, smooth=False, cap_material=None):
    shape = outline(points, count, smooth) if count else normalize_loop(points)
    n = len(shape)
    normals = []
    for i in range(n):
        a = shape[i - 1]
        b = shape[i]
        c = shape[(i + 1) % n]
        e1 = b - a
        e2 = c - b
        n1 = Vector((e1.y, -e1.x))
        n2 = Vector((e2.y, -e2.x))
        if n1.length > 1e-12:
            n1.normalize()
        if n2.length > 1e-12:
            n2.normalize()
        m = n1 + n2
        m = m.normalized() if m.length > 1e-9 else n1
        cosine = max(0.35, m.dot(n1)) if n1.length > 0 else 1.0
        normals.append(m / cosine)
    origin = vec(origin)
    u = vec(u).normalized()
    w = vec(w).normalized()
    out = w.cross(u).normalized()
    stations = []
    if round > 0:
        r = min(round, depth / 2)
        for k in range(steps + 1):
            phi = 0.5 * math.pi * k / steps
            stations.append((r * (1 - math.sin(phi)), r * (1 - math.cos(phi))))
        for k in range(steps, -1, -1):
            phi = 0.5 * math.pi * k / steps
            stations.append((r * (1 - math.sin(phi)), depth - r * (1 - math.cos(phi))))
    else:
        stations = [(0.0, 0.0), (0.0, depth)]
    rings = []
    for inset, along in stations:
        rings.append([origin + u * (p.x - m.x * inset) + w * (p.y - m.y * inset) + out * along for p, m in zip(shape, normals)])
    return loft(rings, material, caps=True, cap_material=cap_material)


def extrude_outline(points, y0, y1, material, round=0.0, steps=2, count=None, smooth=False, cap_material=None):
    return plate(points, material, origin=(0, y0, 0), u=FORWARD, w=UP, depth=y1 - y0, round=round, steps=steps, count=count, smooth=smooth, cap_material=cap_material)


def shell(grid, thickness, material):
    rows = len(grid)
    cols = len(grid[0])
    bm = bmesh.new()
    outer = [[bm.verts.new(vec(grid[i][j])) for j in range(cols)] for i in range(rows)]
    inner = []
    for i in range(rows):
        row = []
        for j in range(cols):
            du = vec(grid[min(i + 1, rows - 1)][j]) - vec(grid[max(i - 1, 0)][j])
            dv = vec(grid[i][min(j + 1, cols - 1)]) - vec(grid[i][max(j - 1, 0)])
            normal = du.cross(dv)
            normal = normal.normalized() if normal.length > 1e-9 else UP.copy()
            row.append(bm.verts.new(vec(grid[i][j]) - normal * thickness))
        inner.append(row)
    index = slot(material)
    for i in range(rows - 1):
        for j in range(cols - 1):
            bm.faces.new((outer[i][j], outer[i + 1][j], outer[i + 1][j + 1], outer[i][j + 1])).material_index = index
            bm.faces.new((inner[i][j], inner[i][j + 1], inner[i + 1][j + 1], inner[i + 1][j])).material_index = index
    for i in range(rows - 1):
        for j in (0, cols - 1):
            bm.faces.new((outer[i][j], inner[i][j], inner[i + 1][j], outer[i + 1][j])).material_index = index
    for j in range(cols - 1):
        for i in (0, rows - 1):
            bm.faces.new((outer[i][j], outer[i][j + 1], inner[i][j + 1], inner[i][j])).material_index = index
    return closed(bm)


slab = shell


def merge(target, source, matrix=None, mirror=False, free=True):
    passes = [False, True] if mirror else [False]
    for flipped in passes:
        mapping = {}
        for vert in source.verts:
            co = vert.co.copy()
            if matrix is not None:
                co = matrix @ co
            if flipped:
                co.y = -co.y
            mapping[vert] = target.verts.new(co)
        for face in source.faces:
            loop = [mapping[x] for x in face.verts]
            if flipped:
                loop.reverse()
            try:
                made = target.faces.new(loop)
            except ValueError:
                continue
            made.material_index = face.material_index
            made.smooth = face.smooth
        for edge in source.edges:
            if not edge.smooth:
                made = target.edges.get((mapping[edge.verts[0]], mapping[edge.verts[1]]))
                if made:
                    made.smooth = False
    if free:
        source.free()
    return target


def combine(*parts):
    bm = bmesh.new()
    for part in parts:
        if part is not None:
            merge(bm, part)
    return bm


def transformed(bm, matrix):
    bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts[:])
    return bm


def mirrored(bm):
    out = bmesh.new()
    mapping = {}
    for vert in bm.verts:
        mapping[vert] = out.verts.new((vert.co.x, -vert.co.y, vert.co.z))
    for face in bm.faces:
        try:
            made = out.faces.new([mapping[x] for x in reversed(face.verts)])
        except ValueError:
            continue
        made.material_index = face.material_index
        made.smooth = face.smooth
    return out


def two_bone(root, target, upper, lower, pole):
    root = vec(root)
    target = vec(target)
    reach = target - root
    distance = min(max(reach.length, abs(upper - lower) * 1.001 + 1e-4), (upper + lower) * 0.999)
    direction = reach.normalized()
    along = (upper * upper - lower * lower + distance * distance) / (2 * distance)
    rise = math.sqrt(max(0.0, upper * upper - along * along))
    bend = vec(pole) - direction * vec(pole).dot(direction)
    if bend.length < 1e-6:
        bend = UP.copy()
    bend.normalize()
    joint = root + direction * along + bend * rise
    end = root + direction * distance
    return joint, end


def tyre(rim_radius, width, height, segments=48, tread="tyre", wall="tyre_wall", whitewall=None, rim_width=None, crown=0.55, knobs=None):
    half = width / 2
    seat = (rim_width or width * 0.68) / 2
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
        name = tread if mid > rim_radius + low + crown * height * 0.42 else wall
        if whitewall and rim_radius + 0.15 * height < mid < rim_radius + 0.5 * height:
            name = whitewall
        if i == len(profile) - 1:
            name = wall
        materials.append(name)
    bm = lathe(profile, materials, segments=segments, loop=True)
    if knobs:
        count = knobs.get("count", 48)
        size = knobs.get("size", (0.012, 0.024, 0.02))
        angles = knobs.get("rows", (0.5, 0.27, 0.73))
        for k in range(count):
            theta = 2 * math.pi * k / count
            rotation = Matrix.Rotation(-theta, 3, "Y")
            for j, a in enumerate(angles):
                if (k + j) % 2 and j:
                    continue
                phi = math.pi * a
                r = rim_radius + low + crown * height * math.sin(phi)
                y = -half * math.cos(phi)
                centre = rotation @ Vector((r, y, 0))
                merge(bm, box(centre, size, tread, rotation=rotation))
    return bm


def wheel_rim(rim_radius, width, material="chrome", segments=48, depth=0.02, lip="rim_dark"):
    w = width / 2
    profile = [
        (rim_radius + 0.002, -w - 0.003),
        (rim_radius + 0.006, -w + 0.001),
        (rim_radius - 0.002, -w + 0.006),
        (rim_radius - 0.002, -w * 0.45),
        (rim_radius - 0.012, -w * 0.3),
        (rim_radius - 0.012, w * 0.3),
        (rim_radius - 0.002, w * 0.45),
        (rim_radius - 0.002, w - 0.006),
        (rim_radius + 0.006, w - 0.001),
        (rim_radius + 0.002, w + 0.003),
        (rim_radius - 0.008, w + 0.002),
        (rim_radius - depth * 0.8, w * 0.75),
        (rim_radius - depth, w * 0.2),
        (rim_radius - depth, -w * 0.2),
        (rim_radius - depth * 0.8, -w * 0.75),
        (rim_radius - 0.008, -w - 0.002),
    ]
    materials = [material] * len(profile)
    for i in range(2, 9):
        materials[i] = lip
    return lathe(profile, materials, segments=segments, loop=True)


def laced(rim_radius, spokes=36, cross=3, flange=0.05, spread=0.045, rim_inset=0.018, radius=0.0022, material="chrome", centre=0.0, segments=5):
    flanges = flange if isinstance(flange, (list, tuple)) else (flange, flange)
    spreads = spread if isinstance(spread, (list, tuple)) else (spread, spread)
    bm = bmesh.new()
    step = 2 * math.pi / spokes
    for i in range(spokes):
        side = i % 2
        j = i // 2
        lead = 1 if j % 2 else -1
        rim_angle = step * i
        hub_angle = rim_angle + lead * cross * 2 * step
        sign = 1 if side else -1
        flange_r = flanges[side]
        inner = -0.003 if j % 2 else 0.003
        hub = Vector((math.cos(hub_angle) * flange_r, centre + sign * (spreads[side] + inner), math.sin(hub_angle) * flange_r))
        rr = rim_radius - rim_inset
        outer = Vector((math.cos(rim_angle) * rr, sign * 0.004, math.sin(rim_angle) * rr))
        merge(bm, rod(hub, outer, radius, material, segments=segments, caps=False))
        merge(bm, rod(outer + (hub - outer).normalized() * 0.014, outer - (hub - outer).normalized() * 0.002, radius * 1.7, material, segments=segments, caps=False))
    return bm


def spool_hub(half_width, flange_radius, body_radius, material="alloy", segments=32, axle=0.012):
    hw = half_width
    f = flange_radius if not isinstance(flange_radius, (list, tuple)) else max(flange_radius)
    profile = [
        (0, -hw - 0.02),
        (axle * 1.6, -hw - 0.02),
        (axle * 1.6, -hw - 0.008),
        (f + 0.006, -hw - 0.004),
        (f + 0.006, -hw + 0.004),
        (body_radius, -hw + 0.012),
        (body_radius * 0.92, 0),
        (body_radius, hw - 0.012),
        (f + 0.006, hw - 0.004),
        (f + 0.006, hw + 0.004),
        (axle * 1.6, hw + 0.008),
        (axle * 1.6, hw + 0.02),
        (0, hw + 0.02),
    ]
    return lathe(profile, material, segments=segments, loop=False)


def drum_hub(radius, half_width, side=1, material="alloy", plate="alloy", fins=0, segments=32, small_flange=None, axle=0.012):
    s = 1 if side > 0 else -1
    hw = half_width
    small = small_flange or radius * 0.6
    profile = [
        (0, -hw - 0.02),
        (axle * 1.6, -hw - 0.02),
        (small + 0.006, -hw - 0.004),
        (small + 0.006, -hw + 0.004),
        (small * 0.8, -hw + 0.014),
        (small * 0.8, hw * 0.1),
        (radius * 0.98, hw * 0.25),
        (radius, hw * 0.5),
        (radius, hw),
        (radius * 0.9, hw + 0.006),
        (0, hw + 0.006),
    ]
    bm = lathe(profile, material, segments=segments, loop=False)
    if fins:
        for k in range(fins):
            y = hw * 0.35 + (hw * 0.6) * k / max(1, fins - 1)
            merge(bm, lathe([(radius - 0.002, y - 0.002), (radius + 0.007, y - 0.0015), (radius + 0.007, y + 0.0015), (radius - 0.002, y + 0.002)], material, segments=segments))
    cap = [(0, hw + 0.004), (radius + 0.003, hw + 0.004), (radius + 0.004, hw + 0.012), (radius * 0.9, hw + 0.024), (radius * 0.45, hw + 0.03), (axle * 1.8, hw + 0.034), (0, hw + 0.034)]
    merge(bm, revolve(cap, plate, segments=segments, per=2))
    if s < 0:
        bm = mirrored(bm)
    return bm


def rotor(radius, inner, thickness=0.005, offset=0.07, wave=0, holes=0, material="steel", carrier="rim_dark", hub_radius=0.04, bolts=6, segments=48):
    y = offset
    bm = bmesh.new()
    depth = 0.009 if wave else 0.0
    rings = []
    for along, r_fn in ((y - thickness / 2, "o"), (y + thickness / 2, "o"), (y + thickness / 2, "i"), (y - thickness / 2, "i")):
        pts = []
        for s in range(segments):
            t = 2 * math.pi * s / segments
            r = radius - (depth * (0.5 + 0.5 * math.cos(wave * t)) if wave else 0.0) if r_fn == "o" else inner
            pts.append(Vector((math.cos(t) * r, along, math.sin(t) * r)))
        rings.append(pts)
    merge(bm, loft(rings, material, caps=False, loop=True))
    if holes:
        rows = max(1, holes // 12)
        per_row = holes // rows
        for row in range(rows):
            rr = inner + (radius - inner) * (row + 1) / (rows + 1)
            for k in range(per_row):
                t = 2 * math.pi * (k + 0.5 * row) / per_row
                for face in (-1, 1):
                    merge(bm, dot(Vector((math.cos(t) * rr, y + face * (thickness / 2 + 0.0004), math.sin(t) * rr)), LEFT * face, 0.0035, "grille"))
    if carrier:
        spokes = bolts
        outline_points = []
        for k in range(spokes * 2):
            t = math.pi * k / spokes
            r = inner + 0.006 if k % 2 == 0 else hub_radius + (inner - hub_radius) * 0.35
            outline_points.append((math.cos(t) * r, math.sin(t) * r))
        merge(bm, plate(outline_points, carrier, origin=(0, y - 0.004, 0), u=FORWARD, w=UP, depth=0.008, count=spokes * 8, smooth=True))
        for k in range(bolts):
            t = 2 * math.pi * k / bolts
            merge(bm, disc(Vector((math.cos(t) * (inner + 0.001), y, math.sin(t) * (inner + 0.001))), LEFT, 0.006, thickness + 0.004, "chrome", segments=8))
    return bm


def sprocket(teeth, radius, thickness=0.006, offset=0.09, material="steel", segments=None):
    points = []
    pitch = 2 * math.pi / teeth
    root = radius - 0.009
    for k in range(teeth):
        t = pitch * k
        points += [
            (math.cos(t - pitch * 0.3) * root, math.sin(t - pitch * 0.3) * root),
            (math.cos(t - pitch * 0.12) * radius, math.sin(t - pitch * 0.12) * radius),
            (math.cos(t + pitch * 0.12) * radius, math.sin(t + pitch * 0.12) * radius),
            (math.cos(t + pitch * 0.3) * root, math.sin(t + pitch * 0.3) * root),
        ]
    return plate(points, material, origin=(0, offset - thickness / 2, 0), u=FORWARD, w=UP, depth=thickness)


def cast_spokes(rim_radius, hub_radius, count=5, shape="straight", root=0.03, tip=0.018, thickness=0.014, curve=0.0, split=0.0, fork=0.45, dish=0.0, material="rim_dark", rim_inset=0.018, phase=0.0, profile_count=10):
    bm = bmesh.new()
    reach = rim_radius - rim_inset + 0.004

    def arm(a0, a1, r0, r1, w0, w1, bend):
        points = []
        steps = 5
        for k in range(steps + 1):
            t = k / steps
            angle = a0 + (a1 - a0) * t + bend * t * (1 - t) * 2
            r = r0 + (r1 - r0) * t
            points.append(Vector((math.cos(angle) * r, dish * t, math.sin(angle) * r)))
        widths = [w0 + (w1 - w0) * k / 5 for k in range(6)]
        profiles = [rounded_rect(w, thickness, min(w, thickness) * 0.45, profile_count) for w in widths]
        merge(bm, loft_path(points, profiles, material, per=2, up=LEFT))

    for n in range(count):
        base = phase + 2 * math.pi * n / count
        if shape in ("split", "y") and split:
            mid = hub_radius + (reach - hub_radius) * fork
            arm(base, base, hub_radius * 0.8, mid + 0.01, root, tip * 1.2, curve * fork)
            for sign in (-1, 1):
                arm(base + curve * fork * 0.0, base + sign * split + curve, mid - 0.01, reach, tip * 1.2, tip, 0.0)
        elif shape == "twin" and split:
            for sign in (-1, 1):
                arm(base + sign * split * 0.3, base + sign * split + curve, hub_radius * 0.8, reach, root * 0.7, tip, curve * 0.5)
        else:
            arm(base, base + curve, hub_radius * 0.8, reach, root, tip, curve * 0.5)
    return bm


def wheel(rim=19, width=0.09, aspect=0.9, kind="laced", rim_width=None, rim_metal=None, rim_lip=None, crown=0.55, knobs=None, whitewall=False, tread="tyre", wall="tyre_wall", spokes=None, cross=3, flange=0.05, spread=0.045, spoke_metal="chrome", hub_metal="alloy", hub_radius=None, hub_width=0.06, drum=None, rotors=(), sprocket_spec=None, shape="straight", root=0.03, tip=0.018, thickness=0.014, split=0.0, curve=0.0, fork=0.45, dish=0.0, holes=0, segments=48, extra=None):
    rim_r = rim * INCH / 2
    height = width * aspect
    radius = rim_r + height
    rim_w = rim_width or width * 0.68
    metal = rim_metal or ("chrome" if kind == "laced" else "rim_dark")
    bm = bmesh.new()
    merge(bm, tyre(rim_r, width, height, segments=segments, tread=tread, wall=wall, whitewall="whitewall" if whitewall is True else whitewall, rim_width=rim_w, crown=crown, knobs=knobs))
    merge(bm, wheel_rim(rim_r, rim_w, metal, segments=segments, depth=0.02 if kind == "laced" else 0.026, lip=rim_lip or metal))
    hw = hub_width
    if kind == "laced":
        if drum:
            d = dict(drum)
            merge(bm, drum_hub(d.get("radius", 0.075), hw, d.get("side", 1), hub_metal, d.get("plate", hub_metal), d.get("fins", 0), small_flange=d.get("small", None)))
            big = d.get("radius", 0.075) + 0.004
            small = (d.get("small") or d.get("radius", 0.075) * 0.6) + 0.004
            flanges = (small, big) if d.get("side", 1) > 0 else (big, small)
        else:
            merge(bm, spool_hub(hw, flange, hub_radius or flange * 0.7, hub_metal))
            flanges = flange
        merge(bm, laced(rim_r, spokes or 36, cross, flanges, (hw, hw), rim_inset=0.019, material=spoke_metal))
    elif kind == "cast":
        hr = hub_radius or 0.055
        merge(bm, cast_spokes(rim_r, hr, spokes or 5, shape, root, tip, thickness, curve, split, fork, dish, metal, rim_inset=0.026))
        merge(bm, revolve([(0, -hw - 0.012), (0.02, -hw - 0.012), (hr, -hw), (hr, hw), (0.02, hw + 0.012), (0, hw + 0.012)], metal, segments=32))
    elif kind == "disc":
        face = [(0.03, -hw - 0.01), (rim_r - 0.024, -rim_w * 0.42), (rim_r - 0.024, rim_w * 0.42), (0.03, hw + 0.01)]
        merge(bm, lathe(face, metal, segments=segments, loop=True))
        merge(bm, revolve([(0, -hw - 0.016), (0.04, -hw - 0.016), (0.045, -hw), (0.045, hw), (0.04, hw + 0.016), (0, hw + 0.016)], "chrome", segments=24))
        for k in range(holes):
            t = 2 * math.pi * k / holes
            for side in (-1, 1):
                merge(bm, disc(Vector((math.cos(t) * rim_r * 0.6, side * rim_w * 0.4, math.sin(t) * rim_r * 0.6)), LEFT, rim_r * 0.12, 0.004, "rim_dark", segments=16))
    for spec in rotors:
        spec = dict(spec)
        side = spec.pop("side", 1)
        spec.setdefault("offset", hw + 0.01)
        spec["offset"] = abs(spec["offset"]) * (1 if side > 0 else -1)
        spec.setdefault("inner", spec.get("radius", 0.14) * 0.62)
        merge(bm, rotor(**spec))
    if sprocket_spec:
        spec = dict(sprocket_spec)
        side = spec.pop("side", 1)
        spec.setdefault("offset", hw + 0.02)
        spec["offset"] = abs(spec["offset"]) * (1 if side > 0 else -1)
        merge(bm, sprocket(**spec))
    if extra:
        for part in extra:
            merge(bm, part)
    return bm, radius


def caliper(axle, rotor_radius, offset, angle=200.0, span=0.09, height=0.05, width=0.055, material="caliper", segments=10):
    axle = vec(axle)
    rc = rotor_radius - height * 0.28
    half = span / (2 * rc)
    a = math.radians(angle)
    points = [axle + Vector((math.cos(a + t) * rc, offset, math.sin(a + t) * rc)) for t in (-half + 2 * half * k / 4 for k in range(5))]
    profile = rounded_rect(height, width, min(height, width) * 0.35, 16)
    bm = loft_path(points, profile, material, per=2, up=LEFT)
    outward = Vector((math.cos(a), 0, math.sin(a)))
    for t in (-half * 0.6, half * 0.6):
        spot = axle + Vector((math.cos(a + t) * (rc + height * 0.5), offset, math.sin(a + t) * (rc + height * 0.5)))
        merge(bm, rod(spot - outward * 0.004, spot + outward * 0.012, 0.006, "chrome", segments=6))
    return bm


def finned(base, axis, height, core, fin, fins, material, edge=None, shape="round", corner=0.35, pitch_ratio=0.35, taper=1.0, count=24, front=(1, 0, 0)):
    base = vec(base)
    axis = vec(axis).normalized()
    fwd = vec(front) - axis * vec(front).dot(axis)
    fwd.normalize()
    lat = axis.cross(fwd).normalized()
    edge = edge or material

    def profile(size, scale):
        hx = size[0] * scale
        hy = size[1] * scale
        if shape == "round":
            return ellipse(hx, hy, count=count)
        return rounded_rect(2 * hx, 2 * hy, corner * 2 * min(hx, hy), count)

    pitch = height / fins
    thick = pitch * pitch_ratio
    rings = [ring(base, fwd, lat, profile(core, 1.0))]
    materials = []
    for k in range(fins):
        scale = 1 + (taper - 1) * (k + 0.5) / fins
        z0 = k * pitch + (pitch - thick) / 2
        z1 = z0 + thick
        rings.append(ring(base + axis * z0, fwd, lat, profile(core, scale)))
        rings.append(ring(base + axis * z0, fwd, lat, profile(fin, scale)))
        rings.append(ring(base + axis * z1, fwd, lat, profile(fin, scale)))
        rings.append(ring(base + axis * z1, fwd, lat, profile(core, scale)))
        materials += [material, material, edge, material]
    rings.append(ring(base + axis * height, fwd, lat, profile(core, taper)))
    materials.append(material)
    return loft(rings, materials, caps=True)


def cover(centre, radius, depth, material, axis=(0, 1, 0), dome=0.4, segments=32):
    profile = [(0, 0), (radius, 0), (radius, depth * (1 - dome)), (radius * 0.9, depth * (1 - dome * 0.3)), (radius * 0.6, depth * 0.97), (0, depth)]
    return revolve(profile, material, origin=centre, axis=axis, segments=segments, per=3)


crankcase = extrude_outline


def fork_leg(top, axle, stanchion=0.0185, slider=0.027, slider_len=0.36, usd=False, upper="chrome", lower="alloy", seal="rubber", cap="engine_black", segments=16, lug=0.03):
    top = vec(top)
    axle = vec(axle)
    d = (top - axle).normalized()
    bm = bmesh.new()
    if usd:
        joint = axle + d * slider_len
        merge(bm, revolve([(0, 0), (slider * 0.85, 0), (slider, 0.012), (slider, (top - joint).length), (slider * 0.7, (top - joint).length + 0.01), (0, (top - joint).length + 0.012)], upper, origin=joint, axis=d, segments=segments))
        merge(bm, rod(axle + d * 0.03, joint + d * 0.01, stanchion, lower, segments=segments, caps=False))
        merge(bm, revolve([(0, -lug), (lug * 0.9, -lug), (lug, 0), (lug * 0.8, lug * 1.6), (stanchion * 1.15, lug * 2.4), (0, lug * 2.4)], cap, origin=axle, axis=d, segments=segments))
    else:
        joint = axle + d * slider_len
        merge(bm, rod(joint - d * 0.02, top, stanchion, upper, segments=segments, caps=True))
        length = (joint - axle).length + lug
        merge(bm, revolve([(0, 0), (lug * 0.8, 0), (lug, lug * 0.6), (slider, lug * 1.6), (slider * 0.96, length - 0.01), (slider * 0.9, length), (0, length)], lower, origin=axle - d * lug, axis=d, segments=segments))
        merge(bm, revolve([(stanchion, 0), (slider * 0.95, 0), (stanchion * 1.15, 0.014), (stanchion, 0.016)], seal, origin=joint, axis=d, segments=segments))
    merge(bm, rod(top - d * 0.005, top + d * 0.012, stanchion * 0.95 if not usd else slider * 0.8, cap, segments=segments))
    return bm


def triple_clamp(centre, axis, spacing, material, thickness=0.03, radius=0.034, forward=(1, 0, 0), stem=0.0):
    axis = vec(axis).normalized()
    fwd = vec(forward) - axis * vec(forward).dot(axis)
    fwd.normalize()
    lat = axis.cross(fwd).normalized()
    shape = [Vector((p.x, p.y + stem * 0.5)) for p in rounded_rect(2 * spacing + 2 * radius, 2 * radius + stem, radius, 32)]
    return plate(shape, material, origin=vec(centre) + axis * thickness / 2, u=lat, w=fwd, depth=thickness, round=0.006)


def coil(start, end, radius, wire, turns, material, per_turn=10, segments=5):
    start = vec(start)
    end = vec(end)
    axis = end - start
    _, a, b = path_frames([start, end])[0]
    points = []
    total = int(turns * per_turn)
    for k in range(total + 1):
        t = k / total
        angle = 2 * math.pi * turns * t
        points.append(start + axis * t + (a * math.cos(angle) + b * math.sin(angle)) * radius)
    return sweep(points, wire, material, segments=segments, per=1, caps=True)


def shock(lower, upper, body_r=0.02, spring_r=0.032, wire_r=0.0045, coils=8, spring=(0.16, 0.8), body="engine_black", spring_material="chrome", rod_material="chrome", eye="engine_black", shroud=None, reservoir=None, segments=14):
    lower = vec(lower)
    upper = vec(upper)
    d = upper - lower
    length = d.length
    axis = d.normalized()
    bm = bmesh.new()
    for end in (lower, upper):
        merge(bm, rod(end - LEFT * 0.016, end + LEFT * 0.016, 0.013, eye, segments=10))
        merge(bm, rod(end, end + (upper - lower).normalized() * (0.03 if end is lower else -0.03), 0.012, eye, segments=10))
    merge(bm, rod(lower + axis * 0.02, lower + axis * length * 0.55, body_r * 0.45, rod_material, segments=segments, caps=False))
    merge(bm, revolve([(0, 0), (body_r, 0.005), (body_r, length * 0.5), (body_r * 0.8, length * 0.5 + 0.01), (0, length * 0.5 + 0.01)], body, origin=upper - axis * length * 0.52, axis=axis, segments=segments))
    s0 = lower + axis * length * spring[0]
    s1 = lower + axis * length * spring[1]
    for seat in (s0, s1):
        merge(bm, disc(seat, axis, spring_r + wire_r * 1.6, 0.006, eye, segments=segments))
    if shroud:
        merge(bm, rod(s0 + axis * 0.01, s1 - axis * 0.01, spring_r + wire_r, shroud, segments=segments, caps=False))
    else:
        merge(bm, coil(s0 + axis * 0.004, s1 - axis * 0.004, spring_r, wire_r, coils, spring_material))
    if reservoir:
        side = reservoir.get("side", LEFT)
        base = upper - axis * 0.06 + vec(side) * (body_r + reservoir.get("radius", 0.018) + 0.004)
        merge(bm, rod(base, base - axis * reservoir.get("length", 0.1), reservoir.get("radius", 0.018), reservoir.get("material", body), segments=12))
    return bm


def chain_path(rear, rear_radius, front, front_radius):
    cr = Vector((rear[0], rear[2]))
    cf = Vector((front[0], front[2]))
    d = (cf - cr).length
    e = (cf - cr) / d
    n = Vector((-e.y, e.x))
    sg = (rear_radius - front_radius) / d
    cg = math.sqrt(max(0.0, 1 - sg * sg))
    top = n * cg + e * sg
    bottom = -n * cg + e * sg
    a_top = math.atan2(top.y, top.x)
    a_bottom = math.atan2(bottom.y, bottom.x)
    points = []
    start = a_top
    end = a_bottom
    while end <= start:
        end += 2 * math.pi
    steps = 24
    for k in range(steps + 1):
        a = start + (end - start) * k / steps
        points.append(cr + Vector((math.cos(a), math.sin(a))) * rear_radius)
    start = a_bottom
    end = a_top
    while end <= start:
        end += 2 * math.pi
    for k in range(steps + 1):
        a = start + (end - start) * k / steps
        points.append(cf + Vector((math.cos(a), math.sin(a))) * front_radius)
    return points


def chain(rear, rear_radius, front, front_radius, y, material="chain", pitch=0.01588, width=0.019, height=0.012, detail="links", band="engine_black"):
    loop2 = chain_path(rear, rear_radius, front, front_radius)
    total = sum((b - a).length for a, b in zip(loop2, loop2[1:] + loop2[:1]))
    count = max(8, int(round(total / pitch / 2)) * 2)
    samples = resample(loop2, count, loop=True, smooth=False)
    bm = bmesh.new()
    band_rings = []
    for i, p in enumerate(samples):
        q = samples[(i + 1) % count]
        t2 = (q - p).normalized()
        n2 = Vector((-t2.y, t2.x))
        centre = Vector((p.x, y, p.y))
        tangent = Vector((t2.x, 0, t2.y))
        normal = Vector((n2.x, 0, n2.y))
        band_rings.append(ring(centre, LEFT, normal, rounded_rect(width * (0.62 if detail == "links" else 1.0), height * (0.62 if detail == "links" else 1.0), 0.002, 8)))
        if detail == "links":
            mid = Vector(((p.x + q.x) / 2, y, (p.y + q.y) / 2))
            offset = width / 2 if i % 2 == 0 else width / 2 - 0.0035
            rotation = Matrix((tangent, LEFT, normal)).transposed()
            for side in (-1, 1):
                merge(bm, box(mid + LEFT * side * offset, (pitch * 1.2, 0.0018, height), material, rotation=rotation))
    merge(bm, loft(band_rings, band if detail == "links" else material, caps=False, loop=True))
    return bm


def cable(points, radius=0.004, material="rubber", per=6):
    return sweep(points, radius, material, segments=6, per=per, caps=True)


def headlamp(centre, axis, radius, depth=None, shell="chrome", bezel="chrome", lens="lens_head", segments=32):
    centre = vec(centre)
    axis = vec(axis).normalized()
    depth = depth or radius * 1.1
    body = revolve([(0.0, -depth), (radius * 0.5, -depth * 0.95), (radius * 0.85, -depth * 0.7), (radius, -depth * 0.3), (radius * 1.02, 0.0)], shell, origin=centre, axis=axis, segments=segments, per=3)
    merge(body, lathe([(radius * 0.9, 0.0), (radius * 1.06, 0.0), (radius * 1.06, 0.008), (radius * 0.98, 0.014), (radius * 0.9, 0.01)], bezel, origin=centre, axis=axis, segments=segments, loop=True))
    glass = revolve([(0.0, 0.016), (radius * 0.5, 0.014), (radius * 0.9, 0.008), (radius * 0.92, 0.0), (0.0, 0.0)], lens, origin=centre, axis=axis, segments=segments, per=2)
    return body, glass


def lamp_lens(centre, axis, radius, material="lens_head", depth=0.008, segments=24):
    return revolve([(0.0, depth), (radius * 0.6, depth * 0.85), (radius, 0.0), (0.0, 0.0)], material, origin=centre, axis=axis, segments=segments, per=2)


def indicator(base, tip, radius=0.016, material="lens_amber", stalk="trim_black"):
    base = vec(base)
    tip = vec(tip)
    axis = (tip - base).normalized()
    bm = rod(base, tip - axis * radius * 1.6, radius * 0.35, stalk, segments=8)
    merge(bm, revolve([(0, -radius * 1.8), (radius * 0.8, -radius * 1.5), (radius, -radius * 0.4), (radius * 0.9, 0.0), (0, radius * 0.4)], [stalk, stalk, material, material, material], origin=tip, axis=axis, segments=12, per=1))
    return bm


def mirror(base, head, radius=0.045, material="trim_black", stalk="chrome", glass="mirror", facing=(-1, 0, 0.15)):
    base = vec(base)
    head = vec(head)
    facing = vec(facing).normalized()
    bm = sweep([base, base.lerp(head, 0.5) + UP * 0.01, head], 0.005, stalk, segments=6, per=3)
    merge(bm, revolve([(0, -0.018), (radius * 0.7, -0.016), (radius, -0.004), (radius, 0.002), (0, 0.002)], material, origin=head, axis=-facing, segments=20, per=2))
    merge(bm, disc(head + facing * 0.003, facing, radius * 0.92, 0.002, glass, segments=20))
    return bm


def grip(inner, outer, radius=0.016, material="rubber", end="chrome"):
    inner = vec(inner)
    outer = vec(outer)
    length = (outer - inner).length
    bm = revolve([(radius * 0.9, 0), (radius * 1.08, 0.008), (radius, 0.02), (radius, length - 0.012), (radius * 1.05, length - 0.004), (radius * 0.8, length), (0, length)], material, origin=inner, axis=outer - inner, segments=12, per=1)
    if end:
        merge(bm, disc(outer + (outer - inner).normalized() * 0.006, outer - inner, radius * 0.95, 0.012, end, segments=12))
    return bm


def lever(pivot, tip, material="alloy", width=0.012):
    pivot = vec(pivot)
    tip = vec(tip)
    return sweep([pivot, pivot.lerp(tip, 0.5), tip], [width * 0.6, width * 0.45, width * 0.4], material, segments=6, per=3)


def muffler(start, end, radii, material, end_cap=None, segments=24, per=2):
    start = vec(start)
    end = vec(end)
    length = (end - start).length
    profile = [(0.0, 0.0)] + [(r, t * length) for t, r in radii] + [(0.0, length)]
    materials = [material] * (len(profile) - 1)
    if end_cap:
        materials[-1] = end_cap
        materials[-2] = end_cap
    return revolve(profile, materials, origin=start, axis=end - start, segments=segments, per=per)


class Steering:
    def __init__(self, front_axle, rake, offset):
        self.rake = math.radians(rake)
        self.direction = Vector((-math.sin(self.rake), 0, math.cos(self.rake)))
        self.normal = Vector((math.cos(self.rake), 0, math.sin(self.rake)))
        self.axle = vec(front_axle)
        self.offset = offset
        self.origin = self.axle - self.normal * offset

    def at_height(self, z):
        t = (z - self.origin.z) / self.direction.z
        return self.origin + self.direction * t

    def leg(self, z):
        return self.axle + self.direction * ((z - self.axle.z) / self.direction.z)

    def trail(self):
        ground = self.at_height(0.0)
        return ground.x - self.axle.x


class BikeModel(Model):
    def __init__(self, name):
        super().__init__(name)
        self.wheel_parts = {}

    def finish(self, angle=34):
        threshold = math.radians(angle)
        for name, (location, bm) in self.wheel_parts.items():
            for edge in bm.edges:
                if len(edge.link_faces) == 2 and edge.calc_face_angle(0) > threshold:
                    edge.smooth = False
            mesh = bpy.data.meshes.new(name)
            bm.to_mesh(mesh)
            bm.free()
            for material in SLOTS:
                mesh.materials.append(material_named(material))
            self.wheels.append((name, location, mesh))
        self.wheel_parts = {}
        return super().finish(angle)


class Rig:
    def __init__(self, wheelbase, front, rear, name="bike"):
        self.wheelbase = wheelbase
        front_bm, self.front_radius = wheel(**front) if isinstance(front, dict) else front
        rear_bm, self.rear_radius = wheel(**rear) if isinstance(rear, dict) else rear
        self.front_axle = v(wheelbase, 0, self.front_radius)
        self.rear_axle = v(0, 0, self.rear_radius)
        self.model = BikeModel(name)
        self.model.wheel_parts["Wheel_F"] = (self.front_axle.copy(), front_bm)
        self.model.wheel_parts["Wheel_R"] = (self.rear_axle.copy(), rear_bm)
        self.pose = None

    def add(self, part, group="Body", mirror=False):
        if group in self.model.wheel_parts:
            location, target = self.model.wheel_parts[group]
            merge(target, part, matrix=Matrix.Translation(-location), mirror=mirror)
            return
        self.model.absorb(part, group, both=mirror)

    def headlight(self, part, mirror=False):
        self.add(part, "Headlights", mirror)

    def taillight(self, part, mirror=False):
        self.add(part, "Taillights", mirror)

    def steering(self, rake, offset):
        return Steering(self.front_axle, rake, offset)

    def rider(self, seat, grips, pegs, outfit="classic", helmet=None, **options):
        from rider import dress

        parts, self.pose = dress(seat, grips, pegs, outfit, helmet, **options)
        for part in parts:
            self.add(part, "Rider")
        return self.pose

    def triangles(self):
        total = 0
        for bm in self.model.parts.values():
            total += sum(len(f.verts) - 2 for f in bm.faces)
        for _, bm in self.model.wheel_parts.values():
            total += sum(len(f.verts) - 2 for f in bm.faces)
        return total
