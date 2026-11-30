import math

import numpy as np

import blend
import sculpt
from meshkit import UP, Mesh, along, grow, inset, perpendicular, random_perpendicular, rotate, spherical, unit
from paint import Canvas, colour
from plants import EDGE, TEXTURE_SIZE, paint_bark, paint_sprig, plan, sprite_grid


def blend_tones(first, second, amount):
    return first * (1 - amount) + second * amount


def paint_tuft(canvas, rect, rng, tones, plume, blades, spread, plumes):
    canvas.clip = rect
    u0, v0, u1, v1 = rect
    width, height = u1 - u0, v1 - v0
    foot = np.array([u0 + width * 0.5, v0 + height * 0.01])
    for index in range(blades):
        lean = rng.normal() * spread
        reach = height * rng.uniform(0.5, 0.92) * (1 - 0.3 * min(1.0, abs(lean) / (spread * 2.2)))
        sway = rng.uniform(-0.25, 0.25) + lean * 0.5
        start = foot + np.array([rng.uniform(-0.05, 0.05) * width, 0.0])
        tone = tones[int(rng.integers(len(tones)))] * rng.uniform(0.82, 1.12)
        girth = width * rng.uniform(0.006, 0.011)
        marks = 5
        previous = start
        for mark in range(marks):
            fraction = (mark + 1) / marks
            angle = lean + sway * fraction * fraction
            point = start + reach * fraction * np.array([math.sin(angle), math.cos(angle)])
            point[0] = min(max(point[0], u0 + girth), u1 - girth)
            thick = girth * (1 - 0.7 * mark / marks)
            canvas.stroke(previous, point, thick, thick * 0.8, blend_tones(tone * 0.72, tone, fraction))
            previous = point
        if index < plumes:
            angle = lean + sway
            heading = np.array([math.sin(angle), math.cos(angle)])
            side = np.array([heading[1], -heading[0]])
            for barb in range(9):
                spot = previous - heading * height * 0.015 * barb
                for sign in (-1, 1):
                    tip = spot + (heading * 0.6 + side * sign * rng.uniform(0.5, 1.0)) * width * rng.uniform(0.018, 0.034)
                    canvas.stroke(spot, tip, width * 0.0035, width * 0.002, plume * rng.uniform(0.9, 1.08))


def tussock():
    canvas = Canvas(TEXTURE_SIZE, 611)
    painter = np.random.default_rng(612)
    straw = [colour(226, 206, 150), colour(240, 226, 178), colour(204, 180, 120), colour(214, 196, 136)]
    green = [colour(186, 184, 118), colour(214, 200, 140), colour(232, 216, 164)]
    cells = [(0.0, 0.0, 0.5, 1.0), (0.5, 0.0, 1.0, 1.0)]
    paint_tuft(canvas, inset(cells[0], EDGE), painter, straw, colour(248, 242, 216), 58, 0.3, 16)
    paint_tuft(canvas, inset(cells[1], EDGE), painter, green, colour(244, 236, 204), 50, 0.36, 11)
    sprites = [inset(cell, EDGE / 2) for cell in cells]
    rng = np.random.default_rng(61)
    mesh = Mesh("tussock")
    fans = 9
    for index in range(fans):
        azimuth = index * 2.399963 + rng.uniform(-0.3, 0.3)
        ring = (index + 0.5) / fans
        elevation = math.radians(86 - 30 * ring + rng.uniform(-5, 5))
        direction = spherical(azimuth, elevation)
        base = np.array([direction[0], direction[1], 0.0]) * 0.1 * ring
        size = (0.6 + 0.25 * (1 - ring)) * rng.uniform(0.85, 1.1)
        mesh.card(
            "grass",
            rng,
            base,
            direction,
            size,
            size * 0.62,
            sprites[index % 2],
            roll=rng.uniform(-1.4, 1.4),
            droop=rng.uniform(0.05, 0.25),
            rows=2,
        )
    return plan([mesh], canvas, 1.5, {"grass"})


