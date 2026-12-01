import math

import bpy
import numpy as np

import blend
import sculpt
from meshkit import UP, Mesh, inset, spherical, unit
from noise import lattice_hash
from paint import Canvas, colour
from plants import EDGE, TEXTURE_SIZE, plan, sprite_grid, vary

GOLDEN = 2.399963


def paint_heather(canvas, rect, rng, leaf, wood, bloom, swell=1.0, start=0.4):
    canvas.clip = rect
    u0, v0, u1, v1 = rect
    width, height = u1 - u0, v1 - v0
    base = np.array([u0 + width * 0.5, v0 + height * 0.02])
    stems = 9
    for index in range(stems):
        lean = (index / (stems - 1) - 0.5) * 1.5 + rng.uniform(-0.12, 0.12)
        rise = height * rng.uniform(0.62, 0.94) * (1 - 0.3 * abs(lean))
        tip = base + rise * np.array([math.sin(lean), math.cos(lean)])
        canvas.stroke(base, tip, width * 0.012, width * 0.006, wood)
        marks = 13
        for mark in range(marks):
            fraction = (mark + 0.6) / marks
            spot = base + (tip - base) * fraction
            flowering = bloom is not None and fraction > start
            tone = bloom if flowering else leaf
            for side in (-1, 1):
                angle = lean + side * rng.uniform(0.45, 1.1)
                reach = width * rng.uniform(0.032, 0.052) * (swell if flowering else 1.0)
                end = spot + reach * np.array([math.sin(angle), math.cos(angle)])
                canvas.leaf(spot, end, reach * 0.46, vary(rng, tone, 0.14), belly=0.5, point=0.7, veins=0, vein_strength=0)


def cushion(name, part, seed, sprites, cards, location, spread=0.34, reach=0.42, splay=48):
    rng = np.random.default_rng(seed)
    mesh = Mesh(name, location)
    for index in range(cards):
        ring = math.sqrt((index + 0.5) / cards)
        azimuth = index * GOLDEN + rng.uniform(-0.3, 0.3)
        outward = np.array([math.cos(azimuth), math.sin(azimuth), 0.0])
        elevation = math.radians(86 - splay * ring + rng.uniform(-8, 8))
        direction = unit(outward * math.cos(elevation) + UP * math.sin(elevation))
        length = reach * (1.0 - 0.28 * ring) * rng.uniform(0.85, 1.15)
        mesh.card(
            part,
            rng,
            outward * spread * ring,
            direction,
            length,
            length * 0.96,
            sprites[int(rng.integers(len(sprites)))],
            roll=rng.uniform(-1.4, 1.4),
            droop=rng.uniform(0.0, 0.3),
            rows=2,
        )
    return mesh


def heather():
    canvas = Canvas(TEXTURE_SIZE, 701)
    painter = np.random.default_rng(702)
    cells = sprite_grid(3, 3, 0.0)
    wood = colour(84, 62, 48)
    looks = [
        (colour(58, 80, 44), colour(138, 86, 134)),
        (colour(72, 84, 46), None),
        (colour(108, 70, 46), colour(146, 100, 70)),
    ]
    for row, (leaf, bloom) in enumerate(looks):
        for cell in cells[row * 3 : row * 3 + 3]:
            paint_heather(canvas, inset(cell, EDGE), painter, leaf, wood, bloom)
    sprites = [inset(cell, EDGE / 2) for cell in cells]
    meshes = [
        cushion("heather_bloom", "bloom", 53, sprites[0:3], 30, (0.0, 0.0, 0.0)),
        cushion("heather_green", "green", 59, sprites[3:6], 26, (1.6, 0.0, 0.0)),
        cushion("heather_rust", "rust", 61, sprites[6:9], 28, (0.0, 1.6, 0.0)),
    ]
    return plan(meshes, canvas, 1.8, {"bloom", "green", "rust"})


