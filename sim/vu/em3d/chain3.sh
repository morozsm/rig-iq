#!/bin/bash
cd "$(dirname "$0")"
while pgrep -f "chain2.sh" >/dev/null; do sleep 5; done
./run_all.sh batch6
