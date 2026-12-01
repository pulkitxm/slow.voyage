import math

import numpy as np

from meshkit import UP, Mesh, grow, inset, perpendicular, spherical, tangents, unit
from noise import tile_fbm
from paint import Canvas, colour
from plants import EDGE, TEXTURE_SIZE, paint_bark, paint_frond, plan, turned, unit2, vary

SNOW = colour(226, 232, 236)


def paint_cover(canvas, rect, tone, weight, cells=(6, 10), edge=0.14):
    canvas.clip = rect
    found = canvas.window(*rect)
    if not found:
        return
    area, grid_u, grid_v = found
    rows, columns = grid_u.shape
    patches = tile_fbm(rows, columns, cells[0], cells[1], 3, canvas.rng)
    cover = np.clip((patches - 1 + weight(grid_u, grid_v)) / edge, 0, 1)
    tint = tone * (0.72 + 0.56 * canvas.grain[area])[..., None]
    canvas.blend(area, tint, cover)


def paint_spray(canvas, rng, origin, direction, length, tones, wood, look, level=0):
    tone = vary(rng, tones[int(rng.integers(len(tones)))], 0.12)
    canvas.leaf(
        origin,
        origin + direction * length,
        length * look["girth"],
        tone,
        belly=look["belly"],
        point=0.8,
        veins=0,
        vein_strength=0,
        serration=look["comb"],
        teeth=max(4, int(length * look["teeth"])),
        rib=wood,
    )
    if level >= look["depth"]:
        return
    twigs = look["twigs"]
    for index in range(twigs):
        share = (index + 0.6) / (twigs + 0.4)
        side = 1 if index % 2 else -1
        start = origin + direction * length * share
        heading = turned(direction, side * rng.uniform(*look["fork"]))
        reach = length * look["shrink"] * (1 - 0.45 * share)
        paint_spray(canvas, rng, start, heading, reach, tones, wood, look, level + 1)


def bough_outline(share):
    return 0.34 + 0.66 * math.sin(math.pi * share**1.25) ** 0.6


def crown_outline(share):
    return 1.0 - 0.88 * share


def paint_bough(canvas, rect, rng, tones, wood, look, outline=bough_outline, snow=False):
    canvas.clip = rect
    u0, v0, u1, v1 = rect
    width, height = u1 - u0, v1 - v0
    middle = u0 + width / 2
    sway = rng.uniform(-0.04, 0.04) * width

    def spine(share):
        return np.array([middle + sway * math.sin(share * 3.0), v0 + height * (0.01 + 0.9 * share)])

    pairs = look["pairs"]
    for index in range(pairs):
        share = look["bare"] + (0.97 - look["bare"]) * index / (pairs - 1)
        heading = unit2(spine(min(1.0, share + 0.04)) - spine(share - 0.04))
        reach = width * look["span"] * outline(share)
        for side in (-1, 1):
            angle = side * (look["splay"] - look["close"] * share) * rng.uniform(0.9, 1.1)
            length = reach * rng.uniform(0.82, 1.0)
            paint_spray(canvas, rng, spine(share), turned(heading, angle), length, tones, wood, look)
    tip = spine(1.0)
    paint_spray(canvas, rng, tip, unit2(tip - spine(0.94)), height * 0.07, tones, wood, look, look["depth"])
    marks = 10
    for mark in range(marks):
        girth = width * look["stem"] * (1 - 0.8 * mark / marks)
        canvas.stroke(spine(mark / marks), spine((mark + 1) / marks), girth, girth, wood)
    if snow:
        paint_snow(canvas, rect, 0.5)


def paint_snow(canvas, rect, amount):
    found = canvas.window(*rect)
    if not found:
        return
    area, grid_u, grid_v = found
    rows, columns = grid_u.shape
    drift = tile_fbm(rows, columns, 9, 9, 3, canvas.rng)
    cover = np.clip((drift - 1 + amount) / 0.1, 0, 1) * (canvas.alpha[area] > 0.5)
    tint = np.broadcast_to(SNOW, grid_u.shape + (3,)) * (0.9 + 0.14 * canvas.grain[area])[..., None]
    before = canvas.alpha[area].copy()
    canvas.blend(area, tint, cover)
    canvas.alpha[area] = before


