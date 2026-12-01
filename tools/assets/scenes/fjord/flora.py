import math

import numpy as np

from meshkit import UP, Mesh, inset, unit
from paint import Canvas, colour
from plants import EDGE, TEXTURE_SIZE, paint_sprig, plan, turned, unit2, vary

TUNDRA_GLOW = 1.6
SETTLEMENT_GLOW = 1.5


def cell(column, row, columns=4, rows=4):
    return (column / columns, row / rows, (column + 1) / columns, (row + 1) / rows)


def local(rect, grid_u, grid_v):
    return (grid_u - rect[0]) / (rect[2] - rect[0]), (grid_v - rect[1]) / (rect[3] - rect[1])


def scatter(values, seed):
    return (np.sin(values * 12.9898 + seed * 7.13) * 43758.5453) % 1.0


def paint_spray(canvas, rect, rng, leaf, bloom, wood, turn, shoots, marks, slim, reach):
    canvas.clip = rect
    u0, v0, u1, v1 = rect
    width, height = u1 - u0, v1 - v0
    for index in range(shoots):
        spread = index - (shoots - 1) / 2
        base = np.array([u0 + width * (0.5 + spread * 0.045), v0 + height * 0.01])
        angle = spread * 0.2 + rng.uniform(-0.07, 0.07)
        rise = height * rng.uniform(0.7, 0.95)
        bend = rng.uniform(-0.2, 0.2)

        def stem(fraction, base=base, angle=angle, rise=rise, bend=bend):
            lean = angle + bend * fraction
            return base + rise * fraction * np.array([math.sin(lean), math.cos(lean)])

        for mark in range(8):
            canvas.stroke(stem(mark / 8), stem((mark + 1) / 8), width * 0.009, width * 0.007, wood)
        for mark in range(marks):
            fraction = 0.1 + 0.9 * mark / (marks - 1)
            spot = stem(fraction)
            heading = unit2(stem(min(1.0, fraction + 0.04)) - stem(fraction - 0.04))
            side = 1 if mark % 2 else -1
            direction = turned(heading, side * rng.uniform(0.45, 1.0))
            flowering = fraction > turn + rng.uniform(-0.1, 0.1)
            length = width * reach * (1.25 if flowering else 1.0) * rng.uniform(0.75, 1.2)
            tone = vary(rng, bloom if flowering else leaf, 0.14)
            canvas.leaf(
                spot,
                spot + direction * length,
                length * (slim * 1.4 if flowering else slim),
                tone,
                belly=0.5,
                point=0.7,
                veins=0,
                vein_strength=0,
            )


def paint_cotton(canvas, rect, rng, blade, down):
    canvas.clip = rect
    u0, v0, u1, v1 = rect
    width, height = u1 - u0, v1 - v0
    blades = 7
    for index in range(blades):
        spread = index - (blades - 1) / 2
        base = np.array([u0 + width * (0.5 + spread * 0.02), v0 + height * 0.01])
        angle = spread * 0.11 + rng.uniform(-0.05, 0.05)
        headed = index % 2 == 0
        rise = height * (rng.uniform(0.72, 0.86) if headed else rng.uniform(0.4, 0.62))
        tip = base + rise * np.array([math.sin(angle), math.cos(angle)])
        canvas.stroke(base, tip, width * 0.011, width * 0.005, vary(rng, blade, 0.12))
        if not headed:
            continue
        nod = rng.choice([-1, 1]) * rng.uniform(0.3, 0.9)
        for puff in range(7):
            swing = nod + rng.uniform(-0.7, 0.7)
            length = width * rng.uniform(0.07, 0.11)
            end = tip + length * np.array([math.sin(swing), math.cos(swing) * 0.7])
            canvas.leaf(
                tip - (end - tip) * 0.15,
                end,
                length * 0.42,
                vary(rng, down, 0.04),
                belly=0.55,
                point=0.6,
                veins=0,
                vein_strength=0,
            )


