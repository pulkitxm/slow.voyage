import { chromium } from 'playwright-core'
const browser = await chromium.connectOverCDP('http://127.0.0.1:9333')
const pages = browser.contexts().flatMap((c) => c.pages())
const only = process.argv[2] ?? 'lab-'
for (const page of pages) {
  page.setDefaultTimeout(1200000)
  const title = await page.title()
  if (!title.includes(only)) continue
  const t = performance.now()
  await page.setViewportSize({ width: 2937, height: 1700 })
  await page.clock.runFor(200)
  const out = await page.evaluate(() => {
    const { voyage, lab } = window as any
    const pipe = voyage.ultra ?? voyage.cinema
    const renderer = voyage.renderer
    pipe.scale = 1
    voyage.framePace = 0.0167
    lab.draw()
    for (let i = 0; i < 1; i++) { lab.held = false; }
    lab.held = true
    return [pipe.scene.width, pipe.scene.height, voyage.canvas.width, voyage.canvas.height, renderer.getPixelRatio(), pipe.rush]
  })
  console.log(title, JSON.stringify(out), Math.round((performance.now() - t) / 1000))
}
process.exit(0)
