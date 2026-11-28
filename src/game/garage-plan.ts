import { garageLayout } from './garages'

export interface Spot {
  u: number
  v: number
}

export interface Rect {
  u0: number
  u1: number
  v0: number
  v1: number
}

export interface BayCar {
  halfWidth: number
  front: number
  rear: number
  height: number
  clearance: number
  wheelbase: number
  lifts: boolean
  sill?: number
}

export interface BayWheel {
  u: number
  v: number
  radius: number
  width: number
}

export const bayRoom = {
  wall: 0.15,
  height: 5.2,
  post: 1.75,
  postSize: 0.32,
  postHeight: 3.6,
} as const

export const crewSpace = {
  body: 0.3,
  laden: 0.42,
  lane: 2.42,
  tail: 0.85,
  wheel: 0.66,
  staged: 0.78,
  scrub: 1.62,
  apart: 0.38,
} as const

export const liftGeometry = {
  rest: 0.07,
  pad: 0.05,
  arm: 1.18,
  tucked: 0.62,
  pivot: 1.52,
  carriage: 0.42,
  longest: 1.22,
  beam: 3.66,
  inset: 0.2,
  rise: 0.62,
  high: 1.72,
  headroom: 1.8,
  droop: 0.07,
} as const

const { bay, front, back, half } = garageLayout

export const bayFurniture: readonly Rect[] = [
  { u0: -8.63, u1: -5.97, v0: back - 1.13, v1: back - 0.15 },
  { u0: -2.82, u1: 0.42, v0: back - 1.05, v1: back - 0.15 },
  { u0: 1.02, u1: 2.56, v0: back - 1.1, v1: back - 0.15 },
  { u0: 7.38, u1: 8.62, v0: front + 2.28, v1: front + 4.72 },
  { u0: -8.56, u1: -7.84, v0: front + 0.84, v1: front + 1.56 },
]

export const bayPosts: readonly Rect[] = [-1, 1].map((side) => ({
  u0: bay.u + side * bayRoom.post - bayRoom.postSize / 2,
  u1: bay.u + side * bayRoom.post + bayRoom.postSize / 2,
  v0: bay.v - bayRoom.postSize / 2,
  v1: bay.v + bayRoom.postSize / 2,
}))

export const bayLifts: readonly Rect[] = [-1, 1].map((side) => {
  const inner = bay.u + side * (liftGeometry.pivot - 0.06)
  const outer = bay.u + side * (bayRoom.post + liftGeometry.carriage / 2)
  const reach = liftGeometry.tucked + 0.08
  return {
    u0: Math.min(inner, outer),
    u1: Math.max(inner, outer),
    v0: bay.v - reach,
    v1: bay.v + reach,
  }
})

export const bayInterior: Rect = {
  u0: -half + bayRoom.wall,
  u1: half - bayRoom.wall,
  v0: front + bayRoom.wall,
  v1: back - 2 * bayRoom.wall,
}

export function bayCentre(car: Pick<BayCar, 'front'>) {
  return Math.min(bay.v, bayInterior.v1 - 0.45 - car.front)
}

export function carRect(car: BayCar): Rect {
  const centre = bayCentre(car)
  return {
    u0: bay.u - car.halfWidth,
    u1: bay.u + car.halfWidth,
    v0: centre - car.rear,
    v1: centre + car.front,
  }
}

export function grow(rect: Rect, margin: number): Rect {
  return {
    u0: rect.u0 - margin,
    u1: rect.u1 + margin,
    v0: rect.v0 - margin,
    v1: rect.v1 + margin,
  }
}

export function inside(rect: Rect, spot: Spot) {
  return spot.u > rect.u0 && spot.u < rect.u1 && spot.v > rect.v0 && spot.v < rect.v1
}

export function crosses(rect: Rect, from: Spot, to: Spot) {
  let enter = 0
  let exit = 1
  const du = to.u - from.u
  const dv = to.v - from.v
  for (const [delta, start, low, high] of [
    [du, from.u, rect.u0, rect.u1],
    [dv, from.v, rect.v0, rect.v1],
  ] as const) {
    if (Math.abs(delta) < 1e-9) {
      if (start <= low || start >= high) return false
      continue
    }
    const a = (low - start) / delta
    const b = (high - start) / delta
    enter = Math.max(enter, Math.min(a, b))
    exit = Math.min(exit, Math.max(a, b))
    if (enter >= exit) return false
  }
  return true
}

