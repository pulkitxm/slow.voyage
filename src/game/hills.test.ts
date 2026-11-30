import { describe, expect, test } from 'bun:test'
import { hillGrade, hillLayout, roadHills, swellGrade } from './field'
import { landscapeIds, landscapeProfiles } from './landscapes'
import { defaults, roadModes, shoreHeight, World } from './world'

const steepest = (landscape: (typeof landscapeIds)[number]) =>
  landscape === 'alpine' ? 0.08 : 0.07
const crestSpeed = 70
const crestLimit = 4

describe('rolling road', () => {
  test('the hill profile is one smooth line of straight grades joined by rounded crests and dips', () => {
    for (const seed of [42, 7, 90210]) {
      let previous = roadHills(-9000, seed)
      let climbs = 0
      let descents = 0
      for (let s = -9000 + 0.5; s < 30000; s += 0.5) {
        const here = roadHills(s, seed)
        expect(Math.abs(here.value)).toBeLessThanOrEqual(1)
        expect(Math.abs(here.derivative)).toBeLessThanOrEqual(hillGrade + 1e-12)
        expect(here.value - previous.value).toBeCloseTo(
          ((here.derivative + previous.derivative) / 2) * 0.5,
          5,
        )
        expect(Math.abs(here.derivative - previous.derivative)).toBeLessThanOrEqual(
          ((2 * hillGrade) / hillLayout.round) * 0.5 + 1e-12,
        )
        if (previous.derivative <= 0 && here.derivative > 0) climbs++
        if (previous.derivative >= 0 && here.derivative < 0) descents++
        previous = here
      }
      expect(climbs).toBeGreaterThan(25)
      expect(Math.abs(climbs - descents)).toBeLessThanOrEqual(1)
    }
  })

  test.each(landscapeIds)('%s is tuned inside its steepest allowed grade', (landscape) => {
    const [base, swell, hills] = landscapeProfiles[landscape].road
    expect(hills * hillGrade + swell * swellGrade).toBeLessThanOrEqual(steepest(landscape))
    expect(base - swell - hills).toBeGreaterThan(shoreHeight + 0.5)
  })

  describe.each(roadModes)('on the %s road', (roadMode) => {
    test.each(landscapeIds)(
      '%s climbs and descends gently, never steeply, and never launches a fast car',
      (landscape) => {
        for (const seed of [42, 7, 90210]) {
          const world = new World({ ...defaults, landscape, seed, roadMode })
          const grades: number[] = []
          let sharpest = 0
          let longestClimb = 0
          let longestDescent = 0
          let run = 0
          let before = world.road(-2)
          for (let s = 0; s < 40000; s += 2) {
            const road = world.road(s)
            const length = Math.hypot(1, road.dx)
            const grade = road.dy / length
            expect(Math.abs(grade)).toBeLessThanOrEqual(steepest(landscape))
            expect(road.y).toBeGreaterThan(shoreHeight + 0.5)
            grades.push(Math.abs(grade))
            const bend = Math.abs(grade - before.dy / Math.hypot(1, before.dx)) / (2 * length)
            sharpest = Math.max(sharpest, bend)
            const steady = Math.abs(grade) < 0.025 ? 0 : Math.sign(grade)
            run = steady !== 0 && steady === Math.sign(run) ? run + steady * 2 : steady * 2
            longestClimb = Math.max(longestClimb, run)
            longestDescent = Math.max(longestDescent, -run)
            before = road
          }
          grades.sort((a, b) => a - b)
          const share = (from: number, to: number) =>
            grades.filter((grade) => grade >= from && grade < to).length / grades.length
          const median = grades[Math.floor(grades.length / 2)] ?? 0
          expect(median).toBeGreaterThan(0.03)
          expect(median).toBeLessThan(0.05)
          expect(share(0.025, 0.055)).toBeGreaterThan(0.6)
          expect(share(0, 0.01)).toBeLessThan(0.15)
          expect(longestClimb).toBeGreaterThan(300)
          expect(longestDescent).toBeGreaterThan(300)
          expect(sharpest * crestSpeed * crestSpeed).toBeLessThan(crestLimit)
        }
      },
    )
  })
})