def paint_bracken(canvas, rect, rng, tone, stalk, bare=0.4):
    canvas.clip = rect
    u0, v0, u1, v1 = rect
    width, height = u1 - u0, v1 - v0
    sway = rng.uniform(-0.04, 0.04) * width

    def rachis(fraction):
        return np.array([u0 + width * 0.5 + sway * math.sin(fraction * 2.6), v0 + height * (0.01 + 0.97 * fraction)])

    pairs = 11
    for index in range(pairs):
        along = index / (pairs - 1)
        fraction = bare + (0.97 - bare) * along
        origin = rachis(fraction)
        length = width * 0.48 * (1 - along) ** 0.85 + width * 0.05
        girth = length * 0.2
        for side in (-1, 1):
            angle = side * (1.18 - 0.35 * along) * rng.uniform(0.93, 1.07)
            direction = np.array([math.sin(angle), math.cos(angle)])
            canvas.leaf(
                origin,
                origin + direction * length * rng.uniform(0.9, 1.05),
                girth,
                vary(rng, tone * (0.86 + 0.24 * along), 0.12),
                belly=0.36,
                point=0.85,
                veins=0,
                vein_strength=0,
                serration=0.6,
                teeth=max(4, int(length / girth * 2.2)),
            )
    marks = 16
    for mark in range(marks):
        girth = width * 0.016 * (1 - 0.7 * mark / marks)
        canvas.stroke(rachis(mark / marks), rachis((mark + 1) / marks), girth, girth, stalk)


def patch(name, part, seed, sprites, fronds, location):
    rng = np.random.default_rng(seed)
    mesh = Mesh(name, location)
    lean = rng.uniform(0, math.tau)
    for index in range(fronds):
        ring = math.sqrt((index + 0.5) / fronds)
        spot = index * GOLDEN + rng.uniform(-0.4, 0.4)
        base = np.array([math.cos(spot), math.sin(spot), 0.0]) * 0.42 * ring
        azimuth = lean + rng.normal() * 1.1
        facing = np.array([math.cos(azimuth), math.sin(azimuth), 0.0])
        elevation = math.radians(rng.uniform(52, 72))
        length = rng.uniform(0.62, 0.92) * (1.0 - 0.18 * ring)
        mesh.card(
            part,
            rng,
            base,
            unit(facing * math.cos(elevation) + UP * math.sin(elevation)),
            length,
            length * 0.66,
            sprites[int(rng.integers(len(sprites)))],
            roll=rng.uniform(-0.5, 0.5),
            droop=rng.uniform(2.2, 3.0),
            rows=5,
            fold=0.16,
            columns=2,
        )
    return mesh


def bracken():
    canvas = Canvas(TEXTURE_SIZE, 811)
    painter = np.random.default_rng(812)
    green = [(0.0, 0.0, 0.25, 1.0), (0.25, 0.0, 0.5, 1.0)]
    rust = [(0.5, 0.0, 0.75, 1.0), (0.75, 0.0, 1.0, 1.0)]
    paint_bracken(canvas, inset(green[0], EDGE), painter, colour(74, 118, 42), colour(96, 104, 52))
    paint_bracken(canvas, inset(green[1], EDGE), painter, colour(92, 132, 48), colour(104, 108, 56))
    paint_bracken(canvas, inset(rust[0], EDGE), painter, colour(150, 86, 42), colour(104, 70, 42))
    paint_bracken(canvas, inset(rust[1], EDGE), painter, colour(172, 108, 52), colour(112, 76, 44))
    meshes = [
        patch("bracken_green", "green", 67, [inset(cell, EDGE / 2) for cell in green], 16, (0.0, 0.0, 0.0)),
        patch("bracken_rust", "rust", 71, [inset(cell, EDGE / 2) for cell in rust], 15, (2.4, 0.0, 0.0)),
    ]
    return plan(meshes, canvas, 2.2, {"green", "rust"})


def paint_tuft(canvas, rect, rng, tones, heads):
    canvas.clip = rect
    u0, v0, u1, v1 = rect
    width, height = u1 - u0, v1 - v0
    for _ in range(46):
        lean = float(np.clip(rng.normal() * 0.42, -1.0, 1.0))
        rise = height * rng.uniform(0.5, 0.97) * (1 - 0.3 * abs(lean))
        start = np.array([u0 + width * (0.5 + rng.uniform(-0.06, 0.06)), v0 + height * 0.01])
        bend = lean + rng.uniform(-0.25, 0.25) + lean * 0.4
        middle = start + rise * 0.55 * np.array([math.sin(lean), math.cos(lean)])
        tip = middle + rise * 0.45 * np.array([math.sin(bend), math.cos(bend)])
        tone = vary(rng, tones[int(rng.integers(len(tones)))], 0.14)
        canvas.stroke(start, middle, width * 0.012, width * 0.008, tone)
        canvas.stroke(middle, tip, width * 0.008, width * 0.003, tone * 1.08)
        if heads is not None and rng.random() < 0.3:
            lift = np.array([0.0, width * 0.035])
            canvas.leaf(tip - lift, tip + lift, width * 0.03, heads, belly=0.5, point=0.6, veins=0, vein_strength=0)


