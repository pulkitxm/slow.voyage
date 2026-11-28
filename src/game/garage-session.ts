import * as THREE from 'three'
import { CrewMember, type CrewTool } from './garage-crew'
import {
  type BayCar,
  type BayPlan,
  bayCentre,
  bayPlan,
  bayRoom,
  type CrewSide,
  cameraRoom,
  crewRoom,
  crewRoute,
  crewSpace,
  type DriveLeg,
  type DriveSample,
  doorway,
  drivePace,
  drivePath,
  driveSpeed,
  exitLane,
  exitLayout,
  type Framing,
  freeSpot,
  type LiftPose,
  type LiftReach,
  leavePath,
  legClear,
  liftGeometry,
  liftPose,
  liftReach,
  liftRise,
  type Rect,
  type Shot,
  type ShotScene,
  type Spot,
  sampleLeg,
  shotFrame,
} from './garage-plan'
import { type BayRig, fadePost, GarageProps, nutLayout, rigPalette, setLift } from './garage-rig'
import {
  ease,
  easeBack,
  easeOut,
  type Stage,
  type Step,
  span,
  stageDone,
  stageProgress,
  Track,
} from './garage-script'
import { GarageSpray, sprayTexture } from './garage-spray'
import { type Garage, garageLayout } from './garages'
import type { CoverKind } from './grime'
import type { Exhaust, RimFinish, WheelStyle } from './styling'
import { clamp, damp } from './world'

export type GarageJob =
  | { kind: 'wash' }
  | { kind: 'paint'; color: string }
  | { kind: 'wheels'; style: WheelStyle; finish: RimFinish }
  | { kind: 'exhaust'; exhaust: Exhaust }

export type GaragePhase = 'idle' | 'entering' | 'ready' | 'working' | 'leaving'

export interface GarageStatus {
  phase: GaragePhase
  job: GarageJob['kind'] | null
  progress: number
  step: string
  done: string
}

export interface GarageSite {
  group: THREE.Group
  rig: BayRig
}

export interface GarageSiteSource {
  site(garage: Garage): GarageSite | null
}

export interface GarageHooks {
  cover(kind: CoverKind, point: THREE.Vector3, radius: number, top: boolean): void
  coverFill(kind: CoverKind, level: number): void
  paintTint(color: string): void
  slide(amount: number): void
  washed(): void
  painted(color: string): void
  sheen(level: number): void
  cleared(): void
  wheelSwap(index: number, style: WheelStyle, finish: RimFinish): void
  wheelsFitted(style: WheelStyle, finish: RimFinish): void
  wheelProp(index: number, style: WheelStyle | null, finish: RimFinish): THREE.Object3D
  exhaustFitted(exhaust: Exhaust): void
  hiss(level: number, band: number): void
  ratchet(): void
  blip(strength: number): void
  wheelCount(): number
  wheelHub(index: number, target: THREE.Vector3): THREE.Vector3
  wheelSize(index: number): { radius: number; width: number }
  tailpipes(targets: THREE.Vector3[]): number
  car(): BayCar
  ground(x: number, z: number): number
  slope(): number
  calm(): boolean
}

export const garageTiming = {
  swing: 1,
  raise: 1.7,
  loosen: 0.2,
  pick: 0.26,
  thread: 0.28,
  tighten: 0.15,
  torque: 0.12,
  coat: 2.8,
  foam: 1.6,
  scrub: 1.7,
  rinse: 1.6,
  wipe: 1.5,
  dry: 1.2,
  cure: 2.4,
  bolt: 0.75,
  blip: 1.25,
  done: 3.2,
} as const

export const jobSteps: Record<GarageJob['kind'], string> = {
  wash: 'Washing',
  paint: 'Painting',
  wheels: 'Fitting new wheels',
  exhaust: 'Fitting the exhaust',
}

export const jobDone: Record<GarageJob['kind'], string> = {
  wash: 'Washed and dried',
  paint: 'New colour on',
  wheels: 'New wheels fitted',
  exhaust: 'Exhaust fitted and tested',
}

export const carryLayout = {
  ahead: 0.44,
  height: 0.98,
  pull: 0.3,
  floor: garageLayout.slab,
  apron: 0.014,
} as const

export const standLayout = {
  height: 0.74,
  half: 0.17,
  out: 0.52,
  along: 0.42,
  beside: 1.02,
} as const

export const workLayout = {
  paint: 0.7,
  hand: 0.52,
  roof: 0.58,
  reel: 3.1,
  strokes: 5,
  inward: 0.4,
  lance: 0.3,
  shoulder: 0.7,
  stamp: { paint: 0.3, foam: 0.5, rinse: 0.5, dry: 0.42 },
} as const

export const bodySpring = { step: 1 / 120, most: 0.05 } as const

export interface Pose {
  x: number
  y: number
  z: number
  yaw: number
}

export interface WheelPlace {
  held: boolean
  position: THREE.Vector3
  yaw: number
  tilt: number
}

interface WheelProps {
  fresh: THREE.Object3D
  spent: THREE.Object3D
}

interface Station {
  stand: Spot
  from: number
  to: number
  shot: Shot
}

const { bay, front } = garageLayout
const starOrder = [0, 2, 4, 1, 3] as const

function carryYaw(facing: number, outward: number) {
  return Math.atan2(outward * Math.cos(facing), -outward * Math.sin(facing))
}

function turnToward(from: number, to: number, t: number) {
  return from + Math.atan2(Math.sin(to - from), Math.cos(to - from)) * t
}

function standMesh() {
  const group = new THREE.Group()
  const dark = new THREE.MeshStandardMaterial({ color: '#30353a', roughness: 0.6, metalness: 0.5 })
  const red = new THREE.MeshStandardMaterial({ color: '#b8352a', roughness: 0.5, metalness: 0.3 })
  const add = (geometry: THREE.BufferGeometry, material: THREE.Material, y: number) => {
    const mesh = new THREE.Mesh(geometry, material)
    mesh.position.y = y
    mesh.castShadow = true
    mesh.receiveShadow = true
    group.add(mesh)
    return mesh
  }
  add(new THREE.CylinderGeometry(0.16, 0.19, 0.03, 20), dark, 0.015)
  add(new THREE.CylinderGeometry(0.018, 0.018, standLayout.height - 0.05, 10), dark, 0.37)
  add(new THREE.BoxGeometry(0.36, 0.03, 0.26), red, standLayout.height - 0.015)
  for (const [x, z, wide, long] of [
    [0, 0.125, 0.36, 0.012],
    [0, -0.125, 0.36, 0.012],
    [0.175, 0, 0.012, 0.26],
    [-0.175, 0, 0.012, 0.26],
  ] as const) {
    const lip = add(new THREE.BoxGeometry(wide, 0.035, long), red, standLayout.height + 0.012)
    lip.position.x = x
    lip.position.z = z
  }
  group.visible = false
  return group
}

