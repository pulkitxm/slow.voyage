import math

import numpy as np

import blend
import sculpt
from meshkit import UP, Mesh, along, grow, inset, perpendicular, random_perpendicular, rotate, spherical, unit
from paint import Canvas, colour
from noise import fbm3
from plants import EDGE, TEXTURE_SIZE, paint_bark, paint_sprig, paint_twigs, plan, sprite_grid, vary

WOOD = (EDGE, 0.125 - EDGE)
GOLDEN = 2.399963


def brush_atlas(seed, wood_light, wood_dark, painters):
    canvas = Canvas(TEXTURE_SIZE, seed)
    paint_bark(canvas, (0.0, 0.0, 1.0, 0.125), wood_light, wood_dark)
    cells = sprite_grid(3, 2, 0.125)
    rng = np.random.default_rng(seed + 1)
    for cell, painter in zip(cells, painters):
        painter(canvas, inset(cell, EDGE), rng)
    return canvas, [inset(cell, EDGE / 2) for cell in cells]


def tussock(name, seed, sprites, shape, location=(0.0, 0.0, 0.0), crowns=None):
    rng = np.random.default_rng(seed)
    mesh = Mesh(name, location)
    stems = shape["stems"]
    for stem in range(stems):
        ring = (stem + 0.5) / stems
        azimuth = stem * GOLDEN + rng.uniform(-0.3, 0.3)
        lean = shape["lean"][0] + (shape["lean"][1] - shape["lean"][0]) * ring**0.8
        direction = spherical(azimuth, math.pi / 2 - lean)
        start = np.array([direction[0], direction[1], 0.0]) * shape["foot"]
        length = shape["reach"] * rng.uniform(0.8, 1.15) * (1 - 0.25 * ring)
        points = grow(rng, start, direction, length, 2, pull=UP, pull_strength=shape["lift"], wander=0.08)
        mesh.tube("plant", points, [shape["radius"], shape["radius"] * 0.7, shape["radius"] * 0.4], 3, WOOD)
        heading = unit(points[-1] - points[-2])
        for index in range(shape["cards"]):
            fraction = 0.35 + 0.65 * (index + rng.uniform(0.2, 0.8)) / shape["cards"]
            origin = along(points, fraction)
            turn = rotate(heading, random_perpendicular(rng, heading), rng.uniform(0.25, 0.9))
            turn = unit(turn + UP * shape["upright"])
            size = shape["sprig"] * rng.uniform(0.8, 1.2)
            top = crowns is not None and index >= shape["cards"] - shape.get("crowned", 1)
            pool = crowns if top else sprites
            mesh.card(
                "plant",
                rng,
                origin,
                turn,
                size,
                size * 0.8,
                pool[int(rng.integers(len(pool)))],
                roll=rng.uniform(-1.2, 1.2),
                droop=rng.uniform(0.05, 0.35),
                rows=2,
            )
    return mesh


def brush():
    silver = [colour(150, 162, 142), colour(166, 172, 150), colour(134, 150, 138)]
    olive = [colour(72, 82, 48), colour(88, 92, 54), colour(60, 70, 46)]

    def sage(index):
        def painter(canvas, cell, rng):
            paint_sprig(canvas, cell, rng, silver[index], colour(122, 110, 94), int(rng.integers(12, 16)), 0.085, 0.17, belly=0.66, point=0.55, veins=0, shoots=2)

        return painter

    def black(index):
        def painter(canvas, cell, rng):
            paint_twigs(canvas, cell, rng, colour(76, 68, 60), olive)

        return painter

    canvas, sprites = brush_atlas(601, colour(140, 128, 110), colour(82, 72, 62), [sage(0), sage(1), sage(2), black(0), black(1), black(2)])
    sage_shape = {"stems": 9, "lean": (0.15, 1.2), "foot": 0.04, "reach": 0.3, "lift": 0.5, "radius": 0.014, "cards": 6, "upright": 0.55, "sprig": 0.3}
    black_shape = {"stems": 8, "lean": (0.2, 1.35), "foot": 0.05, "reach": 0.26, "lift": 0.25, "radius": 0.012, "cards": 5, "upright": 0.25, "sprig": 0.3}
    meshes = [
        tussock("sage", 61, sprites[:3], sage_shape),
        tussock("blackbrush", 67, sprites[3:], black_shape, (1.4, 0.0, 0.0)),
    ]
    return plan(meshes, canvas, 1.5, {"plant"})


