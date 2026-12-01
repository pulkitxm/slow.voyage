import { angleDifference, type Settings, type World } from './world'

export const bendLayout = {
  step: 5,
  window: 40,
  sharp: 1 / 600,
  hold: 0.5,
  turn: (15 * Math.PI) / 180,
  overrun: 300,
} as const

export interface Bend {
  distance: number
  side: -1 | 1
}

function turnRate(world: World, s: number) {
  const half = bendLayout.window / 2
  return angleDifference(world.road(s + half).yaw, world.road(s - half).yaw) / bendLayout.window
}

export function nextBend(world: World, s: number, reach: number): Bend | null {
  const { step, sharp, hold, turn, overrun } = bendLayout
  const first = Math.ceil(s / step) * step
  const opening = turnRate(world, first)
  let skipping = Math.abs(opening) > sharp * hold ? Math.sign(opening) : 0
  let side = 0
  let entry = 0
  let turned = 0
  let travelled = (first - s) * Math.hypot(1, world.road(s).dx)
  for (let along = first; travelled <= reach + (side ? overrun : 0); along += step) {
    const rate = turnRate(world, along)
    const held = side || skipping
    const heading =
      Math.abs(rate) > sharp || (held && Math.sign(rate) === held && Math.abs(rate) > sharp * hold)
        ? Math.sign(rate)
        : 0
    if (skipping && heading !== skipping) skipping = 0
    if (!skipping) {
      if (heading !== side) {
        if (heading && travelled > reach) return null
        side = heading
        entry = travelled
        turned = 0
      }
      turned += Math.abs(rate) * step
      if (side && turned >= turn) return { distance: entry, side: side < 0 ? 1 : -1 }
    }
    travelled += step * Math.hypot(1, world.road(along).dx)
  }
  return null
}

export function bendCaption(distance: number, side: number, units: Settings['units']) {
  if (distance < 0) return ''
  const turn = side > 0 ? 'RIGHT' : 'LEFT'
  if (units === 'km') return `${turn} BEND ${Math.max(10, Math.round(distance / 10) * 10)} m`
  return `${turn} BEND ${Math.max(50, Math.round((distance * 3.28084) / 50) * 50)} ft`
}
