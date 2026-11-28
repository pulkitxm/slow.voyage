import { describe, expect, it } from 'bun:test'
import {
  accumulate,
  Coverage,
  coverKinds,
  GrimeUniforms,
  grimeGain,
  grimeTint,
  keepGrime,
  loadGrime,
} from './grime'

const dry = {
  metres: 1000,
  offroad: false,
  wading: false,
  weather: 'clear',
  season: 'summer',
} as const

describe('grime', () => {
  it('builds slowly on a dry road and faster in rain, off the tarmac and through water', () => {
    const base = grimeGain(dry)
    expect(base).toBeGreaterThan(0)
    expect(base).toBeLessThan(0.1)
    expect(grimeGain({ ...dry, weather: 'rain' })).toBeGreaterThan(base * 2)
    expect(grimeGain({ ...dry, offroad: true })).toBeGreaterThan(base * 5)
    expect(grimeGain({ ...dry, wading: true })).toBeGreaterThan(
      grimeGain({ ...dry, offroad: true }),
    )
    expect(grimeGain({ ...dry, metres: 0 })).toBe(0)
  })
  it('takes many kilometres of clean road to reach full dirt and never overshoots', () => {
    let level = 0
    let kilometres = 0
    while (level < 0.95 && kilometres < 1000) {
      level = accumulate(level, grimeGain(dry))
      kilometres++
    }
    expect(kilometres).toBeGreaterThan(15)
    for (let step = 0; step < 500; step++)
      level = accumulate(level, grimeGain({ ...dry, wading: true }))
    expect(level).toBeLessThanOrEqual(1)
  })
  it('tints dirt for the landscape and turns to salt in winter', () => {
    expect(grimeTint({ landscape: 'desert', season: 'summer' })).not.toBe(
      grimeTint({ landscape: 'forest', season: 'summer' }),
    )
    expect(grimeTint({ landscape: 'desert', season: 'winter' })).toBe(
      grimeTint({ landscape: 'forest', season: 'winter' }),
    )
  })
  it('keeps levels per vehicle and rejects damaged storage', () => {
    const store = new Map<string, string>()
    const storage = {
      getItem: (key: string) => store.get(key) ?? null,
      setItem: (key: string, value: string) => void store.set(key, value),
    }
    keepGrime(storage, { touring: 0.4, supercar: 2 })
    expect(loadGrime(storage)).toEqual({ touring: 0.4, supercar: 1 })
    store.set('slow-voyage-grime', '{broken')
    expect(loadGrime(storage)).toEqual({})
    expect(loadGrime(null)).toEqual({})
  })
  it('marks paint, foam, rinse and drying only where the tool lands', () => {
    const cover = new Coverage()
    for (const kind of coverKinds) expect(cover.share(kind)).toBe(0)
    cover.stamp('paint', 'left', 0.25, 0.4, 0.06)
    expect(cover.level('paint', 'left', 0.25, 0.4)).toBeGreaterThan(0.9)
    expect(cover.level('paint', 'left', 0.6, 0.4)).toBe(0)
    expect(cover.level('paint', 'right', 0.25, 0.4)).toBe(0)
    expect(cover.level('paint', 'top', 0.25, 0.4)).toBe(0)
    expect(cover.level('foam', 'left', 0.25, 0.4)).toBe(0)
    const share = cover.share('paint')
    expect(share).toBeGreaterThan(0)
    expect(share).toBeLessThan(0.03)
    cover.stamp('paint', 'left', 0.25, 0.4, 0.02)
    expect(cover.share('paint')).toBe(share)
    cover.fill('paint', 1)
    expect(cover.share('paint')).toBe(1)
    expect(cover.share('rinse')).toBe(0)
    cover.fill('paint', 0)
    expect(cover.share('paint')).toBe(0)
    cover.dispose()
  })
  it('lands a spray on the side it hits, or on the roof when aimed over the top', () => {
    const grime = new GrimeUniforms()
    grime.span.value.set(-2.2, 2.2, 0.34, 1.3)
    grime.stamp('foam', -0.9, 0.7, -1.1, 0.3, false)
    const along = grime.along(-1.1)
    expect(along).toBeCloseTo(0.25, 5)
    expect(grime.cover.level('foam', 'left', along, 0.7 / 1.9)).toBeGreaterThan(0.9)
    expect(grime.cover.level('foam', 'right', along, 0.7 / 1.9)).toBe(0)
    expect(grime.cover.level('foam', 'top', along, 0.5)).toBe(0)
    grime.stamp('foam', 0.4, 1.2, 1.1, 0.3, true)
    expect(grime.cover.level('foam', 'top', grime.along(1.1), 0.4 / 2.5 + 0.5)).toBeGreaterThan(0.9)
    expect(grime.cover.level('foam', 'right', grime.along(1.1), 1.2 / 1.9)).toBe(0)
    expect(grime.along(-9)).toBe(0)
    expect(grime.along(9)).toBe(1)
  })
})
