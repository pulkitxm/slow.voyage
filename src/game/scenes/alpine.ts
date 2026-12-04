import alpenroseUrl from '../../assets/scenes/alpine/alpenrose.glb?url'
import arveUrl from '../../assets/scenes/alpine/arve.glb?url'
import barnUrl from '../../assets/scenes/alpine/barn.glb?url'
import chaletUrl from '../../assets/scenes/alpine/chalet.glb?url'
import churchUrl from '../../assets/scenes/alpine/church.glb?url'
import flowersUrl from '../../assets/scenes/alpine/flowers.glb?url'
import larchUrl from '../../assets/scenes/alpine/larch.webp'
import bareLarchUrl from '../../assets/scenes/alpine/larch-bare.webp'
import blockUrl from '../../assets/scenes/alpine/rock-block.glb?url'
import cragUrl from '../../assets/scenes/alpine/rock-crag.glb?url'
import erraticUrl from '../../assets/scenes/alpine/rock-erratic.glb?url'
import ledgeUrl from '../../assets/scenes/alpine/rock-ledge.glb?url'
import spruceUrl from '../../assets/scenes/alpine/spruce.webp'
import { latticeValue, smoothStep } from '../field'
import type { FieldTones, RoadsideKind, Scene } from './scene'
import { smallBush, stump } from './stock'

const block: RoadsideKind = { url: blockUrl, size: [0.5, 1.4], rock: true, solid: 0.42, rise: 0.44 }
const ledge: RoadsideKind = { url: ledgeUrl, size: [0.7, 1.7], rock: true, solid: 0.42, rise: 0.26 }
const erratic: RoadsideKind = {
  url: erraticUrl,
  size: [1.4, 3.6],
  rock: true,
  solid: 0.42,
  rise: 0.57,
}
const crag: RoadsideKind = { url: cragUrl, size: [3.4, 7], rock: true, solid: 0.4, rise: 0.79 }
const meadowGold: RoadsideKind = {
  url: flowersUrl,
  part: 'meadow_gold',
  size: [2.4, 3.6],
  solid: 0,
  glow: 1.35,
}
const meadowViolet: RoadsideKind = {
  url: flowersUrl,
  part: 'meadow_violet',
  size: [2.4, 3.6],
  solid: 0,
  glow: 1.35,
}
const sprigGold: RoadsideKind = { ...meadowGold, part: 'sprig_gold', size: [1.3, 1.9] }
const sprigViolet: RoadsideKind = { ...meadowViolet, part: 'sprig_violet', size: [1.3, 1.9] }
const alpenroseBloom: RoadsideKind = {
  url: alpenroseUrl,
  part: 'alpenrose_bloom',
  size: [1.3, 2.6],
  solid: 0,
  glow: 1.9,
}
const alpenroseGreen: RoadsideKind = {
  url: alpenroseUrl,
  part: 'alpenrose_green',
  size: [1.3, 2.6],
  solid: 0,
  glow: 1.9,
}
const arve: RoadsideKind = { url: arveUrl, size: [3.2, 5.4], solid: 0.05, rise: 1.52, glow: 2.4 }
const barn: RoadsideKind = { url: barnUrl, size: [5.6, 7], solid: 0.4, rise: 0.65, glow: 1.6 }
const chalet: RoadsideKind = {
  url: chaletUrl,
  size: [10.5, 12.5],
  solid: 0.4,
  rise: 0.67,
  glow: 1.6,
}
const church: RoadsideKind = { url: churchUrl, size: [16, 19], solid: 0.3, rise: 1.54, glow: 1.5 }

const limestone = { rock: '#656c72', soil: '#6d695c', gravel: '#b6b5ab' }
const meadow: FieldTones = {
  dry: '#b3b98a',
  dryness: 0.2,
  shade: [0.74, 0.88, 0.62],
  ...limestone,
}

const share = (value: number) => smoothStep(Math.min(1, Math.max(0, value)))

