import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cars"))
sys.path.insert(0, HERE)

import bpy
from mathutils import Vector

from build import assemble
from carkit import linear, material_named
from shading import bounds

VIEWS = {
    "side": (0, 3),
    "left": (180, 3),
    "front34": (50, 14),
    "rear34": (-130, 14),
    "front": (90, 4),
    "rear": (-90, 4),
    "top": (0, 89),
}

SPAN = 3.2
GROUND = 0.1


def arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bike", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--views", default="side,front34,rear34,top,front")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--samples", type=int, default=6)
    parser.add_argument("--no-rider", action="store_true")
    parser.add_argument("--ortho", action="store_true")
    parser.add_argument("--paint")
    parser.add_argument("--zoom", type=float, default=1.0)
    parser.add_argument("--focus", help="x,y,z point in the modelling frame to centre perspective views on")
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    options.width = min(options.width, 720)
    options.samples = min(options.samples, 8)
    return options


def flat(name, color, strength=1.0):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    glow = nodes.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (*color, 1)
    glow.inputs["Strength"].default_value = strength
    out = nodes.new("ShaderNodeOutputMaterial")
    material.node_tree.links.new(glow.outputs["Emission"], out.inputs["Surface"])
    return material


def plane(name, corners, material):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(corners, [], [(0, 1, 2, 3)])
    mesh.materials.append(material)
    item = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(item)
    return item


