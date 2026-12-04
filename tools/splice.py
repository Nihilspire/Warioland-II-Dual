"""splice.py FILE MARKER NEWTAIL: replace FILE from the line holding MARKER to the end with the contents of NEWTAIL
(LF endings), then delete NEWTAIL. Refuses if the marker isn't found exactly once."""
import sys, os
path, marker, tail = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(path, encoding='utf-8').read().replace('\r\n', '\n')
if s.count(marker) != 1:
    sys.exit(f'marker found {s.count(marker)} times')
t = open(tail, encoding='utf-8').read().replace('\r\n', '\n')
s = s[:s.index(marker)] + t[t.index(marker):] if marker in t else s[:s.index(marker)] + t
open(path, 'w', encoding='utf-8', newline='\n').write(s)
os.remove(tail)
print('spliced', path, len(s), 'chars')