def column(mesh, name, points, radii, sides, heights, wrap=(0.0, 1.0), swell=None, tip=True):
    part = mesh.part(name)
    points = np.asarray(points, dtype=np.float64)
    headings = tangents(points)
    side = perpendicular(headings[0])
    first = len(part["points"])
    for index, (centre, heading, radius) in enumerate(zip(points, headings, radii)):
        side = unit(side - heading * np.dot(side, heading))
        other = np.cross(heading, side)
        for step in range(sides + 1):
            angle = math.tau * step / sides
            grown = radius * (swell(index, angle) if swell else 1.0)
            part["points"].append(centre + grown * (math.cos(angle) * side + math.sin(angle) * other))
            part["coords"].append((wrap[0] + (wrap[1] - wrap[0]) * step / sides, heights[index]))
    for index in range(len(points) - 1):
        for step in range(sides):
            a = first + index * (sides + 1) + step
            b = a + sides + 1
            part["faces"].append((a, a + 1, b + 1, b))
    if tip:
        peak = len(part["points"])
        part["points"].append(points[-1] + headings[-1] * radii[-1] * 0.6)
        part["coords"].append(((wrap[0] + wrap[1]) / 2, heights[-1]))
        last = first + (len(points) - 1) * (sides + 1)
        for step in range(sides):
            part["faces"].append((last + step, last + step + 1, peak))


def balance(mesh, name, blank, level=0.0):
    reach = 0.0
    for part in mesh.parts.values():
        for point in part["points"]:
            reach = max(reach, abs(point[0]), abs(point[1]))
    part = mesh.part(name)
    for east, north in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        first = len(part["points"])
        corner = np.array([east * reach, north * reach, level])
        part["points"].extend([corner, corner - np.array([east, north, 0.0]) * 0.002, corner + UP * 0.002])
        part["coords"].extend([blank, blank, blank])
        part["faces"].append((first, first + 1, first + 2))
    return reach


SEEDLING = {
    "wood": colour(82, 64, 50),
    "tones": [colour(64, 118, 66), colour(80, 134, 70), colour(56, 104, 64), colour(98, 148, 76)],
    "top": {
        "pairs": 10, "bare": 0.04, "span": 0.36, "splay": 1.1, "close": 0.4, "stem": 0.022,
        "girth": 0.15, "belly": 0.4, "comb": 0.62, "teeth": 260, "depth": 1, "twigs": 5,
        "fork": (0.6, 1.0), "shrink": 0.46,
    },
}


def sword_fern():
    canvas = Canvas(TEXTURE_SIZE, 611)
    rects = [(0.0, 0.0, 0.5, 1.0), (0.5, 0.0, 1.0, 1.0)]
    painter = np.random.default_rng(612)
    paint_frond(canvas, inset(rects[0], EDGE), painter, colour(56, 112, 46), colour(98, 92, 52))
    paint_frond(canvas, inset(rects[1], EDGE), painter, colour(66, 122, 50), colour(104, 98, 54))
    sprites = [inset(rect, EDGE / 2) for rect in rects]
    meshes = []
    for name, seed, fronds, reach, location in (
        ("sword_large", 61, 21, 0.6, (0.0, 0.0, 0.0)),
        ("sword_wide", 63, 16, 0.54, (1.4, 0.0, 0.0)),
        ("sword_small", 65, 11, 0.4, (0.0, 1.4, 0.0)),
    ):
        rng = np.random.default_rng(seed)
        mesh = Mesh(name, location)
        for index in range(fronds):
            ring = (index + 0.5) / fronds
            azimuth = index * 2.399963 + rng.uniform(-0.3, 0.3)
            elevation = math.radians(66 - 38 * ring + rng.uniform(-7, 7))
            length = reach * (0.6 + 0.45 * ring) * rng.uniform(0.86, 1.12)
            mesh.card(
                "frond",
                rng,
                (0.0, 0.0, 0.0),
                spherical(azimuth, elevation),
                length,
                length * 0.34,
                sprites[int(rng.integers(2))],
                roll=rng.uniform(-0.3, 0.3),
                droop=rng.uniform(1.4, 2.0),
                rows=4,
                fold=0.14,
                columns=2,
            )
        meshes.append(mesh)
    return plan(meshes, canvas, 2.2, {"frond"})


