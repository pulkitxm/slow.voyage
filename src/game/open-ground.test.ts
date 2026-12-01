import { expect, test } from 'bun:test'
import * as THREE from 'three'
import { landscapeIds, landscapeProfiles } from './landscapes'
import { nodeSize, openLayout } from './open-grid'
import { normalSpan, openGeometry } from './open-ground'
import { defaults, World } from './world'

function vertices(world: World, level: number) {
  const tone = new THREE.Color()
  const steps = openGeometry(
    world,
    { level, column: 0, row: 4 },
    tone,
    tone,
    Number.POSITIVE_INFINITY,
  )
  for (;;) {
    const step = steps.next()
    if (step.done) return step.value.getAttribute('position').count
  }
}

const grid = (cells: number) => (cells + 1) ** 2 + 4 * (cells + 1)

test('distant ground is drawn finer only for a landscape that asks for it, and never at the nearest level', () => {
  for (const landscape of landscapeIds) {
    const world = new World({ ...defaults, landscape })
    const finer = landscapeProfiles[landscape].groundDetail ?? 1
    expect(vertices(world, 0)).toBe(grid(openLayout.cells))
    expect(vertices(world, 2)).toBe(grid(Math.round(openLayout.cells * finer)))
  }
})

test('ground with sheer rock reads its slope over a few cells so cliff shading does not follow single cells', () => {
  for (const landscape of landscapeIds) {
    const world = new World({ ...defaults, landscape })
    const step = nodeSize(0) / openLayout.cells
    const span = normalSpan(landscape, step)
    if (landscapeProfiles[landscape].sheer === undefined) expect(span).toBe(step / 2)
    else expect(span).toBeGreaterThanOrEqual(step * 2)
    expect(normalSpan(landscape, step * 16)).toBeLessThanOrEqual(step * 8)
    const steps = openGeometry(
      world,
      { level: 0, column: 0, row: 4 },
      new THREE.Color(),
      new THREE.Color(),
      Number.POSITIVE_INFINITY,
    )
    let geometry: THREE.BufferGeometry | undefined
    while (!geometry) {
      const next = steps.next()
      if (next.done) geometry = next.value
    }
    const position = geometry.getAttribute('position')
    const normal = geometry.getAttribute('normal')
    const index = openLayout.cells * 3 + 7
    const x = position.getX(index)
    const s = 4 * nodeSize(0) - position.getZ(index)
    const tilt = (world.height(x + span, s) - world.height(x - span, s)) / (span * 2)
    expect(-normal.getX(index) / normal.getY(index)).toBeCloseTo(tilt, 4)
  }
})