def paint_corymb(canvas, rect, rng, stem, petals):
    paint_sprig(canvas, rect, rng, stem, colour(120, 124, 84), int(rng.integers(13, 17)), 0.1, 0.085, belly=0.5, point=0.9, veins=0, shoots=2)
    canvas.clip = rect
    u0, v0, u1, v1 = rect
    width, height = u1 - u0, v1 - v0
    for _ in range(46):
        angle = rng.uniform(0, math.tau)
        spread = rng.uniform(0, 1) ** 0.6
        spot = np.array([u0 + width * (0.5 + 0.4 * spread * math.cos(angle)), v0 + height * (0.74 + 0.2 * spread * math.sin(angle))])
        size = width * rng.uniform(0.035, 0.06)
        lean = rng.uniform(-0.6, 0.6)
        tip = spot + size * 1.6 * np.array([math.sin(lean), math.cos(lean)])
        canvas.leaf(spot, tip, size * 0.55, vary(rng, petals[int(rng.integers(len(petals)))], 0.1), belly=0.6, point=0.5, veins=0, vein_strength=0)


def rabbitbrush():
    greens = [colour(126, 146, 96), colour(142, 156, 104), colour(112, 136, 96)]
    golds = [colour(240, 196, 44), colour(250, 214, 70), colour(226, 176, 36)]

    def green(index):
        def painter(canvas, cell, rng):
            paint_sprig(canvas, cell, rng, greens[index], colour(120, 124, 84), int(rng.integers(13, 17)), 0.1, 0.085, belly=0.5, point=0.9, veins=0, shoots=2)

        return painter

    def bloom(index):
        def painter(canvas, cell, rng):
            paint_corymb(canvas, cell, rng, greens[index], golds)

        return painter

    canvas, sprites = brush_atlas(701, colour(150, 150, 112), colour(96, 94, 70), [green(0), green(1), green(2), bloom(0), bloom(1), bloom(2)])
    shape = {"stems": 10, "lean": (0.08, 0.95), "foot": 0.03, "reach": 0.3, "lift": 0.9, "radius": 0.011, "cards": 5, "upright": 1.1, "sprig": 0.34, "crowned": 3}
    meshes = [
        tussock("rabbitbrush_green", 71, sprites[:3], shape),
        tussock("rabbitbrush_bloom", 71, sprites[:3], shape, (1.4, 0.0, 0.0), sprites[3:]),
    ]
    return plan(meshes, canvas, 1.6, {"plant"})