def paint_strap(canvas, rect, rng, fresh, body, dried):
    canvas.clip = rect
    u0, v0, u1, v1 = rect
    width, height = u1 - u0, v1 - v0
    fibres = 15
    for index in range(fibres):
        across = u0 + width * (index + 0.5) / fibres
        reach = height * (0.99 if index % 3 else rng.uniform(0.72, 0.95)) * rng.uniform(0.9, 1.0)
        girth = width / fibres * 0.62
        marks = 9
        shade = rng.uniform(0.86, 1.12)
        drift = rng.uniform(-0.3, 0.3) * width / fibres
        for mark in range(marks):
            low = mark / marks
            high = (mark + 1) / marks
            tone = blend_tones(fresh, body, min(1.0, low * 3.5))
            tone = blend_tones(tone, dried, max(0.0, (low - 0.62) / 0.38) ** 1.4)
            canvas.stroke(
                (across + drift * low, v0 + reach * low),
                (across + drift * high, v0 + reach * high),
                girth,
                girth * (1.0 if mark < marks - 1 else 0.3),
                tone * shade,
            )


def welwitschia():
    canvas = Canvas(TEXTURE_SIZE, 621)
    painter = np.random.default_rng(622)
    paint_bark(canvas, (0.0, 0.0, 1.0, 0.16), colour(150, 118, 84), colour(84, 62, 46), cells=(5, 9), cracks=0.4)
    cells = [(0.0, 0.16, 0.34, 1.0), (0.34, 0.16, 0.67, 1.0), (0.67, 0.16, 1.0, 1.0)]
    looks = [
        (colour(184, 172, 98), colour(112, 132, 92), colour(152, 116, 80)),
        (colour(176, 168, 102), colour(124, 138, 94), colour(166, 130, 88)),
        (colour(188, 170, 106), colour(104, 124, 90), colour(136, 102, 74)),
    ]
    for cell, look in zip(cells, looks):
        paint_strap(canvas, inset(cell, EDGE * 1.5), painter, *look)
    sprites = [inset(cell, EDGE * 2) for cell in cells]
    stock_band = (EDGE, 0.16 - EDGE)
    rng = np.random.default_rng(63)
    mesh = Mesh("welwitschia")
    for lobe in (-1, 1):
        middle = np.array([0.0, lobe * 0.035, 0.0])
        ring = np.array([middle + np.array([0.0, 0.0, 0.0]), middle + np.array([0.0, 0.0, 0.05]), middle + np.array([0.0, 0.0, 0.085])])
        mesh.tube("plant", ring, [0.07, 0.085, 0.05], 7, stock_band)
    straps = 11
    for index in range(straps):
        side = 1 if index % 2 else -1
        fan = (index // 2 + 0.5) / math.ceil(straps / 2)
        azimuth = side * math.pi / 2 + (fan - 0.5) * 2.5 + rng.uniform(-0.12, 0.12)
        outward = np.array([math.cos(azimuth), math.sin(azimuth), 0.0])
        base = outward * 0.07 + np.array([0.0, 0.0, 0.07])
        length = rng.uniform(0.3, 0.46)
        steps = 5
        spine = [base]
        heading = unit(outward + UP * rng.uniform(0.35, 0.75))
        twist = rng.uniform(-0.5, 0.5)
        for step in range(steps):
            spine.append(spine[-1] + heading * length / steps)
            turn = rotate(heading, UP, twist / steps)
            heading = unit(turn - UP * rng.uniform(0.3, 0.5))
            if spine[-1][2] < 0.03:
                heading = unit(np.array([heading[0], heading[1], rng.uniform(-0.02, 0.2)]))
        spine = np.array(spine)
        spine[:, 2] = np.maximum(spine[:, 2], 0.012 + 0.006 * (index % 3))
        half = rng.uniform(0.05, 0.085)
        widths = [half * 0.8, half, half, half * 0.95, half * 0.85, half * 0.7]
        lateral = unit(np.cross(outward, UP))
        mesh.strip("plant", spine, lateral, widths, sprites[int(rng.integers(3))], fold=rng.uniform(0.1, 0.35), columns=2)
    return plan([mesh], canvas, 1.6, {"plant"})


def snag():
    canvas = Canvas(TEXTURE_SIZE, 631)
    paint_bark(canvas, (0.0, 0.0, 1.0, 1.0), colour(96, 74, 58), colour(34, 26, 22), cells=(5, 22), cracks=0.5)
    band = (EDGE, 1.0 - EDGE)
    rng = np.random.default_rng(67)
    mesh = Mesh("snag")

    def limb(origin, direction, length, radius, level):
        steps = 3 if level < 2 else 2
        points = grow(rng, origin, direction, length, steps, pull=UP, pull_strength=0.25 - 0.3 * level, wander=0.22)
        sides = max(3, 5 - level)
        mesh.tube("wood", points, np.linspace(radius, radius * (0.55 if level < 2 else 0.12), steps + 1), sides, band)
        if level == 2:
            return
        heading = unit(points[-1] - points[-2])
        hinge = random_perpendicular(rng, heading)
        children = 2 if level else 3
        for child in range(children):
            turn = rotate(rotate(heading, hinge, rng.uniform(0.5, 0.95)), heading, math.tau * child / children + rng.uniform(-0.4, 0.4))
            limb(along(points, rng.uniform(0.8, 1.0)), turn, length * rng.uniform(0.6, 0.85), radius * 0.55, level + 1)
        if level == 1 and rng.random() < 0.6:
            limb(along(points, 0.5), rotate(heading, hinge, -0.9), length * 0.5, radius * 0.4, 2)

    trunk = grow(rng, (0.0, 0.0, -0.02), unit(UP + np.array([0.14, 0.05, 0.0])), 0.36, 5, wander=0.07)
    mesh.tube("wood", trunk, [0.062, 0.05, 0.045, 0.041, 0.038, 0.035], 6, band)
    top = unit(trunk[-1] - trunk[-2])
    hinge = random_perpendicular(rng, top)
    for child in range(3):
        turn = rotate(rotate(top, hinge, rng.uniform(0.55, 0.85)), top, math.tau * child / 3 + rng.uniform(-0.3, 0.3))
        limb(trunk[-1] - top * 0.02, turn, rng.uniform(0.3, 0.4), 0.03, 0)
    return plan([mesh], canvas, 1.3, set())


def deadvlei():
    canvas = Canvas(TEXTURE_SIZE, 671)
    paint_bark(canvas, (0.0, 0.0, 1.0, 0.45), colour(36, 28, 23), colour(13, 10, 9), cells=(4, 18), cracks=0.5)
    clay_rect = (0.25, 0.5, 0.75, 1.0)
    painter_rng = np.random.default_rng(672)
    seeds = np.column_stack(
        (
            painter_rng.uniform(clay_rect[0], clay_rect[2], 90),
            painter_rng.uniform(clay_rect[1], clay_rect[3], 90),
        )
    )
    brightness = painter_rng.uniform(0.93, 1.05, 90)
    clay = colour(238, 231, 216)
    crack = colour(152, 136, 120)
    sand = colour(204, 136, 92)
    middle = ((clay_rect[0] + clay_rect[2]) / 2, (clay_rect[1] + clay_rect[3]) / 2)
    half = ((clay_rect[2] - clay_rect[0]) / 2, (clay_rect[3] - clay_rect[1]) / 2)

    def pan(grid_u, grid_v, grain):
        nearest = np.full(grid_u.shape, np.inf)
        second = np.full(grid_u.shape, np.inf)
        owner = np.zeros(grid_u.shape, dtype=int)
        for index, (seed_u, seed_v) in enumerate(seeds):
            distance = np.hypot(grid_u - seed_u, grid_v - seed_v)
            closer = distance < nearest
            second = np.where(closer, nearest, np.minimum(second, distance))
            owner = np.where(closer, index, owner)
            nearest = np.where(closer, distance, nearest)
        line = np.clip(1 - (second - nearest) / 0.006, 0, 1)
        tint = clay * brightness[owner][..., None] * (0.94 + 0.1 * grain)[..., None]
        tint = tint * (1 - line[..., None]) + crack * line[..., None]
        reach = np.hypot((grid_u - middle[0]) / half[0], (grid_v - middle[1]) / half[1])
        rim = np.clip((reach - 0.62) / 0.38, 0, 1)[..., None] ** 1.5
        return tint * (1 - rim) + sand * (0.9 + 0.2 * grain)[..., None] * rim

    canvas.clip = (0.0, 0.45, 1.0, 1.0)
    canvas.fill((0.0, 0.45, 1.0, 1.0), lambda grid_u, grid_v, grain: sand * (0.9 + 0.2 * grain)[..., None])
    canvas.clip = clay_rect
    canvas.fill(clay_rect, pan)
    band = (0.06, 0.39)
    rng = np.random.default_rng(673)
    mesh = Mesh("deadvlei")
    segments = 22
    first = len(mesh.part("pan")["points"])
    mesh.fan("pan", (0.0, 0.0, 0.004), UP, 0.5, inset(clay_rect, EDGE), segments, 0.008)
    points = mesh.part("pan")["points"]
    for step in range(segments):
        angle = math.tau * step / segments
        stretch = 1 + 0.1 * math.sin(angle * 3 + 0.7) + 0.06 * math.sin(angle * 5 + 2.1) + rng.uniform(-0.04, 0.04)
        for ring in (1, 1 + segments):
            point = points[first + ring + step]
            points[first + ring + step] = np.array([point[0] * stretch, point[1] * stretch, point[2]])
    disc = np.array(points[first:])
    shift = (disc[:, :2].min(axis=0) + disc[:, :2].max(axis=0)) / 2
    for index in range(first, len(points)):
        points[index] = points[index] - np.array([shift[0], shift[1], 0.0])
    low = min(point[2] for point in points[first:])
    for index in range(first, len(points)):
        points[index] = points[index] - np.array([0.0, 0.0, low])

    def dead_tree(base, scale, depth, sides):
        def limb(origin, direction, length, radius, level):
            steps = 3 if level < 2 else 2
            spine = grow(rng, origin, direction, length, steps, pull=UP, pull_strength=0.25 - 0.3 * level, wander=0.22)
            mesh.tube("pan", spine, np.linspace(radius, radius * (0.55 if level < depth else 0.12), steps + 1), max(3, sides - 1 - level), band)
            if level == depth:
                return
            heading = unit(spine[-1] - spine[-2])
            hinge = random_perpendicular(rng, heading)
            children = 2 if level else 3
            for child in range(children):
                turn = rotate(rotate(heading, hinge, rng.uniform(0.5, 0.95)), heading, math.tau * child / children + rng.uniform(-0.4, 0.4))
                limb(along(spine, rng.uniform(0.8, 1.0)), turn, length * rng.uniform(0.6, 0.85), radius * 0.55, level + 1)

        trunk = grow(rng, base, unit(UP + np.array([0.14, 0.05, 0.0])), 0.36 * scale, 4, wander=0.07)
        mesh.tube("pan", trunk, np.array([0.062, 0.05, 0.044, 0.039, 0.035]) * scale, sides, band)
        top = unit(trunk[-1] - trunk[-2])
        hinge = random_perpendicular(rng, top)
        for child in range(3):
            turn = rotate(rotate(top, hinge, rng.uniform(0.55, 0.85)), top, math.tau * child / 3 + rng.uniform(-0.3, 0.3))
            limb(trunk[-1] - top * 0.02 * scale, turn, rng.uniform(0.3, 0.4) * scale, 0.03 * scale, 0)

    dead_tree((0.0, 0.0, 0.0), 0.58, 2, 5)
    dead_tree((0.24, -0.13, 0.0), 0.34, 1, 4)
    print("triangles", mesh.triangles())
    return plan([mesh], canvas, 2.4, set())


def hoodia():
    canvas = Canvas(TEXTURE_SIZE, 641)
    light = colour(150, 158, 124)
    dark = colour(92, 108, 86)
    thorn = colour(206, 190, 150)

    def ribs(grid_u, grid_v, grain):
        rib = np.abs(((grid_u * 12) % 1.0) * 2 - 1)
        tint = dark * (1 - rib[..., None]) + light * rib[..., None]
        spine = (np.abs(((grid_v * 26) % 1.0) - 0.5) < 0.1) & (rib > 0.8)
        tint = np.where(spine[..., None], thorn, tint)
        return tint * (0.86 + 0.28 * grain)[..., None]

    stem_cell = (0.0, 0.0, 1.0, 0.55)
    canvas.clip = stem_cell
    canvas.fill(stem_cell, ribs)
    painter = np.random.default_rng(642)
    blooms = [(0.0, 0.55, 0.5, 1.0), (0.5, 0.55, 1.0, 1.0)]
    petals = [colour(206, 150, 132), colour(190, 128, 116)]
    for cell, tone in zip(blooms, petals):
        box = inset(cell, EDGE)
        canvas.clip = box
        centre = np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2])
        radius = (box[3] - box[1]) * 0.47
        for petal in range(5):
            angle = math.tau * petal / 5 + painter.uniform(-0.1, 0.1)
            tip = centre + radius * np.array([math.cos(angle), math.sin(angle)])
            canvas.leaf(centre, tip, radius * 0.62, tone * painter.uniform(0.92, 1.08), belly=0.55, point=0.7, veins=5, vein_strength=0.06, rib=tone * 0.8)
        canvas.stroke(centre, centre + np.array([0.0005, 0.0]), radius * 0.16, radius * 0.16, colour(120, 60, 60))
    band = (EDGE, 0.55 - EDGE)
    sprites = [inset(cell, EDGE) for cell in blooms]
    rng = np.random.default_rng(71)
    mesh = Mesh("hoodia")
    stems = 13
    for index in range(stems):
        ring = math.sqrt((index + 0.4) / stems)
        azimuth = index * 2.399963 + rng.uniform(-0.3, 0.3)
        foot = np.array([math.cos(azimuth), math.sin(azimuth), 0.0]) * 0.36 * ring
        lean = unit(UP + np.array([math.cos(azimuth), math.sin(azimuth), 0.0]) * 0.32 * ring + rng.normal(size=3) * 0.05)
        height = rng.uniform(0.34, 0.62) * (1 - 0.3 * ring)
        girth = rng.uniform(0.034, 0.046)
        points = grow(rng, foot - UP * 0.02, lean, height, 3, pull=UP, pull_strength=0.4, wander=0.04)
        mesh.tube("plant", points, [girth, girth * 1.05, girth, girth * 0.82], 6, band)
        if rng.random() < 0.5:
            heading = unit(points[-1] - points[-2])
            spot = points[-1] - heading * height * rng.uniform(0.02, 0.2)
            out = unit(random_perpendicular(rng, heading) + heading * 0.4)
            mesh.fan("plant", spot + out * girth * 1.1, out, rng.uniform(0.045, 0.062), sprites[int(rng.integers(2))], 6, droop=-0.2, cup=0.15, spin=rng.uniform(0, math.tau))
    return plan([mesh], canvas, 1.5, {"plant"})