def tuft(name, part, seed, sprites, cards, location):
    rng = np.random.default_rng(seed)
    mesh = Mesh(name, location)
    for index in range(cards):
        direction = spherical(index * GOLDEN + rng.uniform(-0.3, 0.3), math.radians(rng.uniform(52, 86)))
        length = rng.uniform(0.45, 0.62)
        mesh.card(
            part,
            rng,
            np.array([direction[0], direction[1], 0.0]) * 0.05,
            direction,
            length,
            length * 0.9,
            sprites[int(rng.integers(len(sprites)))],
            roll=rng.uniform(-0.5, 0.5),
            droop=rng.uniform(0.2, 0.6),
            rows=2,
        )
    return mesh


def tussock():
    canvas = Canvas(TEXTURE_SIZE, 901)
    painter = np.random.default_rng(902)
    cells = sprite_grid(3, 2, 0.0)
    green = [colour(108, 128, 60), colour(134, 146, 70), colour(92, 112, 54)]
    gold = [colour(170, 126, 74), colour(188, 146, 88), colour(150, 106, 62)]
    straw = [colour(196, 176, 118), colour(214, 196, 140), colour(172, 150, 98)]
    looks = [(green, None), (green, colour(238, 236, 226)), (gold, None), (gold, None), (straw, None), (straw, None)]
    for cell, (tones, heads) in zip(cells, looks):
        paint_tuft(canvas, inset(cell, EDGE), painter, tones, heads)
    sprites = [inset(cell, EDGE / 2) for cell in cells]
    meshes = [
        tuft("tussock_green", "green", 73, sprites[0:2], 12, (0.0, 0.0, 0.0)),
        tuft("tussock_gold", "gold", 79, sprites[2:4], 12, (1.6, 0.0, 0.0)),
        tuft("tussock_straw", "straw", 83, sprites[4:6], 11, (0.0, 1.6, 0.0)),
    ]
    return plan(meshes, canvas, 2.0, {"green", "gold", "straw"})


ERRATIC = {
    "seed": 83,
    "extent": (0.5, 0.44, 0.36),
    "lumps": 0.5,
    "cuts": 12,
    "bias": (1.0, 1.0, 0.9),
    "depth": (0.6, 0.86),
    "strata": 0.0,
    "top": None,
    "triangles": 320,
}

HAG = {
    "seed": 97,
    "extent": (0.5, 0.3, 0.17),
    "lumps": 0.62,
    "cuts": 5,
    "bias": (1.0, 1.0, 0.05),
    "depth": (0.7, 0.92),
    "strata": 0.05,
    "top": None,
    "triangles": 360,
}


def lichen_material():
    material, graph, geometry = sculpt.source_material("erratic-source")
    position = geometry.outputs["Position"]
    patches = graph.ramp(
        graph.noise(position, 2.8, 7.0, 0.62),
        [(0.28, (0.12, 0.12, 0.118)), (0.5, (0.215, 0.214, 0.208)), (0.74, (0.35, 0.345, 0.33))],
        colour=True,
    )
    grain = graph.ramp(graph.noise(position, 52.0, 3.0, 0.7), [(0.25, 0.72), (0.75, 1.22)])
    tone = graph.mix(1.0, patches, grain, "MULTIPLY")
    cavity = graph.ramp(geometry.outputs["Pointiness"], [(0.4, 0.5), (0.5, 1.0), (0.62, 1.4)])
    tone = graph.mix(1.0, tone, cavity, "MULTIPLY")
    separate = graph.node("ShaderNodeSeparateXYZ")
    graph.link(geometry.outputs["Normal"], separate.inputs[0])
    upward = graph.ramp(separate.outputs["Z"], [(0.1, 0.25), (0.7, 1.0)])
    pale = graph.ramp(graph.noise(position, 9.0, 5.0, 0.72), [(0.56, 0.0), (0.62, 1.0)])
    tone = graph.mix(graph.math("MULTIPLY", graph.math("MULTIPLY", upward, pale), 0.65), tone, (0.46, 0.47, 0.4))
    ochre = graph.ramp(graph.noise(position, 13.0, 4.0, 0.7), [(0.66, 0.0), (0.7, 1.0)])
    tone = graph.mix(graph.math("MULTIPLY", graph.math("MULTIPLY", upward, ochre), 0.6), tone, (0.5, 0.36, 0.08))
    moss = graph.ramp(graph.noise(position, 4.0, 4.0, 0.7), [(0.6, 0.0), (0.68, 1.0)])
    crown = graph.ramp(separate.outputs["Z"], [(0.6, 0.0), (0.9, 1.0)])
    tone = graph.mix(graph.math("MULTIPLY", graph.math("MULTIPLY", crown, moss), 0.75), tone, (0.07, 0.11, 0.03))
    graph.emit(tone)
    return material