LOG_BARK = (0.0, 0.0, 1.0, 0.46)
LOG_END = (0.0, 0.5, 0.26, 0.76)
LOG_FROND = (0.28, 0.48, 0.62, 1.0)
LOG_SEEDLING = (0.64, 0.48, 1.0, 1.0)


def paint_rings(canvas, rect, heart, sap, rind):
    canvas.clip = rect
    u0, v0, u1, v1 = rect
    centre = np.array([(u0 + u1) / 2, (v0 + v1) / 2])
    half = (u1 - u0) / 2

    def painter(grid_u, grid_v, grain):
        away = np.hypot(grid_u - centre[0], grid_v - centre[1]) / half
        rings = 0.5 + 0.5 * np.sin(away * 46 + grain * 5)
        blend = np.clip(away / 0.8, 0, 1)[..., None]
        tint = heart * (1 - blend) + sap * blend
        tint = tint * (0.82 + 0.22 * rings)[..., None]
        edge = np.clip((away - 0.9) / 0.06, 0, 1)[..., None]
        return tint * (1 - edge) + rind * edge

    canvas.fill(rect, painter)


def nurse_log(snow=False):
    canvas = Canvas(TEXTURE_SIZE, 701)
    painter = np.random.default_rng(702)
    paint_bark(canvas, LOG_BARK, colour(126, 104, 84), colour(60, 46, 36), cells=(4, 22), cracks=0.5)
    paint_cover(
        canvas,
        LOG_BARK,
        colour(86, 124, 54),
        lambda grid_u, grid_v: 0.34 + 0.6 * np.clip(1 - np.abs(grid_u - 0.5) / 0.34, 0, 1),
        cells=(7, 7),
        edge=0.2,
    )
    paint_cover(
        canvas,
        LOG_BARK,
        colour(120, 150, 66),
        lambda grid_u, grid_v: 0.1 + 0.46 * np.clip(1 - np.abs(grid_u - 0.5) / 0.22, 0, 1),
        cells=(12, 12),
        edge=0.1,
    )
    if snow:
        paint_cover(
            canvas,
            LOG_BARK,
            SNOW,
            lambda grid_u, grid_v: 0.2 + 0.75 * np.clip(1 - np.abs(grid_u - 0.5) / 0.3, 0, 1),
            cells=(5, 5),
            edge=0.08,
        )
    paint_rings(canvas, LOG_END, colour(136, 92, 60), colour(176, 138, 96), colour(70, 54, 42))
    paint_frond(canvas, inset(LOG_FROND, EDGE), painter, colour(58, 112, 46), colour(100, 90, 52))
    look = dict(SEEDLING["top"], pairs=8, span=0.44)
    paint_bough(canvas, inset(LOG_SEEDLING, EDGE), painter, SEEDLING["tones"], SEEDLING["wood"], look, crown_outline, snow)
    rng = np.random.default_rng(87)
    mesh = Mesh("nurse-log-snow" if snow else "nurse-log")
    stations = [-0.5, -0.3, -0.05, 0.2, 0.4, 0.5]
    radii = [0.168, 0.16, 0.152, 0.146, 0.13, 0.085]
    sides = 9
    sweep = math.radians(244)
    sunk = math.cos(sweep / 2)
    part = mesh.part("log")
    first = 0
    for index, (station, radius) in enumerate(zip(stations, radii)):
        wobble = rng.uniform(-0.012, 0.012)
        for step in range(sides + 1):
            angle = -sweep / 2 + sweep * step / sides
            lump = 1.0 + 0.05 * math.sin(angle * 3 + index * 1.7)
            across = math.sin(angle) * radius * lump + wobble
            up = (math.cos(angle) - sunk) * radius * lump
            part["points"].append(np.array([station, across, max(up, 0.0)]))
            part["coords"].append((EDGE + (1 - 2 * EDGE) * step / sides, LOG_BARK[1] + EDGE + (LOG_BARK[3] - 2 * EDGE) * index / (len(stations) - 1)))
    for index in range(len(stations) - 1):
        for step in range(sides):
            a = first + index * (sides + 1) + step
            b = a + sides + 1
            part["faces"].append((a, b, b + 1, a + 1))
    for end, ring, sign in ((0, 0, -1), (1, len(stations) - 1, 1)):
        hub = len(part["points"])
        rim = ring * (sides + 1)
        height = (1 - sunk) * radii[ring] * 0.5
        part["points"].append(np.array([stations[ring] + sign * 0.012, 0.0, height]))
        part["coords"].append(((LOG_END[0] + LOG_END[2]) / 2, (LOG_END[1] + LOG_END[3]) / 2))
        for step in range(sides + 1):
            angle = -sweep / 2 + sweep * step / sides
            point = part["points"][rim + step]
            part["points"].append(np.array(point))
            part["coords"].append(
                (
                    (LOG_END[0] + LOG_END[2]) / 2 + math.sin(angle) * (LOG_END[2] - LOG_END[0]) * 0.46,
                    (LOG_END[1] + LOG_END[3]) / 2 + math.cos(angle) * (LOG_END[3] - LOG_END[1]) * 0.46,
                )
            )
        for step in range(sides):
            a = hub + 1 + step
            part["faces"].append((hub, a, a + 1) if sign < 0 else (hub, a + 1, a))
    frond = inset(LOG_FROND, EDGE)
    seedling = inset(LOG_SEEDLING, EDGE)

    def crest(station):
        index = min(len(stations) - 2, max(0, int(np.searchsorted(stations, station)) - 1))
        blend = (station - stations[index]) / (stations[index + 1] - stations[index])
        radius = radii[index] * (1 - blend) + radii[index + 1] * blend
        return radius * (1 - sunk)

    for station, fronds, reach in ((-0.33, 7, 0.24), (0.02, 6, 0.2), (0.3, 6, 0.18), (-0.12, 5, 0.15)):
        side = rng.uniform(-0.05, 0.05)
        root = np.array([station, side, crest(station) - 0.015])
        for index in range(fronds):
            azimuth = index * 2.399963 + rng.uniform(-0.3, 0.3)
            elevation = math.radians(72 - 40 * (index + 0.5) / fronds + rng.uniform(-8, 8))
            length = reach * rng.uniform(0.75, 1.15)
            mesh.card("log", rng, root, spherical(azimuth, elevation), length, length * 0.32, frond, roll=rng.uniform(-0.3, 0.3), droop=rng.uniform(0.7, 1.1), rows=3, fold=0.14)
    for station, tall in ((-0.2, 0.36), (0.14, 0.27), (0.38, 0.2)):
        root = np.array([station, rng.uniform(-0.04, 0.04), crest(station) - 0.02])
        for turn in range(2):
            mesh.card("log", rng, root, UP, tall, tall * 0.5, seedling, roll=turn * math.pi / 2 + 0.4, droop=0.0, rows=1)
    for station, side in ((-0.4, 1), (-0.1, -1), (0.12, 1), (0.34, -1), (-0.26, -1)):
        root = np.array([station, side * (crest(station) * 0.62 + 0.03), 0.0])
        for index in range(4):
            azimuth = side * math.pi / 2 + rng.uniform(-1.1, 1.1)
            length = rng.uniform(0.12, 0.18)
            mesh.card("log", rng, root, spherical(azimuth, math.radians(rng.uniform(35, 70))), length, length * 0.32, frond, roll=rng.uniform(-0.3, 0.3), droop=rng.uniform(0.7, 1.1), rows=3, fold=0.14)
    balance(mesh, "log", (LOG_END[2] + 0.008, LOG_END[3] + 0.012))
    return plan([mesh], canvas, 1.8, {"log"})


