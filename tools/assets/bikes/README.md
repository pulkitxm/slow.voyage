# Motorcycle modelling kit

Each motorcycle in the game is built procedurally in Blender (4.5) from one Python module,
`tools/assets/bikes/models/<bike-id>.py`. Each module is written to match the real
motorcycle as closely as possible. This guide covers the shared
kit, the preview tool, the output contract and a worked example.

## Files

| File                  | Owner | Purpose                                                                            |
| --------------------- | ----- | ---------------------------------------------------------------------------------- |
| `models/<bike-id>.py` | you   | Your bike. Rewrite it freely.                                                      |
| `models/__init__.py`  | kit   | `BIKES`, the ordered list of ids. Do not edit.                                     |
| `bikekit.py`          | kit   | Geometry helpers, wheel and chassis parts, materials, `Rig`. Do not edit.          |
| `rider.py`            | kit   | The seated rider (posture solver, outfits, helmets). Do not edit.                  |
| `archetype.py`        | kit   | `Bike`, the old generic design-dict builder every module starts from. Do not edit. |
| `build.py`            | kit   | Builds every bike, checks the contract, exports GLB. Do not edit.                  |
| `preview.py`          | kit   | Studio renders and the scaled orthographic side elevation. Do not edit.            |
| `generate.py`         | kit   | Production pipeline (GLB optimisation and thumbnails into `src/`). Do not run it.  |

Never touch other bikes' modules or anything in `src/`. If you need a helper the kit lacks,
write it inside your own module.

## Output contract (the game depends on it)

- Units are metres. Modelling frame: x forward, y left, z up. Rear axle at x = 0, ground at
  z = 0, front axle at x = wheelbase. `build.py` rotates and recentres for export.
- `build()` returns the `Rig` (it carries `model`, `wheelbase`, `front_radius`,
  `rear_radius`). The module also exposes `PAINT`, the bike's default body colour as
  `"#rrggbb"` (used by previews and thumbnails).
- Exactly two wheel objects, `Wheel_F` and `Wheel_R`, each centred on its axle with the axle
  along y. `Rig` creates them from your wheel specs; anything that spins with a wheel
  (rotors, sprocket, drum, valve) goes in with `rig.add(part, "Wheel_F")` or `"Wheel_R"`,
  still modelled in the bike frame. Nothing that does not spin (calipers, fork, swingarm)
  goes in a wheel. Nothing in a wheel may reach beyond the tyre radius.
- Main paint surfaces use the material `"body"`: the game tints it with the player's colour.
  Every other real colour (pinstripes, contrast panels, chrome, black frames, alloy cases,
  seats) uses another palette material.
- Headlamp lens geometry goes in group `"Headlights"` (`rig.headlight(part)`), tail lamp lens
  in `"Taillights"` (`rig.taillight(part)`). Only the lens, not the housing.
- A seated rider is part of the model, posed by the kit with `rig.rider(...)`.
- At most 60,000 triangles per bike including rider and wheels. `build.py` refuses a bike over
  budget. The rider costs 7,500 to 8,200 and the two wheels 10,000 to 16,000, so the chassis
  has roughly 36,000 to 42,000.

## Getting real dimensions

Collect from the maker's specification and reviews: wheelbase, rake and trail, seat height,
ground clearance, overall length, width and height, tyre sizes, rim types, brake disc sizes.
Tyre `100/90-19` means `width=0.1`, `aspect=0.9`, `rim=19`. The kit computes the tyre radius
as `rim * 0.0254 / 2 + width * aspect`. Scale side-profile photos by the wheelbase (axle
centre to axle centre) and compare against the orthographic elevation.

## Preview tool

From the working tree root:

```
~/.local/bin/blender -b --factory-startup -t 2 --python tools/assets/bikes/preview.py -- \
  --bike <id> --out .review/bikes/<id> --views side,front34,rear34,top,front \
  --width 640 --samples 6 [--no-rider] [--ortho] [--zoom 2.5 --focus x,y,z] [--paint "#rrggbb"]
```

- `--bike` takes an id from `BIKES` or a path to a `.py` file with the same shape, handy for
  scratch experiments.
