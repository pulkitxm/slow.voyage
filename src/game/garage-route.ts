import {
  type BayCar,
  bayInterior,
  bayPlan,
  bayPosts,
  crewSpace,
  type DriveLeg,
  type DrivePose,
  type DriveSample,
  type Spot,
  sampleLeg,
  traced,
} from './garage-plan'
import { garageLayout } from './garages'
import { type Roadway, roadways } from './road'

const { bay, front, half, door, roadEdge } = garageLayout

export const routePace = {
  cruise: 4.2,
  door: 2.2,
  reverse: 2.2,
  away: 7,
  gain: 1.5,
  brake: 1.9,
  grip: 2.4,
  step: 0.1,
  smooth: 8,
} as const

export const routeLayout = {
  bend: 0.3,
  lock: 0.36,
  sample: 0.2,
  coarse: 0.25,
  rough: 1,
  passes: 60,
  hold: 0.8,
  square: 0.94,
  pin: 0.3,
  pause: 0.4,
  setOff: 0.35,
  doorTime: 1.8,
  doorLead: 0.3,
  reverse: 6,
  backing: 1.8,
  road: 2.5,
  parked: 60,
  curl: 3,
  jamb: 0.25,
  post: 0.18,
  facade: 0.25,
  field: 4,
  wall: { face: 0.23, side: 0.6 },
  shares: [0.3, 0.5, 0.75],
  radii: [3.6, 4.6, 6],
  gentle: [9, 14],
  loops: [0.4, 0.7],
  ways: { u: [-12, -8, -5, -2, 2, 5, 8, 12], v: [-1.5, 1.5, 5, 7.5] },
  cusps: {
    u: [-10, -7.5, -5, -3, -1.5, 0, 1.5, 3, 5, 7.5, 10],
    v: [-1.5, 1.5, 4, 5.2, 6.4, 7.6, 8.8],
    near: [-8, -6, -4, -2, 2, 4, 6, 8],
  },
  aims: [-4, -3, -2, -1, 0, 1, 2, 3, 4].map((step) => Math.PI / 2 + (step * Math.PI) / 8),
  exit: {
    merge: 14,
    runout: 12,
    bend: 0.22,
    radii: [3.6, 4.4, 5.4],
    tilts: [0.3, 0.45, 0.6, 0.75],
    runs: [0, 0.8, 1.6, 2.6],
  },
} as const

export interface Heading {
  u: number
  v: number
}

export interface LegTiming {
  along: number[]
  speed: number[]
  time: number[]
  duration: number
}

export interface Route {
  legs: DriveLeg[]
  timings: LegTiming[]
  door: number
}

export function towards(angle: number): Heading {
  return { u: Math.cos(angle), v: Math.sin(angle) }
}