def yucca():
    canvas = Canvas(TEXTURE_SIZE, 801)
    painter = np.random.default_rng(802)
    paint_bark(canvas, (0.0, 0.0, 0.5, 0.2), colour(150, 160, 104), colour(112, 126, 80), cells=(2, 10))
    paint_bark(canvas, (0.5, 0.0, 1.0, 0.2), colour(170, 150, 112), colour(112, 94, 68), cells=(2, 10), cracks=0.2)
    base_tone = colour(196, 190, 150)
    body_tone = colour(96, 132, 92)
    tip_tone = colour(150, 138, 84)

    def blades(grid_u, grid_v, grain):
        rise = np.clip((grid_v - 0.2) / 0.4, 0, 1)[..., None]
        strip = (grid_u * 4) % 1.0
        edge = np.clip((np.abs(strip * 2 - 1) - 0.8) * 6, 0, 1)[..., None]
        low = np.clip(1 - rise * 5, 0, 1)
        high = np.clip((rise - 0.82) / 0.18, 0, 1)
        tint = body_tone * (1 - low) * (1 - high) + base_tone * low + tip_tone * high
        tint = tint * (0.86 + 0.16 * np.abs(strip * 2 - 1))[..., None] * (0.9 + 0.2 * grain)[..., None]
        return tint * (1 - edge) + colour(214, 206, 160) * edge

    canvas.clip = (0.0, 0.2, 1.0, 0.6)
    canvas.fill((0.0, 0.2, 1.0, 0.6), blades)
    blade_rects = [(index * 0.25 + EDGE, 0.2 + EDGE, (index + 1) * 0.25 - EDGE, 0.6 - EDGE) for index in range(4)]
    cells = [(0.0, 0.6, 0.5, 1.0), (0.5, 0.6, 1.0, 1.0)]
    for cell, tones, wood in (
        (cells[0], [colour(244, 238, 210), colour(232, 226, 190), colour(250, 246, 226)], colour(150, 160, 104)),
        (cells[1], [colour(128, 104, 70), colour(150, 124, 84), colour(104, 84, 58)], colour(140, 118, 84)),
    ):
        box = inset(cell, EDGE)
        canvas.clip = box
        middle = (box[0] + box[2]) / 2
        canvas.stroke((middle, box[1]), (middle, box[3] - 0.03), 0.007, 0.004, wood)
        for index in range(15):
            height = box[1] + (box[3] - box[1]) * (0.08 + 0.84 * (index + painter.uniform(0, 0.6)) / 15)
            side = 1 if index % 2 else -1
            spot = np.array([middle + side * painter.uniform(0.01, 0.035), height])
            reach = (box[2] - box[0]) * painter.uniform(0.2, 0.32) * (1 - 0.35 * (height - box[1]) / (box[3] - box[1]))
            tip = spot + reach * np.array([side * painter.uniform(0.55, 0.9), -painter.uniform(0.35, 0.75)])
            canvas.leaf(spot, tip, reach * 0.34, vary(painter, tones[int(painter.integers(3))], 0.06), belly=0.6, point=0.7, veins=3, vein_strength=0.05)
    bells = [inset(cell, EDGE / 2) for cell in cells]
    meshes = []
    for name, seed, dry, location in (("yucca_bloom", 81, False, (0.0, 0.0, 0.0)), ("yucca_dry", 83, True, (1.6, 0.0, 0.0))):
        rng = np.random.default_rng(seed)
        mesh = Mesh(name, location)
        count = 44
        for index in range(count):
            ring = (index + 0.5) / count
            azimuth = index * GOLDEN + rng.uniform(-0.2, 0.2)
            elevation = math.radians(84 - 80 * ring + rng.uniform(-5, 5))
            direction = spherical(azimuth, elevation)
            length = (0.34 + 0.2 * ring) * rng.uniform(0.85, 1.12)
            spine = grow(rng, direction * 0.03, direction, length, 2, pull=-UP, pull_strength=0.12)
            width = 0.023 * rng.uniform(0.85, 1.15)
            lateral = unit(np.cross(direction, UP)) if abs(direction[2]) < 0.97 else perpendicular(direction)
            mesh.strip("plant", spine, lateral, [width, width * 0.85, width * 0.08], blade_rects[int(rng.integers(4))])
        stalk = grow(rng, (0.0, 0.0, 0.05), unit(UP + rng.normal(size=3) * 0.04), 1.5 if dry else 1.4, 4, wander=0.02)
        band = (0.5 + EDGE, 1.0 - EDGE) if dry else (EDGE, 0.5 - EDGE)
        mesh.tube("plant", stalk, [0.02, 0.017, 0.014, 0.011, 0.007], 4, (EDGE, 0.2 - EDGE), wrap=band)
        rect = bells[1] if dry else bells[0]
        for index in range(3):
            turn = index * math.tau / 3 + rng.uniform(-0.2, 0.2)
            lateral = np.array([math.cos(turn), math.sin(turn), 0.0])
            spine = np.array([along(stalk, 0.4), along(stalk, 0.72), stalk[-1] + UP * 0.04])
            mesh.strip("plant", spine, lateral, [0.2, 0.19, 0.16], rect)
        meshes.append(mesh)
    return plan(meshes, canvas, 1.7, {"plant"})