def erratic(stem):
    directions, faces = sculpt.icosphere(7)
    points = sculpt.rock_surface(directions, ERRATIC)
    high = blend.mesh_object("source", points, faces)
    high.data.materials.append(lichen_material())
    low = sculpt.reduce(points, faces, "erratic", ERRATIC["triangles"])
    sculpt.finish(high, low, stem, 1.0, "rock")
    print("rise", "erratic", round(float(points[:, 2].max()), 3))
    return []


def peat_material(top, cap):
    material, graph, geometry = sculpt.source_material("peat-source")
    position = geometry.outputs["Position"]
    mapping = graph.node("ShaderNodeMapping")
    mapping.inputs[3].default_value = (4.0, 4.0, 46.0)
    graph.link(position, mapping.inputs[0])
    peat = graph.ramp(
        graph.noise(mapping.outputs[0], 1.0, 5.0, 0.6),
        [(0.3, (0.04, 0.03, 0.023)), (0.55, (0.085, 0.06, 0.043)), (0.8, (0.16, 0.115, 0.075))],
        colour=True,
    )
    cavity = graph.ramp(geometry.outputs["Pointiness"], [(0.4, 0.5), (0.5, 1.0), (0.62, 1.35)])
    peat = graph.mix(1.0, peat, cavity, "MULTIPLY")
    turf = graph.ramp(graph.noise(position, 16.0, 5.0, 0.7), list(zip((0.3, 0.5, 0.72), cap)), colour=True)
    normal = graph.node("ShaderNodeSeparateXYZ")
    graph.link(geometry.outputs["Normal"], normal.inputs[0])
    place = graph.node("ShaderNodeSeparateXYZ")
    graph.link(position, place.inputs[0])
    upward = graph.ramp(normal.outputs["Z"], [(0.45, 0.0), (0.75, 1.0)])
    raised = graph.ramp(place.outputs["Z"], [(top * 0.3, 0.0), (top * 0.6, 1.0)])
    graph.emit(graph.mix(graph.math("MULTIPLY", upward, raised), peat, turf))
    return material


HEATH = ((0.1, 0.12, 0.05), (0.17, 0.16, 0.07), (0.24, 0.17, 0.1))
SNOW = ((0.52, 0.55, 0.58), (0.68, 0.7, 0.72), (0.8, 0.81, 0.82))


def peat_hag(stem, name, cap):
    directions, faces = sculpt.icosphere(7)
    points = sculpt.rock_surface(directions, HAG)
    top = float(points[:, 2].max())
    lift = np.clip(points[:, 2] / top, 0, 1)
    points[:, :2] *= (0.92 + 0.14 * lift * lift)[:, None]
    high = blend.mesh_object("source", points, faces)
    high.data.materials.append(peat_material(top, cap))
    low = sculpt.reduce(points, faces, name, HAG["triangles"])
    sculpt.finish(high, low, stem, 1.0, "peat")
    span = max(np.ptp(points[:, 0]), np.ptp(points[:, 1]))
    print("rise", name, round(top / span, 3))
    return []


WALL = {"radius": 3.0, "thick": 0.66, "height": 1.1, "cope": 0.26, "gap": 0.48, "batter": 0.28}
STONE = np.array([0.2, 0.2, 0.195])
WARM = np.array([0.215, 0.2, 0.18])
COURSES = np.cumsum([0.0, 0.21, 0.15, 0.19, 0.13, 0.17, 0.12, 0.13])