- Views: `side` (right side, front of bike pointing right), `left`, `front34` (front right),
  `rear34` (rear left, shows the chain side), `front`, `rear`, `top`.
- Neutral studio light, grey backdrop, body paint set to `PAINT` (or `--paint`). Files are
  written as `<out>/<id>-<view>[-norider][-zoomN].png`.
- `--zoom` with `--focus x,y,z` (modelling frame) frames details such as hubs or engines.
- The first stdout line reports triangles, wheelbase and tyre radii.

### Orthographic elevation (`--ortho`)

With `--ortho`, the `side` view becomes an orthographic elevation from the right side at a
fixed scale of `width / 3.2` pixels per metre (200 px/m at `--width 640`), image height
`0.6 * width`. It has a 0.1 m grid (darker lines every 0.5 m), a red ground line at z = 0,
and blue markers on both axles. Stdout prints the exact mapping, for example:

```
ortho side ...: 640x384 px, 200.0 px per metre, grid 0.1 m, major lines every 0.5 m
ortho mapping: px_x = 320.0 + (x - 0.6950) * 200.0; px_y = 192.0 - (z - 0.8600) * 200.0
ortho ground line z=0 at px_y 364.0; rear axle at px (181.0, 301.2); front axle at px (459.0, 300.0); wheelbase 1.390 m = 278.0 px
```

To overlay a right-side photo: scale it so its axle-to-axle distance equals the printed
wheelbase in pixels, align its rear axle to the printed rear axle pixel (and its ground to
the ground line), then compare outlines. A left-side photo must be mirrored first. Use any
image tool available on the machine and keep all overlays under `.review/`.

### Building and checking

```
~/.local/bin/blender -b --factory-startup -t 2 --python tools/assets/bikes/build.py -- \
  --output .review/bikes/<id>/glb --only <id>
```

prints `built <id>: N triangles, wheels <front> <rear>` and exports a GLB, or `failed <id>:`
with the reason (missing wheel, over budget, exception).

## Kit API (`bikekit.py`)

All builders return a `bmesh` and take material names (strings) from the palette.
`rig.add(bm, group="Body", mirror=False)` consumes it; `mirror=True` also adds the copy
reflected across y = 0 (model the left side, y > 0, and mirror it).

### Basics

- `v(x, y=0, z=0)`, `vec(p)`, constants `UP`, `FORWARD`, `LEFT`, `INCH`.
- `catmull(points, per=6, loop=False)`: centripetal Catmull-Rom through 2D or 3D points.
- `resample(points, count, loop=True, smooth=True)`: equal arc length resampling.
- `merge(target, source, matrix=None, mirror=False)`, `combine(*parts)`, `mirrored(bm)`,
  `transformed(bm, matrix)`.
- `register_material(name, color, roughness=0.5, metallic=0.0, alpha=1.0)`: add a palette
  entry from your module. Prefix names with your bike id (`"hunter350_stripe"`); registering
  an existing name with a different recipe raises. Avoid `alpha` (transparency sorts badly).

### Profiles (closed 2D outlines, counter-clockwise, start at +a)

- `ellipse(right, up, down=None, left=None, n=2.0, count=24)`: superellipse with separate
  half extents per side; `n > 2` is boxier.
- `circle(radius, count=16)`, `rounded_rect(width, height, radius, count=24)`.
- `outline(points, count=32, smooth=True)`: any closed 2D polygon resampled to `count`.
- `ring(origin, u, w, profile)`: places a profile in 3D (`a` along `u`, `b` along `w`).

Rings in one loft must have the same point count and consistent orientation, so build them
all from profiles with the same `count`.

### Surfaces

- `loft(rings, material, caps=True, along=1, loop=False, subdivide=0, cap_material=None, crease=0.0)`:
  skins a list of rings. `along > 1` interpolates smoothly between rings; `material` may be a
  list with one entry per span; `subdivide` applies Catmull-Clark (each level multiplies
  faces by 4, so use it on low-ring cages); `crease` keeps cap edges tight when subdividing.
  A ring collapsed to a point makes a pointed tip.
- `loft_x(stations, material, count=24, along=2)`: quick lofts along x; each station is
  `(x, z, half_width, top, bottom, n=2, y=0)`.
