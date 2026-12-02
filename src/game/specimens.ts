import * as THREE from 'three'
import { instances } from './instances'

export interface Specimen {
  material: THREE.Material
  instanced?: boolean
  tinted?: boolean
  shadowed?: boolean
  depth?: THREE.Material
}

export function specimens(list: readonly Specimen[]) {
  const shape = new THREE.BufferGeometry()
  shape.setAttribute('position', new THREE.Float32BufferAttribute(new Array(9).fill(0), 3))
  shape.setAttribute('normal', new THREE.Float32BufferAttribute([0, 1, 0, 0, 1, 0, 0, 1, 0], 3))
  shape.setAttribute('uv', new THREE.Float32BufferAttribute(new Array(6).fill(0), 2))
  shape.setAttribute('color', new THREE.Float32BufferAttribute(new Array(9).fill(1), 3))
  const group = new THREE.Group()
  for (const { material, instanced, tinted, shadowed, depth } of list) {
    const mesh = instanced ? instances(shape, material, 1) : new THREE.Mesh(shape, material)
    if (mesh instanceof THREE.InstancedMesh) {
      mesh.setMatrixAt(0, new THREE.Matrix4())
      if (tinted) mesh.setColorAt(0, new THREE.Color())
    }
    mesh.frustumCulled = false
    mesh.castShadow = shadowed === true
    mesh.receiveShadow = true
    if (depth) mesh.customDepthMaterial = depth
    group.add(mesh)
  }
  return {
    group,
    dispose: () => {
      group.removeFromParent()
      shape.dispose()
      for (const child of group.children) if (child instanceof THREE.InstancedMesh) child.dispose()
    },
  }
}
