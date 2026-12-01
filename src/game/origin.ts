export const originLayout = { step: 1024, reach: 1024 }

export const originSteps = { value: 0 }

export function originAlong() {
  return originSteps.value * originLayout.step
}

export function nextOrigin(origin: number, s: number) {
  if (Math.abs(s - origin) <= originLayout.reach) return origin
  return Math.round(s / originLayout.step) * originLayout.step
}

export function pinToWorld(object: { matrixAutoUpdate: boolean; matrixWorldAutoUpdate: boolean }) {
  object.matrixAutoUpdate = false
  object.matrixWorldAutoUpdate = false
}

export function anchored(positions: number[], anchor: number) {
  for (let index = 2; index < positions.length; index += 3)
    positions[index] = (positions[index] ?? 0) + anchor
  return positions
}

export function worldZ(s: number) {
  return originAlong() - s
}

export function originCarry(perMetre: number, steps = originSteps.value) {
  const cycle = perMetre * originLayout.step
  const turn = -steps * (cycle - Math.floor(cycle))
  return turn - Math.floor(turn)
}

export const originShader = `
uniform float originSteps;
float originCarry(float perMetre) {
  return fract(-originSteps * fract(perMetre * ${originLayout.step.toFixed(1)}));
}
vec2 originCarry(vec2 perMetre) {
  return fract(-originSteps * fract(perMetre * ${originLayout.step.toFixed(1)}));
}
float originWhole(float perMetre, float carry) {
  return floor(-perMetre * originSteps * ${originLayout.step.toFixed(1)} - carry + 0.5);
}
float originPhase(float radiansPerMetre) {
  return 6.2831853 * originCarry(radiansPerMetre / 6.2831853);
}
`
