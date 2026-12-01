#!/bin/bash
cd "$(dirname "$0")"
while pgrep -f "chain.sh" >/dev/null; do sleep 5; done
./run_all.sh batch5
