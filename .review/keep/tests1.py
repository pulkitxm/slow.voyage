p='src/game/post-lean.test.ts'
s=open(p).read()
def sub(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:80])
    s=s.replace(a,b)
sub("import { bloomTaps, CinematicPipeline, hazeLayer, packChunk } from './cinema'\n","import { CinematicPipeline, hazeLayer, packChunk, softenTaps } from './cinema'\nimport { glowTaps } from './glow'\n")
sub("""      const type = target?.texture.type ?? THREE.UnsignedByteType
""","")
sub("""        bytes: type === THREE.HalfFloatType ? 8 : 4,
""","""        bytes: target
          ? target.textures.reduce(
              (sum, { type }) => sum + (type === THREE.HalfFloatType ? 8 : 4),
              0,
            )
          : 4,
""")
sub("high finishes a sunny frame in 14 passes that write 10 bytes a pixel","high finishes a sunny frame in 7 passes that write 9 bytes a pixel")
sub("expect(draws).toHaveLength(14)","expect(draws).toHaveLength(7)")
sub("expect(written / pixels).toBeLessThan(10)","expect(written / pixels).toBeLessThan(9)")
sub("""  const layers = Reflect.get(cinema, 'occlusion') as THREE.WebGLRenderTarget[]
  expect(layers).toHaveLength(2)
  for (const { texture } of layers) {
    expect(texture.type).toBe(THREE.UnsignedByteType)
    expect(texture.magFilter).toBe(THREE.NearestFilter)
  }
""","""  const layers = ['rough', 'smooth'].map(
    (name) => Reflect.get(cinema, name) as { target: THREE.WebGLRenderTarget; shade: THREE.Texture },
  )
  for (const { target, shade } of layers) {
    expect(target.textures).toHaveLength(2)
    expect(target.textures[1]).toBe(shade)
    expect(target.depthBuffer).toBe(false)
    expect(shade.type).toBe(THREE.UnsignedByteType)
    expect(shade.magFilter).toBe(THREE.NearestFilter)
  }
  expect(Reflect.get(cinema, 'occlusion')).toBeUndefined()
""")
a=s.index("test('four bloom taps spread"); b=s.index("test('bloom uses the small light format")
s=s[:a]+"""test('four bloom taps spread light exactly as wide as the five and eight they replace', () => {
  const linear = (at: number) => {
    const low = Math.floor(at - 0.5) + 0.5
    const share = at - low
    return low * low * (1 - share) + (low + 1) ** 2 * share
  }
  const shrunk = (linear(0) * 4 + linear(-1) * 2 + linear(1) * 2) / 8
  expect((linear(-glowTaps.shrink) + linear(glowTaps.shrink)) / 2).toBeCloseTo(shrunk, 6)
  const grown = (2 * 1 + 4 * 2 * 0.25) / 12
  expect(glowTaps.grow ** 2).toBeCloseTo(grown, 3)
})

test('one blur of twelve taps spreads the corner shade as wide as the two blurs of four', () => {
  const steps = [-3, -1, 0, 1, 3]
  const share = (at: number) => (at === 0 ? 2 : 1)
  const spread = (taps: number[][], axis: number) => {
    const total = taps.reduce((sum, tap) => sum + (tap[2] ?? 0), 4)
    return taps.reduce((sum, tap) => sum + (tap[axis] ?? 0) ** 2 * (tap[2] ?? 0), 0) / total
  }
  const both = steps.flatMap((x) =>
    steps.flatMap((y) => (x || y ? [[x, y, share(x) * share(y)]] : [])),
  )
  expect(softenTaps).toHaveLength(12)
  for (const axis of [0, 1]) {
    const wide = Math.sqrt(spread(softenTaps, axis) / spread(both, axis))
    expect(wide).toBeGreaterThan(0.95)
    expect(wide).toBeLessThan(1.1)
    expect(softenTaps.reduce((sum, tap) => sum + (tap[axis] ?? 0) * (tap[2] ?? 0), 0)).toBe(0)
  }
  for (const [x = 0, y = 0, weight = 0] of softenTaps)
    expect(both).toContainEqual([x, y, weight])
})

"""+s[b:]
sub("""    ['bloom', 'rise'].flatMap((name) =>
      (Reflect.get(stage(floatTargets).cinema, name) as THREE.WebGLRenderTarget[]).map(
        ({ texture }) => [texture.type, texture.format],
      ),
    )
""","""    ['rough', 'smooth', 'quarter', 'levels', 'spread'].map((name) => {
      const { texture, glow } = Reflect.get(stage(floatTargets).cinema, name) as {
        texture?: THREE.Texture
        glow: THREE.Texture
      }
      const { type, format } = texture ?? glow
      return [type, format]
    })
""")
open(p,'w').write(s)
p='src/game/cinema-scale.test.ts'
s=open(p).read()
sub("import { CinematicPipeline, passLayout } from './cinema'\n","import { CinematicPipeline, passLayout } from './cinema'\nimport { levelLayout } from './glow'\n")
sub("""  return ['bloom', 'rise', 'occlusion'].flatMap(
    (name) => Reflect.get(cinema, name) as THREE.WebGLRenderTarget[],
  )
""","""  return ['rough', 'smooth', 'quarter', 'levels', 'spread'].map((name) => {
    const held = Reflect.get(cinema, name) as
      | THREE.WebGLRenderTarget
      | { target: THREE.WebGLRenderTarget }
    return 'target' in held ? held.target : held
  })
""")
a=s.index("  const bloom: number[][] = []"); b=s.index("function settle(")
s=s[:a]+"""  const half = (size: number) => Math.max(1, Math.floor(size / 2))
  const joined = [half(width), half(height)]
  const quarter = [half(half(width)), half(half(height))] as [number, number]
  const levels = levelLayout(...quarter)
  return [joined, joined, quarter, [levels.width, levels.height], quarter]
}

"""+s[b:]
sub("  const bloom = (Reflect.get(cinema, 'bloom') as THREE.WebGLRenderTarget[])[0]\n","  const bloom = passTargets(cinema)[0]\n")
open(p,'w').write(s)
open('src/game/glow.test.ts','w').write("""import { expect, test } from 'bun:test'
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
    let w = width
    let h = height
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
  expect(gatherFragment.match(/texture2D\\(/g)).toHaveLength(2)
})
""")
