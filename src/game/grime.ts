import * as THREE from 'three'
import type { Landscape } from './landscapes'
import type { Settings, Vehicle } from './world'

export const grimeRates = {
  base: 0.0065,
  wet: 2.6,
  storm: 3.6,
  loose: 9,
  wading: 30,
  snow: 2.2,
  standing: 0,
} as const

export interface GrimeConditions {
  metres: number
  offroad: boolean
  wading: boolean
  weather: Settings['weather']
  season: Settings['season']
}

export function grimeGain(conditions: GrimeConditions) {
  if (conditions.metres <= 0) return 0
  const km = conditions.metres / 1000
  let rate = 1
  if (conditions.weather === 'rain') rate *= grimeRates.wet
  if (conditions.weather === 'storm') rate *= grimeRates.storm
  if (conditions.season === 'winter') rate *= grimeRates.snow
  if (conditions.offroad) rate *= grimeRates.loose
  if (conditions.wading) rate *= grimeRates.wading
  return grimeRates.base * rate * km * 10
}

export function accumulate(level: number, gain: number) {
  if (gain <= 0) return level
  const room = 1 - level
  return Math.min(1, level + gain * (0.35 + 0.65 * room))
}

export const grimeTints: Record<Landscape, string> = {
  highlands: '#5b4a35',
  alpine: '#6a6256',
  desert: '#b59a72',
  forest: '#463a2b',
  canyon: '#9a5a3a',
  fjord: '#5c5750',
  jungle: '#4b3a26',
}

export function grimeTint(settings: Pick<Settings, 'landscape' | 'season'>) {
  return settings.season === 'winter' ? '#b9b8b0' : grimeTints[settings.landscape]
}

const storageKey = 'slow-voyage-grime'

export function loadGrime(
  storage: Pick<Storage, 'getItem'> | null,
): Partial<Record<Vehicle, number>> {
  try {
    const stored = JSON.parse(storage?.getItem(storageKey) ?? 'null') as unknown
    if (!stored || typeof stored !== 'object') return {}
    const levels: Partial<Record<Vehicle, number>> = {}
    for (const [key, value] of Object.entries(stored))
      if (typeof value === 'number' && Number.isFinite(value))
        levels[key as Vehicle] = Math.max(0, Math.min(1, value))
    return levels
  } catch {
    return {}
  }
}

export function keepGrime(
  storage: Pick<Storage, 'setItem'> | null,
  levels: Partial<Record<Vehicle, number>>,
) {
  try {
    storage?.setItem(storageKey, JSON.stringify(levels))
  } catch {}
}

export const coverLayout = { columns: 96, rows: 32, tall: 1.9, wide: 1.25 } as const

export const coverKinds = ['paint', 'foam', 'rinse', 'dry'] as const
export type CoverKind = (typeof coverKinds)[number]
export type CoverFace = 'left' | 'right' | 'top'
const coverFaces: readonly CoverFace[] = ['left', 'right', 'top']

