import sharp from 'sharp'
import { basename } from 'node:path'
const root = '/tmp/claude-0/s/918331213951/scratchpad/wt'
const rows: string[] = []
for (const file of new Bun.Glob('src/assets/**/*.webp').scanSync(`${root}/s18`)) {
  const next = `${root}/s23/${file.replace(/webp$/, 'avif')}`
  if (!(await Bun.file(next).exists())) continue
  const read = (path: string) => sharp(path).ensureAlpha().raw().toBuffer({ resolveWithObject: true })
  const [a, b] = await Promise.all([read(`${root}/s18/${file}`), read(next)])
  const same = a.info.width === b.info.width && a.info.height === b.info.height
  const { width, height } = a.info
  const mean = [0, 0, 0, 0]; let error = 0, seen = 0, cover = [0, 0], flips = 0, worst = 0, at = ''
  for (let by = 0; by + 16 <= height; by += 16) for (let bx = 0; bx + 16 <= width; bx += 16) {
    let sum = 0, count = 0
    for (let y = by; y < by + 16; y++) for (let x = bx; x < bx + 16; x++) {
      const i = (y * width + x) * 4
      const pa = a.data[i + 3]!, pb = b.data[i + 3]!
      mean[3]! += pb - pa
      if (pa > 127) cover[0]!++; if (pb > 127) cover[1]!++
      if (pa > 127 !== pb > 127) flips++
      if (pa >= 128) continue
      seen++; count++
      for (let c = 0; c < 3; c++) { const d = b.data[i + c]! - a.data[i + c]!; mean[c]! += d; sum += Math.abs(d) / 3 }
    }
    error += sum
    if (count > 200 && sum / count > worst) { worst = sum / count; at = `${bx},${by}` }
  }
  rows.push(`${basename(file, '.webp').padEnd(22)} ${file.split('/').at(-2)!.padEnd(10)} ${width}x${height} ${same ? '' : 'SIZE DIFFERS'} shift ${mean.slice(0, 3).map((v) => (v / seen).toFixed(2)).join(' ')} error ${(error / seen).toFixed(2)} worst ${worst.toFixed(1)}@${at} cover ${(cover[1]! / cover[0]! * 100).toFixed(2)}% flips ${(flips / (width * height) * 100).toFixed(2)}%`)
}
console.log(rows.sort().join('\n'))