def pricklypear():
    canvas = Canvas(TEXTURE_SIZE, 901)
    painter = np.random.default_rng(902)
    cells = [(0.0, 0.5, 0.5, 1.0), (0.5, 0.5, 1.0, 1.0), (0.0, 0.0, 0.5, 0.5), (0.5, 0.0, 1.0, 0.5)]
    tones = [colour(112, 142, 96), colour(126, 150, 100), colour(102, 134, 100), colour(134, 150, 96)]
    for index, (cell, tone) in enumerate(zip(cells, tones)):
        box = inset(cell, EDGE * 2)
        canvas.clip = box
        middle = (box[0] + box[2]) / 2
        span = box[3] - box[1]
        pad_top = box[1] + span * 0.86
        canvas.leaf((middle, box[1] + 0.002), (middle, pad_top), (box[2] - box[0]) * 0.4, tone, belly=0.56, point=0.42, veins=0, vein_strength=0, rib=tone * 1.02)
        for _ in range(26):
            u = middle + painter.uniform(-0.3, 0.3) * (box[2] - box[0])
            v = box[1] + span * painter.uniform(0.12, 0.8)
            canvas.stroke((u, v), (u + painter.uniform(-0.004, 0.004), v + 0.006), 0.0022, 0.0012, colour(226, 220, 190))
        if index in (1, 3):
            for bud in range(4):
                turn = -0.9 + 1.8 * (bud + painter.uniform(0.2, 0.8)) / 4
                root = np.array([middle + math.sin(turn) * (box[2] - box[0]) * 0.3, pad_top - span * (0.06 + 0.2 * abs(math.sin(turn)))])
                tip = root + span * 0.13 * np.array([math.sin(turn) * 0.6, 1.0])
                tint = colour(190, 52, 96) if index == 1 else colour(244, 208, 70)
                canvas.leaf(root, tip, span * 0.045, vary(painter, tint, 0.08), belly=0.55, point=0.5, veins=0, vein_strength=0)
    sprites = [inset(cell, EDGE) for cell in cells]
    rng = np.random.default_rng(91)
    mesh = Mesh("pricklypear")

    def pad(base, direction, size, depth):
        rect = sprites[int(rng.integers(len(sprites)))]
        facing = rng.uniform(0, math.pi)
        lateral = np.array([math.cos(facing), math.sin(facing), 0.0])
        lateral = unit(lateral - direction * np.dot(lateral, direction))
        spine = np.array([base, base + direction * size * 0.5, base + direction * size])
        half = size * 0.4
        mesh.strip("plant", spine, lateral, [half, half, half], rect)
        if depth < 2:
            for _ in range(int(rng.integers(1, 3)) if depth == 0 else int(rng.integers(0, 2))):
                turn = unit(rotate(direction, np.cross(direction, lateral), rng.uniform(-0.8, 0.8)) + lateral * rng.uniform(-0.4, 0.4) + UP * 0.5)
                pad(base + direction * size * rng.uniform(0.7, 0.9), turn, size * rng.uniform(0.7, 0.9), depth + 1)

    for index in range(6):
        azimuth = index * GOLDEN + rng.uniform(-0.3, 0.3)
        lean = rng.uniform(0.25, 1.0)
        direction = spherical(azimuth, math.pi / 2 - lean)
        base = np.array([math.cos(azimuth), math.sin(azimuth), 0.0]) * rng.uniform(0.04, 0.22)
        pad(base - direction * 0.02, direction, rng.uniform(0.2, 0.28), 0)
    return plan([mesh], canvas, 1.6, {"plant"})