export function distanceToRect(rect: Rect, spot: Spot) {
  const du = Math.max(rect.u0 - spot.u, 0, spot.u - rect.u1)
  const dv = Math.max(rect.v0 - spot.v, 0, spot.v - rect.v1)
  if (du > 0 || dv > 0) return Math.hypot(du, dv)
  return -Math.min(spot.u - rect.u0, rect.u1 - spot.u, spot.v - rect.v0, rect.v1 - spot.v)
}

export type CrewSide = 1 | -1

export interface BayPlan {
  car: Rect
  solids: Rect[]
  props: Rect[]
  tail: number
  nose: number
  lane(side: CrewSide): number
  home(side: CrewSide): Spot
  face(side: CrewSide): Spot
  stage(side: CrewSide, v: number): Spot
  fresh(side: CrewSide, v: number): Spot
  spent(side: CrewSide, v: number): Spot
}

export function bayPlan(car: BayCar): BayPlan {
  const rect = carRect(car)
  const reach = Math.max(
    crewSpace.lane,
    car.halfWidth + crewSpace.body + 0.45,
    bayRoom.post + liftGeometry.carriage / 2 + crewSpace.laden + 0.02,
  )
  const lane = (side: CrewSide) =>
    side > 0 ? bay.u + reach : Math.max(bay.u - reach, bayInterior.u0 + 1.55)
  const centre = rect.v0 + car.rear
  return {
    car: rect,
    solids: [rect, ...bayLifts, ...bayFurniture],
    props: [],
    tail: rect.v0 - crewSpace.tail,
    nose: Math.min(rect.v1, back - 1.13 - crewSpace.body - 0.06),
    lane,
    home: (side) =>
      side > 0 ? { u: lane(1) + 3.6, v: back - 2.5 } : { u: lane(-1), v: centre + 1.9 },
    face: () => ({ u: bay.u, v: bay.v }),
    stage: (side, v) => ({ u: lane(side), v }),
    fresh: (side, v) => ({ u: lane(side) + side * crewSpace.staged, v: v + crewSpace.apart }),
    spent: (side, v) => ({ u: lane(side) + side * crewSpace.staged, v: v - crewSpace.apart }),
  }
}

export function wheelSpot(side: CrewSide, wheel: BayWheel): Spot {
  return { u: wheel.u + side * (wheel.width / 2 + crewSpace.wheel), v: wheel.v }
}

export function crewRoom(side: CrewSide | 0, margin: number): Rect {
  const room = grow(bayInterior, -margin)
  if (side > 0) room.u0 = Math.max(room.u0, bay.u + crewSpace.body + 0.04)
  if (side < 0) room.u1 = Math.min(room.u1, bay.u - crewSpace.body - 0.04)
  return room
}

function within(room: Rect, spot: Spot) {
  return spot.u >= room.u0 && spot.u <= room.u1 && spot.v >= room.v0 && spot.v <= room.v1
}

export function legClear(solids: readonly Rect[], from: Spot, to: Spot, margin: number) {
  for (const solid of solids) if (crosses(grow(solid, margin), from, to)) return false
  return true
}

export function routeClear(solids: readonly Rect[], points: readonly Spot[], margin: number) {
  for (let index = 1; index < points.length; index++)
    if (!legClear(solids, points[index - 1] as Spot, points[index] as Spot, margin)) return false
  return true
}

export function freeSpot(spot: Spot, solids: readonly Rect[], room: Rect, margin: number): Spot {
  const free = {
    u: Math.min(room.u1, Math.max(room.u0, spot.u)),
    v: Math.min(room.v1, Math.max(room.v0, spot.v)),
  }
  const blocked = (spot: Spot) => {
    if (!within(room, spot)) return true
    for (const solid of solids) if (inside(grow(solid, margin + 0.004), spot)) return true
    return false
  }
  if (!blocked(free)) return free
  let best: Spot | null = null
  let nearest = Number.POSITIVE_INFINITY
  for (const solid of solids) {
    const wide = grow(solid, margin + 0.012)
    const edges = [
      { u: wide.u0, v: free.v },
      { u: wide.u1, v: free.v },
      { u: free.u, v: wide.v0 },
      { u: free.u, v: wide.v1 },
      { u: wide.u0, v: wide.v0 },
      { u: wide.u0, v: wide.v1 },
      { u: wide.u1, v: wide.v0 },
      { u: wide.u1, v: wide.v1 },
    ]
    for (const edge of edges) {
      const far = Math.hypot(edge.u - free.u, edge.v - free.v)
      if (far >= nearest || blocked(edge)) continue
      nearest = far
      best = edge
    }
  }
  return best ?? free
}

