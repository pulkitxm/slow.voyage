export function latticeValue(x: number, s: number, seed: number) {
  let value = seed ^ Math.imul(x, 0x9e3779b1) ^ Math.imul(s, 0x85ebca77)
  value = Math.imul(value ^ (value >>> 16), 0x21f0aaad)
  value = Math.imul(value ^ (value >>> 15), 0x735a2d97)
  return ((value ^ (value >>> 15)) >>> 0) / 2147483648 - 1
}

export const fieldGrain = { along: 12000, across: 3000 } as const

export function alongSpan(spacing: number) {
  return fieldGrain.along / Math.max(1, Math.round(fieldGrain.along / spacing))
}

export function acrossSpan(spacing: number) {
  return fieldGrain.across / Math.max(1, Math.round(fieldGrain.across / spacing))
}

export function smoothStep(value: number) {
  return value * value * value * (value * (value * 6 - 15) + 10)
}

export function terrainField(x: number, s: number, seed: number) {
  let height = 0
  for (let layer = 0; layer < terrainScales.length; layer++) {
    const scale = terrainScales[layer] ?? 1000
    const u = x / scale - 0.5,
      v = s / scale - 0.5
    const column = Math.floor(u),
      row = Math.floor(v)
    for (let i = 0; i < 2; i++) {
      for (let j = 0; j < 2; j++) {
        const dx = u - column - i,
          ds = v - row - j
        const radiusSquared = dx * dx + ds * ds
        if (radiusSquared >= 1) continue
        const control = latticeValue(column + i, row + j, seed + layer * 977)
        const shaped = control * Math.abs(control) * (1 - Math.abs(control)) * 4
        height += shaped * (1 - smoothStep(radiusSquared)) * 160 * (scale / 1000)
      }
    }
  }
  return height
}

export function roadCurve(s: number, length: number, seed: number) {
  const span = alongSpan(length)
  const coordinate = s / span
  const cell = Math.floor(coordinate)
  const t = coordinate - cell
  const start = latticeValue(cell, 0, seed),
    end = latticeValue(cell + 1, 0, seed)
  return {
    value: start + (end - start) * smoothStep(t),
    derivative: ((end - start) * 30 * t * t * (t - 1) * (t - 1)) / span,
  }
}
const terrainScales = [1000, 250, 125] as const

export const hillLayout = { span: 600, wander: 0.15, shallow: 0.25, round: 200 } as const
export const hillGrade = 2 / (hillLayout.span * (1 - 2 * hillLayout.wander))
export const swellLayout = { span: 4000 } as const
export const swellGrade = (2 * 1.875) / swellLayout.span

function hillNode(index: number, seed: number) {
  const lift = index % 2 === 0 ? -1 : 1
  return {
    at: (index + 0.5 + latticeValue(index, 1, seed) * hillLayout.wander) * hillLayout.span,
    height: lift * (1 - hillLayout.shallow * (latticeValue(index, 2, seed) * 0.5 + 0.5)),
  }
}

export function roadHills(s: number, seed: number) {
  let index = Math.floor(s / hillLayout.span - 0.5)
  if (s < hillNode(index, seed).at) index--
  else if (s >= hillNode(index + 1, seed).at) index++
  const before = hillNode(index - 1, seed)
  const from = hillNode(index, seed)
  const to = hillNode(index + 1, seed)
  const after = hillNode(index + 2, seed)
  const climb = (to.height - from.height) / (to.at - from.at)
  const half = hillLayout.round / 2
  const leaving = s - from.at < half
  if (!leaving && to.at - s >= half)
    return { value: from.height + climb * (s - from.at), derivative: climb }
  const node = leaving ? from : to
  const arriving = leaving ? (from.height - before.height) / (from.at - before.at) : climb
  const departing = leaving ? climb : (after.height - to.height) / (after.at - to.at)
  const offset = s - node.at
  const bend = (departing - arriving) / hillLayout.round
  return {
    value:
      node.height +
      ((arriving + departing) / 2) * offset +
      (bend / 2) * (offset * offset + half * half),
    derivative: (arriving + departing) / 2 + bend * offset,
  }
}
