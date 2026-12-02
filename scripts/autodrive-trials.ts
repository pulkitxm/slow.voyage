import { randomTrials, runTrial, type Trial, trials } from '../src/game/pilot-trials'
import { vehicles } from '../src/game/world'

const only = process.argv.find((arg) => arg.startsWith('--only='))?.slice(7)
const picked = process.argv.find((arg) => arg.startsWith('--vehicle='))?.slice(10)
const fleet = process.argv.includes('--fleet')
  ? vehicles
  : picked
    ? vehicles.filter((vehicle) => vehicle === picked)
    : (['touring'] as const)
const verbose = process.argv.includes('--trace')
const randomCount = Number(process.argv.find((arg) => arg.startsWith('--random='))?.slice(9) ?? 0)
const randomSeed = Number(process.argv.find((arg) => arg.startsWith('--seed='))?.slice(7) ?? 1)
if (randomCount) {
  let lost = 0
  for (const trial of randomTrials(randomCount, randomSeed)) {
    if (only && !trial.name.includes(only)) continue
    const outcome = runTrial(trial)
    if (!outcome.passed) lost++
    console.log(
      `${outcome.passed ? 'PASS' : outcome.rescues ? 'TOWED' : 'FAIL'} ${String(trial.settings?.vehicle).padEnd(10)} ${trial.name.padEnd(90)} rejoin ${outcome.rejoined.toFixed(1).padStart(5)}/${outcome.deadline.toFixed(0)}s stall ${outcome.longestStall.toFixed(1)} hits ${outcome.hits} rescues ${outcome.rescues} end ${outcome.finalOffset.toFixed(1)}m`,
    )
    if (verbose) for (const point of outcome.trace) console.log('   ', JSON.stringify(point))
  }
  console.log(`${randomCount - lost}/${randomCount} passed`)
  process.exit(lost ? 1 : 0)
}
let failed = 0
let total = 0
for (const vehicle of fleet)
  for (const trial of trials) {
    if (only && !trial.name.includes(only)) continue
    const run: Trial = { ...trial, settings: { ...trial.settings, vehicle } }
    let outcome: ReturnType<typeof runTrial>
    try {
      outcome = runTrial(run)
    } catch (error) {
      console.log(`SKIP ${vehicle.padEnd(10)} ${trial.name}: ${(error as Error).message}`)
      continue
    }
    total++
    if (!outcome.passed) failed++
    console.log(
      `${outcome.passed ? 'PASS' : 'FAIL'} ${vehicle.padEnd(10)} ${trial.name.padEnd(48)} rejoin ${outcome.rejoined.toFixed(1).padStart(5)}/${outcome.deadline.toFixed(0)}s  advanced ${outcome.advanced.toFixed(0).padStart(5)}m  stall ${outcome.longestStall.toFixed(1)}  hits ${outcome.hits}  rescues ${outcome.rescues}  end ${outcome.finalOffset.toFixed(1)}m`,
    )
    if (verbose) for (const point of outcome.trace) console.log('   ', JSON.stringify(point))
  }
console.log(`${total - failed}/${total} passed`)
process.exit(failed ? 1 : 0)
