import sys
sys.path.insert(0,'.review/keep')
from sheet import sheet
out,cols,scale=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]); f=sys.argv[4:]
sheet([f[i:i+cols] for i in range(0,len(f),cols)],out,scale,[[p.split('/')[-1][:-4] for p in f[i:i+cols]] for i in range(0,len(f),cols)])
