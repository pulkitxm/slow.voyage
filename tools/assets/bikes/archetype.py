import math

from mathutils import Vector

from bikekit import (
    INCH,
    Rig,
    box,
    caliper,
    chain,
    cover,
    disc,
    ellipsoid,
    extrude_outline,
    finned,
    fork_leg,
    grip,
    headlamp,
    lathe,
    loft_x,
    mirror,
    shell,
    shock,
    sweep,
    triple_clamp,
    v,
)

RIDERS = {
    "classic": ("classic", "open"),
    "cruiser": ("cruiser", "open"),
    "sport": ("sport", "sport"),
    "adv": ("adventure", "adventure"),
    "touring": ("touring", "full"),
}


def wheel_spec(spec, rotor_side, front, sprocket_side=None):
    kind = spec.get("kind", "spoke")
    rim_r = spec["rim"] * INCH / 2
    out = {"rim": spec["rim"], "width": spec["width"], "aspect": spec.get("aspect", 0.85), "whitewall": spec.get("whitewall", False)}
    hub_width = 0.055 if front else 0.065
    out["hub_width"] = hub_width
    if kind == "spoke":
        out.update(kind="laced", rim_metal=spec.get("metal", "chrome"), spokes=36, flange=0.048)
        if not spec.get("rotor"):
            out["drum"] = {"side": rotor_side, "radius": spec.get("hub", 0.075), "fins": 3 if spec.get("hub", 0.06) > 0.07 else 0}
    elif kind == "cast":
        split = spec.get("split", 0.0)
        out.update(kind="cast", rim_metal=spec.get("metal", "rim_dark"), spokes=spec.get("spokes", 6), shape="twin" if split else "straight", split=split, root=spec.get("root", 0.034), tip=spec.get("tip", 0.022), thickness=0.016, hub_radius=0.055)
    else:
        out.update(kind="disc", rim_metal=spec.get("metal", "rim"), holes=spec.get("spokes", 0))
    rotor = spec.get("rotor", 0.0)
    if rotor:
        sides = (1, -1) if spec.get("dual") else (rotor_side,)
        out["rotors"] = [{"side": s, "radius": rotor, "inner": rotor * 0.62, "offset": hub_width + 0.012, "holes": 24 if front else 0, "hub_radius": 0.045} for s in sides]
    if sprocket_side:
        out["sprocket_spec"] = {"side": sprocket_side, "teeth": 40, "radius": min(0.105, rim_r * 0.5), "offset": 0.09}
    return out


