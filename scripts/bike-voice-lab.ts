import { mkdir } from 'node:fs/promises'
import { PNG } from 'pngjs'
import { type BikeExhaust, bikeExhausts, bikeVoice, exhaustsFor } from '../src/game/bike-exhausts'
import { type EngineSound, EngineVoice } from '../src/game/engine-sound'
import { type BikeId, bikeIds, bikes } from '../src/game/motorcycles'
import { cameraMix, mixLevels } from '../src/game/sound-design'
import { spectrogram, wave } from './sound-analysis'
import {
  compareVoices,
  decodeAudio,
  estimateRpm,
  highpass,
  measureVoice,
  thirdOctaves,
  type VoiceMetrics,
  welch,
} from './voice-metrics'

const rate = 48000
const argv = process.argv.slice(2)
const option = (name: string) => {
  const at = argv.indexOf(`--${name}`)
  return at < 0 ? undefined : argv[at + 1]
}
const flag = (name: string) => argv.includes(`--${name}`)
const number = (name: string, fallback: number) => {
  const value = option(name)
  return value === undefined ? fallback : Number(value)
}

const bike = (option('bike') ?? argv[0]) as BikeId
if (!bikeIds.includes(bike)) {
  console.error(`usage: bun scripts/bike-voice-lab.ts --bike <id> [--exhaust <id>] [--recording <file> --from <s> --to <s>]
bikes: ${bikeIds.join(' ')}
exhausts: ${bikeExhausts.join(' ')}`)
  process.exit(1)
}
const exhaust = (option('exhaust') ?? 'stock') as BikeExhaust
if (!exhaustsFor(bike).includes(exhaust))
  throw new Error(`${bike} offers ${exhaustsFor(bike).join(', ')}, not ${exhaust}`)
const spec = bikes[bike]
function override(base: EngineSound, assignments: string[]) {
  const copy = structuredClone(base) as unknown as Record<string, unknown>
  for (const assignment of assignments) {
    const split = assignment.indexOf('=')
    if (split < 0) throw new Error(`--set expects path=value, got ${assignment}`)
    const path = assignment.slice(0, split).split('.')
    const value = JSON.parse(assignment.slice(split + 1)) as unknown
    let target = copy
    for (const key of path.slice(0, -1)) {
      if (typeof target[key] !== 'object' || target[key] === null) target[key] = {}
      target = target[key] as Record<string, unknown>
    }
    target[path[path.length - 1] as string] = value
  }
  return copy as unknown as EngineSound
}
const assignments = argv.flatMap((value, index) => (argv[index - 1] === '--set' ? [value] : []))
const sound = assignments.length
  ? override(bikeVoice(bike, exhaust), assignments)
  : bikeVoice(bike, exhaust)
const profile = spec.profile
const recording = option('recording')
const from = number('from', 0)
const to = number('to', recording ? from + 4 : 4)
const cut = number('highpass', 40)
const label = option('label') ?? (recording ? `${from}-${to}` : 'synth')
const out = `${option('out') ?? '.review/bike-lab'}/${bike}-${exhaust}-${label}`
const quiet = flag('json')

function renderSynth(
  rpmAt: (time: number) => number,
  loadAt: (time: number) => number,
  seconds: number,
) {
  const voice = new EngineVoice(rate, number('seed', 1))
  voice.configure(sound)
  voice.steady = flag('steady')
  voice.idle = profile.idle
  voice.redline = profile.redline
  voice.speed = number('speed', 0) / 3.6
  const warm = 0.6
  const total = Math.round((seconds + warm) * rate)
  const left = new Float32Array(total)
  const right = new Float32Array(total)
  const bay = new Float32Array(total)
  const turbo = new Float32Array(total)
  const block = [0, 1, 2, 3].map(() => new Float32Array(128))
  for (let at = 0; at + 128 <= total; at += 128) {
    const time = Math.max(0, at / rate - warm)
    voice.rpm = rpmAt(time)
    voice.load = loadAt(time)
    voice.throttle = option('throttle') === undefined ? voice.load : number('throttle', 0)
    voice.render(
      block[0] as Float32Array,
      block[1] as Float32Array,
      block[2] as Float32Array,
      block[3] as Float32Array,
      128,
    )
    left.set(block[0] as Float32Array, at)
    right.set(block[1] as Float32Array, at)
    bay.set(block[2] as Float32Array, at)
    turbo.set(block[3] as Float32Array, at)
  }
  const heard =
    cameraMix[(option('camera') ?? 'chase') as keyof typeof cameraMix] ?? cameraMix.chase
  const part = option('part') ?? 'all'
  const exhaustGain = part === 'bay' ? 0 : 1
  const bayGain = part === 'exhaust' ? 0 : (heard.bay * mixLevels.intake * 2) / heard.exhaust
  const turboGain =
    part === 'exhaust'
      ? 0
      : (heard.turbo * mixLevels.turbo * 11) / (heard.exhaust * mixLevels.engine)
  const skip = Math.round(warm * rate)
  const length = total - skip
  const mono = new Float32Array(length)
  const stereo = [new Float32Array(length), new Float32Array(length)]
  for (let i = 0; i < length; i++) {
    const extra = (bay[i + skip] as number) * bayGain + (turbo[i + skip] as number) * turboGain
    const l = (left[i + skip] as number) * exhaustGain + extra
    const r = (right[i + skip] as number) * exhaustGain + extra
    ;(stereo[0] as Float32Array)[i] = l
    ;(stereo[1] as Float32Array)[i] = r
    mono[i] = (l + r) / 2
  }
  return { mono, stereo }
}

