import { spawnSync } from 'node:child_process'
import type { EngineSound } from '../src/game/engine-sound'
import { decibels, transform } from './sound-analysis'

export interface Periodicity {
  order: number
  uneven: boolean
}

export function periodicity(sound: Pick<EngineSound, 'cylinders' | 'firing'>): Periodicity {
  const angles = [...sound.firing].map((angle) => ((angle % 720) + 720) % 720).sort((a, b) => a - b)
  for (let order = angles.length; order > 1; order--) {
    if (angles.length % order) continue
    const turn = 720 / order
    const matched = angles.every((angle) =>
      angles.some((other) => Math.abs((((angle + turn) % 720) - other + 720) % 720) < 1),
    )
    if (matched) return { order, uneven: order < sound.cylinders }
  }
  return { order: 1, uneven: sound.cylinders > 1 }
}

export function decodeAudio(path: string, rate: number, from = 0, to = 0) {
  const args = ['-v', 'error', '-ss', String(from)]
  if (to > from) args.push('-t', String(to - from))
  args.push('-i', path, '-ac', '1', '-ar', String(rate), '-f', 'f32le', '-')
  const result = spawnSync('ffmpeg', args, { maxBuffer: 1 << 30 })
  if (result.status !== 0) throw new Error(`ffmpeg could not decode ${path}: ${result.stderr}`)
  const bytes = result.stdout as Buffer
  const copy = new Uint8Array(bytes.byteLength)
  copy.set(bytes)
  return new Float32Array(copy.buffer, 0, Math.floor(copy.byteLength / 4))
}

export function highpass(signal: Float32Array, rate: number, frequency: number) {
  const out = new Float32Array(signal.length)
  if (frequency <= 0) {
    out.set(signal)
    return out
  }
  const w = (2 * Math.PI * frequency) / rate
  const cos = Math.cos(w)
  const alpha = Math.sin(w) / (2 * Math.SQRT1_2)
  const a0 = 1 + alpha
  const b0 = (1 + cos) / 2 / a0
  const b1 = -(1 + cos) / a0
  const a1 = (-2 * cos) / a0
  const a2 = (1 - alpha) / a0
  for (let pass = 0; pass < 2; pass++) {
    let x1 = 0
    let x2 = 0
    let y1 = 0
    let y2 = 0
    const source = pass === 0 ? signal : out
    for (let i = 0; i < signal.length; i++) {
      const x = source[i] as number
      const y = b0 * x + b1 * x1 + b0 * x2 - a1 * y1 - a2 * y2
      x2 = x1
      x1 = x
      y2 = y1
      y1 = y
      out[i] = y
    }
  }
  return out
}

export interface Spectrum {
  power: Float64Array
  rate: number
  size: number
}

export function welch(signal: Float32Array, rate: number, size = 1 << 16): Spectrum {
  const power = new Float64Array(size / 2)
  const hop = size / 2
  let segments = 0
  const real = new Float64Array(size)
  const imaginary = new Float64Array(size)
  const windowPower = 0.375 * size
  const starts: number[] = []
  if (signal.length <= size) starts.push(0)
  else for (let start = 0; start + size <= signal.length; start += hop) starts.push(start)
  for (const start of starts) {
    for (let i = 0; i < size; i++) {
      const window = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (size - 1))
      real[i] = (signal[start + i] ?? 0) * window
      imaginary[i] = 0
    }
    transform(real, imaginary)
    for (let i = 0; i < size / 2; i++)
      power[i] =
        (power[i] as number) +
        ((real[i] as number) ** 2 + (imaginary[i] as number) ** 2) / windowPower
    segments++
  }
  for (let i = 0; i < power.length; i++) power[i] = (power[i] as number) / Math.max(1, segments)
  return { power, rate, size }
}

function binOf(spectrum: Spectrum, frequency: number) {
  return (frequency * spectrum.size) / spectrum.rate
}

