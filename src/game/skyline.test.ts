import { expect, test } from 'bun:test'
import * as THREE from 'three'
import { lensGlow } from './coachwork'
import {
  cloudCover,
  glassFace,
  paintFloor,
  reflectSkyline,
  skyline,
  skylineDetail,
  skylineShade,
} from './skyline'

function compiled(material: THREE.MeshStandardMaterial) {
  const shader = {
    uniforms: {} as Record<string, { value: unknown }>,
    vertexShader: THREE.ShaderLib.physical.vertexShader,
    fragmentShader: THREE.ShaderLib.physical.fragmentShader,
  }
  material.onBeforeCompile(
    shader as unknown as THREE.WebGLProgramParametersWithUniforms,
    {} as THREE.WebGLRenderer,
  )
  return shader
}

test('bodywork reflects clouds and a ragged skyline instead of a plain gradient', () => {
  const paint = new THREE.MeshPhysicalMaterial()
  reflectSkyline(paint)
  const shader = compiled(paint)
  expect(shader.fragmentShader).toContain('float skylineNoise(vec2 p)')
  expect(shader.fragmentShader).toContain('skylineCloud, skylineCover')
  expect(shader.fragmentShader).toContain('float skylineHills')
  expect(shader.uniforms.skylineClouds).toBe(skyline.clouds)
  expect(shader.uniforms.skylineCloud).toBe(skyline.cloud)
  expect(shader.uniforms.skylineFloor?.value).toBe(paintFloor)
  expect(paint.customProgramCacheKey()).toContain('skyline-detailed')
})

test('cloud cover follows the weather: clear sky shows few, overcast shows all', () => {
  const billows = Array.from({ length: 101 }, (_, index) => index / 100)
  const share = (clouds: number) =>
    billows.reduce((sum, billow) => sum + cloudCover(clouds, billow), 0) / billows.length
  expect(share(0.05)).toBeLessThan(0.08)
  expect(share(0.5)).toBeGreaterThan(0.25)
  expect(share(0.5)).toBeLessThan(0.6)
  expect(share(1)).toBeGreaterThan(0.7)
  expect(cloudCover(0.5, 0)).toBe(0)
  expect(cloudCover(0.5, 1)).toBe(1)
  expect(skylineDetail.relief).toBeGreaterThan(skylineDetail.ridge)
})

test('glass reflects the sky far more readily than paint and is dressed only once', () => {
  expect(glassFace.floor).toBeGreaterThan(paintFloor * 4)
  expect(glassFace.solid).toBeGreaterThan(paintFloor)
  expect(glassFace.solid).toBeLessThan(0.1)
  const glass = new THREE.MeshStandardMaterial({ transparent: true, opacity: 0.5 })
  reflectSkyline(glass, 2, glassFace.floor)
  const first = glass.onBeforeCompile
  reflectSkyline(glass, 9, 0.9)
  expect(glass.onBeforeCompile).toBe(first)
  const shader = compiled(glass)
  expect(shader.uniforms.skylineGain?.value).toBe(2)
  expect(shader.uniforms.skylineFloor?.value).toBe(glassFace.floor)
  expect(shader.fragmentShader.match(/uniform vec3 skylineHorizon;/g)).toHaveLength(1)
})

test('lamp lenses keep a faint glow by day so they read as lit glass', () => {
  expect(lensGlow.tail).toBeGreaterThan(0.2)
  expect(lensGlow.tail).toBeLessThan(0.9)
  expect(lensGlow.head).toBeGreaterThan(0.1)
  expect(lensGlow.head).toBeLessThan(lensGlow.tail)
})

test('the skyline reflection reaches the shader finite and drops out rather than turn black', () => {
  const paint = new THREE.MeshPhysicalMaterial()
  reflectSkyline(paint, 2.2)
  const shader = compiled(paint)
  expect(shader.fragmentShader).toContain('vec3 skylineSettled(vec3 light, float shade)')
  expect(shader.fragmentShader).toContain(skylineShade)
  expect(shader.fragmentShader).toContain(
    'outgoingLight += skylineSettled(skylineLight, skylineShade);',
  )
  const draw = paint.onBeforeRender as (...args: unknown[]) => void
  draw.call(paint, null, null, null, null, null, null)
  const kept = Object.fromEntries(
    Object.entries(shader.uniforms)
      .filter(([name]) => name.startsWith('skyline'))
      .map(([name, uniform]) => [
        name,
        typeof uniform.value === 'number' ? uniform.value : (uniform.value as THREE.Color).clone(),
      ]),
  )
  expect(Object.keys(kept).length).toBe(8)
  for (const bad of [Number.NaN, Number.POSITIVE_INFINITY]) {
    for (const [name, uniform] of Object.entries(shader.uniforms)) {
      if (!name.startsWith('skyline')) continue
      if (typeof uniform.value === 'number') uniform.value = bad
      else (uniform.value as THREE.Color).setRGB(bad, 0, bad)
    }
    draw.call(paint, null, null, null, null, null, null)
    for (const [name, value] of Object.entries(kept)) {
      const now = shader.uniforms[name]?.value
      if (typeof value === 'number') expect(now).toBe(value)
      else expect((now as THREE.Color).equals(value)).toBe(true)
    }
  }
  expect(skyline.strength.value).toBe(kept.skylineStrength as number)
  paint.dispose()
})