export class GarageSession {
  phase: GaragePhase = 'idle'
  garage: Garage | null = null
  job: GarageJob | null = null
  pose: Pose = { x: 0, y: 0, z: 0, yaw: 0 }
  pitch = 0
  slope = 0
  lean = 0
  lift = 0
  roll = 0
  steer = 0
  speed = 0
  under = false
  fov: number = cameraRoom.fov
  light = 0
  wheelPlaces: WheelPlace[] = []
  crew = [new CrewMember(0), new CrewMember(1)]
  props = new GarageProps()
  stands = [standMesh(), standMesh()]
  mist: GarageSpray
  water: GarageSpray
  splash: GarageSpray
  camera = new THREE.Vector3()
  look = new THREE.Vector3()
  site: THREE.Group | null = null
  shot: Shot = 'ready'
  plan: BayPlan
  private rig: BayRig | null = null
  private texture = sprayTexture()
  private side: 1 | -1 = 1
  private direction: 1 | -1 = 1
  private startSpot: Spot = { u: 0, v: 0 }
  private bayPose: Pose = { x: 0, y: 0, z: 0, yaw: 0 }
  private bayYaw = 0
  private car: BayCar = {
    halfWidth: 0.9,
    front: 2.2,
    rear: 2.2,
    height: 1.4,
    clearance: 0.16,
    wheelbase: 2.6,
    lifts: true,
  }
  private centre: number = bay.v
  private legs: DriveLeg[] = []
  private exit: DriveLeg[] = []
  private leg = 0
  private travelled = 0
  private total = 1
  private covered = 0
  private pause = 0
  private sample: DriveSample = { u: 0, v: 0, heading: 0, bend: 0 }
  private spot: Spot = { u: 0, v: 0 }
  private rise = 0
  private pitchPace = 0
  private leanPace = 0
  private stages: Stage[] = []
  private stage = 0
  private swing = 0
  private travel = 0
  private focus: Spot = { u: bay.u, v: bay.v }
  private focusHeight = 0.8
  private wheelProps: WheelProps[] = []
  private clock = 0
  private doneLabel = ''
  private doneUntil = -1
  private wetFloor = 0
  private drying = false
  private slid = 0
  private fromEye = new THREE.Vector3()
  private fromLook = new THREE.Vector3()
  private viaEyes = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()]
  private vias = 0
  private blend = 1
  private blendTime: number = cameraRoom.ease
  private shown: Shot | null = null
  private cameraGoal = new THREE.Vector3()
  private lookGoal = new THREE.Vector3()
  private tip = new THREE.Vector3()
  private aim = new THREE.Vector3()
  private point = new THREE.Vector3()
  private other = new THREE.Vector3()
  private third = new THREE.Vector3()
  private pipes: THREE.Vector3[] = []
  private route: number[] = []
  private raised: LiftPose = { arm: 0, car: 0, total: 0 }
  private reach: LiftReach
  private height: number = liftGeometry.rise
  private framing: Framing = {
    eye: { u: 0, v: 0, y: 0 },
    look: { u: 0, v: 0, y: 0 },
    fov: cameraRoom.fov,
  }
  private scene3: ShotScene
  private turn = new THREE.Quaternion()
  private tint = new THREE.Color()
  private white = new THREE.Color('#ffffff')
  private ghost = 1
  constructor(
    private scene: THREE.Scene,
    private sites: GarageSiteSource,
    private hooks: GarageHooks,
  ) {
    this.plan = bayPlan(this.car)
    this.reach = liftReach(this.car)
    this.scene3 = {
      car: this.car,
      focus: this.focus,
      height: 0.8,
      lift: 0,
      drift: 0,
      direction: 1,
      pose: { u: bay.u, v: bay.v, heading: Math.PI / 2 },
    }
    this.mist = new GarageSpray(1400, this.texture, 4411)
    this.water = new GarageSpray(900, this.texture, 977)
    this.splash = new GarageSpray(500, this.texture, 131)
    scene.add(this.mist.points, this.water.points, this.splash.points)
  }
  get active() {
    return this.phase !== 'idle'
  }
  get inside() {
    return this.phase === 'ready' || this.phase === 'working'
  }
  get busy() {
    return this.phase === 'entering' || this.phase === 'working' || this.phase === 'leaving'
  }
  status(): GarageStatus {
    const moving = this.phase === 'entering' || this.phase === 'leaving'
    return {
      phase: this.phase,
      job: this.job?.kind ?? null,
      progress:
        this.phase === 'working'
          ? stageProgress(this.stages, this.stage)
          : moving
            ? clamp(this.covered / this.total, 0, 1)
            : 0,
      step: this.job ? (this.stages[this.stage]?.label ?? jobSteps[this.job.kind]) : '',
      done: this.phase === 'ready' && this.clock < this.doneUntil ? this.doneLabel : '',
    }
  }
  private place(u: number, v: number, y: number, target: THREE.Vector3) {
    return target.set(this.side * v, y, -u)
  }
  private toWorld(u: number, v: number, y: number, target: THREE.Vector3) {
    this.place(u, v, y, target)
    if (this.site) this.site.localToWorld(target)
    return target
  }
  private spotOf(local: THREE.Vector3, target: Spot) {
    target.u = -local.z
    target.v = this.side * local.x
    return target
  }
  private facingTo(du: number, dv: number) {
    return Math.atan2(this.side * dv, -du)
  }
  private yawOf(heading: number) {
    this.point.set(this.side * Math.sin(heading), 0, -Math.cos(heading))
    if (this.site) this.point.transformDirection(this.site.matrixWorld)
    return Math.atan2(-this.point.x, -this.point.z)
  }
  enter(garage: Garage, from: Pose, speed = 0, eye?: THREE.Vector3, look?: THREE.Vector3) {
    const site = this.sites.site(garage)
    if (!site) return false
    this.garage = garage
    this.site = site.group
    this.rig = site.rig
    this.side = garage.side
    site.group.updateMatrixWorld(true)
    this.car = this.hooks.car()
    this.plan = bayPlan(this.car)
    this.reach = liftReach(this.car)
    this.centre = bayCentre(this.car)
    const local = site.group.worldToLocal(this.point.set(from.x, from.y, from.z))
    this.spotOf(local, this.startSpot)
    const turned = this.other
      .set(-Math.sin(from.yaw), 0, -Math.cos(from.yaw))
      .applyQuaternion(this.turn.copy(site.group.quaternion).invert())
    const heading = Math.atan2(this.side * turned.x, -turned.z)
    this.direction = Math.cos(heading) >= 0 ? 1 : -1
    const begin = { u: this.startSpot.u, v: this.startSpot.v, heading }
    this.legs = drivePath(begin, Math.abs(speed), this.centre)
    this.exit = leavePath(this.car, this.direction, exitLane(this.side, this.direction))
    this.beginDrive(this.legs, Math.abs(speed))
    this.bayYaw = this.yawOf(Math.PI / 2)
    const floor = this.toWorld(bay.u, this.centre, carryLayout.floor, this.point)
    this.bayPose = { x: floor.x, y: floor.y, z: floor.z, yaw: this.bayYaw }
    this.pose = { ...from }
    this.rise = from.y - this.hooks.ground(from.x, from.z)
    this.pitch = this.lean = this.pitchPace = this.leanPace = 0
    this.slope = this.hooks.slope()
    this.lift = this.swing = this.travel = 0
    this.steer = 0
    this.pause = 0
    this.phase = 'entering'
    this.shot = 'arrive'
    this.shown = null
    this.doneUntil = -1
    this.light = 0
    this.sample.u = begin.u
    this.sample.v = begin.v
    this.sample.heading = heading
    if (eye && look) {
      this.camera.copy(eye)
      this.look.copy(look)
      this.shown = 'ready'
    }
    site.rig.wanted = 1
    site.group.add(this.props.group, ...this.stands)
    this.props.clear()
    this.props.wet(0)
    this.wetFloor = 0
    this.wheelPlaces = []
    for (let index = 0; index < this.hooks.wheelCount(); index++)
      this.wheelPlaces.push({ held: false, position: new THREE.Vector3(), yaw: 0, tilt: 0 })
    for (const member of this.crew) {
      site.group.add(member.root)
      member.root.visible = true
    }
    this.homeCrew(true)
    return true
  }
  private beginDrive(legs: DriveLeg[], speed: number) {
    this.leg = 0
    this.travelled = 0
    this.covered = 0
    this.total = 0
    for (const leg of legs) this.total += leg.length
    this.total = Math.max(0.01, this.total)
    this.speed = legs[0]?.reverse ? 0 : speed
  }
  private memberSide(index: number): CrewSide {
    return index === 0 ? 1 : -1
  }
  private homeSpot(index: number) {
    const side = this.memberSide(index)
    return freeSpot(
      this.plan.home(side),
      this.plan.solids,
      crewRoom(side, crewSpace.body),
      crewSpace.body,
    )
  }
  private homeCrew(instantly: boolean) {
    for (const [index, member] of this.crew.entries()) {
      const home = this.homeSpot(index)
      const facing = this.facingTo(bay.u - home.u, this.centre - home.v)
      member.rest()
      member.pace = 0
      if (instantly) {
        member.hold('none')
        member.settle()
        member.place(this.side * home.v, -home.u, facing)
      } else {
        this.send(index, home, facing)
        member.putAway()
      }
    }
  }
  private lensRects: Rect[] = [
    { u0: 0, u1: 0, v0: 0, v1: 0 },
    { u0: 0, u1: 0, v0: 0, v1: 0 },
  ]
  private lens(index: number, world: THREE.Vector3) {
    const rect = this.lensRects[index] as Rect
    const local = this.site ? this.site.worldToLocal(this.point.copy(world)) : world
    const u = -local.z
    const v = this.side * local.x
    rect.u0 = u - cameraRoom.lens
    rect.u1 = u + cameraRoom.lens
    rect.v0 = v - cameraRoom.lens
    rect.v1 = v + cameraRoom.lens
    return rect
  }
  private solids() {
    const { plan } = this
    const list = this.under ? plan.solids.filter((solid) => solid !== plan.car) : [...plan.solids]
    list.push(...plan.props)
    if (!plan.props.length && this.wheelProps.length) list.push(...this.spentRects)
    if (this.shown !== null) list.push(this.lens(0, this.camera), this.lens(1, this.cameraGoal))
    return list
  }
  private send(index: number, to: Spot, facing: number | null) {
    const member = this.crew[index]
    if (!member) return
    const side = this.memberSide(index)
    const solids = this.solids()
    const from = this.spotOf(member.root.position, this.spot)
    let points: Spot[] | null = null
    for (const margin of member.laden ? [crewSpace.laden, crewSpace.body] : [crewSpace.body]) {
      const room = crewRoom(side, crewSpace.body)
      const start = freeSpot(from, solids, room, margin)
      const goal = freeSpot(to, solids, room, margin)
      const route = crewRoute(start, goal, solids, room, margin)
      if (!route) continue
      points = Math.hypot(start.u - from.u, start.v - from.v) > 0.02 ? [start, ...route] : route
      break
    }
    if (!points) return
    this.route.length = 0
    for (const point of points) this.route.push(this.side * point.v, -point.u)
    member.walk(this.route, facing)
  }
  private surface(u: number, v: number) {
    const world = this.toWorld(u, v, 0, this.other)
    const ground = this.hooks.ground(world.x, world.z) + carryLayout.apron
    return ground + (this.bayPose.y - ground) * ease(span(v, front - 0.5, front + 0.1))
  }
  private settleOn(sample: DriveSample, dt: number) {
    const reach = this.car.wheelbase / 2
    const ahead = Math.cos(sample.heading) * reach
    const across = Math.sin(sample.heading) * reach
    const nose = this.surface(sample.u + ahead, sample.v + across)
    const tail = this.surface(sample.u - ahead, sample.v - across)
    const world = this.toWorld(sample.u, sample.v, 0, this.point)
    const height = (nose + tail) / 2 + this.rise
    const slope = Math.atan2(nose - tail, this.car.wheelbase)
    this.pose.x = world.x
    this.pose.z = world.z
    if (dt > 0) {
      this.rise = damp(this.rise, 0, 2.5, dt)
      this.pose.y = damp(this.pose.y, height, 16, dt)
      this.slope = damp(this.slope, slope, 12, dt)
    } else {
      this.pose.y = height
      this.slope = slope
    }
    this.pose.yaw = this.yawOf(sample.heading)
  }
  private drive(legs: DriveLeg[], dt: number) {
    const leg = legs[this.leg]
    if (!leg) return true
    const sample = sampleLeg(leg, this.travelled, this.sample)
    const direction = leg.reverse ? -1 : 1
    if (this.pause > 0) {
      this.pause -= dt
      const wanted = -this.side * direction * Math.atan(this.car.wheelbase * sample.bend)
      if (dt > 0) this.steer = damp(this.steer, wanted, 5, dt)
      this.rock(0, dt)
      this.sway(0, dt)
      return false
    }
    const before = this.speed
    let speed = driveSpeed(leg, this.travelled, this.speed, sample, dt)
    const door = this.rig?.open ?? 1
    if (!leg.reverse && !leg.rolling && door < 0.86 && sample.v > front - 7.5)
      speed = Math.min(speed, Math.max(0, (front - 4.4 - sample.v) * 1.4))
    this.speed = speed
    const step = speed * dt
    this.travelled += step
    this.covered += step
    this.roll += step * direction
    sampleLeg(leg, this.travelled, sample)
    this.settleOn(sample, dt)
    const wanted = -this.side * direction * Math.atan(this.car.wheelbase * sample.bend)
    this.steer = dt > 0 ? damp(this.steer, wanted, 7, dt) : wanted
    if (dt > 0) {
      const push = ((speed - before) / dt) * direction
      this.rock(clamp(push * 0.0075, -0.028, 0.022), dt)
      const side = this.side * direction * sample.bend * speed * speed * 0.0085
      this.sway(clamp(side, -0.03, 0.03), dt)
    }
    if (this.travelled < leg.length - 0.004) return false
    this.leg++
    this.travelled = 0
    if (leg.rolling) return this.leg >= legs.length
    this.speed = 0
    if (this.leg < legs.length) this.pause = exitLayout.pause
    return this.leg >= legs.length
  }
  private rock(target: number, dt: number) {
    if (this.hooks.calm()) {
      this.pitch = 0
      this.pitchPace = 0
      return
    }
    for (let left = Math.min(dt, 0.25); left > 0; left -= bodySpring.step) {
      const step = Math.min(left, bodySpring.step)
      this.pitchPace += (-70 * (this.pitch - target) - 6.2 * this.pitchPace) * step
      this.pitch = clamp(this.pitch + this.pitchPace * step, -bodySpring.most, bodySpring.most)
    }
  }
  private sway(target: number, dt: number) {
    if (this.hooks.calm()) {
      this.lean = 0
      this.leanPace = 0
      return
    }
    for (let left = Math.min(dt, 0.25); left > 0; left -= bodySpring.step) {
      const step = Math.min(left, bodySpring.step)
      this.leanPace += (-60 * (this.lean - target) - 7 * this.leanPace) * step
      this.lean = clamp(this.lean + this.leanPace * step, -bodySpring.most, bodySpring.most)
    }
  }
  choose(job: GarageJob) {
    if (this.phase !== 'ready') return false
    this.job = job
    this.phase = 'working'
    this.stage = 0
    this.doneUntil = -1
    this.drying = false
    this.stages =
      job.kind === 'wash'
        ? this.washStages()
        : job.kind === 'paint'
          ? this.paintStages(job.color)
          : job.kind === 'wheels'
            ? this.wheelStages(job.style, job.finish)
            : this.exhaustStages(job.exhaust)
    return true
  }
  leave() {
    if (this.phase !== 'ready') return false
    this.phase = 'leaving'
    this.beginDrive(this.exit, 0)
    this.pause = 0.9
    this.shot = 'leave'
    this.doneUntil = -1
    this.homeCrew(false)
    return true
  }
  skip() {
    if (this.phase === 'entering') {
      this.arrive()
      return true
    }
    if (this.phase === 'leaving') {
      const last = this.exit[this.exit.length - 1]
      if (last) {
        this.leg = this.exit.length
        sampleLeg(last, last.length, this.sample)
        this.settleOn(this.sample, 0)
        this.speed = drivePace.away
        this.pitch = this.lean = 0
      }
      return true
    }
    if (this.phase !== 'working' || !this.job) return false
    this.complete(this.job)
    this.homeCrew(true)
    return true
  }
  private arrive() {
    this.phase = 'ready'
    this.pose = { ...this.bayPose }
    this.slope = 0
    this.rise = 0
    this.speed = 0
    this.steer = 0
    this.leg = this.legs.length
    this.covered = this.total
    this.shot = 'ready'
    this.sample.u = bay.u
    this.sample.v = this.centre
    this.sample.heading = Math.PI / 2
    if (this.rig) this.rig.wanted = 1
  }
  private complete(job: GarageJob) {
    const { hooks } = this
    if (job.kind === 'wash') hooks.washed()
    if (job.kind === 'paint') hooks.painted(job.color)
    if (job.kind === 'wheels') {
      for (let index = 0; index < hooks.wheelCount(); index++)
        hooks.wheelSwap(index, job.style, job.finish)
      hooks.wheelsFitted(job.style, job.finish)
    }
    if (job.kind === 'exhaust') hooks.exhaustFitted(job.exhaust)
    this.phase = 'ready'
    this.job = null
    this.doneLabel = jobDone[job.kind]
    this.doneUntil = this.clock + garageTiming.done
    this.restore()
    this.homeCrew(false)
  }
  private restore() {
    this.stages = []
    this.stage = 0
    this.lift = this.swing = this.travel = 0
    this.under = false
    this.drying = false
    this.plan.props.length = 0
    this.shot = 'ready'
    for (const place of this.wheelPlaces) {
      place.held = false
      place.tilt = 0
    }
    for (const props of this.wheelProps) {
      props.fresh.removeFromParent()
      if (!props.spent.visible) props.spent.removeFromParent()
    }
    this.props.clear()
    for (const stand of this.stands) stand.visible = false
    this.mist.clear()
    this.water.clear()
    this.splash.clear()
    this.hooks.hiss(0, 1000)
    if (this.rig) setLift(this.rig, liftPose(0, this.car).arm, 0, this.reach)
    for (const member of this.crew) {
      if (member.tool === 'wrench' || !this.active) member.hold('none')
      member.rest()
      member.pace = 0
    }
  }
  private clearWheelProps() {
    for (const props of this.wheelProps) {
      props.fresh.removeFromParent()
      props.spent.removeFromParent()
    }
    this.wheelProps = []
    this.spentRects = []
  }
  update(dt: number, settled: (pose: Pose, speed: number) => void) {
    if (this.phase === 'idle') return
    this.clock += dt
    const site = this.site
    if (this.phase === 'entering') {
      if (this.leg >= this.legs.length || this.drive(this.legs, dt)) this.arrive()
    } else if (this.phase === 'leaving') {
      if (this.leg >= this.exit.length || this.drive(this.exit, dt)) {
        const pose = { ...this.pose }
        const speed = this.speed
        this.finish()
        settled(pose, speed)
        return
      }
    } else {
      this.rock(0, dt)
      this.sway(0, dt)
      if (this.phase === 'working' && this.job) this.work(this.job, dt)
    }
    const raised = liftPose(this.travel, this.car, this.height, this.raised)
    if (this.rig) setLift(this.rig, raised.arm, this.swing, this.reach)
    this.lift = raised.car
    if (this.phase !== 'working' && site) {
      const car = site.worldToLocal(this.point.set(this.pose.x, this.pose.y + 0.9, this.pose.z))
      for (const member of this.crew) member.look(car)
    }
    if (this.phase === 'entering' && site) {
      const near = this.sample.v > front - 9 && this.sample.v < front + 1.5
      const guide = this.crew[0] as CrewMember
      if (near) {
        const wave = Math.sin(this.clock * 7) * 0.16
        guide.grip(
          null,
          this.other.set(
            guide.root.position.x + Math.sin(guide.facing) * (0.28 + wave),
            carryLayout.floor + 1.5 + wave * 0.5,
            guide.root.position.z + Math.cos(guide.facing) * (0.28 + wave),
          ),
        )
      } else guide.grip(null, null)
    }
    for (const member of this.crew) member.update(dt)
    this.props.update(dt)
    if (site) {
      const under = site.worldToLocal(this.point.set(this.pose.x, this.pose.y, this.pose.z))
      this.props.shade(
        0,
        under.x,
        under.y,
        under.z,
        this.pose.yaw - site.rotation.y,
        this.car.halfWidth * 2 + 0.5,
        this.car.front + this.car.rear + 0.5,
        1 / (1 + this.lift * 1.6),
      )
      for (const [index, member] of this.crew.entries())
        this.props.shade(
          index + 1,
          member.root.position.x,
          carryLayout.floor,
          member.root.position.z,
          0,
          0.75,
          0.75,
          0.8,
        )
    }
    this.runHoses()
    const floor = this.bayPose.y + 0.015
    this.mist.update(dt, floor)
    this.water.update(dt, floor)
    this.splash.update(dt, floor)
    if (!this.drying) this.wetFloor = Math.max(0, this.wetFloor - dt / 26)
    this.props.wet(this.wetFloor, this.side * this.centre, -bay.u, 7.4, 4.6)
    if (this.rig) {
      const shot = this.shot
      const seen = shot === 'arrive' || shot === 'ready' || shot === 'leave' || shot === 'tips'
      this.ghost = dt > 0 ? damp(this.ghost, seen ? 1 : rigPalette.ghost, 3, dt) : this.ghost
      fadePost(this.rig, 1, this.ghost)
    }
    const within =
      this.side * (site?.worldToLocal(this.point.set(this.pose.x, 0, this.pose.z)).x ?? 0)
    const lit = this.phase === 'ready' || this.phase === 'working' || within > front - 1.5
    this.light = dt > 0 ? damp(this.light, lit ? 1 : 0, 1.6, dt) : this.light
    this.frameCamera(dt)
  }
  private runHoses() {
    const site = this.site
    for (const [index, member] of this.crew.entries()) {
      const hose = this.props.hoses[index]
      const reel = this.props.reels[index]
      if (!hose || !reel || !site) continue
      const side = this.memberSide(index)
      this.place(
        bay.u + side * (bayRoom.post + bayRoom.postSize / 2 + 0.05),
        bay.v,
        workLayout.reel,
        this.aim,
      )
      reel.position.copy(this.aim)
      const inlet = member.inlet(this.tip)
      if (!inlet) {
        hose.hide()
        reel.visible = false
        continue
      }
      reel.visible = true
      site.worldToLocal(inlet)
      const facing = member.facing
      const post = bay.u + side * (bayRoom.post + bayRoom.postSize / 2 + 0.3)
      this.place(post, bay.v, carryLayout.floor + 0.05, this.other)
      this.third.set(
        member.root.position.x - Math.cos(facing) * 0.42 - Math.sin(facing) * 0.3,
        carryLayout.floor + 0.05,
        member.root.position.z + Math.sin(facing) * 0.42 - Math.cos(facing) * 0.3,
      )
      hose.run(this.aim, this.other, this.third, inlet)
    }
  }
  private work(job: GarageJob, dt: number) {
    const stage = this.stages[this.stage]
    if (!stage) {
      this.complete(job)
      return
    }
    for (const track of stage.tracks) track.update(dt)
    if (!stageDone(stage)) return
    this.stage++
    if (this.stage >= this.stages.length) this.complete(job)
  }
  private walkStep(index: number, to: () => Spot, facing: () => number | null): Step {
    const member = this.crew[index] as CrewMember
    return {
      time: 0,
      begin: () => this.send(index, to(), facing()),
      until: () => !member.walking,
    }
  }
  private faceCar(index: number) {
    const side = this.memberSide(index)
    return this.facingTo(-side, 0)
  }
  private liftSteps(up: boolean, wanted: number = liftGeometry.rise): Step[] {
    const rise = liftRise(this.car, wanted)
    const swing: Step = {
      time: garageTiming.swing,
      begin: () => {
        if (up) this.height = rise
      },
      run: (t) => {
        this.swing = up ? ease(t) : 1 - ease(t)
      },
    }
    const move: Step = {
      time: garageTiming.raise * (0.7 + 0.55 * rise),
      begin: () => this.hooks.hiss(0.22, 420),
      run: (t) => {
        this.travel = up ? ease(t) : 1 - ease(t)
      },
      end: () => this.hooks.hiss(0, 1000),
    }
    return up ? [swing, move] : [move, swing]
  }
  private view(shot: Shot, focus?: Spot, height?: number): Step {
    return { time: 0, begin: () => this.frame(shot, focus, height) }
  }
  private frame(shot: Shot, focus?: Spot, height?: number) {
    this.shot = shot
    if (focus) this.aimAt(focus)
    if (height !== undefined) this.focusHeight = height
    this.goal()
  }
  private aimAt(focus: Spot) {
    this.focus.u = focus.u
    this.focus.v = focus.v
  }
  private hub(index: number, target: THREE.Vector3) {
    this.hooks.wheelHub(index, target)
    if (this.site) this.site.worldToLocal(target)
    return target
  }
  private carryPoint(
    member: CrewMember,
    target: THREE.Vector3,
    height: number = carryLayout.height,
  ) {
    const facing = member.facing
    const bob = Math.sin(this.clock * 7.5) * 0.012 * Math.min(1, member.speed)
    return target.set(
      member.root.position.x + Math.sin(facing) * carryLayout.ahead,
      carryLayout.floor + height + bob,
      member.root.position.z + Math.cos(facing) * carryLayout.ahead,
    )
  }
  private hands(member: CrewMember, centre: THREE.Vector3, radius: number) {
    const facing = member.facing
    const sx = Math.cos(facing)
    const sz = -Math.sin(facing)
    const wide = radius * 0.94
    this.other.set(centre.x + sx * wide, centre.y, centre.z + sz * wide)
    this.third.set(centre.x - sx * wide, centre.y, centre.z - sz * wide)
    member.grip(this.other, this.third)
  }
  private standRect(spot: Spot): Rect {
    const half = standLayout.half
    return { u0: spot.u - half, u1: spot.u + half, v0: spot.v - half, v1: spot.v + half }
  }
  private wheelSteps(
    index: number,
    wheel: number,
    style: WheelStyle,
    finish: RimFinish,
    first: boolean,
  ): Step[] {
    const member = this.crew[index] as CrewMember
    const stand = this.stands[index] as THREE.Group
    const side = this.memberSide(index)
    const plan = this.plan
    const size = this.hooks.wheelSize(wheel)
    const place = this.wheelPlaces[wheel] as WheelPlace
    const hub = new THREE.Vector3()
    const out = new THREE.Vector3(0, 0, -side)
    const from = new THREE.Vector3()
    const to = new THREE.Vector3()
    const nut = new THREE.Vector3()
    const hand = new THREE.Vector3()
    const rest = this.hub(wheel, new THREE.Vector3())
    const measured = { u: -rest.z, v: this.side * rest.x }
    const end = measured.v >= this.centre ? 1 : -1
    const face = { u: measured.u + side * (size.width / 2), v: measured.v }
    const kneel = freeSpot(
      { u: face.u + side * standLayout.out, v: face.v + end * standLayout.along },
      plan.solids,
      crewRoom(side, crewSpace.body),
      crewSpace.laden,
    )
    const trolley = { u: kneel.u + side * 0.08, v: face.v + end * standLayout.beside }
    const faceWheel = this.facingTo(face.u - kneel.u, face.v - kneel.v)
    const onHub = this.bayYaw - (this.site?.rotation.y ?? 0)
    const axleOut = Math.sign(Math.cos(onHub) * out.x - Math.sin(onHub) * out.z) || 1
    const nutYaw = Math.atan2(-out.z, out.x)
    const stage = plan.stage(side, measured.v)
    const freshSpot = plan.fresh(side, measured.v)
    const spentSpot = plan.spent(side, measured.v)
    const faceSpent = this.facingTo(spentSpot.u - stage.u, spentSpot.v - stage.v)
    const faceFresh = this.facingTo(freshSpot.u - stage.u, freshSpot.v - stage.v)
    const freshAt = this.place(
      freshSpot.u,
      freshSpot.v,
      carryLayout.floor + size.radius,
      new THREE.Vector3(),
    )
    const freshYaw = carryYaw(faceFresh, axleOut)
    const trolleyAt = this.place(trolley.u, trolley.v, carryLayout.floor, new THREE.Vector3())
    const rect = this.standRect(trolley)
    const hubHeight = () => hub.y
    let fromYaw = 0
    const nutAt = (order: number, depth: number, target: THREE.Vector3) => {
      const angle = (order / nutLayout.perWheel) * Math.PI * 2 + 0.3
      const across = Math.sin(angle) * nutLayout.ring
      return target
        .copy(hub)
        .addScaledVector(out, size.width * 0.3 + depth)
        .setY(hub.y + Math.cos(angle) * nutLayout.ring)
        .add(this.aim.set(out.z * across, 0, -out.x * across))
    }
    const inTray = (order: number, target: THREE.Vector3) =>
      target
        .copy(trolleyAt)
        .setY(carryLayout.floor + standLayout.height + 0.018)
        .add(this.aim.set(((order % 3) - 1) * 0.085, 0, ((order % 2) - 0.5) * 0.09))
    const hang = () => member.stow(stand, 0.2, standLayout.height - 0.12, 0, 0)
    const closeUp = () => {
      if (index === 0) this.frame('hub', face, hubHeight())
    }
    const steps: Step[] = []
    if (first)
      steps.push({
        time: 0.4,
        begin: () => {
          stand.visible = true
          member.hold('wrench')
          hang()
        },
        run: () => {
          this.carryPoint(member, stand.position, 0.3)
          stand.position.y = carryLayout.floor + 0.22
          this.hands(member, this.point.copy(stand.position).setY(stand.position.y + 0.5), 0.14)
        },
      })
    else
      steps.push(
        this.walkStep(
          index,
          () => ({ u: stand.position.z * -1 + side * 0.5, v: this.side * stand.position.x }),
          () => this.facingTo(-side, 0),
        ),
        {
          time: 0.45,
          begin: () => {
            hang()
            const at = plan.props.indexOf(this.standRects[index] as Rect)
            if (at >= 0) plan.props.splice(at, 1)
          },
          run: (t) => {
            this.hands(member, this.point.copy(stand.position).setY(carryLayout.floor + 0.72), 0.14)
            stand.position.y = carryLayout.floor + 0.22 * ease(t)
          },
        },
      )
    steps.push(
      {
        time: 0,
        begin: () =>
          this.send(index, { u: trolley.u + side * 0.5, v: trolley.v }, this.facingTo(-side, 0)),
        run: () => {
          this.carryPoint(member, stand.position, 0.3)
          stand.position.y = carryLayout.floor + 0.22
          stand.rotation.y = member.facing
          this.hands(member, this.point.copy(stand.position).setY(stand.position.y + 0.5), 0.14)
          if (index === 0) this.frame('carry', this.spotOf(member.root.position, this.spot), 1)
        },
        until: () => !member.walking,
      },
      {
        time: 0.45,
        begin: () => from.copy(stand.position),
        run: (t) => {
          stand.position.lerpVectors(from, trolleyAt, ease(t))
          this.hands(member, this.point.copy(stand.position).setY(stand.position.y + 0.5), 0.14)
        },
        end: () => {
          stand.position.copy(trolleyAt)
          member.grip(null, null)
          this.standRects[index] = rect
          plan.props.push(rect)
        },
      },
      this.walkStep(
        index,
        () => kneel,
        () => faceWheel,
      ),
      {
        time: 0.5,
        begin: () => {
          this.hub(wheel, hub)
          closeUp()
          member.hold('wrench')
          member.brace = true
          for (let order = 0; order < nutLayout.perWheel; order++)
            this.props.nut(this.props.slot(wheel, order), nutAt(order, 0, nut), nutYaw)
          member.look(hub)
        },
        run: (t) => {
          member.crouch = 0.62 * ease(t)
          member.lean = 0.1 * ease(t)
          member.work(nutAt(0, 0.03, nut))
        },
      },
    )
    for (let order = 0; order < nutLayout.perWheel; order++)
      steps.push(
        {
          time: garageTiming.loosen,
          begin: () => {
            if (order % 2 === 0) this.hooks.ratchet()
            member.spin = 46
            member.effort = 0.7
            member.brace = true
            member.grip(null, null)
          },
          run: (t) => {
            const backed = 0.045 * ease(t)
            member.work(nutAt(order, 0.03 + backed, nut))
            this.props.nut(this.props.slot(wheel, order), nutAt(order, backed, nut), nutYaw, t * 16)
          },
          end: () => {
            member.spin = 0
            member.effort = 0
          },
        },
        {
          time: garageTiming.pick,
          begin: () => {
            member.brace = false
            from.copy(nutAt(order, 0.045, nut))
            inTray(order, to)
          },
          run: (t) => {
            const reach = ease(span(t, 0, 0.3))
            const carry = ease(span(t, 0.3, 1))
            member.work(nutAt(order, 0.075 + 0.05 * carry, nut))
            hand.lerpVectors(from, to, carry)
            hand.y += Math.sin(carry * Math.PI) * 0.1
            member.grip(reach < 1 ? this.point.copy(from) : hand, null)
            if (reach >= 1)
              this.props.nut(this.props.slot(wheel, order), hand, nutYaw + carry * 1.4, carry * 2)
          },
          end: () => this.props.nut(this.props.slot(wheel, order), inTray(order, to), 0, 0),
        },
      )
    steps.push(
      {
        time: 0.45,
        begin: () => {
          member.work(null)
          member.grip(null, null)
          member.brace = false
          hang()
        },
        run: (t) => {
          if (t > 0.5) this.hands(member, hub, size.radius)
        },
      },
      {
        time: 0.65,
        begin: () => {
          place.held = true
          place.yaw = onHub
          place.tilt = 0
          this.props.hub(wheel, to.copy(hub).addScaledVector(out, -size.width * 0.12), nutYaw)
          if (index === 0) this.frame('carry', this.spotOf(member.root.position, this.spot), 0.9)
        },
        run: (t) => {
          place.position.copy(hub).addScaledVector(out, carryLayout.pull * easeBack(t))
          place.position.y -= Math.sin(t * Math.PI) * 0.012 + 0.03 * ease(t)
          this.hands(member, place.position, size.radius)
          member.crouch = 0.62 * (1 - ease(t))
          member.lean = 0.1
        },
      },
      {
        time: 0.55,
        begin: () => from.copy(place.position),
        run: (t) => {
          place.position.lerpVectors(from, this.carryPoint(member, to), ease(t))
          place.yaw = turnToward(onHub, carryYaw(member.facing, axleOut), ease(t))
          this.hands(member, place.position, size.radius)
          member.lean = 0.1 * (1 - t)
          member.crouch = 0
        },
      },
      {
        time: 0,
        begin: () => {
          member.look(null)
          this.send(index, stage, faceSpent)
        },
        run: () => {
          this.carryPoint(member, place.position)
          place.yaw = carryYaw(member.facing, axleOut)
          this.hands(member, place.position, size.radius)
          if (index === 0) this.aimAt(this.spotOf(member.root.position, this.spot))
        },
        until: () => !member.walking,
      },
      {
        time: 1,
        begin: () => {
          from.copy(place.position)
          fromYaw = place.yaw
          this.place(spentSpot.u, spentSpot.v, carryLayout.floor + size.width * 0.5, to)
        },
        run: (t) => {
          const lower = ease(span(t, 0.1, 0.8))
          place.position.lerpVectors(from, to, lower)
          place.position.y += Math.sin(lower * Math.PI) * 0.06
          place.tilt = axleOut * (Math.PI / 2) * ease(span(t, 0, 0.6))
          place.yaw = fromYaw
          member.crouch = 0.92 * Math.sin(ease(span(t, 0, 0.8)) * Math.PI * 0.5)
          member.lean = 0.35 * lower
          this.hands(member, place.position, size.radius)
        },
        end: () => {
          const props = this.wheelProps[wheel]
          if (props) {
            props.spent.position.copy(to)
            props.spent.rotation.set(0, fromYaw, axleOut * (Math.PI / 2), 'YXZ')
            props.spent.visible = true
            props.fresh.visible = false
          }
          this.hooks.wheelSwap(wheel, style, finish)
          place.position.copy(freshAt)
          place.yaw = freshYaw
          place.tilt = 0
          member.grip(null, null)
        },
      },
      {
        time: 0.45,
        run: (t) => {
          member.crouch = 0.9 * (1 - ease(t))
          member.lean = 0.35 * (1 - ease(t))
        },
        end: () => {
          member.crouch = 0
          member.lean = 0
        },
      },
      {
        time: 0,
        begin: () => member.face(faceFresh),
        until: () => !member.walking,
      },
      {
        time: 0.5,
        run: (t) => {
          member.crouch = 0.45 * ease(t)
          member.lean = 0.3 * ease(t)
          this.hands(member, freshAt, size.radius)
        },
      },
      {
        time: 0.6,
        run: (t) => {
          place.position.lerpVectors(freshAt, this.carryPoint(member, to), ease(t))
          place.position.y += Math.sin(t * Math.PI) * 0.04
          member.crouch = 0.45 * (1 - ease(t))
          member.lean = 0.3 * (1 - ease(t))
          this.hands(member, place.position, size.radius)
        },
        end: () => {
          member.crouch = 0
          member.lean = 0
        },
      },
      {
        time: 0,
        begin: () => this.send(index, kneel, faceWheel),
        run: () => {
          this.carryPoint(member, place.position)
          place.yaw = carryYaw(member.facing, axleOut)
          this.hands(member, place.position, size.radius)
          if (index === 0) this.aimAt(this.spotOf(member.root.position, this.spot))
        },
        until: () => !member.walking,
      },
      {
        time: 0.7,
        begin: () => {
          this.hub(wheel, hub)
          from.copy(place.position)
          fromYaw = place.yaw
          member.look(hub)
          closeUp()
        },
        run: (t) => {
          to.copy(hub).addScaledVector(out, carryLayout.pull)
          place.position.lerpVectors(from, to, ease(t))
          place.yaw = turnToward(fromYaw, onHub, ease(t))
          this.hands(member, place.position, size.radius)
        },
      },
      {
        time: 0.5,
        run: (t) => {
          place.position.copy(hub).addScaledVector(out, carryLayout.pull * (1 - easeOut(t)))
          place.yaw = onHub
          this.hands(member, place.position, size.radius)
          member.crouch = 0.62 * ease(t)
        },
        end: () => {
          place.held = false
          this.props.hub(wheel, null)
          member.grip(null, null)
        },
      },
    )
    for (let order = 0; order < nutLayout.perWheel; order++)
      steps.push({
        time: garageTiming.thread,
        begin: () => {
          inTray(order, from)
          nutAt(order, 0.03, to)
        },
        run: (t) => {
          const reach = ease(span(t, 0, 0.32))
          const carry = ease(span(t, 0.32, 0.82))
          const twist = span(t, 0.82, 1)
          hand.lerpVectors(from, to, carry)
          hand.y += Math.sin(carry * Math.PI) * 0.08
          member.grip(reach < 1 ? this.point.copy(from) : hand, null)
          if (reach >= 1)
            this.props.nut(
              this.props.slot(wheel, order),
              twist > 0 ? nutAt(order, 0.03 * (1 - twist * 0.4), nut) : hand,
              nutYaw,
              -twist * 9,
            )
        },
      })
    steps.push({
      time: 0.4,
      begin: () => {
        member.grip(null, null)
        member.hold('wrench')
        member.brace = true
      },
      run: () => member.work(nutAt(0, 0.05, nut)),
    })
    for (let order = 0; order < nutLayout.perWheel; order++)
      steps.push({
        time: garageTiming.tighten,
        begin: () => {
          if (order % 2 === 0) this.hooks.ratchet()
          member.spin = -46
          member.effort = 0.6
        },
        run: (t) => {
          const backed = 0.018 * (1 - ease(t))
          member.work(nutAt(order, 0.03 + backed, nut))
          this.props.nut(this.props.slot(wheel, order), nutAt(order, backed, nut), nutYaw, -t * 14)
        },
      })
    for (const order of starOrder)
      steps.push({
        time: garageTiming.torque,
        begin: () => {
          member.spin = -9
          member.effort = 1
        },
        run: (t) => {
          member.work(nutAt(order, 0.03, nut))
          member.effort = t < 0.6 ? 1 : 0.2
        },
      })
    steps.push({
      time: 0.5,
      begin: () => {
        member.work(null)
        member.grip(null, null)
        member.brace = false
        member.spin = 0
        member.effort = 0
        member.look(null)
        hang()
        for (let order = 0; order < nutLayout.perWheel; order++)
          this.props.nut(this.props.slot(wheel, order), null)
      },
      run: (t) => {
        member.crouch = 0.62 * (1 - ease(t))
        member.lean = 0.1 * (1 - ease(t))
      },
      end: () => {
        member.crouch = 0
        member.lean = 0
      },
    })
    return steps
  }
  private standRects: (Rect | null)[] = [null, null]
  private spentRects: Rect[] = []
  private wheelStages(style: WheelStyle, finish: RimFinish): Stage[] {
    const count = this.hooks.wheelCount()
    this.clearWheelProps()
    if (!this.car.lifts) return []
    const lists: number[][] = [[], []]
    const spot = new THREE.Vector3()
    const places: Spot[] = []
    this.plan.props.length = 0
    this.standRects = [null, null]
    this.spentRects = []
    for (let wheel = 0; wheel < count; wheel++) {
      this.hub(wheel, spot)
      const at = { u: -spot.z, v: this.side * spot.x }
      places.push(at)
      lists[at.u >= bay.u ? 0 : 1]?.push(wheel)
    }
    for (const list of lists) list.sort((one, two) => (places[two]?.v ?? 0) - (places[one]?.v ?? 0))
    for (let wheel = 0; wheel < count; wheel++) {
      const fresh = this.hooks.wheelProp(wheel, style, finish)
      const spent = this.hooks.wheelProp(wheel, null, finish)
      const index = lists[0]?.includes(wheel) ? 0 : 1
      const side = this.memberSide(index)
      const at = this.plan.fresh(side, places[wheel]?.v ?? this.centre)
      const stage = this.plan.stage(side, places[wheel]?.v ?? this.centre)
      const size = this.hooks.wheelSize(wheel)
      const hubAt = this.hub(wheel, spot)
      const onHub = this.bayYaw - (this.site?.rotation.y ?? 0)
      const axleOut = Math.sign(-Math.sin(onHub) * -side) || 1
      const faceFresh = this.facingTo(at.u - stage.u, at.v - stage.v)
      this.place(at.u, at.v, carryLayout.floor + size.radius, fresh.position)
      fresh.rotation.set(0, carryYaw(faceFresh, axleOut), 0, 'YXZ')
      spent.visible = false
      spent.position.copy(hubAt)
      this.site?.add(fresh, spent)
      this.wheelProps.push({ fresh, spent })
      const reach = size.radius + 0.04
      const zone = {
        u0: at.u - reach,
        u1: at.u + reach,
        v0: stage.v - crewSpace.apart - reach,
        v1: stage.v + crewSpace.apart + reach,
      }
      this.plan.props.push(zone)
      this.spentRects.push(zone)
    }
    const tracks = [0, 1].map((index) => {
      const member = this.crew[index] as CrewMember
      const stand = this.stands[index] as THREE.Group
      const side = this.memberSide(index)
      const steps: Step[] = []
      for (const [order, wheel] of (lists[index] ?? []).entries())
        steps.push(...this.wheelSteps(index, wheel, style, finish, order === 0))
      const parked = { u: this.plan.lane(side) + side * 1.25, v: this.centre }
      const parkedAt = this.place(parked.u, parked.v, carryLayout.floor, new THREE.Vector3())
      const from = new THREE.Vector3()
      steps.push(
        this.walkStep(
          index,
          () => ({ u: -stand.position.z + side * 0.5, v: this.side * stand.position.x }),
          () => this.facingTo(-side, 0),
        ),
        {
          time: 0.4,
          begin: () => {
            const at = this.plan.props.indexOf(this.standRects[index] as Rect)
            if (at >= 0) this.plan.props.splice(at, 1)
            if (index === 0) this.frame('carry', this.spotOf(member.root.position, this.spot), 1)
          },
          run: (t) => {
            this.hands(member, this.point.copy(stand.position).setY(carryLayout.floor + 0.72), 0.14)
            stand.position.y = carryLayout.floor + 0.22 * ease(t)
          },
        },
        {
          time: 0,
          begin: () =>
            this.send(index, { u: parked.u - side * 0.5, v: parked.v }, this.facingTo(side, 0)),
          run: () => {
            this.carryPoint(member, stand.position, 0.3)
            stand.position.y = carryLayout.floor + 0.22
            stand.rotation.y = member.facing
            this.hands(member, this.point.copy(stand.position).setY(stand.position.y + 0.5), 0.14)
          },
          until: () => !member.walking,
        },
        {
          time: 0.4,
          begin: () => from.copy(stand.position),
          run: (t) => {
            stand.position.lerpVectors(from, parkedAt, ease(t))
            this.hands(member, this.point.copy(stand.position).setY(stand.position.y + 0.5), 0.14)
          },
          end: () => member.grip(null, null),
        },
      )
      return new Track(steps)
    })
    const ready = [0, 1].map(
      (index) =>
        new Track([
          this.walkStep(
            index,
            () => ({
              u: this.plan.lane(this.memberSide(index)) + this.memberSide(index) * 1.9,
              v: this.centre + 0.2,
            }),
            () => this.faceCar(index),
          ),
        ]),
    )
    return [
      {
        label: 'Raising the lift',
        tracks: [new Track([this.view('lift'), ...this.liftSteps(true)]), ...ready],
      },
      { label: 'Fitting new wheels', tracks },
      {
        label: 'Lowering the lift',
        tracks: [
          new Track([
            this.view('lift'),
            ...this.liftSteps(false),
            { time: 0.3, begin: () => this.homeCrew(false) },
          ]),
        ],
      },
    ]
  }
  private stations(index: number, standoff: number, count: number, back = false): Station[] {
    const side = this.memberSide(index)
    const { plan, car } = this
    const room = crewRoom(side, crewSpace.body)
    const head = plan.car.v1
    const foot = plan.car.v0
    const piece = (head - foot) / count
    const list: Station[] = []
    for (let part = 0; part < count; part++) {
      const from = head - piece * part
      const to = from - piece
      const stand = freeSpot(
        {
          u: bay.u + side * (car.halfWidth + standoff),
          v: clamp(
            (from + to) / 2 + Math.sign(this.centre - (from + to) / 2) * workLayout.inward,
            foot + 0.3,
            plan.nose,
          ),
        },
        plan.solids,
        room,
        crewSpace.body,
      )
      list.push({ stand, from, to, shot: (from + to) / 2 > this.centre ? 'front' : 'rear' })
    }
    if (back)
      for (const station of list.reverse()) [station.from, station.to] = [station.to, station.from]
    return list
  }
  private bodyTrack(
    index: number,
    tool: CrewTool,
    standoff: number,
    count: number,
    time: number,
    act: (member: CrewMember, target: THREE.Vector3, dt: number, top: boolean) => void,
    finish?: () => void,
    back = false,
  ) {
    const member = this.crew[index] as CrewMember
    const side = this.memberSide(index)
    const { car } = this
    const target = new THREE.Vector3()
    const low = Math.max(0.28, car.clearance + 0.12)
    const high = Math.min(1.5, car.height * 0.9)
    const steps: Step[] = [{ time: 0.3, begin: () => member.hold(tool) }]
    for (const station of this.stations(index, standoff, count, back)) {
      steps.push(
        {
          time: 0,
          begin: () => {
            if (index === 0)
              this.frame(
                station.shot,
                { u: bay.u + side * car.halfWidth, v: (station.from + station.to) / 2 },
                0.85,
              )
          },
          until: () => index !== 0 || this.blend >= 0.9,
        },
        {
          time: 0,
          begin: () => {
            this.send(index, station.stand, this.faceCar(index))
          },
          until: () => !member.walking,
        },
        {
          time,
          begin: () => {
            member.brace = tool === 'spray' || tool === 'lance'
          },
          run: (t, dt) => {
            const along = station.from + (station.to - station.from) * (0.08 + 0.84 * t)
            const wave = 0.5 - 0.5 * Math.cos(t * Math.PI * workLayout.strokes)
            const top = wave > workLayout.shoulder
            const over = span(wave, workLayout.shoulder, 1)
            this.place(
              bay.u + side * car.halfWidth * (top ? 0.86 - 0.7 * over : 1),
              along,
              carryLayout.floor +
                this.lift +
                (top ? car.height * 0.86 : low + (high - low) * (wave / workLayout.shoulder)),
              target,
            )
            member.work(target)
            member.look(target)
            member.lean = top ? 0.22 : 0.1 + 0.2 * (1 - wave)
            member.crouch = top ? 0 : 0.32 * (1 - wave / workLayout.shoulder)
            act(member, target, dt, top)
          },
          end: () => {
            member.work(null)
            member.look(null)
            member.brace = false
            member.lean = 0
            member.crouch = 0
          },
        },
      )
    }
    steps.push({ time: 0.2, begin: () => finish?.() })
    return new Track(steps)
  }
  private land(kind: CoverKind, target: THREE.Vector3, top: boolean) {
    this.site?.localToWorld(this.aim.copy(target))
    this.hooks.cover(kind, this.aim, workLayout.stamp[kind], top)
    return this.aim
  }
  private away(member: CrewMember, target: THREE.Vector3) {
    return this.third.copy(member.toolTip(this.tip)).sub(target).normalize()
  }
  private paintStages(color: string): Stage[] {
    const spray = (member: CrewMember, target: THREE.Vector3, dt: number, top: boolean) => {
      const hit = this.land('paint', target, top)
      member.toolTip(this.tip)
      this.mist.cone(this.tip, hit, 1700, dt, 0.26, 2.6)
      this.hooks.hiss(0.42, 3200)
    }
    const coat = [0, 1].map((index) =>
      this.bodyTrack(index, 'spray', workLayout.paint, 4, garageTiming.coat, spray, () =>
        this.hooks.hiss(0, 1000),
      ),
    )
    const begin = new Track([
      {
        time: 0,
        begin: () => {
          this.hooks.paintTint(color)
          this.hooks.coverFill('paint', 0)
          this.mist.style(this.tint.set(color).lerp(this.white, 0.6), 0.06, 0.2, 0.4, 0.6)
          this.hooks.sheen(1)
        },
      },
    ])
    return [
      { label: 'Spraying the new colour', tracks: [begin, ...coat] },
      {
        label: 'Letting it cure',
        tracks: [
          new Track([
            {
              time: garageTiming.cure,
              begin: () => {
                this.hooks.hiss(0, 1000)
                this.hooks.coverFill('paint', 1)
                this.hooks.sheen(1)
                this.frame('ready')
                this.homeCrew(false)
              },
            },
          ]),
        ],
      },
    ]
  }
  private washStages(): Stage[] {
    const foam = (member: CrewMember, target: THREE.Vector3, dt: number, top: boolean) => {
      const hit = this.land('foam', target, top)
      member.toolTip(this.tip)
      this.mist.cone(this.tip, hit, 700, dt, 0.24, 4.2)
      this.hooks.hiss(0.5, 900)
      this.wetFloor = Math.min(0.5, this.wetFloor + dt * 0.03)
    }
    const scrub = (_member: CrewMember, target: THREE.Vector3, _dt: number, top: boolean) => {
      this.land('foam', target, top)
      this.slid = Math.min(0.2, this.slid + _dt * 0.012)
      this.hooks.slide(this.slid)
    }
    const rinse = (member: CrewMember, target: THREE.Vector3, dt: number, top: boolean) => {
      const hit = this.land('rinse', target, top)
      member.toolTip(this.tip)
      this.water.cone(this.tip, hit, 900, dt, 0.13, 6.5)
      this.splash.burst(hit, this.away(member, hit), 170, dt, 2.3)
      this.hooks.hiss(0.85, 2400)
      this.hooks.sheen(1)
      this.wetFloor = Math.min(1, this.wetFloor + dt * 0.11)
    }
    const wipe = (_member: CrewMember, target: THREE.Vector3, _dt: number, top: boolean) => {
      this.land('dry', target, top)
    }
    const pass = (tool: CrewTool, standoff: number, time: number, act: typeof foam, back = false) =>
      [0, 1].map((index) => this.bodyTrack(index, tool, standoff, 3, time, act, undefined, back))
    const quiet: Step = { time: 0, begin: () => this.hooks.hiss(0, 1000) }
    const begin = new Track([
      {
        time: 0,
        begin: () => {
          this.slid = 0
          this.hooks.slide(0)
          for (const kind of ['foam', 'rinse', 'dry'] as const) this.hooks.coverFill(kind, 0)
          this.mist.style('#fbfdff', 0.1, 0.85, 1.4, 0.6)
          this.water.style('#dcecf8', 0.045, 0.7, 3.2, 0.3)
          this.splash.style('#e4f0f8', 0.026, 0.6, 7, 1.2)
        },
      },
    ])
    const lane = this.plan.lane(1) - bay.u - this.car.halfWidth + workLayout.lance
    return [
      {
        label: 'Covering it in foam',
        tracks: [begin, ...pass('lance', lane, garageTiming.foam, foam)],
      },
      {
        label: 'Scrubbing',
        tracks: [
          new Track([quiet]),
          ...pass('sponge', workLayout.hand, garageTiming.scrub, scrub, true),
        ],
      },
      { label: 'Rinsing it off', tracks: pass('lance', lane, garageTiming.rinse, rinse) },
      {
        label: 'Drying off',
        tracks: [
          new Track([
            {
              time: 0,
              begin: () => {
                this.hooks.hiss(0, 1000)
                this.hooks.coverFill('rinse', 1)
                this.drying = true
              },
            },
          ]),
          ...pass('cloth', workLayout.hand, garageTiming.wipe, wipe, true),
        ],
      },
      {
        label: 'Finishing up',
        tracks: [
          new Track([
            {
              time: garageTiming.dry,
              begin: () => {
                this.hooks.coverFill('dry', 1)
                this.drying = false
                this.frame('ready')
                this.homeCrew(false)
              },
            },
          ]),
        ],
      },
    ]
  }
  private exhaustStages(exhaust: Exhaust): Stage[] {
    const { plan, car } = this
    const fitter = this.crew[0] as CrewMember
    const helper = this.crew[1] as CrewMember
    const [old, fresh] = this.props.parts as [THREE.Group, THREE.Group]
    const target = new THREE.Vector3()
    const from = new THREE.Vector3()
    const to = new THREE.Vector3()
    const rise = car.lifts ? liftRise(car, liftGeometry.high) : 0
    const mount: Spot = { u: bay.u, v: plan.car.v0 + 0.62 }
    const below: Spot = car.lifts
      ? { u: bay.u + 0.46, v: mount.v + 0.05 }
      : { u: bay.u + 0.46, v: plan.tail + 0.1 }
    const beside: Spot = car.lifts
      ? { u: bay.u - 0.56, v: mount.v + 0.35 }
      : { u: plan.lane(-1), v: plan.tail + 0.2 }
    const shelf: Spot = { u: plan.lane(1) + 1.9, v: this.centre - 0.5 }
    const scrap: Spot = { u: plan.lane(1) + 1.9, v: this.centre + 0.6 }
    const reachShelf: Spot = { u: shelf.u - 0.62, v: shelf.v }
    const reachScrap: Spot = { u: scrap.u - 0.62, v: scrap.v }
    const mountHeight = () => carryLayout.floor + this.lift + car.clearance + 0.14
    const mountAt = (drop: number) => this.place(mount.u, mount.v, mountHeight() - drop, target)
    const faceMount = this.facingTo(mount.u - below.u, mount.v - below.v)
    const partYaw = this.facingTo(0, 1)
    const hold = (member: CrewMember, part: THREE.Group) => {
      const facing = member.facing
      this.other.set(
        part.position.x + Math.cos(facing) * 0.2,
        part.position.y,
        part.position.z - Math.sin(facing) * 0.2,
      )
      this.third.set(
        part.position.x - Math.cos(facing) * 0.2,
        part.position.y,
        part.position.z + Math.sin(facing) * 0.2,
      )
      member.grip(this.other, this.third)
    }
    const carry = (part: THREE.Group) => {
      this.carryPoint(fitter, part.position, 1.02)
      part.rotation.y = fitter.facing + Math.PI / 2
      hold(fitter, part)
      this.frame('under', this.spotOf(fitter.root.position, this.spot), 1.1)
    }
    const bolts = (label: number): Step[] => {
      const list: Step[] = []
      for (let burst = 0; burst < 3; burst++)
        list.push(
          {
            time: garageTiming.bolt,
            begin: () => {
              this.hooks.ratchet()
              fitter.hold('wrench')
              fitter.brace = true
              fitter.spin = 40 * label
              fitter.effort = 0.8
            },
            run: () => {
              this.place(mount.u + (burst - 1) * 0.2, mount.v + 0.12, mountHeight() - 0.02, to)
              fitter.work(to)
              fitter.look(to)
            },
          },
          {
            time: 0.3,
            begin: () => {
              fitter.spin = 0
              fitter.effort = 0
            },
          },
        )
      list.push({
        time: 0.25,
        begin: () => {
          fitter.work(null)
          fitter.brace = false
          fitter.hold('none')
        },
      })
      return list
    }
    const fit: Step[] = [
      {
        time: 0,
        begin: () => {
          this.under = car.lifts
          this.frame('under', mount, mountHeight() - 0.2)
        },
      },
      this.walkStep(
        0,
        () => below,
        () => faceMount,
      ),
      ...bolts(1),
      {
        time: 0.9,
        begin: () => {
          old.visible = true
          old.rotation.set(0, partYaw, 0)
        },
        run: (t) => {
          old.position.copy(mountAt(0.05 + 0.32 * ease(t)))
          hold(fitter, old)
          fitter.look(old.position)
        },
      },
      {
        time: 0.5,
        begin: () => from.copy(old.position),
        run: (t) => {
          old.position.lerpVectors(from, this.carryPoint(fitter, to, 1.02), ease(t))
          hold(fitter, old)
        },
      },
      {
        time: 0,
        begin: () => {
          fitter.look(null)
          this.send(0, reachScrap, this.facingTo(1, 0))
        },
        run: () => carry(old),
        until: () => !fitter.walking,
      },
      {
        time: 0.8,
        begin: () => {
          from.copy(old.position)
          this.place(scrap.u, scrap.v, carryLayout.floor + 0.11, to)
        },
        run: (t) => {
          old.position.lerpVectors(from, to, ease(t))
          fitter.crouch = 0.85 * Math.sin(ease(t) * Math.PI * 0.5)
          fitter.lean = 0.3 * ease(t)
          hold(fitter, old)
        },
        end: () => fitter.grip(null, null),
      },
      {
        time: 0.4,
        run: (t) => {
          fitter.crouch = 0.85 * (1 - ease(t))
          fitter.lean = 0.3 * (1 - ease(t))
        },
      },
      this.walkStep(
        0,
        () => reachShelf,
        () => this.facingTo(1, 0),
      ),
      {
        time: 0.8,
        begin: () => from.copy(fresh.position),
        run: (t) => {
          fitter.crouch = 0.85 * Math.sin(t * Math.PI)
          fitter.lean = 0.3 * Math.sin(t * Math.PI)
          if (t > 0.5)
            fresh.position.lerpVectors(
              from,
              this.carryPoint(fitter, to, 1.02),
              ease(span(t, 0.5, 1)),
            )
          hold(fitter, fresh)
        },
        end: () => {
          fitter.crouch = 0
          fitter.lean = 0
        },
      },
      {
        time: 0,
        begin: () => this.send(0, below, faceMount),
        run: () => carry(fresh),
        until: () => !fitter.walking,
      },
      {
        time: 1,
        begin: () => {
          from.copy(fresh.position)
          this.frame('under', mount, mountHeight() - 0.2)
        },
        run: (t) => {
          fresh.position.lerpVectors(from, mountAt(0.05), ease(t))
          fresh.rotation.y = turnToward(fresh.rotation.y, partYaw, ease(t))
          hold(fitter, fresh)
          fitter.look(fresh.position)
        },
        end: () => fitter.grip(null, null),
      },
      ...bolts(-1),
      {
        time: 0.2,
        begin: () => {
          fitter.look(null)
          fresh.visible = false
          this.hooks.exhaustFitted(exhaust)
        },
      },
      this.walkStep(
        0,
        () => ({ u: plan.lane(1) + 1.3, v: this.centre + 1.2 }),
        () => this.faceCar(0),
      ),
    ]
    const light: Step[] = [
      { time: 0.3, begin: () => helper.hold('lamp') },
      this.walkStep(
        1,
        () => beside,
        () => this.facingTo(mount.u - beside.u, mount.v - beside.v),
      ),
      {
        time: 0,
        run: () => {
          helper.work(mountAt(0))
          helper.look(target)
        },
        until: () => this.stage !== 1 || (this.stages[1]?.tracks[0]?.done ?? true),
      },
      {
        time: 0.2,
        begin: () => {
          helper.work(null)
          helper.look(null)
          helper.hold('none')
        },
      },
      this.walkStep(
        1,
        () => ({ u: plan.lane(-1), v: this.centre - 1.3 }),
        () => this.faceCar(1),
      ),
    ]
    const pipes = this.pipes
    const puff = (strength: number, dt: number) => {
      const count = this.hooks.tailpipes(pipes)
      for (let index = 0; index < count; index++) {
        const pipe = pipes[index] as THREE.Vector3
        this.aim.copy(pipe).sub(this.point.set(this.pose.x, pipe.y, this.pose.z))
        this.aim.setY(0).normalize().multiplyScalar(0.9).add(pipe)
        this.aim.y += 0.12
        this.mist.emit(pipe, this.aim, 160 * strength, dt, 0.5, 0.9, 2.4 * strength)
      }
    }
    const blips: Step[] = [
      {
        time: 0.5,
        begin: () => {
          this.frame('tips')
          this.mist.style('#b9bcc0', 0.16, 0.2, -0.5, 1.6)
        },
      },
    ]
    for (const strength of [0.75, 0.75, 1])
      blips.push({
        time: garageTiming.blip,
        begin: () => {
          this.hooks.blip(strength)
          this.pitchPace -= 0.42 * strength
          this.leanPace += 0.3 * strength
        },
        run: (t, dt) => {
          if (t < 0.4) {
            puff(strength, dt)
            this.leanPace += Math.sin(this.clock * 55) * 1.6 * strength * dt
          }
        },
      })
    const watch = new Track([
      this.walkStep(
        1,
        () => ({ u: bay.u - car.halfWidth - 0.6, v: this.centre + 0.3 }),
        () => this.faceCar(1),
      ),
      {
        time: 0,
        run: () => {
          helper.grip(
            this.place(
              bay.u - car.halfWidth + 0.05,
              this.centre + 0.3,
              carryLayout.floor + 1.02,
              to,
            ),
            null,
          )
          helper.lean = 0.15
        },
        until: () => this.stages[this.stages.length - 1]?.tracks[0]?.done ?? true,
      },
    ])
    const prepare: Step = {
      time: 0,
      begin: () => {
        this.plan.props.length = 0
        for (const spot of [shelf, scrap])
          this.plan.props.push({
            u0: spot.u - 0.3,
            u1: spot.u + 0.3,
            v0: spot.v - 0.3,
            v1: spot.v + 0.3,
          })
        fresh.visible = true
        fresh.rotation.set(0, partYaw + Math.PI / 2, 0)
        this.place(shelf.u, shelf.v, carryLayout.floor + 0.11, fresh.position)
        old.visible = false
      },
    }
    const fitting: Stage = {
      label: 'Swapping the exhaust',
      tracks: [new Track(fit), new Track(light)],
    }
    const testing: Stage = {
      label: 'Testing the exhaust',
      tracks: [
        new Track(blips),
        watch,
        new Track([
          this.walkStep(
            0,
            () => ({ u: plan.lane(1) + 0.9, v: plan.tail + 0.5 }),
            () => this.facingTo(-1, -0.3),
          ),
          {
            time: 0,
            run: () => {
              fitter.crouch = 0.4
              fitter.lean = 0.2
              fitter.look(this.place(bay.u, plan.car.v0, carryLayout.floor + 0.4, target))
            },
            until: () => this.stages[this.stages.length - 1]?.tracks[0]?.done ?? true,
          },
        ]),
      ],
    }
    const posted = (label: string, steps: Step[]): Stage => ({
      label,
      tracks: [
        new Track(steps),
        new Track([
          this.walkStep(
            0,
            () => ({ u: plan.lane(1) + 1.3, v: this.centre + 1.2 }),
            () => this.faceCar(0),
          ),
        ]),
        new Track([
          this.walkStep(
            1,
            () => ({ u: plan.lane(-1), v: this.centre - 1.3 }),
            () => this.faceCar(1),
          ),
        ]),
      ],
    })
    if (!car.lifts)
      return [{ label: 'Getting ready', tracks: [new Track([prepare])] }, fitting, testing]
    return [
      posted('Raising the lift', [prepare, this.view('lift'), ...this.liftSteps(true, rise)]),
      fitting,
      posted('Lowering the lift', [
        {
          time: 0,
          begin: () => {
            this.under = false
            this.frame('lift')
          },
        },
        ...this.liftSteps(false, rise),
      ]),
      testing,
    ]
  }
  private goal() {
    const calm = this.hooks.calm()
    const shot = this.shot
    const scene = this.scene3
    scene.car = this.car
    scene.focus = this.focus
    scene.height = this.focusHeight
    scene.lift = this.lift
    scene.drift = calm ? 0 : Math.sin(this.clock * 0.22)
    scene.direction = this.direction
    scene.pose.u = this.sample.u
    scene.pose.v = this.sample.v
    scene.pose.heading = this.sample.heading
    if (this.phase === 'ready' || this.phase === 'working') {
      scene.pose.u = bay.u
      scene.pose.v = this.centre
      scene.pose.heading = Math.PI / 2
    }
    const framed = shotFrame(shot, scene, this.framing)
    this.toWorld(framed.eye.u, framed.eye.v, carryLayout.floor + framed.eye.y, this.cameraGoal)
    this.toWorld(framed.look.u, framed.look.v, carryLayout.floor + framed.look.y, this.lookGoal)
    if (shot === 'arrive' || shot === 'leave') {
      const ground = this.hooks.ground(this.cameraGoal.x, this.cameraGoal.z)
      this.cameraGoal.y = Math.max(this.cameraGoal.y, ground + 1.2)
    }
    return framed
  }
  private frameCamera(dt: number) {
    const calm = this.hooks.calm()
    const shot = this.shot
    const framed = this.goal()
    this.fov = dt > 0 ? damp(this.fov, framed.fov, 1.8, dt) : framed.fov
    if (this.shown === null) {
      this.camera.copy(this.cameraGoal)
      this.look.copy(this.lookGoal)
      this.shown = shot
      this.blend = 1
      return
    }
    if (shot !== this.shown) {
      this.shown = shot
      this.fromEye.copy(this.camera)
      this.fromLook.copy(this.look)
      this.blend = 0
      this.blendTime = calm ? 0 : cameraRoom.ease
      const from = this.spotOf(
        this.site
          ? this.site.worldToLocal(this.point.copy(this.camera))
          : this.point.copy(this.camera),
        this.spot,
      )
      let pass = doorway(from, framed.eye)
      const crowd = this.crew.map((member) => ({
        u0: -member.root.position.z,
        u1: -member.root.position.z,
        v0: this.side * member.root.position.x,
        v1: this.side * member.root.position.x,
      }))
      if (!pass) {
        const near = crowd.find((spot) => !legClear([spot], from, framed.eye, 1))
        if (near) pass = { u: near.u0 + 1.9, v: near.v0 }
      } else if (
        pass.v > front + 1 &&
        (!legClear(crowd, from, pass, 0.9) || !legClear(crowd, pass, framed.eye, 0.9))
      )
        pass = { u: pass.u + 1.7, v: pass.v }
      const height = (framed.eye.y + this.point.y) / 2
      this.vias = 0
      if (pass) {
        const before = doorway(from, pass)
        const after = doorway(pass, framed.eye)
        for (const stop of [before, pass, after])
          if (stop)
            this.toWorld(
              stop.u,
              stop.v,
              carryLayout.floor + height,
              this.viaEyes[this.vias++] as THREE.Vector3,
            )
      }
    }
    if (this.blend < 1) {
      this.blend = this.blendTime > 0 ? Math.min(1, this.blend + dt / this.blendTime) : 1
      const eased = ease(ease(this.blend))
      let total = 0
      let last = this.fromEye
      for (let index = 0; index <= this.vias; index++) {
        const next = index < this.vias ? (this.viaEyes[index] as THREE.Vector3) : this.cameraGoal
        total += last.distanceTo(next)
        last = next
      }
      let along = eased * total
      last = this.fromEye
      for (let index = 0; index <= this.vias; index++) {
        const next = index < this.vias ? (this.viaEyes[index] as THREE.Vector3) : this.cameraGoal
        const piece = last.distanceTo(next)
        if (along <= piece || index === this.vias) {
          this.camera.lerpVectors(last, next, piece > 1e-6 ? Math.min(1, along / piece) : 1)
          break
        }
        along -= piece
        last = next
      }
      this.look.lerpVectors(this.fromLook, this.lookGoal, eased)
      return
    }
    const rate = calm ? 6 : 3.2
    this.camera.x = damp(this.camera.x, this.cameraGoal.x, rate, dt)
    this.camera.y = damp(this.camera.y, this.cameraGoal.y, rate, dt)
    this.camera.z = damp(this.camera.z, this.cameraGoal.z, rate, dt)
    const turn = calm ? 8 : 4.5
    this.look.x = damp(this.look.x, this.lookGoal.x, turn, dt)
    this.look.y = damp(this.look.y, this.lookGoal.y, turn, dt)
    this.look.z = damp(this.look.z, this.lookGoal.z, turn, dt)
  }
  finish() {
    const working = this.phase === 'working'
    this.phase = 'idle'
    this.job = null
    this.restore()
    this.clearWheelProps()
    this.props.wet(0)
    this.wetFloor = 0
    if (working) this.hooks.cleared()
    if (this.rig) {
      this.rig.wanted = 0
      fadePost(this.rig, 1, 1)
    }
    this.ghost = 1
    this.garage = null
    this.site = null
    this.rig = null
    this.wheelPlaces = []
    this.pitch = this.lean = this.slope = 0
    this.light = 0
    this.props.group.removeFromParent()
    for (const stand of this.stands) stand.removeFromParent()
    for (const member of this.crew) {
      member.root.removeFromParent()
      member.root.visible = false
    }
  }
  dispose() {
    this.finish()
    this.mist.dispose()
    this.water.dispose()
    this.splash.dispose()
    this.texture?.dispose()
    this.props.dispose()
    for (const stand of this.stands)
      stand.traverse((part) => {
        if (!(part instanceof THREE.Mesh)) return
        part.geometry.dispose()
        ;(part.material as THREE.Material).dispose()
      })
    for (const member of this.crew) member.dispose()
    this.scene.remove(this.mist.points, this.water.points, this.splash.points)
  }
}
