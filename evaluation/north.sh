#!/usr/bin/env bash
set -euo pipefail
"$1" 180 0 -3 >"$TEST_TMPDIR/actual"
grep -v '^#' "$2" >"$TEST_TMPDIR/expected"
diff -u "$TEST_TMPDIR/expected" "$TEST_TMPDIR/actual"