export class Coverage {
  data = new Uint8Array(coverLayout.columns * coverLayout.rows * 3 * 4)
  texture: THREE.DataTexture
  constructor() {
    const { columns, rows } = coverLayout
    this.texture = new THREE.DataTexture(this.data, columns, rows * 3, THREE.RGBAFormat)
    this.texture.magFilter = THREE.LinearFilter
    this.texture.minFilter = THREE.LinearFilter
    this.texture.needsUpdate = true
  }
  stamp(kind: CoverKind, face: CoverFace, along: number, across: number, radius: number, gain = 1) {
    const { columns, rows } = coverLayout
    const channel = coverKinds.indexOf(kind)
    const band = coverFaces.indexOf(face) * rows
    const reachX = radius * columns
    const centreX = along * columns
    const centreY = across * rows
    const spanX = Math.max(1, Math.abs(reachX))
    const spanY = Math.max(1, this.tall(face, radius) * rows)
    const x0 = Math.max(0, Math.floor(centreX - spanX))
    const x1 = Math.min(columns - 1, Math.ceil(centreX + spanX))
    const y0 = Math.max(0, Math.floor(centreY - spanY))
    const y1 = Math.min(rows - 1, Math.ceil(centreY + spanY))
    for (let y = y0; y <= y1; y++)
      for (let x = x0; x <= x1; x++) {
        const far = Math.hypot((x + 0.5 - centreX) / spanX, (y + 0.5 - centreY) / spanY)
        if (far >= 1) continue
        const at = ((band + y) * columns + x) * 4 + channel
        const soft = (1 - far) * (1 - far) * (3 - 2 * (1 - far))
        const level = Math.round(255 * Math.min(1, soft * 1.6) * gain)
        const now = this.data[at] as number
        if (gain < 1) this.data[at] = Math.min(255, now + level)
        else if (level > now) this.data[at] = level
      }
    this.texture.needsUpdate = true
  }
  private tall(face: CoverFace, radius: number) {
    return radius * (face === 'top' ? this.aspect.top : this.aspect.side)
  }
  aspect = { side: 2.4, top: 1.8 }
  fill(kind: CoverKind, level: number) {
    const channel = coverKinds.indexOf(kind)
    const value = Math.round(255 * Math.min(1, Math.max(0, level)))
    for (let at = channel; at < this.data.length; at += 4) this.data[at] = value
    this.texture.needsUpdate = true
  }
  raise(kind: CoverKind, level: number) {
    const channel = coverKinds.indexOf(kind)
    const value = Math.round(255 * Math.min(1, Math.max(0, level)))
    for (let at = channel; at < this.data.length; at += 4)
      if ((this.data[at] as number) < value) this.data[at] = value
    this.texture.needsUpdate = true
  }
  share(kind: CoverKind) {
    const channel = coverKinds.indexOf(kind)
    let total = 0
    for (let at = channel; at < this.data.length; at += 4)
      total += (this.data[at] as number) > 96 ? 1 : 0
    return total / (this.data.length / 4)
  }
  level(kind: CoverKind, face: CoverFace, along: number, across: number) {
    const { columns, rows } = coverLayout
    const x = Math.min(columns - 1, Math.max(0, Math.floor(along * columns)))
    const y = Math.min(rows - 1, Math.max(0, Math.floor(across * rows)))
    const at = ((coverFaces.indexOf(face) * rows + y) * columns + x) * 4 + coverKinds.indexOf(kind)
    return (this.data[at] as number) / 255
  }
  dispose() {
    this.texture.dispose()
  }
}

export class GrimeUniforms {
  level = { value: 0 }
  tint = { value: new THREE.Color(grimeTints.highlands) }
  frame = { value: new THREE.Matrix4() }
  span = { value: new THREE.Vector4(-2.3, 2.3, 0.345, 1.3) }
  wet = { value: 0 }
  paintNext = { value: new THREE.Color() }
  cover = new Coverage()
  coverMap = { value: this.cover.texture }
  slide = { value: 0 }
  along(z: number) {
    const span = this.span.value
    return Math.min(1, Math.max(0, (z - span.x) / Math.max(0.001, span.y - span.x)))
  }
  scrub = { value: 0 }
  stamp(kind: CoverKind, x: number, y: number, z: number, radius: number, top: boolean, gain = 1) {
    const along = this.along(z)
    const span = this.span.value
    const reach = radius / Math.max(0.5, span.y - span.x)
    this.cover.aspect.side = (span.y - span.x) / coverLayout.tall
    this.cover.aspect.top = (span.y - span.x) / (coverLayout.wide * 2)
    if (top) this.cover.stamp(kind, 'top', along, x / (coverLayout.wide * 2) + 0.5, reach, gain)
    else this.cover.stamp(kind, x < 0 ? 'left' : 'right', along, y / coverLayout.tall, reach, gain)
  }
}

const grimeCommon = `
uniform float grimeLevel;
uniform vec3 grimeTint;
uniform vec4 grimeSpan;
uniform float grimeWet;
uniform vec3 grimePaintNext;
uniform sampler2D grimeCoats;
uniform float grimeSlide;
uniform float grimeScrub;
varying vec3 vGrimeNormal;
varying vec3 vGrimePosition;
float grimeHash(vec3 p) {
  p = fract(p * 0.3183099 + vec3(0.71, 0.113, 0.419));
  p *= 17.0;
  return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}
float grimeNoise(vec3 p) {
  vec3 cell = floor(p);
  vec3 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(mix(grimeHash(cell), grimeHash(cell + vec3(1.0, 0.0, 0.0)), f.x),
        mix(grimeHash(cell + vec3(0.0, 1.0, 0.0)), grimeHash(cell + vec3(1.0, 1.0, 0.0)), f.x), f.y),
    mix(mix(grimeHash(cell + vec3(0.0, 0.0, 1.0)), grimeHash(cell + vec3(1.0, 0.0, 1.0)), f.x),
        mix(grimeHash(cell + vec3(0.0, 1.0, 1.0)), grimeHash(cell + vec3(1.0, 1.0, 1.0)), f.x), f.y),
    f.z
  );
}
`

