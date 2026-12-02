import { expect, test } from 'bun:test'
import * as THREE from 'three'
import { ProgramKeeper } from './program-keeper'

function compiled(entries: [THREE.Material, string[]][]) {
  const programs = new Map<string, { cacheKey: string; usedTimes: number }>()
  const records = new Map(
    entries.map(([material, keys]) => [
      material,
      new Map(
        keys.map((key) => {
          const program = programs.get(key) ?? { cacheKey: key, usedTimes: 0 }
          program.usedTimes++
          programs.set(key, program)
          return [key, program] as const
        }),
      ),
    ]),
  )
  return {
    programs,
    records: { get: (material: THREE.Material) => ({ programs: records.get(material) }) },
  }
}

test('keeps one extra reference to every distinct program a retired vehicle used', () => {
  const paint = new THREE.MeshPhysicalMaterial()
  const glass = new THREE.MeshStandardMaterial()
  const trim = new THREE.MeshStandardMaterial()
  const { programs, records } = compiled([
    [paint, ['paint']],
    [glass, ['glass', 'glass-night']],
    [trim, ['paint']],
  ])
  const vehicle = new THREE.Group()
  const geometry = new THREE.BufferGeometry()
  vehicle.add(new THREE.Mesh(geometry, paint), new THREE.Mesh(geometry, [glass, trim]))
  const keeper = new ProgramKeeper(records)
  keeper.hold(vehicle)
  keeper.hold(vehicle)
  expect([...keeper.kept.keys()].sort()).toEqual(['glass', 'glass-night', 'paint'])
  expect(programs.get('paint')?.usedTimes).toBe(3)
  expect(programs.get('glass')?.usedTimes).toBe(2)
  expect(programs.get('glass-night')?.usedTimes).toBe(2)
})

test('ignores materials that were never compiled', () => {
  const keeper = new ProgramKeeper({ get: () => ({}) })
  keeper.hold(new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshStandardMaterial()))
  expect(keeper.kept.size).toBe(0)
})