def eased(distance, width):
    share = np.clip(distance / width, 0, 1)
    return share * share * (3 - 2 * share)


def chance(first, second, seed):
    return lattice_hash(first.astype(np.int64), second.astype(np.int64), np.zeros(len(first), dtype=np.int64), seed)


def wall_ring(angles, rows, cope_rows, detailed):
    radius, thick, height, cope = (WALL[key] for key in ("radius", "thick", "height", "cope"))
    arc = angles * radius
    rings = []
    tints = []

    def half(z):
        return thick / 2 * (1 - WALL["batter"] * z / height)

    def face(z, side):
        level = np.full(len(arc), z)
        offset = np.full(len(arc), half(z))
        tint = np.tile(STONE, (len(arc), 1))
        if detailed:
            step = min(int(np.searchsorted(COURSES, z, side="right")) - 1, len(COURSES) - 2)
            course = COURSES[step + 1] - COURSES[step]
            layer = np.full(len(arc), step)
            length = 0.24 + 0.34 * chance(layer, layer * 0 + side, 11)
            wobble = 0.16 * np.sin(arc * 2.3 + step * 1.9) + 0.09 * np.sin(arc * 5.9 + step * 4.3)
            along = (arc + wobble) / length + chance(layer, layer * 0 + side, 13) * 7
            cell = np.floor(along)
            across = along - cell
            up = np.clip((z - COURSES[step]) / course - layer * 0, 0, 1)
            edge = np.minimum(np.minimum(across, 1 - across) * length, np.minimum(up, 1 - up) * course)
            joint = 1 - eased(edge, 0.028)
            bulge = (chance(cell, layer, 17 + side) - 0.5) * 0.07 + 0.03 * np.sin(math.pi * across) * np.sin(math.pi * up)
            offset = offset + bulge - 0.05 * joint
            shade = 0.62 + 0.7 * chance(cell, layer, 19 + side)
            warm = (chance(cell, layer, 23 + side) > 0.8)[:, None]
            tint = np.where(warm, WARM, STONE) * shade[:, None] * (1 - 0.7 * joint)[:, None]
        reach = radius + (offset if side > 0 else -offset)
        rings.append(np.column_stack([reach * np.cos(angles), reach * np.sin(angles), level]))
        tints.append(tint)

    def crest(turn):
        lift = np.full(len(arc), cope * math.sin(turn))
        offset = np.full(len(arc), half(height) * math.cos(turn))
        tint = np.tile(STONE * 0.9, (len(arc), 1))
        if detailed:
            along = arc / 0.14
            cell = np.floor(along)
            across = along - cell
            joint = 1 - eased(np.minimum(across, 1 - across) * 0.14, 0.03)
            scale = (0.75 + 0.5 * chance(cell, cell * 0, 29)) * (1 - 0.3 * joint)
            lift = lift * scale
            offset = offset * (0.9 + 0.25 * chance(cell, cell * 0, 31))
            tint = STONE * (0.6 + 0.7 * chance(cell, cell * 0, 37))[:, None] * (1 - 0.7 * joint)[:, None]
        reach = radius + offset
        rings.append(np.column_stack([reach * np.cos(angles), reach * np.sin(angles), height + lift]))
        tints.append(tint)

    for row in range(rows + 1):
        face(height * row / rows, 1)
    for row in range(1, cope_rows):
        crest(math.pi * row / cope_rows)
    for row in range(rows + 1):
        face(height * (1 - row / rows), -1)
    return np.stack(rings, axis=1), np.stack(tints, axis=1)


def wall_angles(count):
    return np.linspace(WALL["gap"] / 2, math.tau - WALL["gap"] / 2, count)


def wall_source(scale):
    grid, tints = wall_ring(wall_angles(900), 44, 14, True)
    turns, loop = grid.shape[:2]
    points = grid.reshape(-1, 3)
    faces = []
    for turn in range(turns - 1):
        for step in range(loop):
            a = turn * loop + step
            b = turn * loop + (step + 1) % loop
            faces.append((a, b, b + loop, a + loop))
    faces.append(tuple(range(loop)))
    faces.append(tuple((turns - 1) * loop + step for step in range(loop)))
    high = blend.mesh_object("source", points * scale, faces)
    stone = high.data.attributes.new("stone", "FLOAT_COLOR", "POINT")
    stone.data.foreach_set("color", np.column_stack([tints.reshape(-1, 3), np.ones(len(points))]).astype(np.float32).ravel())
    return high