function wave(x: number, s: number, scale: number, seed: number) {
  const u = x / scale
  const v = s / scale
  const column = Math.floor(u)
  const row = Math.floor(v)
  const tx = smoothStep(u - column)
  const ts = smoothStep(v - row)
  const near = latticeValue(column, row, seed) * (1 - tx) + latticeValue(column + 1, row, seed) * tx
  const far =
    latticeValue(column, row + 1, seed) * (1 - tx) + latticeValue(column + 1, row + 1, seed) * tx
  return near * (1 - ts) + far * ts
}

const massif = {
  from: 110,
  over: 330,
  foot: 25,
  shoulder: 115,
  ridge: 80,
  horn: 240,
  cell: 340,
  spread: 0.7,
  sharp: 2,
  arete: 0.3,
  rugged: 140,
  craggy: 90,
  rough: 150,
  jag: [260, 120],
} as const

function horns(x: number, s: number, seed: number) {
  const u = x / massif.cell
  const v = s / massif.cell
  const column = Math.floor(u)
  const row = Math.floor(v)
  let top = 0
  for (let across = -1; across <= 1; across++)
    for (let along = -1; along <= 1; along++) {
      const c = column + across
      const r = row + along
      const lift = latticeValue(c, r, seed + 31)
      if (lift < -0.4) continue
      const du = u - (c + 0.5 + latticeValue(c, r, seed + 41) * 0.3)
      const dv = v - (r + 0.5 + latticeValue(c, r, seed + 53) * 0.3)
      const turn = latticeValue(c, r, seed + 67) * Math.PI
      const reach = massif.spread * (1 + massif.arete * Math.cos(3 * Math.atan2(dv, du) + turn))
      const fall = 1 - Math.hypot(du, dv) / reach
      if (fall > 0) top = Math.max(top, (0.6 + 0.4 * lift) * fall ** massif.sharp)
    }
  return top
}