function trackRpm(signal: Float32Array, lowest: number, highest: number) {
  const step = 0.1
  const span = 0.5
  const points: { time: number; rpm: number }[] = []
  let previous = 0
  for (let start = 0; start + span * rate <= signal.length; start += step * rate) {
    const piece = signal.subarray(start, start + span * rate)
    const low = previous ? Math.max(lowest, previous / 1.25) : lowest
    const high = previous ? Math.min(highest, previous * 1.25) : highest
    const found = estimateRpm(piece, rate, sound, low, high, cut)
    previous = found.rpm
    points.push({ time: start / rate + span / 2, rpm: found.rpm })
  }
  const smooth = points.map((point, index) => {
    const around = points
      .slice(Math.max(0, index - 2), index + 3)
      .map((entry) => entry.rpm)
      .sort((a, b) => a - b)
    return { time: point.time, rpm: around[Math.floor(around.length / 2)] ?? point.rpm }
  })
  return (time: number) => {
    if (!smooth.length) return lowest
    if (time <= (smooth[0] as { time: number }).time) return (smooth[0] as { rpm: number }).rpm
    for (let index = 1; index < smooth.length; index++) {
      const b = smooth[index] as { time: number; rpm: number }
      if (time <= b.time) {
        const a = smooth[index - 1] as { time: number; rpm: number }
        return a.rpm + ((b.rpm - a.rpm) * (time - a.time)) / (b.time - a.time)
      }
    }
    return (smooth[smooth.length - 1] as { rpm: number }).rpm
  }
}

function plotPanel(
  width: number,
  height: number,
  draw: (set: (x: number, y: number, color: readonly number[]) => void) => void,
) {
  const png = new PNG({ width, height })
  for (let i = 0; i < width * height; i++) {
    png.data[i * 4] = 16
    png.data[i * 4 + 1] = 18
    png.data[i * 4 + 2] = 24
    png.data[i * 4 + 3] = 255
  }
  draw((x, y, color) => {
    const px = Math.round(x)
    const py = Math.round(y)
    if (px < 0 || py < 0 || px >= width || py >= height) return
    const at = (py * width + px) * 4
    png.data[at] = color[0] as number
    png.data[at + 1] = color[1] as number
    png.data[at + 2] = color[2] as number
  })
  return png
}

const realColor = [255, 166, 60] as const
const synthColor = [90, 200, 255] as const
const gridColor = [52, 56, 66] as const

function waveformPanel(real: Float32Array | null, synth: Float32Array, cycleSeconds: number) {
  const width = 1100
  const height = 260
  const span = Math.min(Math.round(cycleSeconds * 3 * rate), synth.length)
  const align = (signal: Float32Array) => {
    let best = 0
    let at = 0
    for (let i = 0; i < Math.min(signal.length - span, Math.round(cycleSeconds * rate)); i++)
      if (Math.abs(signal[i] as number) > best) {
        best = Math.abs(signal[i] as number)
        at = i
      }
    const start = Math.max(0, at - Math.round(span * 0.05))
    let peak = 1e-9
    for (let i = start; i < start + span; i++) peak = Math.max(peak, Math.abs(signal[i] ?? 0))
    return { start, peak }
  }
  return plotPanel(width, height, (set) => {
    for (let x = 0; x < width; x++) set(x, height / 2, gridColor)
    const traces: [Float32Array, readonly number[], number][] = [[synth, synthColor, 0]]
    if (real) traces.unshift([real, realColor, 0])
    for (const [signal, color] of traces) {
      const { start, peak } = align(signal)
      let last = height / 2
      for (let x = 0; x < width; x++) {
        const index = start + Math.floor((x / width) * span)
        const y = height / 2 - ((signal[index] ?? 0) / peak) * (height * 0.45)
        for (let yy = Math.min(last, y); yy <= Math.max(last, y); yy++) set(x, yy, color)
        last = y
      }
    }
  })
}