def devilthorn():
    canvas = Canvas(TEXTURE_SIZE, 651)
    painter = np.random.default_rng(652)
    cells = [(0.0, 0.0, 0.5, 0.5), (0.5, 0.0, 1.0, 0.5), (0.0, 0.5, 0.5, 1.0), (0.5, 0.5, 1.0, 1.0)]
    greens = [colour(110, 140, 76), colour(128, 152, 84), colour(96, 128, 72)]
    for cell in cells:
        box = inset(cell, EDGE)
        canvas.clip = box
        centre = np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2])
        reach = (box[2] - box[0]) * 0.48
        runners = int(painter.integers(5, 8))
        for runner in range(runners):
            angle = math.tau * (runner + painter.uniform(-0.25, 0.25)) / runners
            length = reach * painter.uniform(0.6, 1.0)
            heading = np.array([math.cos(angle), math.sin(angle)])
            side = np.array([-heading[1], heading[0]])
            canvas.stroke(centre, centre + heading * length, reach * 0.012, reach * 0.006, colour(120, 110, 70))
            pairs = 6
            for pair in range(pairs):
                spot = centre + heading * length * (pair + 1) / (pairs + 0.5)
                for sign in (-1, 1):
                    tip = spot + (side * sign + heading * 0.35) * reach * painter.uniform(0.1, 0.16)
                    canvas.leaf(spot, tip, reach * 0.04, greens[int(painter.integers(3))] * painter.uniform(0.9, 1.1), belly=0.5, point=0.8, veins=0, vein_strength=0)
            for _ in range(int(painter.integers(1, 4))):
                spot = centre + heading * length * painter.uniform(0.25, 1.0) + side * reach * painter.uniform(-0.08, 0.08)
                size = reach * painter.uniform(0.07, 0.1)
                yellow = colour(248, 214, 60) * painter.uniform(0.92, 1.06)
                for petal in range(5):
                    turn = math.tau * petal / 5 + angle
                    canvas.leaf(spot, spot + size * np.array([math.cos(turn), math.sin(turn)]), size * 0.5, yellow, belly=0.6, point=0.6, veins=0, vein_strength=0)
                canvas.stroke(spot, spot + np.array([0.0004, 0.0]), size * 0.2, size * 0.2, colour(214, 150, 40))
    sprites = [inset(cell, EDGE / 2) for cell in cells]
    rng = np.random.default_rng(73)
    mesh = Mesh("devilthorn")
    mats = 6
    for index in range(mats):
        ring = math.sqrt(index / mats)
        azimuth = index * 2.399963
        centre = np.array([math.cos(azimuth), math.sin(azimuth), 0.0]) * 0.33 * ring + UP * (0.085 + 0.008 * index)
        normal = unit(UP + rng.normal(size=3) * 0.09)
        mesh.fan("mat", centre, normal, rng.uniform(0.2, 0.3), sprites[index % 4], 6, droop=0.2, cup=0.02, spin=rng.uniform(0, math.tau))
    return plan([mesh], canvas, 1.6, {"mat"})


