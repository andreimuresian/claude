#!/bin/bash
cd /home/user/claude/results/madrid/m1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 WL=1.36 NMODES=10 NGUESS=1.945 NWIN=0.12
one(){ MS=$7 WG=$6 timeout 1500 python3 run_m1.py $1 $2 $3 $4 $5 > /tmp/claude-0/s/040674160421/scratchpad/pilot/x_g$1_b$2_w$6_ms$7.log 2>&1; }
export -f one
xargs -P 4 -L 1 bash -c 'one "$@"' _ < oband1360/pilot2_jobs.txt
