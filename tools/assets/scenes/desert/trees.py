THORN_GREENS = ((0.07, 0.061, 0.0005), (0.13, 0.115, 0.0009))
DRY_THORN_GREENS = ((0.085, 0.068, 0.0006), (0.15, 0.12, 0.001))
BOSCIA_GREENS = ((0.045, 0.04, 0.0003), (0.085, 0.076, 0.0006))
DRY_BOSCIA_GREENS = ((0.06, 0.05, 0.0004), (0.105, 0.087, 0.0007))
MILKBUSH_GREENS = ((0.085, 0.077, 0.0006), (0.14, 0.127, 0.001))
DRY_MILKBUSH_GREENS = ((0.1, 0.083, 0.0007), (0.16, 0.133, 0.0011))
SALTBUSH_GREENS = ((0.1, 0.09, 0.0008), (0.16, 0.144, 0.0012))
DRY_SALTBUSH_GREENS = ((0.115, 0.098, 0.0009), (0.18, 0.153, 0.0014))
TRUNK_FLARE = (1.7, 1.4, 1.2, 1.1, 1.04)
SHRUB_FLARE = (1.25, 1.1)


def camelthorn(seed, leaves, greens, attractors):
    return {
        "kind": "broadleaf",
        "bare": False,
        "seed": seed,
        "top": 0.75,
        "half_width": 0.488,
        "step": 0.022,
        "stems": [((0.0, 0.0, -0.03), (0.0, 0.0, 1.0), 0.31)],
        "wander": 0.02,
        "lobes": [
            {"centre": (0.0, 0.0, 0.6), "radii": (0.56, 0.5, 0.13), "weight": 5, "floor": -0.55, "shell": 0.7},
            {"centre": (-0.36, 0.04, 0.6), "radii": (0.22, 0.22, 0.1), "weight": 1.4},
            {"centre": (0.38, -0.04, 0.63), "radii": (0.22, 0.22, 0.1), "weight": 1.4},
            {"centre": (0.04, 0.12, 0.69), "radii": (0.3, 0.26, 0.07), "weight": 1.2},
        ],
        "attractors": attractors,
        "influence": 0.31,
        "kill": 0.045,
        "lift": 0.03,
        "twigs": (2, 4),
        "twig_length": 0.045,
        "tip": 0.0017,
        "girth": 0.066,
        "flare": TRUNK_FLARE,
        "leaf_limit": 0.0023,
        "leaves": leaves,
        "scatter": 0.012,
        "leaf": 0.0125,
        "slim": 0.5,
        "droop": 0.1,
        "depth_shade": 0.42,
        "bark": 0.6,
        "greens": greens,
    }


def shepherd(seed, leaves, greens):
    return {
        "kind": "broadleaf",
        "bare": False,
        "seed": seed,
        "top": 0.8,
        "half_width": 0.41,
        "step": 0.022,
        "stems": [((0.0, 0.0, -0.03), (0.0, 0.0, 1.0), 0.46)],
        "wander": 0.02,
        "lobes": [
            {"centre": (0.0, 0.0, 0.62), "radii": (0.4, 0.38, 0.2), "weight": 5, "floor": -0.45},
            {"centre": (-0.2, 0.0, 0.58), "radii": (0.2, 0.2, 0.14), "weight": 1.2, "floor": -0.4},
            {"centre": (0.22, 0.05, 0.6), "radii": (0.2, 0.2, 0.14), "weight": 1.2, "floor": -0.4},
            {"centre": (0.02, -0.04, 0.76), "radii": (0.24, 0.22, 0.09), "weight": 1.1},
        ],
        "attractors": 1200,
        "influence": 0.21,
        "kill": 0.04,
        "lift": 0.1,
        "twigs": (3, 5),
        "twig_length": 0.045,
        "tip": 0.0016,
        "girth": 0.062,
        "flare": TRUNK_FLARE,
        "leaf_limit": 0.0022,
        "leaves": leaves,
        "scatter": 0.01,
        "leaf": 0.0155,
        "slim": 0.42,
        "droop": 0.15,
        "bark": 5.2,
        "greens": greens,
    }