class Bike:
    def __init__(self, design):
        self.d = design

    def add(self, part, group="Body", mirror=False):
        self.rig.add(part, group, mirror)

    def build(self):
        d = self.d
        wb = d["wheelbase"]
        front = d["front"]
        rear = d["rear"]
        self.chain_side = -1 if d.get("belt_right") else 1
        self.rig = Rig(wb, wheel_spec(front, 1, True), wheel_spec(rear, -1, False, self.chain_side))
        self.fr = self.rig.front_radius
        self.rr = self.rig.rear_radius
        self.wb = wb
        rake = math.radians(d.get("rake", 27))
        self.rake = rake
        self.fork_dir = v(-math.sin(rake), 0, math.cos(rake))
        head_z = d.get("head", 0.98)
        reach = (head_z - self.fr) / math.cos(rake)
        self.head_top = v(wb, 0, self.fr) + self.fork_dir * reach
        self.head_low = self.head_top - self.fork_dir * 0.2
        self.pivot = v(d.get("pivot", 0.52), 0, self.rr + d.get("pivot_rise", 0.06))
        self.seat_z = d.get("seat", 0.8)
        self.tank_top = d.get("tank_top", head_z + 0.04)
        engine_x = d.get("engine_x", self.pivot.x + (self.head_low.x - self.pivot.x) * 0.42)
        self.engine = v(engine_x, 0, d.get("engine_z", 0.36))
        self.frame()
        self.forks()
        self.swingarm()
        self.motor()
        self.tank()
        self.saddle()
        self.fenders()
        self.lamp()
        self.controls()
        self.pipes()
        if d.get("fairing"):
            self.fairing()
        for extra in d.get("extras", []):
            getattr(self, extra)()
        self.rider()
        return self.rig

    def frame(self):
        d = self.d
        kind = d.get("frame", "cradle")
        e = self.engine
        h = self.head_low
        pv = self.pivot
        seat_front = self.tank_rear()
        material = d.get("frame_paint", "frame_black")
        if kind == "cradle":
            self.add(sweep([self.head_top + v(-0.02, 0, -0.03), v(seat_front - 0.05, 0, self.seat_z - 0.1), v(pv.x - 0.02, 0, self.seat_z - 0.14)], 0.02, material))
            for side in (-1, 1):
                self.add(sweep([h + v(0, 0, 0.03), h + v(-0.05, side * 0.04, -0.15), v(e.x + 0.2, side * 0.07, 0.2), v(e.x + 0.08, side * 0.08, 0.13), v(pv.x - 0.02, side * 0.08, 0.16), v(pv.x, side * 0.08, pv.z), v(pv.x - 0.02, side * 0.09, self.seat_z - 0.12)], 0.016, material, per=5))
                self.add(sweep([v(pv.x - 0.02, side * 0.09, self.seat_z - 0.12), v(0.12, side * 0.1, self.seat_z - 0.08), v(-0.12, side * 0.08, self.seat_z - 0.06)], 0.014, material))
        elif kind == "spar":
            for side in (-1, 1):
                self.add(loft_x([(h.x + 0.02, h.z + 0.06, 0.045, 0.04, 0.04, 3, side * 0.0), (h.x - 0.1, h.z + 0.02, 0.03, 0.06, 0.06, 3, side * 0.12), (pv.x + 0.08, pv.z + 0.12, 0.02, 0.08, 0.08, 3, side * 0.13), (pv.x - 0.02, pv.z + 0.02, 0.02, 0.06, 0.06, 3, side * 0.12)], material, count=12))
        elif kind == "trellis":
            for side in (-1, 1):
                top = [h + v(-0.02, 0, 0.12), v(e.x + 0.12, side * 0.1, self.tank_top - 0.12), v(pv.x + 0.04, side * 0.11, pv.z + 0.12), v(pv.x, side * 0.11, pv.z)]
                low = [h + v(0, 0, -0.02), v(e.x + 0.18, side * 0.09, e.z + 0.18), v(pv.x + 0.06, side * 0.11, pv.z - 0.02)]
                self.add(sweep(top, 0.014, material, per=4))
                self.add(sweep(low, 0.014, material, per=4))
                for a, b in zip(top[1:], low[1:]):
                    self.add(sweep([a, b], 0.011, material, per=1))
                self.add(sweep([top[1], low[2]], 0.011, material, per=1))
                self.add(sweep([v(pv.x + 0.04, side * 0.11, pv.z + 0.12), v(0.12, side * 0.08, self.seat_z - 0.05), v(-0.15, side * 0.06, self.seat_z - 0.02)], 0.012, "frame_black"))
        else:
            self.add(sweep([h + v(0, 0, 0.1), v(e.x, 0, self.tank_top - 0.15), v(pv.x + 0.05, 0, pv.z + 0.12)], 0.035, material))
            for side in (-1, 1):
                self.add(sweep([v(pv.x + 0.05, side * 0.07, pv.z + 0.1), v(0.1, side * 0.08, self.seat_z - 0.08), v(-0.15, side * 0.06, self.seat_z - 0.04)], 0.014, material))
        self.add(sweep([self.head_low - self.fork_dir * 0.02, self.head_top + self.fork_dir * 0.02], 0.035, material, per=1, segments=16))

    def tank_rear(self):
        return self.head_top.x - self.d.get("tank_len", 0.52) - 0.04

    def forks(self):
        d = self.d
        axle = v(self.wb, 0, self.fr)
        width = d.get("fork_width", 0.095)
        kind = d.get("fork", "classic")
        top = self.head_top + self.fork_dir * 0.03
        low_triple = self.head_low - self.fork_dir * 0.02
        lower_len = d.get("slider", 0.36)
        off = v(0, width, 0)
        if kind == "usd":
            self.add(fork_leg(top + off, axle + off, stanchion=0.021, slider=0.029, slider_len=lower_len * 0.9, usd=True, upper=d.get("fork_paint", "rim_gold"), lower="chrome"), mirror=True)
        else:
            self.add(fork_leg(top + off, axle + off, stanchion=0.0185, slider=0.027, slider_len=lower_len, upper="chrome", lower=d.get("slider_paint", "alloy")), mirror=True)
            if kind in ("shroud", "cruiser"):
                self.add(sweep([top + off - self.fork_dir * 0.02, low_triple + off - self.fork_dir * 0.1], 0.032 if kind == "shroud" else 0.04, "body" if kind == "shroud" else "chrome", per=1, segments=16), mirror=True)
        for point in (top, low_triple):
            self.add(triple_clamp(point, self.fork_dir, width, "engine_black", thickness=0.03, radius=0.034))
        self.add(sweep([axle + v(0, -width - 0.03, 0), axle + v(0, width + 0.03, 0)], 0.01, "chrome", per=1, segments=8))
        spec = self.d["front"]
        if spec.get("rotor"):
            sides = (1, -1) if spec.get("dual") else (1,)
            for s in sides:
                self.add(caliper(axle, spec["rotor"], s * 0.067, angle=158, material=d.get("caliper", "caliper_black" if not spec.get("dual") else "caliper_gold")))

    def swingarm(self):
        d = self.d
        pv = self.pivot
        axle = v(0, 0, self.rr)
        if d.get("single_arm"):
            self.add(loft_x([(pv.x, pv.z, 0.03, 0.06, 0.06, 3, -0.11), (0.05, self.rr, 0.03, 0.05, 0.05, 3, -0.11)], "engine", count=12))
        else:
            for side in (-1, 1):
                self.add(sweep([v(pv.x, side * 0.1, pv.z), v(0.01, side * 0.1, self.rr)], 0.022 if d.get("frame") in ("spar", "trellis") else 0.018, d.get("arm_paint", "frame_black"), per=1, segments=12))
        if d.get("shocks", True):
            low = v(0.04, 0.115, self.rr + 0.03)
            high = v(0.2, 0.105, self.seat_z - 0.1)
            self.add(shock(low, high, body_r=0.019, spring_r=0.03, wire_r=0.0048, coils=8, spring_material=d.get("spring", "chrome"), body="chrome"), mirror=True)
        y = self.chain_side * 0.09
        front = v(pv.x - 0.06, y, pv.z - 0.03)
        self.add(chain(v(0, y, self.rr), min(0.105, d["rear"]["rim"] * INCH / 2 * 0.5) + 0.004, front, 0.04, y, detail="links"))
        self.add(disc(front, (0, 1, 0), 0.085, 0.03, d.get("engine_paint", "engine"), segments=24))
        spec = self.d["rear"]
        if spec.get("rotor"):
            self.add(caliper(axle, spec["rotor"], -0.077, angle=215, span=0.07, height=0.042, width=0.045, material="caliper_black"))

    def motor(self):
        d = self.d
        e = self.engine
        kind = d.get("engine", "single")
        finish = d.get("engine_paint", "engine")
        black = d.get("barrel_paint", "engine_black")
        case_len = d.get("case_len", 0.36)
        case_w = d.get("case_w", 0.2)
        half = case_len / 2
        outline = [(e.x - half, e.z - 0.04), (e.x - half * 0.7, e.z - 0.11), (e.x + half * 0.5, e.z - 0.11), (e.x + half, e.z - 0.05), (e.x + half * 0.9, e.z + 0.08), (e.x + half * 0.2, e.z + 0.11), (e.x - half * 0.6, e.z + 0.11), (e.x - half, e.z + 0.05)]
        self.add(extrude_outline(outline, -case_w / 2, case_w / 2, finish, round=0.02, count=40, smooth=True))
        self.add(cover(e + v(-0.02, -case_w / 2, 0.0), 0.105, 0.035, finish, axis=(0, -1, 0)))
        self.add(cover(e + v(0.1, case_w / 2, -0.02), 0.08, 0.03, finish, axis=(0, 1, 0)))
        tilt = math.radians(d.get("tilt", 10))
        up = v(math.sin(tilt), 0, math.cos(tilt))
        self.exhaust_ports = []
        if kind in ("single", "twin", "two_stroke", "lc_single"):
            cylinders = [0.0] if kind != "twin" else [-0.055, 0.055]
            height = d.get("barrel", 0.2)
            radius = d.get("bore", 0.06 if kind == "single" else 0.05)
            for y in cylinders:
                base = e + v(0.06, y, 0.08)
                top = base + up * height
                if kind == "lc_single":
                    self.add(sweep([base, top], radius + 0.01, black, per=1, segments=16))
                else:
                    self.add(finned(base, up, height, (radius * 0.85, radius * 0.85), (radius + 0.03, radius + 0.022), d.get("fins", 9), black, "fin_edge", shape="square", corner=0.3))
                head = top + up * 0.05
                self.add(finned(top, up, 0.09, (radius * 0.9, radius * 0.9), (0.08, 0.07 if kind != "twin" else 0.055), 3, finish, finish, shape="square", corner=0.35, pitch_ratio=0.5, taper=0.92))
                if d.get("tappet", False):
                    self.add(box(head + up * 0.06 + v(-0.01, 0, 0), (0.12, 0.08, 0.05), "chrome", bevel=0.02))
                self.exhaust_ports.append(head + v(0.08, y, -0.02))
            self.add(sweep([e + v(-0.06, 0, 0.12), e + v(-0.16, 0, 0.24), e + v(-0.22, 0, 0.3)], 0.03, "engine_black", per=3))
            if kind == "lc_single":
                self.add(box(v(self.head_low.x - 0.14, 0, e.z + 0.2), (0.05, 0.28, 0.24), "grille", rotation=None, bevel=0.01))
        elif kind == "vtwin":
            for angle, offset in ((math.radians(22.5), 0.06), (math.radians(-22.5), -0.06)):
                axis = v(math.sin(angle), 0, math.cos(angle))
                base = e + v(offset, 0, 0.1)
                self.add(finned(base, axis, 0.24, (0.055, 0.055), (0.085, 0.075), 10, black, "fin_edge", shape="round"))
                top = base + axis * 0.24
                self.add(box(top + axis * 0.05, (0.15, 0.13, 0.09), "chrome", bevel=0.03))
                self.exhaust_ports.append(top + axis * 0.03 + v(0, -0.06, 0))
            self.add(cover(e + v(0, -0.15, 0.32), 0.11, 0.05, "chrome", axis=(0, -1, 0)))
        elif kind == "boxer":
            for side in (-1, 1):
                base = e + v(0.06, side * 0.1, 0.12)
                axis = v(0.12, side * 1.0, 0.08)
                self.add(finned(base, axis, 0.2, (0.05, 0.05), (0.075, 0.07), 5, finish, "fin_edge", shape="round", front=(1, 0, 0)))
                top = base + axis.normalized() * 0.2
                self.add(box(top + v(0.01, side * 0.035, 0), (0.15, 0.07, 0.13), "engine_black", bevel=0.025))
                self.exhaust_ports.append(top + v(0.06, 0, -0.04))
        else:
            width = 0.3 if kind == "inline4" else 0.26
            self.add(box(e + v(0.05, 0, 0.18), (0.24, width, 0.2), black, bevel=0.03))
            self.add(box(v(self.head_low.x - 0.14, 0, e.z + 0.22), (0.05, width + 0.06, 0.3), "grille", bevel=0.01))
            count = 4 if kind in ("inline4", "v4") else 3
            for k in range(count):
                y = (k - (count - 1) / 2) * 0.06
                self.exhaust_ports.append(e + v(0.18, y, 0.12))

    def tank(self):
        d = self.d
        length = d.get("tank_len", 0.52)
        width = d.get("tank_w", 0.15)
        shape = d.get("tank_shape", "teardrop")
        front = self.head_top.x - 0.02
        rear = front - length
        top = self.tank_top
        n = 2.2 if shape != "angular" else 3.5
        sections = []
        steps = 9
        for k in range(steps + 1):
            t = k / steps
            x = front - length * t
            if shape == "long":
                bulge = math.sin(math.pi * min(1, t * 1.15)) ** 0.5
                z = top - 0.02 - 0.03 * t
            elif shape == "angular":
                bulge = math.sin(math.pi * (0.15 + 0.85 * t)) ** 0.4
                z = top - 0.03 - 0.07 * t
            elif shape == "fat":
                bulge = math.sin(math.pi * (0.1 + 0.85 * t)) ** 0.35
                z = top - 0.04 - 0.04 * t
            else:
                bulge = math.sin(math.pi * (0.06 + 0.86 * t)) ** 0.55
                z = top - 0.035 - 0.06 * t**1.4
            half = max(0.012, width * bulge)
            height = max(0.012, self.d.get("tank_h", 0.2) * (0.3 + 0.7 * bulge))
            sections.append((x, z - height * 0.5, half, height * 0.5, height * 0.5, n))
        self.add(loft_x(sections, d.get("tank_paint", "body"), count=28, along=2))
        self.tank_sections = sections
        if d.get("stripe"):
            for side in (-1, 1):
                points = []
                for k in range(0, 15):
                    a = 2 * math.pi * k / 14
                    x = (front + rear) / 2 + math.cos(a) * length * 0.34
                    section = min(sections, key=lambda s: abs(s[0] - x))
                    z = section[1] + math.sin(a) * section[3] * 0.45
                    points.append(v(x, side * (section[2] * 0.93 + 0.004), z))
                self.add(sweep(points, 0.003, d["stripe"], segments=4, per=3, caps=False))
        if d.get("badge"):
            middle = min(sections, key=lambda s: abs(s[0] - (front + rear) / 2))
            for side in (-1, 1):
                self.add(disc(v(middle[0], side * (middle[2] + 0.002), middle[1] + 0.01), (0, 1, 0), 0.032, 0.006, d["badge"], segments=16))
        if d.get("knee_pads"):
            middle = min(sections, key=lambda s: abs(s[0] - (rear + 0.12)))
            for side in (-1, 1):
                self.add(box(v(middle[0], side * (middle[2] * 0.92), middle[1] - 0.01), (0.1, 0.012, 0.06), "rubber", bevel=0.004))
        self.add(disc(v(front - length * 0.35, 0, sections[3][1] + sections[3][3] + 0.002), (0, 0, 1), 0.025, 0.012, "chrome", segments=14))

    def saddle(self):
        d = self.d
        kind = d.get("seat_kind", "bench")
        start = self.tank_rear() + 0.04
        z = self.seat_z
        material = d.get("seat_paint", "seat")
        self.rider_seat = v(start - 0.16, 0, z)
        if kind == "sprung":
            self.add(loft_x([(start, z - 0.04, 0.05, 0.02, 0.02), (start - 0.06, z - 0.01, 0.12, 0.03, 0.03), (start - 0.2, z, 0.15, 0.045, 0.03), (start - 0.3, z + 0.02, 0.13, 0.03, 0.02)], material, count=16))
            for side in (-1, 1):
                self.add(sweep([v(start - 0.26, side * 0.08, z - 0.01), v(start - 0.26, side * 0.08, z - 0.14)], 0.017, "chrome", per=1, segments=8))
            if d.get("pillion", True):
                self.add(loft_x([(start - 0.4, z - 0.03, 0.08, 0.025, 0.02), (start - 0.48, z - 0.02, 0.12, 0.035, 0.02), (start - 0.62, z - 0.03, 0.1, 0.025, 0.02)], material, count=14))
            self.rider_seat = v(start - 0.2, 0, z + 0.02)
        elif kind == "cafe":
            self.add(loft_x([(start, z - 0.02, 0.1, 0.02, 0.02), (start - 0.12, z, 0.13, 0.035, 0.03), (start - 0.34, z + 0.005, 0.13, 0.035, 0.03), (start - 0.4, z + 0.05, 0.12, 0.05, 0.05)], material, count=16))
            self.add(loft_x([(start - 0.4, z + 0.02, 0.12, 0.06, 0.06), (start - 0.5, z + 0.03, 0.1, 0.06, 0.05), (start - 0.6, z + 0.01, 0.05, 0.035, 0.035)], d.get("tail_paint", "body"), count=16))
            self.rider_seat = v(start - 0.18, 0, z)
        elif kind == "cruiser":
            self.add(loft_x([(start, z - 0.01, 0.1, 0.02, 0.03), (start - 0.12, z + 0.0, 0.17, 0.04, 0.04), (start - 0.26, z + 0.05, 0.16, 0.05, 0.05), (start - 0.34, z + 0.09, 0.12, 0.03, 0.06)], material, count=18))
            if d.get("pillion", True):
                self.add(loft_x([(start - 0.4, z + 0.05, 0.08, 0.025, 0.03), (start - 0.5, z + 0.07, 0.11, 0.035, 0.03), (start - 0.62, z + 0.08, 0.08, 0.03, 0.03)], material, count=14))
            self.rider_seat = v(start - 0.18, 0, z + 0.01)
        elif kind == "sport":
            self.add(loft_x([(start, z - 0.02, 0.1, 0.02, 0.03), (start - 0.18, z, 0.12, 0.03, 0.04), (start - 0.3, z + 0.02, 0.1, 0.03, 0.04)], material, count=14))
            self.add(loft_x([(start - 0.22, z - 0.06, 0.13, 0.06, 0.06, 2.6), (start - 0.4, z + 0.04, 0.1, 0.07, 0.07, 2.6), (start - 0.62, z + 0.1, 0.05, 0.04, 0.05, 2.6)], d.get("tail_paint", "body"), count=16))
            self.rider_seat = v(start - 0.14, 0, z + 0.01)
        else:
            length = d.get("seat_len", 0.62)
            self.add(loft_x([(start, z - 0.025, 0.09, 0.02, 0.02, 2.5), (start - 0.08, z, 0.14, 0.035, 0.035, 2.5), (start - length * 0.6, z + 0.01, 0.14, 0.04, 0.035, 2.5), (start - length, z + 0.015, 0.12, 0.035, 0.03, 2.5), (start - length - 0.03, z, 0.08, 0.02, 0.02, 2.5)], material, count=18))
            self.rider_seat = v(start - 0.17, 0, z + 0.01)
        if d.get("side_panel", True) and kind not in ("sport",):
            self.add(box(v(start - 0.12, 0, z - 0.17), (0.22, 0.24, 0.18), d.get("panel_paint", "body"), bevel=0.03))
        if d.get("grab", False):
            for side in (-1, 1):
                self.add(sweep([v(start - 0.38, side * 0.13, z - 0.02), v(start - 0.62, side * 0.13, z), v(start - 0.66, 0, z + 0.01)], 0.009, "chrome"))

    def fenders(self):
        d = self.d
        kind = d.get("fenders", "classic")
        for which, centre, radius, angles, material in (
            ("front", v(self.wb, 0, self.fr), self.fr, d.get("front_fender", (-10, 125)), d.get("front_fender_paint", d.get("fender_paint", "body"))),
            ("rear", v(0, 0, self.rr), self.rr, d.get("rear_fender", (35, 170)), d.get("fender_paint", "body")),
        ):
            if kind == "none" or (which == "front" and d.get("beak")):
                continue
            width = (d["front"] if which == "front" else d["rear"])["width"] + 0.035
            valance = 0.05 if kind == "valanced" else 0.02
            gap = 0.03 if which == "front" else 0.04
            if which == "rear" and d.get("hugger"):
                gap = 0.03
            grid = []
            a0, a1 = angles
            steps = 18
            for k in range(steps + 1):
                a = math.radians(a0 + (a1 - a0) * k / steps)
                row = []
                for j in range(9):
                    s = -1 + 2 * j / 8
                    inset = valance * abs(s) ** 3
                    r = radius + gap - inset + 0.012 * (1 - s * s)
                    row.append(centre + v(math.cos(a) * r, s * width / 2, math.sin(a) * r))
                grid.append(row)
            self.add(shell(grid, 0.004, material))
        if d.get("beak"):
            base = self.head_low + v(0.12, 0, -0.08)
            self.add(loft_x([(base.x - 0.02, base.z, 0.07, 0.04, 0.03), (base.x + 0.14, base.z - 0.06, 0.07, 0.03, 0.02), (base.x + 0.26, base.z - 0.14, 0.05, 0.02, 0.015)], d.get("beak_paint", "body"), count=14))

    def lamp(self):
        d = self.d
        kind = d.get("lamp", "round")
        if kind == "none":
            return
        centre = self.head_low + v(0.14, 0, d.get("lamp_drop", 0.0))
        radius = d.get("lamp_r", 0.09)
        if kind in ("round", "casquette", "nacelle"):
            body, lens = headlamp(centre, (1, 0, 0), radius, depth=0.11, shell=d.get("lamp_paint", "chrome"), bezel="chrome")
            self.add(body)
            self.add(lens, "Headlights")
            if kind == "casquette":
                self.add(loft_x([(centre.x - 0.18, centre.z + 0.02, 0.11, 0.09, 0.06), (centre.x - 0.06, centre.z + 0.01, 0.11, 0.1, 0.08), (centre.x - 0.01, centre.z, 0.1, 0.1, 0.09)], d.get("casquette_paint", "body"), count=18))
                for side in (-1, 1):
                    self.add(ellipsoid(centre + v(-0.06, side * 0.1, 0.06), 0.018, "lens_clear", count=10, rows=5))
            for side in (-1, 1):
                self.add(ellipsoid(centre + v(-0.08, side * 0.17, -0.02), (0.028, 0.02, 0.02), "lens_amber", count=10, rows=5))
        elif kind == "adv":
            self.add(loft_x([(centre.x - 0.2, centre.z + 0.04, 0.12, 0.12, 0.08, 2.6), (centre.x - 0.06, centre.z + 0.02, 0.13, 0.13, 0.1, 2.6), (centre.x + 0.02, centre.z, 0.1, 0.11, 0.09, 2.6)], d.get("lamp_paint", "body"), count=18))
            self.add(disc(centre + v(0.025, 0, 0.0), (1, 0, 0), radius, 0.01, "lens_head", segments=24), "Headlights")
            screen = d.get("screen", 0.3)
            self.add(shell([[centre + v(-0.04 - 0.02 * k, (j - 2) * 0.06, 0.1 + screen * k / 4) for j in range(5)] for k in range(5)], 0.004, "cover"))
        elif kind == "sport":
            if not d.get("fairing"):
                self.add(loft_x([(centre.x - 0.06, centre.z + 0.02, 0.1, 0.08, 0.07, 2.6), (centre.x + 0.04, centre.z - 0.01, 0.11, 0.07, 0.08, 2.6), (centre.x + 0.09, centre.z - 0.02, 0.08, 0.05, 0.06, 2.6)], d.get("lamp_paint", "trim_black"), count=16))
                centre = centre + v(0.04, 0, 0.0)
            for side in (-1, 1):
                self.add(box(centre + v(0.06, side * 0.07, -0.02), (0.02, 0.08, 0.025), "lens_head", bevel=0.004), "Headlights")
        elif kind == "square":
            self.add(box(centre, (0.08, 0.15, 0.11), d.get("lamp_paint", "trim_black"), bevel=0.02))
            self.add(box(centre + v(0.04, 0, 0), (0.01, 0.13, 0.09), "lens_head", bevel=0.005), "Headlights")
        tail = v(-0.02 - d.get("tail_reach", 0.24), 0, self.rr + d.get("tail_lift", 0.3))
        if d.get("seat_kind") == "sport":
            tail = v(self.tank_rear() - 0.6, 0, self.seat_z + 0.08)
        self.add(box(tail, (0.04, 0.09, 0.04), "lens_tail", bevel=0.01), "Taillights")
        for side in (-1, 1):
            self.add(ellipsoid(tail + v(0.02, side * 0.12, -0.02), (0.022, 0.016, 0.016), "lens_amber", count=10, rows=5))

    def controls(self):
        d = self.d
        kind = d.get("bars", "tall")
        clamp = self.head_top + self.fork_dir * 0.04
        width = d.get("bar_width", 0.36)
        if kind == "clipon":
            grips = [clamp + v(-0.06, side * width, -0.08) for side in (-1, 1)]
            for side, point in zip((-1, 1), grips):
                self.add(sweep([clamp + v(0, side * 0.1, -0.06), point], 0.011, "engine_black", per=1))
        else:
            rise, back = {"tall": (0.12, -0.12), "flat": (0.06, -0.06), "pullback": (0.12, -0.24), "wide": (0.1, -0.08), "ape": (0.3, -0.18)}[kind]
            grips = [clamp + v(back, side * width, rise) for side in (-1, 1)]
            self.add(sweep([grips[0], clamp + v(back * 0.4, -width * 0.6, rise * 0.9), clamp + v(0, 0, rise * 0.5), clamp + v(back * 0.4, width * 0.6, rise * 0.9), grips[1]], 0.011, d.get("bar_paint", "chrome")))
        for point in grips:
            self.add(grip(point, point + v(0, math.copysign(0.12, point.y), 0), 0.017))
        self.grips = [g + v(0, math.copysign(0.065, g.y), 0) for g in grips]
        if d.get("mirrors", True):
            for point in grips:
                stem = point + v(0.04, -math.copysign(0.05, point.y), 0.0)
                head = stem + v(0.02, math.copysign(0.08, point.y), 0.17)
                self.add(mirror(stem, head, 0.045))
        pod = clamp + v(0.03, 0, 0.06)
        self.add(disc(pod, (0.6, 0, 1), 0.05, 0.035, "trim_black", segments=18))
        if d.get("twin_clocks"):
            self.add(disc(pod + v(0, -0.06, 0), (0.6, 0, 1), 0.045, 0.035, "trim_black", segments=18))
        pegs = {"mid": v(self.pivot.x + 0.02, 0, 0.32), "forward": v(self.engine.x + 0.3, 0, 0.3), "rear": v(self.pivot.x - 0.08, 0, 0.4)}[d.get("pegs", "mid")]
        self.pegs = [pegs + v(0, side * 0.19, 0) for side in (-1, 1)]
        for peg in self.pegs:
            self.add(sweep([peg - v(0, math.copysign(0.07, peg.y), 0), peg + v(0, math.copysign(0.04, peg.y), 0)], 0.014, "rubber", per=1, segments=8))

    def header(self, port, side, under=0.2):
        e = self.engine
        return [port, port + v(0.04, side * 0.03, -0.06), v(port.x + 0.02, side * 0.1, e.z - 0.04), v(e.x + 0.02, side * 0.14, under)]

    def muffler(self, start, end, r0, r1, material, tip="chrome", slash=False):
        start = Vector(start)
        end = Vector(end)
        axis = end - start
        length = axis.length
        profile = [(0, 0), (r0 * 0.6, 0), (r0, length * 0.08), (r1, length), (r1 * 0.82 if not slash else r1 * 0.9, length + 0.012), (r1 * 0.55, length + 0.014), (r1 * 0.45, length - 0.02), (0, length - 0.02)]
        self.add(lathe(profile, [material] * 3 + [tip] * 5, origin=start, axis=axis, segments=20))

    def pipes(self):
        d = self.d
        kind = d.get("exhaust", "peashooter")
        finish = d.get("pipe", "chrome")
        e = self.engine
        ports = self.exhaust_ports or [e + v(0.15, 0, 0.3)]
        pv = self.pivot
        if kind in ("peashooter", "twin", "cruiser", "slash"):
            sides = [-1] if kind in ("peashooter", "cruiser", "slash") and len(ports) == 1 else [-1, 1]
            for index, side in enumerate(sides):
                port = ports[min(index, len(ports) - 1)]
                low = 0.2 if kind != "cruiser" else 0.18
                path = self.header(port, side, low) + [v(pv.x - 0.06, side * 0.16, low + 0.03)]
                self.add(sweep(path, 0.021, finish, per=5))
                rise = d.get("pipe_rise", 0.12 if kind != "cruiser" else 0.07)
                self.muffler(v(pv.x - 0.06, side * 0.16, low + 0.03), v(-0.16, side * 0.17, low + 0.03 + rise), 0.042, d.get("tip_r", 0.036), finish, slash=kind == "slash")
        elif kind == "upswept":
            port = ports[0]
            path = self.header(port, -1, 0.24) + [v(pv.x - 0.02, -0.16, 0.3), v(pv.x - 0.14, -0.17, self.seat_z - 0.26)]
            self.add(sweep(path, 0.021, finish, per=5))
            self.muffler(v(pv.x - 0.14, -0.17, self.seat_z - 0.26), v(-0.05, -0.17, self.seat_z - 0.14), 0.045, 0.04, d.get("can", "trim_black"))
        elif kind == "two_into_one":
            for index, port in enumerate(ports):
                side = -1 if index == 0 else 1
                self.add(sweep(self.header(port, side, 0.18) + [v(e.x - 0.08, -0.08, 0.15), v(pv.x - 0.04, -0.15, 0.22)], 0.02, finish, per=5))
            self.muffler(v(pv.x - 0.04, -0.15, 0.22), v(-0.1, -0.17, 0.36), 0.055, 0.05, d.get("can", "trim_black"))
        elif kind == "shotgun":
            for index, port in enumerate(ports):
                low = 0.2 + index * 0.09
                self.add(sweep([port, port + v(0.05, -0.08, -0.06), v(e.x + 0.05, -0.17, low + 0.03), v(pv.x, -0.18, low)], 0.022, finish, per=5))
                self.muffler(v(pv.x, -0.18, low), v(-0.24, -0.18, low + 0.07), 0.04, 0.038, finish)
        elif kind == "side_short":
            for port in ports:
                self.add(sweep([port, port + v(0.05, 0, -0.12), v(e.x + 0.1, port.y * 0.5, 0.17)], 0.018, finish, per=4))
            self.add(box(v(e.x, 0, 0.16), (0.26, 0.2, 0.08), finish, bevel=0.02))
            self.muffler(v(e.x - 0.12, -0.12, 0.18), v(pv.x - 0.12, -0.17, 0.34), 0.05, 0.045, d.get("can", "rim_dark"))
        elif kind == "expansion":
            port = ports[0]
            path = [port, port + v(0.06, -0.03, -0.08), v(e.x + 0.12, -0.08, 0.2), v(e.x - 0.08, -0.12, 0.17), v(pv.x - 0.1, -0.15, 0.22), v(pv.x - 0.2, -0.16, 0.25)]
            self.add(sweep(path, lambda t: 0.02 + 0.035 * math.sin(math.pi * min(1, t * 1.25)) ** 1.5, finish, per=6, segments=14))
            self.muffler(v(pv.x - 0.2, -0.16, 0.25), v(-0.14, -0.16, 0.34), 0.028, 0.025, finish)

    def fairing(self):
        d = self.d
        h = self.head_top
        e = self.engine
        paint = d.get("fairing_paint", "body")
        nose = h.x + 0.36
        self.add(
            loft_x(
                [
                    (nose, h.z - 0.1, 0.03, 0.02, 0.03, 2.4),
                    (nose - 0.06, h.z - 0.08, 0.1, 0.07, 0.08, 2.4),
                    (nose - 0.2, h.z - 0.07, 0.17, 0.11, 0.17, 2.6),
                    (h.x - 0.02, h.z - 0.14, 0.2, 0.12, 0.3, 2.8),
                    (e.x + 0.16, e.z + 0.14, 0.2, 0.18, 0.2, 2.8),
                    (e.x - 0.04, e.z + 0.1, 0.17, 0.16, 0.18, 2.8),
                    (e.x - 0.12, e.z + 0.08, 0.1, 0.1, 0.12, 2.8),
                ],
                paint,
                count=28,
            )
        )
        self.add(loft_x([(e.x + 0.24, 0.24, 0.14, 0.06, 0.08, 2.6), (e.x - 0.1, 0.2, 0.13, 0.06, 0.07, 2.6)], paint, count=16))
        base = v(nose - 0.12, 0, h.z + 0.02)
        self.add(shell([[base + v(-0.07 * k, (j - 2) * 0.045 * (1 + 0.15 * k), 0.035 * k - 0.012 * abs(j - 2)) for j in range(5)] for k in range(5)], 0.004, "cover"))
        for side in (-1, 1):
            self.add(box(v(nose - 0.08, side * 0.07, h.z - 0.07), (0.05, 0.07, 0.02), "lens_head", bevel=0.006), "Headlights")

    def crash_bars(self):
        e = self.engine
        h = self.head_low
        for side in (-1, 1):
            self.add(sweep([h + v(-0.05, side * 0.06, -0.06), v(e.x + 0.2, side * 0.2, e.z + 0.2), v(e.x + 0.14, side * 0.22, e.z - 0.02), v(e.x - 0.08, side * 0.12, 0.2)], 0.012, "frame_black", per=5))

    def rack(self):
        z = self.seat_z
        start = self.tank_rear() - 0.5
        for side in (-1, 1):
            self.add(sweep([v(start, side * 0.1, z + 0.02), v(start - 0.3, side * 0.1, z + 0.02)], 0.01, "frame_black", per=1))
        for k in range(4):
            self.add(sweep([v(start - 0.1 * k, -0.1, z + 0.02), v(start - 0.1 * k, 0.1, z + 0.02)], 0.008, "frame_black", per=1))

    def radiator_shrouds(self):
        e = self.engine
        h = self.head_low
        for side in (-1, 1):
            self.add(loft_x([(h.x - 0.06, e.z + 0.34, 0.012, 0.09, 0.07, 3, side * 0.17), (e.x + 0.08, e.z + 0.28, 0.012, 0.07, 0.07, 3, side * 0.17)], self.d.get("shroud_paint", "body"), count=10))

    def bags(self):
        z = self.seat_z
        for side in (-1, 1):
            self.add(box(v(-0.05, side * 0.24, z - 0.2), (0.38, 0.14, 0.26), "jacket", bevel=0.04))

    def rider(self):
        outfit, helmet_kind = RIDERS[self.d.get("rider", "classic")]
        foot = "arch" if self.d.get("pegs") == "forward" else "ball"
        self.rig.rider(self.rider_seat, self.grips, self.pegs, outfit=self.d.get("outfit", outfit), helmet=self.d.get("helmet", helmet_kind), foot=foot)
