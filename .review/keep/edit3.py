p='src/game/glow.ts'
s=open(p).read()
s=s.replace("export const glowSpread = [0.577, 0.677, 0.7] as const\n","""export const glowSpread = [
  {
    outer: [0.306513, -0.573086, 0.344864, -0.063243],
    inner: [0.402022, 0.219257, -0.534592, 0.189728],
  },
  {
    outer: [0.291273, -0.441601, 0.128745, 0.039314],
    inner: [0.418164, 0.0552, -0.226165, 0.025632],
  },
] as const
""")
a=s.index("vec3 spread(int level, float reach)"); b=s.index("export function levelLayout")
s=s[:a]+"""vec3 near(int level, vec2 at) {
  return texture2D(source, clamp(places[level].xy + at * texel, inner[level].xy, inner[level].zw)).rgb;
}
vec3 four(int level, vec2 low, vec2 high, vec2 share) {
  return mix(
    mix(near(level, high), near(level, vec2(low.x, high.y)), share.x),
    mix(near(level, vec2(high.x, low.y)), near(level, low), share.x),
    share.y
  );
}
vec2 curve(vec4 shape, vec2 part) {
  return shape.x + part * (shape.y + part * (shape.z + part * shape.w));
}
vec3 wide(int level, vec4 outer, vec4 middle) {
  vec2 spot = vUv * places[level].zw / texel - 0.5;
  vec2 base = floor(spot);
  vec2 part = spot - base;
  vec2 second = curve(middle, part);
  vec2 low = curve(outer, part) + second;
  vec2 fourth = curve(outer, 1.0 - part);
  vec2 high = curve(middle, 1.0 - part) + fourth;
  return four(level, base - 0.5 + second / low, base + 1.5 + fourth / high, low);
}
void main() {
  vec2 spot = vUv * places[0].zw / texel;
  vec3 color = four(0, spot - ${glowTaps.grow.toFixed(3)}, spot + ${glowTaps.grow.toFixed(3)}, vec2(0.5));
  color += ${glowSpread.map(({ outer, inner }, index) => `wide(${index + 1}, vec4(${outer.map((value) => value.toFixed(6)).join(', ')}), vec4(${inner.map((value) => value.toFixed(6)).join(', ')}))`).join(' + ')};
  gl_FragColor = vec4(color + texture2D(detail, vUv).rgb, 1.0);
}`

"""+s[b:]
a=s.index("const corners = ["); b=s.index("export const gatherFragment")
s=s[:a]+s[b:]
open(p,'w').write(s)
