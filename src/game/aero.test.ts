import { describe, expect, test } from 'bun:test'
import { aero, downforce, gravityShare } from './aero'
import { carBodies } from './car-bodies'
import { neutralInput } from './controls'
import { landscapeIds } from './landscapes'
import { CarPhysics, type Input } from './physics'
import { roadCoordinates } from './road'
import { vehicleMetrics } from './vehicles'
import { defaults, type Settings, World } from './world'

const step = 1 / 120
const flatOut: Input = { ...neutralInput, throttle: 1, boost: true }

describe('downforce', () => {
  test('is nothing up to the fastest stock car and grows with the square of speed beyond', () => {
    expect(downforce(0)).toBe(0)
    expect(downforce(aero.onset)).toBe(0)
    for (const metrics of Object.values(vehicleMetrics)) expect(downforce(metrics.maxSpeed)).toBe(0)
    expect(downforce(140) - downforce(120)).toBeCloseTo(aero.downforce * (140 ** 2 - 120 ** 2), 10)
    expect(downforce(-120)).toBe(downforce(120))
  })

  test('presses hard enough to hold the car down over the sharpest crest at any speed', () => {
    for (const landscape of landscapeIds) {
      const world = new World({ ...defaults, landscape })
      let sharpest = 0
      for (let s = 0; s < 60000; s += 4)
        sharpest = Math.max(sharpest, -(world.road(s + 2).dy - world.road(s - 2).dy) / 4)
      expect(sharpest).toBeLessThan(aero.downforce)
      expect(sharpest * aero.onset ** 2).toBeLessThan(aero.gravity)
    }
    expect(aero.downforce * aero.onset ** 2).toBeLessThan(aero.gravity)
  })

  test('leaves the pull of a hill unchanged however hard the car is pressed down', () => {
    expect(gravityShare(0)).toBe(1)
    expect(gravityShare(150) * (aero.gravity + downforce(150))).toBeCloseTo(aero.gravity, 10)
  })
})

describe('the fastest car at double power', () => {
  const fastest = [...carBodies].sort((a, b) => b.topSpeed - a.topSpeed)[0]
  if (!fastest) throw new Error('no car bodies')

  test('passes 550 km/h on an alpine straight and never leaves the ground or its line', () => {
    const settings: Settings = {
      ...defaults,
      vehicle: fastest.chassis,
      engineCar: fastest.name,
      power: 2,
      landscape: 'alpine',
      roadMode: 'straight',
    }
    const world = new World(settings)
    const car = new CarPhysics(world)
    car.reset(300)
    let fastestSeen = 0
    let airborne = 0
    let farthest = 0
    for (let index = 0; index < 120 * 120; index++) {
      car.update(step, flatOut, settings)
      fastestSeen = Math.max(fastestSeen, car.speed)
      if (!car.suspension.wheels.some((wheel) => wheel.contact)) airborne++
      farthest = Math.max(farthest, Math.abs(roadCoordinates(world, car.x, car.s).distance))
    }
    expect(fastestSeen * 3.6).toBeGreaterThan(550)
    expect(airborne).toBe(0)
    expect(farthest).toBeLessThan(0.2)
    expect(car.hits).toBe(0)
  })
})
