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
  post: 2,
  postSize: 0.32,
  postHeight: 3.6,
} as const

export const crewSpace = {
  body: 0.25,
  walk: 0.36,
  laden: 0.5,
  lane: 2.85,
  staged: 2.25,
  spray: 2.6,
  idle: 2.6,
  rear: 0.35,
  band: 0.42,
  tail: 0.5,
  clear: 0.9,
  trolley: { out: 0, back: 0.95 },
} as const

export const liftGeometry = {
  rest: 0.07,
  pad: 0.05,
  arm: 1.18,
  tucked: 0.62,
  pivot: 1.77,
  carriage: 0.42,
  bar: 0.055,
  longest: 1.3,
  beam: 3.66,
  inset: 0.2,
  rise: 0.35,
  high: 1,
  droop: 0.07,
} as const

const { bay, front, back, half } = garageLayout

export const bayFurniture: readonly Rect[] = [
  { u0: -8.63, u1: -5.97, v0: back - 1.13, v1: back - 0.15 },
  { u0: -2.82, u1: 0.42, v0: back - 1.05, v1: back - 0.15 },
  { u0: 1.02, u1: 2.56, v0: back - 1.1, v1: back - 0.15 },
  { u0: 7.38, u1: 8.62, v0: front + 2.28, v1: front + 4.72 },
]

export const bayPosts: readonly Rect[] = [-1, 1].map((side) => ({
  u0: bay.u + side * bayRoom.post - bayRoom.postSize / 2,
  u1: bay.u + side * bayRoom.post + bayRoom.postSize / 2,
  v0: bay.v - bayRoom.postSize / 2,
  v1: bay.v + bayRoom.postSize / 2,
}))

export function liftRects(swung: boolean, across = 0.6, along = 0.7): Rect[] {
  return [-1, 1].map((side) => {
    const inner = bay.u + side * (swung ? across - 0.1 : liftGeometry.pivot - liftGeometry.bar)
    const outer = bay.u + side * (bayRoom.post + liftGeometry.carriage / 2)
    const reach = (swung ? Math.max(along, liftGeometry.tucked) : liftGeometry.tucked) + 0.08
    return {
      u0: Math.min(inner, outer),
      u1: Math.max(inner, outer),
      v0: bay.v - reach,
      v1: bay.v + reach,
    }
  })
}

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
  band(side: CrewSide): number
  home(side: CrewSide): Spot
  trolley(side: CrewSide): Spot
}

