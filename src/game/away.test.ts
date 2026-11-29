import { expect, test } from 'bun:test'
import { away, idleTime, resting } from './away'

const parked = { speed: 0, throttle: 0, brake: 0, steer: 0, handbrake: false }

test('a parked car with nothing pressed is resting', () => {
  expect(resting(parked)).toBe(true)
  expect(resting({ ...parked, speed: away.still / 2 })).toBe(true)
})

test('any movement or any control ends the rest', () => {
  expect(resting({ ...parked, speed: away.still * 2 })).toBe(false)
  expect(resting({ ...parked, speed: -away.still * 2 })).toBe(false)
  expect(resting({ ...parked, throttle: 0.1 })).toBe(false)
  expect(resting({ ...parked, brake: 1 })).toBe(false)
  expect(resting({ ...parked, steer: -0.2 })).toBe(false)
  expect(resting({ ...parked, handbrake: true })).toBe(false)
})

test('idle time builds only while resting and starts over the moment it ends', () => {
  let idle = 0
  for (let frame = 0; frame < 120; frame++) idle = idleTime(idle, 1 / 60, true)
  expect(idle).toBeCloseTo(2, 6)
  idle = idleTime(idle, 1 / 60, false)
  expect(idle).toBe(0)
  for (let frame = 0; frame < (away.idle + 1) * 60; frame++) idle = idleTime(idle, 1 / 60, true)
  expect(idle).toBeGreaterThan(away.idle)
})
