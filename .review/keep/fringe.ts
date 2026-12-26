import sharp from 'sharp'
const root = '/tmp/claude-0/s/918331213951/scratchpad/wt'
for (const [folder, name] of [['scenes/highlands', 'birch-scrub-bare'], ['scenes/fjord', 'birch-bare'], ['trees', 'slender-bare'], ['trees', 'conifer'], ['scenes/forest', 'maple-bare'], ['scenes/forest', 'maple']]) {
  const read = async (path: string) => { const s = sharp(path).ensureAlpha(); const { data, info } = await s.raw().toBuffer({ resolveWithObject: true }); return { data, w: info.width } }
  const a = await read(`${root}/s18/src/assets/${folder}/${name}.webp`), b = await read(`${root}/s23/src/assets/${folder}/${name}.avif`)
  const w = a.w, dist = new Int32Array(w * w).fill(-1); let ring: number[] = []
  for (let i = 0; i < w * w; i++) if (a.data[i * 4 + 3]! > 127) { dist[i] = 0; ring.push(i) }
  const out: string[] = []
  for (let d = 1; d <= 24; d++) {
    const next: number[] = []; const sum = [0, 0, 0, 0]
    for (const i of ring) for (const j of [i - 1, i + 1, i - w, i + w]) if (j >= 0 && j < w * w && dist[j]! < 0) { dist[j] = d; next.push(j); sum[0]! += a.data[j * 4]!; sum[1]! += b.data[j * 4]!; sum[2]! += a.data[j * 4 + 3]!; sum[3]! += b.data[j * 4 + 3]! }
    if ([1, 2, 3, 4, 6, 8, 12, 16, 24].includes(d) && next.length) out.push(`${d}px red ${sum.map((v) => Math.round(v / next.length)).slice(0, 2).join('>')} alpha ${sum.map((v) => Math.round(v / next.length)).slice(2).join('>')}`)
    ring = next
  }
  console.log(name, out.join(' | '))
}
