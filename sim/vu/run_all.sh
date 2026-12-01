#!/bin/bash
# Re-run everything (about 3 minutes). Needs numpy scipy matplotlib (scikit-rf is not required by these scripts).
set -e; cd "$(dirname "$0")"; mkdir -p data plots
python3 fdsolver.py          # self-test vs Hammerstad-Jensen
python3 t1_sweep.py          # even/odd modes vs gap (FD solver)
python3 t1_coupler.py        # plain coupler vs L
python3 t1_fixes.py          # compensation / wiggly / stripline / power
python3 t1_joint.py; python3 t1_refine.py
python3 t1_final.py          # frozen design + plots (also feeds tasks 3-5)
python3 t2_diplexer.py
python3 t3_detector.py; python3 t3_or.py; python3 t3_hf.py; python3 t3_hf2k2.py
python3 t4_failsafe.py
python3 t5_hfstrip.py
python3 make_key_numbers.py
