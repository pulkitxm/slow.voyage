import { describe, expect, test } from 'bun:test'
import { bendCaption, nextBend } from './bends'
import { mapReach } from './minimap'
import { defaults, World } from './world'

function curving(turns: { from: number; radius: number }[]) {
  const road = (s: number) => {
    let dx = 0
    let x = 0
    for (const turn of turns) {
      const into = Math.max(0, s - turn.from)
      dx += into / turn.radius
      x += (into * into) / (2 * turn.radius)
    }
    return { x, y: 0, dx, dy: 0, yaw: Math.atan2(-dx, 1) }
  }
  return { road } as unknown as World
}

describe('the next bend', () => {
  test('Endless Straight never shows a bend', () => {
    const world = new World({ ...defaults, roadMode: 'straight', seed: 42 })
    for (const s of [0, 900, 5000, 250000]) expect(nextBend(world, s, mapReach.ahead)).toBeNull()
  })

  test('a right bend ahead is found where the road starts to turn', () => {
    const bend = nextBend(curving([{ from: 200, radius: 150 }]), 0, mapReach.ahead)
    expect(bend?.side).toBe(1)
    expect(bend?.distance ?? 0).toBeGreaterThan(180)
    expect(bend?.distance ?? 0).toBeLessThan(205)
  })

  test('a left bend ahead turns the other way', () => {
    expect(nextBend(curving([{ from: 200, radius: -150 }]), 0, mapReach.ahead)?.side).toBe(-1)
  })

  test('the distance counts down as the car drives towards the bend', () => {
    const world = new World({ ...defaults, landscape: 'alpine', seed: 42 })
    const first = nextBend(world, 0, mapReach.ahead)
    const later = nextBend(world, 60, mapReach.ahead)
    expect(first).not.toBeNull()
    expect(later?.side).toBe(first?.side)
    const driven = Math.abs((first?.distance ?? 0) - (later?.distance ?? 0))
    expect(driven).toBeGreaterThan(55)
    expect(driven).toBeLessThan(70)
  })

  test('a bend never pops up closer than the car has driven', () => {
    for (const [landscape, seed] of [
      ['alpine', 1234],
      ['highlands', 42],
      ['highlands', 7],
      ['highlands', 1234],
    ] as const) {
      const world = new World({ ...defaults, landscape, seed })
      let previous: number | null = null
      let announced = 0
      for (let s = 0; s < 8000; s += 2) {
        const distance = nextBend(world, s, mapReach.ahead)?.distance ?? null
        if (distance !== null) announced++
        if (previous !== null && distance !== null && distance < previous)
          expect(previous - distance).toBeLessThan(2 * Math.hypot(1, world.road(s).dx) + 6)
        previous = distance
      }
      expect(announced).toBeGreaterThan(1000)
    }
  })

  test('bends beyond the map, gentle sweeps and the bend already under way are not announced', () => {
    expect(nextBend(curving([{ from: 700, radius: 150 }]), 0, mapReach.ahead)).toBeNull()
    expect(nextBend(curving([{ from: 100, radius: 1500 }]), 0, mapReach.ahead)).toBeNull()
    const turning = curving([
      { from: 0, radius: 150 },
      { from: 120, radius: -150 },
    ])
    expect(nextBend(turning, 50, mapReach.ahead)).toBeNull()
  })

  test('inside a bend the caption looks on to the one after it', () => {
    const winding = curving([
      { from: 0, radius: 150 },
      { from: 120, radius: -150 },
      { from: 250, radius: -150 },
    ])
    const bend = nextBend(winding, 50, mapReach.ahead)
    expect(bend?.side).toBe(-1)
    expect(bend?.distance ?? 0).toBeGreaterThan(200 * 1.2)
    expect(bend?.distance ?? 0).toBeLessThan(200 * 1.3)
  })

  test('the caption reads the real distance in the chosen units', () => {
    expect(bendCaption(-1, 0, 'km')).toBe('')
    expect(bendCaption(234, 1, 'km')).toBe('RIGHT BEND 230 m')
    expect(bendCaption(2, -1, 'km')).toBe('LEFT BEND 10 m')
    expect(bendCaption(234, -1, 'mi')).toBe('LEFT BEND 750 ft')
  })
})
