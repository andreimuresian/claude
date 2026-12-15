#!/bin/bash
cd /home/user/claude/results/trail_madrid
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
touch results.txt
run(){ sec=$1; shift; key="$sec $*"; grep -qF "\"sec\": \"$sec\", \"wg\": 1.0, \"gbot\": $1" results.txt 2>/dev/null && grep -qF "\"h1\": $3, \"w1\": $4" results.txt && return
  out=$(SEC=$sec timeout 1800 python3 run_trail.py "$@" 2>&1 | grep RESULT); [ -n "$out" ] && echo "${out#RESULT }" >> results.txt || echo "FAIL $key" >> fails.txt; }
export -f run
cat jobs_B.txt jobs_A.txt | xargs -P 3 -L 1 bash -c 'run "$@"' _
echo ALLDONE
