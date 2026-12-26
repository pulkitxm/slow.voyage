import sys,os
import numpy as np
from PIL import Image,ImageDraw
def sheet(rows,out,scale=1.0,labels=None):
    tiles=[[Image.open(p).convert('RGB') if isinstance(p,str) else p for p in r] for r in rows]
    w,h=[int(v*scale) for v in tiles[0][0].size]
    im=Image.new('RGB',(w*max(map(len,tiles)),(h+16)*len(tiles)))
    d=ImageDraw.Draw(im)
    for j,r in enumerate(tiles):
        for i,t in enumerate(r):
            im.paste(t.resize((w,h),Image.LANCZOS if scale<1 else Image.NEAREST),(i*w,j*(h+16)+16))
            if labels: d.text((i*w+4,j*(h+16)+2),labels[j][i],fill='white')
    os.makedirs(os.path.dirname(out) or '.',exist_ok=True); im.save(out,quality=88)
def heat(a,b,gain=6):
    x=np.abs(np.asarray(Image.open(a).convert('RGB')).astype(int)-np.asarray(Image.open(b).convert('RGB')).astype(int)).max(axis=2)
    return Image.fromarray(np.clip(x*gain,0,255).astype('uint8')).convert('RGB')
if __name__=='__main__':
    out=sys.argv[1]; box=None; args=sys.argv[2:]
    names=args
    rows=[];labels=[]
    for n in names:
        a,b=[f'.review/shots/stills/{n}-{k}.png' for k in('18','23')]
        rows.append([a,b,heat(a,b)]);labels.append([n+' before','after','difference x6'])
    sheet(rows,out,0.5,labels)
