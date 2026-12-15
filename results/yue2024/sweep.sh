#!/bin/bash
cd /home/user/claude/results/yue2024
for H1 in 0.6 0.45 0.8 1.0; do for G in 4 4.5 5 5.5 6; do
  f=sweep/G${G}_H${H1}.json; [ -f $f ] && continue
  timeout 1500 python3 sim.py GBOT=$G H1=$H1 > /dev/null 2>&1 && cp result.json $f
  echo "done G=$G H1=$H1"
done; done
