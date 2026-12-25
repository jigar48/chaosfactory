#!/bin/bash
# One real frame from the middle of every showcase action. showcase_check.sh <plans_dir> <category numbers...>
P=$1; shift; cd "$(dirname "$0")/.."
for i in "$@"; do d=$(mktemp -d); node engine/core/cli.ts compile $P/showcase-$i.json $d/p.json >/dev/null 2>&1; fr=$(python -c "import json;c=json.load(open('$P/caps.json'))['showcase-$i']['cap'];print(','.join(str(int((x['t']+.2+(x['d']-.45)*.5)*12)) for x in c))"); python engine/blender/render.py $d/p.json $d/f --width 220 --samples 2 --frames $fr >$d/log 2>&1 || tail -3 $d/log; python scripts/sheet.py $P/check$i.png 10 $(ls $d/f/*.png); rm -rf $d; done
