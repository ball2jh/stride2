#!/usr/bin/env bash
set -euo pipefail
plan=$PWD/$1
cd "$(dirname "$0")"
./run --plan "$plan" --check jumps routes heldout maps mixed chains long terrain
./legs --plan "$plan" --check
# A cheap search on easy jumps also exercises the scoreboard.
./run --plan "$plan" jumps/linear | grep -q '^all  *9/10 '
# A damaged route must fail.
sed 's/^# best \([0-9]*\) \([^,]*\),/# best \1 x,/' jumps/linear/gap-3.course >"$TEST_TMPDIR/broken.course"
if ./run --plan "$plan" --check "$TEST_TMPDIR/broken.course"; then exit 1; fi

# This long chain needs another approach when a landing leaves no way on.
# Check the first finish within budget, including its complete input trail.
chain=long/lc-rank-iii/1.course
result=$("$plan" "$chain" --limit 400000)
read -r _ ticks _ steps _ word < <(awk '/^route / {print; exit}' <<<"$result")
((steps <= 400000))
"$plan" "$chain" --replay "$word" |
    awk -v n="$ticks" '$11 != (NR == n) { exit 1 } END { if (NR != n) exit 1 }'