export function lineLevel(spectrum: Spectrum, frequency: number, spread = 0.012) {
  const centre = binOf(spectrum, frequency)
  const reach = Math.max(1.5, centre * spread)
  const from = Math.max(1, Math.floor(centre - reach))
  const to = Math.min(spectrum.power.length - 1, Math.ceil(centre + reach))
  let best = 0
  for (let bin = from; bin <= to; bin++) best = Math.max(best, spectrum.power[bin] as number)
  return best
}

function bandPower(spectrum: Spectrum, low: number, high: number) {
  const from = Math.max(1, Math.ceil(binOf(spectrum, low)))
  const to = Math.min(spectrum.power.length - 1, Math.floor(binOf(spectrum, high)))
  let sum = 0
  for (let bin = from; bin <= to; bin++) sum += spectrum.power[bin] as number
  return sum
}

export function cycleRate(sound: Pick<EngineSound, 'cylinders' | 'firing'>, rpm: number) {
  return (rpm / 120) * periodicity(sound).order
}

export function firingRate(sound: Pick<EngineSound, 'cylinders'>, rpm: number) {
  return (rpm / 60) * (sound.cylinders / 2)
}

function spectralContrast(spectrum: Spectrum, base: number, floor: number) {
  let score = 0
  let weight = 0
  for (let k = 1; k <= 64; k++) {
    const frequency = base * k
    if (frequency > 1500) break
    if (frequency < floor) continue
    const on = Math.log10(lineLevel(spectrum, frequency, 0.004) + 1e-20)
    const off = Math.log10(lineLevel(spectrum, frequency + base / 2, 0.004) + 1e-20)
    score += on - off
    weight++
  }
  return weight ? score / weight : 0
}

function envelopeCorrelation(
  signal: Float32Array,
  rate: number,
  shortest: number,
  longest: number,
) {
  const hop = Math.max(0.00025, Math.min(0.001, shortest / 12))
  const env = envelope(signal, rate, hop * 4, hop)
  const values = env.values
  let mean = 0
  for (const value of values) mean += value
  mean /= Math.max(1, values.length)
  const centred = Float64Array.from(values, (value) => value - mean)
  let zero = 0
  for (const value of centred) zero += value * value
  const from = Math.max(1, Math.floor(shortest * env.rate))
  const to = Math.min(centred.length - 1, Math.ceil(longest * env.rate))
  const lags: { seconds: number; r: number }[] = []
  for (let lag = from; lag <= to; lag++) {
    let sum = 0
    for (let i = 0; i + lag < centred.length; i++)
      sum += (centred[i] as number) * (centred[i + lag] as number)
    lags.push({ seconds: lag / env.rate, r: sum / Math.max(1e-20, zero) })
  }
  return lags
}

export function estimateRpm(
  signal: Float32Array,
  rate: number,
  sound: Pick<EngineSound, 'cylinders' | 'firing'>,
  lowest: number,
  highest: number,
  floor = 30,
) {
  const order = periodicity(sound).order
  const toBase = (rpm: number) => (rpm / 120) * order
  const lags = envelopeCorrelation(signal, rate, 1 / toBase(highest), 1 / toBase(lowest))
  const peaks = lags.filter(
    (entry, index) =>
      index > 0 &&
      index < lags.length - 1 &&
      entry.r > (lags[index - 1]?.r ?? 0) &&
      entry.r >= (lags[index + 1]?.r ?? 0),
  )
  const strongest = Math.max(0, ...peaks.map((entry) => entry.r))
  const chosen = peaks.find((entry) => entry.r >= Math.max(0.25, strongest * 0.8))
  const spectrum = welch(signal, rate, signal.length >= 1 << 16 ? 1 << 16 : 1 << 15)
  const centre = chosen ? 1 / chosen.seconds : Math.sqrt(toBase(lowest) * toBase(highest))
  const span = chosen ? 1.06 : Math.sqrt(toBase(highest) / toBase(lowest))
  let best = { base: centre, score: Number.NEGATIVE_INFINITY }
  for (let base = centre / span; base <= centre * span; base *= 1.0008) {
    const score = spectralContrast(spectrum, base, floor)
    if (score > best.score) best = { base, score }
  }
  return {
    rpm: (best.base * 120) / order,
    confidence: best.score,
    correlation: chosen?.r ?? 0,
  }
}