def tuft(name, seed, sprites, count, radius, height, lean, card, location, droop=(0.1, 0.4)):
    rng = np.random.default_rng(seed)
    mesh = Mesh(name, location)
    for index in range(count):
        ring = math.sqrt((index + 0.5) / count)
        azimuth = index * 2.399963 + rng.uniform(-0.3, 0.3)
        outward = np.array([math.cos(azimuth), math.sin(azimuth), 0.0])
        base = outward * radius * ring * rng.uniform(0.85, 1.1)
        tilt = lean[0] + (lean[1] - lean[0]) * ring + rng.uniform(-0.12, 0.12)
        direction = unit(UP * math.cos(tilt) + outward * math.sin(tilt))
        length = height * (1 - 0.45 * ring * ring) * rng.uniform(0.82, 1.15)
        mesh.card(
            "sprigs",
            rng,
            base,
            direction,
            length,
            length * card,
            sprites[int(rng.integers(len(sprites)))],
            roll=rng.uniform(-1.4, 1.4),
            droop=rng.uniform(*droop),
            rows=2,
        )
    return mesh


def cushion(name, seed, sprites, count, radius, height, length, location, card=0.8, droop=(0.05, 0.35)):
    rng = np.random.default_rng(seed)
    mesh = Mesh(name, location)
    for index in range(count):
        ring = math.sqrt((index + 0.5) / count)
        azimuth = index * 2.399963 + rng.uniform(-0.25, 0.25)
        outward = np.array([math.cos(azimuth), math.sin(azimuth), 0.0])
        lift = math.sqrt(max(0.0, 1 - ring * ring))
        base = outward * radius * ring * rng.uniform(0.8, 1.0) + UP * (height * lift * rng.uniform(0.55, 0.8))
        normal = unit(outward * ring / radius + UP * lift / height)
        direction = unit(normal + UP * 0.6 + np.array([rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 0.0]))
        size = length * rng.uniform(0.75, 1.2)
        mesh.card(
            "sprigs",
            rng,
            base - direction * size * 0.35,
            direction,
            size,
            size * card,
            sprites[int(rng.integers(len(sprites)))],
            roll=rng.uniform(-1.4, 1.4),
            droop=rng.uniform(*droop),
            rows=2,
        )
    return mesh


def drift(rect, location):
    rng = np.random.default_rng(71)
    mesh = Mesh("drift", location)
    part = mesh.part("snow")
    u0, v0, u1, v1 = inset(rect, EDGE)
    segments = 12
    reaches = 0.5 * (0.74 + 0.26 * rng.random(segments))
    reaches = (reaches + np.roll(reaches, 1) + np.roll(reaches, -1)) / 3
    rings = ((0.45, 0.07), (0.82, 0.045), (1.0, 0.0))
    part["points"].append(np.array([0.0, 0.0, 0.075]))
    part["coords"].append(((u0 + u1) / 2, (v0 + v1) / 2))
    for share, lift in rings:
        for step in range(segments):
            angle = math.tau * step / segments
            reach = reaches[step] * share
            part["points"].append(np.array([math.cos(angle) * reach, math.sin(angle) * reach * 0.72, lift]))
            part["coords"].append(
                ((u0 + u1) / 2 + (u1 - u0) * math.cos(angle) * reach, (v0 + v1) / 2 + (v1 - v0) * math.sin(angle) * reach)
            )
    for step in range(segments):
        following = (step + 1) % segments
        part["faces"].append((0, 1 + step, 1 + following))
        for ring in range(len(rings) - 1):
            inner = 1 + ring * segments
            outer = inner + segments
            part["faces"].append((inner + step, outer + step, outer + following, inner + following))
    return mesh