def light(name, location, target, energy, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.size = size
    data.color = (1.0, 1.0, 1.0)
    item = bpy.data.objects.new(name, data)
    item.location = location
    item.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(item)
    return item


def stage(scene, paint, samples, width, centre):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.resolution_x = width
    scene.render.resolution_y = width * 9 // 16
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    world = bpy.data.worlds.new("studio")
    world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (0.6, 0.6, 0.6, 1)
    background.inputs["Strength"].default_value = 0.6
    scene.world = world
    floor = bpy.data.materials.new("studio_floor")
    floor.use_nodes = True
    shader = floor.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (0.3, 0.3, 0.3, 1)
    shader.inputs["Roughness"].default_value = 0.9
    ground = plane("studio_floor", [(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], floor)
    light("key", centre + Vector((2.2, -3.0, 3.2)), centre, 520, 3.0)
    light("fill", centre + Vector((-2.5, 3.0, 2.0)), centre, 260, 4.0)
    light("top", centre + Vector((0.0, 0.0, 4.5)), centre, 220, 5.0)
    light("rim", centre + Vector((-3.5, -1.5, 1.6)), centre, 160, 2.0)
    body = material_named("body").node_tree.nodes["Principled BSDF"]
    red, green, blue = linear(paint)
    body.inputs["Base Color"].default_value = (red, green, blue, 1)
    body.inputs["Roughness"].default_value = 0.3
    body.inputs["Coat Weight"].default_value = 1.0
    lens = bpy.data.cameras.new("camera")
    lens.lens = 50
    lens.clip_end = 200
    camera = bpy.data.objects.new("camera", lens)
    scene.collection.objects.link(camera)
    scene.camera = camera
    return camera, ground


def aim(camera, heading, pitch, distance, target):
    yaw = math.radians(heading)
    tilt = math.radians(pitch)
    offset = Vector((math.sin(yaw) * math.cos(tilt), -math.cos(yaw) * math.cos(tilt), math.sin(tilt)))
    camera.location = target + offset * distance
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()


def grid(rig, height):
    minor = flat("grid_minor", (0.55, 0.55, 0.55))
    major = flat("grid_major", (0.3, 0.3, 0.3))
    floor = flat("grid_ground", (0.75, 0.08, 0.06))
    axle = flat("grid_axle", (0.05, 0.25, 0.75))
    y = 3.0
    x0 = -1.2
    x1 = rig.wheelbase + 1.2
    z0 = -GROUND
    z1 = height
    lines = []
    for k in range(int(round((x1 - x0) / 0.1)) + 1):
        x = round(x0 + 0.1 * k, 3)
        thick = 0.007 if abs(x / 0.5 - round(x / 0.5)) < 1e-6 else 0.003
        lines.append(((x - thick / 2, z0), (x + thick / 2, z1), major if thick > 0.005 else minor))
    for k in range(int(round((z1 - z0) / 0.1)) + 1):
        z = round(z0 + 0.1 * k, 3)
        thick = 0.007 if abs(z / 0.5 - round(z / 0.5)) < 1e-6 else 0.003
        lines.append(((x0, z - thick / 2), (x1, z + thick / 2), major if thick > 0.005 else minor))
    lines.append(((x0, -0.006), (x1, 0.006), floor))
    for x, z in ((0.0, rig.rear_radius), (rig.wheelbase, rig.front_radius)):
        lines.append(((x - 0.004, 0.0), (x + 0.004, z), axle))
    for index, ((a, b), (c, d), material) in enumerate(lines):
        depth = y - 0.01 * (material is floor or material is axle)
        plane(f"grid_{index}", [(a, depth, b), (c, depth, b), (c, depth, d), (a, depth, d)], material)
    for (x, z) in ((0.0, rig.rear_radius), (rig.wheelbase, rig.front_radius)):
        plane(f"axle_{x}", [(x - 0.03, -1.5, z - 0.004), (x + 0.03, -1.5, z - 0.004), (x + 0.03, -1.5, z + 0.004), (x - 0.03, -1.5, z + 0.004)], axle)
        plane(f"axle_v_{x}", [(x - 0.004, -1.5, z - 0.03), (x + 0.004, -1.5, z - 0.03), (x + 0.004, -1.5, z + 0.03), (x - 0.004, -1.5, z + 0.03)], axle)


def ortho_side(scene, camera, rig, width, path, ground):
    height_px = int(round(width * 0.6))
    scene.render.resolution_x = width
    scene.render.resolution_y = height_px
    ppm = width / SPAN
    height_m = height_px / ppm
    centre_x = rig.wheelbase / 2
    centre_z = height_m / 2 - GROUND
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = SPAN
    camera.data.sensor_fit = "HORIZONTAL"
    camera.location = Vector((centre_x, -20.0, centre_z))
    camera.rotation_euler = (math.radians(90), 0, 0)
    ground.hide_render = True
    grid(rig, height_m - GROUND + 0.05)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

    def pixel(x, z):
        return (round(width / 2 + (x - centre_x) * ppm, 1), round(height_px / 2 - (z - centre_z) * ppm, 1))

    print(f"ortho side {path}: {width}x{height_px} px, {ppm:.1f} px per metre, grid 0.1 m, major lines every 0.5 m")
    print(f"ortho mapping: px_x = {width / 2:.1f} + (x - {centre_x:.4f}) * {ppm:.1f}; px_y = {height_px / 2:.1f} - (z - {centre_z:.4f}) * {ppm:.1f}")
    print(f"ortho ground line z=0 at px_y {pixel(0, 0)[1]}; rear axle at px {pixel(0, rig.rear_radius)}; front axle at px {pixel(rig.wheelbase, rig.front_radius)}; wheelbase {rig.wheelbase:.3f} m = {rig.wheelbase * ppm:.1f} px")
    camera.data.type = "PERSP"
    ground.hide_render = False
    for item in list(bpy.data.objects):
        if item.name.startswith("grid_") or item.name.startswith("axle_"):
            bpy.data.objects.remove(item)


def main():
    options = arguments()
    os.makedirs(options.out, exist_ok=True)
    module, rig, objects, count = assemble(options.bike)
    if options.no_rider:
        for item in objects:
            if item.name.startswith("Rider"):
                bpy.data.objects.remove(item)
        objects = [item for item in bpy.context.scene.objects if item.type == "MESH"]
        from build import triangles

        count = triangles(objects)
    print(f"preview {options.bike}: {count} triangles, wheelbase {rig.wheelbase:.3f}, tyres {rig.front_radius:.3f} {rig.rear_radius:.3f}")
    scene = bpy.context.scene
    low, high = bounds(objects)
    centre = Vector(((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, (low[2] + high[2]) / 2))
    radius = (Vector(high) - Vector(low)).length / 2
    camera, ground = stage(scene, options.paint or module.PAINT, options.samples, options.width, centre)
    suffix = ("-norider" if options.no_rider else "") + (f"-zoom{options.zoom:g}" if options.zoom != 1.0 else "")
    for view in [item.strip() for item in options.views.split(",") if item.strip()]:
        path = os.path.join(options.out, f"{os.path.splitext(os.path.basename(options.bike))[0]}-{view}{suffix}.png")
        if view == "side" and options.ortho:
            ortho_side(scene, camera, rig, options.width, path, ground)
            scene.render.resolution_x = options.width
            scene.render.resolution_y = options.width * 9 // 16
            continue
        heading, pitch = VIEWS[view]
        vertical = math.tan(math.atan(18 / 50 * 9 / 16))
        horizontal = 18 / 50
        if view in ("side", "left"):
            distance = max((high[2] - low[2]) / 2 / vertical, (high[0] - low[0]) / 2 / horizontal) * 1.12 + (high[1] - low[1]) / 2
        elif view == "top":
            distance = max((high[1] - low[1]) / 2 / vertical, (high[0] - low[0]) / 2 / horizontal) * 1.12 + (high[2] - low[2]) / 2
        else:
            distance = radius / vertical * 0.78
        distance /= options.zoom
        target = Vector([float(value) for value in options.focus.split(",")]) if options.focus else centre
        aim(camera, heading, pitch, distance, target)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print(f"wrote {path}")


main()
