#!/bin/bash
# The report card against the stage card's scratch, in the page (tests/endingglitch.js). Optional $1: a link folder to
# test instead of app/assets/link (copied in for the run, then put back).
cd "$(dirname "$0")/.."
D=$(ls /home/claude/wl2-work/corpus/s0*.bin 2>/dev/null | head -1)
[ -z "$D" ] && D=$(ls /home/claude/wl2-work/corpus/* | grep bin | head -1)
echo "dump $D"
if [ -n "$1" ]; then cp app/assets/link/link.js /tmp/link.js.keep; cp "$1/link.js" app/assets/link/link.js; fi
python3 tests/linktest.py "$D" /tmp/eg --tabs map --wait 800 --eval "$(cat tests/endingglitch.js)" 2>&1 | grep -E 'Error| -> |^errors' | sed 's/^.* -> /result: /' | cut -c1-400
if [ -n "$1" ]; then cp /tmp/link.js.keep app/assets/link/link.js; fi
