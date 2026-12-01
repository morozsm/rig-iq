#!/bin/bash
cd "$(dirname "$0")"
while pgrep -f "run_all.sh batch3" >/dev/null; do sleep 5; done
BEST=0.2 ./run_all.sh batch2
./run_all.sh batch4
