import { describe, expect, it } from 'bun:test'
import * as THREE from 'three'
import {
  type BayCar,
  bayInterior,
  bayPlan,
  crewSpace,
  distanceToRect,
  exitLane,
  liftGeometry,
  liftRise,
} from './garage-plan'
import { buildBayRig, stepDoor } from './garage-rig'
import { type GarageHooks, type GarageJob, GarageSession, type Pose } from './garage-session'
import { type Garage, garageLayout } from './garages'
import { type CoverKind, coverKinds } from './grime'

const { bay, front } = garageLayout

const cars: Record<string, BayCar> = {
  coupe: {
    halfWidth: 0.93,
    front: 2.25,
    rear: 2.3,
    height: 1.28,
    clearance: 0.11,
    wheelbase: 2.46,
    lifts: true,
  },
  pickup: {
    halfWidth: 1.04,
    front: 2.68,
    rear: 2.79,
    height: 1.9,
    clearance: 0.22,
    wheelbase: 3.4,
    lifts: true,
  },
}

function bench(side: 1 | -1, car: BayCar) {
  const scene = new THREE.Scene()
  const group = new THREE.Group()
  group.position.set(40, 3, -120)
  group.rotation.y = 0.6
  scene.add(group)
  const material = new THREE.MeshBasicMaterial()
  const rig = buildBayRig(side, material)
  group.add(rig.group)
  group.updateMatrixWorld(true)
  const log: string[] = []
  const state = {
    fills: { paint: 0, foam: 0, rinse: 0, dry: 0 } as Record<CoverKind, number>,
    stamps: { paint: 0, foam: 0, rinse: 0, dry: 0 } as Record<CoverKind, number>,
    tops: 0,
    tint: '',
    sheen: 0,
    grime: 0.8,
    hiss: 0,
    reach: 0,
  }
  const clean = () => {
    for (const kind of coverKinds) state.fills[kind] = state.stamps[kind] = 0
  }
  const garage: Garage = { id: 1, s: 120, side, x: 40, floor: 3, pad: 3.04, yaw: 0 }
  const session: { current: GarageSession | null } = { current: null }
  const rests = [
    [-0.8, car.wheelbase / 2],
    [0.8, car.wheelbase / 2],
    [-0.8, -car.wheelbase / 2],
    [0.8, -car.wheelbase / 2],
  ] as const
  const hooks: GarageHooks = {
    cover: (kind, point, _radius, top) => {
      state.stamps[kind]++
      if (top) state.tops++
      const live = session.current
      if (!live) return
      const from = live.crew
        .map((member) => group.localToWorld(member.root.position.clone()))
        .reduce((best, at) => Math.min(best, Math.hypot(at.x - point.x, at.z - point.z)), 99)
      state.reach = Math.max(state.reach, from)
    },
    coverFill: (kind, level) => {
      log.push(`fill ${kind} ${level} after ${state.stamps[kind]}`)
      state.fills[kind] = level
      if (!level) state.stamps[kind] = 0
    },
    paintTint: (color) => {
      state.tint = color
    },
    slide: () => {},
    washed: () => {
      clean()
      state.grime = 0
      log.push('washed')
    },
    painted: (color) => {
      state.fills.paint = state.stamps.paint = 0
      log.push(`painted ${color}`)
    },
    sheen: (level) => {
      state.sheen = level
    },
    cleared: () => {
      clean()
      log.push('cleared')
    },
    wheelSwap: (index, style) => log.push(`swap ${index} ${style}`),
    wheelsFitted: (style, finish) => log.push(`fitted ${style} ${finish}`),
    wheelProp: () => new THREE.Group(),
    exhaustFitted: (exhaust) => log.push(`exhaust ${exhaust}`),
    hiss: (level) => {
      state.hiss = level
    },
    ratchet: () => {},
    blip: (strength) => log.push(`blip ${strength}`),
    wheelCount: () => 4,
    wheelHub: (index, target) => {
      const live = session.current
      const [x, z] = rests[index] ?? [0, 0]
      if (!live) return target.set(0, 0, 0)
      const lift = Math.max(0, live.lift - liftGeometry.droop)
      target.set(x, 0.33 + lift, z)
      target.applyAxisAngle(new THREE.Vector3(0, 1, 0), live.pose.yaw)
      return target.add(new THREE.Vector3(live.pose.x, live.pose.y, live.pose.z))
    },
    wheelSize: () => ({ radius: 0.33, width: 0.25 }),
    tailpipes: (targets) => {
      const live = session.current
      targets[0] = (targets[0] ?? new THREE.Vector3()).set(
        live?.pose.x ?? 0,
        (live?.pose.y ?? 0) + 0.3,
        live?.pose.z ?? 0,
      )
      return 1
    },
    car: () => car,
    ground: () => 2.6,
    slope: () => 0,
    calm: () => false,
  }
  const made = new GarageSession(scene, { site: () => ({ group, rig }) }, hooks)
  session.current = made
  const start = group.localToWorld(new THREE.Vector3(side * 1.8, -0.4, 14.5))
  const pose: Pose = { x: start.x, y: start.y, z: start.z, yaw: 0.6 }
  return { session: made, group, rig, garage, log, state, pose, scene }
}