export function curve(
  from: Spot,
  out: Heading,
  to: Spot,
  into: Heading,
  share: number,
  shareIn = share,
  step: number = routePace.step,
): Spot[] {
  const span = Math.hypot(to.u - from.u, to.v - from.v)
  const outReach = Math.min(9, Math.max(0.8, span * share))
  const inReach = Math.min(9, Math.max(0.8, span * shareIn))
  const b = { u: from.u + out.u * outReach, v: from.v + out.v * outReach }
  const c = { u: to.u - into.u * inReach, v: to.v - into.v * inReach }
  const length = span + (outReach + inReach) / 2
  const count = Math.max(12, Math.ceil(length / step))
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

export function line(from: Spot, to: Spot, step: number = routePace.step): Spot[] {
  const span = Math.hypot(to.u - from.u, to.v - from.v)
  const count = Math.max(1, Math.ceil(span / step))
  const points: Spot[] = []
  for (let index = 0; index <= count; index++)
    points.push({
      u: from.u + ((to.u - from.u) * index) / count,
      v: from.v + ((to.v - from.v) * index) / count,
    })
  return points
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

function facadeAt(u: number) {
  return Math.abs(u) <= half ? front - routeLayout.wall.face : front - routeLayout.wall.side
}

function cornerClear(spot: Spot, facade: number, far: number) {
  if (spot.v < -roadEdge - routeLayout.field - far) return false
  if (Math.abs(spot.u) > half + routeLayout.wall.side + 0.15) return true
  if (spot.v < facadeAt(spot.u) - facade) return true
  if (spot.u < door.from + routeLayout.jamb || spot.u > door.to - routeLayout.jamb) return false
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

const posts: Spot[] = bayPosts.map((post) => ({
  u: (post.u0 + post.u1) / 2,
  v: (post.v0 + post.v1) / 2,
}))
const jambs: Spot[] = [door.from, door.to].flatMap((u) => [
  { u, v: front - 0.2 },
  { u, v: front + 0.2 },
])

function covers(car: BayCar, sample: DriveSample, spot: Spot, margin: number) {
  const du = spot.u - sample.u
  const dv = spot.v - sample.v
  const ahead = du * Math.cos(sample.heading) + dv * Math.sin(sample.heading)
  const aside = -du * Math.sin(sample.heading) + dv * Math.cos(sample.heading)
  return (
    ahead < car.front + margin &&
    ahead > -car.rear - margin &&
    Math.abs(aside) < car.halfWidth + margin
  )
}

function poseClear(car: BayCar, pose: DrivePose, far: number, road = false) {
  for (const corner of carCorners(car, pose.u, pose.v, pose.heading)) {
    if (!road && corner.v < roadEdge) return false
    if (!cornerClear(corner, routeLayout.facade, far)) return false
  }
  return true
}

export function crewClear(car: BayCar, legs: DriveLeg[], far = 0) {
  return legs.every((leg) => checkLeg(car, leg, 0, Number.POSITIVE_INFINITY, true, far).clear)
}

export function onRoad(car: BayCar, sample: DriveSample) {
  for (const corner of carCorners(car, sample.u, sample.v, sample.heading))
    if (corner.v < roadEdge) return true
  return false
}

export interface LegCheck {
  clear: boolean
  road: number
  curl: number
}

export function checkLeg(
  car: BayCar,
  leg: DriveLeg,
  facade: number = routeLayout.facade,
  most: number = routeLayout.bend,
  crew = true,
  far = 0,
): LegCheck {
  const sample: DriveSample = { u: 0, v: 0, heading: 0, bend: 0 }
  const result = { clear: false, road: 0, curl: 0 }
  const corner = { u: 0, v: 0 }
  let next = 0
  for (let index = 0; index < leg.u.length; index++) {
    const along = leg.along[index] as number
    if (along < next && index < leg.u.length - 1) continue
    const step = Math.max(routeLayout.sample, along - next + routeLayout.sample)
    next = along + routeLayout.sample
    sample.u = leg.u[index] as number
    sample.v = leg.v[index] as number
    sample.heading = (leg.heading[index] as number) + (leg.reverse ? Math.PI : 0)
    sample.bend = leg.bend[index] as number
    if (Math.abs(sample.bend) > most) return result
    result.curl += sample.bend * sample.bend * step
    const cos = Math.cos(sample.heading)
    const sin = Math.sin(sample.heading)
    let road = false
    for (const [ahead, aside] of outline(car)) {
      corner.u = sample.u + cos * ahead - sin * aside
      corner.v = sample.v + sin * ahead + cos * aside
      if (!cornerClear(corner, facade, far)) return result
      if (corner.v < roadEdge) road = true
    }
    const nose = sample.v + sin * car.front
    const tail = sample.v - sin * car.rear
    if (nose > front - 0.3 && tail < front + 0.3 && sin < routeLayout.square) return result
    for (const post of posts) if (covers(car, sample, post, routeLayout.post)) return result
    for (const jamb of jambs) if (covers(car, sample, jamb, routeLayout.jamb)) return result
    if (crew)
      for (const home of homesOf(car))
        if (covers(car, sample, home, crewSpace.body + crewSpace.clear)) return result
    if (road) result.road += step
  }
  result.clear = true
  return result
}

const homes = new WeakMap<BayCar, Spot[]>()
function homesOf(car: BayCar) {
  let found = homes.get(car)
  if (!found) {
    const plan = bayPlan(car)
    found = [plan.home(1), plan.home(-1)]
    homes.set(car, found)
  }
  return found
}

const outlines = new WeakMap<BayCar, [number, number][]>()
function outline(car: BayCar) {
  let found = outlines.get(car)
  if (!found) {
    found = [
      [car.front, car.halfWidth],
      [car.front, -car.halfWidth],
      [-car.rear, car.halfWidth],
      [-car.rear, -car.halfWidth],
      [car.front, 0],
      [-car.rear, 0],
      [0, car.halfWidth],
      [0, -car.halfWidth],
    ]
    outlines.set(car, found)
  }
  return found
}

function startRoom(car: BayCar, start: DrivePose) {
  let room: number = routeLayout.facade
  for (const corner of carCorners(car, start.u, start.v, start.heading))
    if (Math.abs(corner.u) <= half + routeLayout.wall.side + 0.15)
      room = Math.min(room, facadeAt(corner.u) - corner.v - 0.03)
  return Math.max(0, room)
}

function stagings(car: BayCar, stop: number) {
  const door = front - car.front
  return [door - 0.6, door - 1.6, door - 3, door - 4.5, front + 0.5, front + 2, stop - 0.4]
    .filter((v) => v < stop - 0.3)
    .map((v) => ({ u: bay.u, v }))
}

export function smoothed(points: Spot[], passes: number = routeLayout.passes) {
  if (points.length < 5) return points
  const along = [0]
  for (let index = 1; index < points.length; index++)
    along.push((along[index - 1] as number) + gap(points[index - 1] as Spot, points[index] as Spot))
  const total = along[along.length - 1] as number
  const weight = along.map((at) =>
    Math.min(1, Math.max(0, (Math.min(at, total - at) - routeLayout.pin) / routeLayout.hold)),
  )
  let current = points.map((point) => ({ ...point }))
  for (let pass = 0; pass < passes; pass++) {
    const next = current.map((point) => ({ ...point }))
    for (let index = 1; index < current.length - 1; index++) {
      const before = current[index - 1] as Spot
      const after = current[index + 1] as Spot
      const here = current[index] as Spot
      const share = 0.5 * (weight[index] as number)
      const target = next[index] as Spot
      target.u = here.u + share * ((before.u + after.u) / 2 - here.u)
      target.v = here.v + share * ((before.v + after.v) / 2 - here.v)
    }
    current = next
  }
  return current
}

function resmoothed(leg: DriveLeg) {
  const points = leg.u.map((u, index) => ({ u, v: leg.v[index] as number }))
  return traced(smoothed(points), leg.reverse, leg.rolling)
}

function shaped(smooth: boolean, points: Spot[], reverse: boolean, rolling = false) {
  return traced(smooth ? smoothed(points) : points, reverse, rolling)
}

interface Candidate {
  bound: number
  build: (step: number, smooth?: boolean) => DriveLeg[]
}

const gap = (a: Spot, b: Spot) => Math.hypot(b.u - a.u, b.v - a.v)

interface Dubins {
  length: number
  points: (step: number) => Spot[]
}

const full = Math.PI * 2
const wrap = (angle: number) => ((angle % full) + full) % full

export function dubins(from: DrivePose, to: DrivePose, radius: number): Dubins | null {
  let best: Dubins | null = null
  for (const first of [1, -1] as const)
    for (const last of [1, -1] as const) {
      const c1 = {
        u: from.u - Math.sin(from.heading) * radius * first,
        v: from.v + Math.cos(from.heading) * radius * first,
      }
      const c2 = {
        u: to.u - Math.sin(to.heading) * radius * last,
        v: to.v + Math.cos(to.heading) * radius * last,
      }
      const du = c2.u - c1.u
      const dv = c2.v - c1.v
      const apart = Math.hypot(du, dv)
      const toward = Math.atan2(dv, du)
      let heading = toward
      let straight = apart
      if (first !== last) {
        if (apart < 2 * radius) continue
        heading = toward + Math.asin((2 * radius * first) / apart)
        straight = Math.sqrt(apart * apart - 4 * radius * radius)
      }
      const a1 = wrap(first * (heading - from.heading))
      const a2 = wrap(last * (to.heading - heading))
      const length = radius * (a1 + a2) + straight
      if (best && length >= best.length) continue
      best = {
        length,
        points: (step: number) => {
          const bend = arc(from, from.heading, first, radius, a1, step)
          const joint = bend[bend.length - 1] as Spot
          const exit = {
            u: c2.u + Math.sin(heading) * radius * last,
            v: c2.v - Math.cos(heading) * radius * last,
          }
          return joined(bend, line(joint, exit, step), arc(exit, heading, last, radius, a2, step))
        },
      }
    }
  return best
}

function candidates(start: DrivePose, car: BayCar, stop: number, moving: boolean, far: number) {
  const end = { u: bay.u, v: stop }
  const staged = stagings(car, stop).map((spot) => ({ ...spot, heading: Math.PI / 2 }))
  const found: Candidate[] = []
  const facing = towards(start.heading)
  const into = towards(Math.PI / 2)
  for (const outShare of routeLayout.shares)
    for (const inShare of routeLayout.shares)
      for (const stage of staged)
        found.push({
          bound: gap(start, stage) + gap(stage, end),
          build: (step, smooth = false) => [
            shaped(
              smooth,
              joined(
                curve(start, facing, stage, into, outShare, inShare, step),
                line(stage, end, step),
              ),
              false,
            ),
          ],
        })
  for (const radius of [...routeLayout.radii, ...routeLayout.gentle])
    for (const stage of staged) {
      const path = dubins(start, stage, radius)
      if (!path) continue
      found.push({
        bound: path.length + gap(stage, end),
        build: (step, smooth = false) => [
          shaped(smooth, joined(path.points(step), line(stage, end, step)), false),
        ],
      })
    }
  for (const u of routeLayout.ways.u)
    for (const v of routeLayout.ways.v)
      for (let turn = 0; turn < 8; turn++) {
        const way = { u: bay.u + u, v, heading: (turn * Math.PI) / 4 }
        if (gap(start, way) < 1) continue
        const radius = routeLayout.radii[1]
        const reach = dubins(start, way, radius)
        if (!reach) continue
        for (const stage of staged.slice(0, 3)) {
          const onward = dubins(way, stage, radius)
          if (!onward) continue
          found.push({
            bound: reach.length + onward.length + gap(stage, end),
            build: (step, smooth = false) => [
              shaped(
                smooth,
                joined(reach.points(step), onward.points(step), line(stage, end, step)),
                false,
              ),
            ],
          })
        }
      }
  if (!moving) {
    const backwards = { u: start.u, v: start.v, heading: start.heading + Math.PI }
    const cuspU = [
      ...routeLayout.cusps.u.map((u) => bay.u + u),
      ...routeLayout.cusps.near.map((u) => start.u + u),
    ]
    for (const u of cuspU)
      for (const v of routeLayout.cusps.v)
        for (const aim of routeLayout.aims) {
          const cusp = { u, v, heading: aim }
          if (gap(cusp, start) < 0.6) continue
          if (!poseClear(car, cusp, far, true)) continue
          for (const radius of routeLayout.radii) {
            const back = dubins(backwards, { u, v, heading: aim + Math.PI }, radius)
            if (!back) continue
            const backed = back.length * routeLayout.backing + routeLayout.reverse
            for (const stage of staged.slice(0, 3)) {
              const onward = dubins(cusp, stage, radius)
              if (!onward) continue
              found.push({
                bound: backed + onward.length + gap(stage, end),
                build: (step, smooth = false) => [
                  shaped(smooth, back.points(step), true),
                  shaped(smooth, joined(onward.points(step), line(stage, end, step)), false),
                ],
              })
            }
          }
        }
  }
  return found.sort((a, b) => a.bound - b.bound)
}

function planCost(
  car: BayCar,
  plan: DriveLeg[],
  facade: number,
  most: number,
  crew: boolean,
  checked: Map<DriveLeg, LegCheck>,
  far: number,
) {
  let cost = 0
  for (const leg of plan) {
    let check = checked.get(leg)
    if (!check) {
      check = checkLeg(car, leg, facade, most, crew, far)
      checked.set(leg, check)
    }
    if (!check.clear) return Number.POSITIVE_INFINITY
    cost += leg.length * (leg.reverse ? routeLayout.backing : 1)
    cost += check.road * routeLayout.road + check.curl * routeLayout.curl
    if (leg.reverse) {
      cost += routeLayout.reverse
      const cusp = sampleLeg(leg, leg.length, { u: 0, v: 0, heading: 0, bend: 0 })
      if (onRoad(car, cusp)) cost += routeLayout.parked
    }
  }
  return cost
}

function braked(start: DrivePose, speed: number): { halt: DrivePose; leg: DriveLeg } {
  const slide = Math.max(0.3, (speed * speed) / (2 * routePace.brake))
  const halt = {
    u: start.u + Math.cos(start.heading) * slide,
    v: start.v + Math.sin(start.heading) * slide,
    heading: start.heading,
  }
  return { halt, leg: traced(line(start, halt), false) }
}

export function entryLegs(
  start: DrivePose,
  speed: number,
  car: BayCar,
  stop: number = bay.v,
  far = 0,
): DriveLeg[] {
  const moving = speed > 0.5
  const plans = candidates(start, car, stop, moving, far)
  const room = startRoom(car, start)
  const rejected = new Set<Candidate>()
  const tiers = [
    [room, routeLayout.bend],
    [Math.min(room, 0.1), routeLayout.lock],
    [0, 0.45],
  ] as const
  for (const [facade, most, crew] of [
    ...tiers.map(([facade, most]) => [facade, most, true] as const),
    ...tiers.map(([facade, most]) => [facade, most, false] as const),
  ]) {
    const checked = new Map<DriveLeg, LegCheck>()
    for (let attempt = 0; attempt < 8; attempt++) {
      let best: Candidate | null = null
      let cheapest = Number.POSITIVE_INFINITY
      for (const candidate of plans) {
        if (candidate.bound >= cheapest) break
        if (rejected.has(candidate)) continue
        const rough = candidate.build(routeLayout.rough)
        if (planCost(car, rough, facade, most, crew, checked, far) >= cheapest) continue
        const plan = candidate.build(routeLayout.coarse)
        const cost = planCost(car, plan, facade, most, crew, checked, far)
        if (cost < cheapest) {
          cheapest = cost
          best = candidate
        }
      }
      if (!best) break
      const clear = (legs: DriveLeg[]) =>
        legs.every((leg) => checkLeg(car, leg, facade, most, crew, far).clear)
      const smooth = best.build(routePace.step, true)
      if (clear(smooth)) return smooth
      const fine = best.build(routePace.step)
      if (clear(fine)) return fine
      rejected.add(best)
    }
  }
  if (moving) {
    const { halt, leg } = braked(start, speed)
    return [leg, ...entryLegs(halt, 0, car, stop, far)]
  }
  return [
    traced(
      joined(
        curve(start, towards(start.heading), { u: bay.u, v: stop }, towards(Math.PI / 2), 0.5),
      ),
      false,
    ),
  ]
}

export function arc(
  from: Spot,
  travel: number,
  turn: 1 | -1,
  radius: number,
  angle: number,
  step: number = routePace.step,
) {
  const count = Math.max(1, Math.ceil((radius * angle) / step))
  const centre = {
    u: from.u - Math.sin(travel) * radius * turn,
    v: from.v + Math.cos(travel) * radius * turn,
  }
  const points: Spot[] = []
  for (let index = 0; index <= count; index++) {
    const heading = travel + (turn * angle * index) / count
    points.push({
      u: centre.u + Math.sin(heading) * radius * turn,
      v: centre.v - Math.cos(heading) * radius * turn,
    })
  }
  return points
}

export function exitLegs(car: BayCar, centre: number, direction: 1 | -1, lane: number, far = 0) {
  const start = { u: bay.u, v: centre }
  const along = direction > 0 ? 0 : Math.PI
  let best: DriveLeg[] | null = null
  let cheapest = Number.POSITIVE_INFINITY
  for (const inside of [0.6, 0, -0.6])
    for (const radius of routeLayout.exit.radii)
      for (const tilt of routeLayout.exit.tilts)
        for (const run of routeLayout.exit.runs) {
          const clear = { u: bay.u, v: front - car.front + inside }
          const angle = tilt * (Math.PI / 2)
          const swing = arc(clear, -Math.PI / 2, direction > 0 ? -1 : 1, radius, angle)
          const heading = Math.PI / 2 - direction * angle
          const swung = swing[swing.length - 1] as Spot
          const cusp = {
            u: swung.u - Math.cos(heading) * run,
            v: swung.v - Math.sin(heading) * run,
          }
          if (!poseClear(car, { ...cusp, heading }, far)) continue
          const back = traced(joined(line(start, clear), swing, line(swung, cusp)), true)
          const check = checkLeg(car, back, routeLayout.facade, routeLayout.bend, true, far)
          if (!check.clear) continue
          for (const share of routeLayout.shares) {
            const merge = { u: cusp.u + direction * routeLayout.exit.merge, v: lane }
            const runout = { u: merge.u + direction * routeLayout.exit.runout, v: lane }
            const ahead = traced(
              joined(
                curve(cusp, towards(heading), merge, towards(along), share),
                line(merge, runout),
              ),
              false,
              true,
            )
            const onward = checkLeg(
              car,
              ahead,
              routeLayout.facade,
              routeLayout.exit.bend,
              true,
              far,
            )
            if (!onward.clear) continue
            const cost =
              back.length * routeLayout.backing +
              ahead.length +
              (check.curl + onward.curl) * routeLayout.curl +
              check.road * routeLayout.parked
            if (cost < cheapest) {
              cheapest = cost
              best = [back, ahead]
            }
          }
        }
  if (best) return best.map(resmoothed)
  const clear = { u: bay.u, v: front - car.front }
  const swing = arc(clear, -Math.PI / 2, direction > 0 ? -1 : 1, 4, Math.PI / 4)
  const cusp = swing[swing.length - 1] as Spot
  const merge = { u: cusp.u + direction * routeLayout.exit.merge, v: lane }
  return [
    traced(joined(line(start, clear), swing), true),
    traced(
      joined(
        curve(cusp, towards(Math.PI / 2 - (direction * Math.PI) / 4), merge, towards(along), 0.5),
        line(merge, { u: merge.u + direction * routeLayout.exit.runout, v: lane }),
      ),
      false,
      true,
    ),
  ].map(resmoothed)
}

function capAt(leg: DriveLeg, sample: DriveSample) {
  if (leg.reverse) return routePace.reverse
  if (sample.v > front - 3.5) return routePace.door
  return leg.rolling ? routePace.away : routePace.cruise
}

export function timeLeg(leg: DriveLeg, start: number, finish = 0): LegTiming {
  const count = Math.max(2, Math.ceil(leg.length / routePace.step))
  const step = leg.length / count
  const sample: DriveSample = { u: 0, v: 0, heading: 0, bend: 0 }
  const caps: number[] = []
  const bends: number[] = []
  for (let index = 0; index <= count; index++) {
    sampleLeg(leg, index * step, sample)
    caps.push(capAt(leg, sample))
    bends.push(Math.abs(sample.bend))
  }
  const reach = Math.ceil(1 / step)
  const speed: number[] = []
  for (let index = 0; index <= count; index++) {
    let bend = 0
    for (let near = Math.max(0, index - reach); near <= Math.min(count, index + reach); near++)
      bend = Math.max(bend, bends[near] as number)
    let cap = caps[index] as number
    if (bend > 1e-3) cap = Math.min(cap, Math.sqrt(routePace.grip / bend))
    speed.push(cap)
  }
  speed[0] = Math.max(0, start)
  for (let index = 1; index <= count; index++)
    speed[index] = Math.min(
      speed[index] as number,
      Math.sqrt((speed[index - 1] as number) ** 2 + 2 * routePace.gain * step),
    )
  speed[count] = Math.min(speed[count] as number, Math.max(0, finish))
  for (let index = count - 1; index >= 0; index--)
    speed[index] = Math.min(
      speed[index] as number,
      Math.sqrt((speed[index + 1] as number) ** 2 + 2 * routePace.brake * step),
    )
  for (let pass = 0; pass < routePace.smooth; pass++)
    for (let index = 1; index < count; index++)
      speed[index] =
        ((speed[index - 1] as number) +
          2 * (speed[index] as number) +
          (speed[index + 1] as number)) /
        4
  const along: number[] = []
  const time: number[] = [0]
  for (let index = 0; index <= count; index++) along.push(index * step)
  for (let index = 1; index <= count; index++) {
    const pace = ((speed[index - 1] as number) + (speed[index] as number)) / 2
    time.push((time[index - 1] as number) + step / Math.max(1e-3, pace))
  }
  return { along, speed, time, duration: time[count] as number }
}

export function stretchTiming(timing: LegTiming, factor: number) {
  for (let index = 0; index < timing.time.length; index++) {
    timing.time[index] = (timing.time[index] as number) * factor
    timing.speed[index] = (timing.speed[index] as number) / factor
  }
  timing.duration *= factor
  return timing
}

export function timedAt(timing: LegTiming, clock: number, target = { distance: 0, speed: 0 }) {
  const { time, speed, along } = timing
  const last = time.length - 1
  if (clock >= timing.duration) {
    target.distance = along[last] as number
    target.speed = speed[last] as number
    return target
  }
  let low = 0
  let high = last
  while (high - low > 1) {
    const mid = (low + high) >> 1
    if ((time[mid] as number) <= clock) low = mid
    else high = mid
  }
  const span = (time[high] as number) - (time[low] as number)
  const t = Math.max(0, clock - (time[low] as number))
  const a = speed[low] as number
  const b = speed[high] as number
  const accel = span > 0 ? (b - a) / span : 0
  target.distance = (along[low] as number) + a * t + (accel * t * t) / 2
  target.speed = a + accel * t
  return target
}

export function noseTime(leg: DriveLeg, timing: LegTiming, car: BayCar) {
  const sample: DriveSample = { u: 0, v: 0, heading: 0, bend: 0 }
  for (let index = 0; index < timing.along.length; index++) {
    sampleLeg(leg, timing.along[index] as number, sample)
    if (sample.v + Math.sin(sample.heading) * car.front > front - routeLayout.doorLead)
      return timing.time[index] as number
  }
  return null
}

export function planEntry(
  start: DrivePose,
  speed: number,
  car: BayCar,
  stop: number,
  opened: number,
  far = 0,
): Route {
  const legs = entryLegs(start, speed, car, stop, far)
  const timings = legs.map((leg, index) => timeLeg(leg, index === 0 ? speed : 0))
  const last = legs.length - 1
  const lastLeg = legs[last] as DriveLeg
  const lastTiming = timings[last] as LegTiming
  let before = 0
  for (let index = 0; index < last; index++)
    before += (timings[index] as LegTiming).duration + routeLayout.pause
  const opening = routeLayout.doorTime * (1 - Math.min(1, Math.max(0, opened)))
  const nose = noseTime(lastLeg, lastTiming, car)
  if (nose === null) return { legs, timings, door: 0 }
  const needed = opening + 0.15 - before
  const startSpeed = last === 0 ? speed : 0
  if (nose < needed && startSpeed < 0.5 && needed > 0.3)
    stretchTiming(lastTiming, needed / Math.max(0.3, nose))
  const arrive = before + (noseTime(lastLeg, lastTiming, car) ?? 0)
  return { legs, timings, door: Math.max(0, arrive - opening - 0.1) }
}

export function planExit(
  car: BayCar,
  centre: number,
  direction: 1 | -1,
  lane: number,
  far = 0,
): Route {
  const legs = exitLegs(car, centre, direction, lane, far)
  const timings = legs.map((leg) => timeLeg(leg, 0, leg.rolling ? routePace.away : 0))
  return { legs, timings, door: 0 }
}

export function exitLane(side: 1 | -1, direction: 1 | -1, roadway: Roadway = roadways.narrow) {
  return side * direction * roadway.lane - roadway.widening
}