- `loft_path(points, profiles, material, per=4, up=None)`: sections perpendicular to a spline
  through `points`. `profiles` is one profile, one per control point, or a function
  `t -> profile`. With `up`, the profile `b` axis follows `up` and `a` is `b x tangent`
  (for a path along +x with `up=UP`, `a` is +y).
- `sweep(points, radius, material, segments=12, per=6, caps=True)`: tube along a spline;
  `radius` is a number, a list per control point, or a function of `t`.
- `rod(a, b, radius, material, segments=6, caps=True)`: cheap straight cylinder.
- `revolve(profile, material, origin, axis, segments=24, per=1, close=False)`: surface of
  revolution from `(radius, along_axis)` pairs; `per > 1` smooths the profile.
- `plate(points, material, origin, u, w, depth, round=0.0, steps=2, count=None, smooth=False)`:
  extrudes a 2D outline (in the `u, w` plane) by `depth` along `w x u` with rounded edges.
- `extrude_outline(points, y0, y1, material, round=0.0, count=None, smooth=False)` (alias
  `crankcase`): side-view outline `(x, z)` extruded across y from `y0` to `y1`. Use for
  crankcases, side covers, number boards, side panels, brackets.
- `shell(grid, thickness, material)` (alias `slab`): thick sheet from a grid of points
  (fenders, screens, visors, fairing panels).
- `ellipsoid(centre, radii, material, count=16, rows=8, axes=None)`, `capsule(...)`,
  `disc(centre, axis, radius, thickness, material, segments=24, inner=0)`,
  `dot(centre, normal, radius, material, sides=6)` (one flat polygon, cheap detail),
  `cover(centre, radius, depth, material, axis=(0,1,0), dome=0.4)` (domed engine covers),
  carkit's `box(centre, size, material, rotation=None, bevel=0)`.

### Wheels

`Rig(wheelbase, front, rear)` takes two dicts passed to
`wheel(rim=19, width=0.09, aspect=0.9, kind="laced", ...)`:

- Tyre: `crown` (rounded crown height fraction, 0.55 suits road tyres, lower for wide sport
  rears), `whitewall=True`, `knobs={"count": 48, "size": (0.012, 0.024, 0.02), "rows": (0.5, 0.27, 0.73)}`
  for dual-sport blocks, `tread` and `wall` materials.
- Rim: `rim_width`, `rim_metal`, `rim_lip` (a second colour for the flange band).
- `kind="laced"`: `spokes=36`, `cross=3` (true cross lacing: alternate flanges, leading and
  trailing pairs), `flange` radius or `(right, left)`, `spoke_metal`, `hub_metal`,
  `hub_width`, `drum={"side": 1, "radius": 0.075, "fins": 3, "small": 0.045}` for a drum hub.
- `kind="cast"`: `spokes` count, `shape` one of `"straight"`, `"twin"` (paired thin
  spokes), `"y"` (spoke that forks at `fork` of its length), plus `split` (radians between
  branches), `curve` (radians of sweep at the rim), `root`, `tip` widths, `thickness`,
  `dish` (lateral offset at the rim), `hub_radius`.
- `kind="disc"`: solid cruiser disc, `holes` for cut-outs.
- `rotors=[{"side": 1, "radius": 0.14, "inner": 0.087, "offset": 0.065, "wave": 12, "holes": 24, "carrier": "rim_dark", "bolts": 6}]`
  (`side` +1 is the left side, `carrier=None` leaves out the carrier spider), `sprocket_spec={"side": 1, "teeth": 40, "radius": 0.1, "offset": 0.09}`.
- Lower level pieces if you build a wheel yourself and pass `(bm, radius)` instead of a
  dict: `tyre`, `wheel_rim`, `laced`, `spool_hub`, `drum_hub`, `cast_spokes`, `rotor`,
  `sprocket`. Wheel-local frame: axle along y, wheel plane x-z.

### Chassis and engine parts

- `rig.steering(rake, offset)` returns `Steering`: `.direction` (up the steering axis),
  `.at_height(z)` (point on the steering axis), `.leg(z)` (point on the fork leg line through
  the front axle), `.trail()`.