export function crewRoute(
  from: Spot,
  to: Spot,
  solids: readonly Rect[],
  room: Rect,
  margin: number,
): Spot[] | null {
  if (Math.hypot(to.u - from.u, to.v - from.v) < 0.02) return [to]
  const tight = margin - 0.004
  const open = (spot: Spot) => {
    if (!within(grow(room, 0.01), spot)) return false
    for (const solid of solids) if (inside(grow(solid, tight), spot)) return false
    return true
  }
  if (legClear(solids, from, to, tight)) return [to]
  const nodes: Spot[] = [from, to]
  for (const solid of solids) {
    const wide = grow(solid, margin + 0.012)
    for (const corner of [
      { u: wide.u0, v: wide.v0 },
      { u: wide.u0, v: wide.v1 },
      { u: wide.u1, v: wide.v0 },
      { u: wide.u1, v: wide.v1 },
    ])
      if (open(corner)) nodes.push(corner)
  }
  const count = nodes.length
  const cost = new Array<number>(count).fill(Number.POSITIVE_INFINITY)
  const before = new Array<number>(count).fill(-1)
  const done = new Array<boolean>(count).fill(false)
  cost[0] = 0
  for (let pass = 0; pass < count; pass++) {
    let best = -1
    for (let index = 0; index < count; index++)
      if (!done[index] && (best < 0 || (cost[index] as number) < (cost[best] as number)))
        best = index
    if (best < 0 || cost[best] === Number.POSITIVE_INFINITY) break
    if (best === 1) break
    done[best] = true
    const here = nodes[best] as Spot
    for (let index = 1; index < count; index++) {
      if (done[index]) continue
      const there = nodes[index] as Spot
      const length = Math.hypot(there.u - here.u, there.v - here.v)
      const total = (cost[best] as number) + length
      if (total >= (cost[index] as number)) continue
      if (!legClear(solids, here, there, tight)) continue
      cost[index] = total
      before[index] = best
    }
  }
  if (before[1] === -1) return null
  const route: Spot[] = []
  for (let index = 1; index > 0; index = before[index] as number)
    route.unshift(nodes[index] as Spot)
  return route
}

export function routeLength(from: Spot, points: readonly Spot[]) {
  let total = 0
  let last = from
  for (const point of points) {
    total += Math.hypot(point.u - last.u, point.v - last.v)
    last = point
  }
  return total
}

export interface LiftReach {
  angle: number
  length: number
  across: number
  along: number
}

export function liftReach(car: BayCar): LiftReach {
  const across = Math.max(0.35, car.halfWidth - liftGeometry.inset)
  const inward = Math.max(0.12, liftGeometry.pivot - across)
  const most = Math.sqrt(Math.max(0.01, liftGeometry.longest ** 2 - inward ** 2))
  const least = Math.sqrt(Math.max(0.01, (liftGeometry.tucked + 0.06) ** 2 - inward ** 2))
  const along = Math.min(most, Math.max(least, car.wheelbase * 0.3))
  return {
    angle: Math.atan2(inward, along),
    length: Math.hypot(inward, along),
    across: liftGeometry.pivot - inward,
    along,
  }
}

export interface LiftPose {
  arm: number
  car: number
  total: number
}

export function liftRise(car: BayCar, wanted: number) {
  return Math.max(0.3, Math.min(wanted, liftGeometry.beam - 0.25 - car.height))
}

