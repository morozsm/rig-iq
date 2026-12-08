#!/bin/sh
# re-run everything (ngspice 42 + python3 numpy/scipy/matplotlib); ~10 min on 2 cores
cd "$(dirname "$0")"
python3 s2_detector.py      # VU detector, retune of R_ser        -> data/s2_vu.json
python3 s2b_hf_temp.py      # HF detector, temperature            -> data/s2_hf_temp.json
python3 s2c_temp_RL.py      # temperature vs R_L                   -> data/s2c_temp_RL.json
python3 s2d_hf_temp.py      # HF temperature                       -> data/s2d_hf_temp.json
python3 s2e_vref.py         # trip at V_REF = 64.8 mV              -> data/s2e_vref.json
python3 s3_clamp.py         # RF3 / fail-safe clamp sweeps         -> data/s3_clamp.json
python3 s7_fs_levels.py     # fail-safe levels at spec 10.2 values -> data/s7_fs_levels.json
python3 s3b_bat15_maxvf.py  # BAT15 max-VF worst case             -> data/s3b_bat15_maxVf.json
python3 s6_tables.py        # data/tables.md
python3 s5_plots.py         # plots/
