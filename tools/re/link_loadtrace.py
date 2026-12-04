"""Wario Land 2 Link: who writes the level map (save RAM $A000-$BFFF), the block tables ($C400-$C5FF, bank 4 $D400-$D5FF)
and the BG palette copy ($C780) as a stage loads? From the stage select (user_t6.st), stage STAGE (hex), A, wait, A.
  python3 tools/re/link_loadtrace.py [STAGE]
Prints writes grouped by PC with the first ones' values; full traces in $WL2_WORK/smoke/lt_*.txt."""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import run, WORK

stage = sys.argv[1] if len(sys.argv) > 1 else '01'
pre = ['oc 1', f'load {WORK}/st/user_t6.st', f'poke D510 {stage}', 'run 4 A', 'run 150', 'run 4 A']
for name, lo, hi in (('sram', 'A000', 'BFFF'), ('tab', 'C400', 'C5FF'), ('attr', 'D400', 'D5FF'), ('pal', 'C780', 'C7BF')):
    T = f'{WORK}/smoke/lt_{name}.txt'
    run(pre + [f'trace {lo} {hi} 200000 {T}', 'run 400', 'untrace', 'peek C6F1 2'])
    lines = open(T).read().splitlines()
    by = collections.OrderedDict()
    for l in lines:
        f = l.split()
        if name == 'attr' and 'svbk=4' not in l:
            continue
        pc = [x for x in f if x.startswith('pc=')][0][3:]
        by.setdefault(pc, []).append(l)
    print('==', name, len(lines), 'writes')
    for pc, ls in by.items():
        print('  %s x%d  first: %s' % (pc, len(ls), ls[0][:150]))