export function envelope(signal: Float32Array, rate: number, window = 0.002, hop = 0.0005) {
  const size = Math.max(1, Math.round(window * rate))
  const step = Math.max(1, Math.round(hop * rate))
  const count = Math.max(0, Math.floor((signal.length - size) / step))
  const out = new Float32Array(count)
  for (let index = 0; index < count; index++) {
    let sum = 0
    const start = index * step
    for (let i = start; i < start + size; i++) sum += (signal[i] as number) ** 2
    out[index] = Math.sqrt(sum / size)
  }
  return { values: out, rate: rate / step }
}

function median(values: number[]) {
  if (!values.length) return 0
  const sorted = [...values].sort((a, b) => a - b)
  return sorted[Math.floor(sorted.length / 2)] as number
}

export const thirdOctaves = Array.from({ length: 29 }, (_, index) =>
  Math.round(25 * 2 ** (index / 3)),
)

function aWeight(frequency: number) {
  const f2 = frequency * frequency
  const numerator = 12194 ** 2 * f2 * f2
  const denominator =
    (f2 + 20.6 ** 2) * Math.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2)
  return 20 * Math.log10(numerator / denominator) + 2
}

export interface VoiceMetrics {
  rpm: number
  firingRate: number
  cycleRate: number
  harmonics: number[]
  bands: { centre: number; level: number }[]
  centroid: number
  modulationDepth: number
  pulseDecay: number
  ringing: number
  noiseToTone: number
  rms: number
  peak: number
  crest: number
  loudnessA: number
}

export function measureVoice(
  signal: Float32Array,
  rate: number,
  sound: Pick<EngineSound, 'cylinders' | 'firing'>,
  rpm: number,
  floor = 30,
): VoiceMetrics {
  const spectrum = welch(signal, rate)
  const firing = firingRate(sound, rpm)
  const base = cycleRate(sound, rpm)
  const levels: number[] = []
  for (let k = 1; k <= 12; k++) levels.push(decibels(Math.sqrt(lineLevel(spectrum, firing * k))))
  const loudest = Math.max(...levels.filter((_, index) => firing * (index + 1) >= floor))
  const harmonics = levels.map((level, index) =>
    firing * (index + 1) < floor ? Number.NaN : Math.max(-60, level - loudest),
  )
  const total = bandPower(spectrum, 20, Math.min(18000, rate / 2 - 1))
  const bands = thirdOctaves.map((centre) => {
    const power = bandPower(spectrum, centre / 2 ** (1 / 6), centre * 2 ** (1 / 6))
    return { centre, level: Math.max(-80, 10 * Math.log10(power / total + 1e-30)) }
  })
  let weighted = 0
  let magnitude = 0
  for (let bin = Math.ceil(binOf(spectrum, 20)); bin < binOf(spectrum, 16000); bin++) {
    const amplitude = Math.sqrt(spectrum.power[bin] as number)
    weighted += amplitude * ((bin * rate) / spectrum.size)
    magnitude += amplitude
  }
  const centroid = weighted / Math.max(1e-20, magnitude)

  let tone = 0
  let rest = 0
  const lowBin = Math.ceil(binOf(spectrum, Math.max(floor, 20)))
  const highBin = Math.floor(binOf(spectrum, 6000))
  const reach = Math.max(2, binOf(spectrum, base) * 0.15)
  for (let bin = lowBin; bin <= highBin; bin++) {
    const position = binOf(spectrum, base)
    const nearest = Math.round(bin / position) * position
    const power = spectrum.power[bin] as number
    if (Math.abs(bin - nearest) <= Math.min(reach, position * 0.25)) tone += power
    else rest += power
  }
  const noiseToTone = 10 * Math.log10((rest + 1e-30) / (tone + 1e-30))

  const env = envelope(signal, rate)
  const cycleSamples = Math.max(2, Math.round(env.rate / (rpm / 120)))
  const depths: number[] = []
  for (let start = 0; start + cycleSamples <= env.values.length; start += cycleSamples) {
    let high = 0
    let low = Number.POSITIVE_INFINITY
    for (let i = start; i < start + cycleSamples; i++) {
      const value = env.values[i] as number
      high = Math.max(high, value)
      low = Math.min(low, value)
    }
    depths.push(decibels(high) - decibels(Math.max(low, high * 1e-4)))
  }
  const gap = Math.max(2, Math.round((env.rate / firing) * 0.55))
  const peaks: number[] = []
  for (let i = 1; i < env.values.length - 1; i++) {
    const value = env.values[i] as number
    let top = true
    for (let k = Math.max(0, i - gap); k <= Math.min(env.values.length - 1, i + gap); k++)
      if ((env.values[k] as number) > value) {
        top = false
        break
      }
    if (top) peaks.push(i)
  }
  const decays: number[] = []
  let rings = 0
  for (let index = 0; index + 1 < peaks.length; index++) {
    const from = peaks[index] as number
    const to = peaks[index + 1] as number
    const top = decibels(env.values[from] as number)
    let reached = -1
    for (let i = from; i < to; i++)
      if (decibels(env.values[i] as number) < top - 20) {
        reached = i
        break
      }
    if (reached < 0) rings++
    else decays.push(((reached - from) / env.rate) * 1000)
  }
  let squares = 0
  let peak = 0
  for (const value of signal) {
    squares += value * value
    peak = Math.max(peak, Math.abs(value))
  }
  const rms = Math.sqrt(squares / Math.max(1, signal.length))
  let aPower = 0
  for (const centre of thirdOctaves) {
    const power = bandPower(spectrum, centre / 2 ** (1 / 6), centre * 2 ** (1 / 6))
    aPower += power * 10 ** (aWeight(centre) / 10)
  }
  const scale = (rms * rms) / Math.max(1e-30, total)
  return {
    rpm,
    firingRate: firing,
    cycleRate: rpm / 120,
    harmonics,
    bands,
    centroid,
    modulationDepth: median(depths),
    pulseDecay: median(decays),
    ringing: peaks.length > 1 ? rings / (peaks.length - 1) : 0,
    noiseToTone,
    rms: decibels(rms),
    peak: decibels(peak),
    crest: decibels(peak) - decibels(rms),
    loudnessA: 10 * Math.log10(aPower * scale + 1e-30),
  }
}

