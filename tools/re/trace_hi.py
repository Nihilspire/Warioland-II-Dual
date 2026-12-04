"""Where do the column buffer's tiles come from for blocks >= 0x80? Trace C321-C337 writes in several stages and list the
source addresses (HL at the write) outside the C400-C5FF block table."""
import sys, os, collections
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, WORK

C = WORK + '/corpus'
src = collections.Counter()
pcs = collections.Counter()
for st in sys.argv[1:] or ['s00_04', 's06_04', 's0C_04', 's13_04', 's1A_04', 's24_04']:
    T = WORK + f'/smoke/trhi_{st}.txt'
    lines = ['oc 1', f'load {C}/{st}.st', f'trace C321 C337 200000 {T}']
    for i in range(20):
        lines += ['run 20 R', 'run 10 RA']
    lines += ['untrace']
    run(lines)
    for l in open(T):
        f = l.split()
        hl = int([x for x in f if x.startswith('hl=')][0][3:], 16)
        pc = [x for x in f if x.startswith('pc=')][0]
        if not (0xC400 <= hl < 0xC600):
            src[(st, '%04X' % hl, f[2])] += 1
            pcs[pc] += 1
for k, v in sorted(src.items())[:80]:
    print(k, v)
print(pcs.most_common(20))