const grimeVertex = `
uniform mat4 grimeFrame;
varying vec3 vGrimePosition;
varying vec3 vGrimeNormal;
`

const grimeSurface = `
float grimeAlong = clamp((vGrimePosition.z - grimeSpan.x) / max(0.001, grimeSpan.y - grimeSpan.x), 0.0, 1.0);
float grimeBlotch = grimeNoise(vGrimePosition * 3.1) * 0.65 + grimeNoise(vGrimePosition * 9.0 + 4.0) * 0.35;
float grimeFleck = grimeNoise(vGrimePosition * 41.0);
float grimeLow = 1.0 - smoothstep(0.22, 0.95, vGrimePosition.y);
float grimeArc = 0.0;
for (int axle = 0; axle < 2; axle++) {
  float grimeAxle = axle == 0 ? grimeSpan.w : -grimeSpan.w;
  vec2 grimeHub = vec2(vGrimePosition.z - grimeAxle, vGrimePosition.y - grimeSpan.z);
  float grimeReach = length(grimeHub);
  grimeArc = max(grimeArc, (1.0 - smoothstep(grimeSpan.z + 0.08, grimeSpan.z + 0.55, grimeReach)) * smoothstep(-0.3, 0.2, grimeHub.y + 0.25));
}
float grimeUp = smoothstep(0.75, 1.3, vGrimePosition.y);
float grimeCover = grimeLevel * (0.18 + 1.25 * grimeLow + 0.9 * grimeArc + 0.12 * grimeUp);
grimeCover += (grimeBlotch - 0.5) * 0.7 * grimeLevel + (grimeFleck - 0.5) * 0.25 * grimeLevel;
float grimeMask = smoothstep(0.12, 0.8, grimeCover) * smoothstep(0.0, 0.08, grimeLevel);
vec3 grimeFacing = normalize(vGrimeNormal);
float grimeTopward = max(grimeFacing.y, abs(grimeFacing.z) * 0.9);
float grimeBand = grimeTopward > abs(grimeFacing.x) ? 2.0 : (vGrimePosition.x < 0.0 ? 0.0 : 1.0);
float grimeAcross = grimeBand > 1.5 ? vGrimePosition.x / ${(coverLayout.wide * 2).toFixed(3)} + 0.5 : vGrimePosition.y / ${coverLayout.tall.toFixed(3)};
float grimeRun = grimeBand > 1.5 ? 0.0 : grimeSlide * (0.35 + 0.65 * grimeNoise(vec3(vGrimePosition.z * 9.0, 3.0, vGrimePosition.x)));
vec2 grimeAt = vec2(grimeAlong, (clamp(grimeAcross, 0.02, 0.98) + grimeBand) / 3.0);
vec4 grimeCovered = texture2D(grimeCoats, grimeAt);
float grimeFoamed = texture2D(grimeCoats, vec2(grimeAlong, (clamp(grimeAcross + grimeRun, 0.02, 0.98) + grimeBand) / 3.0)).g;
float grimeEdge = (grimeBlotch - 0.5) * 0.3 + (grimeFleck - 0.5) * 0.12;
float grimeRinsed = smoothstep(0.3, 0.55, grimeCovered.b + grimeEdge);
float grimeDried = smoothstep(0.3, 0.6, grimeCovered.a + grimeEdge);
grimeMask *= 1.0 - grimeRinsed;
float grimeBubbles = grimeNoise(vGrimePosition * 16.0) * 0.6 + grimeNoise(vGrimePosition * 47.0) * 0.4;
float grimeLather = smoothstep(0.25, 0.5, max(grimeCovered.g, grimeFoamed * 0.9) + (grimeBubbles - 0.5) * 0.3);
grimeLather *= 1.0 - grimeRinsed;
float grimeWiped = grimeScrub * smoothstep(0.2, 0.7, grimeCovered.r);
float grimeStreak = grimeNoise(vec3(vGrimePosition.z * 3.0, vGrimePosition.y * 46.0 + vGrimePosition.x * 46.0, 7.0));
grimeLather *= 1.0 - grimeWiped * (0.5 + 0.45 * smoothstep(0.3, 0.62, grimeStreak));
grimeMask *= 1.0 - grimeWiped * 0.55 * smoothstep(0.25, 0.7, grimeStreak);
float grimeThick = grimeLather;
float grimeSprayed = (1.0 - grimeScrub) * smoothstep(0.06, 0.82, grimeCovered.r + grimeEdge * 0.4 * step(0.02, grimeCovered.r));
float grimeDamp = grimeWet * (1.0 - grimeDried);
float grimeBeads = smoothstep(0.74, 0.86, grimeNoise(vGrimePosition * 70.0)) * grimeDamp * grimeRinsed;
`