def kokerboom():
    canvas = Canvas(TEXTURE_SIZE, 661)
    paint_bark(canvas, (0.0, 0.0, 1.0, 0.4), colour(206, 170, 104), colour(140, 102, 60), cells=(4, 10), cracks=0.34)
    paint_bark(canvas, (0.0, 0.4, 1.0, 0.6), colour(214, 204, 180), colour(176, 164, 142), cells=(3, 8))
    base_tone = colour(98, 134, 114)
    tip_tone = colour(160, 156, 96)

    def blades(grid_u, grid_v, grain):
        rise = np.clip((grid_v - 0.6) / 0.4, 0, 1)[..., None]
        strip = (grid_u * 4) % 1.0
        channel = (0.86 + 0.2 * np.abs(strip * 2 - 1))[..., None]
        tint = base_tone * (1 - rise**1.6) + tip_tone * rise**1.6
        return tint * channel * (0.9 + 0.2 * grain)[..., None]

    canvas.clip = (0.0, 0.6, 1.0, 1.0)
    canvas.fill((0.0, 0.6, 1.0, 1.0), blades)
    trunk_band = (EDGE, 0.4 - EDGE)
    limb_band = (0.4 + EDGE, 0.6 - EDGE)
    blade_rects = [(index * 0.25 + EDGE, 0.6 + EDGE, (index + 1) * 0.25 - EDGE, 1.0 - EDGE) for index in range(4)]
    rng = np.random.default_rng(79)
    mesh = Mesh("kokerboom")

    def rosette(tip, axis):
        count = 10
        for index in range(count):
            part = (index + 0.5) / count
            spoke = rotate(perpendicular(axis), axis, index * 2.399963 + rng.uniform(-0.2, 0.2))
            direction = rotate(axis, spoke, 0.25 + 1.15 * part)
            length = (0.25 - 0.06 * part) * rng.uniform(0.85, 1.15)
            spine = grow(rng, tip + direction * 0.008, direction, length, 2, pull=axis, pull_strength=0.4)
            width = 0.031 * rng.uniform(0.85, 1.15)
            mesh.strip("tree", spine, unit(np.cross(direction, axis)), [width, width * 0.8, width * 0.08], blade_rects[int(rng.integers(4))], fold=0.4, columns=1)

    def limb(origin, direction, length, radius, level):
        points = grow(rng, origin, direction, length, 2, pull=UP, pull_strength=0.45, wander=0.05)
        mesh.tube("tree", points, np.linspace(radius, radius * 0.74, 3), 5 if level < 3 else 4, limb_band)
        heading = unit(points[-1] - points[-2])
        if level == 3:
            rosette(points[-1], heading)
            return
        hinge = random_perpendicular(rng, heading)
        spread = rng.uniform(0.48, 0.7)
        for child in range(2):
            turn = rotate(rotate(heading, hinge, spread), heading, math.tau * child / 2 + rng.uniform(-0.3, 0.3))
            limb(points[-1], turn, length * rng.uniform(0.74, 0.9), radius * 0.76, level + 1)

    trunk = grow(rng, (0.0, 0.0, 0.0), UP, 0.8, 4, wander=0.03)
    mesh.tube("tree", trunk, [0.135, 0.112, 0.1, 0.092, 0.088], 8, trunk_band)
    top = unit(trunk[-1] - trunk[-2])
    hinge = random_perpendicular(rng, top)
    for child in range(3):
        turn = rotate(rotate(top, hinge, 0.62), top, math.tau * child / 3 + rng.uniform(-0.2, 0.2))
        limb(trunk[-1] - top * 0.03, turn, 0.34, 0.062, 1)
    return plan([mesh], canvas, 2.1, set())


