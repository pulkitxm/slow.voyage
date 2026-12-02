import type { DialKind, PaletteName } from './gauges'
import type { WheelStyle } from './steering-wheel'
import type { SupercarModel } from './supercars'
import { supercarTrims } from './supercars'
import type { Settings } from './world'

export type CarCockpitVehicle = 'touring' | 'roadster' | 'hatchback' | 'pickup' | 'supercar'

export interface GaugePlacement {
  kind: DialKind
  x: number
  y: number
  radius: number
  legend?: string
  branded?: boolean
}

export interface ReadoutPlacement {
  x: number
  y: number
  height: number
  digits: number
  shows: 'speed' | 'gear'
}

export interface ClusterSpec {
  palette: PaletteName
  width: number
  height: number
  hood: number
  dials: GaugePlacement[]
  readouts?: ReadoutPlacement[]
  bar?: { x: number; y: number; width: number; height: number }
}

export interface CockpitStyle {
  marque: string
  dash: string
  upper: string
  accent: string
  accentFinish: 'wood' | 'metal' | 'carbon' | 'paint'
  pillar: string
  stack: 'screen' | 'radio' | 'switches'
  vents: 'round' | 'slot'
  cluster: ClusterSpec
  centre?: GaugePlacement[]
  wheel: WheelStyle
  wheelDrop: number
  wheelReach: number
  wheelTilt: number
  lipDrop: number
}

const twin = (radius: number, gap: number): GaugePlacement[] => [
  { kind: 'revs', x: -gap, y: 0, radius },
  { kind: 'speed', x: gap, y: 0, radius, branded: true },
]

const touring: CockpitStyle = {
  marque: 'HALDEN',
  dash: '#2a2420',
  upper: '#1e1b19',
  accent: '#5b3119',
  accentFinish: 'wood',
  pillar: '#cfc6b6',
  stack: 'radio',
  vents: 'round',
  cluster: {
    palette: 'classic',
    width: 0.4,
    height: 0.15,
    hood: 0.035,
    dials: [
      { kind: 'temp', x: -0.163, y: -0.012, radius: 0.03 },
      ...twin(0.058, 0.068),
      { kind: 'fuel', x: 0.163, y: -0.012, radius: 0.03 },
    ],
  },
  wheel: {
    radius: 0.195,
    grip: 0.014,
    spokes: 'three',
    rim: '#6a3a1c',
    rimFinish: 'wood',
    spokeFinish: 'metal',
    hub: 'horn',
    badge: { text: 'H', shape: 'wings', enamel: '#173a5e', size: 0.05 },
  },
  wheelDrop: 0.33,
  wheelReach: 0.52,
  wheelTilt: 0.42,
  lipDrop: 0.27,
}

const roadster: CockpitStyle = {
  marque: 'LISCA',
  dash: '#191919',
  upper: '#141414',
  accent: '#000000',
  accentFinish: 'paint',
  pillar: '#c7ccd0',
  stack: 'switches',
  vents: 'round',
  cluster: {
    palette: 'heritage',
    width: 0.3,
    height: 0.13,
    hood: 0.03,
    dials: twin(0.056, 0.068),
  },
  centre: [
    { kind: 'fuel', x: -0.075, y: 0, radius: 0.032 },
    { kind: 'temp', x: 0, y: 0, radius: 0.032 },
    { kind: 'temp', x: 0.075, y: 0, radius: 0.032, legend: 'OIL' },
  ],
  wheel: {
    radius: 0.185,
    grip: 0.012,
    spokes: 'four',
    rim: '#7a4520',
    rimFinish: 'wood',
    spokeFinish: 'metal',
    hub: 'horn',
    badge: { text: 'L', shape: 'roundel', enamel: '#9c1d1d', size: 0.046 },
  },
  wheelDrop: 0.32,
  wheelReach: 0.5,
  wheelTilt: 0.36,
  lipDrop: 0.27,
}

const hatchback: CockpitStyle = {
  marque: 'PICO',
  dash: '#2b2e31',
  upper: '#1f2224',
  accent: '#9aa1a6',
  accentFinish: 'metal',
  pillar: '#8d9094',
  stack: 'screen',
  vents: 'slot',
  cluster: {
    palette: 'modern',
    width: 0.34,
    height: 0.14,
    hood: 0.03,
    dials: twin(0.06, 0.085),
    readouts: [{ x: 0, y: -0.02, height: 0.016, digits: 1, shows: 'gear' }],
  },
  wheel: {
    radius: 0.18,
    grip: 0.016,
    spokes: 'three',
    rim: '#1b1c1e',
    rimFinish: 'leather',
    spokeFinish: 'trim',
    hub: 'airbag',
    badge: { text: 'PICO', shape: 'oval', enamel: '#1d1f22', size: 0.026 },
  },
  wheelDrop: 0.33,
  wheelReach: 0.5,
  wheelTilt: 0.38,
  lipDrop: 0.28,
}

