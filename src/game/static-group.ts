import * as THREE from 'three'

export class StaticGroup extends THREE.Group {
  override matrixAutoUpdate = false
  private settled: number[] | null = null
  override add(...objects: THREE.Object3D[]) {
    this.settled = null
    return super.add(...objects)
  }
  refresh() {
    this.settled = null
  }
  anchorAlong(s: number) {
    this.position.z = -s
    this.updateMatrix()
    this.settled = null
  }
  override updateMatrixWorld() {
    const parent = this.parent?.matrixWorld.elements
    const settled = this.settled
    if (settled && parent && parent.every((value, index) => value === settled[index])) return
    super.updateMatrixWorld(true)
    this.settled = parent ? [...parent] : null
  }
  override updateWorldMatrix() {}
}
