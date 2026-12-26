p='src/game/cinema.ts'
s=open(p).read()
def sub(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:80])
    s=s.replace(a,b)
a=s.index("const softenChunk = `"); b=s.index("const occlusionTurns")
s=s[:a]+"""const softenSteps = [-3, -1, 0, 1, 3]

export const softenTaps = softenSteps.flatMap((x, column) =>
  softenSteps.flatMap((y, row) =>
    (column + row) % 2 || (x === 0 && y === 0) ? [] : [[x, y, x === 0 || y === 0 ? 2 : 1]],
  ),
)

"""+s[b:]
a=s.index("  private blur = pass("); b=s.index("  private soften = join(")
s=s[:a]+s[b:]
sub("""${softenChunk}
uniform sampler2D spread;""","""uniform sampler2D source;
uniform vec2 step;
varying vec2 vUv;
${packChunk}
const vec3 spots[${softenTaps.length}] = vec3[](${softenTaps.map((tap) => `vec3(${tap.map((value) => value.toFixed(1)).join(', ')})`).join(', ')});
vec4 softened() {
  vec4 centre = texture2D(source, vUv);
  vec2 total = vec2(centre.r * 4.0, unpacked(centre.ba));
  vec2 weight = vec2(4.0, 1.0);
  for (int index = 0; index < ${softenTaps.length}; index++) {
    vec3 spot = spots[index];
    vec4 tap = texture2D(source, vUv + step * spot.xy);
    vec2 match = 1.0 - smoothstep(vec2(0.0), vec2(${((hazeLayer.occlusionMatch * cinemaLook.occlusionFade[1]) / shaftLook.reach).toFixed(5)}, ${shaftLook.match.toFixed(3)}), vec2(abs(tap.g - centre.g)));
    match.x *= spot.z;
    total += vec2(tap.r, unpacked(tap.ba)) * match;
    weight += match;
  }
  total /= weight;
  return vec4(total.x, centre.g, packed(total.y));
}
uniform sampler2D spread;""")
sub("source: { value: this.occlusion.texture },","source: { value: this.rough.shade },")
sub("  private occlusion = layer()\n","")
sub("      this.occlusion,\n","")
sub("[this.rough.target, this.occlusion, this.smooth.target]","[this.rough.target, this.smooth.target]")
sub("""    for (const material of [this.shrink, this.gather, this.blur])
      this.draw(material, this.occlusion)
""","""    for (const material of [this.shrink, this.gather]) this.draw(material, this.quarter)
""")
sub("""      this.blur.uniforms.step?.value.set(1 / this.occlusion.width, 0)
      this.draw(this.blur, this.occlusion)
""","")
sub("set(0, 1 / this.occlusion.height)","set(1 / rough.target.width, 1 / rough.target.height)")
sub("      this.blur,\n","")
a=s.index("function layer() {"); b=s.index("function joined() {")
s=s[:a]+s[b:]
open(p,'w').write(s)
