import { describe, expect, it } from 'bun:test'
import { carBodies, wheelGeometry } from './car-bodies'
import { footprints } from './collision'
import {
  type BayCar,
  type BayWheel,
  bayCentre,
  bayFurniture,
  bayInterior,
  bayPlan,
  bayPosts,
  type CrewSide,
  cameraRoom,
  crewRoom,
  crewRoute,
  crewSpace,
  crosses,
  type DriveLeg,
  distanceToRect,
  freeSpot,
  grow,
  inside,
  legClear,
  liftGeometry,
  liftPose,
  liftReach,
  liftRects,
  liftRise,
  routeLength,
  type Shot,
  type ShotScene,
  type Spot,
  sampleLeg,
  shotFrame,
  shotIndoors,
} from './garage-plan'
import {
  checkLeg,
  entryLegs,
  exitLane,
  onRoad,
  planEntry,
  planExit,
  routeLayout,
  routePace,
  timedAt,
} from './garage-route'
import { garageLayout } from './garages'
import { roadways } from './road'
import { vehicleMetrics } from './vehicles'
import { random } from './world'

const { bay, front, door } = garageLayout

interface Fitted {
  name: string
  car: BayCar
  wheels: BayWheel[]
}

function fitted(): Fitted[] {
  const list: Fitted[] = []
  const add = (
    name: string,
    footprint: { front: number; rear: number; halfWidth: number },
    geometry: ReturnType<typeof wheelGeometry>,
    clearance: number,
    height: number,
    width: number,
  ) => {
    const car: BayCar = {
      ...footprint,
      height,
      clearance,
      wheelbase: geometry.wheelbase,
      lifts: true,
    }
    const centre = bayCentre(car)
    const wheels: BayWheel[] = []
    for (const [axle, along] of [geometry.wheelbase / 2, -geometry.wheelbase / 2].entries())
      for (const side of [-1, 1])
        wheels.push({
          u: bay.u + (side * (geometry.track[axle] ?? 1.5)) / 2,
          v: centre + along,
          radius: geometry.radius[axle] ?? 0.33,
          width,
        })
    list.push({ name, car, wheels })
  }
  for (const body of carBodies)
    add(
      body.name,
      body.footprint,
      wheelGeometry(body.chassis, body),
      body.clearance,
      body.height,
      body.tyres[1].width,
    )
  for (const vehicle of ['touring', 'roadster', 'hatchback', 'supercar', 'pickup'] as const)
    add(vehicle, footprints[vehicle], wheelGeometry(vehicle, null), 0.16, 1.4, 0.24)
  return list
}

const everyCar = fitted()

