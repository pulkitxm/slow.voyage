import { describe, expect, it } from 'bun:test'
import { carBodies, wheelGeometry } from './car-bodies'
import { footprints } from './collision'
import {
  type BayCar,
  type BayWheel,
  bayCentre,
  bayFurniture,
  bayInterior,
  bayLifts,
  bayPlan,
  bayPosts,
  type CrewSide,
  cameraInside,
  cameraRoom,
  crewRoom,
  crewRoute,
  crewSpace,
  type DriveLeg,
  type DriveSample,
  distanceToRect,
  doorway,
  drivePace,
  drivePath,
  driveSpeed,
  exitLane,
  exitLayout,
  freeSpot,
  inside,
  leavePath,
  legClear,
  liftGeometry,
  liftPose,
  liftReach,
  liftRise,
  outsideShot,
  routeLength,
  type Shot,
  type ShotScene,
  type Spot,
  sampleLeg,
  shotFrame,
  sightClear,
  wheelSpot,
} from './garage-plan'
import { garageLayout } from './garages'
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
          ...mine.map((wheel) => wheelSpot(side, wheel)),
          ...mine.map((wheel) => plan.stage(side, wheel.v)),
          { u: plan.lane(side), v: bayCentre(car) + 1.6 },
          { u: plan.lane(side), v: plan.nose },
          { u: plan.lane(side), v: plan.tail },
        ]
        for (const stop of stops) {
          const free = freeSpot(stop, plan.solids, room, crewSpace.body)
          if (Math.hypot(free.u - stop.u, free.v - stop.v) > 0.45)
            throw new Error(`${name}: a stop at ${stop.u},${stop.v} is inside something`)
        }
        for (const wheel of mine)
          for (const spot of [plan.fresh(side, wheel.v), plan.spent(side, wheel.v)]) {
            expect(inside(bayInterior, spot)).toBe(true)
            expect(Math.abs(spot.u - bayInterior.u0)).toBeGreaterThan(0.4)
            for (const solid of plan.solids)
              if (distanceToRect(solid, spot) < 0.36)
                throw new Error(
                  `${name}: a staged wheel at ${spot.u},${spot.v} is inside something`,
                )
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
    for (const lift of bayLifts) {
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
      if (car.height < 1.5)
        expect(top.car + car.clearance).toBeGreaterThan(liftGeometry.headroom - 0.1)
      let last = -1
      for (let step = 0; step <= 20; step++) {
        const pose = liftPose(step / 20, car, high)
        expect(pose.car).toBeGreaterThanOrEqual(last)
        last = pose.car
      }
    }
  })
  it('frames every shot clear of the lift posts, the car and the walls', () => {
    const inside: Shot[] = ['rear', 'front', 'hub', 'carry', 'lift', 'under', 'tips']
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
        pose: { u: bay.u, v: bayCentre(car), heading: Math.PI / 2 },
      }
      const check = (shot: Shot, focus: Spot, height: number, lift: number) => {
        scene.focus = focus
        scene.height = height
        scene.lift = lift
        for (const drift of [-1, 0, 1]) {
          scene.drift = drift
          const { eye, look } = shotFrame(shot, scene)
          if (outsideShot(shot)) {
            expect(eye.v).toBeLessThan(front - 1)
            const through = eye.u + ((look.u - eye.u) * (front - eye.v)) / (look.v - eye.v)
            if (look.v > front)
              expect(Math.abs(through - bay.u)).toBeLessThan(door.to - bay.u - 0.5)
            expect(doorway(eye, { u: bay.u + 4.4, v: front + 0.8 })).not.toBeNull()
            expect(doorway(eye, { u: bay.u + 1, v: front + 3 })).toBeNull()
          } else if (shot !== 'tips') {
            expect(eye.u).toBeGreaterThanOrEqual(cameraRoom.near)
            expect(eye.u).toBeLessThanOrEqual(bayInterior.u1 - cameraRoom.margin)
            expect(eye.v).toBeGreaterThanOrEqual(bayInterior.v0 + cameraRoom.margin)
            expect(eye.v).toBeLessThanOrEqual(bayInterior.v1 - cameraRoom.margin)
            for (const solid of bayFurniture)
              expect(distanceToRect(solid, eye)).toBeGreaterThan(0.25)
          }
          expect(eye.y).toBeGreaterThanOrEqual(cameraRoom.floor)
          expect(eye.y).toBeLessThan(4.6)
          expect(distanceToRect(plan.car, eye)).toBeGreaterThan(
            shot === 'front' || shot === 'rear' ? 0.95 : 1.2,
          )
          for (const post of bayPosts) {
            expect(distanceToRect(post, eye)).toBeGreaterThan(1.1)
            if (!sightClear(eye, look, [post], 0.12))
              throw new Error(`${name}: a lift post blocks the ${shot} shot`)
          }
        }
      }
      for (const lift of [0, liftGeometry.rise]) {
        for (const wheel of near) {
          const face = { u: wheel.u + wheel.width / 2, v: wheel.v }
          check('hub', face, wheel.radius + lift, lift)
          check('carry', { u: plan.lane(1), v: wheel.v }, 1, lift)
        }
        check('lift', scene.focus, 0.8, lift)
      }
      const flank = bay.u + car.halfWidth
      for (const v of [plan.car.v1 - 0.4, bayCentre(car) + 0.9])
        check('front', { u: flank, v }, 0.8, 0)
      for (const v of [plan.car.v0 + 0.4, bayCentre(car) - 0.9])
        check('rear', { u: flank, v }, 0.8, 0)
      check('under', { u: bay.u, v: plan.car.v0 + 0.62 }, 1.5, liftGeometry.high)
      check('tips', scene.focus, 0.4, 0)
      check('ready', scene.focus, 0.8, 0)
      for (const direction of [1, -1] as const) {
        scene.direction = direction
        check('leave', scene.focus, 0.8, 0)
      }
      expect(inside.every((shot) => !outsideShot(shot))).toBe(true)
    }
    expect(cameraInside(-40, 0, -3)).toEqual({
      u: cameraRoom.near,
      v: bayInterior.v0 + cameraRoom.margin,
      y: cameraRoom.floor,
    })
  })
})