STONES = {
    "sandstone-block": {
        "seed": 311,
        "extent": (0.5, 0.42, 0.5),
        "lumps": 0.3,
        "cuts": 10,
        "bias": (1.0, 1.0, 0.22),
        "depth": (0.66, 0.9),
        "strata": 0.05,
        "top": 0.78,
        "triangles": 420,
        "beds": 7.0,
    },
    "sandstone-slab": {
        "seed": 331,
        "extent": (0.5, 0.42, 0.34),
        "lumps": 0.3,
        "cuts": 8,
        "bias": (1.0, 1.0, 0.1),
        "depth": (0.68, 0.9),
        "strata": 0.045,
        "top": 0.56,
        "triangles": 300,
        "beds": 9.0,
    },
}


def sandstone_material(beds, standing=0.0):
    material, graph, geometry = sculpt.source_material("sandstone-source")
    position = geometry.outputs["Position"]
    warp = graph.node("ShaderNodeTexNoise")
    warp.inputs["Scale"].default_value = 2.6
    warp.inputs["Detail"].default_value = 2.0
    graph.link(position, warp.inputs["Vector"])
    bent = graph.node("ShaderNodeMix", data_type="RGBA")
    bent.inputs[0].default_value = 0.045
    graph.link(position, bent.inputs[6])
    graph.link(warp.outputs["Color"], bent.inputs[7])
    bedding = graph.node("ShaderNodeMapping")
    bedding.inputs[3].default_value = (0.3, 0.3, beds)
    graph.link(bent.outputs[2], bedding.inputs[0])
    layers = graph.ramp(
        graph.noise(bedding.outputs[0], 1.0, 3.0, 0.6),
        [
            (0.3, (0.21, 0.085, 0.042)),
            (0.42, (0.33, 0.145, 0.066)),
            (0.5, (0.27, 0.112, 0.052)),
            (0.58, (0.37, 0.175, 0.085)),
            (0.72, (0.45, 0.27, 0.15)),
        ],
        colour=True,
    )
    broad = graph.ramp(graph.noise(position, 2.4, 5.0, 0.6), [(0.3, 0.8), (0.7, 1.2)])
    tone = graph.mix(1.0, layers, broad, "MULTIPLY")
    grain = graph.ramp(graph.noise(position, 55.0, 3.0, 0.7), [(0.25, 0.82), (0.75, 1.16)])
    tone = graph.mix(1.0, tone, grain, "MULTIPLY")
    cavity = graph.ramp(geometry.outputs["Pointiness"], [(0.4, 0.55), (0.5, 1.0), (0.62, 1.3)])
    tone = graph.mix(1.0, tone, cavity, "MULTIPLY")
    stretch = graph.node("ShaderNodeMapping")
    stretch.inputs[3].default_value = (10.0, 10.0, 0.8)
    graph.link(position, stretch.inputs[0])
    streaks = graph.ramp(graph.noise(stretch.outputs[0], 1.0, 4.0, 0.6), [(0.52, 0.0), (0.68, 1.0)])
    separate = graph.node("ShaderNodeSeparateXYZ")
    graph.link(geometry.outputs["Normal"], separate.inputs[0])
    steep = graph.ramp(separate.outputs["Z"], [(0.15, 1.0), (0.6, 0.0)])
    varnish = graph.math("MULTIPLY", graph.math("MULTIPLY", streaks, steep), 0.6)
    tone = graph.mix(varnish, tone, (0.07, 0.04, 0.035))
    dusted = graph.math("MULTIPLY", graph.ramp(separate.outputs["Z"], [(0.6, 0.0), (0.92, 1.0)]), 0.4)
    tone = graph.mix(dusted, tone, (0.44, 0.27, 0.15))
    if standing:
        tone = graph.mix(1.0, tone, (0.98, 0.86, 0.8), "MULTIPLY")
        rise = graph.node("ShaderNodeSeparateXYZ")
        graph.link(position, rise.inputs[0])
        foot = graph.ramp(rise.outputs["Z"], [(0.0, 1.0), (0.3 * standing, 0.38), (0.55 * standing, 0.0)])
        tone = graph.mix(1.0, tone, graph.math("ADD", graph.math("MULTIPLY", foot, 0.9), 1.0), "MULTIPLY")
    graph.emit(tone)
    return material


