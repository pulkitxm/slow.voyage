import { expect, test } from 'bun:test'
import { ShaderChunk } from 'three'
import { bentNormal, steadyBumps } from './steady-bump'

type Triple = readonly [number, number, number]

const original = ShaderChunk.bumpmap_pars_fragment

function length(value: Triple) {
  return Math.hypot(value[0], value[1], value[2])
}

function unit(value: Triple): Triple {
  const size = length(value)
  return [value[0] / size, value[1] / size, value[2] / size]
}

function cross(a: Triple, b: Triple): Triple {
  return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
}

function shipped(across: Triple, down: Triple, normal: Triple, slope: [number, number]) {
  const sigmaX = unit(across)
  const sigmaY = unit(down)
  const r1 = cross(sigmaY, normal)
  const r2 = cross(normal, sigmaX)
  const det = sigmaX[0] * r1[0] + sigmaX[1] * r1[1] + sigmaX[2] * r1[2]
  const sign = Math.sign(det)
  const level = Math.abs(det)
  return unit([
    level * normal[0] - sign * (slope[0] * r1[0] + slope[1] * r2[0]),
    level * normal[1] - sign * (slope[0] * r1[1] + slope[1] * r2[1]),
    level * normal[2] - sign * (slope[0] * r1[2] + slope[1] * r2[2]),
  ])
}

const up: Triple = [0, 1, 0]
const degenerate: [string, Triple, Triple][] = [
  ['no change across the pixel', [0, 0, 0], [0, 0.4, -2.1]],
  ['no change down the pixel', [3.2, 0, 0.1], [0, 0, 0]],
  ['a surface seen exactly edge on', [3.2, 0, 0], [6.4, 0, 0]],
]

test('three ships a bump normal that turns into NaN on degenerate pixels', () => {
  for (const [, across, down] of degenerate)
    expect(shipped(across, down, up, [0, 0]).some(Number.isNaN)).toBe(true)
})

test('the steady bump normal stays a finite unit vector on degenerate pixels', () => {
  for (const [, across, down] of degenerate)
    for (const slope of [
      [0, 0],
      [0.002, -0.001],
    ] as [number, number][]) {
      const bent = bentNormal(across, down, up, slope)
      expect(bent.every(Number.isFinite)).toBe(true)
      expect(length(bent)).toBeCloseTo(1, 9)
    }
})

test('ordinary pixels bend exactly as three bends them', () => {
  const normal = unit([0.1, 0.95, -0.2])
  for (const [across, down, slope] of [
    [
      [0.8, 0.02, 0.01],
      [0.01, 0.3, -1.6],
      [0.004, -0.002],
    ],
    [
      [2.5, -0.4, 0.3],
      [-0.2, 0.9, -7.1],
      [-0.01, 0.006],
    ],
  ] as [Triple, Triple, [number, number]][]) {
    const bent = bentNormal(across, down, normal, slope)
    const reference = shipped(across, down, normal, slope)
    for (let axis = 0; axis < 3; axis++)
      expect(bent[axis] as number).toBeCloseTo(reference[axis] as number, 12)
  }
})

test('the shader chunk guards every normalisation it does', () => {
  const steady = steadyBumps(original)
  expect(steady).not.toBe(original)
  expect(steady).not.toContain('normalize( dFdx( surf_pos.xyz ) )')
  expect(steady).not.toContain('return normalize( abs( fDet ) * surf_norm - vGrad )')
  expect(steady).toContain('return surf_norm;')
  expect(steady).toContain('bentSpan >')
  expect(steady).toContain('vec2 dHdxy_fwd()')
  expect(steadyBumps(steady)).toBe(steady)
})
