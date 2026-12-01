import scene

scene.BARK_COLOUR = (0.066, 0.062, 0.046)
MOSS_COLOUR = (0.036, 0.052, 0.016, 1)
MOSS = {0.45: 0.5, 0.6: 0.8}
stock_bark = scene.bark_material


def mossy_bark(depth):
    material = stock_bark(depth)
    cover = MOSS.get(depth, 0)
    if not cover:
        return material
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    ramp = next(node for node in nodes if node.type == "VALTORGB")
    surface = next(node for node in nodes if node.type == "BSDF_DIFFUSE")
    geometry = nodes.new("ShaderNodeNewGeometry")
    upward = nodes.new("ShaderNodeSeparateXYZ")
    patches = nodes.new("ShaderNodeTexNoise")
    patches.inputs["Scale"].default_value = 14.0
    patches.inputs["Detail"].default_value = 4
    lean = nodes.new("ShaderNodeMath")
    lean.operation = "MULTIPLY_ADD"
    lean.inputs[1].default_value = 0.45
    amount = nodes.new("ShaderNodeMath")
    amount.operation = "ADD"
    amount.inputs[1].default_value = cover - 1.0
    edge = nodes.new("ShaderNodeMapRange")
    edge.inputs["From Min"].default_value = 0.38
    edge.inputs["From Max"].default_value = 0.52
    blend = nodes.new("ShaderNodeMix")
    blend.data_type = "RGBA"
    blend.inputs["B"].default_value = MOSS_COLOUR
    links.new(geometry.outputs["Normal"], upward.inputs["Vector"])
    links.new(upward.outputs["Z"], lean.inputs[0])
    links.new(patches.outputs["Fac"], lean.inputs[2])
    links.new(lean.outputs["Value"], amount.inputs[0])
    links.new(amount.outputs["Value"], edge.inputs["Value"])
    links.new(edge.outputs["Result"], blend.inputs["Factor"])
    links.new(ramp.outputs["Color"], blend.inputs["A"])
    links.new(blend.outputs["Result"], surface.inputs["Color"])
    return material


scene.bark_material = mossy_bark

HEMLOCK_GREENS = ((0.02, 0.046, 0.026), (0.04, 0.074, 0.04))
MAPLE_GREENS = ((0.038, 0.078, 0.03), (0.066, 0.106, 0.04))
ALDER_GREENS = ((0.042, 0.08, 0.028), (0.074, 0.108, 0.036))
SALAL_GREENS = ((0.026, 0.06, 0.024), (0.05, 0.088, 0.032))
BERRY_GREENS = ((0.044, 0.084, 0.03), (0.074, 0.112, 0.04))
TRUNK_FLARE = (2.3, 1.75, 1.4, 1.18, 1.06)
SHRUB_FLARE = (1.25, 1.1)

