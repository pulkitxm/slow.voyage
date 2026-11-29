import { describe, expect, it } from 'bun:test'
import * as THREE from 'three'
import { cleanDirt } from './dirt'
import { applyGrime, Coverage, coverKinds, GrimeUniforms } from './grime'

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
    for (const part of ['float grimeFilmed', 'float grimeCaked', 'float grimeWake', 'grimeDryMud'])
      expect(shader.fragmentShader).toContain(part)
    expect(material.customProgramCacheKey()).toContain('grime-layers')
    material.dispose()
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
