#!/bin/bash
# Run all 3-D cases sequentially (each ~3 min on 2 CPUs). Usage: ./run_all.sh [batch1|batch2]
export LD_LIBRARY_PATH=/home/claude/oems/opt/lib
PY=/home/claude/mm/env/bin/python
cd "$(dirname "$0")"
run() { n=$1; shift; [ -f data/$n.npz ] && [ -z "$FORCE" ] && { echo "skip $n"; return; }; $PY -u coupler3d.py --name $n "$@" > work/$n.log 2>&1; tail -1 work/$n.log; }
if [ "$1" = batch1 ]; then
  run through41 --through --L 41
  run plain41   --L 41
  run plain57   --L 57.6
  for c in 0.05 0.1 0.15 0.2 0.25 0.3 0.4; do run cap${c}_41 --L 41 --Cc $c; done
fi
if [ "$1" = batch2 ]; then   # SMA launch approximation; BEST=<pF> passed in the environment
  run through41_sma0.4 --through --L 41 --sma 0.4
  for s in 0.3 0.4 0.5; do run cap${BEST}_sma${s} --L 41 --Cc $BEST --sma $s; done
  run plain41_sma0.4 --L 41 --sma 0.4
fi
if [ "$1" = batch3 ]; then   # finer bridge-C values around the optimum
  for c in 0.175 0.225 0.35; do run cap${c}_41 --L 41 --Cc $c; done
fi
if [ "$1" = batch4 ]; then   # diagnostics at C = 0.2 pF: lead geometry and mesh convergence
  run diag_yp4_cap0.2   --L 41 --Cc 0.2 --yp -4
  run diag_lead1.5_cap0.2 --L 41 --Cc 0.2 --lead 1.5
  run diag_fine_cap0.2  --L 41 --Cc 0.2 --ny 8 --nz 8 --hx 0.5
fi
if [ "$1" = batch5 ]; then   # secondary bends away (90 deg, un-mitred) right at the ends of the 41 mm coupled section (lead = 0)
  run b0_plain41 --L 41 --lead 0
  for c in 0.1 0.15 0.2 0.25 0.3; do run b0_cap${c}_41 --L 41 --lead 0 --Cc $c; done
fi
if [ "$1" = batch6 ]; then   # bend0 family: finer C and SMA approximation
  for c in 0.175 0.225; do run b0_cap${c}_41 --L 41 --lead 0 --Cc $c; done
  for s in 0.3 0.4 0.5; do run b0_cap0.2_sma${s} --L 41 --lead 0 --Cc 0.2 --sma $s; done
  run b0_plain41_sma0.4 --L 41 --lead 0 --sma 0.4
fi
