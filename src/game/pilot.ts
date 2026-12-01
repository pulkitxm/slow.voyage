import { bodyFootprint } from './car-bodies'
import { cruisePedals, reverseDriveFactor } from './cruise'
import { forwardDriveForce } from './drive'
import { fitCar } from './engines'
import { surfaceGrip } from './grip'
import type { CarPhysics, Input } from './physics'
import { roadCoordinates } from './road'
import { steeringLimit } from './steering'
import { angleDifference, clamp, random } from './world'

export const racecraft = {
  spacing: 5,
  nearest: 160,
  farthest: 700,
  replan: 0.1,
  margin: 0.3,
  marginSway: 0.25,
  lineSway: 0.5,
  lineCell: 70,
  lengthWeight: 0.00002,
  biasWeight: 0.0000003,
  headingWeight: 0.004,
  cornering: 0.9,
  braking: 0.88,
  crest: 0.55,
  ceiling: 1.3,
  brakeOnset: 0.9,
  latency: [0.12, 0.32] as const,
  judgementCell: 140,
  judgementSway: 0.05,
  misjudgedEvery: 0.06,
  misjudgement: [0.12, 0.28] as const,
  confidence: { calm: 0.97, wander: 0.03, settle: 9, shaken: 0.84, regain: 0.012 },
  pursuit: { base: 4, perSpeed: 0.32, least: 6, most: 26 },
  wobble: { size: 0.12, settle: 0.7 },
  boost: {
    gap: 6,
    straight: 0.004,
    slowest: 15,
    keepGap: 1,
    keepStraight: 0.012,
    keepThrottle: 0.25,
    rest: 1.5,
    hold: 1.2,
  },
  recovery: { facing: 1.9, aligned: 0.8, stuck: 1.6, longest: 8, shuffle: 2.5 },
}

const gravity = 9.81

type Nitro = 'none' | 'keep' | 'press'
const capacity = Math.floor(racecraft.farthest / racecraft.spacing) + 2

function hash(seed: number, cell: number) {
  let t = Math.imul(seed | 0, 374761393) ^ Math.imul(cell | 0, 668265263)
  t = Math.imul(t ^ (t >>> 13), 1274126177)
  t ^= t >>> 16
  return (t >>> 0) / 4294967296
}

function smoothNoise(seed: number, position: number) {
  const cell = Math.floor(position)
  const along = position - cell
  const ease = along * along * (3 - 2 * along)
  const from = hash(seed, cell)
  return (from + (hash(seed, cell + 1) - from) * ease) * 2 - 1
}

export function judgement(seed: number, s: number) {
  const cell = Math.floor(s / racecraft.judgementCell)
  const steady = 1 + smoothNoise(seed + 11, s / racecraft.judgementCell) * racecraft.judgementSway
  if (hash(seed + 23, cell) >= racecraft.misjudgedEvery) return steady
  const [least, most] = racecraft.misjudgement
  const along = s / racecraft.judgementCell - cell
  return steady + (least + (most - least) * hash(seed + 29, cell)) * Math.sin(Math.PI * along)
}

export function reaction(seed: number, s: number) {
  const [least, most] = racecraft.latency
  return least + (most - least) * hash(seed + 31, Math.floor(s / racecraft.judgementCell))
}

function solveBanded(matrix: Float64Array, rhs: Float64Array, count: number) {
  for (let i = 0; i < count; i++) {
    const pivot = matrix[i * 5 + 2] as number
    for (let k = 1; k <= 2 && i + k < count; k++) {
      const row = (i + k) * 5
      const factor = (matrix[row + 2 - k] as number) / pivot
      if (factor === 0) continue
      for (let j = 0; j <= 2 && i + j < count; j++)
        matrix[row + 2 - k + j] =
          (matrix[row + 2 - k + j] as number) - factor * (matrix[i * 5 + 2 + j] as number)
      rhs[i + k] = (rhs[i + k] as number) - factor * (rhs[i] as number)
    }
  }
  for (let i = count - 1; i >= 0; i--) {
    let sum = rhs[i] as number
    for (let j = 1; j <= 2 && i + j < count; j++)
      sum -= (matrix[i * 5 + 2 + j] as number) * (rhs[i + j] as number)
    rhs[i] = sum / (matrix[i * 5 + 2] as number)
  }
}

