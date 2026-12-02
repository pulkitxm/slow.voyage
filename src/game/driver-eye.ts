import { riderEye } from './bike-cockpits'
import { busLayout } from './bus-layout'
import { isLoftVehicle, loftVehicles } from './loft-vehicles'
import type { BikeId } from './motorcycles'
import type { Vehicle } from './world'

export interface DriverEye {
  x: number
  y: number
  z: number
  tilt: number
  roll: number
  pitch: number
}

const carEye = { tilt: -0.06, roll: 0.85, pitch: 1 }

export function driverEye(vehicle: Vehicle, bike: BikeId = 'bullet350'): DriverEye {
  if (isLoftVehicle(vehicle)) return { ...loftVehicles[vehicle].seat, ...carEye }
  if (vehicle === 'touring') return { x: -0.34, y: 1.13, z: 0.14, ...carEye }
  if (vehicle === 'roadster') return { x: -0.34, y: 1.09, z: 0.1, ...carEye }
  if (vehicle === 'bus') return { ...busLayout.driver, tilt: -0.09, roll: 0.9, pitch: 1 }
  return { x: 0, ...riderEye(bike), roll: 0.55, pitch: 0.9 }
}
