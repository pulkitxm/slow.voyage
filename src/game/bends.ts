import { angleDifference, type Settings, type World } from './world'

export const bendLayout = {
  step: 5,
  window: 40,
  sharp: 1 / 500,
  quiet: 1 / 1200,
  turn: (10 * Math.PI) / 180,
  bridge: 60,
  overrun: 300,
} as const

export interface Bend {
  distance: number
  side: -1 | 1
}

export function nextBend(world: World, s: number, reach: number): Bend | null {
  const { step, window, sharp, quiet, turn, bridge, overrun } = bendLayout
  const half = window / 2
  const first = Math.ceil(s / step) * step
  const start = first - bridge - 2 * step
  const origin = start - half
  const yaws: number[] = []
  const stretches: number[] = []
  const sample = (along: number) => {
    const index = Math.round((along - origin) / step)
    while (yaws.length <= index) {
      const road = world.road(origin + yaws.length * step)
      yaws.push(road.yaw)
      stretches.push(Math.hypot(1, road.dx))
    }
    return index
  }
  let side = 0
  let entry = -1
  let turned = 0
  let peak = 0
  let quietFor = 0
  let travelled = (first - s) * Math.hypot(1, world.road(s).dx)
  for (let along = start; ; along += step) {
    const ahead = along >= first
    if (ahead && travelled > reach + (side && entry >= 0 ? overrun : 0)) return null
    const rate =
      angleDifference(yaws[sample(along + half)] ?? 0, yaws[sample(along - half)] ?? 0) / window
    const heading = Math.abs(rate) > quiet ? Math.sign(rate) : 0
    if (heading && heading !== side) {
      if (ahead && travelled > reach) return null
      side = heading
      entry = ahead ? travelled : -1
      turned = 0
      peak = 0
    }
    if (side) {
      turned += rate * side * step
      if (heading === side) {
        peak = Math.max(peak, Math.abs(rate))
        quietFor = 0
      } else quietFor += step
      if (entry >= 0 && peak > sharp && turned >= turn)
        return { distance: entry, side: side < 0 ? 1 : -1 }
      if (quietFor > bridge) side = 0
    }
    if (ahead) travelled += step * (stretches[sample(along)] ?? 1)
  }
}

export function bendCaption(distance: number, side: number, units: Settings['units']) {
  if (distance < 0) return ''
  const turn = side > 0 ? 'RIGHT' : 'LEFT'
  if (units === 'km') return `${turn} BEND ${Math.max(10, Math.round(distance / 10) * 10)} m`
  return `${turn} BEND ${Math.max(50, Math.round((distance * 3.28084) / 50) * 50)} ft`
}
