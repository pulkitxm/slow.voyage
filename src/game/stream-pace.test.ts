import { expect, test } from 'bun:test'
import { StreamPace, streamPace } from './stream-pace'

function cruising(speed: number, frame = 1 / 60, seconds = 3) {
  const pace = new StreamPace()
  for (let time = 0; time <= seconds; time += frame) pace.observe(speed * time, time)
  return pace
}

test('a parked or slow car keeps the plain budget', () => {
  expect(new StreamPace().budget(3, 0, [500, 620])).toBe(3)
  const slow = cruising(10)
  expect(slow.budget(3, 30, [1200, 1320, 1440])).toBe(3)
})

test('the budget grows with speed so road sections finish before they are needed', () => {
  const sections = (s: number) => Array.from({ length: 11 }, (_, index) => s + 240 + index * 120)
  const normal = cruising(28)
  const fast = cruising(167)
  for (let built = 0; built < 20; built++) {
    normal.built(250)
    fast.built(250)
  }
  expect(fast.speed).toBeCloseTo(167, 0)
  const easy = normal.budget(3, 84, sections(84))
  const hard = fast.budget(3, 500, sections(500))
  expect(hard).toBeGreaterThan(easy)
  const perSecond = hard / fast.frame
  const needed = (fast.speed / 120) * fast.cost
  expect(perSecond).toBeGreaterThanOrEqual(needed)
})

test('learned section costs raise the budget for slow machines and the ceiling bounds it', () => {
  const pace = cruising(167)
  const ahead = [800, 920, 1040, 1160]
  const before = pace.budget(3, 0, ahead)
  for (let built = 0; built < 20; built++) pace.built(400)
  expect(pace.cost).toBeGreaterThan(300)
  const after = pace.budget(3, 0, ahead)
  expect(after).toBeGreaterThan(before)
  expect(after).toBeLessThanOrEqual(streamPace.ceiling)
})

test('a larger plain budget is never lowered', () => {
  expect(cruising(167).budget(110, 0, [400])).toBe(110)
})

test('a jump along the road is not taken for speed', () => {
  const pace = cruising(20)
  pace.observe(60 + 5000, 3 + 1 / 60)
  expect(pace.speed).toBeLessThan(25)
})
