"""WIDE VIEW flash test (Wario Land 2 Dual): play every stage's corpus states with WIDE VIEW on, frame by frame, and find
"flashes": the picture going back to 160 wide and returning to wide within 90 frames (the app's side borders would flash).
Ordinary changes (a door into a one-screen room, the Select menu, the end of a stage) stay at 160 longer than that.

  python3 tests/flashtest.py [WIDTH] [FRAMES]       (default 256, 900 frames from each state)
Prints each flash with the state, frame, length and the game state at its first frame."""
import sys, os, glob, subprocess, collections
from concurrent.futures import ThreadPoolExecutor

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ROM = os.environ.get('WL2_ROM', WORK + '/wl2.gbc')
DRIVE = os.environ.get('DRIVE', os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive'))
WIDTH = int(sys.argv[1]) if len(sys.argv) > 1 else 256
FRAMES = int(sys.argv[2]) if len(sys.argv) > 2 else 900


def one(st):
    lines = ['oc 1', f'view {WIDTH}', f'load {st}']
    for i in range(FRAMES):
        # run right; jump; now and then press Up (doors) and Down (pipes, ground pound)
        b = 'RA' if i % 40 >= 30 else 'U' if i % 120 < 6 else 'D' if i % 240 < 4 else 'R'
        lines += [f'run 1 {b}', 'peek C6F1 2', 'wideinfo']
    p = subprocess.run([DRIVE, ROM, '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True, cwd=WORK)
    w, s = [], None
    for l in p.stdout.splitlines():
        if l.startswith('C6F1:'): s = l.split()[1] + l.split()[2]
        elif l.startswith('wide '): w.append((int(l.split()[1]), s))
    return os.path.basename(st), w


flashes, changes = [], collections.Counter()
states = sorted(glob.glob(WORK + '/corpus/s*.st'))
with ThreadPoolExecutor(3) as ex:
    for name, w in ex.map(one, states):
        i = 0
        while i < len(w):
            if w[i][0] <= 160 and i > 0 and w[i - 1][0] > 160:
                j = i
                while j < len(w) and w[j][0] <= 160: j += 1
                changes[w[i][1]] += 1
                if j < len(w) and j - i < 90: flashes.append((name, i, j - i, w[i][1]))
                i = j
            else:
                i += 1
print('wide -> 160 changes by game state at the change:', dict(changes))
print('flashes (back to wide within 90 frames):', len(flashes))
for f in flashes[:40]:
    print('  ', f)
