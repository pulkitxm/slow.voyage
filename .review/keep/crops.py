import sys,glob,os
sys.path.insert(0,'.review/keep')
from diff import diff
from sheet import sheet,heat
from PIL import Image
out,folder,a,b=sys.argv[1:5]; pats=sys.argv[5:]
rows=[];labels=[]
for pat in pats:
    for p in sorted(glob.glob(f'{folder}/{pat}-{a}.png')):
        q=p[:-len(f'{a}.png')]+f'{b}.png'
        if not os.path.exists(q): continue
        _,m,mx,x,y,_=diff(p,q)
        im=Image.open(p); W,H=im.size
        l=min(max(0,x-72),W-160); t=min(max(0,y-37),H-90)
        box=(l,t,l+160,t+90)
        rows.append([Image.open(f).convert('RGB').crop(box).resize((640,360),Image.NEAREST) for f in(p,q)]+[heat(p,q).crop(box).resize((640,360),Image.NEAREST)])
        n=os.path.basename(p)[:-len(a)-5]; labels.append([f'{n} before, block {mx:.1f} at {x},{y}','after','difference x6'])
sheet(rows,out,1,labels)
