#!/usr/bin/env bash
set -euo pipefail
plan=$1
courses=$(dirname "$2")
oblique=$courses/oblique.course
ledge=$courses/ledge.course
wr10=wr,wr,wr,wr,wr,wr,wr,wr,wr,wr

# A search charges its budget, and prints a route anyone can replay.
[[ $("$plan" "$oblique" --limit 5) == $'steps 5\nconditional flat lower 12 upper unknown' ]]
"$plan" "$oblique" --limit 12 | grep -qx 'conditional flat lower 12 upper 12 gap 0'
"$plan" "$courses/runup.course" --limit 20000 | grep -q '^vertical lower 9 upper 10 gap 1$'
"$plan" "$courses/ceiling.course" --limit 20000 | grep -qx 'upper 7'
"$plan" "$courses/step.course" --replay war45,war,war,war0,war45,wr8.46581 |
    awk 'NR==5 && ($8!=1 || $11!=0) {exit 1} END {if (NR!=6 || $11!=1) exit 1}'

# Planning can begin from any state that replay prints, even in mid-air.
flying=$("$plan" "$courses/turn.course" --replay "wrj-10,war35,war,war,war" | tail -1 | cut -d' ' -f2-10 | tr ' ' ,)
route=$("$plan" "$courses/turn.course" --from "$flying" --limit 100000 | sed -n 's/^route .*--replay //p' | tail -1)
"$plan" "$courses/turn.course" --from "$flying" --replay "$route" | awk 'END {exit !$11}'
# With the last word too, the rest of a replay is the same to the last bit.
held="wrj-10,warc35,warcj,sac,wj,warcj,wrj/20,wr"
half=$("$plan" "$courses/turn.course" --replay "$held" | awk 'NR==4 {print $2,$3,$4,$5,$6,$7,$8,$9,$10,$12}')
diff <("$plan" "$courses/turn.course" --replay "$held" | tail -4 | cut -d' ' -f2-) \
    <("$plan" "$courses/turn.course" --from "$half" --replay "wj35,warcj,wrj/20,wr" | cut -d' ' -f2-)

# Verification needs only the course and the route.
[[ $("$plan" "$oblique" --verify "wrj-28.65,wr,$wr10") == 'conditional flat lower 12 upper 12 gap 0' ]]
[[ $("$plan" "$ledge" --verify wrj,wr,wr,wr,wr,wr,wr,wr,wr) == 'vertical lower 9 upper 9 gap 0' ]]
# Moving the last block one row closer admits the two immediate jumps.
for name in stair-turn stair-fork; do
    turn=$courses/$name.course
    short=$courses/$name-short.course
    "$plan" "$turn" --limit 0 | grep -qx 'turn lower 19 upper unknown'
    word=$(awk '/^# best / {print $4}' "$turn")
    "$plan" "$turn" --verify "$word" | grep -qx 'turn lower 19 upper 19 gap 0'
    # Sneaking on the landing still wins. The bound also covers every
    # competing route that sneaks earlier, even on both landings.
    sneaking="${word%,*},c${word##*,}"
    "$plan" "$turn" --verify "$sneaking" | grep -qx 'turn lower 19 upper 19 gap 0'
    if "$plan" "$turn" --verify "${word#*,}"; then exit 1; fi
    "$plan" "$short" --verify "$(awk '/^# best / {print $4}' "$short")" | grep -qx 'vertical lower 18 upper 18 gap 0'
done
# A diagonal neighbor can supply the landing one tick before the goal check.
"$plan" "$courses/stair-transfer.course" --limit 20000 | grep -qx 'vertical lower 18 upper 18 gap 0'
for name in stair-transfer-bare stair-late-turn; do
    file=$courses/$name.course
    "$plan" "$file" --verify "$(awk '/^# best / {print $4}' "$file")" | grep -qx 'turn lower 19 upper 19 gap 0'
done
# The layout has to stay fixed.
moving=$(mktemp)
trap 'rm -f "$moving"' EXIT
# Closer faces on either rise can stop one axis of motion.
for block in "stone 1 1 0" "stone 3 2 -1"; do
    cat "$courses/stair-turn.course" >"$moving"
    echo "$block" >>"$moving"
    "$plan" "$moving" --limit 0 | grep -qx 'vertical lower 18 upper unknown'
done
cat "$turn" >"$moving"
echo 'later air 2 1 2' >>"$moving"
if "$plan" "$moving" --verify "$word"; then exit 1; fi
"$plan" "$moving" --limit 0 | grep -qx 'upper unknown'
for route in "wrj-28.65,$wr10" "wrj-28.65,wr,wr,$wr10" "wrj-27,wr,$wr10" "wr-28.65,wrj,$wr10"; do
    if "$plan" "$oblique" --verify "$route"; then exit 1; fi
done
# One stone in the gap permits a run, so the jump is no longer provably best.
jump=wrj-31.95,wr,$wr10
"$plan" "$oblique" --verify "$jump"
if "$plan" "$courses/bridge.course" --verify "$jump"; then exit 1; fi

echo "$jump" >"$moving"
diff <("$plan" "$oblique" --replay "$jump") <("$plan" "$oblique" --replay "@$moving")
"$plan" "$oblique" --horizon 1000000000 --limit 12 | grep -qx 'conditional flat lower 12 upper 12 gap 0'

for args in "--limit" "--horizon -1" "--replay w --limit 5" "--limit 5 --replay w" "--grid" "--replay wr/91" "--replay ws"; do
    if "$plan" "$oblique" $args; then exit 1; fi
done

# A frozen Minecraft trace guards the movement bits without the game.
"$plan" "$courses/north.course" --replay "wrj180,wr,$wr10" | cut -d' ' -f1-8 | diff -u <(grep -v '^#' "$3") -