export function liftPose(
  travel: number,
  car: BayCar,
  rise: number = liftGeometry.rise,
  target: LiftPose = { arm: 0, car: 0, total: 0 },
) {
  const sill = car.sill ?? car.clearance
  const touch = Math.max(0, sill - liftGeometry.rest - liftGeometry.pad)
  const total = touch + rise
  const raised = Math.min(1, Math.max(0, travel)) * total
  target.arm = liftGeometry.rest + raised
  target.car = Math.max(0, raised - touch)
  target.total = total
  return target
}

export const cameraRoom = {
  margin: 0.55,
  floor: 0.4,
  ceiling: 0.7,
  near: bay.u + 1.4,
  fov: 50,
  clear: 0.45,
  ease: 1.5,
  jamb: 0.85,
  lens: 0.4,
  post: 0.6,
} as const

export interface Eye {
  u: number
  v: number
  y: number
}

export interface Framing {
  eye: Eye
  look: Eye
  fov: number
}

export function cameraInside(u: number, v: number, y: number, target: Eye = { u: 0, v: 0, y: 0 }) {
  target.u = Math.min(bayInterior.u1 - cameraRoom.margin, Math.max(cameraRoom.near, u))
  target.v = Math.min(
    bayInterior.v1 - cameraRoom.margin,
    Math.max(bayInterior.v0 + cameraRoom.margin, v),
  )
  target.y = Math.min(bayRoom.height - cameraRoom.ceiling, Math.max(cameraRoom.floor, y))
  return target
}

export type Shot =
  | 'arrive'
  | 'ready'
  | 'leave'
  | 'rear'
  | 'front'
  | 'hub'
  | 'carry'
  | 'lift'
  | 'under'
  | 'tips'

export const shotFov: Record<Shot, number> = {
  arrive: 54,
  ready: 46,
  leave: 50,
  rear: 46,
  front: 46,
  hub: 40,
  carry: 48,
  lift: 44,
  under: 46,
  tips: 44,
}

export interface ShotScene {
  car: BayCar
  focus: Spot
  height: number
  lift: number
  drift: number
  direction: 1 | -1
  pose: DrivePose
}

function aim(target: Eye, u: number, v: number, y: number) {
  target.u = u
  target.v = v
  target.y = y
}

export function shotFrame(
  shot: Shot,
  scene: ShotScene,
  target: Framing = { eye: { u: 0, v: 0, y: 0 }, look: { u: 0, v: 0, y: 0 }, fov: cameraRoom.fov },
) {
  const { car, focus, lift, drift, pose } = scene
  target.fov = shotFov[shot]
  const centre = bayCentre(car)
  const tail = centre - car.rear
  const { eye, look } = target
  if (shot === 'arrive') {
    const cos = Math.cos(pose.heading)
    const sin = Math.sin(pose.heading)
    aim(eye, pose.u - cos * 6.4 + sin * 1.5, pose.v - sin * 6.4 - cos * 1.5, 1.85)
    aim(look, pose.u + cos * 0.8, pose.v + sin * 0.8, 0.75)
  } else if (shot === 'ready') {
    aim(eye, bay.u + 2.2 + drift * 0.3, front - 1.5 - Math.max(0, car.rear - 2.3), 1.5)
    aim(look, bay.u - 0.1, centre - 0.4, 0.72 + lift * 0.6)
  } else if (shot === 'leave') {
    aim(eye, bay.u + scene.direction * 3.6, front - 5.6, 1.7)
    aim(look, pose.u, pose.v, 0.7)
  } else if (shot === 'rear') {
    cameraInside(bay.u + 3.3, front + 1.5, 1.45 + lift * 0.3, eye)
    aim(look, focus.u, focus.v, scene.height)
  } else if (shot === 'front') {
    cameraInside(bay.u + 3.3, back - 1.65, 1.5 + lift * 0.3, eye)
    aim(look, focus.u, focus.v, scene.height)
  } else if (shot === 'hub') {
    cameraInside(
      focus.u + 2.25,
      focus.v + (focus.v > centre ? -0.25 : 0.25),
      scene.height + 0.12,
      eye,
    )
    aim(look, focus.u, focus.v, scene.height)
  } else if (shot === 'carry') {
    cameraInside(bay.u + 4.4, centre + (focus.v >= centre - 0.2 ? -1 : 1), 1.6, eye)
    aim(look, focus.u, focus.v, scene.height)
  } else if (shot === 'lift') {
    cameraInside(bay.u + 4.6, front + 1, 0.75 + lift * 0.45, eye)
    aim(look, bay.u + 0.6, centre - 0.7, 0.3 + lift * 0.9)
  } else if (shot === 'under') {
    cameraInside(bay.u + 2.9, front + 0.8, 1.15, eye)
    aim(look, focus.u, focus.v, scene.height)
  } else {
    aim(eye, bay.u + 1.7, tail - 2.6, 0.62)
    aim(look, bay.u, tail, 0.42)
  }
  return target
}

