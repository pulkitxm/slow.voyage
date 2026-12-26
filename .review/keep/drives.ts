import { mkdirSync } from 'node:fs'
import { open, rig, save } from './lab'
const builds = (process.argv[2] ?? '18,23').split(',')
const only = new RegExp(process.argv[3] ?? '.')
const lanes = Number(process.argv[4] ?? 2)
const out = '.review/shots/drives'
mkdirSync(out, { recursive: true })
const modes = [
  { name: 'forest-day', settings: { landscape: 'forest', daylight: 'day', weather: 'clear' } },
  { name: 'jungle-night-rain', settings: { landscape: 'jungle', daylight: 'night', weather: 'rain' } },
]
const queue = modes.flatMap((mode) => builds.map((build) => ({ ...mode, build }))).filter((j) => only.test(j.name))
await Promise.all(Array.from({ length: lanes }, async () => {
  for (let job = queue.shift(); job; job = queue.shift()) {
    const began = Date.now()
    try {
      const lab = await open({ build: job.build, settings: { ...job.settings, traffic: 'normal', life: 'lively' }, width: 1280, height: 720 })
      const { page } = lab
      const shot = async (name: string, frames = 3) => {
        await rig(page, 'run', frames)
        await save(page, `${out}/${job.name}-${name}-${job.build}.png`)
        await Bun.write(`${out}/${job.name}-${name}-${job.build}.json`, JSON.stringify(await rig<object>(page, 'where')))
        console.log(job.name, name, job.build, Math.round((Date.now() - began) / 1000))
      }
      await rig(page, 'start')
      await rig(page, 'go', 700)
      await rig(page, 'skip', 240)
      const facts = await page.evaluate(() => {
        const v = (window as any).voyage
        const gl = v.renderer.getContext()
        const corner = gl.getExtension('WEBGL_provoking_vertex')
        let mixed = 0, triangles = 0
        for (const pool of v.cast?.actors?.values() ?? []) for (const actor of pool.slice(0, 1)) for (const mesh of actor.meshes) {
          const part = mesh.geometry.getAttribute('castPart'), index = mesh.geometry.getIndex()
          if (!part) continue
          for (let i = 0; i < (index?.count ?? part.count); i += 3) { const [a, b, c] = [0, 1, 2].map((k) => part.getX(index ? index.getX(i + k) : i + k)); triangles++; if (a !== b || b !== c) mixed++ }
        }
        return { corner: !!corner, convention: corner ? gl.getParameter(0x8e4f) : null, triangles, mixed, cars: v.traffic.cars.length, parked: v.traffic.parked.length }
      })
      console.log(job.name, job.build, JSON.stringify(facts))
      await shot('road')
      await page.evaluate(() => {
        const w = window as any, v = w.voyage, t = v.traffic
        const p = v.physics
        const near = [...t.cars].filter((c: any) => c.s > p.s - 150).sort((a: any, b: any) => Math.abs(a.s - p.s) - Math.abs(b.s - p.s))[0]
        w.chosen = near
        w.act = { brake: false, side: 0, main: false }
        const update = t.update.bind(t)
        t.update = (view: any, shown: boolean) => {
          const kept = Object.getOwnPropertyDescriptor(near, 'signal')
          if (w.act.brake) Object.defineProperty(near, 'brake', { configurable: true, get: () => 1, set() {} })
          if (w.act.side) Object.defineProperty(near, 'signal', { configurable: true, get: () => w.act.side, set() {} })
          return update(view, shown)
        }
        w.follow = (along: number, across: number, up: number) => {
          const c = w.chosen, face = c.direction, r = v.world.road(c.s)
          const s = c.s + along * face, x = v.world.road(s).x + (c.x - r.x) + across
          w.rig.pose({ at: [x, v.world.surface(x, s).height + up, s], to: [c.x, v.world.surface(c.x, c.s).height + 0.7, c.s] })
        }
      })
      const look = async (name: string, along: number, across: number, up: number) => {
        for (let frame = 0; frame < 4; frame++) { await page.evaluate(([a, b, c]) => (window as any).follow(a, b, c), [along, across, up] as const); await rig(page, frame === 3 ? 'skip' : 'run', frame === 3 ? 0 : 1) }
        await page.evaluate(([a, b, c]) => (window as any).follow(a, b, c), [along, across, up] as const)
        await shot(name, 0)
      }
      await look('car-front', 6, 2.2, 1.5)
      await look('car-rear', -6, 2, 1.5)
      await page.evaluate(() => { const w = window as any; w.act.brake = true; w.act.side = 1 })
      await rig(page, 'skip', 20)
      await look('car-brake-turn', -5.5, 1.6, 1.4)
      await rig(page, 'skip', 20)
      await look('car-brake-turn-2', -5.5, 1.6, 1.4)
      await rig(page, 'pose', await rig(page, 'find', 'person'))
      await shot('person')
      await rig(page, 'pose', null)
      await page.evaluate(() => { (window as any).voyage.signals.headlights = 'high' })
      await rig(page, 'skip', 60)
      await shot('high-beam', 6)
      await page.evaluate(() => { const v = (window as any).voyage; v.setSettings({ ...v.settings, camera: 'cockpit' }) })
      await rig(page, 'skip', 10)
      await shot('high-beam-cockpit', 5)
      await page.evaluate(() => {
        const v = (window as any).voyage, p = v.physics
        v.setSettings({ ...v.settings, camera: 'chase' })
        v.setAssistance('off')
        let tree: any = null
        for (let s = p.s + 60; s < p.s + 1500 && !tree; s += 8) { const road = v.world.road(s); for (const side of [-1, 1]) for (const t of p.trunks(s, road.x + side * 7)) if (!tree && t.material === 'tree' && t.radius > 0.14 && !v.world.guardrail(t.s, side)) tree = t }
        const yaw = v.world.road(tree?.s ?? p.s + 80).yaw
        const target = tree ?? { x: v.world.road(p.s + 80).x, s: p.s + 80 }
        const startS = target.s - Math.cos(yaw) * 14
        p.reset(startS); p.x = target.x + Math.sin(yaw) * 14 - 0.5; p.s = startS; p.yaw = yaw
        p.suspension.reset(p); p.speed = 20; v.view.center(); v.view.snap()
      })
      const crash = () => page.evaluate(() => { const v = (window as any).voyage; const d = v.crash.damage; return { hits: v.physics.hits, material: v.physics.hitMaterial, dents: d.dents.length, lamps: d.lamps, screen: d.screen.amount, engine: d.engine } })
      const before = (await crash()).hits
      for (let frame = 0; frame < 90; frame++) { await rig(page, 'skip', 1); if ((await crash()).hits > before) break }
      await shot('crash-hit', 3)
      await shot('crash-debris', 8)
      await rig(page, 'skip', 60)
      await page.evaluate(() => { const v = (window as any).voyage, p = v.physics; const f = [-Math.sin(p.yaw), Math.cos(p.yaw)]; (window as any).rig.pose({ at: [p.x + f[0]! * 4 + f[1]! * 2.4, p.y + 1.7, p.s + f[1]! * 4 - f[0]! * 2.4], to: [p.x, p.y + 0.6, p.s] }) })
      await shot('crash-front', 3)
      console.log(job.name, job.build, JSON.stringify(await crash()), JSON.stringify([...new Set(lab.problems)].filter((p) => !/preload|ReadPixels|parallel|Service Worker/.test(p))))
      await lab.close()
    } catch (error) { console.log('FAILED', job.name, job.build, String(error).slice(0, 500)) }
  }
}))
process.exit(0)
