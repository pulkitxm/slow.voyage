p='src/game/cinema.ts'
s=open(p).read()
def sub(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:80])
    s=s.replace(a,b)
a=s.index("  private veil = pass("); b=s.index("  private develop = pass(")
s=s[:a]+"""  private veil = join(
    pass(
      `${joinedOutputs}
${brightChunk('lit')}
uniform sampler2D depth;
uniform mat4 projection;
uniform mat4 unprojection;
uniform vec2 cell;
uniform float radius;
uniform vec2 fade;
uniform float beams;
const vec2 turns[${hazeLayer.occlusionTaps}] = vec2[](${occlusionTurns});
${packChunk}
${shaftMarch(hazeLayer.shaftSteps)}
vec3 viewPosition(vec2 spot, float value) {
  vec2 across = vec2(unprojection[0].x, unprojection[1].y) * (spot * 2.0 - 1.0) + unprojection[3].xy;
  return vec3(across, -1.0) / (unprojection[2].w * (value * 2.0 - 1.0) + unprojection[3].w);
}
vec3 viewAt(vec2 uv, vec2 grid) {
  vec2 spot = (floor(uv * grid) + 0.5) / grid;
  return viewPosition(spot, texture2D(depth, spot).x);
}
float grain(vec2 pixel) {
  return fract(52.9829189 * fract(dot(pixel, vec2(0.06711056, 0.00583715))));
}
float openness(vec3 origin, float distance, float turn, vec2 grid) {
  vec3 right = viewAt(vUv + vec2(cell.x, 0.0), grid) - origin;
  vec3 left = origin - viewAt(vUv - vec2(cell.x, 0.0), grid);
  vec3 up = viewAt(vUv + vec2(0.0, cell.y), grid) - origin;
  vec3 down = origin - viewAt(vUv - vec2(0.0, cell.y), grid);
  vec3 across = abs(right.z) < abs(left.z) ? right : left;
  vec3 along = abs(up.z) < abs(down.z) ? up : down;
  vec3 normal = normalize(cross(across, along));
  float reach = radius * projection[1][1] * 0.5 / distance;
  vec2 swing = vec2(cos(turn), sin(turn)) * reach;
  vec2 aspect = vec2(cell.x / cell.y, 1.0);
  float slack = 0.012 * distance + 0.01;
  float occlusion = 0.0;
  for (int index = 0; index < ${hazeLayer.occlusionTaps}; index++) {
    vec2 turned = turns[index];
    vec2 offset = vec2(turned.x * swing.x - turned.y * swing.y, turned.x * swing.y + turned.y * swing.x) * aspect;
    vec3 delta = viewAt(vUv + offset, grid) - origin;
    float span = dot(delta, delta);
    occlusion += max(dot(delta, normal) - slack, 0.0) / (span + 0.02) * step(span, radius * radius * 2.5);
  }
  float open = clamp(1.0 - occlusion * radius * ${((0.42 * 8) / hazeLayer.occlusionTaps).toFixed(3)}, 0.0, 1.0);
  return mix(open, 1.0, smoothstep(fade.x, fade.y, distance));
}
void main() {
  vec2 grid = vec2(textureSize(depth, 0));
  vec2 spot = (floor(vUv * grid) + 0.5) / grid;
  float value = texture2D(depth, spot).x;
  vec3 origin = viewPosition(spot, min(value, 0.999999));
  bool solid = value < 1.0;
  float start = grain(gl_FragCoord.xy);
  float distance = -origin.z;
  float open = solid && distance <= fade.y ? openness(origin, distance, start * 6.2831853, grid) : 1.0;
  float far = solid ? min(length(origin), ${shaftLook.reach.toFixed(1)}) : ${shaftLook.reach.toFixed(1)};
  float beam = beams > 0.5 ? shaftScatter(origin, far, start) : 0.0;
  glowLight = vec4(brightLight(), 1.0);
  shadeLayer = vec4(open, solid ? min(distance / ${shaftLook.reach.toFixed(1)}, 1.0) : 1.0, packed(beam));
}`,
      {
        lit: { value: this.scene.texture },
        texel: { value: new THREE.Vector2() },
        threshold: { value: cinemaLook.bloomThreshold },
        knee: { value: cinemaLook.bloomKnee },
        depth: { value: null },
        projection: { value: new THREE.Matrix4() },
        unprojection: { value: new THREE.Matrix4() },
        cell: { value: new THREE.Vector2() },
        radius: { value: cinemaLook.occlusionRadius },
        fade: { value: new THREE.Vector2(...cinemaLook.occlusionFade) },
        beams: { value: 0 },
        shadowed: { value: 0 },
        sunShadow: { value: null },
        shadowMatrix: { value: new THREE.Matrix4() },
        cameraWorld: { value: new THREE.Matrix4() },
        sunDirection: { value: new THREE.Vector3(0, 1, 0) },
      },
    ),
  )
  private blur = pass(
    `
${softenChunk}
void main() {
  gl_FragColor = softened();
}`,
    { source: { value: this.rough.shade }, step: { value: new THREE.Vector2() } },
  )
  private soften = join(
    pass(
      `${joinedOutputs}
${softenChunk}
uniform sampler2D spread;
uniform sampler2D detail;
uniform vec2 texel;
void main() {
  shadeLayer = softened();
  vec2 far = texel * ${glowTaps.grow.toFixed(3)};
  vec3 color = texture2D(spread, vUv - far).rgb + texture2D(spread, vUv + far).rgb;
  color += texture2D(spread, vUv + vec2(far.x, -far.y)).rgb + texture2D(spread, vUv + vec2(-far.x, far.y)).rgb;
  glowLight = vec4(color * 0.25 + texture2D(detail, vUv).rgb, 1.0);
}`,
      {
        source: { value: this.occlusion.texture },
        step: { value: new THREE.Vector2() },
        spread: { value: this.spread.texture },
        detail: { value: this.rough.glow },
        texel: { value: new THREE.Vector2() },
      },
    ),
  )
"""+s[b:]
sub("const occlusionTurns =","""const softenChunk = `
uniform sampler2D source;
uniform vec2 step;
varying vec2 vUv;
${packChunk}
vec4 softened() {
  vec4 centre = texture2D(source, vUv);
  vec2 total = vec2(centre.r * 2.0, unpacked(centre.ba));
  vec2 weight = vec2(2.0, 1.0);
  for (int index = -2; index <= 2; index++) {
    if (index == 0) continue;
    vec4 tap = texture2D(source, vUv + step * (float(index) * 2.0 - sign(float(index))));
    float gap = abs(tap.g - centre.g);
    vec2 match = 1.0 - smoothstep(vec2(0.0), vec2(${((hazeLayer.occlusionMatch * cinemaLook.occlusionFade[1]) / shaftLook.reach).toFixed(5)}, ${shaftLook.match.toFixed(3)}), vec2(gap));
    total += vec2(tap.r, unpacked(tap.ba)) * match;
    weight += match;
  }
  total /= weight;
  return vec4(total.x, centre.g, packed(total.y));
}`

const occlusionTurns =""")
sub("  private quad = new FullScreenQuad(this.bright)\n","""  private quad = new FullScreenQuad(this.shrink)
  private patches = new THREE.Mesh(levelQuads(), this.descend)
  private flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1)
""")
sub("    for (const { texture } of [...this.bloom, ...this.rise]) lightFormat(texture, renderer)\n","""    for (const glow of [
      this.rough.glow,
      this.smooth.glow,
      this.quarter.texture,
      this.levels.texture,
      this.spread.texture,
    ])
      lightFormat(glow, renderer)
    this.patches.frustumCulled = false
""")
sub("""  resize() {
    this.renderer""","""  private get layers() {
    return [
      this.rough.target,
      this.occlusion,
      this.smooth.target,
      this.quarter,
      this.levels,
      this.spread,
    ]
  }

  resize() {
    this.renderer""")
