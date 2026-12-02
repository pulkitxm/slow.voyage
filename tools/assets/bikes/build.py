import argparse
import importlib
import importlib.util
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cars"))
sys.path.insert(0, HERE)

import bpy
from mathutils import Matrix

from models import BIKES
from shading import shade, thumbnail

LIMIT = 60000


def arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--thumbs")
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])


def load(name):
    if name.endswith(".py"):
        spec = importlib.util.spec_from_file_location(os.path.splitext(os.path.basename(name))[0], os.path.abspath(name))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    return importlib.import_module(f"models.{name}")


def triangles(objects):
    total = 0
    for item in objects:
        item.data.calc_loop_triangles()
        total += len(item.data.loop_triangles)
    return total


def assemble(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    module = load(name)
    rig = module.build()
    objects = rig.model.finish()
    wheels = sorted(item.name for item in objects if item.name.startswith("Wheel"))
    if wheels != ["Wheel_F", "Wheel_R"]:
        raise ValueError(f"{name}: expected wheels Wheel_F and Wheel_R, found {wheels}")
    count = triangles(objects)
    if count > LIMIT:
        raise ValueError(f"{name}: {count} triangles is over the {LIMIT} budget")
    return module, rig, objects, count


def export_frame(rig, objects):
    turn = Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Translation((-rig.wheelbase / 2, 0, 0))
    for item in objects:
        if item.name.startswith("Wheel_"):
            item.data.transform(Matrix.Rotation(math.pi / 2, 4, "Z"))
            item.location = turn @ item.location
        else:
            item.data.transform(turn)


def export(objects, path):
    for item in bpy.context.scene.objects:
        item.select_set(item in objects)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_texcoords=False,
        export_normals=True,
        export_materials="EXPORT",
        export_vertex_color="ACTIVE",
        export_all_vertex_colors=False,
        export_active_vertex_color_when_no_material=True,
        export_animations=False,
        export_skins=False,
        export_morph=False,
        export_cameras=False,
        export_lights=False,
        export_extras=False,
    )


def main():
    options = arguments()
    os.makedirs(options.output, exist_ok=True)
    failures = []
    for name in options.only or BIKES:
        try:
            _, rig, objects, count = assemble(name)
        except Exception as error:
            failures.append(f"{name}: {error}")
            print(f"failed {name}: {error}")
            continue
        export_frame(rig, objects)
        print(f"built {name}: {count} triangles, wheels {rig.front_radius:.3f} {rig.rear_radius:.3f}")
        if options.thumbs:
            os.makedirs(options.thumbs, exist_ok=True)
            thumbnail(objects, os.path.join(options.thumbs, f"bike-{name}.webp"), os.path.join(options.thumbs, f"bike-{name}-mask.webp"), least=3.5, heading=142)
            continue
        shade(bpy.context.scene, objects)
        export(objects, os.path.join(options.output, f"{name}.glb"))
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
