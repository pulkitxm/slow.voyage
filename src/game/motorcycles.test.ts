import { describe, expect, it } from 'bun:test'
import { existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { engineSoundFor, engineVoiceIndex, engineVoices } from './engine-sound'
import { bikeIds, bikeMakers, bikes, defaultBike, royalEnfield } from './motorcycles'
import { engineProfileFor } from './powertrain'
import { decodeSettings } from './settings'
import { defaults } from './world'

const asset = (path: string) => fileURLToPath(new URL(`../assets/models/${path}`, import.meta.url))

describe('motorcycle lineup', () => {
  it('rides the whole Royal Enfield range, from the old iron Bullet to the 650 twins', () => {
    const range = bikeIds
      .filter((id) => bikes[id].maker === royalEnfield)
      .map((id) => bikes[id].name)
    for (const name of [
      'Bullet 350',
      'Bullet 350 Cast Iron',
      'Bullet 500',
      'Classic 350',
      'Hunter 350',
      'Meteor 350',
      'Himalayan 450',
      'Interceptor 650',
      'Continental GT 650',
      'Super Meteor 650',
    ])
      expect(range).toContain(name)
    expect(bikeMakers.length).toBeGreaterThan(6)
    expect(defaults.bike).toBe(defaultBike)
    expect(bikes[defaultBike].name).toBe('Bullet 350')
  })

  it('names every bike once', () => {
    const names = bikeIds.map((id) => `${bikes[id].maker} ${bikes[id].name}`)
    expect(new Set(names).size).toBe(names.length)
  })

  it.each(bikeIds)('the %s ships a model and a picture', (id) => {
    expect(existsSync(asset(`bikes/${id}.glb`))).toBe(true)
    expect(existsSync(asset(`cars/thumbs/bike-${id}.webp`))).toBe(true)
    expect(existsSync(asset(`cars/thumbs/bike-${id}-mask.webp`))).toBe(true)
  })

  it.each(bikeIds)('the %s fires every cylinder once per cycle', (id) => {
    const sound = bikes[id].sound
    expect(sound.firing).toHaveLength(sound.cylinders)
    expect(sound.banks).toHaveLength(sound.cylinders)
    expect(new Set(sound.firing).size).toBe(sound.cylinders)
    for (const angle of sound.firing) {
      expect(angle).toBeGreaterThanOrEqual(0)
      expect(angle).toBeLessThan(720)
    }
  })

  it('gives every bike its own voice and rev range in the synth', () => {
    for (const bike of bikeIds) {
      const choice = { ...defaults, vehicle: 'motorcycle' as const, bike }
      expect(engineSoundFor(choice)).toBe(bikes[bike].sound)
      expect(engineVoices[engineVoiceIndex(choice)]).toBe(bikes[bike].sound)
      expect(engineProfileFor(choice)).toBe(bikes[bike].profile)
    }
  })

  it('remembers the chosen bike and falls back to the Bullet for unknown ones', () => {
    expect(decodeSettings({ vehicle: 'motorcycle', bike: 'interceptor650' }).bike).toBe(
      'interceptor650',
    )
    expect(decodeSettings({ vehicle: 'motorcycle', bike: 'moped' }).bike).toBe(defaultBike)
  })
})
