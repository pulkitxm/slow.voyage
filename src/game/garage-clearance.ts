import {
  type BayCar,
  bayFurniture,
  bayInterior,
  bayPosts,
  bayRoom,
  type LiftReach,
  liftGeometry,
  type Rect,
  type Spot,
} from './garage-plan'
import { garageLayout } from './garages'

export interface Mark {
  u: number
  v: number
  y: number
}

export interface Block {
  kind: 'block'
  name: string
  u0: number
  u1: number
  v0: number
  v1: number
  y0: number
  y1: number
}

export interface Bar {
  kind: 'bar'
  name: string
  from: Spot
  to: Spot
  half: number
  y0: number
  y1: number
}

export type Solid = Block | Bar

export interface Body {
  u: number
  v: number
  y0: number
  y1: number
  radius: number
}

export interface Disc {
  u: number
  v: number
  y: number
  radius: number
  width: number
  axleU: number
  axleV: number
  flat: boolean
}

export const clearance = {
  body: 0.23,
  hand: 0.04,
  arm: 0.05,
  head: 0.12,
  knee: 0.07,
  tool: 0.015,
  touch: 0.03,
  dish: 0.08,
  slack: 0.006,
  step: 0.05,
  band: 0.3,
} as const

const { bay, front, back, half, slab } = garageLayout

export function block(
  name: string,
  u0: number,
  u1: number,
  v0: number,
  v1: number,
  y0: number,
  y1: number,
): Block {
  return {
    kind: 'block',
    name,
    u0: Math.min(u0, u1),
    u1: Math.max(u0, u1),
    v0: Math.min(v0, v1),
    v1: Math.max(v0, v1),
    y0: Math.min(y0, y1),
    y1: Math.max(y0, y1),
  }
}

export function raised(name: string, rect: Rect, y0: number, y1: number) {
  return block(name, rect.u0, rect.u1, rect.v0, rect.v1, y0, y1)
}

function across(solid: Solid, u: number, v: number) {
  if (solid.kind === 'block') {
    const du = Math.max(solid.u0 - u, u - solid.u1)
    const dv = Math.max(solid.v0 - v, v - solid.v1)
    return du > 0 || dv > 0 ? Math.hypot(Math.max(du, 0), Math.max(dv, 0)) : Math.max(du, dv)
  }
  const su = solid.to.u - solid.from.u
  const sv = solid.to.v - solid.from.v
  const length = su * su + sv * sv
  const t =
    length > 1e-9
      ? Math.min(1, Math.max(0, ((u - solid.from.u) * su + (v - solid.from.v) * sv) / length))
      : 0
  return Math.hypot(u - solid.from.u - su * t, v - solid.from.v - sv * t) - solid.half
}

function joined(flat: number, tall: number) {
  return flat > 0 || tall > 0
    ? Math.hypot(Math.max(flat, 0), Math.max(tall, 0))
    : Math.max(flat, tall)
}

export function markGap(solid: Solid, mark: Mark, radius = 0) {
  return (
    joined(across(solid, mark.u, mark.v), Math.max(solid.y0 - mark.y, mark.y - solid.y1)) - radius
  )
}

export function bodyGap(solid: Solid, body: Body) {
  return joined(
    across(solid, body.u, body.v) - body.radius,
    Math.max(solid.y0 - body.y1, body.y0 - solid.y1),
  )
}

export function bodiesGap(one: Body, two: Body) {
  return joined(
    Math.hypot(one.u - two.u, one.v - two.v) - one.radius - two.radius,
    Math.max(one.y0 - two.y1, two.y0 - one.y1),
  )
}

export function bodyMarkGap(body: Body, mark: Mark, radius = 0) {
  return (
    joined(
      Math.hypot(mark.u - body.u, mark.v - body.v) - body.radius,
      Math.max(body.y0 - mark.y, mark.y - body.y1),
    ) - radius
  )
}

export function lineMarks(from: Mark, to: Mark, step: number = clearance.step): Mark[] {
  const length = Math.hypot(to.u - from.u, to.v - from.v, to.y - from.y)
  const count = Math.max(1, Math.ceil(length / step))
  const marks: Mark[] = []
  for (let index = 0; index <= count; index++) {
    const t = index / count
    marks.push({
      u: from.u + (to.u - from.u) * t,
      v: from.v + (to.v - from.v) * t,
      y: from.y + (to.y - from.y) * t,
    })
  }
  return marks
}

