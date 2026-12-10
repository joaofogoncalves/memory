#!/bin/bash
# Usage: all.sh [chart-filter] [theme-filter]
S=/private/tmp/claude-501/s/325297222241/scratchpad/chart-examples
A=content/articles/2026
cd /Users/joaogoncalves-tribe/Workspace/memory
# name | template | spec | world | width height scale
CHARTS="
contribution|bar|$A/05/2026-05-14-lead-time-is-the-wrong-half/media/contribution.json|lead-time|1600 900 2
floor-and-ceiling|feature-compare|$A/05/2026-05-26-the-real-ai-skill-isnt-prompting/media/floor-and-ceiling.json|real-ai-skill|1280 720 2.5
contract-two-surfaces|flow|$A/06/28-two-features-one-contract/media/contract-two-surfaces.json|two-features|1280 720 2.5
four-shapes|radar|$A/12/07-the-nurse-is-harder-to-replace-than-the-neurosurgeon/media/four-shapes.json|nurse|1600 900 2
"
echo "$CHARTS" | while IFS='|' read name tpl spec world size; do
  [ -z "$name" ] && continue
  [ -n "$1" ] && [ "$1" != "all" ] && [ "$1" != "$name" ] && continue
  set -- "${1:-all}" "${2:-all}" $size
  for v in original:original a:house b:$world:page b-read:$world:read; do
    suffix=${v%%:*}; theme=${v#*:}
    [ "$2" != "all" ] && [ "$2" != "$suffix" ] && continue
    node $S/render-themed.mjs --template=$tpl --data=$spec --output=$S/out/$name-$suffix.webp --theme=$theme --width=$3 --height=$4 --scale=$5 2>&1
  done
done