def tundra():
    canvas = Canvas(TEXTURE_SIZE, 601)
    rng = np.random.default_rng(602)
    wood = colour(92, 74, 58)
    summer_heather = [cell(0, 3), cell(1, 3), cell(2, 3)]
    autumn_heather = [cell(3, 3), cell(0, 2)]
    cotton = [cell(1, 2), cell(2, 2)]
    summer_birch = [cell(3, 2), cell(0, 1)]
    autumn_birch = [cell(1, 1), cell(2, 1)]
    juniper = [cell(3, 1), cell(0, 0), cell(1, 0)]
    snow = (0.5, 0.0, 1.0, 0.25)
    for box, bloom in zip(summer_heather, (colour(176, 104, 158), colour(158, 96, 152), colour(188, 122, 164))):
        paint_spray(canvas, inset(box, EDGE), rng, colour(70, 84, 50), bloom, wood, 0.3, 6, 30, 0.34, 0.075)
    for box, bloom in zip(autumn_heather, (colour(128, 86, 70), colour(112, 78, 74))):
        paint_spray(canvas, inset(box, EDGE), rng, colour(94, 84, 52), bloom, wood, 0.45, 6, 30, 0.34, 0.075)
    for box in cotton:
        paint_cotton(canvas, inset(box, EDGE), rng, colour(118, 136, 72), colour(250, 248, 240))
    for box, tone in zip(summer_birch, (colour(78, 126, 50), colour(96, 140, 56))):
        paint_sprig(canvas, inset(box, EDGE), rng, tone, wood, 11, 0.05, 0.42, belly=0.5, point=0.6, veins=3, shoots=3)
    for box, tone in zip(autumn_birch, (colour(214, 86, 34), colour(228, 132, 40))):
        paint_sprig(canvas, inset(box, EDGE), rng, tone, wood, 11, 0.05, 0.42, belly=0.5, point=0.6, veins=3, shoots=3)
    for box, tone in zip(juniper, (colour(56, 90, 70), colour(70, 104, 78), colour(48, 80, 66))):
        paint_spray(canvas, inset(box, EDGE), rng, tone, tone * 1.12, colour(96, 78, 62), 0.7, 5, 34, 0.16, 0.07)

    def firn(grid_u, grid_v, grain):
        shade = 0.93 + 0.07 * grain
        return np.stack([shade * 0.97, shade * 0.985, shade], axis=-1)

    canvas.clip = snow
    canvas.fill(snow, firn)

    def sprites(boxes):
        return [inset(box, EDGE * 1.5) for box in boxes]

    meshes = [
        cushion("heather_summer", 11, sprites(summer_heather), 110, 0.6, 0.26, 0.24, (0.0, 0.0, 0.0)),
        cushion("heather_autumn", 13, sprites(autumn_heather), 110, 0.6, 0.26, 0.24, (1.9, 0.0, 0.0)),
        tuft("cottongrass", 17, sprites(cotton), 14, 0.22, 0.62, (0.04, 0.5), 0.6, (3.4, 0.0, 0.0), droop=(0.05, 0.25)),
        cushion("birch_summer", 19, sprites(summer_birch), 90, 0.55, 0.42, 0.3, (0.0, 1.9, 0.0)),
        cushion("birch_autumn", 23, sprites(autumn_birch), 90, 0.55, 0.42, 0.3, (1.9, 1.9, 0.0)),
        cushion("juniper", 29, sprites(juniper), 120, 0.42, 0.9, 0.3, (3.8, 1.9, 0.0), card=0.7, droop=(0.0, 0.2)),
        drift(snow, (0.0, 3.8, 0.0)),
    ]
    return plan(meshes, canvas, TUNDRA_GLOW, {"sprigs"})


RED = (0.0, 0.5, 0.5, 1.0)
OCHRE = (0.5, 0.5, 1.0, 1.0)
GREY = (0.0, 0.25, 0.5, 0.5)
SLATE = (0.5, 0.25, 1.0, 0.5)
SNOW = (0.0, 0.0, 0.25, 0.25)
TRIM = (0.25, 0.125, 0.375, 0.25)
WINDOW = (0.25, 0.0, 0.375, 0.125)
DOOR = (0.375, 0.0, 0.5, 0.25)
STONE = (0.5, 0.0, 0.75, 0.25)
POLE = (0.75, 0.125, 1.0, 0.25)
CATCH = (0.75, 0.0, 1.0, 0.125)
LONGEST = 8.4


def boards(rect, tone, count, seed):
    def painter(grid_u, grid_v, grain):
        across, _ = local(rect, grid_u, grid_v)
        board = np.floor(across * count)
        edge = across * count - board
        shade = 0.86 + 0.22 * scatter(board, seed)
        gap = np.where((edge < 0.07) | (edge > 0.95), 0.62, 1.0)
        return tone * (shade * gap * (0.9 + 0.2 * grain))[..., None]

    return painter


def courses(rect, tone, rows, columns, seed):
    def painter(grid_u, grid_v, grain):
        across, up = local(rect, grid_u, grid_v)
        row = np.floor(up * rows)
        lap = up * rows - row
        slot = across * columns + 0.5 * (row % 2)
        joint = slot - np.floor(slot)
        shade = 0.84 + 0.24 * scatter(np.floor(slot) + row * 17.0, seed)
        seam = np.where((lap < 0.12) | (joint < 0.05), 0.6, 1.0)
        return tone * (shade * seam * (0.9 + 0.2 * grain))[..., None]

    return painter


def plain(tone, depth=0.16):
    def painter(grid_u, grid_v, grain):
        return tone * (1 - depth / 2 + depth * grain)[..., None]

    return painter


