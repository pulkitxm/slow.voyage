type K = Map<number, number>
const add = (k: K, i: number, w: number) => k.set(i, (k.get(i) ?? 0) + w)
const bil = (p: number, w: number, k: K) => { const l = Math.floor(p - 0.5), f = p - 0.5 - l; add(k, l, w * (1 - f)); add(k, l + 1, w * f) }
const T = (x: number, a = 0.577) => { const k: K = new Map(); bil((x + 0.5) / 2 - a, 0.5, k); bil((x + 0.5) / 2 + a, 0.5, k); return k }
const nest = (x: number, depth: number): K => { let k = T(x); for (let d = 1; d < depth; d++) { const n: K = new Map(); for (const [i, w] of k) for (const [j, v] of T(i)) add(n, j, w * v); k = n } return k }
for (const depth of [2, 3]) {
  const scale = 2 ** depth
  const phases = Array.from({ length: scale }, (_, i) => i + 64 * scale)
  const exact = phases.map((x) => nest(x, depth))
  const err = (name: string, f: (p: number) => K) => { let worst = 0, sum = 0; phases.forEach((x, i) => { const c = f((x + 0.5) / scale); const keys = new Set([...c.keys(), ...(exact[i] as K).keys()]); for (const k of keys) { const e = Math.abs((c.get(k) ?? 0) - ((exact[i] as K).get(k) ?? 0)); worst = Math.max(worst, e); sum += e } }); console.log(depth, name, worst.toFixed(4), (sum / scale).toFixed(4)) }
  console.log([...(exact[0] as K)].map(([i, w]) => [i - 64, +w.toFixed(4)]).join(' | '))
  for (const a of [0.6, 0.65, 0.677, 0.7, 0.72, 0.75]) err('two ' + a, (p) => { const k: K = new Map(); bil(p - a, 0.5, k); bil(p + a, 0.5, k); return k })
  for (const s of [0.6, 0.65, 0.7, 0.75, 0.8]) err('gauss4 v' + s, (p) => { const k: K = new Map(); const l = Math.floor(p - 0.5) - 1; let t = 0; for (let i = 0; i < 4; i++) { const d = l + i + 0.5 - p; const w = Math.exp(-d * d / 2 / s); k.set(l + i, w); t += w } for (const [i, w] of k) k.set(i, w / t); return k })
  for (const [m, a] of [[0.3, 0.9], [0.35, 1], [0.4, 1], [0.35, 0.95], [0.45, 1.05]] as const) err(`three ${m} ${a}`, (p) => { const k: K = new Map(); bil(p, m, k); bil(p - a, (1 - m) / 2, k); bil(p + a, (1 - m) / 2, k); return k })
  err('cut4 exact', (p) => { const e = exact[phases.findIndex((x) => Math.abs((x + 0.5) / scale - p) < 1e-9)] as K; const l = Math.floor(p - 0.5) - 1; const k: K = new Map(); let t = 0; for (let i = 0; i < 4; i++) { const w = e.get(l + i) ?? 0; k.set(l + i, w); t += w } for (const [i, w] of k) k.set(i, w / t); return k })
}
console.log('fit')
for (const depth of [1, 2, 3]) {
  const scale = 2 ** depth
  const rows: number[][] = []
  for (let i = 0; i < scale; i++) {
    const x = i + 64 * scale, p = (x + 0.5) / scale, l = Math.floor(p - 0.5) - 1, f = p - 0.5 - Math.floor(p - 0.5)
    const e = nest(x, depth)
    rows.push([f, ...[0, 1, 2, 3].map((j) => e.get(l + j) ?? 0), [...e].filter(([k]) => k < l || k > l + 3).reduce((s, [, w]) => s + w, 0)])
  }
  rows.sort((a, b) => (a[0] as number) - (b[0] as number))
  for (const r of rows) console.log(depth, r.map((v) => v.toFixed(5)).join(' '))
}
