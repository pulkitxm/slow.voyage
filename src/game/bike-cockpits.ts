import type { PaletteName } from './gauges'
import type { BikeId } from './motorcycles'

export type BikeClocks = 'single' | 'twin' | 'round-screen' | 'screen' | 'tank'
export type BikeBars = 'classic' | 'flat' | 'clipon' | 'adventure' | 'cruiser' | 'drag'

export interface BikeCockpit {
  clocks: BikeClocks
  bars: BikeBars
  palette: PaletteName
  fairing?: boolean
  nacelle?: boolean
}

export interface BarGeometry {
  y: number
  z: number
  half: number
  rise: number
  sweep: number
  finish: 'chrome' | 'black'
  eye: { y: number; z: number; tilt: number }
}

export const barGeometry: Record<BikeBars, BarGeometry> = {
  classic: {
    y: 1.14,
    z: -0.6,
    half: 0.37,
    rise: 0.07,
    sweep: 0.12,
    finish: 'chrome',
    eye: { y: 1.45, z: 0.06, tilt: -0.14 },
  },
  flat: {
    y: 1.12,
    z: -0.62,
    half: 0.39,
    rise: 0.03,
    sweep: 0.06,
    finish: 'black',
    eye: { y: 1.44, z: 0.02, tilt: -0.14 },
  },
  clipon: {
    y: 1.0,
    z: -0.68,
    half: 0.3,
    rise: -0.03,
    sweep: 0.05,
    finish: 'black',
    eye: { y: 1.3, z: -0.14, tilt: -0.1 },
  },
  adventure: {
    y: 1.2,
    z: -0.6,
    half: 0.45,
    rise: 0.06,
    sweep: 0.07,
    finish: 'black',
    eye: { y: 1.55, z: 0.04, tilt: -0.15 },
  },
  cruiser: {
    y: 1.12,
    z: -0.56,
    half: 0.43,
    rise: 0.09,
    sweep: 0.2,
    finish: 'chrome',
    eye: { y: 1.38, z: 0.22, tilt: -0.12 },
  },
  drag: {
    y: 1.06,
    z: -0.62,
    half: 0.4,
    rise: 0.0,
    sweep: 0.03,
    finish: 'black',
    eye: { y: 1.36, z: 0.12, tilt: -0.12 },
  },
}

const classic: BikeCockpit = {
  clocks: 'single',
  bars: 'classic',
  palette: 'heritage',
  nacelle: true,
}

export const bikeCockpits: Record<BikeId, BikeCockpit> = {
  bullet350: classic,
  bullet350ci: classic,
  bullet500: { ...classic, palette: 'classic' },
  classic350: classic,
  goan350: { ...classic, bars: 'cruiser' },
  hunter350: { clocks: 'single', bars: 'flat', palette: 'amber' },
  meteor350: { clocks: 'twin', bars: 'cruiser', palette: 'heritage' },
  scram440: { clocks: 'single', bars: 'adventure', palette: 'amber' },
  himalayan450: { clocks: 'round-screen', bars: 'adventure', palette: 'modern', fairing: true },
  guerrilla450: { clocks: 'round-screen', bars: 'flat', palette: 'modern' },
  interceptor650: { clocks: 'twin', bars: 'classic', palette: 'heritage' },
  continental650: { clocks: 'twin', bars: 'clipon', palette: 'heritage' },
  bear650: { clocks: 'round-screen', bars: 'adventure', palette: 'amber' },
  supermeteor650: { clocks: 'twin', bars: 'cruiser', palette: 'heritage' },
  shotgun650: { clocks: 'twin', bars: 'drag', palette: 'amber' },
  classic650: classic,
  fatboy114: { clocks: 'tank', bars: 'cruiser', palette: 'heritage' },
  panigalev4: { clocks: 'screen', bars: 'clipon', palette: 'racing', fairing: true },
  ninjazx10r: { clocks: 'screen', bars: 'clipon', palette: 'rugged', fairing: true },
  streettriple765: { clocks: 'screen', bars: 'flat', palette: 'modern' },
  r1300gs: { clocks: 'screen', bars: 'adventure', palette: 'modern', fairing: true },
  duke390: { clocks: 'screen', bars: 'flat', palette: 'amber' },
  rx100: { clocks: 'single', bars: 'classic', palette: 'classic' },
  cb350: { clocks: 'single', bars: 'classic', palette: 'heritage', nacelle: true },
}

export function riderEye(bike: BikeId) {
  return barGeometry[bikeCockpits[bike].bars].eye
}