def glazing(rect, frame, glass):
    def painter(grid_u, grid_v, grain):
        across, up = local(rect, grid_u, grid_v)
        border = (across < 0.14) | (across > 0.86) | (up < 0.14) | (up > 0.86)
        bars = (np.abs(across - 0.5) < 0.04) | (np.abs(up - 0.5) < 0.04)
        pane = glass * (0.75 + 0.7 * up)[..., None]
        return np.where((border | bars)[..., None], frame, pane)

    return painter


def doorway(rect, frame, leaf):
    def painter(grid_u, grid_v, grain):
        across, up = local(rect, grid_u, grid_v)
        border = (across < 0.1) | (across > 0.9) | (up > 0.95)
        plank = across * 6 - np.floor(across * 6)
        panel = leaf * (np.where(plank < 0.1, 0.7, 1.0) * (0.9 + 0.2 * grain))[..., None]
        return np.where(border[..., None], frame, panel)

    return painter


def paint_catch(canvas, rect, rng):
    canvas.clip = rect
    u0, v0, u1, v1 = rect
    width, height = u1 - u0, v1 - v0
    pairs = 9
    for index in range(pairs):
        centre = u0 + width * (index + 0.5) / pairs + rng.uniform(-0.004, 0.004) * width
        for side in (-1, 1):
            top = np.array([centre + side * width * 0.006, v1 - height * 0.01])
            lean = side * rng.uniform(0.02, 0.12)
            end = top + height * rng.uniform(0.68, 0.94) * np.array([math.sin(lean), -math.cos(lean)])
            tone = vary(rng, colour(206, 188, 148), 0.12)
            belly = top + (end - top) * 0.5
            canvas.stroke(top, belly, width * 0.008, width * 0.023, tone)
            canvas.stroke(belly, end, width * 0.023, width * 0.006, tone)
            fin = unit2(end - top)
            for swing in (-0.55, 0.55):
                canvas.stroke(end, end + turned(fin, swing) * height * 0.09, width * 0.006, width * 0.012, tone * 0.9)


def quad(mesh, name, corners, rect):
    part = mesh.part(name)
    first = len(part["points"])
    u0, v0, u1, v1 = rect
    for corner, coord in zip(corners, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
        part["points"].append(np.asarray(corner, dtype=np.float64))
        part["coords"].append(coord)
    part["faces"].append((first, first + 1, first + 2, first + 3))


def triangle(mesh, name, corners, coords):
    part = mesh.part(name)
    first = len(part["points"])
    for corner, coord in zip(corners, coords):
        part["points"].append(np.asarray(corner, dtype=np.float64))
        part["coords"].append(coord)
    part["faces"].append((first, first + 1, first + 2))


def run(rect, length):
    safe = inset(rect, EDGE)
    return (safe[0], safe[1], safe[0] + (safe[2] - safe[0]) * min(1.0, length / LONGEST), safe[3])


def block(mesh, name, low, high, rect):
    x0, y0, z0 = low
    x1, y1, z1 = high
    safe = inset(rect, EDGE)
    quad(mesh, name, ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)), safe)
    quad(mesh, name, ((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)), safe)
    quad(mesh, name, ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)), safe)
    quad(mesh, name, ((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)), safe)
    quad(mesh, name, ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), safe)


