import { roadLayout } from './road'

export type RoadWear = 'fresh' | 'worn' | 'broken'
export const roadWears = ['fresh', 'worn', 'broken'] as const

export const roadConditionLayout = {
  span: 2400,
  rows: 4096,
  columns: 32,
  behind: 540,
  holeSpacing: 55,
  repairSpacing: 90,
  remembered: 1024,
  potholeDepth: 0.07,
  potholeEdge: 0.5,
  puddleLevel: { rain: 0.6, storm: 0.5 },
} as const

export const conditionRowLength = roadConditionLayout.span / roadConditionLayout.rows
const texels = roadConditionLayout.columns * 4

export interface RoadCondition {
  water: number
  dirt: number
  damage: number
  patch: number
}

function hash(column: number, row: number, salt: number, seed: number) {
  let value =
    Math.imul(column, 374761393) ^
    Math.imul(row, 668265263) ^
    Math.imul(salt, 362437) ^
    Math.imul(seed, 3266489917)
  value = Math.imul(value ^ (value >>> 13), 1274126177)
  return ((value ^ (value >>> 16)) >>> 0) / 4294967296
}

function ease(value: number) {
  return value * value * (3 - 2 * value)
}

function noise(across: number, along: number, salt: number, seed: number) {
  const column = Math.floor(across)
  const row = Math.floor(along)
  const blendAcross = ease(across - column)
  const blendAlong = ease(along - row)
  const near =
    hash(column, row, salt, seed) * (1 - blendAcross) +
    hash(column + 1, row, salt, seed) * blendAcross
  const far =
    hash(column, row + 1, salt, seed) * (1 - blendAcross) +
    hash(column + 1, row + 1, salt, seed) * blendAcross
  return near * (1 - blendAlong) + far * blendAlong
}

function clamp01(value: number) {
  return Math.max(0, Math.min(1, value))
}

function band(value: number, from: number, to: number) {
  return ease(clamp01((value - from) / (to - from)))
}

const damage = new Float32Array(roadConditionLayout.columns)
const patch = new Float32Array(roadConditionLayout.columns)

function dig(seed: number, row: number) {
  const { columns, holeSpacing } = roadConditionLayout
  const width = roadLayout.halfWidth * 2
  const along = (row + 0.5) * conditionRowLength
  const slot = Math.floor(along / holeSpacing)
  damage.fill(0)
  for (let index = slot - 1; index <= slot + 1; index++) {
    const centre = (index + hash(index, 3, 11, seed)) * holeSpacing
    if (Math.abs(centre - along) > 4.2) continue
    const track = hash(index, 5, 11, seed) > 0.5 ? 0.27 : 0.73
    const side = hash(index, 7, 11, seed) > 0.5 ? 1 : -1
    const across = (0.5 + side * (track - 0.5) + (hash(index, 9, 11, seed) - 0.5) * 0.16) * width
    const cluster = 1 + Math.floor(hash(index, 13, 11, seed) * 3)
    for (let member = 0; member < cluster; member++) {
      const centreAlong = centre + (hash(index, member, 17, seed) - 0.5) * 3.2
      const centreAcross = across + (hash(index, member, 19, seed) - 0.5) * 1.1
      const radiusAlong = 0.45 + hash(index, member, 23, seed) * 0.55
      const radiusAcross = 0.32 + hash(index, member, 29, seed) * 0.3
      const offsetAlong = (along - centreAlong) / radiusAlong
      if (Math.abs(offsetAlong) >= 1.5) continue
      for (let column = 0; column < columns; column++) {
        const offsetAcross = (((column + 0.5) / columns) * width - centreAcross) / radiusAcross
        const depth = clamp01(1.5 - Math.hypot(offsetAcross, offsetAlong)) / 1.5
        if (depth > (damage[column] ?? 0)) damage[column] = depth
      }
    }
  }
}

function mend(seed: number, row: number) {
  const { columns, repairSpacing } = roadConditionLayout
  const along = (row + 0.5) * conditionRowLength
  const slot = Math.floor(along / repairSpacing)
  patch.fill(0)
  for (let index = slot - 1; index <= slot; index++) {
    const start = (index + hash(index, 31, 37, seed)) * repairSpacing
    const length = 4 + hash(index, 41, 37, seed) * 22
    const firstRow = Math.round(start / conditionRowLength)
    const lastRow = Math.round((start + length) / conditionRowLength)
    if (row < firstRow || row > lastRow) continue
    const lane = hash(index, 43, 37, seed)
    const from = lane < 0.4 ? 0 : lane < 0.8 ? 0.5 : 0.1 + hash(index, 47, 37, seed) * 0.3
    const to = lane < 0.4 ? 0.5 : lane < 0.8 ? 1 : from + 0.25 + hash(index, 53, 37, seed) * 0.2
    const ends = Math.min(row - firstRow, lastRow - row) + 0.5
    for (let column = 0; column < columns; column++) {
      const across = (column + 0.5) / columns
      const sides = Math.min(across - from, to - across) * columns + 0.5
      const inside = clamp01(Math.min(ends, sides, 2) / 2)
      if (inside > (patch[column] ?? 0)) patch[column] = inside
    }
  }
}

