import { expect, test } from 'bun:test'
import * as THREE from 'three'
import { instances } from './instances'

test('an instanced batch holds its whole capacity and takes matrices and colours like a plain one', () => {
  const mesh = instances(new THREE.BoxGeometry(), new THREE.MeshBasicMaterial(), 5)
  expect(mesh.count).toBe(5)
  expect(mesh.instanceMatrix.count).toBe(5)
  const placed = new THREE.Matrix4().makeTranslation(1, 2, 3)
  mesh.setMatrixAt(4, placed)
  mesh.setColorAt(4, new THREE.Color(1, 0, 0))
  const read = new THREE.Matrix4()
  mesh.getMatrixAt(4, read)
  expect(read.equals(placed)).toBe(true)
  expect(mesh.instanceColor?.count).toBe(5)
  mesh.count = 2
  mesh.computeBoundingSphere()
  expect(mesh.boundingSphere).not.toBeNull()
})
