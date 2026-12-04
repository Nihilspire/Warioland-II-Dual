#!/bin/bash
# disassemble several places: dis_at.sh BANK:ADDR:N ...
cd /home/claude/wl2-dual/tools/re
for s in "$@"; do IFS=: read b a n <<< "$s"; echo "== $b:$a"; python3 smdis.py $b $a $n; done
