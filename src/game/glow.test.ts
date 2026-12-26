import { expect, test } from 'bun:test'
import {
  gatherFragment,
  glowSpread,
  glowTaps,
  levelLayout,
  levelQuads,
  levelsFragment,
  shrinkTaps,
  shrinkTexels,
} from './glow'

type Shares = Map<number, number>

function read(shares: Shares, at: number, share: number) {
  const low = Math.floor(at - 0.5)
  const part = at - 0.5 - low
  shares.set(low, (shares.get(low) ?? 0) + share * (1 - part))
  shares.set(low + 1, (shares.get(low + 1) ?? 0) + share * part)
}

function chain(steps: number, pixel: number, step: (pixel: number) => Shares) {
  let shares = step(pixel)
  for (let index = 1; index < steps; index++) {
    const next: Shares = new Map()
    for (const [at, share] of shares)
      for (const [place, part] of step(at)) next.set(place, (next.get(place) ?? 0) + share * part)
    shares = next
  }
  return shares
}

function shrunk(pixel: number) {
  const shares: Shares = new Map()
  for (const side of [-1, 1]) read(shares, pixel * 2 + 1 + side * glowTaps.shrink, 0.5)
  return shares
}

function grown(pixel: number) {
  const shares: Shares = new Map()
  for (const side of [-1, 1]) read(shares, (pixel + 0.5) / 2 + side * glowTaps.grow, 0.5)
  return shares
}

function furthest(one: Shares, other: Shares) {
  return Math.max(
    ...[...one.keys(), ...other.keys()].map((at) =>
      Math.abs((one.get(at) ?? 0) - (other.get(at) ?? 0)),
    ),
  )
}

test('the small glow levels hold what a chain of halvings held, though all are drawn at once', () => {
  for (let level = 1; level <= glowTaps.small; level++) {
    const middle = 40
    const taps: Shares = new Map()
    for (const [at, share] of shrinkTaps(level)) read(taps, (middle + 0.5) * 2 ** level + at, share)
    expect(furthest(taps, chain(level, middle, shrunk))).toBeLessThan(1e-9)
    expect(shrinkTexels(level).reduce((sum, [, share]) => sum + share, 0)).toBeCloseTo(1, 9)
    expect(shrinkTaps(level).length).toBeLessThanOrEqual(shrinkTexels(level).length / 2 + 1)
  }
})

test('four reads grow a small level as a chain of growing passes did', () => {
  for (const [index, { outer, inner }] of glowSpread.entries()) {
    const steps = index + 2
    const scale = 2 ** steps
    const curve = (shape: readonly number[], part: number) =>
      shape.reduce((sum, value, power) => sum + value * part ** power, 0)
    for (let phase = 0; phase < scale; phase++) {
      const pixel = 40 * scale + phase
      const spot = (pixel + 0.5) / scale - 0.5
      const base = Math.floor(spot)
      const part = spot - base
      const second = curve(inner, part)
      const low = curve(outer, part) + second
      const fourth = curve(outer, 1 - part)
      const high = curve(inner, 1 - part) + fourth
      expect(low + high).toBeCloseTo(1, 5)
      const taps: Shares = new Map()
      read(taps, base - 0.5 + second / low, low)
      read(taps, base + 1.5 + fourth / high, high)
      expect(furthest(taps, chain(steps, pixel, grown))).toBeLessThan(index ? 0.012 : 1e-5)
    }
  }
})

test('the glow levels never touch on their shared sheet and keep their sizes', () => {
  for (const [width, height] of [
    [734, 425],
    [480, 270],
    [91, 53],
    [7, 5],
    [1, 1],
  ] as const) {
    const sheet = levelLayout(width, height)
    let w: number = width
    let h: number = height
    for (const [index, [x, y, across, up]] of sheet.levels.entries()) {
      w = Math.max(1, Math.floor(w / 2))
      h = Math.max(1, Math.floor(h / 2))
      expect([across, up]).toEqual([w, h])
      expect(x + across).toBeLessThanOrEqual(sheet.width)
      expect(y + up).toBeLessThanOrEqual(sheet.height)
      for (const [left, bottom, wide, tall] of sheet.levels.slice(index + 1))
        expect(
          left >= x + across + glowTaps.gutter ||
            bottom >= y + up + glowTaps.gutter ||
            x >= left + wide + glowTaps.gutter ||
            y >= bottom + tall + glowTaps.gutter,
        ).toBe(true)
    }
  }
})

test('one draw fills every glow level and one pass joins them', () => {
  const corners = levelQuads().getAttribute('position')
  expect(corners.count).toBe(glowTaps.small * 6)
  const levels = Array.from({ length: corners.count }, (_, index) => corners.getZ(index))
  expect(new Set(levels)).toEqual(new Set([0, 1, 2]))
  expect(levelsFragment.split('texture2D(')).toHaveLength(2)
  expect(gatherFragment).toContain('clamp(places[level].xy + at * texel')
  expect(gatherFragment.match(/texture2D\(/g)).toHaveLength(2)
})
