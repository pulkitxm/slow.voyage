import { describe, expect, it } from 'bun:test'
import { garageFrame, garageLayout, garagePoint, garagesNear } from './garages'
import { EntryGate, garageInReach } from './workshop'
import { defaults, World } from './world'

const { bay, door, front, half, roadEdge } = garageLayout

function sites() {
  const list = []
  for (const seed of [defaults.seed, 7, 1234]) {
    const world = new World({ ...defaults, seed })
    for (const garage of garagesNear(world, 9000, 9000)) list.push({ world, garage })
  }
  return list
}

describe('garage entry', () => {
  it('offers the garage anywhere on the forecourt, the apron and the road beside it, slow or stopped', () => {
    const found = sites()
    expect(found.length).toBeGreaterThan(3)
    for (const { world, garage } of found) {
      const frame = garageFrame(world, garage)
      const spots: [number, number][] = []
      for (const u of [
        -24,
        -16,
        door.from - 1,
        bay.u - 2,
        bay.u,
        bay.u + 2,
        door.to + 1,
        half + 1,
        half + 6,
        half + 10,
      ])
        for (const v of [
          -roadEdge + 0.5,
          -1.5,
          0,
          1.5,
          roadEdge + 0.5,
          6,
          front - 2.5,
          front - 1,
          front + 0.5,
        ])
          spots.push([u, v])
      for (const [u, v] of spots) {
        if (v > front - 1.6 && (u < door.from || u > door.to)) continue
        const { x, s } = garagePoint(frame, u, v)
        for (const speed of [0, 1.5, -2, 6])
          if (garageInReach(world, x, s, speed)?.id !== garage.id)
            throw new Error(`No garage offered at ${u}, ${v} at ${speed} m/s`)
      }
      const far = garagePoint(frame, -60, 1.5)
      expect(garageInReach(world, far.x, far.s, 0)).toBeNull()
      const fast = garagePoint(frame, bay.u, 6)
      expect(garageInReach(world, fast.x, fast.s, 15)).toBeNull()
    }
  })
  it('lets you straight back in after a visit and only hides the prompt while driving away', () => {
    for (const { world, garage } of sites()) {
      const frame = garageFrame(world, garage)
      const gate = new EntryGate()
      gate.left(garage)
      const lane = garagePoint(frame, bay.u - 6, 1.5)
      const rolling = garageInReach(world, lane.x, lane.s, 7)
      gate.update(world, lane.x, lane.s, 7)
      expect(gate.prompt(rolling)).toBe(false)
      expect(rolling?.id).toBe(garage.id)
      const apron = garagePoint(frame, bay.u, front - 3)
      gate.update(world, apron.x, apron.s, 0)
      const stopped = garageInReach(world, apron.x, apron.s, 0)
      expect(stopped?.id).toBe(garage.id)
      expect(gate.prompt(stopped)).toBe(true)
      const second = new EntryGate()
      second.left(garage)
      const away = garagePoint(frame, bay.u + 30, -1.5)
      second.update(world, away.x, away.s, 7)
      const back = garagePoint(frame, half + 2, front - 2)
      expect(second.prompt(garageInReach(world, back.x, back.s, 0))).toBe(true)
    }
  })
})