export function applyGrime(material: THREE.MeshStandardMaterial, uniforms: GrimeUniforms) {
  const compile = material.onBeforeCompile
  const key = material.customProgramCacheKey()
  material.onBeforeCompile = function (shader, renderer) {
    compile.call(this, shader, renderer)
    shader.uniforms.grimeLevel = uniforms.level
    shader.uniforms.grimeTint = uniforms.tint
    shader.uniforms.grimeFrame = uniforms.frame
    shader.uniforms.grimeSpan = uniforms.span
    shader.uniforms.grimeWet = uniforms.wet
    shader.uniforms.grimePaintNext = uniforms.paintNext
    shader.uniforms.grimeCoats = uniforms.coverMap
    shader.uniforms.grimeSlide = uniforms.slide
    shader.uniforms.grimeScrub = uniforms.scrub
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>${grimeVertex}`)
      .replace(
        '#include <worldpos_vertex>',
        `#include <worldpos_vertex>
vGrimePosition = (grimeFrame * modelMatrix * vec4(transformed, 1.0)).xyz;
vGrimeNormal = mat3(grimeFrame) * mat3(modelMatrix) * objectNormal;`,
      )
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>${grimeCommon}`)
      .replace(
        '#include <color_fragment>',
        `#include <color_fragment>
${grimeSurface}
diffuseColor.rgb = mix(diffuseColor.rgb, grimePaintNext, grimeSprayed);
vec3 grimeMud = grimeTint * (0.72 + 0.5 * grimeBlotch) * (0.85 + 0.3 * grimeFleck);
diffuseColor.rgb = mix(diffuseColor.rgb, grimeMud, grimeMask * 0.94);
diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.97, 0.98, 1.0) * (0.95 + 0.05 * grimeNoise(vGrimePosition * 90.0)), grimeThick);
diffuseColor.rgb += vec3(0.1, 0.11, 0.12) * grimeBeads;`,
      )
      .replace(
        '#include <roughnessmap_fragment>',
        `#include <roughnessmap_fragment>
roughnessFactor = mix(roughnessFactor, 0.97, grimeMask);
roughnessFactor = mix(roughnessFactor, 0.32, grimeLather);
roughnessFactor = mix(roughnessFactor, 0.1, grimeDamp * (1.0 - grimeMask) * (1.0 - grimeLather));`,
      )
      .replace(
        '#include <emissivemap_fragment>',
        `#include <emissivemap_fragment>
totalEmissiveRadiance += vec3(0.2, 0.21, 0.22) * grimeThick;`,
      )
      .replace(
        '#include <lights_physical_fragment>',
        `#include <lights_physical_fragment>
#ifdef USE_CLEARCOAT
material.clearcoat *= 1.0 - max(grimeMask, grimeLather * 0.7);
#endif`,
      )
      .replace(
        'outgoingLight += skylineSeen * skylineGlance * skylineStrength * skylineGain;',
        'outgoingLight += skylineSeen * skylineGlance * skylineStrength * skylineGain * (1.0 - max(grimeMask * 0.9, grimeLather * 0.6)) * (1.0 + grimeDamp * 0.3);',
      )
  }
  material.customProgramCacheKey = () => `${key}-grime-scrub`
  material.needsUpdate = true
}
