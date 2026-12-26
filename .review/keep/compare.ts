import { chromium } from 'playwright-core'
import { mkdirSync, writeFileSync } from 'node:fs'
const [dirs, only = 'lab-', out = 'cmp'] = process.argv.slice(2) as string[]
const names = (dirs as string).split(',')
mkdirSync(`.review/${out}`, { recursive: true })
const browser = await chromium.connectOverCDP('http://127.0.0.1:9333')
const pages = browser.contexts().flatMap((c) => c.pages())
for (const page of pages) {
  page.setDefaultTimeout(1200000)
  const title = await page.title()
  if (!title.startsWith('lab-') || !only.split(',').some((o) => title.includes(o))) continue
  const t = performance.now()
  const result = await page.evaluate(async (names) => {
    const { voyage, lab } = window as any
    const renderer = voyage.renderer
    const ultra = !!voyage.ultra
    const main = voyage.ultra ?? voyage.cinema
    const gl = renderer.getContext()
    if (!lab.still) {
      renderer.setPixelRatio(1)
      renderer.setSize(2937, 1700, false)
      main.scale = 1
      lab.draw()
      lab.draw()
      lab.rush = main.rush
      lab.still = { rush: (ultra ? main.lens.rush.value : main.develop.uniforms.rush.value) || Math.min(main.rush, 0.5), keep: {} }
      for (const k of ['previousClip', 'subjectFrame', 'subjectClip', 'bounds', 'wheelFrame', 'hubData', 'spin']) lab.still.keep[k] = main.shutter[k].clone()
      lab.render = renderer.render
      voyage.camera.updateMatrixWorld()
    }
    const { width, height } = main.scene
    const read = async (dir: string) => {
      lab.kinds ??= {}
      if (!lab.kinds[dir]) {
        const code = await import(/* @vite-ignore */ `/.review/${dir}/${ultra ? 'ultra' : 'cinema'}.ts`)
        const pipe = ultra ? new code.UltraPipeline(renderer, voyage.scene, voyage.camera) : new code.CinematicPipeline(renderer)
        lab.kinds[dir] = pipe
      }
      const pipe = lab.kinds[dir]
      const own = pipe.scene
      if (ultra) { pipe.scene = main.scene; pipe.lens && 0 } else pipe.scene = main.scene
      if (ultra) for (const p of [pipe.occlusion, pipe.develop, pipe.smooth]) p.setDepthTexture(main.scene.depthTexture)
      pipe.scale = 1
      if (ultra && !pipe.laidLab) { pipe.laidLab = true; pipe.scene = own; own.setSize(1, 1); pipe.resize(); own.setSize(1,1); pipe.scene = main.scene }
      pipe.air = main.air
      for (const k of ['rush', 'rushEdge', 'lensRain', 'lensTime']) pipe[k] = main[k]
      for (const k of Object.keys(lab.still.keep)) pipe.shutter[k].copy(lab.still.keep[k])
      pipe.shutter.sample = () => lab.still.rush
      for (const k of ['glass', 'size', 'wipe']) { const v = pipe.pane[k].value, m = main.pane[k].value; if (v?.copy) v.copy(m); else pipe.pane[k].value = m }
      pipe.exposure.settled = false
      pipe.frame = 0
      const random = Math.random
      Math.random = () => 0.5
      let passes = 0
      renderer.render = function (s: any, c: any) { if (s === voyage.scene) return; passes++; return lab.render.call(renderer, s, c) }
      pipe.render(voyage.scene, voyage.camera)
      renderer.render = lab.render
      Math.random = random
      const data = new Uint8Array(width * height * 4)
      gl.bindFramebuffer(gl.FRAMEBUFFER, null)
      gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, data)
      renderer.resetState()
      return { data, passes, error: gl.getError() }
    }
    const shots: any[] = []
    for (const dir of names) shots.push(await read(dir))
    const base = shots[0].data
    const report = shots.map(({ data, passes, error }, i) => {
      if (i && data === base) return null
      let sum = 0, over1 = 0, over2 = 0, over4 = 0, worst = 0, bias = 0, light = 0
      const tiles = new Float64Array(Math.ceil(width / 32) * Math.ceil(height / 32))
      for (let p = 0; p < data.length; p += 4) {
        let most = 0
        const pixel = p / 4
        for (let c = 0; c < 3; c++) { const d = data[p + c] - base[p + c]; const a = Math.abs(d); sum += a; bias += d; light += base[p + c]; if (a > most) most = a; tiles[((pixel / width | 0) >> 5) * Math.ceil(width / 32) + ((pixel % width) >> 5)] += d }
        if (most > 1) over1++
        if (most > 2) over2++
        if (most > 4) over4++
        if (most > worst) worst = most
      }
      let tile = 0
      for (const v of tiles) tile = Math.max(tile, Math.abs(v) / 3072)
      const n = width * height
      return { passes, error, mean: +(sum / n / 3).toFixed(4), bias: +(bias / n / 3).toFixed(4), light: +(light / n / 3).toFixed(1), over1: +(over1 / n * 100).toFixed(3), over2: +(over2 / n * 100).toFixed(3), over4: +(over4 / n * 100).toFixed(4), worst, tile: +tile.toFixed(3) }
    })
    const pictures: string[] = []
    const paint = (fill: (i: number, c: number) => number) => {
      const canvas = new OffscreenCanvas(width, height)
      const g = canvas.getContext('2d') as OffscreenCanvasRenderingContext2D
      const image = g.createImageData(width, height)
      for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
        const from = ((height - 1 - y) * width + x) * 4, to = (y * width + x) * 4
        for (let c = 0; c < 3; c++) image.data[to + c] = fill(from, c)
        image.data[to + 3] = 255
      }
      g.putImageData(image, 0, 0)
      return canvas.convertToBlob({ type: 'image/png' }).then((b) => b.arrayBuffer()).then((b) => { const u = new Uint8Array(b); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(s) })
    }
    for (const s of shots) pictures.push(await paint((i, c) => s.data[i + c]))
    return { size: [width, height], report, pictures }
  }, names)
  for (const [i, name] of names.entries()) {
    writeFileSync(`.review/${out}/${title}-${name}.png`, Buffer.from(result.pictures[i] as string, 'base64'))
    console.log(title, name, JSON.stringify(result.report[i]))
  }
  console.log(title, result.size.join('x'), Math.round((performance.now() - t) / 1000) + 's')
}
process.exit(0)