function drive(legs: DriveLeg[], speed: number) {
  const sample: DriveSample = { u: 0, v: 0, heading: 0, bend: 0 }
  let time = 0
  let tightest = Number.POSITIVE_INFINITY
  let fastest = 0
  let pace = speed
  const trail: DriveSample[] = []
  for (const leg of legs) {
    let distance = 0
    if (leg.reverse) pace = 0
    while (distance < leg.length - 0.004) {
      sampleLeg(leg, distance, sample)
      pace = driveSpeed(leg, distance, pace, sample, 1 / 60)
      distance += pace / 60
      time += 1 / 60
      fastest = Math.max(fastest, pace)
      if (Math.abs(sample.bend) > 1e-6) tightest = Math.min(tightest, 1 / Math.abs(sample.bend))
      trail.push({ ...sample })
      if (time > 120) throw new Error('The drive never finished')
    }
    if (!leg.rolling) pace = 0
  }
  return { time, tightest, fastest, trail, final: pace }
}

describe('garage drive in and out', () => {
  const starts: { u: number; v: number; heading: number; speed: number }[] = []
  for (const u of [-34, -26, -18, -14.5, -11, -8, -4.5, -1, 1.5])
    for (const v of [-3, 0, 2, 4])
      for (const heading of [0, Math.PI, 0.12, -0.1])
        for (const speed of [0, 4, 9]) starts.push({ u: bay.u + u + 4.5, v, heading, speed })
  it('ends square in the bay, nose first, from anywhere the prompt allows', () => {
    for (const start of starts) {
      const legs = drivePath(start, start.speed)
      const last = legs[legs.length - 1] as DriveLeg
      expect(last.reverse).toBe(false)
      const end = sampleLeg(last, last.length, { u: 0, v: 0, heading: 0, bend: 0 })
      expect(end.u).toBeCloseTo(bay.u, 5)
      expect(end.v).toBeCloseTo(bay.v, 5)
      expect(Math.sin(end.heading)).toBeCloseTo(1, 5)
      const first = legs[0] as DriveLeg
      expect(first.u[0]).toBeCloseTo(start.u, 6)
      expect(first.v[0]).toBeCloseTo(start.v, 6)
    }
  })
  it('is lined up straight before the nose reaches the door and never touches the frame', () => {
    for (const start of starts) {
      const { trail } = drive(drivePath(start, start.speed), start.speed)
      for (const point of trail) {
        expect(Number.isFinite(point.u + point.v + point.heading)).toBe(true)
        if (point.v > front - 3.2) {
          expect(Math.abs(point.u - bay.u)).toBeLessThan(0.25)
          expect(Math.sin(point.heading)).toBeGreaterThan(0.985)
        }
        expect(point.v).toBeGreaterThan(-garageLayout.roadEdge - 4)
      }
    }
  })
  it('turns no tighter than a real car can and takes a sensible time', () => {
    for (const start of starts) {
      const run = drive(drivePath(start, start.speed), start.speed)
      expect(run.tightest).toBeGreaterThan(start.v <= 2 ? 3.5 : 2.1)
      expect(run.time).toBeGreaterThan(2.5)
      expect(run.time).toBeLessThan(42)
      expect(run.fastest).toBeLessThanOrEqual(Math.max(start.speed, drivePace.cruise) + 0.01)
    }
  })
  it('backs up first when the door is already behind or beside the car', () => {
    const past = drivePath({ u: bay.u + 4, v: 2, heading: 0 })
    expect(past.length).toBe(2)
    expect(past[0]?.reverse).toBe(true)
    const direct = drivePath({ u: bay.u - 12, v: 2, heading: 0 })
    expect(direct.length).toBe(1)
    const away = drivePath({ u: bay.u - 12, v: 2, heading: Math.PI }, 6)
    expect(away.map((leg) => leg.reverse)).toEqual([false, true, false])
  })
  it('leaves by backing out, swinging round and driving forward into its own lane', () => {
    for (const { name, car } of everyCar.filter((_, index) => index % 5 === 0))
      for (const side of [1, -1] as const)
        for (const direction of [1, -1] as const) {
          const lane = exitLane(side, direction)
          expect(Math.abs(lane)).toBe(exitLayout.lane)
          expect(Math.sign(lane)).toBe(side * direction)
          const out = leavePath(car, direction, lane)
          expect(out.map((leg) => leg.reverse)).toEqual([true, false])
          expect(out[1]?.rolling).toBe(true)
          const probe = { u: 0, v: 0, heading: 0, bend: 0 }
          const first = sampleLeg(out[0] as DriveLeg, 0, probe)
          expect(first.u).toBeCloseTo(bay.u, 5)
          expect(first.v).toBeCloseTo(bayCentre(car), 5)
          expect(Math.sin(first.heading)).toBeCloseTo(1, 4)
          const back = out[0] as DriveLeg
          const stopped = sampleLeg(back, back.length, { ...probe })
          const ahead = out[1] as DriveLeg
          const resumed = sampleLeg(ahead, 0, { ...probe })
          expect(resumed.u).toBeCloseTo(stopped.u, 4)
          expect(resumed.v).toBeCloseTo(stopped.v, 4)
          expect(Math.cos(resumed.heading - stopped.heading)).toBeGreaterThan(0.97)
          expect(back.length).toBeLessThan(22)
          const end = sampleLeg(ahead, ahead.length, { ...probe })
          expect(end.v).toBeCloseTo(lane, 3)
          expect(Math.cos(end.heading)).toBeCloseTo(direction, 3)
          expect((end.u - bay.u) * direction).toBeGreaterThan(4)
          const run = drive(out, 0)
          expect(run.tightest).toBeGreaterThan(4.6)
          expect(run.time).toBeLessThan(30)
          expect(run.final).toBeGreaterThan(4)
          let progress = Number.NEGATIVE_INFINITY
          for (const point of run.trail) {
            const corners = [
              [car.front, car.halfWidth],
              [car.front, -car.halfWidth],
              [-car.rear, car.halfWidth],
              [-car.rear, -car.halfWidth],
            ] as const
            for (const [along, across] of corners) {
              const u = point.u + Math.cos(point.heading) * along - Math.sin(point.heading) * across
              const v = point.v + Math.sin(point.heading) * along + Math.cos(point.heading) * across
              if (v > front - 0.1 && (u < door.from + 0.2 || u > door.to - 0.2))
                throw new Error(`${name}: the car clips the door frame leaving at ${u}, ${v}`)
              expect(v).toBeGreaterThan(-garageLayout.roadEdge - 0.6)
            }
          }
          const lastLeg = run.trail.slice(-Math.floor(run.trail.length / 4))
          for (const point of lastLeg) {
            expect((point.u - bay.u) * direction).toBeGreaterThanOrEqual(progress - 1e-6)
            progress = (point.u - bay.u) * direction
            expect(Math.cos(point.heading) * direction).toBeGreaterThan(0.3)
          }
        }
  })
})
