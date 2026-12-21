#!/usr/bin/env bash
set -euo pipefail
plan=$1
courses=$(dirname "$2")
short=$("$plan" "$courses/drop.course" --limit 5)
grep -qx 'steps 5 refinement 0 horizon 128' <<<"$short"
grep -q 'upper unknown$' <<<"$short"
long=$("$plan" "$courses/runway.course" --limit 120)
grep -q '^route 120 at 120 ' <<<"$long"
for file in "$courses"/*.course; do
    result=$("$plan" "$file" --limit 100000)
    word=$(awk '/^route / { w=$6 } END { print w }' <<<"$result")
    [[ -n $word ]]
    "$plan" "$file" --replay "$word" | awk -v n="${#word}" '$11 != (NR==n) {exit 1} END {if (NR!=n) exit 1}'
done
if "$plan" "$courses/drop.course" --replay gg; then exit 1; fi
if "$plan" "$courses/drop.course" --horizon 513; then exit 1; fi

# The independent checker can close the gap before any refinement.
corner=$courses/corner.course
result=$("$plan" "$corner" --limit 17)
grep -qx 'steps 17 refinement 0 horizon 128' <<<"$result"
grep -qx 'certified corner lower 3 upper 3 gap 0' <<<"$result"
verified=$("$plan" "$corner" --verify 777)
grep -qx "certified corner lower 3 upper 3 gap 0" <<<"$verified"
for word in 88 8888 000 8g8 '8!8'; do
    if "$plan" "$corner" --verify "$word"; then exit 1; fi
done
if "$plan" "$courses/drop.course" --verify 888; then exit 1; fi

# One vertical proof covers multiple routes, layouts and launch headings.
ledge=$courses/ledge.course
stairs=$courses/stairs.course
result=$("$plan" "$ledge" --limit 9)
grep -qx 'steps 9 refinement 0 horizon 128' <<<"$result"
grep -qx 'vertical lower 9 replayed upper 9 gap 0' <<<"$result"
result=$("$plan" "$ledge" --verify g00000000)
grep -qx 'vertical lower 9 replayed upper 9 gap 0' <<<"$result"
result=$("$plan" "$stairs" --limit 18)
grep -qx 'steps 18 refinement 0 horizon 128' <<<"$result"
grep -qx 'vertical lower 18 replayed upper 18 gap 0' <<<"$result"
result=$("$plan" "$stairs" --verify n88888888n88888888)
grep -qx 'vertical lower 18 replayed upper 18 gap 0' <<<"$result"
for word in g9999999 g999999999 gg9999999 k99999999; do
    if "$plan" "$ledge" --verify "$word"; then exit 1; fi
done
result=$("$plan" "$ledge" --limit 8)
grep -qx 'vertical lower 9 upper unknown' <<<"$result"
result=$("$plan" "$stairs" --horizon 17)
grep -qx 'steps 0 refinement 0 horizon 17' <<<"$result"
grep -qx 'vertical lower 18 upper unknown' <<<"$result"
result=$("$plan" "$courses/runup.course" --limit 35)
grep -qx 'vertical lower 9' <<<"$result"
grep -qx 'conditional lower 9 upper 11 gap 2' <<<"$result"
if "$plan" "$courses/runup.course" --verify 99g99999999; then exit 1; fi
result=$("$plan" "$courses/ceiling.course" --limit 7)
grep -qx 'route 7 at 7 --replay g999999' <<<"$result"
if "$plan" "$courses/ceiling.course" --verify g99999999; then exit 1; fi

# The route line carries all settings needed to reproduce its mouse input.
oblique=$courses/oblique.course
result=$("$plan" "$oblique" --mouse 0.5 --max-dx 200 --limit 12)
closed='conditional flat lower 12 replayed upper 12 gap 0'
grep -qx "$closed" <<<"$result"
grep -qx 'steps 12 horizon 128' <<<"$result"
word=j-191,f0,f0,f0,f0,f0,f0,f0,f0,f0,f0,f0
[[ $("$plan" "$oblique" --mouse 0.5 --max-dx 200 --verify "$word") == "$closed" ]]
for miss in "${word%,f0}" "$word,f0" "${word/-191/-181}" "${word/f0/j0}"; do
    if "$plan" "$oblique" --mouse 0.5 --verify "$miss"; then exit 1; fi
done
if "$plan" "$oblique" --mouse 0.5 --max-dx 190 --verify "$word"; then exit 1; fi
if "$plan" "$oblique" --mouse 0.5 --yaw 90 --verify "$word"; then exit 1; fi
if "$plan" "$oblique" --mouse 1 --verify "$word"; then exit 1; fi
if "$plan" "$corner" --mouse 0.5 --verify "$word"; then exit 1; fi
"$plan" "$oblique" --mouse 0.5 --horizon 11 --limit 0 |
    grep -qx 'conditional flat lower 12 upper unknown'
read -ra replay <<<"$(awk '/^route / { sub(/^route 12 at 12 /,""); print }' <<<"$result")"
"$plan" "$oblique" "${replay[@]}" |
    awk 'NF != 12 || $11 != (NR==12) || $12 != -1041943755 {exit 1} END {if (NR!=12) exit 1}'
for word in j-201 f201 f-2147483648 j0,j0 f f0, 777 x0; do
    if "$plan" "$oblique" --mouse 0.5 --max-dx 200 --replay "$word"; then exit 1; fi
done
if "$plan" "$corner" --mouse 0.5 --verify 777; then exit 1; fi
if "$plan" "$oblique" --yaw 0 --replay 0; then exit 1; fi
if "$plan" "$oblique" --mouse 1.1 --replay f0; then exit 1; fi
# Start facing away. The planner needs several ticks to turn.
result=$("$plan" "$oblique" --mouse 0.5 --max-dx 200 --yaw 90 --limit 10000)
read -ra replay <<<"$(awk '/^route / {sub(/^route [0-9]+ at [0-9]+ /,""); w=$0} END {print w}' <<<"$result")"
[[ ${#replay[@]} == 8 ]]
"$plan" "$oblique" "${replay[@]}" | awk 'END {if ($11!=1) exit 1}'

# One empty row still permits a grounded step. The 12-tick rule must decline.
step=$courses/step.course
"$plan" "$step" --mouse 0.5 --replay l300,l0,l0,l0,l0,l0 |
    awk 'NR==5 && ($8!=1 || $11!=0) {exit 1} END {if (NR!=6 || $11!=1) exit 1}'
# At the same yaw the same jump wins both courses, but only one
# has clear rows. A single intermediate block admits a faster run.
jump=j-213,f0,f0,f0,f0,f0,f0,f0,f0,f0,f0,f0
bridge=$courses/bridge.course
[[ $("$plan" "$oblique" --mouse 0.5 --verify "$jump") == "$closed" ]]
"$plan" "$bridge" --mouse 0.5 --replay "$jump" | awk 'END {if ($11!=1) exit 1}'
if "$plan" "$bridge" --mouse 0.5 --verify "$jump"; then exit 1; fi
"$plan" "$bridge" --mouse 0.5 --replay f-213,f0,f0,f0,f0,f0,f0,f0,f0,f0,f0 |
    awk '$11 != (NR==11) {exit 1} END {if (NR!=11) exit 1}'
