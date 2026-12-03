import { expect, test } from 'bun:test'
import { existsSync } from 'node:fs'
import { bodyNamed } from './car-bodies'
import { carPictureFor } from './car-pictures'
import { engineCars } from './engine-catalog'
import { supercarModels } from './supercars'
import { defaults, vehicles } from './world'

const thumbs = new URL('../assets/models/cars/thumbs/', import.meta.url)
const pictured = (id: string) =>
  existsSync(new URL(`${id}.webp`, thumbs)) && existsSync(new URL(`${id}-mask.webp`, thumbs))

test('every car the picker can show has a picture and a paint mask to warm up', () => {
  const missing: string[] = []
  for (const vehicle of vehicles.filter((each) => each !== 'motorcycle' && each !== 'bus')) {
    const id = carPictureFor({ ...defaults, vehicle, engineCar: '' })
    if (!pictured(id)) missing.push(id)
  }
  for (const supercarModel of supercarModels) {
    const id = carPictureFor({ ...defaults, vehicle: 'supercar', supercarModel, engineCar: '' })
    if (!pictured(id)) missing.push(id)
  }
  for (const car of engineCars) {
    const body = bodyNamed(car.name)
    if (!body) continue
    const id = carPictureFor({ ...defaults, vehicle: body.chassis, engineCar: car.name })
    if (!pictured(id)) missing.push(id)
  }
  expect(missing).toEqual([])
})