function spectrumPanel(real: Float32Array | null, synth: Float32Array, firing: number) {
  const width = 1100
  const height = 300
  const lowest = 20
  const highest = 16000
  const toX = (frequency: number) =>
    (Math.log(frequency / lowest) / Math.log(highest / lowest)) * width
  const toY = (level: number) => ((0 - level) / 90) * height
  return plotPanel(width, height, (set) => {
    for (const centre of thirdOctaves)
      for (let y = 0; y < height; y += 3) set(toX(centre), y, gridColor)
    for (let level = 0; level >= -90; level -= 10)
      for (let x = 0; x < width; x += 3) set(x, toY(level), gridColor)
    for (let k = 1; k <= 12; k++)
      for (let y = 0; y < height; y += 2) set(toX(firing * k), y, [90, 90, 110])
    const traces: [Float32Array, readonly number[]][] = [[synth, synthColor]]
    if (real) traces.unshift([real, realColor])
    for (const [signal, color] of traces) {
      const spectrum = welch(signal, rate, 1 << 14)
      let top = 1e-30
      for (const value of spectrum.power) top = Math.max(top, value)
      let last = -1
      for (let x = 0; x < width; x++) {
        const frequency = lowest * (highest / lowest) ** (x / width)
        const bin = Math.round((frequency * spectrum.size) / rate)
        let power = 0
        const reach = Math.max(1, Math.round(bin * 0.01))
        for (let b = bin - reach; b <= bin + reach; b++)
          power = Math.max(power, spectrum.power[b] ?? 0)
        const y = toY(10 * Math.log10(power / top + 1e-12))
        if (last >= 0)
          for (let yy = Math.min(last, y); yy <= Math.max(last, y); yy++) set(x, yy, color)
        last = y
      }
    }
  })
}

function stack(panels: PNG[]) {
  const width = Math.max(...panels.map((panel) => panel.width))
  const gap = 6
  const height = panels.reduce((sum, panel) => sum + panel.height, 0) + gap * (panels.length - 1)
  const png = new PNG({ width, height })
  png.data.fill(0)
  let y = 0
  for (const panel of panels) {
    PNG.bitblt(panel, png, 0, 0, panel.width, panel.height, 0, y)
    y += panel.height + gap
  }
  for (let i = 3; i < png.data.length; i += 4) png.data[i] = 255
  return PNG.sync.write(png)
}

function normalise(signal: Float32Array, target: number) {
  let squares = 0
  for (const value of signal) squares += value * value
  const gain = target / Math.max(1e-9, Math.sqrt(squares / Math.max(1, signal.length)))
  return Float32Array.from(signal, (value) => value * gain)
}

const lowest = number('lowest', profile.idle * 0.4)
const highest = number('highest', profile.redline * 1.08)
let real: Float32Array | null = null
let rpm = number('rpm', 0)
let track: ((time: number) => number) | null = null
let estimate = { rpm: 0, confidence: 0, correlation: 0 }
if (recording) {
  real = highpass(decodeAudio(recording, rate, from, to), rate, cut)
  if (!real.length) throw new Error(`no audio in ${recording} between ${from} and ${to} s`)
  const hint = number('hint', 0)
  estimate = estimateRpm(
    real,
    rate,
    sound,
    hint ? hint / 1.3 : lowest,
    hint ? hint * 1.3 : highest,
    cut,
  )
  if (!rpm) rpm = estimate.rpm
  if (flag('track')) track = trackRpm(real, lowest, highest)
}
if (!rpm) rpm = profile.idle
const seconds = real ? real.length / rate : to - from
const idling = rpm < profile.idle * 1.35
const load = number('load', idling ? 0 : 0.5)
const rpmAt = track ?? (() => rpm)
const loadAt = track
  ? (time: number) => {
      const rise = (rpmAt(time + 0.05) - rpmAt(time - 0.05)) / 0.1
      if (rise > 300) return Math.max(load, 0.85)
      if (rise < -300) return 0
      return load
    }
  : () => load
const rendered = renderSynth(rpmAt, loadAt, seconds)
const synth = highpass(rendered.mono, rate, cut)
const synthMetrics = measureVoice(synth, rate, sound, rpm, cut)
const realMetrics: VoiceMetrics | null = real ? measureVoice(real, rate, sound, rpm, cut) : null
const comparison = realMetrics ? compareVoices(realMetrics, synthMetrics, Math.max(cut, 40)) : null