- `fork_leg(top, axle, stanchion=0.0185, slider=0.027, slider_len=0.36, usd=False, upper, lower, seal, cap)`
  and `triple_clamp(centre, axis, spacing, material, thickness=0.03, radius=0.034)`.
- `caliper(axle, rotor_radius, offset, angle=200, span=0.09, height=0.05, width=0.055, material="caliper")`:
  `angle` in degrees in the x-z plane measured from +x towards +z (180 is directly behind
  the axle); `offset` is the rotor's y.
- `shock(lower, upper, body_r, spring_r, wire_r, coils, spring=(0.16, 0.8), body, spring_material, shroud=None, reservoir=None)`
  with a real coil spring; `coil(start, end, radius, wire, turns, material)` on its own.
- `finned(base, axis, height, core, fin, fins, material, edge=None, shape="round"|"square", corner, pitch_ratio, taper, front)`:
  finned barrels and heads; `core` and `fin` are half sizes `(along front, across)`;
  `taper` scales the top; `edge` colours the fin rims.
- `chain(rear, rear_radius, front, front_radius, y, detail="links"|"band")` follows the real
  tangent path between sprockets; `cable(points, radius)` for cables and hoses.
- `headlamp(centre, axis, radius, depth, shell, bezel, lens)` returns `(body, lens)`;
  `lamp_lens`, `indicator(base, tip)`, `mirror(base, head)`, `grip(inner, outer)`,
  `lever(pivot, tip)`, `muffler(start, end, [(t, r), ...], material, end_cap)`.

### Materials

Palette names (from carkit and the kit): `body`, `accent`, `chrome`, `polished`, `brushed`,
`steel`, `alloy`, `engine`, `engine_black`, `fin_edge`, `frame_black`, `rim`, `rim_dark`,
`rim_white`, `rim_gold`, `bronze`, `caliper`, `caliper_gold`, `caliper_black`, `tyre`,
`tyre_wall`, `whitewall`, `rubber`, `chain`, `grille`, `trim_black`, `carbon`, `seat`,
`seat_black`, `seat_brown`, `seat_tan`, `gauge`, `cover` (clear screens), `glass`, `mirror`,
`lens_head`, `lens_tail`, `lens_amber`, `lens_clear`, `lens_smoke`, `lens_ember`, `livery`,
`livery_dark`, `livery_green`, `livery_orange`, `plate`, plus the rider materials. Check
`carkit.PALETTE` for exact colours, and register your own for anything else.

## Rider (`rig.rider`)

```
rig.rider(seat, grips, pegs, outfit="classic", helmet=None, height=1.75, lean=None,
          foot=None, toe_out=10.0, grip_axes=None, colors=None, head_pitch=6.0, hunch=None)
```

- `seat`: the point on the seat surface under the rider's hips.
- `grips`: two points at the centre of each hand on the grips; `pegs`: two footpeg centres.
  Order does not matter (sorted by y).
- The kit solves posture: torso lean so the arms reach with bent elbows, two-bone IK for
  arms (elbows out and down) and legs (knees forward), fingers wrapped round the grip, ball of
  the foot on the peg (`foot="arch"` for forward controls; chosen automatically when the pegs
  are well forward). Override with `lean` (degrees from vertical) when needed.
- Outfits: `classic` (brown leather jacket, jeans, brown boots), `cruiser` (black leather,
  dark jeans), `touring` (grey textile, armour, full face), `sport` (one-piece leathers, white
  shoulders, back hump, race boots), `adventure` (sand textile, cargo trousers, tall boots).
- Helmets: `open` (open face with peak and sunglasses), `full`, `sport` (with spoiler),
  `adventure` (peak and extended chin). Each outfit has a default helmet.
- `colors` overrides outfit slots: `jacket`, `panel`, `trousers`, `boots`, `gloves`,
  `helmet`, `helmet_trim`, `visor`, `skin`. Never use `body` on the rider.
- `grip_axes={-1: (0, -1, 0), 1: (0, 1, 0)}` sets the outward grip direction per side if your
  bars sweep strongly.
- The rider lands in the `Rider` object; `rig.pose` holds the solved joints (lean, shoulders,
  elbows, wrists, knees, ankles, head) for clearance checks against the tank and bodywork.

## The starting point in your module