def wall_shell(scale):
    bands, segments = 3, 15
    angles = wall_angles(bands * segments + 1)
    grid, _ = wall_ring(angles, 1, 2, False)
    loop = grid.shape[1]
    lengths = np.array([WALL["height"], 0.45, 0.45, WALL["height"]])
    marks = np.concatenate([[0.0], np.cumsum(lengths) / lengths.sum()])
    points, coords, faces = [], [], []
    for band in range(bands):
        first = len(points)
        low, tall = band * 0.3 + 0.006, band * 0.3 + 0.294
        for segment in range(segments + 1):
            for step in range(loop):
                points.append(grid[band * segments + segment, step])
                coords.append((0.006 + 0.988 * segment / segments, low + (tall - low) * marks[step]))
        for segment in range(segments):
            for step in range(loop - 1):
                a = first + segment * loop + step
                faces.append((a, a + 1, a + loop + 1, a + loop))
    for end, turn in enumerate((0, bands * segments)):
        first = len(points)
        for step in range(loop):
            points.append(grid[turn, step])
            across = (grid[turn, step, 0] ** 2 + grid[turn, step, 1] ** 2) ** 0.5 - WALL["radius"]
            coords.append((0.06 + end * 0.14 + across * 0.12, 0.915 + grid[turn, step, 2] * 0.05))
        faces.append(tuple(range(first, first + loop)))
    return blend.mesh_object("fank", np.array(points) * scale, faces, coords)


def facing_out(item):
    sculpt.activate(item)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=1e-6)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    item.data.polygons.foreach_set("use_smooth", [True] * len(item.data.polygons))


def wall_material():
    material, graph, geometry = sculpt.source_material("wall-source")
    position = geometry.outputs["Position"]
    stone = graph.node("ShaderNodeAttribute", attribute_name="stone").outputs["Color"]
    grain = graph.ramp(graph.noise(position, 70.0, 3.0, 0.7), [(0.25, 0.74), (0.75, 1.22)])
    tone = graph.mix(1.0, stone, grain, "MULTIPLY")
    cavity = graph.ramp(geometry.outputs["Pointiness"], [(0.42, 0.5), (0.5, 1.0), (0.6, 1.3)])
    tone = graph.mix(1.0, tone, cavity, "MULTIPLY")
    pale = graph.ramp(graph.noise(position, 34.0, 5.0, 0.72), [(0.56, 0.0), (0.63, 1.0)])
    tone = graph.mix(graph.math("MULTIPLY", pale, 0.6), tone, (0.46, 0.47, 0.4))
    ochre = graph.ramp(graph.noise(position, 52.0, 4.0, 0.7), [(0.67, 0.0), (0.71, 1.0)])
    tone = graph.mix(graph.math("MULTIPLY", ochre, 0.55), tone, (0.5, 0.36, 0.08))
    separate = graph.node("ShaderNodeSeparateXYZ")
    graph.link(geometry.outputs["Normal"], separate.inputs[0])
    upward = graph.ramp(separate.outputs["Z"], [(0.2, 0.0), (0.8, 1.0)])
    moss = graph.ramp(graph.noise(position, 22.0, 4.0, 0.7), [(0.46, 0.0), (0.58, 1.0)])
    tone = graph.mix(graph.math("MULTIPLY", graph.math("MULTIPLY", upward, moss), 0.8), tone, (0.06, 0.1, 0.03))
    graph.emit(tone)
    return material


def fank(stem):
    span = 2 * (WALL["radius"] + WALL["thick"] / 2)
    high = wall_source(1 / span)
    facing_out(high)
    high.data.materials.append(wall_material())
    low = wall_shell(1 / span)
    facing_out(low)
    sculpt.finish(high, low, stem, 1.0, "stone")
    print("rise", "fank", round((WALL["height"] + WALL["cope"]) / span, 3))
    return []


BUILDERS = {
    "heather": heather,
    "bracken": bracken,
    "tussock": tussock,
}

SCULPTS = {
    "erratic": erratic,
    "peat-hag": lambda stem: peat_hag(stem, "peat-hag", HEATH),
    "peat-hag-snow": lambda stem: peat_hag(stem, "peat-hag-snow", SNOW),
    "fank": fank,
}
