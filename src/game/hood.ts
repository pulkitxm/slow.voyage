import * as THREE from 'three'
import { hoodEye } from './driver-eye'
import type { VehicleModel } from './model'
import type { Vehicle } from './world'

export const hoodClearance = { car: 0.11 }

export class HoodGauge {
  private model: VehicleModel | null = null
  private meshes = -1
  private eye: { x: number; y: number; z: number } | null = null
  private ray = new THREE.Raycaster()
  private inverse = new THREE.Matrix4()
  private down = new THREE.Vector3(0, -1, 0)
  private from = new THREE.Vector3()

  measure(model: VehicleModel, vehicle: Vehicle) {
    if (vehicle === 'bus' || vehicle === 'motorcycle') return null
    const shell = model.exterior ?? model.group
    let meshes = 0
    shell.traverse((object) => {
      if (object instanceof THREE.Mesh) meshes++
    })
    if (model === this.model && meshes === this.meshes) return this.eye
    this.model = model
    this.meshes = meshes
    const guess = hoodEye(vehicle)
    shell.updateMatrixWorld(true)
    this.inverse.copy(model.group.matrixWorld).invert()
    this.from.set(guess.x, 6, guess.z).applyMatrix4(model.group.matrixWorld)
    this.ray.set(this.from, this.down.set(0, -1, 0).transformDirection(model.group.matrixWorld))
    const hit = this.ray
      .intersectObject(shell, true)
      .find((found) => found.object.visible !== false && found.point.y > -100)
    if (!hit) {
      this.eye = null
      return null
    }
    const surface = hit.point.clone().applyMatrix4(this.inverse)
    const clearance = hoodClearance.car
    this.eye = { x: guess.x, y: surface.y + clearance, z: guess.z }
    return this.eye
  }
}