sub("[...this.bloom, ...this.rise, ...this.occlusion]","this.layers",3)
a=s.index("    let w = width\n    let h = height\n"); b=s.index("  rest() {")
s=s[:a]+"""    const half = (size: number) => Math.max(1, Math.floor(size / 2))
    const [w, h] = [half(width), half(height)]
    for (const target of [this.rough.target, this.occlusion, this.smooth.target])
      target.setSize(w, h)
    this.quarter.setSize(half(w), half(h))
    this.spread.setSize(half(w), half(h))
    const { levels, ...sheet } = levelLayout(half(w), half(h))
    this.levels.setSize(sheet.width, sheet.height)
    for (const [index, [x, y, across, up]] of levels.entries()) {
      this.places[index]?.set(x, y, across, up).divide(scratchSheet(sheet))
      this.inner[index]
        ?.set(x + 0.5, y + 0.5, x + across - 0.5, y + up - 0.5)
        .divide(scratchSheet(sheet))
    }
  }

"""+s[b:]
sub("  private bind(","""  private scatter() {
    this.renderer.setRenderTarget(this.levels)
    this.renderer.render(this.patches, this.flat)
  }

  private bind(""")
sub("""    for (const material of [this.bright, this.shrink, this.grow, this.veil, this.soften]) {
      this.draw(material, this.occlusion[0] ?? null)
    }
""","""    for (const material of [this.shrink, this.gather, this.blur])
      this.draw(material, this.occlusion)
    for (const material of [this.veil, this.soften]) this.draw(material, this.rough.target)
    this.scatter()
""")
a=s.index("      const first = this.bloom[0]\n"); b=s.index("    } finally {\n      renderer.setRenderTarget(null)\n      renderer.info.autoReset = reset\n    }\n  }\n\n  private compose")
s=s[:a]+"""      const { rough, smooth } = this
      const veil = this.veil.uniforms
      const beams = shaftsGlow(this.air)
      const shadow = this.air.shadow
      const map = shadow?.map?.depthTexture ?? null
      this.bind(this.veil, 'lit', this.scene.texture)
      this.bind(this.veil, 'depth', this.scene.depthTexture)
      this.bind(this.veil, 'sunShadow', map)
      veil.projection?.value.copy(camera.projectionMatrix)
      veil.unprojection?.value.copy(camera.projectionMatrixInverse)
      veil.cameraWorld?.value.copy(camera.matrixWorld)
      veil.sunDirection?.value.copy(this.air.sunDirection)
      if (shadow) veil.shadowMatrix?.value.copy(shadow.matrix)
      if (veil.shadowed) veil.shadowed.value = map ? 1 : 0
      if (veil.beams) veil.beams.value = beams ? 1 : 0
      veil.texel?.value.set(1 / this.scene.width, 1 / this.scene.height)
      veil.cell?.value.set(1 / rough.target.width, 1 / rough.target.height)
      this.draw(this.veil, rough.target)
      this.reach(this.shrink, rough.target)
      this.bind(this.shrink, 'source', rough.glow)
      this.draw(this.shrink, this.quarter)
      this.reach(this.descend, this.quarter)
      this.scatter()
      this.reach(this.gather, this.levels)
      this.draw(this.gather, this.spread)
      this.blur.uniforms.step?.value.set(1 / this.occlusion.width, 0)
      this.draw(this.blur, this.occlusion)
      this.reach(this.soften, this.spread)
      this.soften.uniforms.step?.value.set(0, 1 / this.occlusion.height)
      this.draw(this.soften, smooth.target)
      this.compose(camera, smooth.glow, smooth.shade, beams)
"""+s[b:]
sub("""  private texel(material: THREE.ShaderMaterial, source: THREE.WebGLRenderTarget) {
    this.bind(material, 'source', source.texture)
""","""  private reach(material: THREE.ShaderMaterial, source: THREE.WebGLRenderTarget) {
""")
sub("""      this.bright,
      this.shrink,
      this.grow,
      this.veil,
      this.soften,
""","""      this.shrink,
      this.descend,
      this.gather,
      this.veil,
      this.blur,
      this.soften,
""")
sub("    this.quad.dispose()\n    this.exposure","    this.quad.dispose()\n    this.patches.geometry.dispose()\n    this.exposure")
sub("function blank(level","""const sheetSize = new THREE.Vector4()

function scratchSheet({ width, height }: { width: number; height: number }) {
  return sheetSize.set(width, height, width, height)
}

function blank(level""")
open(p,'w').write(s)
