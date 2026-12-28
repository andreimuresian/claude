#!/bin/bash
# buffer 0-40 nm: loss vs gap, and vs signal-electrode width (standing-wave test)
cd /home/user/claude/results/madrid/m1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MS=1.4 WL=1.36 NMODES=16 NGUESS=1.945 NWIN=0.12
one(){ WG=$7 timeout 1500 python3 run_m1.py $1 $2 $3 $4 $5 $6 > /tmp/claude-0/s/040674160421/scratchpad/pilot/z_g$1_b$2_s$6.log 2>&1; }
export -f one
xargs -P 4 -L 1 bash -c 'one "$@"' _ < oband1360/pilot3_jobs.txt
