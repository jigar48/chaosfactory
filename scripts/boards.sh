#!/bin/bash
# boards.sh <dir> [ids...] : two sheets at a time
d=$1; shift; cd "$(dirname "$0")/.."; mkdir -p $d
node -e "const l=JSON.parse(require('child_process').execSync('node engine/core/cli.ts launch 2>/dev/null',{maxBuffer:1e9}));for(const x of l){require('fs').writeFileSync('$d/'+x.blueprint+'.json',JSON.stringify(x.storyboard));if(!x.ok||x.issues.length)console.log(x.blueprint,JSON.stringify(x.issues))}"
[ $# = 0 ] && set -- $(ls $d/*.json | xargs -n1 basename | sed 's/.json//')
printf '%s\n' "$@" | xargs -P2 -I{} bash -c "scripts/board.sh $d/{}.json $d/{}.png 12 250 || echo FAIL {}"