export function paintConditionRow(seed: number, row: number, target: Uint8Array, offset: number) {
  const { columns } = roadConditionLayout
  const along = (row + 0.5) * conditionRowLength
  dig(seed, row)
  mend(seed, row)
  const stretch = band(noise(0, along / 140, 71, seed), 0.3, 0.75)
  const crossing = band(noise(0, along / 60, 79, seed), 0.74, 0.86)
  for (let column = 0; column < columns; column++) {
    const across = (column + 0.5) / columns
    const lane = Math.abs(across - 0.5) * 2
    const rut = Math.max(0, 1 - Math.abs(lane - 0.46) / 0.2, band(lane, 0.78, 1) * 0.9)
    const basin =
      noise(across * 3, along / 9, 61, seed) * 0.62 +
      noise(across * 6, along / 2.6, 67, seed) * 0.26 +
      rut * 0.2
    const hole = damage[column] ?? 0
    const water = clamp01(basin * (0.72 + stretch * 0.4) + hole * 0.5)
    const drift = noise(across * 4, along / 6, 73, seed)
    const verge = noise(across > 0.5 ? 1 : 0, along / 45, 89, seed)
    const spill = band(lane, 0.7, 1) * band(verge, 0.35, 0.7)
    const smear = noise(across * 5, along / 1.7, 83, seed)
    const dirt = clamp01(
      spill * (0.15 + drift * 1.05) + crossing * (0.35 + smear * 0.6) + hole * 0.35,
    )
    const cell = offset + column * 4
    target[cell] = Math.round(water * 255)
    target[cell + 1] = Math.round(dirt * 255)
    target[cell + 2] = Math.round(hole * 255)
    target[cell + 3] = Math.round((patch[column] ?? 0) * 255)
  }
}

export class ConditionWindow {
  data = new Uint8Array(roadConditionLayout.rows * texels)
  first = Number.NaN
  seed = Number.NaN

  cover(seed: number, s: number) {
    const { rows, behind } = roadConditionLayout
    const first = Math.floor((s - behind) / conditionRowLength)
    const fresh = seed !== this.seed || !(Math.abs(first - this.first) < rows)
    const from = fresh ? first : first > this.first ? this.first + rows : first
    const to = fresh ? first + rows : first > this.first ? first + rows : this.first
    this.seed = seed
    this.first = first
    const dirty: number[] = []
    for (let row = from; row < to; row++) {
      const slot = ((row % rows) + rows) % rows
      paintConditionRow(seed, row, this.data, slot * texels)
      dirty.push(slot)
    }
    return { fresh, dirty }
  }

  holds(row: number) {
    return row >= this.first && row < this.first + roadConditionLayout.rows
  }
}

const remembered = {
  seed: Number.NaN,
  tags: new Float64Array(roadConditionLayout.remembered).fill(Number.NaN),
  data: new Uint8Array(roadConditionLayout.remembered * texels),
}

function rowAt(seed: number, row: number) {
  const size = roadConditionLayout.remembered
  if (remembered.seed !== seed) {
    remembered.seed = seed
    remembered.tags.fill(Number.NaN)
  }
  const slot = ((row % size) + size) % size
  if (remembered.tags[slot] !== row) {
    paintConditionRow(seed, row, remembered.data, slot * texels)
    remembered.tags[slot] = row
  }
  return slot * texels
}

export function roadConditionAt(seed: number, s: number, distance: number): RoadCondition {
  const { columns } = roadConditionLayout
  const data = remembered.data
  const across = clamp01(distance / (roadLayout.halfWidth * 2) + 0.5) * columns - 0.5
  const along = s / conditionRowLength - 0.5
  const column = Math.max(0, Math.min(columns - 2, Math.floor(across)))
  const row = Math.floor(along)
  const blendAcross = clamp01(across - column)
  const blendAlong = along - row
  const near = rowAt(seed, row) + column * 4
  const far = rowAt(seed, row + 1) + column * 4
  const channel = (offset: number) =>
    (((data[near + offset] ?? 0) * (1 - blendAcross) +
      (data[near + 4 + offset] ?? 0) * blendAcross) *
      (1 - blendAlong) +
      ((data[far + offset] ?? 0) * (1 - blendAcross) +
        (data[far + 4 + offset] ?? 0) * blendAcross) *
        blendAlong) /
    255
  return { water: channel(0), dirt: channel(1), damage: channel(2), patch: channel(3) }
}

export function potholeDepth(wear: RoadWear, seed: number, s: number, distance: number) {
  if (wear !== 'broken') return 0
  const { potholeDepth: depth, potholeEdge } = roadConditionLayout
  return (
    band(roadConditionAt(seed, s, distance).damage, potholeEdge - 0.14, potholeEdge + 0.2) * depth
  )
}

export function puddleLevel(weather: string) {
  return weather === 'storm'
    ? roadConditionLayout.puddleLevel.storm
    : weather === 'rain'
      ? roadConditionLayout.puddleLevel.rain
      : 2
}

export function puddleDepth(weather: string, seed: number, s: number, distance: number) {
  const level = puddleLevel(weather)
  if (level > 1) return 0
  return band(roadConditionAt(seed, s, distance).water, level - 0.03, level + 0.05)
}
