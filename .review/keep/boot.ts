import { chromium } from 'playwright-core'
const [name, landscape, seed, km, daylight, camera, weather, quality, frames] = process.argv.slice(2) as string[]
const browser = await chromium.connectOverCDP('http://127.0.0.1:9333')
const context = browser.contexts()[0]!
const page = await context.newPage()
await page.setViewportSize({ width: 640, height: 370 })
page.setDefaultTimeout(1200000)
page.on('pageerror', (e) => console.log('page error', e.message))
const opened = Date.UTC(2026, 5, 1)
await page.clock.install({ time: opened })
await page.clock.pauseAt(opened + 1000)
await page.addInitScript(() => {
  const read = WebGL2RenderingContext.prototype.getParameter
  WebGL2RenderingContext.prototype.getParameter = function (n: number) { return n === 0x9246 ? 'Reference renderer' : read.call(this, n) }
  let state = 7
  Math.random = () => { state = (state * 1103515245 + 12345) % 2147483648; return state / 2147483648 }
})
const settings = { quality, season: 'summer', daylight, camera, landscape, seed: Number(seed), volume: 0, weather, traffic: 'off', life: 'none' }
const base = 'http://127.0.0.1:3011/'
const hash = `#${landscape}-${seed}@${km}`
await page.addInitScript((v) => { localStorage.setItem('slow-voyage-settings', JSON.stringify(v)); localStorage.setItem('slow-voyage-quality-chosen', 'yes') }, settings)
await page.goto(`${base}?lab=${name}${hash}`)
const t = performance.now()
const hold = () => page.evaluate(() => {
  const w = window as any
  if (!w.voyage) return false
  if (w.lab) return true
  const draw = w.voyage.drawScene.bind(w.voyage)
  w.lab = { draw, held: true }
  w.voyage.drawScene = () => { if (!w.lab.held) draw() }
  return true
})
for (let i = 0; i < 6000; i++) {
  await page.clock.runFor(100)
  await hold()
  if (await page.locator('.intro .primary-button:not([disabled])').count()) break
  await Bun.sleep(40)
}
console.log(name, 'ready', Math.round((performance.now() - t) / 1000))
await page.locator('.intro .primary-button').click()
await page.keyboard.press('y')
for (let i = 0; i < Number(frames ?? 25); i++) { await page.clock.runFor(1000); await Bun.sleep(60) }
await page.evaluate((n) => { document.title = 'lab-' + n }, name)
const info = await page.evaluate(() => { const v = (window as any).voyage; return { s: v.physics.s, speed: v.physics.speed, cinema: !!v.cinema, ultra: !!v.ultra, blocked: v.cinemaBlocked } })
console.log(name, JSON.stringify(info), Math.round((performance.now() - t) / 1000))
await page.setViewportSize({ width: 2937, height: 1700 })
await page.clock.runFor(200)
console.log(JSON.stringify(await page.evaluate(() => {
  const { voyage, lab } = window as any
  const pipe = voyage.ultra ?? voyage.cinema
  pipe.scale = 1
  voyage.framePace = 0.0167
  lab.draw()
  return [pipe.scene.width, pipe.scene.height, voyage.canvas.width, voyage.canvas.height, pipe.rush]
})), Math.round((performance.now() - t) / 1000))
process.exit(0)