export function sightClear(eye: Spot, look: Spot, solids: readonly Rect[], margin: number) {
  return legClear(solids, eye, look, margin)
}

export function doorway(from: Spot, to: Spot): Spot | null {
  if (!legClear(bayLifts, from, to, cameraRoom.post)) {
    const side = Math.sign((from.u + to.u) / 2 - bay.u) || 1
    return { u: bay.u + side * (bayRoom.post + cameraRoom.post + 0.75), v: bay.v }
  }
  const line = front - 0.05
  if (from.v < line === to.v < line) return null
  const t = (line - from.v) / (to.v - from.v)
  const u = from.u + (to.u - from.u) * t
  const reach = (garageLayout.door.to - garageLayout.door.from) / 2 - cameraRoom.jamb
  if (Math.abs(u - bay.u) <= reach) return null
  return { u: bay.u + Math.sign(u - bay.u) * reach, v: front + cameraRoom.margin }
}

export function outsideShot(shot: Shot) {
  return shot === 'arrive' || shot === 'ready' || shot === 'leave'
}

export interface DrivePose {
  u: number
  v: number
  heading: number
}

export interface DriveLeg {
  reverse: boolean
  rolling?: boolean
  length: number
  u: number[]
  v: number[]
  along: number[]
  bend: number[]
}

export interface DriveSample {
  u: number
  v: number
  heading: number
  bend: number
}

export const driveLayout = {
  align: front - 3.4,
  ahead: 5,
  lead: 13,
  back: 58,
  samples: 56,
  yard: { u0: -90, u1: 60, v0: -garageLayout.roadEdge - 3, v1: front - 2.6 },
} as const

function straight(from: Spot, to: Spot, reverse: boolean): DriveLeg {
  const length = Math.hypot(to.u - from.u, to.v - from.v)
  return {
    reverse,
    length,
    u: [from.u, to.u],
    v: [from.v, to.v],
    along: [0, length],
    bend: [0, 0],
  }
}

function swing(from: DrivePose, stop: number, lead = 0): DriveLeg {
  const start = {
    u: from.u + Math.cos(from.heading) * lead,
    v: from.v + Math.sin(from.heading) * lead,
    heading: from.heading,
  }
  const end = { u: bay.u, v: driveLayout.align }
  const span = Math.hypot(end.u - start.u, end.v - start.v)
  const reach = Math.min(9, Math.max(1.2, span * 0.45))
  const a = { u: start.u, v: start.v }
  const b = {
    u: start.u + Math.cos(start.heading) * reach,
    v: start.v + Math.sin(start.heading) * reach,
  }
  const c = { u: end.u, v: end.v - reach }
  const leg: DriveLeg = { reverse: false, length: 0, u: [], v: [], along: [], bend: [] }
  const count = driveLayout.samples
  if (lead > 0) {
    leg.u.push(from.u)
    leg.v.push(from.v)
    leg.along.push(0)
    leg.bend.push(0)
  }
  for (let index = 0; index <= count; index++) {
    const t = index / count
    const r = 1 - t
    const u = r * r * r * a.u + 3 * r * r * t * b.u + 3 * r * t * t * c.u + t * t * t * end.u
    const v = r * r * r * a.v + 3 * r * r * t * b.v + 3 * r * t * t * c.v + t * t * t * end.v
    const du = 3 * r * r * (b.u - a.u) + 6 * r * t * (c.u - b.u) + 3 * t * t * (end.u - c.u)
    const dv = 3 * r * r * (b.v - a.v) + 6 * r * t * (c.v - b.v) + 3 * t * t * (end.v - c.v)
    const ddu = 6 * r * (c.u - 2 * b.u + a.u) + 6 * t * (end.u - 2 * c.u + b.u)
    const ddv = 6 * r * (c.v - 2 * b.v + a.v) + 6 * t * (end.v - 2 * c.v + b.v)
    const pace = Math.hypot(du, dv)
    const last = leg.u.length - 1
    if (last >= 0)
      leg.length += Math.hypot(u - (leg.u[last] as number), v - (leg.v[last] as number))
    leg.u.push(u)
    leg.v.push(v)
    leg.along.push(leg.length)
    leg.bend.push(pace > 1e-4 ? (du * ddv - dv * ddu) / (pace * pace * pace) : 0)
  }
  leg.bend[leg.bend.length - 1] = 0
  const run = stop - driveLayout.align
  leg.u.push(bay.u)
  leg.v.push(stop)
  leg.length += run
  leg.along.push(leg.length)
  leg.bend.push(0)
  return leg
}