export function discBlock(name: string, disc: Disc): Block {
  const { radius, width } = disc
  if (disc.flat)
    return block(
      name,
      disc.u - radius,
      disc.u + radius,
      disc.v - radius,
      disc.v + radius,
      disc.y - width / 2,
      disc.y + width / 2,
    )
  const reachU = Math.abs(disc.axleU) * (width / 2) + Math.abs(disc.axleV) * radius
  const reachV = Math.abs(disc.axleV) * (width / 2) + Math.abs(disc.axleU) * radius
  return block(
    name,
    disc.u - reachU,
    disc.u + reachU,
    disc.v - reachV,
    disc.v + reachV,
    disc.y - radius,
    disc.y + radius,
  )
}

export function discMarks(disc: Disc): Mark[] {
  const marks: Mark[] = []
  const { radius, width } = disc
  for (const side of [-1, 1])
    for (let spoke = 0; spoke < 8; spoke++) {
      const angle = (spoke / 8) * Math.PI * 2
      const cos = Math.cos(angle) * radius
      const sin = Math.sin(angle) * radius
      if (disc.flat)
        marks.push({ u: disc.u + cos, v: disc.v + sin, y: disc.y + (side * width) / 2 })
      else
        marks.push({
          u: disc.u + (disc.axleU * side * width) / 2 - disc.axleV * cos,
          v: disc.v + (disc.axleV * side * width) / 2 + disc.axleU * cos,
          y: disc.y + sin,
        })
    }
  marks.push({ u: disc.u, v: disc.v, y: disc.y })
  return marks
}

export function blockMarks(solid: Block): Mark[] {
  const marks: Mark[] = []
  for (const u of [solid.u0, (solid.u0 + solid.u1) / 2, solid.u1])
    for (const v of [solid.v0, (solid.v0 + solid.v1) / 2, solid.v1])
      for (const y of [solid.y0, (solid.y0 + solid.y1) / 2, solid.y1]) marks.push({ u, v, y })
  return marks
}

export const furnitureHeights = [1.6, 2.6, 1.5, 1.1] as const

export function roomSolids(): Solid[] {
  const thick = 0.6
  const tall = bayRoom.height
  const door = garageLayout.door
  const solids: Solid[] = [
    block('wall', -half - thick, bayInterior.u0, front - thick, back + thick, 0, tall),
    block('wall', bayInterior.u1, half + thick, front - thick, back + thick, 0, tall),
    block('wall', -half, half, bayInterior.v1, back + thick, 0, tall),
    block('wall', -half, door.from, front - 0.23, bayInterior.v0, 0, tall),
    block('wall', door.to, half, front - 0.23, bayInterior.v0, 0, tall),
    block('wall', door.from, door.to, front - 0.57, bayInterior.v0, door.height, tall),
    block('roof', -half - thick, half + thick, front - 1.5, back + thick, tall, tall + 0.4),
    block(
      'beam',
      bay.u - bayRoom.post - 0.2,
      bay.u + bayRoom.post + 0.2,
      bay.v - 0.13,
      bay.v + 0.13,
      liftGeometry.beam,
      liftGeometry.beam + 0.2,
    ),
  ]
  for (const [index, rect] of bayFurniture.entries())
    solids.push(raised('furniture', rect, 0, slab + (furnitureHeights[index] ?? 1)))
  for (const rect of bayPosts) {
    solids.push(raised('post', rect, 0, slab + bayRoom.postHeight))
    const u = (rect.u0 + rect.u1) / 2
    solids.push(block('plate', u - 0.22, u + 0.22, bay.v - 0.22, bay.v + 0.22, 0, slab + 0.08))
  }
  return solids
}

