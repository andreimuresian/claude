#!/bin/bash
# usage: run_jobs.sh jobs_file out_file
cd /home/user/claude/results/madrid/m1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MS=1.4
JOBS=offline_gap10/$1; OUT=offline_gap10/$2; touch $OUT
one(){ G=$1 B=$2 CW=$3 CH=$4 M=$5 W=$6
  key="\"gap\": $(python3 -c "print(float('$G'))"), \"buf\": $(python3 -c "print(float('$B'))")"
  grep -qF "$key" $OUT && grep -F "$key" $OUT | grep -qF "\"wg\": $(python3 -c "print(float('$W'))")" && return
  r=$(WG=$W timeout 2400 python3 run_m1.py $G $B $CW $CH $M 2>&1 | grep '^RESULT')
  if [ -n "$r" ]; then echo "$r" >> $OUT; else echo "FAIL $*" >> offline_gap10/fails.txt; fi; }
export -f one; export OUT
cut -d' ' -f1-6 $JOBS | xargs -P 3 -L 1 bash -c 'one "$@"' _
echo DONE $1