def snag():
    canvas = Canvas(TEXTURE_SIZE, 731)
    paint_bark(canvas, (0.0, 0.0, 1.0, 1.0), colour(176, 170, 158), colour(92, 86, 78), cells=(3, 30), cracks=0.75)
    paint_cover(
        canvas,
        (0.0, 0.0, 1.0, 1.0),
        colour(98, 74, 56),
        lambda grid_u, grid_v: 0.36 + 0.3 * np.clip(1 - grid_v / 0.7, 0, 1),
        cells=(5, 4),
        edge=0.05,
    )
    paint_cover(
        canvas,
        (0.0, 0.0, 1.0, 0.5),
        colour(90, 122, 60),
        lambda grid_u, grid_v: 0.12 + 0.72 * np.clip(1 - grid_v / 0.3, 0, 1),
        cells=(8, 8),
    )
    holes = np.random.default_rng(733)
    canvas.clip = (0.0, 0.0, 1.0, 1.0)
    for _ in range(7):
        spot = np.array([holes.uniform(0.05, 0.95), holes.uniform(0.45, 0.95)])
        canvas.stroke(spot, spot + np.array([0.0, 0.012]), 0.011, 0.009, colour(34, 28, 24))
    rng = np.random.default_rng(97)
    mesh = Mesh("snag")
    levels = [0.0, 0.03, 0.08, 0.2, 0.4, 0.6, 0.8, 0.94]
    radii = [0.07 * (1.0 - 0.3 * level) for level in levels]
    lean = spherical(rng.uniform(0, math.tau), 0.0) * 0.04
    points = [lean * level + UP * level for level in levels]
    heights = [EDGE + (1 - 2 * EDGE) * level for level in levels]
    sides = 9
    column(
        mesh,
        "snag",
        points,
        radii,
        sides,
        heights,
        swell=lambda index, angle: 1.0 + math.exp(-levels[index] / 0.035) * 0.6 * (1.0 + 0.3 * math.cos(angle * 5 + 1.1)),
        tip=False,
    )
    part = mesh.part("snag")
    rim = (len(levels) - 1) * (sides + 1)
    for step in range(sides + 1):
        jag = rng.uniform(-0.05, 0.06) if step < sides else 0.0
        part["points"][rim + step] = part["points"][rim + step] + UP * jag
    part["points"][rim + sides] = np.array(part["points"][rim])
    pit = len(part["points"])
    part["points"].append(np.array(points[-1]) - UP * 0.09)
    part["coords"].append((0.5, 0.52))
    for step in range(sides):
        part["faces"].append((rim + step, rim + step + 1, pit))
    for height, reach in ((0.42, 0.1), (0.58, 0.085), (0.7, 0.11), (0.83, 0.07), (0.5, 0.06)):
        direction = spherical(rng.uniform(0, math.tau), math.radians(rng.uniform(5, 40)))
        origin = np.array(lean * height + UP * height)
        stub = grow(rng, origin, direction, reach, 2, pull=UP, pull_strength=0.2, wander=0.12)
        mesh.tube("snag", stub, [0.014, 0.01, 0.005], 4, (0.55, 0.95), wrap=(0.1, 0.4))
    balance(mesh, "snag", (0.5, 0.75))
    return plan([mesh], canvas, 1.8, set())

BUILDERS = {
    "sword-fern": sword_fern,
    "nurse-log": nurse_log,
    "nurse-log-snow": lambda: nurse_log(True),
    "snag": snag,
}