export function compareVoices(real: VoiceMetrics, synth: VoiceMetrics, low = 40, high = 10000) {
  const harmonicDiffs = real.harmonics
    .map((level, index) => level - (synth.harmonics[index] as number))
    .filter((value) => Number.isFinite(value))
  const bandDiffs = real.bands
    .map((band, index) => ({ band, other: synth.bands[index] }))
    .filter(({ band }) => band.centre >= low && band.centre <= high)
    .map(({ band, other }) => band.level - (other?.level ?? 0))
  const rmsOf = (values: number[]) =>
    Math.sqrt(values.reduce((sum, value) => sum + value * value, 0) / Math.max(1, values.length))
  const harmonicError = rmsOf(harmonicDiffs)
  const bandError = rmsOf(bandDiffs)
  const centroidOctaves = Math.log2(synth.centroid / Math.max(1, real.centroid))
  const depthDiff = synth.modulationDepth - real.modulationDepth
  const decayRatio = Math.log2(Math.max(0.1, synth.pulseDecay) / Math.max(0.1, real.pulseDecay))
  const noiseDiff = synth.noiseToTone - real.noiseToTone
  const crestDiff = synth.crest - real.crest
  const score =
    harmonicError +
    bandError +
    Math.abs(centroidOctaves) * 8 +
    Math.abs(depthDiff) * 0.25 +
    Math.abs(decayRatio) * 3 +
    Math.abs(noiseDiff) * 0.3 +
    Math.abs(crestDiff) * 0.3
  return {
    harmonicError,
    bandError,
    centroidOctaves,
    depthDiff,
    decayRatio,
    noiseDiff,
    crestDiff,
    score,
  }
}
