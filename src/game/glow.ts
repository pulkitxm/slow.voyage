import * as THREE from 'three'

export const glowTaps = { shrink: 0.75, grow: 0.577, small: 3, gutter: 2 } as const

export const glowSpread = [
  {
    outer: [0.306513, -0.573086, 0.344864, -0.063243],
    inner: [0.402022, 0.219257, -0.534592, 0.189728],
  },
  {
    outer: [0.291273, -0.441601, 0.128745, 0.039314],
    inner: [0.418164, 0.0552, -0.226165, 0.025632],
  },
] as const

function halved(kernel: Map<number, number>) {
  const next = new Map<number, number>()
  for (const [at, share] of kernel)
    for (const side of [-1, 1]) {
      const place = at * 2 + side * glowTaps.shrink
      const low = Math.floor(place - 0.5) + 0.5
      const part = place - low
      next.set(low, (next.get(low) ?? 0) + share * 0.5 * (1 - part))
      next.set(low + 1, (next.get(low + 1) ?? 0) + share * 0.5 * part)
    }
  return next
}

export function shrinkTexels(level: number) {
  let kernel = new Map([[0, 1]])
  for (let step = 0; step < level; step++) kernel = halved(kernel)
  return [...kernel].sort(([one], [other]) => one - other)
}

export function shrinkTaps(level: number) {
  const texels = shrinkTexels(level)
  const taps: [number, number][] = []
  const middle = texels.length / 2
  const join = (one: number, other: number) => {
    const [at, share] = texels[one] as [number, number]
    const [next, more] = texels[other] ?? [at, 0]
    taps.push([(at * share + next * more) / (share + more), share + more])
  }
  const paired = middle % 2 === 1 ? middle - 1 : middle
  for (let index = paired % 2; index < paired; index += 2) join(index, index + 1)
  if (paired < middle) join(middle - 1, middle)
  for (let index = texels.length - paired; index < texels.length; index += 2) join(index, index + 1)
  return taps
}

const steps = Array.from({ length: glowTaps.small }, (_, index) => shrinkTaps(index + 1))
const starts = steps.map((_, index) =>
  steps.slice(0, index).reduce((sum, taps) => sum + taps.length, 0),
)
const all = steps.flat()

export const levelsVertex = `
uniform vec4 places[${glowTaps.small}];
varying vec2 vUv;
flat out int level;
void main() {
  level = int(position.z);
  vUv = position.xy;
  gl_Position = vec4((places[level].xy + position.xy * places[level].zw) * 2.0 - 1.0, 0.0, 1.0);
}`

export const levelsFragment = `
uniform sampler2D source;
uniform vec2 texel;
varying vec2 vUv;
flat in int level;
const int starts[${glowTaps.small + 1}] = int[](${[...starts, all.length].join(', ')});
const vec2 taps[${all.length}] = vec2[](${all.map(([at, share]) => `vec2(${at.toFixed(7)}, ${share.toFixed(9)})`).join(', ')});
void main() {
  vec3 color = vec3(0.0);
  for (int row = starts[level]; row < starts[level + 1]; row++) {
    for (int column = starts[level]; column < starts[level + 1]; column++) {
      color += texture2D(source, vUv + texel * vec2(taps[column].x, taps[row].x)).rgb * (taps[column].y * taps[row].y);
    }
  }
  gl_FragColor = vec4(color, 1.0);
}`

export const gatherFragment = `
uniform sampler2D source;
uniform sampler2D detail;
uniform vec4 places[${glowTaps.small}];
uniform vec4 inner[${glowTaps.small}];
uniform vec2 texel;
varying vec2 vUv;
vec3 near(int level, vec2 at) {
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

export function levelLayout(width: number, height: number) {
  const sizes: [number, number][] = []
  let w = width
  let h = height
  for (let level = 0; level < glowTaps.small; level++) {
    w = Math.max(1, Math.floor(w / 2))
    h = Math.max(1, Math.floor(h / 2))
    sizes.push([w, h])
  }
  const [first, second, third] = sizes as [[number, number], [number, number], [number, number]]
  const aside = first[0] + glowTaps.gutter
  const above = second[1] + glowTaps.gutter
  return {
    width: aside + Math.max(second[0], third[0]),
    height: Math.max(first[1], above + third[1]),
    levels: [
      [0, 0, ...first],
      [aside, 0, ...second],
      [aside, above, ...third],
    ] as [number, number, number, number][],
  }
}

export function levelQuads() {
  const geometry = new THREE.BufferGeometry()
  const places: number[] = []
  for (let level = 0; level < glowTaps.small; level++)
    for (const [x, y] of [
      [0, 0],
      [1, 0],
      [1, 1],
      [0, 0],
      [1, 1],
      [0, 1],
    ] as const)
      places.push(x, y, level)
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(places, 3))
  return geometry
}