const pickup: CockpitStyle = {
  marque: 'KESTREL',
  dash: '#33302c',
  upper: '#262420',
  accent: '#55524c',
  accentFinish: 'metal',
  pillar: '#77736b',
  stack: 'screen',
  vents: 'slot',
  cluster: {
    palette: 'amber',
    width: 0.38,
    height: 0.15,
    hood: 0.04,
    dials: [
      { kind: 'fuel', x: -0.155, y: 0.025, radius: 0.026 },
      { kind: 'temp', x: -0.155, y: -0.035, radius: 0.026 },
      ...twin(0.058, 0.068),
      { kind: 'temp', x: 0.155, y: 0.025, radius: 0.026, legend: 'OIL' },
      { kind: 'fuel', x: 0.155, y: -0.035, radius: 0.026, legend: 'BAT' },
    ],
  },
  wheel: {
    radius: 0.2,
    grip: 0.019,
    spokes: 'four',
    rim: '#222120',
    rimFinish: 'leather',
    spokeFinish: 'trim',
    hub: 'airbag',
    badge: { text: 'KESTREL', shape: 'wordmark', enamel: '#222', size: 0.016 },
  },
  wheelDrop: 0.35,
  wheelReach: 0.5,
  wheelTilt: 0.5,
  lipDrop: 0.29,
}

const supercarWheel = (letter: string, enamel: string, stripe: string): WheelStyle => ({
  radius: 0.172,
  grip: 0.018,
  spokes: 'sport',
  rim: '#202022',
  rimFinish: 'suede',
  spokeFinish: 'trim',
  hub: 'airbag',
  flatBottom: true,
  stripe,
  paddles: true,
  badge: { text: letter, shape: 'shield', enamel, size: 0.044 },
})

const supercarBase = {
  dash: '#2a2b2e',
  upper: '#202124',
  accent: '#26282b',
  accentFinish: 'carbon',
  pillar: '#3a3b3e',
  stack: 'switches',
  vents: 'round',
  wheelDrop: 0.31,
  wheelReach: 0.5,
  wheelTilt: 0.3,
  lipDrop: 0.22,
} as const

const supercars: Record<SupercarModel, Omit<CockpitStyle, keyof typeof supercarBase>> = {
  classic: {
    marque: supercarTrims.classic.name.toUpperCase(),
    cluster: {
      palette: 'racing',
      width: 0.34,
      height: 0.12,
      hood: 0.03,
      dials: [
        { kind: 'speed', x: -0.085, y: 0, radius: 0.052, branded: true },
        { kind: 'revs', x: 0.085, y: 0, radius: 0.052 },
        { kind: 'temp', x: 0, y: 0.028, radius: 0.024, legend: 'OIL' },
        { kind: 'fuel', x: 0, y: -0.03, radius: 0.024 },
      ],
    },
    wheel: supercarWheel('C', '#d9b21c', '#ffd400'),
  },
  grand: {
    marque: supercarTrims.grand.name.toUpperCase(),
    cluster: {
      palette: 'heritage',
      width: 0.36,
      height: 0.13,
      hood: 0.035,
      dials: [
        { kind: 'temp', x: -0.148, y: 0, radius: 0.028 },
        ...twin(0.056, 0.064),
        { kind: 'fuel', x: 0.148, y: 0, radius: 0.028 },
      ],
    },
    wheel: { ...supercarWheel('A', '#1f4f8f', '#d9d9d9'), spokes: 'three', flatBottom: false },
  },
  longtail: {
    marque: supercarTrims.longtail.name.toUpperCase(),
    cluster: {
      palette: 'modern',
      width: 0.34,
      height: 0.13,
      hood: 0.03,
      dials: [{ kind: 'revs', x: 0, y: 0, radius: 0.064, branded: true }],
      readouts: [
        { x: 0, y: -0.03, height: 0.017, digits: 3, shows: 'speed' },
        { x: -0.12, y: 0, height: 0.03, digits: 1, shows: 'gear' },
      ],
    },
    wheel: supercarWheel('S', '#e8e6df', '#f05a28'),
  },
  track: {
    marque: supercarTrims.track.name.toUpperCase(),
    cluster: {
      palette: 'racing',
      width: 0.3,
      height: 0.11,
      hood: 0.028,
      dials: [],
      bar: { x: 0, y: 0.034, width: 0.24, height: 0.018 },
      readouts: [
        { x: -0.03, y: -0.012, height: 0.036, digits: 3, shows: 'speed' },
        { x: 0.095, y: -0.012, height: 0.04, digits: 1, shows: 'gear' },
      ],
    },
    wheel: supercarWheel('F', '#c8aa66', '#ff2a1a'),
  },
}

export function cockpitStyle(
  vehicle: CarCockpitVehicle,
  settings: Pick<Settings, 'supercarModel'>,
): CockpitStyle {
  if (vehicle === 'supercar') return { ...supercarBase, ...supercars[settings.supercarModel] }
  return { touring, roadster, hatchback, pickup }[vehicle]
}
