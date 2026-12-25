#!/usr/bin/env bash
set -euo pipefail
plan=$PWD/$1
cd "$(dirname "$0")"
./run --plan "$plan" --check jumps routes heldout maps mixed chains long terrain
# A cheap search on easy jumps also exercises the scoreboard.
./run --plan "$plan" jumps/linear | grep -q '^all  *9/10 '
# A damaged route must fail.
sed 's/^# best \([0-9]*\) \([^,]*\),/# best \1 x,/' jumps/linear/gap-3.course >"$TEST_TMPDIR/broken.course"
if ./run --plan "$plan" --check "$TEST_TMPDIR/broken.course"; then exit 1; fi