def dollarbush():
    canvas = Canvas(TEXTURE_SIZE, 671)
    painter = np.random.default_rng(672)
    tones = [colour(128, 150, 112), colour(146, 164, 120), colour(112, 138, 108), colour(160, 168, 118)]
    cells = sprite_grid(2, 2, 0.0)
    for index, cell in enumerate(cells):
        paint_sprig(canvas, inset(cell, EDGE), painter, tones[index], colour(150, 132, 108), int(painter.integers(9, 13)), 0.07, 0.42, belly=0.5, point=0.55, veins=0, shoots=3)
    sprites = [inset(cell, EDGE / 2) for cell in cells]
    rng = np.random.default_rng(83)
    mesh = Mesh("dollarbush")
    sprigs = 22
    for index in range(sprigs):
        ring = math.sqrt((index + 0.5) / sprigs)
        azimuth = index * 2.399963 + rng.uniform(-0.3, 0.3)
        outward = np.array([math.cos(azimuth), math.sin(azimuth), 0.0])
        direction = unit(UP * (1.15 - 0.85 * ring) + outward * (0.25 + 0.9 * ring))
        base = outward * 0.16 * ring + UP * 0.01
        size = rng.uniform(0.34, 0.46) * (1 - 0.15 * ring)
        mesh.card("bush", rng, base, direction, size, size * 0.9, sprites[int(rng.integers(4))], roll=rng.uniform(-1.4, 1.4), droop=rng.uniform(0.15, 0.5), rows=2)
    return plan([mesh], canvas, 1.7, {"bush"})


