d=.review/$1; mkdir -p $d; shift
for f in "$@"; do cp src/game/$f.ts $d/; done
for f in $d/*.ts; do
  sed -i "s#from '\./\([a-z-]*\)'#from '../../src/game/\1'#" $f
  for g in $d/*.ts; do n=$(basename $g .ts); sed -i "s#from '../../src/game/$n'#from './$n'#" $f; done
done