export interface RacingLine {
  count: number
  along: Float64Array
  offset: Float64Array
  x: Float64Array
  s: Float64Array
  distance: Float64Array
  speed: Float64Array
  limit: number
}

export class Pilot {
  line: RacingLine = {
    count: 0,
    along: new Float64Array(capacity),
    offset: new Float64Array(capacity),
    x: new Float64Array(capacity),
    s: new Float64Array(capacity),
    distance: new Float64Array(capacity),
    speed: new Float64Array(capacity),
    limit: 0,
  }
  confidence: number = racecraft.confidence.calm
  recovering = 0
  scares = 0
  private seed: number
  private rng: () => number
  private wait = 0
  private boosting = false
  private boostClock = 0
  private wobble = 0
  private stuck = 0
  private hits = 0
  private lastS = Number.NaN
  private wasOffroad = false
  private centerX = new Float64Array(capacity)
  private normalX = new Float64Array(capacity)
  private normalS = new Float64Array(capacity)
  private height = new Float64Array(capacity)
  private bias = new Float64Array(capacity)
  private bound = new Float64Array(capacity)
  private fixed = new Uint8Array(capacity)
  private matrix = new Float64Array(capacity * 5)
  private system = new Float64Array(capacity * 5)
  private load = new Float64Array(capacity)
  private rhs = new Float64Array(capacity)
  private curvature = new Float64Array(capacity)

  constructor(seed = 1) {
    this.seed = seed
    this.rng = random(seed * 7919 + 17)
  }

  reset() {
    this.line.count = 0
    this.wait = 0
    this.recovering = 0
    this.stuck = 0
    this.wobble = 0
    this.boosting = false
    this.boostClock = 0
    this.lastS = Number.NaN
    this.confidence = racecraft.confidence.calm
  }

  drive(car: CarPhysics, dt: number): Input {
    const settings = car.world.settings
    if (!Number.isNaN(this.lastS) && Math.abs(car.s - this.lastS) > 40) this.reset()
    this.lastS = car.s
    this.feel(car, dt)
    const frame = roadCoordinates(car.world, car.x, car.s)
    const heading = angleDifference(car.yaw, frame.road.yaw)
    const recovery = this.recover(car, heading, dt)
    if (recovery) return recovery
    this.wait -= dt
    if (this.wait <= 0 || this.line.count === 0) {
      this.plan(car, frame.s, frame.distance, heading)
      this.wait = racecraft.replan
    }
    const metrics = fitCar(settings).metrics
    const v = Math.max(0, car.speed)
    const steer = this.steer(car, v, metrics.wheelbase)
    const { nitro, ...pedals } = this.pedals(car, v, frame.s)
    return {
      ...pedals,
      boost: this.press(nitro, pedals.throttle, dt),
      steer: clamp(steer, -1, 1),
      steeringSource: 'automatic',
      handbrake: false,
    }
  }

  private feel(car: CarPhysics, dt: number) {
    const mood = racecraft.confidence
    const pull = Math.min(1, dt / mood.settle)
    this.confidence +=
      (mood.calm - this.confidence) * pull * 0.5 +
      (this.rng() * 2 - 1) * mood.wander * Math.sqrt(dt / mood.settle)
    const offroad = car.offroad
    const fright = car.hits > this.hits || (offroad && !this.wasOffroad)
    if (fright) {
      this.confidence = Math.min(this.confidence, mood.shaken)
      if (car.hits > this.hits || offroad) this.scares++
    } else this.confidence = Math.min(mood.calm, this.confidence + mood.regain * dt)
    this.confidence = clamp(this.confidence, 0.72, 1.02)
    this.hits = car.hits
    this.wasOffroad = offroad
    const wobble = racecraft.wobble
    this.wobble +=
      -this.wobble * Math.min(1, dt / wobble.settle) +
      (this.rng() * 2 - 1) * wobble.size * Math.sqrt((2 * dt) / wobble.settle) * 1.7
  }