def windpump():
    canvas = Canvas(TEXTURE_SIZE, 681)
    steel = (0.0, 0.0, 0.5, 0.5)
    paint_bark(canvas, steel, colour(176, 180, 182), colour(120, 124, 126), cells=(3, 14))

    def corrugated(grid_u, grid_v, grain):
        rib = 0.5 + 0.5 * np.sin(grid_u * math.tau * 44)
        streak = np.clip(1.05 - (grid_v - 0.5) * 0.5, 0, 1.2)
        tint = colour(150, 152, 150) * (0.74 + 0.36 * rib)[..., None]
        rust = np.clip((grain - 0.62) * 4, 0, 1)[..., None]
        return (tint * (1 - rust) + colour(138, 92, 62) * rust) * streak[..., None]

    tank = (0.5, 0.0, 1.0, 0.5)
    canvas.clip = tank
    canvas.fill(tank, corrugated)
    water = (0.0, 0.5, 0.5, 1.0)
    canvas.clip = water
    canvas.fill(water, lambda grid_u, grid_v, grain: colour(58, 84, 78) * (0.85 + 0.3 * grain)[..., None])
    blade = (0.5, 0.5, 1.0, 1.0)
    paint_bark(canvas, blade, colour(206, 208, 206), colour(160, 164, 166), cells=(2, 6))
    low_half = (EDGE, 0.5 - EDGE)
    high_half = (0.5 + EDGE, 1.0 - EDGE)
    water_rect = inset(water, EDGE * 2)
    blade_rect = inset(blade, EDGE * 2)
    mesh = Mesh("windpump")
    height = 1.3
    foot = 0.2
    head = 0.035
    centre = np.array([0.36, 0.0, 0.0])

    def corner(index, level):
        reach = foot + (head - foot) * level
        angle = math.pi / 4 + index * math.pi / 2
        return centre + np.array([math.cos(angle) * reach, math.sin(angle) * reach, height * level])

    def bar(start, end, girth):
        mesh.tube("pump", np.array([start, end]), [girth, girth], 3, low_half, closed_tip=False, wrap=low_half)

    levels = [0.0, 0.3, 0.56, 0.78, 0.94]
    for index in range(4):
        bar(corner(index, -0.02), corner(index, 0.94), 0.011)
        for low, high in zip(levels[:-1], levels[1:]):
            bar(corner(index, high), corner((index + 1) % 4, high), 0.006)
            bar(corner(index, low), corner((index + 1) % 4, high), 0.005)
    hub = centre + np.array([0.0, 0.0, height])
    axle = unit(np.array([0.25, 1.0, 0.0]))
    bar(centre + np.array([0.0, 0.0, height * 0.9]), hub, 0.012)
    front = hub + axle * 0.07
    bar(hub - axle * 0.3, front, 0.008)
    side = unit(np.cross(axle, UP))
    blades = 14
    for index in range(blades):
        angle = math.tau * index / blades
        spoke = math.cos(angle) * side + math.sin(angle) * UP
        across = np.cross(axle, spoke)
        tilt = unit(across + axle * 0.45)
        inner = front + spoke * 0.06
        outer = front + spoke * 0.26
        mesh.strip("pump", np.array([inner, outer]), tilt, [0.012, 0.045], blade_rect)
    ring = np.array([front + (math.cos(math.tau * step / 10) * side + math.sin(math.tau * step / 10) * UP) * 0.2 for step in range(11)])
    mesh.tube("pump", ring, [0.004] * 11, 3, low_half, closed_tip=False, wrap=low_half)
    tail = hub - axle * 0.3
    mesh.strip("pump", np.array([tail + axle * 0.02, tail - axle * 0.16]), UP, [0.03, 0.085], blade_rect)
    pond = np.array([-0.2, 0.0, 0.0])
    radius = 0.34
    wall = np.array([pond + np.array([0.0, 0.0, -0.04]), pond + np.array([0.0, 0.0, 0.2])])
    mesh.tube("pump", wall, [radius, radius], 14, low_half, closed_tip=False, wrap=high_half)
    mesh.fan("pump", pond + np.array([0.0, 0.0, 0.17]), UP, radius, water_rect, 14, droop=0.0)
    bar(centre + np.array([0.0, 0.0, 0.03]), pond + np.array([radius * 0.9, 0.0, 0.21]), 0.007)
    return plan([mesh], canvas, 1.2, set())


