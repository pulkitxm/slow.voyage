import type { BikeVoice } from '../bike-exhausts'
import type { EngineSound, Mechanics } from '../engine-sound'

const mechanics: Mechanics = {
  tappets: 0.3,
  tappetPitch: 1800,
  chain: 0.8,
  chainTeeth: 21,
  clutch: 0.35,
}

const sound: EngineSound = {
  layout: 'long-stroke single with a slash-cut pipe',
  cylinders: 1,
  firing: [0],
  banks: [0],
  pulse: [0.007, 0.003],
  duration: 0.22,
  imbalance: 0,
  roughness: 0.7,
  lope: 0,
  header: [130, 130],
  tail: [150, 150],
  reflection: [0.3, 0.3],
  damping: 2400,
  body: [
    [118, 1.2, 3],
    [250, 1.6, 12],
    [2000, 2.5, 4],
  ],
  muffler: [1700, 1700],
  rasp: 1.25,
  flow: 1,
  crossover: 1,
  intake: { runner: 260, throat: 470, level: 0.45, hiss: 0.1 },
  valvetrain: 0.3,
  clatter: 0.05,
  whine: 0.2,
  rumble: 0.9,
  turbo: null,
  blowdown: 0.3,
  exhaustOpen: 340,
  crank: 0.2,
  silencer: {
    boom: 118,
    ring: 0.06,
    level: 0.55,
    glide: 0.2,
    chamber: 0,
    echo: 0,
    packing: 0,
    leak: 0,
  },
  mechanics,
  pan: 0.35,
  pops: 0.6,
  volume: 2.4,
}

function louder(volume: number): Partial<EngineSound> {
  const share = sound.volume / volume
  return {
    volume,
    intake: { ...sound.intake, level: sound.intake.level * share },
    valvetrain: sound.valvetrain * share,
    clatter: sound.clatter * share,
    whine: sound.whine * share,
    rumble: sound.rumble * share,
    mechanics: {
      ...mechanics,
      tappets: mechanics.tappets * share,
      chain: mechanics.chain * share,
      clutch: mechanics.clutch * share,
    },
  }
}

export const voice: BikeVoice = {
  sound,
  exhausts: {
    indori: {
      ...louder(5.7),
      muffler: [1400, 1500],
      rasp: 3,
      body: [
        [240, 1.4, 10],
        [450, 1.5, -10],
        [900, 3, 20],
      ],
      silencer: {
        boom: 115,
        ring: 0.05,
        level: 0.6,
        glide: 0.2,
        chamber: 0,
        echo: 0,
        packing: 0,
        leak: 0.03,
      },
    },
    punjab: {
      ...louder(8.9),
      muffler: [2200, 3500],
      rasp: 3,
      body: [
        [140, 2, -6],
        [280, 1.4, 8],
        [520, 1.2, -10],
      ],
      silencer: {
        boom: 66,
        ring: 0.1,
        level: 0.8,
        glide: 0.3,
        chamber: 2400,
        echo: 0.6,
        packing: 0,
        leak: 0.08,
      },
    },
    'short-punjab': {
      ...louder(7.7),
      muffler: [1400, 2400],
      rasp: 6,
      body: [
        [118, 1.2, 3],
        [230, 1.4, 14],
        [1500, 1, -4],
      ],
      silencer: {
        boom: 130,
        ring: 0.04,
        level: 0.8,
        glide: 0.25,
        chamber: 650,
        echo: 0.4,
        packing: 0,
        leak: 0.05,
      },
    },
    'red-rooster': {
      ...louder(5),
      body: [
        [126, 2, 6],
        [250, 1.6, 8],
        [1000, 0.8, -4],
      ],
      silencer: {
        boom: 126,
        ring: 0.06,
        level: 1,
        glide: 0.2,
        chamber: 0,
        echo: 0,
        packing: 7000,
        leak: 0.03,
      },
    },
    'free-flow': {
      ...louder(14.8),
      tail: [75, 75],
      muffler: [700, 1100],
      rasp: 6,
      flow: 1,
      body: [
        [118, 1.2, 4],
        [250, 1.6, 8],
        [550, 1.2, -10],
      ],
      silencer: {
        boom: 110,
        ring: 0.05,
        level: 1.5,
        glide: 0.2,
        chamber: 0,
        echo: 0,
        packing: 0,
        leak: 0.02,
      },
    },
  },
}
