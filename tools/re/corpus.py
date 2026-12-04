"""Test corpus: every stage warped in from the user's stage select (user_t6.st), then played forward (run right, jump),
dumping every 120 frames. Output: $WL2_WORK/corpus/sNN_KK.bin (+ .st every 4th), and corpus/index.txt with the state bytes.

    python3 corpus.py [first_stage last_stage]     (hex, default 00 32)
"""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, WORK
from concurrent.futures import ThreadPoolExecutor

C = WORK + '/corpus'
os.makedirs(C, exist_ok=True)
a = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0
b = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x32


def one(stage):
    lines = ['oc 1', f'load {WORK}/st/user_t6.st', f'poke D510 {stage:02X}', 'tap A']
    k = 0
    for i in range(30):                      # 3600 frames
        lines += ['run 20 R', 'run 10 RA', 'run 20 R', 'run 10 RA', 'run 20 R', 'run 10 RA', 'run 20 R', 'run 10 RA']
        lines += [f'echo D {stage:02X} {k:02d}', 'peek C6F1 3', 'peek D510 1']
        lines += [f'dump {C}/s{stage:02X}_{k:02d}.bin']
        if k % 4 == 0:
            lines += [f'save {C}/s{stage:02X}_{k:02d}.st']
        k += 1
    return run(lines, timeout=1800)


with ThreadPoolExecutor(3) as ex:
    outs = list(ex.map(one, range(a, b + 1)))
with open(C + '/index.txt', 'a') as f:
    for o in outs:
        f.write(o)
print('done', a, b)