  private recover(car: CarPhysics, heading: number, dt: number): Input | null {
    const rules = racecraft.recovery
    const v = car.speed
    if (this.recovering <= 0) {
      this.stuck = Math.abs(v) < 0.8 ? this.stuck + dt : 0
      const facingAway = Math.abs(heading) > rules.facing && Math.abs(v) < 4
      if (facingAway || this.stuck > rules.stuck) {
        this.recovering = rules.longest
        this.stuck = 0
      } else return null
    }
    this.recovering -= dt
    if (Math.abs(heading) < rules.aligned && this.recovering < rules.longest - 1) {
      this.recovering = 0
      this.line.count = 0
      return null
    }
    const side = Math.sign(heading) || 1
    const forward = Math.floor((rules.longest - this.recovering) / rules.shuffle) % 2 === 1
    const settle = forward ? v < -0.5 : v > 0.5
    return {
      throttle: forward ? (settle ? 1 : 0.45) : 0,
      brake: forward ? 0 : 1,
      regenBrake: 0,
      steer: settle ? 0 : forward ? -side : side,
      steeringSource: 'automatic',
      handbrake: false,
      boost: false,
    }
  }

  plan(car: CarPhysics, along: number, offset: number, heading: number) {
    const world = car.world
    const settings = world.settings
    const metrics = fitCar(settings).metrics
    const footprint = bodyFootprint(settings)
    const v = Math.max(0, car.speed)
    const line = this.line
    const spacing = racecraft.spacing
    const reach = clamp(
      (v * v) / (2 * 0.5 * metrics.brake) + 4 * v + 60,
      racecraft.nearest,
      racecraft.farthest,
    )
    const count = Math.min(capacity, Math.floor(reach / spacing) + 1)
    line.count = count
    const room = world.roadway.halfWidth - footprint.halfWidth
    for (let i = 0; i < count; i++) {
      const s = along + i * spacing
      const road = world.road(s)
      line.along[i] = s
      this.centerX[i] = road.x
      this.normalX[i] = Math.cos(road.yaw)
      this.normalS[i] = Math.sin(road.yaw)
      this.height[i] = road.y
      const margin =
        racecraft.margin +
        racecraft.marginSway * (0.5 + 0.5 * smoothNoise(this.seed + 3, s / racecraft.lineCell))
      const bound = Math.max(0.1, room - margin)
      this.bound[i] = bound
      this.bias[i] = smoothNoise(this.seed + 5, s / racecraft.lineCell) * racecraft.lineSway * bound
      this.fixed[i] = 0
    }
    this.fixed[0] = 1
    line.offset[0] = offset
    this.assemble(count, spacing, heading)
    for (let pass = 0; pass < 12; pass++) {
      this.solve(count)
      let changed = false
      for (let i = 1; i < count; i++) {
        const limit = this.bound[i] as number
        const value = line.offset[i] as number
        if (!this.fixed[i]) {
          if (Math.abs(value) <= limit) continue
          line.offset[i] = Math.sign(value) * limit
          this.fixed[i] = 1
          changed = true
        } else if ((value > 0 ? 1 : -1) * this.gradient(i, count) > 0) {
          this.fixed[i] = 0
          changed = true
        }
      }
      if (!changed) break
    }
    for (let i = 1; i < count; i++) {
      const limit = this.bound[i] as number
      line.offset[i] = clamp(line.offset[i] as number, -limit, limit)
    }
    for (let i = 0; i < count; i++) {
      const o = line.offset[i] as number
      line.x[i] = (this.centerX[i] as number) + o * (this.normalX[i] as number)
      line.s[i] = (line.along[i] as number) + o * (this.normalS[i] as number)
    }
    line.distance[0] = 0
    for (let i = 1; i < count; i++)
      line.distance[i] =
        (line.distance[i - 1] as number) +
        Math.hypot(
          (line.x[i] as number) - (line.x[i - 1] as number),
          (line.s[i] as number) - (line.s[i - 1] as number),
        )
    this.profile(car, count, metrics.maxSpeed, metrics.brake)
  }