type Bench = ReturnType<typeof bench>

function watch(rigged: Bench, car: BayCar, side: 1 | -1) {
  const { session, group } = rigged
  const plan = bayPlan(car)
  const spots = session.crew.map((member) => ({
    u: -member.root.position.z,
    v: side * member.root.position.x,
  }))
  const margin = crewSpace.body - 0.02
  const solids = session.under
    ? plan.solids.filter((solid) => solid !== plan.car)
    : [...plan.solids, ...plan.props]
  for (const [index, spot] of spots.entries()) {
    for (const solid of solids)
      if (distanceToRect(solid, spot) < margin)
        throw new Error(
          `Mechanic ${index} walked into something at ${spot.u}, ${spot.v} during ${session.status().step}`,
        )
    expect(Math.sign(spot.u - bay.u)).toBe(index === 0 ? 1 : -1)
    expect(spot.u).toBeGreaterThan(bayInterior.u0 + margin)
    expect(spot.u).toBeLessThan(bayInterior.u1 - margin)
    expect(spot.v).toBeGreaterThan(bayInterior.v0 + margin)
    expect(spot.v).toBeLessThan(bayInterior.v1 - margin)
  }
  const [one, two] = spots
  if (one && two)
    expect(Math.hypot(one.u - two.u, one.v - two.v)).toBeGreaterThan(2 * crewSpace.body)
  const eye = group.worldToLocal(session.camera.clone())
  const lens = { u: -eye.z, v: side * eye.x }
  expect(eye.y).toBeGreaterThan(0.3)
  expect(eye.y).toBeLessThan(4.6)
  if (session.inside) {
    const indoors = lens.v > front - 0.4
    if (indoors) {
      expect(lens.u).toBeGreaterThan(bayInterior.u0 + 0.3)
      expect(lens.u).toBeLessThan(bayInterior.u1 - 0.3)
      expect(lens.v).toBeLessThan(bayInterior.v1 - 0.3)
      if (lens.v < front + 0.3) expect(Math.abs(lens.u - bay.u)).toBeLessThan(2.7)
    }
    for (const solid of plan.solids)
      if (distanceToRect(solid, lens) < 0.45)
        throw new Error(
          `The camera is inside something at ${lens.u}, ${lens.v} during ${session.status().step}`,
        )
    for (const [index, spot] of spots.entries())
      if (Math.hypot(spot.u - lens.u, spot.v - lens.v) < 0.6)
        throw new Error(
          `Mechanic ${index} at ${spot.u}, ${spot.v} walked into the lens at ${lens.u}, ${lens.v} on the ${session.shot} shot during ${session.status().step}`,
        )
  }
}

function run(rigged: Bench, car: BayCar, side: 1 | -1, until: () => boolean, limit = 150) {
  let time = 0
  let settled: Pose | null = null
  let speed = 0
  while (!until()) {
    stepDoor(rigged.rig, 1 / 30)
    rigged.session.update(1 / 30, (pose, pace) => {
      settled = pose
      speed = pace
    })
    if (rigged.session.active) watch(rigged, car, side)
    time += 1 / 30
    if (time > limit) throw new Error(`Still ${rigged.session.phase} after ${limit} seconds`)
  }
  return { time, settled: settled as Pose | null, speed }
}

