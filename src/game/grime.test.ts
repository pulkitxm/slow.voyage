import { describe, expect, it, test } from 'bun:test'
import * as THREE from 'three'
import { cleanDirt } from './dirt'
import {
  applyGlassFilm,
  applyGrime,
  Coverage,
  coverKinds,
  dirtSeat,
  GrimeUniforms,
  grimeReach,
  grimeSeat,
  ScreenSpan,
} from './grime'

describe('grime', () => {
  it('hands each dirt layer and the body wetness to the paint shader', () => {
    const grime = new GrimeUniforms()
    grime.show({ ...cleanDirt(), dust: 0.1, spatter: 0.2, mud: 0.3, crust: 0.4, wet: 0.5 })
    expect(grime.layers.value.toArray()).toEqual([0.1, 0.2, 0.3, 0.4])
    expect(grime.soak.value).toBe(0.5)
    const material = new THREE.MeshPhysicalMaterial()
    applyGrime(material, grime)
    const shader = {
      uniforms: {} as Record<string, THREE.IUniform>,
      vertexShader: '#include <common>\n#include <worldpos_vertex>',
      fragmentShader:
        '#include <common>\n#include <color_fragment>\n#include <roughnessmap_fragment>\n#include <emissivemap_fragment>\n#include <lights_physical_fragment>',
    }
    material.onBeforeCompile(
      shader as unknown as THREE.WebGLProgramParametersWithUniforms,
      null as unknown as THREE.WebGLRenderer,
    )
    expect(shader.uniforms.grimeLayers).toBe(grime.layers)
    expect(shader.uniforms.grimeMudTint).toBe(grime.mudTint)
    expect(shader.uniforms.grimeSoak).toBe(grime.soak)
    expect(shader.uniforms.grimeRise).toBe(grime.rise)
    for (const part of [
      'float grimeSeat',
      'float grimeFan',
      'float grimeTail',
      'float grimeFlung',
      'float grimeCrack',
      'grimeDryMud',
    ])
      expect(shader.fragmentShader).toContain(part)
    expect(shader.fragmentShader).not.toContain('grimeScreen')
    expect(material.customProgramCacheKey()).toContain('grime-seated')
    material.dispose()
  })
  it('keeps dirt to a band above the sill that never reaches the roof', () => {
    const grime = new GrimeUniforms()
    grime.stand(0.2, 1.3)
    expect(grime.rise.value.x).toBe(0.2)
    expect(grime.rise.value.y).toBeCloseTo(1.1 * grimeReach.share, 6)
    grime.stand(0.4, 3.2)
    expect(grime.rise.value.y).toBe(grimeReach.tallest)
    grime.stand(0.3, 0.7)
    expect(grime.rise.value.y).toBe(grimeReach.shortest)
  })
  it('seats dirt low, behind the wheels and on the tail, and caps it above the waist', () => {
    const top = 0.55
    const side = { above: 0, behind: -1, rear: 0, skyward: 0 }
    expect(dirtSeat(side, top)).toBeGreaterThan(0.9)
    expect(dirtSeat({ ...side, above: top * 0.75 }, top)).toBe(grimeSeat.ceiling)
    expect(dirtSeat({ ...side, above: top * 0.3 }, top)).toBeGreaterThan(0.4)
    for (const above of [top * 1.6, top * 2, top * 3])
      expect(dirtSeat({ ...side, above }, top)).toBe(grimeSeat.ceiling)
    const beside = dirtSeat({ ...side, above: top * 0.7 }, top)
    const behindWheel = dirtSeat({ ...side, above: top * 0.7, behind: 0.3 }, top)
    const farBack = dirtSeat({ ...side, above: top * 0.7, behind: 2.5 }, top)
    expect(behindWheel).toBeGreaterThan(beside + 0.3)
    expect(farBack).toBeLessThan(behindWheel)
    expect(dirtSeat({ ...side, above: top * 0.4, rear: 1 }, top)).toBeGreaterThan(
      dirtSeat({ ...side, above: top * 0.4 }, top) + 0.1,
    )
    expect(dirtSeat({ ...side, above: 0, rear: 1 }, top)).toBeGreaterThan(
      dirtSeat({ ...side, above: top * 0.6, rear: 1 }, top) * 3,
    )
    expect(dirtSeat({ ...side, above: top * 1.3, rear: 1 }, top)).toBe(grimeSeat.ceiling)
    for (const behind of [-1, 0.3])
      expect(dirtSeat({ above: 0, behind, rear: 1, skyward: 1 }, top)).toBe(grimeSeat.ceiling)
    expect(grimeSeat.ceiling).toBeLessThan(0.2)
  })
  it('films the glass and finds the windscreen for the wiper sweep', () => {
    const grime = new GrimeUniforms()
    const glass = new THREE.MeshPhysicalMaterial()
    applyGlassFilm(glass, grime)
    const key = glass.customProgramCacheKey()
    applyGlassFilm(glass, grime)
    expect(glass.customProgramCacheKey()).toBe(key)
    const shader = {
      uniforms: {} as Record<string, THREE.IUniform>,
      vertexShader: '#include <common>\n#include <worldpos_vertex>',
      fragmentShader:
        '#include <common>\n#include <color_fragment>\n#include <roughnessmap_fragment>\n#include <lights_physical_fragment>',
    }
    glass.onBeforeCompile(
      shader as unknown as THREE.WebGLProgramParametersWithUniforms,
      null as unknown as THREE.WebGLRenderer,
    )
    expect(shader.uniforms.grimeScreen).toBe(grime.screen)
    expect(shader.uniforms.grimeScreenHalf).toBe(grime.screenHalf)
    expect(shader.uniforms.grimeLayers).toBe(grime.layers)
    for (const part of ['float grimePane', 'float grimeSwept', 'grimeBlade'])
      expect(shader.fragmentShader).toContain(part)
    expect(shader.fragmentShader).not.toContain('grimeCoats')
    const screen = new ScreenSpan()
    screen.settle(grime)
    expect(grime.screenHalf.value).toBe(0)
    screen.add({ x: -0.7, y: 0.9, z: -0.9, facing: -0.6, leaning: 0.7 })
    screen.add({ x: 0.68, y: 1.25, z: -0.3, facing: -0.6, leaning: 0.7 })
    screen.add({ x: 0.9, y: 1.4, z: 1.2, facing: 0.6, leaning: 0.7 })
    screen.add({ x: 1.1, y: 0.5, z: -0.5, facing: 0, leaning: 0 })
    screen.settle(grime)
    expect(grime.screenHalf.value).toBe(0.7)
    expect(grime.screen.value.toArray()).toEqual([0.9, -0.9, 1.25, -0.3])
    glass.dispose()
  })
  it('marks paint, foam, rinse and drying only where the tool lands', () => {
    const cover = new Coverage()
    for (const kind of coverKinds) expect(cover.share(kind)).toBe(0)
    cover.stamp('paint', 'left', 0.25, 0.4, 0.06)
    expect(cover.level('paint', 'left', 0.25, 0.4)).toBeGreaterThan(0.9)
    expect(cover.level('paint', 'left', 0.6, 0.4)).toBe(0)
    expect(cover.level('paint', 'right', 0.25, 0.4)).toBe(0)
    expect(cover.level('paint', 'top', 0.25, 0.4)).toBe(0)
    expect(cover.level('foam', 'left', 0.25, 0.4)).toBe(0)
    const share = cover.share('paint')
    expect(share).toBeGreaterThan(0)
    expect(share).toBeLessThan(0.03)
    cover.stamp('paint', 'left', 0.25, 0.4, 0.02)
    expect(cover.share('paint')).toBe(share)
    cover.fill('paint', 1)
    expect(cover.share('paint')).toBe(1)
    expect(cover.share('rinse')).toBe(0)
    cover.fill('paint', 0)
    expect(cover.share('paint')).toBe(0)
    cover.dispose()
  })
  it('lands a spray on the side it hits, or on the roof when aimed over the top', () => {
    const grime = new GrimeUniforms()
    grime.span.value.set(-2.2, 2.2, 0.34, 1.3)
    grime.stamp('foam', -0.9, 0.7, -1.1, 0.3, false)
    const along = grime.along(-1.1)
    expect(along).toBeCloseTo(0.25, 5)
    expect(grime.cover.level('foam', 'left', along, 0.7 / 1.9)).toBeGreaterThan(0.9)
    expect(grime.cover.level('foam', 'right', along, 0.7 / 1.9)).toBe(0)
    expect(grime.cover.level('foam', 'top', along, 0.5)).toBe(0)
    grime.stamp('foam', 0.4, 1.2, 1.1, 0.3, true)
    expect(grime.cover.level('foam', 'top', grime.along(1.1), 0.4 / 2.5 + 0.5)).toBeGreaterThan(0.9)
    expect(grime.cover.level('foam', 'right', grime.along(1.1), 1.2 / 1.9)).toBe(0)
    expect(grime.along(-9)).toBe(0)
    expect(grime.along(9)).toBe(1)
  })
})

test('the body shader only ever receives dirt levels between 0 and 1', () => {
  const uniforms = new GrimeUniforms()
  const state = cleanDirt()
  state.dust = Number.NaN
  state.spatter = Number.POSITIVE_INFINITY
  state.mud = -3
  state.crust = 7
  state.wet = Number.NaN
  uniforms.show(state)
  const shown = uniforms.layers.value
  expect([shown.x, shown.y, shown.z, shown.w, uniforms.soak.value]).toEqual([0, 0, 0, 1, 0])
})
