#!/bin/bash
# board.sh <storyboard.json> <out.png> [n] [width] : quick visual check sheet of a storyboard
set -e; sb=$1; out=$2; n=${3:-10}; w=${4:-250}; d=$(mktemp -d); cd "$(dirname "$0")/.."
node engine/core/cli.ts compile "$sb" $d/p.json >$d/c.json 2>/dev/null
fr=$(python -c "import json;N=json.load(open('$d/p.json'))['frames'];print(','.join(str(int((i+.5)*N/$n)) for i in range($n)))")
python engine/blender/render.py $d/p.json $d/f --width $w --samples 4 --frames $fr >$d/log 2>&1 || { tail -5 $d/log; exit 1; }
python scripts/sheet.py "$out" $n $(ls $d/f/*.png); rm -rf $d