def house(name, location, shape, cladding, roofing):
    mesh = Mesh(name, location)
    part = "timber"
    half_length = shape["length"] / 2
    half_width = shape["width"] / 2
    floor = shape["floor"]
    eave = floor + shape["wall"]
    ridge = eave + shape["pitch"]
    over = 0.38
    skin = 0.035
    for side in (-1, 1):
        y = side * half_width
        quad(
            mesh,
            part,
            ((-half_length * side, y, floor), (half_length * side, y, floor), (half_length * side, y, eave), (-half_length * side, y, eave)),
            run(cladding, shape["length"]),
        )
        x = side * half_length
        gable = run(cladding, shape["width"])
        quad(
            mesh,
            part,
            ((x, half_width * side, floor), (x, -half_width * side, floor), (x, -half_width * side, eave), (x, half_width * side, eave)),
            (gable[0], gable[1], gable[2], gable[1] + (gable[3] - gable[1]) * 0.6),
        )
        triangle(
            mesh,
            part,
            ((x, half_width * side, eave), (x, -half_width * side, eave), (x, 0.0, ridge)),
            ((gable[0], gable[1] + (gable[3] - gable[1]) * 0.6), (gable[2], gable[1] + (gable[3] - gable[1]) * 0.6), ((gable[0] + gable[2]) / 2, gable[3])),
        )
        slope = shape["pitch"] / half_width
        edge = side * (half_width + over)
        drop = eave - over * slope
        quad(
            mesh,
            part,
            ((-half_length - over, edge, drop), (half_length + over, edge, drop), (half_length + over, 0.0, ridge), (-half_length - over, 0.0, ridge)),
            run(roofing, shape["length"] + over * 2),
        )
        for end in (-1, 1):
            face = end * (half_length + over)
            quad(
                mesh,
                part,
                ((face, 0.0, ridge + 0.03), (face, edge, drop + 0.03), (face, edge, drop - 0.2), (face, 0.0, ridge - 0.2)),
                inset(TRIM, EDGE),
            )
            corner = end * half_length
            quad(
                mesh,
                part,
                ((corner, y + side * skin, floor), (corner - end * 0.16, y + side * skin, floor), (corner - end * 0.16, y + side * skin, eave), (corner, y + side * skin, eave)),
                inset(TRIM, EDGE),
            )
            quad(
                mesh,
                part,
                ((corner + end * skin, y, floor), (corner + end * skin, y - side * 0.16, floor), (corner + end * skin, y - side * 0.16, eave), (corner + end * skin, y, eave)),
                inset(TRIM, EDGE),
            )
    for side, along, level, wide, tall in shape["windows"]:
        y = side * (half_width + skin)
        quad(
            mesh,
            part,
            ((along - wide / 2, y, floor + level), (along + wide / 2, y, floor + level), (along + wide / 2, y, floor + level + tall), (along - wide / 2, y, floor + level + tall)),
            inset(WINDOW, EDGE),
        )
    for end, across, level, wide, tall, rect in shape["openings"]:
        x = end * (half_length + skin)
        quad(
            mesh,
            part,
            ((x, across - wide / 2, floor + level), (x, across + wide / 2, floor + level), (x, across + wide / 2, floor + level + tall), (x, across - wide / 2, floor + level + tall)),
            inset(rect, EDGE),
        )
    if shape["stilts"]:
        reach = half_width + shape["deck"]
        for along in (-half_length + 0.3, 0.0, half_length - 0.3):
            for across in (-half_width + 0.25, half_width - 0.25, reach - 0.25):
                block(mesh, part, (along - 0.13, across - 0.13, 0.0), (along + 0.13, across + 0.13, floor), POLE)
        quad(
            mesh,
            part,
            ((-half_length, -half_width, floor - 0.02), (half_length, -half_width, floor - 0.02), (half_length, reach, floor - 0.02), (-half_length, reach, floor - 0.02)),
            run(GREY, shape["length"]),
        )
        quad(
            mesh,
            part,
            ((-half_length, reach, floor - 0.2), (half_length, reach, floor - 0.2), (half_length, reach, floor), (-half_length, reach, floor)),
            inset(POLE, EDGE),
        )
    else:
        block(mesh, part, (-half_length + 0.08, -half_width + 0.08, 0.0), (half_length - 0.08, half_width - 0.08, floor), STONE)
    if shape["chimney"]:
        along, across = shape["chimney"]
        block(mesh, part, (along - 0.28, across - 0.28, eave), (along + 0.28, across + 0.28, ridge + 0.55), STONE)
    return mesh


RORBU = {
    "length": 7.0,
    "width": 4.4,
    "floor": 1.05,
    "wall": 2.5,
    "pitch": 1.55,
    "stilts": True,
    "deck": 1.7,
    "chimney": (1.6, 0.5),
    "windows": [(1, -2.0, 0.95, 0.95, 1.1), (1, 2.1, 0.95, 0.95, 1.1), (-1, -1.5, 0.95, 0.95, 1.1), (-1, 1.5, 0.95, 0.95, 1.1)],
    "openings": [(1, 0.0, 0.0, 1.0, 2.05, DOOR), (-1, 0.0, 1.0, 0.9, 1.0, WINDOW)],
}
SJOHUS = {
    "length": 7.6,
    "width": 5.4,
    "floor": 0.55,
    "wall": 4.3,
    "pitch": 2.1,
    "stilts": False,
    "deck": 0.0,
    "chimney": (-1.8, 0.4),
    "windows": [
        (1, -2.3, 0.9, 0.95, 1.2),
        (1, 0.0, 0.9, 0.95, 1.2),
        (1, 2.3, 0.9, 0.95, 1.2),
        (1, -2.3, 2.75, 0.95, 1.1),
        (1, 2.3, 2.75, 0.95, 1.1),
        (-1, -2.0, 0.9, 0.95, 1.2),
        (-1, 2.0, 0.9, 0.95, 1.2),
        (-1, 0.0, 2.75, 0.95, 1.1),
    ],
    "openings": [(1, 0.0, 0.0, 1.05, 2.1, DOOR), (1, 0.0, 2.9, 0.9, 1.0, WINDOW), (-1, 0.0, 2.9, 0.9, 1.0, WINDOW)],
}
NAUST = {
    "length": 8.4,
    "width": 4.8,
    "floor": 0.3,
    "wall": 1.95,
    "pitch": 2.2,
    "stilts": False,
    "deck": 0.0,
    "chimney": None,
    "windows": [(1, 1.2, 0.8, 0.8, 0.8)],
    "openings": [(1, 0.0, 0.0, 3.0, 2.3, DOOR), (-1, 0.0, 2.0, 0.8, 0.8, WINDOW)],
}


