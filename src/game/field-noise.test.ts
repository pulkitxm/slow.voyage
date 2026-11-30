import { expect, test } from 'bun:test'
import {
  fieldGrain,
  fieldNoiseLayout,
  fieldNoisePixels,
  fieldNoiseShader,
  fieldTurned,
  fieldVariation,
} from './field-noise'
import { defaults } from './world'

const pixels = fieldNoisePixels(defaults.seed)

function drift(sample: (s: number) => number, shift: number, from = 0) {
  let total = 0
  const count = 600
  for (let index = 0; index < count; index++) {
    const s = from + index * 7.3
    total += Math.abs(sample(s) - sample(s + shift)) / count
  }
  return total
}

test('no octave of the ground variation comes round again along the road', () => {
  for (const [scale] of fieldNoiseLayout.octaves) {
    const period = fieldNoiseLayout.size / scale
    for (const x of [0, 3.5, -240]) {
      const turned = (s: number) => fieldGrain(pixels, x * scale, -s * scale)
      const straight = (s: number) => fieldGrain(pixels, x * scale, -s * scale, 0)
      for (const laps of [1, 2, 7, 1000]) {
        expect(drift(straight, period * laps)).toBeLessThan(1e-6)
        expect(drift(turned, period * laps)).toBeGreaterThan(0.08)
        expect(drift(turned, period * laps, 3.1e6)).toBeGreaterThan(0.08)
      }
    }
  }
})

test('the combined variation does not repeat at the common period of its octaves', () => {
  const common = fieldNoiseLayout.size * 1000
  const straight = (s: number) => fieldVariation(pixels, 12, -s, 0)
  const turned = (s: number) => fieldVariation(pixels, 12, -s)
  expect(drift(straight, common)).toBeLessThan(1e-6)
  for (const shift of [common, common * 3, 753, 3459, 18286, 2400, 1e6])
    expect(drift(turned, shift)).toBeGreaterThan(0.04)
})

test('the turn has an irrational slope, so no lattice line follows the road', () => {
  const slope = Math.tan(fieldNoiseLayout.turn)
  for (let denominator = 1; denominator <= 400; denominator++) {
    const numerator = Math.round(slope * denominator)
    expect(Math.abs(slope - numerator / denominator)).toBeGreaterThan(0.3 / denominator ** 2)
  }
  const [x, y] = fieldTurned(3, 4)
  expect(Math.hypot(x, y)).toBeCloseTo(5, 12)
})

test('each world seed paints its own ground', () => {
  expect(fieldNoisePixels(defaults.seed)).toEqual(pixels)
  for (const seed of [0, 43, 99999]) {
    const other = fieldNoisePixels(seed)
    let same = 0
    for (let index = 0; index < pixels.length; index++) if (other[index] === pixels[index]) same++
    expect(same).toBeLessThan(pixels.length * 0.02)
    let apart = 0
    for (let s = 0; s < 3000; s += 5)
      apart += Math.abs(fieldVariation(other, 0, -s) - fieldVariation(pixels, 0, -s)) / 600
    expect(apart).toBeGreaterThan(0.04)
  }
  const mean = pixels.reduce((sum, value) => sum + value, 0) / pixels.length
  expect(mean).toBeGreaterThan(120)
  expect(mean).toBeLessThan(135)
})

test('the shader samples with the same turn and octaves as the reference', () => {
  expect(fieldNoiseShader).toContain(Math.cos(fieldNoiseLayout.turn).toFixed(6))
  expect(fieldNoiseShader).toContain(Math.sin(fieldNoiseLayout.turn).toFixed(6))
  for (const [scale, weight] of fieldNoiseLayout.octaves) {
    expect(fieldNoiseShader).toContain(`turned * ${scale} +`)
    expect(fieldNoiseShader).toContain(`.r * ${weight}`)
  }
})
