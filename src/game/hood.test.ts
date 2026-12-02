import { expect, test } from 'bun:test'
import { hoodEye } from './driver-eye'
import { HoodGauge, hoodClearance } from './hood'
import { createVehicleModel } from './model'
import { defaults } from './world'

test.each(['touring', 'roadster', 'hatchback', 'pickup', 'supercar'] as const)(
  '%s hood camera sits just above its own bonnet',
  (vehicle) => {
    const model = createVehicleModel({ ...defaults, vehicle })
    model.group.position.set(3, 2, -2048)
    model.group.rotation.y = 0.4
    model.group.updateMatrixWorld(true)
    const eye = new HoodGauge().measure(model, vehicle)
    if (!eye) throw new Error('Bonnet not found')
    const guess = hoodEye(vehicle)
    expect(eye.z).toBeCloseTo(guess.z, 6)
    expect(eye.y).toBeGreaterThan(0.6 + hoodClearance.car)
    expect(eye.y).toBeLessThan(1.6)
    model.dispose()
  },
)