export function bayPlan(car: BayCar): BayPlan {
  const rect = carRect(car)
  const lane = (side: CrewSide) =>
    bay.u + side * Math.max(crewSpace.lane, car.halfWidth + crewSpace.staged)
  const band = (side: CrewSide) =>
    bay.u +
    side *
      Math.min(
        car.halfWidth + crewSpace.band,
        liftGeometry.pivot - liftGeometry.bar - crewSpace.body - 0.01,
      )
  const home = (side: CrewSide) => ({
    u: bay.u + side * (car.halfWidth + crewSpace.idle),
    v: Math.max(bayInterior.v0 + 1.3, rect.v0 - crewSpace.rear),
  })
  return {
    car: rect,
    solids: [rect, ...bayFurniture],
    props: [],
    tail: rect.v0 - crewSpace.tail,
    nose: Math.min(rect.v1 + crewSpace.tail, bayInterior.v1 - 1.25),
    lane,
    band,
    home,
    trolley: (side) => ({
      u: home(side).u + side * crewSpace.trolley.out,
      v: home(side).v - crewSpace.trolley.back,
    }),
  }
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
  last: number = margin,
): Spot[] | null {
  if (Math.hypot(to.u - from.u, to.v - from.v) < 0.02) return [to]
  const tight = margin - 0.004
  const close = Math.min(margin, last) - 0.004
  const open = (spot: Spot) => {
    if (!within(grow(room, 0.01), spot)) return false
    for (const solid of solids) if (inside(grow(solid, tight), spot)) return false
    return true
  }
  if (legClear(solids, from, to, close)) return [to]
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
      if (!legClear(solids, here, there, index === 1 ? close : tight)) continue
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
  fov: 40,
  ease: 1.6,
  car: 3,
  people: 1.5,
  solid: 0.5,
  aside: 0.07,
  cut: 7,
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

export type Shot = 'arrive' | 'ready' | 'leave' | 'high' | 'tips' | 'quarter' | 'bow' | 'hub'

export const shotFov: Record<Shot, number> = {
  arrive: 38,
  ready: 44,
  leave: 36,
  high: 42,
  tips: 30,
  quarter: 34,
  bow: 34,
  hub: 20,
}

export const shotLayout = {
  flank: 6.5,
  rise: 3.4,
  back: 7.4,
  leave: 1.5,
  arrive: 2.5,
  across: -5.2,
} as const

export const shotIndoors: Record<Shot, boolean> = {
  arrive: false,
  ready: false,
  leave: false,
  high: false,
  tips: false,
  quarter: true,
  bow: true,
  hub: true,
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
  const apart = car.halfWidth + cameraRoom.car + 0.45
  const { eye, look } = target
  if (shot === 'arrive') {
    aim(eye, bay.u - scene.direction * shotLayout.arrive, shotLayout.across, 3)
    aim(look, pose.u, pose.v, 0.75)
  } else if (shot === 'ready') {
    aim(
      eye,
      bay.u + drift * 0.15,
      Math.min(front - shotLayout.back, tail - shotLayout.back - 2),
      2.6,
    )
    aim(look, bay.u, centre - 0.8, 0.5 + lift * 0.5)
  } else if (shot === 'leave') {
    aim(eye, bay.u + scene.direction * shotLayout.leave, shotLayout.across, 3)
    aim(look, pose.u, pose.v, 0.7)
  } else if (shot === 'high') {
    aim(eye, bay.u + 0.5, Math.min(front - 2.2, tail - 3.6), 3)
    aim(look, bay.u, centre - 0.2, 0.55 + lift)
  } else if (shot === 'tips') {
    aim(eye, bay.u + 1.5, tail - 3.4, 0.6)
    aim(look, bay.u, tail + 0.2, 0.45 + lift)
  } else if (shot === 'quarter') {
    aim(eye, bay.u + Math.max(car.halfWidth + shotLayout.flank, apart), front + 1, shotLayout.rise)
    aim(look, focus.u, focus.v, scene.height)
  } else if (shot === 'bow') {
    aim(eye, bay.u + Math.max(car.halfWidth + shotLayout.flank, apart), back - 1.9, shotLayout.rise)
    aim(look, focus.u, focus.v, scene.height)
  } else {
    aim(
      eye,
      bay.u + Math.max(car.halfWidth + 4.45, apart),
      focus.v > centre ? back - 1.9 : front + 1,
      1.1,
    )
    aim(look, focus.u, focus.v, scene.height)
  }
  return target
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
  radius: 6,
  runout: 12,
  merge: 18,
  pause: 0.7,
  step: 0.25,
} as const

export function traced(points: Spot[], reverse: boolean, rolling = false): DriveLeg {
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
  const { radius, runout, merge, step } = exitLayout
  const centre = bayCentre(car)
  const near = exitLayout.lane
  const turn = near + radius
  const back: Spot[] = []
  for (let v = centre; v > turn + 1e-6; v -= step) back.push({ u: bay.u, v })
  const pivot = { u: bay.u - direction * radius, v: turn }
  const arcs = Math.ceil((radius * Math.PI) / 2 / step)
  for (let index = 0; index <= arcs; index++) {
    const angle = (Math.PI / 2) * (index / arcs)
    back.push({
      u: pivot.u + direction * radius * Math.cos(angle),
      v: pivot.v - radius * Math.sin(angle),
    })
  }
  const stopped = back[back.length - 1] as Spot
  const ahead: Spot[] = [{ u: stopped.u, v: near }]
  const across = lane - near
  const length = Math.abs(across) > 0.01 ? merge : 0
  for (let along = step; along <= length + runout + 1e-6; along += step) {
    const t = length > 0 ? Math.min(1, along / length) : 1
    const eased = t * t * t * (t * (t * 6 - 15) + 10)
    ahead.push({ u: stopped.u + direction * along, v: near + across * eased })
  }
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
  away: 7,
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

export const entryLayout = {
  bend: 0.3,
  lock: 0.36,
  step: 0.25,
  run: 2.6,
  pause: 0.3,
  change: 5,
  jamb: 0.12,
  field: 4,
  facade: 0.25,
  wall: { face: 0.23, side: 0.6 },
  reaches: [0.3, 0.45, 0.62, 0.8],
  waypoints: { u: [-10, -6.5, -3.5, 3.5, 6.5, 10], v: [-1.5, 1.5, 3, 4.5, 6] },
  staging: [99, 4.5, 2, 0],
} as const

interface Heading {
  u: number
  v: number
}

export function towards(angle: number): Heading {
  return { u: Math.cos(angle), v: Math.sin(angle) }
}

export function curve(from: Spot, out: Heading, to: Spot, into: Heading, share: number): Spot[] {
  const span = Math.hypot(to.u - from.u, to.v - from.v)
  const reach = Math.min(9, Math.max(1.2, span * share))
  const b = { u: from.u + out.u * reach, v: from.v + out.v * reach }
  const c = { u: to.u - into.u * reach, v: to.v - into.v * reach }
  const length = span + reach
  const count = Math.max(8, Math.ceil(length / entryLayout.step))
  const points: Spot[] = []
  for (let index = 0; index <= count; index++) {
    const t = index / count
    const r = 1 - t
    points.push({
      u: r * r * r * from.u + 3 * r * r * t * b.u + 3 * r * t * t * c.u + t * t * t * to.u,
      v: r * r * r * from.v + 3 * r * r * t * b.v + 3 * r * t * t * c.v + t * t * t * to.v,
    })
  }
  return points
}

export function line(from: Spot, to: Spot): Spot[] {
  const span = Math.hypot(to.u - from.u, to.v - from.v)
  const count = Math.max(1, Math.ceil(span / entryLayout.step))
  const points: Spot[] = []
  for (let index = 0; index <= count; index++)
    points.push({
      u: from.u + ((to.u - from.u) * index) / count,
      v: from.v + ((to.v - from.v) * index) / count,
    })
  return points
}

function facadeAt(u: number) {
  return Math.abs(u) <= half ? front - entryLayout.wall.face : front - entryLayout.wall.side
}

function cornerClear(spot: Spot, facade: number) {
  const { door } = garageLayout
  if (spot.v < -garageLayout.roadEdge - entryLayout.field) return false
  if (Math.abs(spot.u) > half + entryLayout.wall.side + 0.15) return true
  if (spot.v < facadeAt(spot.u) - facade) return true
  if (spot.u < door.from + entryLayout.jamb || spot.u > door.to - entryLayout.jamb) return false
  return spot.v < bayInterior.v1
}

function carCorners(car: BayCar, u: number, v: number, heading: number) {
  const cos = Math.cos(heading)
  const sin = Math.sin(heading)
  return (
    [
      [car.front, car.halfWidth],
      [car.front, -car.halfWidth],
      [-car.rear, car.halfWidth],
      [-car.rear, -car.halfWidth],
      [car.front, 0],
      [-car.rear, 0],
      [0, car.halfWidth],
      [0, -car.halfWidth],
    ] as const
  ).map(([ahead, aside]) => ({
    u: u + cos * ahead - sin * aside,
    v: v + sin * ahead + cos * aside,
  }))
}

export function legClearOfBuilding(
  car: BayCar,
  leg: DriveLeg,
  facade: number = entryLayout.facade,
  most: number = entryLayout.bend,
) {
  const sample: DriveSample = { u: 0, v: 0, heading: 0, bend: 0 }
  let last: number | null = null
  for (let along = 0; along <= leg.length + 1e-6; along += entryLayout.step) {
    sampleLeg(leg, along, sample)
    if (Math.abs(sample.bend) > most) return false
    if (last !== null) {
      const turn = Math.abs(
        Math.atan2(Math.sin(sample.heading - last), Math.cos(sample.heading - last)),
      )
      if (turn > most * entryLayout.step * 1.6) return false
    }
    last = sample.heading
    for (const corner of carCorners(car, sample.u, sample.v, sample.heading))
      if (!cornerClear(corner, facade)) return false
  }
  return true
}

function joined(...parts: Spot[][]) {
  const points: Spot[] = []
  for (const part of parts)
    for (const point of part) {
      const last = points[points.length - 1]
      if (!last || Math.hypot(point.u - last.u, point.v - last.v) > 1e-6) points.push(point)
    }
  return points
}

export function entryPath(
  start: DrivePose,
  speed: number,
  car: BayCar,
  stop: number = bay.v,
): DriveLeg[] {
  const into = towards(Math.PI / 2)
  const back = towards(-Math.PI / 2)
  const facing = towards(start.heading)
  const reversed = { u: -facing.u, v: -facing.v }
  const plans: DriveLeg[][] = [drivePath(start, speed, stop)]
  const moving = speed > 0.5
  const turns = Array.from({ length: 8 }, (_, index) => towards((index * Math.PI) / 4))
  for (const depth of entryLayout.staging) {
    const staged: Spot = { u: bay.u, v: Math.min(front - car.front - entryLayout.run, depth) }
    const finish = line(staged, { u: bay.u, v: stop })
    for (const share of entryLayout.reaches) {
      plans.push([traced(joined(curve(start, facing, staged, into, share), finish), false)])
      if (!moving)
        plans.push([
          traced(curve(start, reversed, staged, back, share), true),
          traced(finish, false),
        ])
      for (const u of entryLayout.waypoints.u)
        for (const v of entryLayout.waypoints.v)
          for (const turn of turns) {
            const way = { u: bay.u + u, v }
            plans.push([
              traced(
                joined(
                  curve(start, facing, way, turn, share),
                  curve(way, turn, staged, into, share),
                  finish,
                ),
                false,
              ),
            ])
            plans.push([
              traced(curve(start, facing, way, turn, share), false),
              traced(curve(way, { u: -turn.u, v: -turn.v }, staged, back, share), true),
              traced(finish, false),
            ])
          }
    }
  }
  let room: number = entryLayout.facade
  for (const corner of carCorners(car, start.u, start.v, start.heading))
    if (Math.abs(corner.u) <= half + entryLayout.wall.side + 0.15)
      room = Math.min(room, facadeAt(corner.u) - corner.v - 0.03)
  for (const [facade, most] of [
    [Math.max(0, room), entryLayout.bend],
    [Math.max(0, Math.min(room, 0.1)), entryLayout.bend],
    [Math.max(0, Math.min(room, 0.1)), entryLayout.lock],
  ] as const) {
    let best: DriveLeg[] | null = null
    let cheapest = Number.POSITIVE_INFINITY
    for (const plan of plans) {
      let cost = (plan.length - 1) * entryLayout.change
      for (const leg of plan) cost += leg.length
      if (cost >= cheapest) continue
      if (!plan.every((leg) => legClearOfBuilding(car, leg, facade, most))) continue
      cheapest = cost
      best = plan
    }
    if (best) return best
  }
  return plans[0] as DriveLeg[]
}

export const entryDrive = {
  step: 0.1,
  gain: 1.5,
  brake: 1.2,
  window: 1,
  follow: 4,
  jerk: 10,
  ease: 3,
  hardest: 3,
  arrive: 0.1,
} as const

export function speedProfile(leg: DriveLeg, start: number): number[] {
  const count = Math.max(2, Math.ceil(leg.length / entryDrive.step))
  const step = leg.length / count
  const sample: DriveSample = { u: 0, v: 0, heading: 0, bend: 0 }
  const bends: number[] = []
  const caps: number[] = []
  for (let index = 0; index <= count; index++) {
    sampleLeg(leg, index * step, sample)
    bends.push(Math.abs(sample.bend))
    caps.push(
      leg.reverse ? drivePace.reverse : sample.v > front - 3.5 ? drivePace.door : drivePace.cruise,
    )
  }
  const reach = Math.ceil(entryDrive.window / step)
  const speeds: number[] = []
  for (let index = 0; index <= count; index++) {
    let bend = 0
    for (let near = Math.max(0, index - reach); near <= Math.min(count, index + reach); near++)
      bend = Math.max(bend, bends[near] as number)
    let cap = caps[index] as number
    if (bend > 1e-3) cap = Math.min(cap, Math.sqrt(drivePace.grip / bend))
    speeds.push(cap)
  }
  speeds[0] = Math.max(start, 0)
  for (let index = 1; index <= count; index++)
    speeds[index] = Math.min(
      speeds[index] as number,
      Math.sqrt((speeds[index - 1] as number) ** 2 + 2 * entryDrive.gain * step),
    )
  speeds[count] = 0
  for (let index = count - 1; index >= 0; index--)
    speeds[index] = Math.min(
      speeds[index] as number,
      Math.sqrt((speeds[index + 1] as number) ** 2 + 2 * entryDrive.brake * step),
    )
  for (let pass = 0; pass < 6; pass++)
    for (let index = 1; index < count; index++)
      speeds[index] =
        ((speeds[index - 1] as number) +
          2 * (speeds[index] as number) +
          (speeds[index + 1] as number)) /
        4
  return speeds
}

export function profileAt(speeds: readonly number[], length: number, distance: number) {
  const count = speeds.length - 1
  const at = Math.min(count, Math.max(0, (distance / Math.max(1e-6, length)) * count))
  const index = Math.min(count - 1, Math.floor(at))
  const t = at - index
  return (speeds[index] as number) * (1 - t) + (speeds[index + 1] as number) * t
}