export function liftSolids(height: number, swing: number, reach: LiftReach | null): Solid[] {
  const solids: Solid[] = []
  const out = Math.min(1, Math.max(0, swing))
  const angle = (reach?.angle ?? 0) * out
  const length =
    liftGeometry.tucked + ((reach?.length ?? liftGeometry.tucked) - liftGeometry.tucked) * out
  const size = liftGeometry.carriage / 2
  for (const offset of [-1, 1]) {
    const post = bay.u + offset * bayRoom.post
    solids.push(
      block(
        'carriage',
        post - size,
        post + size,
        bay.v - size + 0.01,
        bay.v + size - 0.01,
        height - 0.05,
        height + 0.25,
      ),
    )
    const pivot = { u: bay.u + offset * liftGeometry.pivot, v: bay.v }
    for (const fore of [-1, 1]) {
      const pad = {
        u: pivot.u - offset * Math.sin(angle) * length,
        v: pivot.v + fore * Math.cos(angle) * length,
      }
      solids.push({
        kind: 'bar',
        name: 'arm',
        from: pivot,
        to: pad,
        half: liftGeometry.bar,
        y0: height - 0.035,
        y1: height + 0.035,
      })
      solids.push(
        block(
          'pad',
          pad.u - 0.075,
          pad.u + 0.075,
          pad.v - 0.075,
          pad.v + 0.075,
          height,
          height + 0.03 + liftGeometry.pad,
        ),
      )
    }
  }
  return solids
}

export interface WheelRest {
  u: number
  v: number
  y: number
  radius: number
  width: number
}

export function carSolids(car: BayCar, centre: number, lift: number, wheels: readonly WheelRest[]) {
  const low = slab + lift + car.clearance
  const high = slab + lift + car.height
  const u0 = bay.u - car.halfWidth
  const u1 = bay.u + car.halfWidth
  const tail = centre - car.rear
  const nose = centre + car.front
  const solids: Block[] = []
  const wells = wheels
    .map((wheel) => ({
      from: wheel.v - wheel.radius - 0.07,
      to: wheel.v + wheel.radius + 0.07,
      top: wheel.y + wheel.radius + 0.07,
      deep: Math.abs(wheel.u - bay.u) - wheel.width / 2 - 0.05,
    }))
    .sort((one, two) => one.from - two.from)
  let at = tail
  for (const well of wells) {
    if (well.from > at + 1e-6) solids.push(block('car', u0, u1, at, well.from, low, high))
    const to = Math.max(at, well.to)
    if (to > Math.max(at, well.from)) {
      const from = Math.max(at, well.from)
      solids.push(block('car', bay.u - well.deep, bay.u + well.deep, from, to, low, high))
      solids.push(block('car', u0, u1, from, to, Math.min(high, well.top), high))
    }
    at = Math.max(at, to)
  }
  if (nose > at + 1e-6) solids.push(block('car', u0, u1, at, nose, low, high))
  return solids
}

export function wheelSolid(wheel: WheelRest, name = 'wheel') {
  return block(
    name,
    wheel.u - wheel.width / 2,
    wheel.u + wheel.width / 2,
    wheel.v - wheel.radius,
    wheel.v + wheel.radius,
    wheel.y - wheel.radius,
    wheel.y + wheel.radius,
  )
}

export interface RayHit {
  distance: number
  solid: Block
  normal: Mark
}

export function castRay(solids: readonly Solid[], from: Mark, toward: Mark): RayHit | null {
  const du = toward.u - from.u
  const dv = toward.v - from.v
  const dy = toward.y - from.y
  const length = Math.hypot(du, dv, dy)
  if (length < 1e-6) return null
  let best: RayHit | null = null
  for (const solid of solids) {
    if (solid.kind !== 'block') continue
    let enter = 0
    let exit = Number.POSITIVE_INFINITY
    let axis = 0
    let missed = false
    for (const [index, start, delta, low, high] of [
      [0, from.u, du / length, solid.u0, solid.u1],
      [1, from.v, dv / length, solid.v0, solid.v1],
      [2, from.y, dy / length, solid.y0, solid.y1],
    ] as const) {
      if (Math.abs(delta) < 1e-9) {
        if (start < low || start > high) missed = true
        continue
      }
      const a = (low - start) / delta
      const b = (high - start) / delta
      const near = Math.min(a, b)
      if (near > enter) {
        enter = near
        axis = index
      }
      exit = Math.min(exit, Math.max(a, b))
    }
    if (missed || enter >= exit || enter <= 0) continue
    if (best && best.distance <= enter) continue
    const normal = { u: 0, v: 0, y: 0 }
    if (axis === 0) normal.u = -Math.sign(du)
    else if (axis === 1) normal.v = -Math.sign(dv)
    else normal.y = -Math.sign(dy)
    best = { distance: enter, solid, normal }
  }
  return best
}
