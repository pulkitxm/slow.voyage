import type { BikeVoice } from '../bike-exhausts'
import type { EngineSound, Silencer } from '../engine-sound'

const silencer: Silencer = {
  boom: 115,
  ring: 0.1,
  level: 2.2,
  glide: 1.2,
  chamber: 0,
  echo: 0,
  packing: 0,
  leak: 0,
}

const sound: EngineSound = {
  layout: 'boxer twin',
  cylinders: 2,
  firing: [0, 360],
  banks: [0, 1],
  pulse: [0.006, 0.02],
  duration: 0.45,
  imbalance: 0.1,
  roughness: 0.45,
  lope: 0.08,
  header: [215, 230],
  tail: [220, 97],
  reflection: [0.08, 0.42],
  damping: 3200,
  body: [
    [60, 0.9, -10],
    [225, 1.6, 9],
    [1440, 1, 0],
  ],
  muffler: [3000, 850],
  rasp: 0.8,
  flow: 0.5,
  crossover: 0.95,
  intake: { runner: 340, throat: 640, level: 0.7, hiss: 0.2 },
  valvetrain: 0.03,
  clatter: 0.04,
  whine: 0.35,
  rumble: 0.35,
  turbo: null,
  blowdown: 0.15,
  exhaustOpen: 300,
  crank: 0.08,
  silencer,
  mechanics: { tappets: 0.33, tappetPitch: 1100, chain: 0, chainTeeth: 40, clutch: 0.1 },
  pan: 0.3,
  pops: 0.4,
  volume: 2.45,
}

const slipOn: Partial<EngineSound> = {
  header: [218, 226],
  reflection: [0.45, 0.42],
  muffler: sound.muffler,
  rasp: sound.rasp,
  flow: sound.flow,
  silencer,
  volume: 2.2,
}

export const voice: BikeVoice = {
  sound,
  exhausts: {
    'slip-on': slipOn,
    'full-system': {
      header: [190, 200],
      tail: [240, 110],
      reflection: [0.3, 0.42],
      body: [
        [60, 0.9, -10],
        [225, 1.6, 6],
        [1440, 1, 0],
      ],
      muffler: [2600, 750],
      rasp: sound.rasp,
      flow: sound.flow,
      silencer: { ...silencer, ring: 0.14, level: 2, packing: 1500 },
      volume: 3.4,
    },
    'free-flow': {
      ...slipOn,
      tail: [255, 400],
      reflection: [0.55, 0.6],
      flow: 1.5,
      roughness: 0.6,
      silencer: { ...silencer, ring: 0.25, level: 1.5, leak: 0.02 },
      volume: 2.3,
    },
  },
}
