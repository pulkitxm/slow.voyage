import { existsSync } from 'node:fs'
import { open, rig, save } from './lab'
const out = '.review/shots/close'
const kinds = ['bark', 'crown', 'leaves', 'rock', 'road', 'metal', 'paint', 'lamp', 'person', 'traffic']
const builds = (process.argv[2] ?? '18,23').split(',')
const only = new RegExp(process.argv[3] ?? '.')
const lanes = Number(process.argv[4] ?? 3)
const lands = ['forest', 'jungle', 'alpine', 'fjord', 'highlands', 'desert', 'canyon']
const queue = lands.flatMap((landscape) => ['summer', 'winter'].flatMap((season) => builds.map((build) => ({ landscape, season, build })))).filter((j) => only.test(`${j.landscape}-${j.season}`))
await Promise.all(Array.from({ length: lanes }, async () => {
  for (let job = queue.shift(); job; job = queue.shift()) {
    const began = Date.now()
    try {
      const chosen = job.season === 'summer' ? kinds : ['bark', 'crown', 'leaves', 'rock']
      const base = `${out}/${job.landscape}-${job.season}`
      if (existsSync(`${base}-done-${job.build}`)) continue
      const lab = await open({ build: job.build, settings: { landscape: job.landscape, season: job.season }, width: 960, height: 540 })
      await rig(lab.page, 'start')
      await rig(lab.page, 'go', 620)
      await rig(lab.page, 'skip', 200)
      await rig(lab.page, 'still')
      await rig(lab.page, 'skip', 60)
      for (const kind of chosen) {
        const pose = await rig<object | null>(lab.page, 'find', kind)
        if (!pose) { console.log('none', job.landscape, kind); continue }
        await rig(lab.page, 'pose', pose)
        await rig(lab.page, 'run', 3)
        await save(lab.page, `${base}-${kind}-${job.build}.png`)
        await Bun.write(`${base}-${kind}-${job.build}.json`, JSON.stringify({ ...(await rig<object>(lab.page, 'where')), pose }))
      }
      await Bun.write(`${base}-done-${job.build}`, 'yes')
      await lab.close()
      console.log(base, job.build, Math.round((Date.now() - began) / 1000))
    } catch (error) { console.log('FAILED', JSON.stringify(job), String(error).slice(0, 400)) }
  }
}))
process.exit(0)