describe('garage bay plan', () => {
  it('knows every real body and class it has to work around', () => {
    expect(everyCar.length).toBeGreaterThan(80)
    expect(vehicleMetrics.pickup.wheelbase).toBeGreaterThan(2)
  })
  it('stands and stages everything clear of the car, the lift and the furniture', () => {
    for (const { name, car, wheels } of everyCar) {
      const plan = bayPlan(car)
      for (const side of [1, -1] as CrewSide[]) {
        const mine = wheels.filter((wheel) => Math.sign(wheel.u - bay.u) === side)
        expect(mine.length).toBe(2)
        const room = crewRoom(side, crewSpace.body)
        const stops: Spot[] = [
          plan.home(side),
          plan.trolley(side),
          { u: plan.lane(side), v: bayCentre(car) + 1.6 },
          { u: plan.lane(side), v: plan.nose },
          { u: plan.lane(side), v: plan.tail },
        ]
        for (const stop of stops) {
          const free = freeSpot(stop, plan.solids, room, crewSpace.body)
          if (Math.hypot(free.u - stop.u, free.v - stop.v) > 0.45)
            throw new Error(`${name}: a stop at ${stop.u},${stop.v} is inside something`)
        }
        for (const wheel of mine) {
          const kneel = { u: wheel.u + side * (wheel.width / 2 + 0.62), v: wheel.v }
          expect(inside(bayInterior, kneel)).toBe(true)
          expect(distanceToRect(plan.car, kneel)).toBeGreaterThan(crewSpace.body)
        }
      }
    }
  })
  it('routes a walker around every solid with a body width to spare, from anywhere to anywhere', () => {
    const rng = random(77)
    for (const { name, car } of everyCar.filter((_, index) => index % 6 === 0)) {
      const plan = bayPlan(car)
      for (const side of [1, -1] as CrewSide[])
        for (const margin of [crewSpace.body, crewSpace.laden]) {
          const room = crewRoom(side, crewSpace.body)
          const pick = () =>
            freeSpot(
              {
                u: room.u0 + rng() * (room.u1 - room.u0),
                v: room.v0 + rng() * (room.v1 - room.v0),
              },
              plan.solids,
              room,
              margin,
            )
          for (let attempt = 0; attempt < 60; attempt++) {
            const from = pick()
            const to = pick()
            for (const spot of [from, to])
              for (const solid of plan.solids)
                expect(distanceToRect(solid, spot)).toBeGreaterThanOrEqual(margin - 1e-6)
            const route = crewRoute(from, to, plan.solids, room, margin)
            const pocket = (spot: Spot) =>
              spot.v > plan.car.v1 && Math.abs(spot.u - bay.u) < car.halfWidth + margin + 0.1
            if (!route && (pocket(from) || pocket(to))) continue
            if (!route)
              throw new Error(`${name}: no way from ${from.u},${from.v} to ${to.u},${to.v}`)
            expect(route[route.length - 1]).toEqual(to)
            let last = from
            for (const point of route) {
              const steps = Math.ceil(Math.hypot(point.u - last.u, point.v - last.v) / 0.05)
              for (let step = 0; step <= steps; step++) {
                const at = {
                  u: last.u + ((point.u - last.u) * step) / Math.max(1, steps),
                  v: last.v + ((point.v - last.v) * step) / Math.max(1, steps),
                }
                for (const solid of plan.solids)
                  if (distanceToRect(solid, at) < margin - 0.01)
                    throw new Error(`${name}: the route clips something at ${at.u},${at.v}`)
                expect(Math.sign(at.u - bay.u)).toBe(side)
                expect(at.v).toBeGreaterThan(bayInterior.v0)
                expect(at.v).toBeLessThan(bayInterior.v1)
              }
              last = point
            }
            expect(routeLength(from, route)).toBeLessThan(40)
          }
        }
    }
  })
  it('walks straight when nothing is in the way and reports when a spot cannot be reached', () => {
    const car = everyCar[0]?.car
    if (!car) throw new Error('No car')
    const plan = bayPlan(car)
    const room = crewRoom(1, crewSpace.body)
    const from = { u: plan.lane(1), v: plan.tail }
    const to = { u: plan.lane(1), v: plan.nose }
    expect(crewRoute(from, to, plan.solids, room, crewSpace.body)).toEqual([to])
    const walled = [...plan.solids, { u0: bay.u, u1: bayInterior.u1, v0: 15, v1: 15.2 }]
    expect(crewRoute(from, to, walled, room, crewSpace.body)).toBeNull()
    expect(legClear(plan.solids, { u: bay.u - 4, v: bay.v }, { u: bay.u + 4, v: bay.v }, 0)).toBe(
      false,
    )
  })
  it('keeps the two mechanics on their own sides so they never meet', () => {
    for (const { car } of everyCar) {
      const plan = bayPlan(car)
      expect(plan.lane(1) - plan.lane(-1)).toBeGreaterThan(4)
      expect(plan.home(1).u).toBeGreaterThan(bay.u + 2)
      expect(plan.home(-1).u).toBeLessThan(bay.u - 2)
    }
  })
  it('reaches all four lift pads under the sills between the wheels and tucks the arms away', () => {
    for (const { car, wheels } of everyCar) {
      const reach = liftReach(car)
      expect(reach.across).toBeLessThan(car.halfWidth - 0.1)
      expect(reach.across).toBeGreaterThan(0.3)
      expect(reach.length).toBeLessThanOrEqual(liftGeometry.longest + 1e-6)
      expect(reach.length).toBeGreaterThan(liftGeometry.tucked)
      expect(reach.angle).toBeGreaterThan(0.05)
      expect(reach.angle).toBeLessThan(1.5)
      const tip = {
        u: liftGeometry.pivot - Math.sin(reach.angle) * reach.length,
        v: Math.cos(reach.angle) * reach.length,
      }
      expect(tip.u).toBeCloseTo(reach.across, 5)
      expect(tip.v).toBeCloseTo(reach.along, 5)
      for (const wheel of wheels)
        expect(Math.abs(wheel.v - bayCentre(car)) - reach.along).toBeGreaterThan(wheel.radius * 0.5)
    }
    for (const lift of liftRects(false)) {
      expect(lift.v1 - bay.v).toBeGreaterThanOrEqual(liftGeometry.tucked)
      expect(lift.v1 - bay.v).toBeLessThan(0.9)
      for (const post of bayPosts) {
        if (Math.sign(post.u0 - bay.u) !== Math.sign(lift.u0 - bay.u)) continue
        expect(lift.u0).toBeLessThanOrEqual(post.u0)
        expect(lift.u1).toBeGreaterThanOrEqual(post.u1)
      }
    }
  })
  it('picks the car up only after the pads touch and lifts it to a working height', () => {
    for (const { car } of everyCar) {
      expect(liftPose(0, car).car).toBe(0)
      expect(liftPose(0, car).arm + liftGeometry.pad).toBeLessThanOrEqual(car.clearance + 0.13)
      const sills = { ...car, sill: car.clearance + 0.09 }
      const touching = liftPose(1, sills, 0)
      expect(touching.car).toBe(0)
      expect(touching.arm + liftGeometry.pad).toBeCloseTo(sills.sill, 5)
      const high = liftRise(car, liftGeometry.high)
      const top = liftPose(1, car, high)
      expect(top.car).toBeCloseTo(high, 5)
      expect(top.car + car.height).toBeLessThan(liftGeometry.beam - 0.2)
      expect(top.car).toBeCloseTo(
        Math.min(liftGeometry.high, liftGeometry.beam - 0.25 - car.height),
        5,
      )
      if (car.height < 1.5) expect(top.car).toBeGreaterThan(0.9)
      let last = -1
      for (let step = 0; step <= 20; step++) {
        const pose = liftPose(step / 20, car, high)
        expect(pose.car).toBeGreaterThanOrEqual(last)
        last = pose.car
      }
    }
  })
  it('frames every shot clear of the lift posts, the car and the walls', () => {
    const shots = Object.keys(shotIndoors) as Shot[]
    for (const { name, car, wheels } of everyCar) {
      const plan = bayPlan(car)
      const near = wheels.filter((wheel) => wheel.u > bay.u)
      const scene: ShotScene = {
        car,
        focus: { u: bay.u, v: bay.v },
        height: 0.8,
        lift: 0,
        drift: 0,
        direction: 1,
        pose: { u: bay.u, v: front - 8, heading: Math.PI / 2 },
      }
      const check = (shot: Shot, focus: Spot, height: number, lift: number) => {
        scene.focus = focus
        scene.height = height
        scene.lift = lift
        for (const drift of [-1, 0, 1]) {
          scene.drift = drift
          const { eye, look, fov } = shotFrame(shot, scene)
          expect(fov).toBeLessThanOrEqual(50)
          if (shotIndoors[shot]) {
            expect(inside(grow(bayInterior, -cameraRoom.solid), eye)).toBe(true)
            expect(distanceToRect(plan.car, eye)).toBeGreaterThan(cameraRoom.car)
            for (const solid of bayFurniture)
              expect(distanceToRect(solid, eye)).toBeGreaterThan(cameraRoom.solid)
          } else if (shot !== 'arrive') {
            expect(eye.v).toBeLessThan(front - 0.75)
            const through = eye.u + ((look.u - eye.u) * (front - eye.v)) / (look.v - eye.v)
            if (look.v > front && shot !== 'leave')
              expect(Math.abs(through - bay.u)).toBeLessThan(door.to - bay.u - 0.3)
          }
          expect(eye.y).toBeGreaterThan(0.4)
          expect(eye.y).toBeLessThan(4.6)
          for (const post of bayPosts) {
            expect(distanceToRect(post, eye)).toBeGreaterThan(cameraRoom.solid)
            if (look.v > front && crosses(grow(post, 0.12), eye, look))
              throw new Error(`${name}: a lift post blocks the ${shot} shot`)
          }
        }
      }
      for (const lift of [0, liftGeometry.rise]) {
        for (const wheel of near) {
          const face = { u: wheel.u + wheel.width / 2, v: wheel.v }
          check('hub', face, wheel.radius + lift, lift)
          check(wheel.v > bayCentre(car) ? 'bow' : 'quarter', face, 0.9, lift)
        }
        check('high', scene.focus, 0.8, lift)
      }
      check('tips', scene.focus, 0.4, 0)
      check('ready', scene.focus, 0.8, 0)
      check('arrive', scene.focus, 0.8, 0)
      for (const direction of [1, -1] as const) {
        scene.direction = direction
        check('leave', scene.focus, 0.8, 0)
      }
      expect(shots.length).toBe(8)
    }
  })
})

