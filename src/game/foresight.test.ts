import { expect, test } from 'bun:test'
import { garageLayout, prepareGarages, stretchGarage } from './garages'
import { prepareWaterfalls, stretchWaterfalls, waterfallStretch } from './waterfalls'
import { defaults, World } from './world'

const reach = 9000

function direct(world: World) {
  return {
    garages: Array.from({ length: reach / garageLayout.stretch + 1 }, (_, stretch) =>
      stretchGarage(world, stretch),
    ),
    falls: stretchWaterfalls(world, 0),
  }
}

function forget() {
  const other = new World({ ...defaults, seed: 999 })
  stretchGarage(other, 0)
  stretchWaterfalls(other, 0)
}

function sliced(world: World) {
  let slices = 0
  for (;;) {
    slices++
    const ready =
      prepareGarages(world, 0, reach, performance.now()) &&
      prepareWaterfalls(world, 0, reach, performance.now())
    if (ready) break
  }
  return slices
}

test.each(['highlands', 'fjord', 'jungle'] as const)(
  'preparing %s garages and waterfalls a little at a time finds exactly what reading them at once finds',
  (landscape) => {
    const settings = { ...defaults, landscape, seed: 42 }
    const expected = direct(new World(settings))
    forget()
    const world = new World(settings)
    const slices = sliced(world)
    expect(slices).toBeGreaterThan(20)
    expect(direct(world)).toEqual(expected)
  },
)

test('a prepared stretch is read without searching again', () => {
  const world = new World({ ...defaults, landscape: 'fjord', seed: 7 })
  sliced(world)
  const before = performance.now()
  for (let stretch = 0; stretch <= reach / garageLayout.stretch; stretch++)
    stretchGarage(world, stretch)
  stretchWaterfalls(world, Math.floor(reach / waterfallStretch))
  expect(performance.now() - before).toBeLessThan(20)
})
