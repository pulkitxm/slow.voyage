import shutil,os,re
src=open('.review/v2/cinema.ts').read()
def make(name,taps):
    d='.review/'+name; shutil.rmtree(d,ignore_errors=True); shutil.copytree('.review/v2',d)
    s=src
    n=len(taps)
    body='''const softenChunk = `
uniform sampler2D source;
uniform vec2 step;
varying vec2 vUv;
${packChunk}
const vec4 spots[%d] = vec4[](%s);
vec4 softened() {
  vec4 centre = texture2D(source, vUv);
  vec2 total = vec2(centre.r * 4.0, unpacked(centre.ba));
  vec2 weight = vec2(4.0, 1.0);
  for (int index = 0; index < %d; index++) {
    vec4 tap = texture2D(source, vUv + step * spots[index].xy);
    float gap = abs(tap.g - centre.g);
    vec2 match = (1.0 - smoothstep(vec2(0.0), vec2(${((hazeLayer.occlusionMatch * cinemaLook.occlusionFade[1]) / shaftLook.reach).toFixed(5)}, ${shaftLook.match.toFixed(3)}), vec2(gap))) * spots[index].zw;
    total += vec2(tap.r, unpacked(tap.ba)) * match;
    weight += match;
  }
  total /= weight;
  return vec4(total.x, centre.g, packed(total.y));
}`
'''%(n,', '.join('vec4(%.1f, %.1f, %.1f, %.1f)'%t for t in taps),n)
    a=s.index('const softenChunk = `'); b=s.index('const occlusionTurns')
    s=s[:a]+body+'\n'+s[b:]
    s=s.replace("source: { value: this.occlusion.texture },","source: { value: this.rough.shade },")
    s=s.replace("      this.draw(this.blur, this.occlusion)\n","")
    s=s.replace("this.soften.uniforms.step?.value.set(0, 1 / this.occlusion.height)","this.soften.uniforms.step?.value.set(1 / this.occlusion.width, 1 / this.occlusion.height)")
    open(d+'/cinema.ts','w').write(s)
off=[-3,-1,0,1,3]
w=lambda v:2 if v==0 else 1
full=[(x,y,w(x)*w(y),1) for x in off for y in off if (x,y)!=(0,0)]
make('f25',full)
make('q12',[(x,y,w(x)*w(y),1) for x in off for y in off if (x,y)!=(0,0) and ((off.index(x)+off.index(y))%2==0)])
make('g16',[(sx*a,sy*b,2,1.5) for a in (1,2) for b in (1,2) for sx in (-1,1) for sy in (-1,1)])
make('g16w',[(x,y,2,1.5) for x in (-3,-2,1,2) for y in (-2,-1,2,3)])
