"""mksheet.py OUT.png COLS IMG [IMG...]: several pictures on one sheet (drv.sheet)."""
import sys
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import sheet
print(sheet(sys.argv[3:], sys.argv[1], cols=int(sys.argv[2])))