DOLERITE = {
    "seed": 211,
    "extent": (0.5, 0.44, 0.46),
    "lumps": 0.34,
    "cuts": 7,
    "bias": (1.0, 1.0, 0.8),
    "depth": (0.7, 0.9),
    "strata": 0.0,
    "top": None,
}
COBBLE = {
    "seed": 223,
    "extent": (0.5, 0.42, 0.36),
    "lumps": 0.26,
    "cuts": 5,
    "bias": (1.0, 1.0, 0.6),
    "depth": (0.74, 0.92),
    "strata": 0.0,
    "top": None,
}
FLAG = {
    "seed": 227,
    "extent": (0.5, 0.38, 0.26),
    "lumps": 0.3,
    "cuts": 8,
    "bias": (1.0, 1.0, 0.1),
    "depth": (0.66, 0.9),
    "strata": 0.03,
    "top": 0.6,
}
PILE = [
    (0.0, 0.0, 0.0, 0.56, 0.3, 233),
    (0.36, 0.1, 0.0, 0.46, 1.4, 239),
    (-0.3, 0.22, 0.0, 0.48, 2.6, 241),
    (-0.14, -0.34, 0.0, 0.44, 4.0, 251),
    (0.26, -0.3, 0.02, 0.36, 5.1, 257),
    (0.08, 0.06, 0.34, 0.44, 0.9, 263),
    (-0.2, -0.02, 0.36, 0.36, 3.3, 269),
    (0.02, 0.0, 0.62, 0.32, 2.0, 271),
]


