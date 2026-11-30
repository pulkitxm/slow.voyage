import type { World } from './world'

export function levelRoad(world: World, near: number) {
  let from = near
  const falling = world.road(from).dy < 0
  while (world.road(from + 5).dy < 0 === falling) from += 5
  let to = from + 5
  for (let step = 0; step < 40; step++) {
    const middle = (from + to) / 2
    if (world.road(middle).dy < 0 === falling) from = middle
    else to = middle
  }
  return (from + to) / 2
}