  private gradient(i: number, count: number) {
    const offset = this.line.offset
    let sum = -(this.load[i] as number)
    for (let k = -2; k <= 2; k++) {
      const j = i + k
      if (j >= 0 && j < count) sum += (this.system[i * 5 + 2 + k] as number) * (offset[j] as number)
    }
    return sum
  }

  private assemble(count: number, spacing: number, heading: number) {
    const matrix = this.system
    const rhs = this.load
    const line = this.line
    matrix.fill(0, 0, count * 5)
    rhs.fill(0, 0, count)
    const nx = this.normalX
    const ns = this.normalS
    const cx = this.centerX
    const cs = line.along
    const indices = [0, 0, 0]
    const weights = [0, 0, 0]
    const add = (size: number, scale: number) => {
      let baseX = 0
      let baseS = 0
      for (let a = 0; a < size; a++) {
        const i = indices[a] as number
        const w = weights[a] as number
        baseX += w * (cx[i] as number)
        baseS += w * ((cs[i] as number) - (cs[0] as number))
      }
      for (let a = 0; a < size; a++) {
        const i = indices[a] as number
        const wi = weights[a] as number
        const nxi = nx[i] as number
        const nsi = ns[i] as number
        rhs[i] = (rhs[i] as number) - scale * wi * (nxi * baseX + nsi * baseS)
        for (let b = 0; b < size; b++) {
          const j = indices[b] as number
          const band = j - i + 2
          matrix[i * 5 + band] =
            (matrix[i * 5 + band] as number) +
            scale *
              wi *
              (weights[b] as number) *
              (nxi * (nx[j] as number) + nsi * (ns[j] as number))
        }
      }
    }
    const curve = 1 / (spacing * spacing)
    for (let i = 1; i < count - 1; i++) {
      indices[0] = i - 1
      indices[1] = i
      indices[2] = i + 1
      weights[0] = curve
      weights[1] = -2 * curve
      weights[2] = curve
      add(3, 1)
    }
    for (let i = 0; i < count - 1; i++) {
      indices[0] = i
      indices[1] = i + 1
      weights[0] = -1 / spacing
      weights[1] = 1 / spacing
      add(2, racecraft.lengthWeight)
    }
    for (let i = 0; i < count; i++) {
      matrix[i * 5 + 2] = (matrix[i * 5 + 2] as number) + racecraft.biasWeight
      rhs[i] = (rhs[i] as number) + racecraft.biasWeight * (this.bias[i] as number)
    }
    if (count > 1) {
      const slope = Math.tan(clamp(heading, -1.2, 1.2))
      const w = racecraft.headingWeight / (spacing * spacing)
      matrix[2] = (matrix[2] as number) + w
      matrix[3] = (matrix[3] as number) - w
      matrix[5 + 1] = (matrix[5 + 1] as number) - w
      matrix[5 + 2] = (matrix[5 + 2] as number) + w
      rhs[0] = (rhs[0] as number) + w * slope * spacing
      rhs[1] = (rhs[1] as number) - w * slope * spacing
    }
  }

  private solve(count: number) {
    const matrix = this.matrix
    const rhs = this.rhs
    const line = this.line
    matrix.set(this.system.subarray(0, count * 5))
    rhs.set(this.load.subarray(0, count))
    for (let j = 0; j < count; j++) {
      if (!this.fixed[j]) continue
      const value = line.offset[j] as number
      for (let k = -2; k <= 2; k++) {
        const i = j + k
        if (i < 0 || i >= count || i === j) continue
        rhs[i] = (rhs[i] as number) - (matrix[i * 5 + 2 - k] as number) * value
        matrix[i * 5 + 2 - k] = 0
        matrix[j * 5 + 2 + k] = 0
      }
      matrix[j * 5 + 2] = 1
      rhs[j] = value
    }
    solveBanded(matrix, rhs, count)
    for (let i = 0; i < count; i++) line.offset[i] = rhs[i] as number
  }

