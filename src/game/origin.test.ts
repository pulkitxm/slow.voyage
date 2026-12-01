import { afterEach, describe, expect, test } from 'bun:test'
import {
  nextOrigin,
  originAlong,
  originCarry,
  originLayout,
  originShader,
  originSteps,
  worldZ,
} from './origin'

const f = Math.fround
const fract = (value: number) => value - Math.floor(value)
const cycleGap = (a: number, b: number) => {
  const gap = fract(a - b)
  return Math.min(gap, 1 - gap)
}

function shaderCarry(perMetre: number, steps: number) {
  const cycle = f(f(perMetre) * originLayout.step)
  return fract(f(-steps * fract(cycle)))
}

function shaderWhole(perMetre: number, steps: number, carry: number) {
  const along = f(f(-f(perMetre) * steps) * originLayout.step)
  return Math.floor(f(f(along - carry) + 0.5))
}

function shaderPattern(perMetre: number, s: number, origin: number) {
  const z = f(origin - s)
  const steps = origin / originLayout.step
  return fract(f(f(f(perMetre) * z) + shaderCarry(perMetre, steps)))
}

function absolutePattern(perMetre: number, s: number) {
  return fract(f(perMetre) * -s)
}

afterEach(() => {
  originSteps.value = 0
})

describe('origin placement', () => {
  test('the origin holds until the car is a full step away, then snaps to the nearest step', () => {
    expect(nextOrigin(0, 0)).toBe(0)
    expect(nextOrigin(0, originLayout.reach)).toBe(0)
    expect(nextOrigin(0, -originLayout.reach)).toBe(0)
    expect(nextOrigin(0, originLayout.reach + 1)).toBe(originLayout.step)
    expect(nextOrigin(0, 600_000)).toBe(Math.round(600_000 / originLayout.step) * originLayout.step)
    for (let s = 0; s < 50_000; s += 37) {
      const origin = nextOrigin(0, s)
      expect(origin % originLayout.step).toBe(0)
      expect(Math.abs(s - origin)).toBeLessThanOrEqual(originLayout.reach)
    }
  })

  test('a moving car keeps within one step of the origin and rebases only every half step or more', () => {
    let origin = 0
    let last = 0
    let rebases = 0
    for (let s = 0; s < 600_000; s += 3.7) {
      const next = nextOrigin(origin, s)
      if (next !== origin) {
        rebases++
        expect(s - last).toBeGreaterThanOrEqual(originLayout.step / 2)
        last = s
        origin = next
      }
      expect(Math.abs(s - origin)).toBeLessThanOrEqual(originLayout.reach)
    }
    expect(rebases).toBeGreaterThan(400)
    expect(rebases).toBeLessThan(1200)
  })

  test('world depth is the road distance measured back from the origin', () => {
    originSteps.value = 586
    expect(originAlong()).toBe(586 * originLayout.step)
    expect(worldZ(600_000)).toBe(586 * originLayout.step - 600_000)
    expect(worldZ(originAlong())).toBe(0)
  })
})

describe('origin carry', () => {
  const rates = [1, 0.13, 0.42, 1 / 3.6, 25, 140, -0.23 / (2 * Math.PI), 1 / 96, 0.0004, 0.19]

  test('the carry is the fraction of the pattern cycles that the origin step removed', () => {
    for (const rate of rates)
      for (const steps of [0, 1, 7, 195, 586, 5000]) {
        const exact = fract(-rate * steps * originLayout.step)
        expect(cycleGap(originCarry(rate, steps), exact)).toBeLessThan(1e-6)
        expect(cycleGap(shaderCarry(rate, steps), originCarry(f(rate), steps))).toBeLessThan(
          steps * 2e-7 + 1e-7,
        )
      }
  })

  test('a rebased shader pattern matches the pattern of the absolute road distance far along', () => {
    for (const rate of rates)
      for (const s of [12.3, 200_012.7, 600_031.9, 2_000_007.1]) {
        const origin = nextOrigin(0, s)
        const exact = absolutePattern(rate, s)
        const rebased = shaderPattern(rate, s, origin)
        const cycles = Math.abs(rate) * originLayout.step
        expect(cycleGap(rebased, exact)).toBeLessThan(2e-4 + cycles * 3e-7)
      }
  })

  test('patterns do not move when the origin steps under a fixed point', () => {
    for (const rate of rates)
      for (const s of [600_510.25, 600_513.875, 1_200_000.5]) {
        const before = Math.floor(s / originLayout.step) * originLayout.step
        for (const origin of [before - originLayout.step, before, before + originLayout.step]) {
          const here = shaderPattern(rate, s, origin)
          const next = shaderPattern(rate, s, origin + originLayout.step)
          expect(cycleGap(here, next)).toBeLessThan(2e-4 + Math.abs(rate) * 4e-4)
        }
      }
  })

  test('without the origin the same patterns break up far along the road', () => {
    const lost = (rate: number, s: number) =>
      cycleGap(fract(f(rate) * f(-s)), absolutePattern(rate, s))
    expect(lost(140, 600_031.9)).toBeGreaterThan(0.05)
    expect(lost(25, 600_031.9)).toBeGreaterThan(0.01)
  })

  test('whole cycles split from the carry are exact, so cell hashes keep their cells', () => {
    for (const rate of [-1 / 96, -1 / 7, 0.29, 0.073])
      for (const steps of [0, 3, 586, 9000]) {
        const carry = shaderCarry(rate, steps)
        const whole = shaderWhole(rate, steps, carry)
        const exact = -f(rate) * steps * originLayout.step
        expect(Math.abs(whole + carry - exact)).toBeLessThan(1e-5 + steps * 6e-8)
        expect(Number.isInteger(whole)).toBe(true)
      }
  })

  test('the shader carries the same step size as the origin', () => {
    expect(originShader).toContain(`perMetre * ${originLayout.step.toFixed(1)}`)
    expect(originShader).toContain('uniform float originSteps;')
  })
})