const probe = () => ({ u: 0, v: 0, heading: 0, bend: 0 })

function cornersOf(car: BayCar, u: number, v: number, heading: number) {
  return (
    [
      [car.front, car.halfWidth],
      [car.front, -car.halfWidth],
      [-car.rear, car.halfWidth],
      [-car.rear, -car.halfWidth],
    ] as const
  ).map(([along, across]) => ({
    u: u + Math.cos(heading) * along - Math.sin(heading) * across,
    v: v + Math.sin(heading) * along + Math.cos(heading) * across,
  }))
}

describe('garage drive in and out', () => {
  const car = (everyCar.find((entry) => entry.name === 'supercar') as Fitted).car
  const stop = bayCentre(car)
  const starts: { u: number; v: number; heading: number; speed: number }[] = []
  for (const u of [-30, -18, -11, -7, -4.5, -2, 1.5, 6])
    for (const v of [-1.5, 1.5, 5, 7.5])
      for (const heading of [0, Math.PI, Math.PI / 2, -Math.PI / 2, 0.12])
        for (const speed of [0, 6]) {
          if (speed > 0 && Math.abs(Math.sin(heading)) > 0.5) continue
          starts.push({ u: bay.u + u + 4.5, v, heading, speed })
        }
  const legsFor = new Map(starts.map((start) => [start, entryLegs(start, start.speed, car, stop)]))
  it('ends square in the bay, nose first, with at most one reverse when starting still', () => {
    for (const start of starts) {
      const legs = legsFor.get(start) as DriveLeg[]
      const last = legs[legs.length - 1] as DriveLeg
      expect(last.reverse).toBe(false)
      const end = sampleLeg(last, last.length, probe())
      expect(end.u).toBeCloseTo(bay.u, 5)
      expect(end.v).toBeCloseTo(stop, 5)
      expect(Math.sin(end.heading)).toBeCloseTo(1, 4)
      const first = sampleLeg(legs[0] as DriveLeg, 0, probe())
      expect(first.u).toBeCloseTo(start.u, 6)
      expect(first.v).toBeCloseTo(start.v, 6)
      expect(Math.cos(first.heading - start.heading)).toBeGreaterThan(0.999)
      if (start.speed === 0) {
        expect(legs.length).toBeLessThanOrEqual(2)
        if (legs.length === 2) expect(legs.map((leg) => leg.reverse)).toEqual([true, false])
      } else expect(legs.filter((leg) => leg.reverse).length).toBeLessThanOrEqual(1)
      for (let index = 1; index < legs.length; index++) {
        const stopped = sampleLeg(legs[index - 1] as DriveLeg, Number.POSITIVE_INFINITY, probe())
        const resumed = sampleLeg(legs[index] as DriveLeg, 0, probe())
        expect(Math.hypot(resumed.u - stopped.u, resumed.v - stopped.v)).toBeLessThan(1e-6)
        expect(Math.cos(resumed.heading - stopped.heading)).toBeGreaterThan(0.999)
      }
    }
  })
  it('never touches the building and passes the door straight and centred', () => {
    for (const start of starts) {
      const legs = legsFor.get(start) as DriveLeg[]
      for (const leg of legs) {
        expect(checkLeg(car, leg, 0, 0.46).clear).toBe(true)
        for (let along = 0; along <= leg.length; along += 0.1) {
          const point = sampleLeg(leg, along, probe())
          expect(Number.isFinite(point.u + point.v + point.heading)).toBe(true)
          const nose = point.v + Math.sin(point.heading) * car.front
          if (nose > front && point.v < front) {
            expect(Math.sin(point.heading)).toBeGreaterThan(0.93)
            for (const corner of cornersOf(car, point.u, point.v, point.heading))
              if (corner.v > front - 0.25) {
                expect(corner.u).toBeGreaterThan(door.from + 0.2)
                expect(corner.u).toBeLessThan(door.to - 0.2)
              }
          }
        }
      }
    }
  })
  it('rolls straight in without reversing when already facing the door on the apron', () => {
    for (const u of [-1.6, -0.8, 0, 0.9, 1.6])
      for (const v of [5, 6.5, 7.6, front - car.front - 1.2])
        for (const turn of [-0.25, 0, 0.25]) {
          const legs = entryLegs({ u: bay.u + u, v, heading: Math.PI / 2 + turn }, 0, car, stop)
          if (legs.length !== 1 || legs[0]?.reverse)
            throw new Error(`Reversed from ${u}, ${v} facing the door`)
        }
  })
  it('stops for the reverse on the apron, never on the road', () => {
    for (const start of starts) {
      if (start.speed > 0) continue
      if (cornersOf(car, start.u, start.v, start.heading).some((corner) => corner.v < 3.4)) continue
      const legs = legsFor.get(start) as DriveLeg[]
      if (legs.length < 2) continue
      const cusp = sampleLeg(legs[0] as DriveLeg, Number.POSITIVE_INFINITY, probe())
      if (onRoad(car, cusp))
        throw new Error(`Stopped on the road from ${start.u}, ${start.v}, ${start.heading}`)
    }
    for (const [u, v, heading] of [
      [0.6, 9.3, 0],
      [0.6, 9.3, Math.PI],
      [-10, 9.3, Math.PI],
      [-10, 9.3, 0],
    ] as const) {
      const legs = entryLegs({ u, v, heading }, 0, car, stop)
      for (const leg of legs)
        for (let along = 0; along <= leg.length; along += 0.2)
          if (onRoad(car, sampleLeg(leg, along, probe())))
            throw new Error(`Drove onto the road from ${u}, ${v}, ${heading}`)
    }
  })
  it('times every leg as one eased move that settles in about a second', () => {
    for (const start of starts) {
      const route = planEntry(start, start.speed, car, stop, 0)
      let total = 0
      for (const [index, leg] of route.legs.entries()) {
        const timing = route.timings[index] as (typeof route.timings)[number]
        total += timing.duration
        const state = { distance: 0, speed: 0 }
        let previous = timedAt(timing, 0, { distance: 0, speed: 0 })
        const frame = 1 / 120
        let crawl = 0
        for (let clock = frame; clock <= timing.duration + frame; clock += frame) {
          timedAt(timing, clock, state)
          expect(state.distance).toBeGreaterThanOrEqual(previous.distance - 1e-9)
          const accel = (state.speed - previous.speed) / frame
          expect(accel).toBeLessThan(routePace.gain * 1.5 + 0.01)
          expect(accel).toBeGreaterThan(-routePace.brake * 1.5 - 0.01)
          if (state.speed < 0.6 && clock > timing.duration / 2) crawl += frame
          previous = { ...state }
        }
        expect(previous.distance).toBeCloseTo(leg.length, 6)
        if (!leg.rolling) expect(crawl).toBeLessThan(1)
      }
      expect(total).toBeGreaterThan(2)
      expect(total).toBeLessThan(30)
    }
  })
  it('opens the door in time for the nose', () => {
    const route = planEntry({ u: bay.u + 0.9, v: 7.6, heading: Math.PI / 2 }, 0, car, stop, 0)
    const timing = route.timings[0] as (typeof route.timings)[number]
    const leg = route.legs[0] as DriveLeg
    const state = { distance: 0, speed: 0 }
    for (let clock = 0; clock < timing.duration; clock += 0.01) {
      timedAt(timing, clock, state)
      const point = sampleLeg(leg, state.distance, probe())
      if (point.v + car.front > front - routeLayout.doorLead) {
        expect(clock - route.door).toBeGreaterThan(routeLayout.doorTime)
        break
      }
    }
  })
  it('leaves by backing out onto the apron, pausing, then driving forward into its own lane', () => {
    for (const { name, car } of everyCar.filter((_, index) => index % 5 === 0))
      for (const side of [1, -1] as const)
        for (const direction of [1, -1] as const) {
          const lane = exitLane(side, direction)
          expect(Math.abs(lane)).toBe(roadways.narrow.lane)
          expect(Math.sign(lane)).toBe(side * direction)
          const route = planExit(car, bayCentre(car), direction, lane)
          const out = route.legs
          expect(out.map((leg) => leg.reverse)).toEqual([true, false])
          expect(out[1]?.rolling).toBe(true)
          const first = sampleLeg(out[0] as DriveLeg, 0, probe())
          expect(first.u).toBeCloseTo(bay.u, 5)
          expect(first.v).toBeCloseTo(bayCentre(car), 5)
          expect(Math.sin(first.heading)).toBeCloseTo(1, 4)
          const back = out[0] as DriveLeg
          const stopped = sampleLeg(back, back.length, probe())
          expect(onRoad(car, stopped)).toBe(false)
          const ahead = out[1] as DriveLeg
          const resumed = sampleLeg(ahead, 0, probe())
          expect(resumed.u).toBeCloseTo(stopped.u, 4)
          expect(resumed.v).toBeCloseTo(stopped.v, 4)
          expect(Math.cos(resumed.heading - stopped.heading)).toBeGreaterThan(0.999)
          const end = sampleLeg(ahead, ahead.length, probe())
          expect(end.v).toBeCloseTo(lane, 3)
          expect(Math.cos(end.heading)).toBeCloseTo(direction, 3)
          expect((end.u - bay.u) * direction).toBeGreaterThan(4)
          expect(route.timings[1]?.speed.at(-1)).toBeGreaterThan(4)
          for (const leg of out)
            for (let along = 0; along <= leg.length; along += 0.1) {
              const point = sampleLeg(leg, along, probe())
              for (const corner of cornersOf(car, point.u, point.v, point.heading)) {
                if (
                  corner.v > front - 0.1 &&
                  (corner.u < door.from + 0.2 || corner.u > door.to - 0.2)
                )
                  throw new Error(
                    `${name}: the car clips the door frame leaving at ${corner.u}, ${corner.v}`,
                  )
                expect(corner.v).toBeGreaterThan(-garageLayout.roadEdge - 0.6)
              }
            }
        }
  })
})
