#!/usr/bin/env bash
# Hold the forecast of water and lava against what a real server did, as recorded by
# ./stride live --record 200 --rate 20 evaluation/pilot/flows
set -euo pipefail
pilot=$1; shift
for course; do
    "$pilot" flow "$course" 215 | awk -v name="$course" '
        # Each cell goes through a row of states, and each comes at some tick.
        function add(who, t, what, at) {
            if (last[who, at] == what) return
            last[who, at] = what; cells[at]
            n = ++count[who, at]; state[who, at, n] = what; when[who, at, n] = t
        }
        NR == FNR { if ($4 > -8 && $1 <= 215) add("ours", $1, $2, $3 " " $4 " " $5); next }
        { add("game", $1, $2, $3 " " $4 " " $5) }
        END {
            for (at in cells) {
                all++; same = 1
                for (i = 1; i <= count["game", at]; i++) {
                    off = when["game", at, i] - when["ours", at, i]
                    if (state["ours", at, i] != state["game", at, i] || off * off > 4) same = 0
                }
                # The recording ends a little earlier.
                for (; i <= count["ours", at]; i++) if (when["ours", at, i] < 190) same = 0
                good += same
            }
            printf "%s: %d of %d cells as in the game\n", name, good, all
            exit good < 0.98 * all
        }' - "${course%.course}.heard"
done