def rack(name, location):
    mesh = Mesh(name, location)
    part = "catch"
    band = (POLE[1] + EDGE, POLE[3] - EDGE)
    wrap = (POLE[0] + EDGE, POLE[2] - EDGE)
    half_length = 6.2
    half_width = 2.5
    top = 5.6

    def pole(start, end, radius):
        mesh.tube(part, np.array([start, end], dtype=np.float64), [radius, radius * 0.85], 4, band, wrap=wrap)

    for along in (-5.4, -1.8, 1.8, 5.4):
        for side in (-1, 1):
            pole((along, side * half_width, 0.0), (along, -side * 0.18, top + 0.35), 0.085)
    pole((-half_length, 0.0, top), (half_length, 0.0, top), 0.07)
    hang = inset(CATCH, EDGE)
    for side in (-1, 1):
        for level in (0.42, 0.62, 0.82):
            across = side * half_width * (1 - level)
            height = top * level
            pole((-half_length, across, height), (half_length, across, height), 0.06)
            for index in range(4):
                left = -5.6 + index * 2.8
                rect = hang if (index + int(level * 10)) % 2 else (hang[2], hang[1], hang[0], hang[3])
                quad(
                    mesh,
                    part,
                    ((left, across, height - 0.95), (left + 2.8, across, height - 0.95), (left + 2.8, across, height), (left, across, height)),
                    rect,
                )
    return mesh


def settlement():
    canvas = Canvas(TEXTURE_SIZE, 701)
    rng = np.random.default_rng(702)
    white = colour(238, 236, 228)
    for rect, painter in (
        (RED, boards(RED, colour(184, 42, 30), 26, 3)),
        (OCHRE, boards(OCHRE, colour(216, 164, 62), 26, 5)),
        (GREY, boards(GREY, colour(126, 120, 110), 26, 7)),
        (SLATE, courses(SLATE, colour(64, 68, 76), 9, 22, 11)),
        (SNOW, plain(colour(244, 247, 250), 0.06)),
        (TRIM, plain(white, 0.08)),
        (WINDOW, glazing(WINDOW, white, colour(48, 64, 84))),
        (DOOR, doorway(DOOR, white, colour(70, 92, 78))),
        (STONE, courses(STONE, colour(112, 112, 114), 5, 6, 13)),
        (POLE, boards(POLE, colour(150, 140, 124), 3, 17)),
    ):
        canvas.clip = rect
        canvas.fill(rect, painter)
    paint_catch(canvas, inset(CATCH, EDGE), rng)
    meshes = [
        house("rorbu", (0.0, 0.0, 0.0), RORBU, RED, SLATE),
        house("sjohus", (10.0, 0.0, 0.0), SJOHUS, OCHRE, SLATE),
        house("naust", (20.0, 0.0, 0.0), NAUST, GREY, SLATE),
        house("rorbu_snow", (0.0, 9.0, 0.0), RORBU, RED, SNOW),
        house("sjohus_snow", (10.0, 9.0, 0.0), SJOHUS, OCHRE, SNOW),
        house("naust_snow", (20.0, 9.0, 0.0), NAUST, GREY, SNOW),
        rack("hjell", (32.0, 0.0, 0.0)),
    ]
    return plan(meshes, canvas, SETTLEMENT_GLOW, {"catch"})


BUILDERS = {
    "tundra": tundra,
    "settlement": settlement,
}