await mkdir(out, { recursive: true })
const level = 0.12
const synthHeard = normalise(synth, level)
const stereoHeard = rendered.stereo.map((channel) => normalise(highpass(channel, rate, cut), level))
await Bun.write(`${out}/synth.wav`, wave(stereoHeard, rate))
const panels: PNG[] = []
if (real) {
  const realHeard = normalise(real, level)
  await Bun.write(`${out}/real.wav`, wave([realHeard], rate))
  const pause = new Float32Array(Math.round(0.4 * rate))
  const ab = new Float32Array(realHeard.length + pause.length + synthHeard.length)
  ab.set(realHeard, 0)
  ab.set(synthHeard, realHeard.length + pause.length)
  await Bun.write(`${out}/ab.wav`, wave([ab], rate))
  panels.push(PNG.sync.read(spectrogram(real, rate, 1100, 300)))
}
panels.push(PNG.sync.read(spectrogram(synth, rate, 1100, 300)))
panels.push(waveformPanel(real, synth, 120 / rpm))
panels.push(spectrumPanel(real, synth, synthMetrics.firingRate))
await Bun.write(`${out}/compare.png`, stack(panels))

const report = {
  bike,
  exhaust,
  recording: recording ?? null,
  window: recording ? [from, to] : null,
  rpm,
  estimate,
  tracked: Boolean(track),
  load,
  highpass: cut,
  real: realMetrics,
  synth: synthMetrics,
  comparison,
}
await Bun.write(`${out}/report.json`, JSON.stringify(report, null, 2))

if (quiet) console.log(JSON.stringify(report))
else {
  const row = (name: string, a: string, b: string) =>
    console.log(`  ${name.padEnd(22)} ${a.padStart(12)} ${b.padStart(12)}`)
  const show = (value: number, digits = 1) => (Number.isFinite(value) ? value.toFixed(digits) : '-')
  console.log(`${spec.maker} ${spec.name}, ${exhaust} exhaust: ${sound.layout}`)
  if (recording)
    console.log(
      `  rpm ${rpm.toFixed(0)} (estimated ${estimate.rpm.toFixed(0)}, contrast ${estimate.confidence.toFixed(2)}, envelope r ${estimate.correlation.toFixed(2)}), load ${load}`,
    )
  else console.log(`  rpm ${rpm.toFixed(0)}, load ${load}`)
  row('', realMetrics ? 'recording' : '', 'synth')
  const metric = (name: string, pick: (m: VoiceMetrics) => number, digits = 1) =>
    row(name, realMetrics ? show(pick(realMetrics), digits) : '', show(pick(synthMetrics), digits))
  metric('firing rate Hz', (m) => m.firingRate, 2)
  for (let k = 0; k < 12; k++) metric(`harmonic ${k + 1} dB`, (m) => m.harmonics[k] as number)
  metric('centroid Hz', (m) => m.centroid, 0)
  metric('modulation depth dB', (m) => m.modulationDepth)
  metric('pulse decay ms', (m) => m.pulseDecay)
  metric('ringing share', (m) => m.ringing, 2)
  metric('noise to tone dB', (m) => m.noiseToTone)
  metric('crest dB', (m) => m.crest)
  metric('rms dBFS', (m) => m.rms)
  metric('A loudness dB', (m) => m.loudnessA)
  const bandLine = (m: VoiceMetrics) =>
    m.bands
      .filter((band) => band.centre >= 40 && band.centre <= 10000)
      .map((band) => show(band.level, 0).padStart(4))
      .join('')
  console.log(
    `  bands Hz        ${thirdOctaves
      .filter((centre) => centre >= 40 && centre <= 10000)
      .map((centre) =>
        String(centre >= 1000 ? `${Math.round(centre / 100) / 10}k` : centre).padStart(4),
      )
      .join('')}`,
  )
  if (realMetrics) console.log(`  recording dB    ${bandLine(realMetrics)}`)
  console.log(`  synth dB        ${bandLine(synthMetrics)}`)
  if (comparison)
    console.log(
      `  difference: harmonics ${show(comparison.harmonicError)} dB, bands ${show(comparison.bandError)} dB, centroid ${show(comparison.centroidOctaves, 2)} oct, depth ${show(comparison.depthDiff)} dB, decay ${show(comparison.decayRatio, 2)} oct, noise ${show(comparison.noiseDiff)} dB, crest ${show(comparison.crestDiff)} dB, score ${show(comparison.score)}`,
    )
  console.log(
    `  wrote ${out}/compare.png, synth.wav${real ? ', real.wav, ab.wav' : ''}, report.json`,
  )
}