export const alpine: Scene = {
  title: 'Alpine Pass',
  subtitle: 'A little closer to the clouds.',
  swatch: 'linear-gradient(180deg, #a9c6e4 0 30%, #e6ebee 31% 44%, #9aa39c 45% 55%, #5f8f3a 56%)',
  road: [100, 14, 14],
  relief: 2.4,
  terrace: 0,
  passSpacing: 6000,
  coast: 'none',
  sand: false,
  shore: true,
  snowLine: 155,
  treeLine: 205,
  woodland: { threshold: -0.26, evergreen: 0.82, start: 60 },
  roadside: { trees: 30, shrubs: 48, conifers: 0.5, narrow: 0.3 },
  grass: 10000,
  ground: { base: '#5f8a3c', light: '#93b656' },
  field: meadow,
  seasons: {
    autumn: {
      ground: { base: '#5f7a3c', light: '#93a052' },
      field: { ...meadow, dry: '#b49a58', dryness: 0.3, shade: [0.78, 0.84, 0.6] },
    },
    winter: {
      ground: { base: '#dbe3e6', light: '#f3f6f5' },
      field: {
        dry: '#dfe6e7',
        dryness: 0.08,
        shade: [0.86, 0.92, 0.98],
        rock: '#878d90',
        soil: '#a4aaa6',
        gravel: '#c6cdcd',
      },
    },
  },
  reflection: '#4c6a3a',
  foliage: null,
  map: { low: [84, 126, 60], high: [142, 172, 92] },
  falls: 7,
  palms: 0,
  kinds: {
    block,
    ledge,
    erratic,
    crag,
    stump,
    smallBush,
    meadowGold,
    meadowViolet,
    sprigGold,
    sprigViolet,
    alpenroseBloom,
    alpenroseGreen,
    arve,
    barn,
    chalet,
    church,
  },
  rocks: { count: 7, large: 'erratic', small: ['block', 'ledge'] },
  flora: [
    {
      kinds: ['alpenroseGreen', 'alpenroseGreen', 'smallBush', 'stump'],
      count: 6,
      band: [9, 44],
      bias: 1.6,
      slope: 0.5,
    },
    {
      kinds: ['meadowGold', 'meadowGold', 'meadowGold', 'meadowViolet'],
      count: 44,
      band: [5.5, 46],
      bias: 1.3,
      slope: 0.14,
      altitude: [0, 110],
      seasons: ['summer'],
    },
    {
      kinds: ['meadowViolet', 'meadowViolet', 'meadowGold'],
      count: 30,
      band: [5.5, 46],
      bias: 1.3,
      slope: 0.14,
      altitude: [104, 400],
      seasons: ['summer'],
    },
    {
      kinds: ['sprigGold', 'sprigGold', 'sprigViolet'],
      count: 100,
      band: [5.5, 46],
      bias: 1.3,
      slope: 0.3,
      altitude: [0, 110],
      seasons: ['summer'],
    },
    {
      kinds: ['sprigViolet', 'sprigViolet', 'sprigGold'],
      count: 70,
      band: [5.5, 46],
      bias: 1.3,
      slope: 0.3,
      altitude: [104, 400],
      seasons: ['summer'],
    },
    {
      kinds: ['meadowViolet', 'sprigViolet'],
      count: 10,
      band: [5.5, 46],
      bias: 1.3,
      slope: 0.14,
      seasons: ['autumn'],
    },
    {
      kinds: ['alpenroseBloom'],
      count: 6,
      band: [8, 46],
      bias: 1.4,
      slope: 0.45,
      altitude: [98, 400],
      seasons: ['summer'],
    },
    {
      kinds: ['arve'],
      count: 3,
      band: [13, 46],
      bias: 1,
      slope: 0.7,
      altitude: [110, 400],
      far: { share: 0.1, levels: 2 },
    },
    {
      kinds: ['barn'],
      count: 1,
      band: [15, 46],
      bias: 1,
      slope: 0.12,
      altitude: [0, 150],
      far: { share: 0.3, levels: 2 },
    },
    {
      kinds: ['chalet'],
      count: 0.4,
      band: [20, 46],
      bias: 1,
      slope: 0.08,
      altitude: [0, 128],
      far: { share: 0.08, levels: 2 },
    },
    {
      kinds: ['church'],
      count: 0.1,
      band: [26, 46],
      bias: 1,
      slope: 0.06,
      altitude: [0, 120],
      far: { share: 0.008, levels: 2 },
    },
    {
      kinds: ['block', 'block', 'ledge'],
      count: 8,
      band: [12, 46],
      bias: 1,
      slope: 0.6,
      altitude: [112, 400],
    },
    {
      kinds: ['crag'],
      count: 1,
      band: [20, 46],
      bias: 1,
      slope: 0.6,
      altitude: [116, 400],
      far: { share: 0.05, levels: 2 },
    },
  ],
  trees: {
    conifer: { leafed: spruceUrl },
    slender: { leafed: larchUrl, bare: bareLarchUrl },
  },
  air: {
    fog: 0.15,
    haze: '#f2f6ff',
    sky: '#cfe0ff',
    sun: '#fff9ee',
    sunlight: 1.1,
    ambient: 0.94,
  },
  landform: (relief, x, s, distance, seed) => {
    const away = share((Math.abs(distance) - massif.from) / massif.over)
    if (away === 0 || relief <= 0) return relief
    const lift = away * share((relief - massif.foot) / massif.shoulder)
    if (lift === 0) return relief
    const range = share(wave(x, s, 900, seed + 311) * 0.9 + 0.4)
    const ridge = 1 - Math.abs(wave(x, s, 420, seed + 733))
    const coarse = (1 - Math.abs(wave(x, s, massif.jag[0], seed + 947))) ** 2.5
    const fine = (1 - Math.abs(wave(x, s, massif.jag[1], seed + 829))) ** 2.5
    const rugged = share((relief - massif.craggy) / massif.rough) * massif.rugged
    return (
      relief +
      lift *
        range *
        (ridge * ridge * massif.ridge +
          horns(x, s, seed) * massif.horn +
          (coarse * 0.65 + fine * 0.35) * rugged)
    )
  },
  herds: { species: ['cow', 'cow', 'goat', 'cow', 'deer'], ceiling: 150 },
  landmarks: ['cabin', 'cairn', 'mast', 'lookout'],
  dust: '#aca69a',
  grime: '#8d877b',
  mud: '#433e36',
  damp: 0.1,
  sound: { climate: 'temperate', snowUnderfoot: true },
}