def carve(name, stem, points, faces, triangles, beds, standing=0.0):
    return carve_with(name, stem, points, faces, triangles, sandstone_material(beds, standing))


def build_stone(name, stem):
    spec = STONES[name]
    directions, faces = sculpt.icosphere(7)
    carve(name, stem, sculpt.rock_surface(directions, spec), faces, spec["triangles"], spec["beds"])
    return []


def lathe(radius, centre, columns, rows):
    theta = np.linspace(0, math.tau, columns, endpoint=False)
    points = []
    cores = []
    for row in range(rows):
        level = row / (rows - 1)
        middle = np.asarray(centre(level), dtype=np.float64)
        reach = radius(level, theta)
        points.append(middle + np.column_stack([np.cos(theta) * reach, np.sin(theta) * reach, np.zeros(columns)]))
        cores.append(np.tile(middle, (columns, 1)))
    tip = np.asarray(centre(1.0), dtype=np.float64) + np.array([0.0, 0.0, 0.004])
    points = np.vstack([*points, tip])
    cores = np.vstack([*cores, tip])
    faces = []
    for row in range(rows - 1):
        for column in range(columns):
            a = row * columns + column
            b = row * columns + (column + 1) % columns
            faces.append((a, b, b + columns, a + columns))
    last = (rows - 1) * columns
    faces += [(last + column, last + (column + 1) % columns, rows * columns) for column in range(columns)]
    return points, cores, faces


def roughen(points, cores, seed, lumps, beds, groove):
    swell = (fbm3(points * 3.1 + 7.0, 4, seed) - 0.5) * lumps + (fbm3(points * 14.0, 3, seed + 40) - 0.5) * lumps * 0.25
    layers = np.tanh(2.6 * np.sin(points[:, 2] * beds + fbm3(points * 2.2, 2, seed + 9) * 5.0)) * groove
    return cores + (points - cores) * (1 + swell + layers)[:, None]


GOBLINS = (
    {"seed": 401, "at": (0.0, 0.0), "tall": 1.0, "foot": 0.19, "waist": 0.075, "cap": 0.12, "cap_at": 0.9, "lean": (0.08, -0.04), "tilt": 0.22},
    {"seed": 419, "at": (0.2, 0.09), "tall": 0.64, "foot": 0.13, "waist": 0.058, "cap": 0.085, "cap_at": 0.88, "lean": (0.05, 0.05), "tilt": -0.3},
    {"seed": 433, "at": (-0.13, 0.13), "tall": 0.36, "foot": 0.12, "waist": 0.07, "cap": 0.0, "cap_at": 0.8, "lean": (-0.03, 0.02), "tilt": 0.0},
)


def goblin(spec):
    seed = spec["seed"]
    phase = seed * 0.37

    def radius(level, theta):
        foot = spec["foot"] * math.exp(-level / 0.16)
        waist = spec["waist"] * (1 + 0.28 * math.sin(level * 6.3 + phase) + 0.14 * math.sin(level * 13.0 + phase * 2.1))
        cap = spec["cap"] * math.exp(-((abs(level - spec["cap_at"]) / 0.075) ** 4))
        close = min(1.0, max(0.0, (1.0 - level) / 0.025)) ** 0.25
        ring = np.column_stack([np.cos(theta) * 1.4, np.sin(theta) * 1.4, np.full(len(theta), level * 3.0)])
        lobes = 1 + 0.9 * (fbm3(ring + phase, 3, seed) - 0.5)
        return np.maximum((foot + waist + cap) * close * lobes, 0.002)

    def centre(level):
        bend = level**1.6
        return (
            spec["at"][0] + spec["lean"][0] * bend + 0.02 * math.sin(level * 5.0 + phase),
            spec["at"][1] + spec["lean"][1] * bend,
            level * spec["tall"],
        )

    points, cores, faces = lathe(radius, centre, 120, 90)
    lifted = np.clip((cores[:, 2] / spec["tall"] - spec["cap_at"] + 0.12) / 0.12, 0.0, 1.0)
    points[:, 2] += spec["tilt"] * (points[:, 0] - cores[:, 0]) * lifted
    points = roughen(points, cores, seed, 0.34, 23.0, 0.022)
    return points, faces