SPECIES = {
    "hemlock": {
        "kind": "conifer",
        "bare": False,
        "seed": 307,
        "top": 0.985,
        "half_width": 0.36,
        "step": 0.022,
        "whorls": 24,
        "boughs": 5,
        "skirt": 0.28,
        "reach": 0.36,
        "sag": 0.82,
        "depth_shade": 0.3,
        "bark": 0.45,
        "tip": 0.0016,
        "girth": 0.036,
        "flare": TRUNK_FLARE,
        "leaf_limit": 0.009,
        "leaves": 26,
        "scatter": 0.006,
        "leaf": 0.015,
        "slim": 0.22,
        "droop": 0.5,
        "greens": HEMLOCK_GREENS,
    },
    "maple": {
        "kind": "broadleaf",
        "bare": True,
        "seed": 331,
        "top": 0.9,
        "half_width": 0.47,
        "step": 0.022,
        "stems": [((0.0, 0.0, -0.03), (0.05, 0.0, 1.0), 0.42)],
        "wander": 0.03,
        "lobes": [
            {"centre": (0.0, 0.0, 0.62), "radii": (0.48, 0.4, 0.26), "weight": 5, "floor": -0.6},
            {"centre": (-0.32, 0.04, 0.52), "radii": (0.2, 0.2, 0.17), "weight": 1.3},
            {"centre": (0.34, -0.04, 0.58), "radii": (0.2, 0.2, 0.17), "weight": 1.3},
            {"centre": (0.06, 0.08, 0.8), "radii": (0.24, 0.2, 0.12), "weight": 1.1},
        ],
        "attractors": 1100,
        "influence": 0.17,
        "kill": 0.04,
        "lift": 0.1,
        "twigs": (3, 5),
        "twig_length": 0.05,
        "tip": 0.0018,
        "girth": 0.046,
        "flare": TRUNK_FLARE,
        "bark": 0.6,
        "leaf_limit": 0.0024,
        "leaves": 13,
        "scatter": 0.012,
        "leaf": 0.017,
        "slim": 0.8,
        "droop": 0.3,
        "greens": MAPLE_GREENS,
    },
    "maple-tall": {
        "kind": "broadleaf",
        "bare": True,
        "seed": 347,
        "top": 0.97,
        "half_width": 0.43,
        "step": 0.022,
        "stems": [((0.0, 0.0, -0.03), (0.04, 0.0, 1.0), 0.46)],
        "wander": 0.04,
        "lobes": [
            {"centre": (0.0, 0.0, 0.7), "radii": (0.4, 0.34, 0.26), "weight": 5, "floor": -0.6},
            {"centre": (-0.26, 0.04, 0.6), "radii": (0.18, 0.18, 0.15), "weight": 1.2},
            {"centre": (0.28, -0.04, 0.66), "radii": (0.18, 0.18, 0.15), "weight": 1.2},
            {"centre": (0.0, 0.06, 0.9), "radii": (0.2, 0.18, 0.1), "weight": 1.0},
        ],
        "attractors": 1100,
        "influence": 0.16,
        "kill": 0.04,
        "lift": 0.14,
        "twigs": (3, 5),
        "twig_length": 0.05,
        "tip": 0.0017,
        "girth": 0.044,
        "flare": TRUNK_FLARE,
        "bark": 0.6,
        "leaf_limit": 0.0024,
        "leaves": 13,
        "scatter": 0.012,
        "leaf": 0.0165,
        "slim": 0.8,
        "droop": 0.3,
        "greens": MAPLE_GREENS,
    },
    "alder": {
        "kind": "broadleaf",
        "bare": True,
        "seed": 359,
        "top": 0.96,
        "half_width": 0.22,
        "step": 0.02,
        "stems": [((0.0, 0.0, -0.03), (0.0, 0.0, 1.0), 0.58)],
        "wander": 0.016,
        "lobes": [
            {"centre": (0.0, 0.0, 0.62), "radii": (0.19, 0.18, 0.34), "weight": 5, "shell": 0.6},
            {"centre": (0.0, 0.0, 0.86), "radii": (0.11, 0.11, 0.12), "weight": 1.4},
        ],
        "attractors": 800,
        "influence": 0.13,
        "kill": 0.035,
        "lift": 0.4,
        "twigs": (3, 4),
        "twig_length": 0.045,
        "tip": 0.0016,
        "girth": 0.026,
        "flare": TRUNK_FLARE,
        "bark": 0.8,
        "leaf_limit": 0.0022,
        "leaves": 14,
        "scatter": 0.01,
        "leaf": 0.015,
        "slim": 0.7,
        "droop": 0.35,
        "greens": ALDER_GREENS,
    },
    "salal": {
        "kind": "broadleaf",
        "bare": False,
        "seed": 373,
        "top": 0.7,
        "half_width": 0.47,
        "step": 0.024,
        "stems": [
            ((0.0, 0.0, -0.03), (0.1, 0.0, 1.0), 0.14),
            ((-0.03, 0.01, -0.03), (-0.8, 0.2, 1.0), 0.18),
            ((0.03, -0.01, -0.03), (0.85, -0.2, 1.0), 0.18),
            ((0.0, 0.03, -0.03), (-0.2, 0.8, 1.0), 0.16),
            ((0.0, -0.03, -0.03), (0.2, -0.8, 1.0), 0.16),
        ],
        "wander": 0.1,
        "lobes": [
            {"centre": (0.0, 0.0, 0.3), "radii": (0.5, 0.44, 0.26), "weight": 5, "floor": -0.95},
            {"centre": (0.2, 0.0, 0.42), "radii": (0.2, 0.2, 0.14), "weight": 1},
            {"centre": (-0.24, 0.0, 0.38), "radii": (0.2, 0.2, 0.14), "weight": 1},
        ],
        "attractors": 900,
        "influence": 0.17,
        "kill": 0.045,
        "lift": 0.05,
        "twigs": (3, 4),
        "twig_length": 0.05,
        "tip": 0.0022,
        "girth": 0.012,
        "flare": SHRUB_FLARE,
        "bark": 0.62,
        "leaf_limit": 0.003,
        "leaves": 16,
        "scatter": 0.013,
        "leaf": 0.022,
        "slim": 0.62,
        "droop": 0.2,
        "greens": SALAL_GREENS,
    },
    "salmonberry": {
        "kind": "broadleaf",
        "bare": True,
        "seed": 389,
        "top": 0.86,
        "half_width": 0.42,
        "step": 0.024,
        "stems": [
            ((0.0, 0.0, -0.03), (0.05, 0.02, 1.0), 0.24),
            ((-0.025, 0.01, -0.03), (-0.55, 0.2, 1.0), 0.24),
            ((0.03, -0.01, -0.03), (0.6, -0.25, 1.0), 0.24),
            ((0.0, 0.03, -0.03), (-0.1, 0.55, 1.0), 0.2),
            ((0.0, -0.03, -0.03), (0.15, -0.55, 1.0), 0.2),
            ((0.02, 0.02, -0.03), (0.4, 0.3, 1.0), 0.2),
        ],
        "wander": 0.12,
        "lobes": [
            {"centre": (0.0, 0.0, 0.5), "radii": (0.42, 0.38, 0.34), "weight": 5, "floor": -0.8},
            {"centre": (0.22, 0.0, 0.68), "radii": (0.16, 0.16, 0.14), "weight": 1},
            {"centre": (-0.24, 0.0, 0.62), "radii": (0.16, 0.16, 0.14), "weight": 1},
        ],
        "attractors": 800,
        "influence": 0.17,
        "kill": 0.045,
        "lift": 0.16,
        "twigs": (3, 4),
        "twig_length": 0.06,
        "tip": 0.0022,
        "girth": 0.013,
        "flare": SHRUB_FLARE,
        "bark": 0.7,
        "leaf_limit": 0.003,
        "leaves": 14,
        "scatter": 0.013,
        "leaf": 0.024,
        "slim": 0.6,
        "droop": 0.28,
        "greens": BERRY_GREENS,
    },
}
