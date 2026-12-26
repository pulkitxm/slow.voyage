import sharp from 'sharp'
const [a, b, out] = process.argv.slice(2) as string[]
const load = (f: string) => sharp(f).removeAlpha().raw().toBuffer({ resolveWithObject: true })
const [x, y] = await Promise.all([load(a!), load(b!)])
const { width, height } = x.info
let bx = 0, best = -1
const tiles = new Map<string, number>()
for (let p = 0; p < x.data.length; p += 3) { const i = p / 3; const k = `${((i % width) >> 5)},${Math.floor(i / width) >> 5}`; tiles.set(k, (tiles.get(k) ?? 0) + Math.abs((x.data[p]! - y.data[p]!)) + Math.abs(x.data[p + 1]! - y.data[p + 1]!) + Math.abs(x.data[p + 2]! - y.data[p + 2]!)) }
const top = [...tiles].sort((q, r) => r[1] - q[1]).slice(0, 8)
console.log(top.map(([k, v]) => `${k.split(',').map((n) => Number(n) * 32)}:${(v / 3072).toFixed(2)}`).join('  '))
if (out) {
  const [cx, cy] = (process.argv[5] ?? top[0]![0].split(',').map((n) => Number(n) * 32).join(',')).split(',').map(Number) as [number, number]
  const s = Number(process.argv[6] ?? 160)
  const area = { left: Math.max(0, Math.min(width - s, cx - s / 2)), top: Math.max(0, Math.min(height - s, cy - s / 2)), width: s, height: s }
  const crop = (f: string) => sharp(f).removeAlpha().extract(area).resize(640, 640, { kernel: 'nearest' }).png().toBuffer()
  const [p, q] = await Promise.all([crop(a!), crop(b!)])
  await sharp({ create: { width: 1290, height: 640, channels: 3, background: '#fff' } }).composite([{ input: p, left: 0, top: 0 }, { input: q, left: 650, top: 0 }]).png().toFile(out)
}