Every module currently holds the old `DESIGN` dict and `build()` returns
`Bike(DESIGN).build()` from `archetype.py`. You may keep that and tune values, subclass `Bike`
in your module and override methods (`tank`, `motor`, `saddle`, `fenders`, `lamp`, `pipes`,
...), or replace it with a model written directly against the kit (recommended for a
faithful result). Keep `PAINT` and `build()`.

## Worked example

A complete small module written directly against the kit. Save it as a scratch file and
preview it with `--bike path/to/file.py`.

```python
import math

from bikekit import (
    LEFT,
    UP,
    Rig,
    caliper,
    chain,
    cover,
    ellipse,
    extrude_outline,
    finned,
    fork_leg,
    grip,
    headlamp,
    lamp_lens,
    loft,
    loft_path,
    mirror,
    muffler,
    register_material,
    ring,
    rounded_rect,
    shell,
    shock,
    sweep,
    triple_clamp,
    v,
)

PAINT = "#5b1f1c"

register_material("example_pinstripe", "#c9a24a", roughness=0.35, metallic=0.7)


def tank(rig, front, length, top, width):
    rings = []
    for k in range(7):
        t = k / 6
        x = front - length * t
        bulge = math.sin(math.pi * (0.08 + 0.84 * t)) ** 0.5
        half = max(0.015, width * bulge)
        tall = 0.06 + 0.14 * bulge
        rings.append(ring(v(x, 0, top - tall / 2 - 0.05 * t), LEFT, UP, ellipse(half, tall / 2, tall / 2, n=2.3, count=24)))
    rig.add(loft(rings, "body", along=3))


def engine(rig, centre):
    case = [(-0.17, -0.1), (0.1, -0.12), (0.19, -0.05), (0.17, 0.08), (0.03, 0.12), (-0.15, 0.09), (-0.2, 0.0)]
    rig.add(extrude_outline([(centre.x + x, centre.z + z) for x, z in case], -0.1, 0.1, "alloy", round=0.025, count=48, smooth=True))
    rig.add(cover(centre + v(-0.03, -0.1, 0), 0.1, 0.035, "polished", axis=(0, -1, 0)))
    axis = v(math.sin(math.radians(12)), 0, math.cos(math.radians(12)))
    base = centre + v(0.05, 0, 0.09)
    rig.add(finned(base, axis, 0.17, (0.05, 0.05), (0.085, 0.075), 9, "engine_black", "fin_edge", shape="square", corner=0.3))
    rig.add(finned(base + axis * 0.17, axis, 0.08, (0.055, 0.055), (0.09, 0.08), 3, "alloy", shape="square", taper=0.9, pitch_ratio=0.5))
    return base + axis * 0.21 + v(0.07, 0, -0.03)


def build():
    rig = Rig(
        1.39,
        front=dict(rim=19, width=0.09, aspect=0.9, kind="laced", spokes=40, cross=3, rotors=[{"side": 1, "radius": 0.14, "holes": 24}]),
        rear=dict(rim=18, width=0.11, aspect=0.8, kind="laced", drum={"side": -1, "radius": 0.08, "fins": 3}, sprocket_spec={"side": 1, "teeth": 38, "radius": 0.1}),
    )
    steer = rig.steering(rake=27, offset=0.04)
    head_top = steer.at_height(1.0)
    rig.add(fork_leg(steer.leg(1.0) + v(0, 0.095, 0), rig.front_axle + v(0, 0.095, 0), slider_len=0.34), mirror=True)
    for z in (1.0, 0.84):
        rig.add(triple_clamp(steer.leg(z).lerp(steer.at_height(z), 0.4), steer.direction, 0.095, "engine_black"))
    rig.add(caliper(rig.front_axle, 0.14, 0.072, angle=160, material="caliper_black"))
    pivot = v(0.5, 0, 0.38)
    for side in (-1, 1):
        rig.add(sweep([v(pivot.x, side * 0.1, pivot.z), v(0.0, side * 0.1, rig.rear_radius)], [0.02, 0.016], "frame_black", per=1))
    rig.add(sweep([steer.at_height(0.95), v(0.75, 0, 0.82), v(0.45, 0, 0.74), v(0.05, 0, 0.72)], 0.019, "frame_black"))
    rig.add(sweep([steer.at_height(0.86), v(1.0, 0.06, 0.45), v(0.95, 0.08, 0.2), v(0.55, 0.08, 0.2), v(pivot.x, 0.08, pivot.z), v(0.45, 0.08, 0.7)], 0.016, "frame_black", per=5), mirror=True)
    rig.add(shock(v(0.04, 0.115, rig.rear_radius + 0.03), v(0.2, 0.105, 0.7), coils=8), mirror=True)
    rig.add(chain(rig.rear_axle + v(0, 0.09, 0), 0.104, v(0.62, 0.09, 0.3), 0.04, 0.09))
    tank(rig, head_top.x - 0.03, 0.5, 1.02, 0.15)
    port = engine(rig, v(0.78, 0, 0.36))
    rig.add(sweep([port, port + v(0.05, -0.04, -0.1), v(0.92, -0.12, 0.25), v(0.7, -0.15, 0.2), v(0.42, -0.16, 0.24)], 0.021, "chrome", per=5))
    rig.add(muffler(v(0.42, -0.16, 0.24), v(-0.15, -0.17, 0.35), [(0.04, 0.04), (0.9, 0.04), (1.0, 0.034)], "chrome", end_cap="polished"))
    seat = [v(0.62, 0, 0.8), v(0.45, 0, 0.83), v(0.2, 0, 0.84), v(0.0, 0, 0.83)]
    rig.add(loft_path(seat, [rounded_rect(0.16, 0.05, 0.02, 20), rounded_rect(0.26, 0.08, 0.035, 20), rounded_rect(0.26, 0.08, 0.035, 20), rounded_rect(0.2, 0.06, 0.03, 20)], "seat_brown", per=4, up=UP))
    rig.add(shell([[v(math.cos(a) * 0.36, (j - 3) * 0.022, rig.rear_radius + math.sin(a) * 0.36) for j in range(7)] for a in [math.radians(30 + 7 * k) for k in range(21)]], 0.004, "body"))
    body, lens = headlamp(steer.at_height(0.88) + v(0.16, 0, 0), (1, 0, 0), 0.09, bezel="example_pinstripe")
    rig.add(body)
    rig.headlight(lens)
    rig.taillight(lamp_lens(v(-0.33, 0, 0.66), (-1, 0, 0), 0.04, "lens_tail"))
    clamp = steer.at_height(1.04)
    grips = [clamp + v(-0.14, side * 0.37, 0.1) for side in (-1, 1)]
    rig.add(sweep([grips[0], clamp + v(-0.04, -0.2, 0.09), clamp, clamp + v(-0.04, 0.2, 0.09), grips[1]], 0.011, "chrome"))
    for point in grips:
        outward = v(0, math.copysign(1, point.y), 0)
        rig.add(grip(point, point + outward * 0.12))
        rig.add(mirror(point + v(0.03, 0, 0), point + v(0.05, 0, 0.2) - outward * 0.02))
    pegs = [v(0.52, side * 0.19, 0.32) for side in (-1, 1)]
    for peg in pegs:
        rig.add(sweep([peg - v(0, math.copysign(0.07, peg.y), 0), peg + v(0, math.copysign(0.04, peg.y), 0)], 0.014, "rubber", per=1))
    rig.rider(v(0.33, 0, 0.83), [g + v(0, math.copysign(0.065, g.y), 0) for g in grips], pegs, outfit="classic", helmet="open")
    return rig
```

This builds in about 41,500 triangles with the rider.

## Suggested workflow

1. Gather specs and three or four clean reference photos (right side, front three quarter,
   rear three quarter, front) into `.review/refs/<bike-id>/`.
2. Fix the hard points first: wheelbase, tyre sizes, rake and fork offset (check
   `steering.trail()` against the published trail), seat height, peg and grip positions.
3. Block the big masses (tank, engine, seat, side panels, exhaust) and compare the
   `--ortho` side elevation against the scaled photo until the silhouette matches.
4. Add the details that make the bike recognisable (badges, stripes, covers, lamp shapes,
   wheel style, exhaust ends) and pick colours with dedicated materials.
5. Check every view, then the triangle count, then a `build.py --only <id>` run.