function rested(rigged: Bench, car: BayCar) {
  const { session, rig } = rigged
  expect(session.phase).toBe('ready')
  expect(session.job).toBeNull()
  expect(session.lift).toBe(0)
  expect(session.status().progress).toBe(0)
  for (const place of session.wheelPlaces) expect(place.held).toBe(false)
  for (const carriage of rig.carriages)
    expect(carriage.position.y).toBeCloseTo(liftGeometry.rest, 5)
  for (const arm of rig.arms) {
    expect(Math.abs(Math.sin(arm.rotation.y))).toBeLessThan(1e-6)
    expect((arm.userData.pad as THREE.Object3D).position.x).toBeLessThanOrEqual(liftGeometry.tucked)
  }
  for (const member of session.crew) expect(member.tool === 'none' || member.stowing).toBe(true)
  expect(session.mist.active).toBe(false)
  expect(session.water.active).toBe(false)
  expect(session.props.trays.every((tray) => !tray.visible)).toBe(true)
  expect(session.props.hubs.every((hub) => !hub.visible)).toBe(true)
  expect(session.props.parts.every((part) => !part.visible)).toBe(true)
  expect(session.stands.every((stand) => !stand.visible)).toBe(true)
  expect(session.under).toBe(false)
  expect(session.plan.props.length).toBe(0)
  expect(session.splash.active).toBe(false)
  expect(rigged.state.hiss).toBe(0)
  expect(car.lifts).toBe(true)
}

const jobs: GarageJob[] = [
  { kind: 'wash' },
  { kind: 'paint', color: '#1f6fd0' },
  { kind: 'wheels', style: 'mesh', finish: 'bronze' },
  { kind: 'exhaust', exhaust: 'sport' },
]

const outcome: Record<GarageJob['kind'], string> = {
  wash: 'washed',
  paint: 'painted #1f6fd0',
  wheels: 'fitted mesh bronze',
  exhaust: 'exhaust sport',
}