export function drivePath(start: DrivePose, speed = 0, stop: number = bay.v): DriveLeg[] {
  const hu = Math.cos(start.heading)
  const hv = Math.sin(start.heading)
  const ahead = (bay.u - start.u) * hu + (driveLayout.align - start.v) * hv
  const across = Math.abs((bay.u - start.u) * hv - (driveLayout.align - start.v) * hu)
  const facing = hv > 0.75 && across < 2.5
  if (ahead >= driveLayout.ahead || (facing && ahead > 0.5)) {
    const drift = Math.max(0.02, Math.abs(hv))
    return [swing(start, stop, Math.max(0, Math.min(ahead - driveLayout.lead, 0.7 / drift)))]
  }
  const legs: DriveLeg[] = []
  let from: Spot = { u: start.u, v: start.v }
  const slide = (speed * speed) / (2 * drivePace.brake)
  if (speed > 0.5 && slide > 0.2) {
    const halt = { u: from.u + hu * slide, v: from.v + hv * slide }
    legs.push(straight(from, halt, false))
    from = halt
  }
  const yard = driveLayout.yard
  let back = Math.min(driveLayout.back, driveLayout.ahead + 1 - ahead + (legs.length ? slide : 0))
  while (back > 0.5) {
    const u = from.u - hu * back
    const v = from.v - hv * back
    if (u > yard.u0 && u < yard.u1 && v > yard.v0 && v < yard.v1) break
    back -= 0.5
  }
  if (back > 0.5) {
    const staged = { u: from.u - hu * back, v: from.v - hv * back }
    legs.push(straight(from, staged, true))
    from = staged
  }
  legs.push(swing({ u: from.u, v: from.v, heading: start.heading }, stop))
  return legs
}

export const exitLayout = {
  lane: 1.5,
  radius: 5.5,
  swing: (70 * Math.PI) / 180,
  runout: 14,
  pause: 0.7,
  step: 0.25,
} as const

function traced(points: Spot[], reverse: boolean, rolling = false): DriveLeg {
  const leg: DriveLeg = { reverse, rolling, length: 0, u: [], v: [], along: [], bend: [] }
  for (const [index, point] of points.entries()) {
    const before = points[index - 1]
    if (before) leg.length += Math.hypot(point.u - before.u, point.v - before.v)
    leg.u.push(point.u)
    leg.v.push(point.v)
    leg.along.push(leg.length)
    const after = points[index + 1]
    let bend = 0
    if (before && after) {
      const au = point.u - before.u
      const av = point.v - before.v
      const bu = after.u - point.u
      const bv = after.v - point.v
      const span = Math.hypot(au, av) * Math.hypot(bu, bv) * Math.hypot(au + bu, av + bv)
      if (span > 1e-9) bend = (2 * (au * bv - av * bu)) / span
    }
    leg.bend.push(bend)
  }
  return leg
}

export function exitLane(side: 1 | -1, direction: 1 | -1) {
  return side * direction * exitLayout.lane
}

