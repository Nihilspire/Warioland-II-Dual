"""Opcode-trace one frame and show what runs just before each entry to an address (default 04CE, the metasprite routine)."""
import sys, os, collections
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, WORK

st = sys.argv[1] if len(sys.argv) > 1 else 's06_04'
target = sys.argv[2].upper() if len(sys.argv) > 2 else '04CE'
before = int(sys.argv[3]) if len(sys.argv) > 3 else 12
p = st if st.endswith('.st') else f'{WORK}/corpus/{st}.st'
T = WORK + '/smoke/pctrace.txt'
run(['oc 1', f'load {p}', 'run 2', f'pctrace {T} 400000', 'run 1'])
L = open(T).read().splitlines()
print(len(L), 'opcodes')
seen = collections.Counter()
for i, l in enumerate(L):
    if l.split()[0].endswith(':' + target):
        ctx = tuple(x.split()[0] for x in L[max(0, i - before):i])
        seen[ctx] += 1
for ctx, n in seen.most_common(8):
    print(n, ' '.join(ctx))