def milkbush(seed, leaves, greens):
    return {
        "kind": "broadleaf",
        "bare": False,
        "seed": seed,
        "top": 0.93,
        "half_width": 0.4,
        "step": 0.024,
        "stems": [
            ((0.0, 0.0, -0.03), (0.04, 0.0, 1.0), 0.3),
            ((-0.02, 0.01, -0.03), (-0.32, 0.12, 1.0), 0.3),
            ((0.02, -0.01, -0.03), (0.34, -0.14, 1.0), 0.3),
            ((0.0, 0.02, -0.03), (-0.14, 0.34, 1.0), 0.28),
            ((0.0, -0.02, -0.03), (0.16, -0.34, 1.0), 0.28),
            ((-0.02, -0.02, -0.03), (-0.56, -0.1, 1.0), 0.26),
            ((0.02, 0.02, -0.03), (0.58, 0.12, 1.0), 0.26),
        ],
        "wander": 0.03,
        "lobes": [
            {"centre": (0.0, 0.0, 0.5), "radii": (0.4, 0.38, 0.44), "weight": 5, "floor": -0.9, "shell": 0.6},
        ],
        "attractors": 520,
        "influence": 0.2,
        "kill": 0.06,
        "lift": 0.7,
        "twigs": (2, 3),
        "twig_length": 0.09,
        "tip": 0.0026,
        "girth": 0.012,
        "flare": SHRUB_FLARE,
        "leaf_limit": 0.0034,
        "leaves": leaves,
        "scatter": 0.006,
        "leaf": 0.044,
        "slim": 0.11,
        "droop": -0.9,
        "depth_shade": 0.55,
        "bark": 1.6,
        "greens": greens,
    }


def saltbush(seed, leaves, greens):
    return {
        "kind": "broadleaf",
        "bare": False,
        "seed": seed,
        "top": 0.78,
        "half_width": 0.45,
        "step": 0.024,
        "stems": [
            ((0.0, 0.0, -0.03), (-0.1, 0.0, 1.0), 0.16),
            ((-0.03, 0.0, -0.03), (-0.7, 0.1, 1.0), 0.2),
            ((0.03, 0.0, -0.03), (0.75, -0.1, 1.0), 0.2),
            ((0.0, 0.03, -0.03), (0.2, 0.7, 1.0), 0.18),
            ((0.0, -0.03, -0.03), (-0.2, -0.7, 1.0), 0.18),
            ((0.02, 0.02, -0.03), (0.4, 0.3, 1.0), 0.18),
        ],
        "wander": 0.11,
        "lobes": [
            {"centre": (0.0, 0.0, 0.4), "radii": (0.47, 0.42, 0.32), "weight": 5, "floor": -0.85},
            {"centre": (0.22, 0.0, 0.56), "radii": (0.18, 0.18, 0.14), "weight": 1},
            {"centre": (-0.26, 0.0, 0.5), "radii": (0.18, 0.18, 0.14), "weight": 1},
        ],
        "attractors": 800,
        "influence": 0.17,
        "kill": 0.045,
        "lift": 0.08,
        "twigs": (3, 4),
        "twig_length": 0.055,
        "tip": 0.0022,
        "girth": 0.013,
        "flare": SHRUB_FLARE,
        "leaf_limit": 0.003,
        "leaves": leaves,
        "scatter": 0.012,
        "leaf": 0.02,
        "slim": 0.8,
        "droop": 0.05,
        "bark": 2.2,
        "greens": greens,
    }


SPECIES = {
    "camelthorn": camelthorn(211, 11, THORN_GREENS, 950),
    "camelthorn-dry": camelthorn(211, 5, DRY_THORN_GREENS, 950),
    "shepherd": shepherd(223, 17, BOSCIA_GREENS),
    "shepherd-dry": shepherd(223, 11, DRY_BOSCIA_GREENS),
    "milkbush": milkbush(227, 10, MILKBUSH_GREENS),
    "milkbush-dry": milkbush(227, 7, DRY_MILKBUSH_GREENS),
    "saltbush": saltbush(229, 13, SALTBUSH_GREENS),
    "saltbush-dry": saltbush(229, 6, DRY_SALTBUSH_GREENS),
}
