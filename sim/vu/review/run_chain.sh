#!/bin/bash
export LD_LIBRARY_PATH=/home/claude/oems/opt/lib
PY=/home/claude/mm/env/bin/python
cd /home/claude/rig-iq-vu/sim/vu/review
$PY coupler3d_rev.py --name rv_b0_cap0.2_R47.9 --L 41 --lead 0 --Cc 0.2 --rport 47.9 > work/rv1.log 2>&1
$PY coupler3d_rev.py --name rv_b0_cap0.2_mitre --L 41 --lead 0 --Cc 0.2 --mitre 0.17 > work/rv2.log 2>&1
$PY coupler3d_rev.py --name rv_through_n10 --L 41 --through --ny 10 --nz 10 > work/rv3.log 2>&1
$PY coupler3d_rev.py --name rv_through_n14 --L 41 --through --ny 14 --nz 14 > work/rv4.log 2>&1
$PY coupler3d_rev.py --name rv_b0_cap0.2_n10 --L 41 --lead 0 --Cc 0.2 --ny 10 --nz 10 > work/rv5.log 2>&1
echo CHAIN_DONE > work/chain.done