def build_hoodoo(stem):
    points = np.zeros((0, 3))
    faces = []
    for spec in GOBLINS:
        part, part_faces = goblin(spec)
        offset = len(points)
        points = np.vstack([points, part])
        faces += [tuple(index + offset for index in face) for face in part_faces]
    points[:, 2] -= points[:, 2].min()
    return carve("hoodoo", stem, points, faces, 780, 7.0, float(points[:, 2].max()))


def build_arch(stem):
    rings, sides = 170, 72
    half, height, lift = 0.34, 0.9, 0.05
    course = np.linspace(0.0, 1.0, rings)
    angle = course * math.pi
    middle = np.column_stack([-half * np.sign(np.cos(angle)) * np.abs(np.cos(angle)) ** 0.8, np.zeros(rings), lift + height * np.sin(angle) ** 0.62])
    heading = np.array([unit(row) for row in np.gradient(middle, axis=0)])
    inward = np.column_stack([-heading[:, 2], np.zeros(rings), heading[:, 0]])
    thick = 0.08 + 0.06 * np.exp(-course / 0.13) + 0.036 * np.exp(-(1 - course) / 0.08) - 0.024 * np.exp(-(((course - 0.8) / 0.07) ** 2))
    deep = thick * 1.2 + 0.012
    around = np.linspace(0, math.tau, sides, endpoint=False)
    points = []
    cores = []
    for ring in range(rings):
        points.append(
            middle[ring]
            + inward[ring] * (np.cos(around) * thick[ring])[:, None]
            + np.array([0.0, 1.0, 0.0]) * (np.sin(around) * deep[ring])[:, None]
        )
        cores.append(np.tile(middle[ring], (sides, 1)))
    points = np.concatenate(points)
    cores = np.concatenate(cores)
    faces = []
    for ring in range(rings - 1):
        for side in range(sides):
            a = ring * sides + side
            b = ring * sides + (side + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    points = roughen(points, cores, 431, 0.55, 30.0, 0.045)

    def radius(level, theta):
        edge = 0.52 * (1 - level**3) ** 0.45
        lobes = 1 + 0.07 * np.sin(theta * 3 + 0.8) + 0.04 * np.sin(theta * 7 + level * 3)
        return np.maximum(edge * lobes, 0.004)

    def centre(level):
        return (0.0, 0.0, 0.105 * level)

    dome, dome_cores, dome_faces = lathe(radius, centre, 160, 40)
    dome = roughen(dome, dome_cores, 437, 0.2, 60.0, 0.015)
    offset = len(points)
    points = np.vstack([points, dome])
    faces += [tuple(index + offset for index in face) for face in dome_faces]
    points[:, 2] -= dome[:, 2].min()
    return carve("arch", stem, points, faces, 760, 8.0, float(points[:, 2].max()))


def hogan_material(wall, front):
    material, graph, geometry = sculpt.source_material("hogan-source")
    position = geometry.outputs["Position"]
    axes = graph.node("ShaderNodeSeparateXYZ")
    graph.link(position, axes.inputs[0])
    mud = graph.ramp(graph.noise(position, 7.0, 4.0, 0.6), [(0.3, (0.3, 0.13, 0.07)), (0.7, (0.42, 0.2, 0.11))], colour=True)
    courses = graph.node("ShaderNodeMapping")
    courses.inputs[3].default_value = (0.6, 0.6, 1.0)
    graph.link(position, courses.inputs[0])
    waver = graph.math("MULTIPLY", graph.noise(courses.outputs[0], 5.0, 2.0), 0.012)
    rings = graph.math("SINE", graph.math("MULTIPLY", graph.math("ADD", axes.outputs["Z"], waver), 180.0), 1.0)
    log = graph.ramp(graph.math("ADD", graph.math("MULTIPLY", rings, 0.5), 0.5), [(0.2, 0.6), (0.6, 1.0)])
    wood = graph.mix(1.0, graph.ramp(graph.noise(position, 30.0, 3.0, 0.6), [(0.3, (0.17, 0.135, 0.105)), (0.7, (0.26, 0.2, 0.15))], colour=True), log, "MULTIPLY")
    walled = graph.ramp(axes.outputs["Z"], [(wall - 0.015, 1.0), (wall + 0.01, 0.0)])
    tone = graph.mix(walled, mud, wood)
    face = graph.ramp(axes.outputs["X"], [(front - 0.012, 0.0), (front - 0.004, 1.0)])
    low = graph.ramp(axes.outputs["Z"], [(0.21, 1.0), (0.22, 0.0)])
    narrow = graph.ramp(graph.math("ABSOLUTE", axes.outputs["Y"], 0.0), [(0.045, 1.0), (0.052, 0.0)])
    door = graph.math("MULTIPLY", graph.math("MULTIPLY", face, low), narrow)
    tone = graph.mix(door, tone, (0.09, 0.06, 0.045))
    cavity = graph.ramp(geometry.outputs["Pointiness"], [(0.4, 0.6), (0.5, 1.0), (0.62, 1.2)])
    tone = graph.mix(1.0, tone, cavity, "MULTIPLY")
    graph.emit(tone)
    return material


def build_hogan(stem):
    wall, roof, half = 0.3, 0.52, 0.5
    corner = math.cos(math.pi / 8)

    def radius(level, theta):
        octagon = half * corner / np.cos((theta + math.pi / 8) % (math.pi / 4) - math.pi / 8)
        if level <= 0.5:
            return octagon * (1 + 0.04 * math.exp(-(((level - 0.5) / 0.04) ** 2)))
        rise = (level - 0.5) / 0.5
        return np.maximum(octagon * (1.04 * (1 - rise**1.5) + 0.12 * rise), 0.003)

    def centre(level):
        height = wall * level / 0.5 if level <= 0.5 else wall + (roof - wall) * ((level - 0.5) / 0.5) ** 0.85
        return (0.0, 0.0, height)

    points, cores, faces = lathe(radius, centre, 256, 120)
    roofed = points[:, 2] > wall + 0.01
    swell = (fbm3(points * 9.0, 3, 611) - 0.5) * 0.06
    points[roofed] = cores[roofed] + (points[roofed] - cores[roofed]) * (1 + swell[roofed])[:, None]
    front = half + 0.13
    box = np.array([
        (half - 0.06, -0.12, 0.0), (front, -0.12, 0.0), (front, 0.12, 0.0), (half - 0.06, 0.12, 0.0),
        (half - 0.06, -0.12, 0.27), (front, -0.12, 0.24), (front, 0.12, 0.24), (half - 0.06, 0.12, 0.27),
    ])
    offset = len(points)
    points = np.vstack([points, box])
    faces += [tuple(offset + index for index in face) for face in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (4, 5, 6, 7))]
    return carve_with("hogan", stem, points, faces, 520, hogan_material(wall, front))


def carve_with(name, stem, points, faces, triangles, material):
    high = blend.mesh_object("source", points, faces)
    high.data.materials.append(material)
    low = sculpt.reduce(points, faces, name, triangles)
    sculpt.finish(high, low, stem, 1.0, "rock")
    corners = np.array([vertex.co[:] for vertex in low.data.vertices])
    spans = np.ptp(corners, axis=0)
    print("extent", name, round(float(spans[0]), 3), round(float(spans[1]), 3), round(float(spans[2]), 3))
    return []


SCULPTS = {
    "hoodoo": build_hoodoo,
    "arch": build_arch,
    "hogan": build_hogan,
    "sandstone-block": lambda stem: build_stone("sandstone-block", stem),
    "sandstone-slab": lambda stem: build_stone("sandstone-slab", stem),
}

BUILDERS = {
    "brush": brush,
    "rabbitbrush": rabbitbrush,
    "yucca": yucca,
    "pricklypear": pricklypear,
}