def boulder(spec, subdivisions):
    directions, faces = sculpt.icosphere(subdivisions)
    return sculpt.rock_surface(directions, spec), faces


def sculpted(name, stem, points, faces, triangles):
    high = blend.mesh_object("source", points, faces)
    high.data.materials.append(sculpt.rock_material())
    low = sculpt.reduce(points, faces, name, triangles)
    sculpt.finish(high, low, stem, 1.0, "rock")
    return []


def single(name, spec, triangles):
    def build(stem):
        points, faces = boulder(spec, 6)
        return sculpted(name, stem, points, faces, triangles)

    return build


def kopje(stem):
    points = []
    faces = []
    for x, y, z, size, turn, seed in PILE:
        shell, shell_faces = boulder({**DOLERITE, "seed": seed, "lumps": 0.3, "cuts": 6}, 5)
        spun = shell.copy()
        spun[:, 0] = shell[:, 0] * math.cos(turn) - shell[:, 1] * math.sin(turn)
        spun[:, 1] = shell[:, 0] * math.sin(turn) + shell[:, 1] * math.cos(turn)
        offset = sum(len(part) for part in points)
        points.append(spun * size + np.array([x, y, z]))
        faces.extend(tuple(index + offset for index in face) for face in shell_faces)
    stacked = np.concatenate(points)
    span = max(np.ptp(stacked[:, 0]), np.ptp(stacked[:, 1]))
    stacked[:, :2] -= (stacked[:, :2].max(axis=0) + stacked[:, :2].min(axis=0)) / 2
    return sculpted("kopje", stem, stacked / span, faces, 1000)


SCULPTS = {
    "dolerite": single("dolerite", DOLERITE, 420),
    "cobble": single("cobble", COBBLE, 240),
    "flagstone": single("flagstone", FLAG, 240),
    "kopje": kopje,
}

BUILDERS = {
    "tussock": tussock,
    "welwitschia": welwitschia,
    "snag": snag,
    "deadvlei": deadvlei,
    "hoodia": hoodia,
    "devilthorn": devilthorn,
    "kokerboom": kokerboom,
    "dollarbush": dollarbush,
    "windpump": windpump,
}
