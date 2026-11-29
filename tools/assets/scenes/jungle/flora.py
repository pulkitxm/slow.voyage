import math

import numpy as np

from meshkit import UP, Mesh, along, grow, inset, random_perpendicular, rotate, spherical, unit
from paint import Canvas, colour
from plants import EDGE, TEXTURE_SIZE, paint_bark, paint_palmate, plan


def calathea():
    canvas = Canvas(TEXTURE_SIZE, 301)
    painter = np.random.default_rng(302)
    cells = [(0.0, 0.5, 0.5, 1.0), (0.5, 0.5, 1.0, 1.0), (0.0, 0.0, 0.5, 0.5)]
    darks = [colour(36, 94, 52), colour(44, 104, 54), colour(32, 84, 56)]
    pales = [colour(138, 178, 130), colour(150, 186, 132), colour(128, 170, 132)]
    for cell, dark, pale in zip(cells, darks, pales):
        box = inset(cell, EDGE)
        canvas.clip = box
        middle = (box[0] + box[2]) / 2
        canvas.leaf(
            (middle, box[1] + 0.002),
            (middle + painter.uniform(-0.01, 0.01), box[3] - 0.002),
            (box[2] - box[0]) * 0.46,
            dark,
            belly=0.48,
            point=0.52,
            veins=10,
            vein_strength=0.05,
            stripe=pale,
            stripe_count=int(painter.integers(7, 10)),
            rib=colour(196, 216, 160),
        )
    stem_cell = (0.5, 0.0, 1.0, 0.5)
    paint_bark(canvas, stem_cell, colour(104, 136, 68), colour(72, 104, 54), cells=(2, 8))
    sprites = [inset(cell, EDGE / 2) for cell in cells]
    rng = np.random.default_rng(41)
    mesh = Mesh("calathea")
    leaves = 17
    for index in range(leaves):
        ring = (index + 0.5) / leaves
        azimuth = index * 2.399963 + rng.uniform(-0.3, 0.3)
        elevation = math.radians(82 - 45 * ring + rng.uniform(-6, 6))
        stalk_length = (0.16 + 0.2 * ring) * rng.uniform(0.85, 1.15)
        direction = spherical(azimuth, elevation)
        base = np.array([direction[0], direction[1], 0.0]) * 0.03
        stalk = grow(rng, base, direction, stalk_length, 4, pull=-UP, pull_strength=0.35)
        mesh.tube("plant", stalk, np.linspace(0.008, 0.005, 5), 3, (0.06, 0.44), closed_tip=False, wrap=(0.56, 0.94))
        heading = unit(stalk[-1] - stalk[-2])
        outward = unit(np.array([math.cos(azimuth), math.sin(azimuth), 0.0]))
        blade = unit(heading * 0.45 + outward * 0.8 + UP * rng.uniform(0.0, 0.5))
        size = (0.2 + 0.1 * ring) * rng.uniform(0.85, 1.15)
        mesh.card(
            "plant",
            rng,
            stalk[-1],
            blade,
            size,
            size * 0.92,
            sprites[int(rng.integers(3))],
            roll=rng.uniform(-0.35, 0.35),
            droop=rng.uniform(0.5, 1.1),
            rows=4,
            fold=0.14,
            columns=2,
        )
    return plan([mesh], canvas, 1.8, {"plant"})


def pachira():
    canvas = Canvas(TEXTURE_SIZE, 401)
    painter = np.random.default_rng(402)
    paint_bark(canvas, (0.0, 0.0, 1.0, 0.19), colour(124, 116, 92), colour(78, 74, 58), cells=(6, 10))
    paint_bark(canvas, (0.0, 0.19, 1.0, 0.25), colour(96, 128, 62), colour(70, 100, 50), cells=(1, 12))
    large = [(0.0, 0.25, 0.5, 0.75), (0.5, 0.25, 1.0, 0.75)]
    small = [(index * 0.25, 0.75, (index + 1) * 0.25, 1.0) for index in range(4)]
    tones = [colour(50, 104, 50), colour(62, 116, 54), colour(56, 110, 48), colour(80, 130, 58), colour(54, 106, 54), colour(72, 124, 54)]
    for cell, tone in zip(large + small, tones):
        paint_palmate(canvas, inset(cell, EDGE), painter, tone, int(painter.integers(6, 8)))
    trunk_band = (EDGE, 0.19 - EDGE)
    stalk_band = (0.19 + EDGE, 0.25 - EDGE)
    rng = np.random.default_rng(43)
    mesh = Mesh("pachira")
    trunk = grow(rng, (0.0, 0.0, 0.0), UP, 0.82, 7, wander=0.035)
    mesh.tube("bark", trunk, [0.066, 0.074, 0.06, 0.05, 0.044, 0.04, 0.035, 0.03], 8, trunk_band)

    def leaf(origin, direction, scale):
        length = rng.uniform(0.1, 0.18) * scale
        stalk = grow(rng, origin, direction, length, 2, pull=-UP, pull_strength=0.25)
        mesh.tube("bark", stalk, [0.0045, 0.004, 0.0035], 3, stalk_band, closed_tip=False)
        heading = unit(stalk[-1] - stalk[-2])
        radius = rng.uniform(0.14, 0.2) * scale
        rect = large[int(rng.integers(2))] if scale > 0.8 else small[int(rng.integers(4))]
        mesh.fan("leaves", stalk[-1], unit(UP * 0.9 + heading * 0.55), radius, inset(rect, EDGE / 2), 10, droop=rng.uniform(0.15, 0.4), cup=0.08, spin=rng.uniform(0, math.tau))

    def limb(origin, direction, length):
        points = grow(rng, origin, direction, length, 4, pull=UP, pull_strength=0.5, wander=0.06)
        mesh.tube("bark", points, np.linspace(0.02, 0.01, 5), 5, trunk_band)
        heading = unit(points[-1] - points[-2])
        for _ in range(5):
            spot = along(points, rng.uniform(0.45, 1.0))
            turn = unit(rotate(heading, random_perpendicular(rng, heading), rng.uniform(0.5, 1.2)) + UP * 0.35)
            leaf(spot, turn, 1.0)
        leaf(points[-1], unit(heading + UP * 0.4), 1.0)
        for _ in range(2):
            leaf(points[-1], unit(heading + rng.normal(size=3) * 0.5 + UP * 0.6), 0.6)

    crown = 5
    for index in range(crown):
        azimuth = math.tau * (index + rng.uniform(-0.25, 0.25)) / crown
        limb(trunk[-1], spherical(azimuth, math.radians(rng.uniform(25, 60))), rng.uniform(0.28, 0.42))
    for index in range(2):
        azimuth = rng.uniform(0, math.tau)
        limb(along(trunk, rng.uniform(0.6, 0.85)), spherical(azimuth, math.radians(rng.uniform(25, 45))), rng.uniform(0.22, 0.32))
    for _ in range(4):
        leaf(trunk[-1], unit(UP + rng.normal(size=3) * 0.5), 1.0)
    return plan([mesh], canvas, 1.4, {"leaves"})


BUILDERS = {
    "calathea": calathea,
    "pachira": pachira,
}
