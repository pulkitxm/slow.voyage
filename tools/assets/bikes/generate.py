import argparse
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TARGET = os.path.join(ROOT, "src", "assets", "models", "bikes")
THUMBS = os.path.join(ROOT, "src", "assets", "models", "cars", "thumbs")
TRANSFORM = ["bunx", "--bun", "@gltf-transform/cli"]

sys.path.insert(0, HERE)
from models import BIKES


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blender", default=os.environ.get("BLENDER", os.path.expanduser("~/.local/bin/blender")))
    parser.add_argument("--only", nargs="*", default=list(BIKES))
    parser.add_argument("--skip-thumbs", action="store_true")
    options = parser.parse_args()
    os.makedirs(TARGET, exist_ok=True)
    build = [options.blender, "-b", "--factory-startup", "-t", "2", "--python", os.path.join(HERE, "build.py"), "--"]
    with tempfile.TemporaryDirectory() as scratch:
        subprocess.run([*build, "--output", scratch, "--only", *options.only], check=True)
        for name in options.only:
            raw = os.path.join(scratch, f"{name}.glb")
            welded = os.path.join(scratch, f"{name}-welded.glb")
            subprocess.run([*TRANSFORM, "weld", raw, welded], check=True, cwd=ROOT)
            subprocess.run([*TRANSFORM, "meshopt", welded, os.path.join(TARGET, f"{name}.glb")], check=True, cwd=ROOT)
        if not options.skip_thumbs:
            subprocess.run([*build, "--output", scratch, "--thumbs", THUMBS, "--only", *options.only], check=True)


main()