  private profile(car: CarPhysics, count: number, topSpeed: number, brake: number) {
    const settings = car.world.settings
    const line = this.line
    const curvature = this.curvature
    for (let i = 1; i < count - 1; i++) {
      const ax = (line.x[i - 1] as number) - (line.x[i] as number)
      const as = (line.s[i - 1] as number) - (line.s[i] as number)
      const bx = (line.x[i + 1] as number) - (line.x[i] as number)
      const bs = (line.s[i + 1] as number) - (line.s[i] as number)
      const cross = ax * bs - as * bx
      const span = Math.hypot(ax, as) * Math.hypot(bx, bs) * Math.hypot(ax - bx, as - bs)
      curvature[i] = span > 0 ? (2 * Math.abs(cross)) / span : 0
    }
    curvature[0] = curvature[1] ?? 0
    curvature[count - 1] = curvature[count - 2] ?? 0
    let previous = curvature[0] as number
    for (let i = 1; i < count - 1; i++) {
      const here = curvature[i] as number
      curvature[i] = (previous + 2 * here + (curvature[i + 1] as number)) / 4
      previous = here
    }
    const grip = Math.min(surfaceGrip(settings, true), racecraft.ceiling) * gravity
    const confidence = this.confidence
    for (let i = 0; i < count; i++) {
      const sure = judgement(this.seed, line.along[i] as number) * confidence
      const lateral = grip * racecraft.cornering * sure
      const k = Math.max(curvature[i] as number, 0.00001)
      let limit = Math.min(topSpeed, Math.sqrt(lateral / k))
      if (i > 0 && i < count - 1) {
        const rise =
          ((this.height[i - 1] as number) -
            2 * (this.height[i] as number) +
            (this.height[i + 1] as number)) /
          (racecraft.spacing * racecraft.spacing)
        if (rise < 0) limit = Math.min(limit, Math.sqrt((gravity * racecraft.crest * sure) / -rise))
      }
      line.speed[i] = limit
    }
    for (let i = count - 2; i >= 0; i--) {
      const next = line.speed[i + 1] as number
      const sure = judgement(this.seed, line.along[i] as number) * confidence
      const total = grip * sure
      const cornering = next * next * (curvature[i] as number)
      const spare = Math.sqrt(Math.max(0, total * total - cornering * cornering))
      const grade =
        ((this.height[i + 1] as number) - (this.height[i] as number)) /
        Math.max(0.1, (line.distance[i + 1] as number) - (line.distance[i] as number))
      const decel = Math.max(
        0.8,
        Math.min(brake, spare) * racecraft.braking + grade * gravity * 0.9,
      )
      const span = (line.distance[i + 1] as number) - (line.distance[i] as number)
      line.speed[i] = Math.min(line.speed[i] as number, Math.sqrt(next * next + 2 * decel * span))
    }
    line.limit = grip
  }

  private pointAt(distance: number) {
    const line = this.line
    const last = line.count - 1
    let i = 0
    while (i < last - 1 && (line.distance[i + 1] as number) < distance) i++
    const from = line.distance[i] as number
    const to = line.distance[i + 1] as number
    const t = to > from ? clamp((distance - from) / (to - from), 0, 1) : 0
    return {
      x: (line.x[i] as number) + ((line.x[i + 1] as number) - (line.x[i] as number)) * t,
      s: (line.s[i] as number) + ((line.s[i + 1] as number) - (line.s[i] as number)) * t,
      normalX: this.normalX[i] as number,
      normalS: this.normalS[i] as number,
    }
  }

  private progress(car: CarPhysics) {
    const line = this.line
    const along = roadCoordinates(car.world, car.x, car.s).s
    const first = line.along[0] as number
    const index = clamp((along - first) / racecraft.spacing, 0, line.count - 1)
    const i = Math.min(line.count - 2, Math.floor(index))
    const t = index - i
    return (
      (line.distance[i] as number) +
      ((line.distance[i + 1] as number) - (line.distance[i] as number)) * t
    )
  }