export function leavePath(car: BayCar, direction: 1 | -1, lane: number): DriveLeg[] {
  const { radius, swing, runout, step } = exitLayout
  const centre = bayCentre(car)
  const sin = Math.sin(swing)
  const cos = Math.cos(swing)
  const turn = Math.min(
    lane + radius * sin - radius * (1 - sin),
    front - 0.4 - car.front,
    centre - 0.6,
  )
  const back: Spot[] = []
  for (let v = centre; v > turn + 1e-6; v -= step) back.push({ u: bay.u, v })
  const pivot = { u: bay.u - direction * radius, v: turn }
  const arcs = Math.max(8, Math.ceil((radius * swing) / step))
  for (let index = 0; index <= arcs; index++) {
    const angle = (swing * index) / arcs
    back.push({
      u: pivot.u + direction * radius * Math.cos(angle),
      v: pivot.v - radius * Math.sin(angle),
    })
  }
  const stopped = back[back.length - 1] as Spot
  const reach = (lane - stopped.v) / (1 - sin)
  const hub = { u: stopped.u + direction * reach * cos, v: stopped.v - reach * sin }
  const ahead: Spot[] = []
  const sweeps = Math.max(6, Math.ceil((reach * (Math.PI / 2 - swing)) / step))
  for (let index = 0; index <= sweeps; index++) {
    const angle = swing + ((Math.PI / 2 - swing) * index) / sweeps
    ahead.push({
      u: hub.u - direction * reach * Math.cos(angle),
      v: hub.v + reach * Math.sin(angle),
    })
  }
  const joined = ahead[ahead.length - 1] as Spot
  for (let along = step; along <= runout + 1e-6; along += step)
    ahead.push({ u: joined.u + direction * along, v: lane })
  return [traced(back, true), traced(ahead, false, true)]
}

export function sampleLeg(leg: DriveLeg, distance: number, target: DriveSample): DriveSample {
  const along = Math.min(leg.length, Math.max(0, distance))
  let index = 1
  while (index < leg.along.length - 1 && (leg.along[index] as number) < along) index++
  const a = leg.along[index - 1] as number
  const b = leg.along[index] as number
  const t = b > a ? (along - a) / (b - a) : 0
  const u0 = leg.u[index - 1] as number
  const v0 = leg.v[index - 1] as number
  const u1 = leg.u[index] as number
  const v1 = leg.v[index] as number
  target.u = u0 + (u1 - u0) * t
  target.v = v0 + (v1 - v0) * t
  const before = Math.max(0, index - 2)
  const after = Math.min(leg.u.length - 1, index + 1)
  const wide = leg.u.length > 3 && index > 1 && index < leg.u.length - 2
  const du = wide ? (leg.u[after] as number) - (leg.u[before] as number) : u1 - u0
  const dv = wide ? (leg.v[after] as number) - (leg.v[before] as number) : v1 - v0
  const travel = Math.atan2(dv, du)
  target.heading = leg.reverse ? travel + Math.PI : travel
  const bend0 = leg.bend[index - 1] as number
  const bend1 = leg.bend[index] as number
  target.bend = bend0 + (bend1 - bend0) * t
  return target
}

export const drivePace = {
  cruise: 5.2,
  door: 2.3,
  reverse: 2.6,
  away: 6.5,
  gain: 2.2,
  brake: 3.4,
  grip: 2.6,
  creep: 0.35,
} as const

const upcoming: DriveSample = { u: 0, v: 0, heading: 0, bend: 0 }

export function driveSpeed(
  leg: DriveLeg,
  distance: number,
  speed: number,
  sample: DriveSample,
  dt: number,
) {
  const left = Math.max(0, leg.length - distance)
  const near = sample.v > front - 3.5
  let limit: number = leg.reverse
    ? drivePace.reverse
    : near
      ? drivePace.door
      : leg.rolling
        ? drivePace.away
        : drivePace.cruise
  sampleLeg(leg, distance + speed * 0.8 + 0.4, upcoming)
  const bend = Math.max(Math.abs(sample.bend), Math.abs(upcoming.bend))
  if (bend > 1e-3) limit = Math.min(limit, Math.sqrt(drivePace.grip / bend))
  if (!leg.rolling)
    limit = Math.min(limit, Math.sqrt(2 * drivePace.brake * 0.55 * left) + drivePace.creep * 0.3)
  limit = Math.max(limit, Math.min(drivePace.creep, left * 4 + 0.02))
  if (speed > limit) return Math.max(limit, speed - drivePace.brake * 1.6 * dt)
  return Math.min(limit, speed + drivePace.gain * dt)
}
