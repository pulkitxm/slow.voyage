import { expect, test } from 'bun:test'
import * as THREE from 'three'
import { specimens } from './specimens'

test('a warm-up specimen draws each material the way the world draws it', () => {
  const plain = new THREE.MeshStandardMaterial()
  const leaves = new THREE.MeshStandardMaterial({ alphaTest: 0.5 })
  const shadow = new THREE.MeshDepthMaterial()
  const warming = specimens([
    { material: plain, shadowed: true },
    { material: leaves, instanced: true, tinted: true, shadowed: true, depth: shadow },
    { material: leaves, instanced: true },
    { material: plain, rgba: true },
  ])
  const [first, second, third, fourth] = warming.group.children as THREE.Mesh[]
  expect(first).toBeInstanceOf(THREE.Mesh)
  expect(first).not.toBeInstanceOf(THREE.InstancedMesh)
  expect(first?.castShadow).toBe(true)
  expect(second).toBeInstanceOf(THREE.InstancedMesh)
  expect((second as THREE.InstancedMesh).instanceColor).not.toBeNull()
  expect(second?.customDepthMaterial).toBe(shadow)
  expect((third as THREE.InstancedMesh).instanceColor).toBeNull()
  expect(third?.castShadow).toBe(false)
  expect(first?.geometry.getAttribute('color').itemSize).toBe(3)
  expect(fourth?.geometry.getAttribute('color').itemSize).toBe(4)
  for (const mesh of [first, second, third, fourth]) expect(mesh?.frustumCulled).toBe(false)
  const scene = new THREE.Scene()
  scene.add(warming.group)
  warming.dispose()
  expect(scene.children).toHaveLength(0)
})
