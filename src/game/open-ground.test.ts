import { expect, test } from 'bun:test'
import * as THREE from 'three'
import { landscapeIds, landscapeProfiles } from './landscapes'
import { openLayout } from './open-grid'
import { openGeometry } from './open-ground'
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