describe('garage session', () => {
  for (const side of [1, -1] as const)
    for (const [name, car] of Object.entries(cars))
      it(`drives a ${name} in, does every job and backs out on side ${side}`, () => {
        const rigged = bench(side, car)
        const { session, garage, pose, log, state, rig, group } = rigged
        expect(session.enter(garage, pose, 4)).toBe(true)
        expect(session.status().phase).toBe('entering')
        const drive = run(rigged, car, side, () => session.phase !== 'entering')
        expect(drive.time).toBeGreaterThan(2.5)
        expect(drive.time).toBeLessThan(30)
        expect(rig.open).toBe(1)
        const parked = group.worldToLocal(
          new THREE.Vector3(session.pose.x, session.pose.y, session.pose.z),
        )
        expect(-parked.z).toBeCloseTo(bay.u, 4)
        expect(side * parked.x).toBeCloseTo(bay.v, 4)
        expect(parked.y).toBeCloseTo(0.06, 4)
        rested(rigged, car)
        for (const job of jobs) {
          log.length = 0
          expect(session.choose(job)).toBe(true)
          expect(session.choose(job)).toBe(false)
          expect(session.leave()).toBe(false)
          let highest = 0
          let held = 0
          let last = 0
          const took = run(rigged, car, side, () => {
            highest = Math.max(highest, session.lift)
            held = Math.max(held, session.wheelPlaces.filter((place) => place.held).length)
            const progress = session.status().progress
            if (session.phase === 'working') {
              expect(progress).toBeGreaterThanOrEqual(last - 1e-9)
              last = progress
            }
            return session.phase !== 'working'
          })
          expect(took.time).toBeGreaterThan(6)
          expect(took.time).toBeLessThan(95)
          expect(session.status().done.length).toBeGreaterThan(4)
          expect(log).toContain(outcome[job.kind])
          rested(rigged, car)
          if (job.kind === 'wheels') {
            expect(highest).toBeCloseTo(liftGeometry.rise, 4)
            expect(held).toBe(2)
            for (let wheel = 0; wheel < 4; wheel++)
              expect(log.indexOf(`swap ${wheel} mesh`)).toBeGreaterThanOrEqual(0)
            expect(log.indexOf('fitted mesh bronze')).toBeGreaterThan(log.indexOf('swap 3 mesh'))
          }
          if (job.kind === 'exhaust') {
            expect(highest).toBeCloseTo(liftRise(car, liftGeometry.high), 4)
            expect(highest + car.clearance).toBeGreaterThan(1.6)
            expect(log.filter((entry) => entry.startsWith('blip')).length).toBe(3)
            expect(log.indexOf('exhaust sport')).toBeLessThan(log.indexOf('blip 0.75'))
          }
          if (job.kind === 'wash') {
            expect(state.grime).toBe(0)
            const rinsed = log.find((entry) => entry.startsWith('fill rinse 1'))
            expect(Number(rinsed?.split(' ').pop())).toBeGreaterThan(200)
            expect(log.indexOf('fill foam 0 after 0')).toBe(0)
          }
          if (job.kind === 'paint') {
            expect(state.tint).toBe('#1f6fd0')
            const cured = log.filter((entry) => entry.startsWith('fill paint 1'))
            expect(cured.length).toBe(1)
            expect(Number(cured[0]?.split(' ').pop())).toBeGreaterThan(400)
            expect(log.indexOf(cured[0] as string)).toBeGreaterThan(0)
            expect(state.tops).toBeGreaterThan(50)
          }
        }
        expect(state.reach).toBeLessThan(3.1)
        expect(session.leave()).toBe(true)
        const out = run(rigged, car, side, () => !session.active)
        const left = out.settled as Pose | null
        if (!left) throw new Error('The car never left')
        const road = group.worldToLocal(new THREE.Vector3(left.x, left.y, left.z))
        expect(side * road.x).toBeCloseTo(exitLane(side, 1), 2)
        expect(-road.z - bay.u).toBeGreaterThan(4)
        expect(Math.cos(left.yaw - pose.yaw)).toBeGreaterThan(0.995)
        expect(out.speed).toBeGreaterThan(4)
        expect(out.time).toBeLessThan(30)
        expect(rig.wanted).toBe(0)
        expect(session.crew.every((member) => member.root.parent === null)).toBe(true)
        session.dispose()
      })
  it('skips any job at any moment and leaves nothing half done', () => {
    const car = cars.coupe as BayCar
    for (const job of jobs)
      for (const after of [0, 0.4, 2.2, 4.9, 7.3, 11.6, 16.2, 21.5, 27.8]) {
        const rigged = bench(-1, car)
        const { session, garage, pose, log, state } = rigged
        session.enter(garage, pose)
        expect(session.skip()).toBe(true)
        expect(session.phase).toBe('ready')
        expect(session.skip()).toBe(false)
        session.update(1 / 30, () => {})
        session.choose(job)
        let time = 0
        while (time < after && session.phase === 'working') {
          session.update(1 / 30, () => {})
          time += 1 / 30
        }
        const working = session.phase === 'working'
        expect(session.skip()).toBe(working)
        session.update(1 / 30, () => {})
        rested(rigged, car)
        expect(log).toContain(outcome[job.kind])
        expect(state.fills.paint + state.fills.foam + state.fills.rinse + state.fills.dry).toBe(0)
        if (job.kind === 'wheels')
          for (let wheel = 0; wheel < 4; wheel++) expect(log).toContain(`swap ${wheel} mesh`)
        const plan = bayPlan(car)
        for (const [index, member] of session.crew.entries()) {
          if (!working) continue
          const home = plan.home(index === 0 ? 1 : -1)
          expect(-member.root.position.z).toBeCloseTo(home.u, 4)
          expect(-member.root.position.x).toBeCloseTo(home.v, 4)
          expect(member.walking).toBe(false)
        }
        expect(session.choose({ kind: 'wash' })).toBe(true)
        session.dispose()
      }
  })
  it('keeps tools in hand until the mechanics are back at their idle spots, then puts them away', () => {
    const car = cars.coupe as BayCar
    const rigged = bench(1, car)
    const { session, garage, pose } = rigged
    session.enter(garage, pose)
    session.skip()
    session.choose({ kind: 'paint', color: '#1f6fd0' })
    run(rigged, car, 1, () => session.phase !== 'working')
    expect(session.crew.some((member) => member.tool === 'spray')).toBe(true)
    for (const member of session.crew) expect(member.tool === 'none' || member.stowing).toBe(true)
    run(rigged, car, 1, () => session.crew.every((member) => !member.walking), 20)
    for (let frame = 0; frame < 30; frame++) session.update(1 / 30, () => {})
    for (const member of session.crew) expect(member.tool).toBe('none')
    const plan = bayPlan(car)
    const home = plan.home(1)
    const idle = session.crew[0]?.root.position
    expect(-(idle?.z ?? 0)).toBeCloseTo(home.u, 1)
    const lens = rigged.group.worldToLocal(session.camera.clone())
    expect(Math.hypot(-lens.z - home.u, lens.x - home.v)).toBeGreaterThan(3)
    session.dispose()
  })
  it('lays a contact shadow under the car and each mechanic and fades it as the car rises', () => {
    const car = cars.coupe as BayCar
    const rigged = bench(1, car)
    const { session, garage, pose } = rigged
    session.enter(garage, pose)
    session.skip()
    session.update(1 / 30, () => {})
    const [under, ...feet] = session.props.shades
    if (!under) throw new Error('No shadow')
    const parked = rigged.group.worldToLocal(
      new THREE.Vector3(session.pose.x, session.pose.y, session.pose.z),
    )
    expect(under.position.x).toBeCloseTo(parked.x, 4)
    expect(under.position.z).toBeCloseTo(parked.z, 4)
    expect(under.position.y - parked.y).toBeLessThan(0.02)
    expect(under.scale.z).toBeGreaterThan(car.front + car.rear)
    for (const [index, foot] of feet.entries()) {
      const member = session.crew[index]
      expect(foot.position.x).toBeCloseTo(member?.root.position.x ?? 99, 4)
      expect(foot.position.z).toBeCloseTo(member?.root.position.z ?? 99, 4)
    }
    const grounded = (under.material as THREE.MeshBasicMaterial).opacity
    session.choose({ kind: 'exhaust', exhaust: 'sport' })
    run(rigged, car, 1, () => session.lift > 1.2)
    expect((under.material as THREE.MeshBasicMaterial).opacity).toBeLessThan(grounded * 0.5)
    session.dispose()
  })
  it('keeps the body level through slow and uneven frames', () => {
    const car = cars.coupe as BayCar
    const rigged = bench(1, car)
    const { session, garage, pose, rig } = rigged
    session.enter(garage, pose, 8)
    let frame = 0
    while (session.phase === 'entering' && frame < 4000) {
      const dt = frame % 3 === 0 ? 0.25 : frame % 3 === 1 ? 0.004 : 0.09
      stepDoor(rig, dt)
      session.update(dt, () => {})
      expect(Math.abs(session.pitch)).toBeLessThanOrEqual(0.05)
      expect(Math.abs(session.lean)).toBeLessThanOrEqual(0.05)
      expect(
        Number.isFinite(session.pose.x + session.pose.y + session.pose.z + session.pose.yaw),
      ).toBe(true)
      frame++
    }
    expect(session.phase).toBe('ready')
    for (let settle = 0; settle < 40; settle++) session.update(0.1, () => {})
    expect(Math.abs(session.pitch)).toBeLessThan(0.002)
    expect(Math.abs(session.lean)).toBeLessThan(0.002)
    session.dispose()
  })
  it('skips the drive in and the drive out', () => {
    const car = cars.pickup as BayCar
    const rigged = bench(1, car)
    const { session, garage, pose } = rigged
    session.enter(garage, pose, 6)
    for (let frame = 0; frame < 20; frame++) session.update(1 / 30, () => {})
    session.skip()
    rested(rigged, car)
    expect(session.leave()).toBe(true)
    for (let frame = 0; frame < 10; frame++) session.update(1 / 30, () => {})
    expect(session.skip()).toBe(true)
    let settled: Pose | null = null
    let pace = 0
    session.update(1 / 30, (at, speed) => {
      settled = at
      pace = speed
    })
    expect(session.active).toBe(false)
    const left = settled as Pose | null
    if (!left) throw new Error('The car never left')
    const road = rigged.group.worldToLocal(new THREE.Vector3(left.x, left.y, left.z))
    expect(road.x).toBeCloseTo(exitLane(1, 1), 2)
    expect(Math.cos(left.yaw - pose.yaw)).toBeGreaterThan(0.995)
    expect(pace).toBeGreaterThan(4)
    session.dispose()
  })
  it('puts everything back when the garage is torn down in the middle of a job', () => {
    const car = cars.coupe as BayCar
    for (const job of jobs) {
      const rigged = bench(1, car)
      const { session, garage, pose, log, rig, state } = rigged
      session.enter(garage, pose)
      session.skip()
      session.choose(job)
      for (let frame = 0; frame < 30 * 9; frame++) session.update(1 / 30, () => {})
      session.finish()
      expect(session.active).toBe(false)
      expect(log).toContain('cleared')
      expect(log).not.toContain(outcome[job.kind])
      expect(session.lift).toBe(0)
      expect(session.wheelPlaces.length).toBe(0)
      expect(state.hiss).toBe(0)
      for (const carriage of rig.carriages)
        expect(carriage.position.y).toBeCloseTo(liftGeometry.rest, 5)
      session.dispose()
    }
  })
})
