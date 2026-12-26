import { mkdtemp, rm } from 'node:fs/promises'
import { gzipSync } from 'node:zlib'
import { chromium } from 'playwright-core'
import { trees } from './lab'
const types: Record<string, string> = { html: 'text/html; charset=utf-8', js: 'application/javascript; charset=utf-8', css: 'text/css; charset=utf-8', svg: 'image/svg+xml', webmanifest: 'application/manifest+json', json: 'application/json', png: 'image/png', avif: 'image/avif', webp: 'image/webp', woff2: 'font/woff2', glb: 'model/gltf-binary' }
const pack = /\.(html|js|css|json|svg|webmanifest|txt|glb)$/
const cert = '.review/cold-cert'
if (!(await Bun.file(`${cert}.pem`).exists())) Bun.spawnSync(`openssl req -x509 -newkey rsa:2048 -nodes -keyout ${cert}.key -out ${cert}.pem -days 30 -subj /CN=localhost -addext subjectAltName=DNS:localhost`.split(' '))
const zipped = new Map<string, Uint8Array<ArrayBuffer>>()
const [landscape = 'forest', build = '18', weather = 'clear'] = process.argv.slice(2)
const root = `${trees}/s${build}/dist/client`
const missing: string[] = []
const server = Bun.serve({ port: 0, hostname: 'localhost', http2: true, tls: { key: Bun.file(`${cert}.key`), cert: Bun.file(`${cert}.pem`) }, async fetch(request) {
  const path = decodeURIComponent(new URL(request.url).pathname)
  const name = path.endsWith('/') ? `${path}index.html` : path
  const file = Bun.file(`${root}${name}`)
  if (!(await file.exists())) { missing.push(path); return new Response('missing', { status: 404 }) }
  const headers = new Headers({ 'content-type': types[name.split('.').pop() ?? ''] ?? 'application/octet-stream', 'cache-control': 'max-age=600' })
  if (!pack.test(name)) return new Response(file, { headers })
  if (!zipped.has(name)) zipped.set(name, new Uint8Array(gzipSync(new Uint8Array(await file.arrayBuffer()), { level: 6 })))
  headers.set('content-encoding', 'gzip')
  return new Response(zipped.get(name), { headers })
} })
const place = await mkdtemp('.review/visitor-')
const result: Record<string, unknown> = {}
const out = `.review/shots/cold/${landscape}-${weather}`
for (const visit of ['empty', 'full']) {
  const context = await chromium.launchPersistentContext(place, { executablePath: '/opt/pw-browsers/chromium', headless: true, ignoreHTTPSErrors: true, viewport: { width: 960, height: 540 },
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-certificate-errors', '--autoplay-policy=no-user-gesture-required', '--mute-audio'] })
  const page = context.pages()[0] ?? (await context.newPage())
  page.setDefaultTimeout(400000)
  const problems: string[] = []
  page.on('pageerror', (e) => problems.push(e.message))
  page.on('console', (m) => { if (m.type() === 'error') problems.push(m.text().slice(0, 200)) })
  await page.addInitScript(({ landscape, weather }) => {
    localStorage.setItem('slow-voyage-settings', JSON.stringify({ landscape, weather, daylight: 'day', quality: 'high', autodriveMode: 'full', cinematicAutodrive: false }))
    localStorage.setItem('slow-voyage-quality-chosen', 'yes')
    Object.defineProperty(Navigator.prototype, 'hardwareConcurrency', { get: () => 8 })
    Object.defineProperty(Navigator.prototype, 'deviceMemory', { get: () => 8 })
    let seed = 42
    Math.random = () => { seed = (seed + 0x6d2b79f5) | 0; let m = Math.imul(seed ^ (seed >>> 15), 1 | seed); m = (m + Math.imul(m ^ (m >>> 7), 61 | m)) ^ m; return ((m ^ (m >>> 14)) >>> 0) / 4294967296 }
    const read = WebGL2RenderingContext.prototype.getParameter
    WebGL2RenderingContext.prototype.getParameter = function (name: number) { return name === 0x9246 ? 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060)' : read.call(this, name) }
  }, { landscape, weather })
  const client = await context.newCDPSession(page)
  await client.send('Network.enable')
  await client.send('Network.emulateNetworkConditions', { offline: false, latency: 40, downloadThroughput: 2.5e6, uploadThroughput: 625000 })
  const requests = new Map<string, { path: string; start: number; end: number; bytes: number; from: string; failed?: string }>()
  client.on('Network.requestWillBeSent', (e) => { if (e.request.url.startsWith(String(server.url))) requests.set(e.requestId, { path: new URL(e.request.url).pathname, start: e.timestamp, end: 0, bytes: 0, from: 'network' }) })
  client.on('Network.responseReceived', (e) => { const r = requests.get(e.requestId); if (r) { r.from = e.response.fromServiceWorker ? 'worker' : e.response.fromDiskCache ? 'cache' : e.response.fromPrefetchCache ? 'prefetch' : r.from; if (e.response.status >= 400) r.failed = String(e.response.status) } })
  client.on('Network.requestServedFromCache', (e) => { const r = requests.get(e.requestId); if (r) r.from = 'memory' })
  client.on('Network.loadingFinished', (e) => { const r = requests.get(e.requestId); if (r) { r.end = e.timestamp; r.bytes = e.encodedDataLength } })
  client.on('Network.loadingFailed', (e) => { const r = requests.get(e.requestId); if (r) r.failed = e.errorText })
  await page.goto(`${server.url}#${landscape}-42@0.6`, { waitUntil: 'commit' })
  await page.waitForSelector('.intro.is-ready')
  const ready = await page.evaluate(() => performance.now())
  const early = [...requests.values()].length
  await page.screenshot({ path: `${out}-${visit}-ready-${build}.png`, timeout: 400000 })
  await page.evaluate(() => (document.querySelector('.intro .primary-button') as HTMLButtonElement).click())
  await page.waitForSelector('main.is-driving')
  const first = await page.evaluate(() => new Promise<string>((done) => { const v = (window as any).voyage; const draw = v.drawScene; v.drawScene = function (...a: unknown[]) { const r = draw.apply(v, a); v.drawScene = draw; done(v.renderer.domElement.toDataURL('image/png')); return r } }))
  await Bun.write(`${out}-${visit}-first-${build}.png`, Buffer.from(first.slice(22), 'base64'))
  await page.waitForTimeout(visit === 'empty' ? 14000 : 6000)
  await page.screenshot({ path: `${out}-${visit}-later-${build}.png`, timeout: 400000 })
  const zero = Math.min(...[...requests.values()].map((r) => r.start))
  const list = [...requests.values()].map((r) => ({ ...r, start: Math.round((r.start - zero) * 1000), end: r.end ? Math.round((r.end - zero) * 1000) : 0 }))
  result[visit] = { ready: Math.round(ready), early, list, problems: [...new Set(problems)], missing: [...missing] }
  if (visit === 'empty') await page.waitForFunction(() => navigator.serviceWorker.controller, null, { timeout: 30000 }).catch(() => console.log('no worker took over'))
  await context.close()
}
await Bun.write(`${out}-${build}.json`, JSON.stringify(result, null, 1))
server.stop(true)
await rm(place, { recursive: true, force: true })
for (const [visit, r] of Object.entries(result) as [string, any][]) {
  const before = r.list.filter((q: any) => q.start < r.ready && q.path !== '/sw.js')
  const names = r.list.map((q: any) => q.path)
  console.log(`${landscape} ${weather} s${build} ${visit}: ready ${r.ready} ms, requests ${r.list.length}, before ready ${before.length}, kB before ready ${Math.round(before.reduce((s: number, q: any) => s + (q.from === 'network' ? q.bytes : 0), 0) / 1000)}, failed ${JSON.stringify(r.list.filter((q: any) => q.failed))}, twice ${JSON.stringify([...new Set(names.filter((n: string, i: number) => names.indexOf(n) !== i))])}, missing ${JSON.stringify(r.missing)}, problems ${JSON.stringify(r.problems)}`)
}
process.exit(0)
