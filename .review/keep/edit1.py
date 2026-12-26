import re
p='src/game/cinema.ts'
s=open(p).read()
def sub(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:80])
    s=s.replace(a,b)
sub("import { dayLook, goldenAmount, gradeLut, rainShare } from './grade'\n","""import {
  gatherFragment,
  glowTaps,
  levelLayout,
  levelQuads,
  levelsFragment,
  levelsVertex,
} from './glow'
import { dayLook, goldenAmount, gradeLut, rainShare } from './grade'
""")
sub("export const bloomTaps = { shrink: 0.75, grow: 0.577 } as const\n\n","")
sub("""export function brightFragment(sampler: string) {
  return `
uniform sampler2D ${sampler};
uniform vec2 texel;
uniform float threshold;
uniform float knee;
varying vec2 vUv;
vec4 glint""","""export function brightChunk(sampler: string) {
  return `
uniform sampler2D ${sampler};
uniform vec2 texel;
uniform float threshold;
uniform float knee;
varying vec2 vUv;
vec4 glint""")
sub("void main() {\n  vec4 total = glint(","vec3 brightLight() {\n  vec4 total = glint(")
sub("""  gl_FragColor = vec4(color * max(soft, level - threshold) / max(level, 1e-4) * vec3(${lensLook.halation.map((value) => value.toFixed(2)).join(', ')}), 1.0);
}`
}
""","""  return color * max(soft, level - threshold) / max(level, 1e-4) * vec3(${lensLook.halation.map((value) => value.toFixed(2)).join(', ')});
}`
}

export function brightFragment(sampler: string) {
  return `${brightChunk(sampler)}
void main() {
  gl_FragColor = vec4(brightLight(), 1.0);
}`
}
""")
sub("""function glowBuffer() {
  return buffer(THREE.HalfFloatType)
}

function layer() {
  const target = buffer(THREE.UnsignedByteType)
  target.texture.minFilter = target.texture.magFilter = THREE.NearestFilter
  return target
}
""","""function glowBuffer() {
  return buffer(THREE.HalfFloatType)
}

function joined() {
  const target = new THREE.WebGLRenderTarget(1, 1, { count: 2, depthBuffer: false })
  const [glow, shade] = target.textures as [THREE.Texture, THREE.Texture]
  glow.type = THREE.HalfFloatType
  glow.minFilter = glow.magFilter = THREE.LinearFilter
  shade.minFilter = shade.magFilter = THREE.NearestFilter
  return { target, glow, shade }
}

const joinedOutputs = `
layout(location = 0) out highp vec4 glowLight;
layout(location = 1) out highp vec4 shadeLayer;`

function join(material: THREE.ShaderMaterial) {
  material.glslVersion = THREE.GLSL3
  return material
}

const occlusionTurns = Array.from({ length: hazeLayer.occlusionTaps }, (_, index) => {
  const reach = Math.sqrt((index + 0.5) / hazeLayer.occlusionTaps)
  const angle = index * 2.3999632
  return `vec2(${(Math.cos(angle) * reach).toFixed(7)}, ${(Math.sin(angle) * reach).toFixed(7)})`
}).join(', ')
""")
a=s.index("  private bloom = Array.from({ length: cinemaLook.bloomLevels }"); b=s.index("  private size = new THREE.Vector2()\n  private laid")
s=s[:a]+"""  private rough = joined()
  private smooth = joined()
  private quarter = glowBuffer()
  private levels = glowBuffer()
  private spread = glowBuffer()
  private occlusion = layer()
"""+s[b:]
a=s.index("  private bright = pass(brightFragment('source')"); b=s.index("  private shrink = pass(")
s=s[:a]+s[b:]
sub("glowTaps","bloomTaps",0) if False else None
s=s.replace("bloomTaps.shrink","glowTaps.shrink").replace("bloomTaps.grow","glowTaps.grow")
a=s.index("  private grow = pass("); b=s.index("  private veil = pass(")
s=s[:a]+"""  private places = Array.from({ length: glowTaps.small }, () => new THREE.Vector4())
  private inner = Array.from({ length: glowTaps.small }, () => new THREE.Vector4())
  private descend = pass(
    levelsFragment,
    {
      source: { value: this.quarter.texture },
      texel: { value: new THREE.Vector2() },
      places: { value: this.places },
    },
    false,
    levelsVertex,
  )
  private gather = pass(gatherFragment, {
    source: { value: this.levels.texture },
    detail: { value: this.quarter.texture },
    texel: { value: new THREE.Vector2() },
    places: { value: this.places },
    inner: { value: this.inner },
  })
"""+s[b:]
open(p,'w').write(s)