  private steer(car: CarPhysics, v: number, wheelbase: number) {
    const rules = racecraft.pursuit
    const reach = clamp(rules.base + rules.perSpeed * v, rules.least, rules.most)
    const travelled = this.progress(car)
    const aim = this.pointAt(travelled + reach)
    const aimX = aim.x + aim.normalX * this.wobble - car.x
    const aimS = aim.s + aim.normalS * this.wobble - car.s
    const right = aimX * Math.cos(car.yaw) + aimS * Math.sin(car.yaw)
    const length = Math.max(1, aimX * aimX + aimS * aimS)
    const curvature = (-2 * right) / length
    return Math.atan(wheelbase * curvature) / steeringLimit(car.speed, car.world.settings.vehicle)
  }

  private press(nitro: Nitro, throttle: number, dt: number) {
    this.boostClock += dt
    const rules = racecraft.boost
    const flip = this.boosting
      ? nitro === 'none' && (throttle === 0 || this.boostClock > rules.hold)
      : nitro === 'press' && this.boostClock > rules.rest
    if (flip) {
      this.boosting = !this.boosting
      this.boostClock = 0
    }
    return this.boosting
  }

  private pedals(
    car: CarPhysics,
    v: number,
    along: number,
  ): Omit<Input, 'steer' | 'steeringSource' | 'handbrake' | 'boost'> & { nitro: Nitro } {
    const settings = car.world.settings
    const metrics = fitCar(settings).metrics
    const line = this.line
    const travelled = this.progress(car)
    const latency = reaction(this.seed, along) * v
    let needed = 0
    let start = 0
    while (start < line.count - 1 && (line.distance[start + 1] as number) <= travelled) start++
    const target = line.speed[Math.min(line.count - 1, start + 1)] as number
    for (let i = start + 1; i < line.count; i++) {
      const ahead = (line.distance[i] as number) - travelled
      const allowed = line.speed[i] as number
      if (allowed >= v) continue
      const room = Math.max(0.5, ahead - latency)
      needed = Math.max(needed, (v * v - allowed * allowed) / (2 * room))
    }
    const surface = car.world.surface(car.x, car.s)
    const grip = surfaceGrip(settings, surface.onRoad, surface.sand) * gravity
    const turning = Math.abs(car.yawRate * v)
    const spare = Math.sqrt(Math.max(0, grip * grip - turning * turning))
    const available = Math.min(metrics.brake, spare) * racecraft.braking
    if (needed > available * racecraft.brakeOnset)
      return {
        throttle: 0,
        brake: clamp((needed * 1.08) / metrics.brake, 0.05, 1),
        regenBrake: 0,
        nitro: 'none',
      }
    if (needed > available * 0.45) return { throttle: 0, brake: 0, regenBrake: 0, nitro: 'none' }
    const grade = -Math.sin(car.yaw) * surface.slopeX + Math.cos(car.yaw) * surface.slopeS
    const pedals = cruisePedals(
      car.speed,
      Math.max(1, target),
      metrics,
      settings.power,
      grip * 2,
      spare * 0.6,
      surface.onRoad,
      grade,
      reverseDriveFactor(car.speed, car.driveForce, metrics),
    )
    const full = forwardDriveForce(v, 1, false, metrics, settings.power)
    const traction = full > 0 ? clamp((spare * 0.95) / full, 0.15, 1) : 1
    const throttle = Math.min(pedals.throttle, traction) * car.feather
    const rules = racecraft.boost
    const straight = Math.max(
      ...[0, 1, 2, 3, 4].map((k) => this.curvature[Math.min(line.count - 1, start + k)] as number),
    )
    const press =
      throttle > 0.95 &&
      v > rules.slowest &&
      target > v + rules.gap &&
      straight < rules.straight &&
      car.nitro.level > 0.25
    const keep =
      throttle > rules.keepThrottle &&
      v > rules.slowest &&
      target > v + rules.keepGap &&
      straight < rules.keepStraight &&
      car.nitro.level > 0
    return {
      throttle,
      brake: pedals.brake,
      regenBrake: pedals.regenBrake,
      nitro: press ? 'press' : keep ? 'keep' : 'none',
    }
  }
}
