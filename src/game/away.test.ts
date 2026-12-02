import { expect, test } from 'bun:test'
import { away, idleTime, untouched } from './away'

const hands = { throttle: 0, brake: 0, steer: 0, handbrake: false, boost: false }

test('controls left alone are untouched', () => {
  expect(untouched(hands)).toBe(true)
})

test('any control the driver holds counts as presence', () => {
  expect(untouched({ ...hands, throttle: 0.1 })).toBe(false)
  expect(untouched({ ...hands, brake: 1 })).toBe(false)
  expect(untouched({ ...hands, steer: -0.2 })).toBe(false)
  expect(untouched({ ...hands, handbrake: true })).toBe(false)
  expect(untouched({ ...hands, boost: true })).toBe(false)
})

test('idle time builds only while untouched and starts over the moment it ends', () => {
  let idle = 0
  for (let frame = 0; frame < 120; frame++) idle = idleTime(idle, 1 / 60, true)
  expect(idle).toBeCloseTo(2, 6)
  idle = idleTime(idle, 1 / 60, false)
  expect(idle).toBe(0)
  for (let frame = 0; frame < (away.idle + 1) * 60; frame++) idle = idleTime(idle, 1 / 60, true)
  expect(idle).toBeGreaterThan(away.idle)
})
