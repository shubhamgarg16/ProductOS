#!/usr/bin/env bash
# Runs unit, API, Claude-mode and evaluation tests side by side, plus the frontend type check.
cd "$(dirname "$0")/.." || exit 1
mkdir -p .local; pids=(); names=()
part() { local n="$1"; shift; ( "$@" ) > ".local/test-$n.log" 2>&1 & pids+=($!); names+=("$n"); }
py() { cd backend && TEST_DB_NAME="productos_$1_test" .venv/bin/python -m pytest -q -p no:cacheprovider "${@:2}"; }
part analysis py analysis tests/test_analysis.py
part api py api tests/test_api.py
part live py live tests/test_live.py
part plan py plan tests/test_plan.py
part products py products tests/test_products.py
part evals py evals evals
part plugin python3 -m unittest discover -s claude-plugin/tests
part privacy python3 scripts/check_repo.py
part types npm run --prefix frontend typecheck
bad=0
for i in "${!pids[@]}"; do if wait "${pids[$i]}"; then r=pass; else r=FAIL; bad=1; fi; echo "$r  ${names[$i]}: $(grep -v '^$' ".local/test-${names[$i]}.log" | tail -1)"; [ $r = pass ] || tail -40 ".local/test-${names[$i]}.log"; done
exit $bad
