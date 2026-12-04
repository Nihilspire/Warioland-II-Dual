"""edit.py FILE OLD NEW [OLD NEW ...]: exact replacements (each must occur once; \\n in arguments is a newline). Line endings
are normalised to LF. Nothing is written unless every replacement matches."""
import sys
path = sys.argv[1]
s = open(path, encoding='utf-8').read().replace('\r\n', '\n')
args = [a.replace('\\n', '\n').replace('\\t', '\t') for a in sys.argv[2:]]
for a, b in zip(args[0::2], args[1::2]):
    c = s.count(a)
    if c != 1:
        sys.exit(f'{path}: expected 1, found {c}: {a[:100]!r}')
    s = s.replace(a, b)
open(path, 'w', encoding='utf-8', newline='\n').write(s)
print('edited', path, len(args) // 2)
