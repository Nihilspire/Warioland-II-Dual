"""WIDE VIEW on the trains' roofs (0.16; the user: "In the train level, when on top of the train the wide rendering breaks").

On the roof of 4-1 (stage $0F) the top 16 lines are clouds with a scroll of their own. Up to 0.15 WIDE VIEW took line
0's scroll as the level's, so the whole level under the clouds was treated as a band and its sides drawn from the
hardware's wrapping BG map (stale columns): 0.15 fails the four 4-1 sections here (2,248-2,560 px checked). ?2-3's
upper sections ($20) are a tunnel with no cloud band and pass on both; they stay as coverage. From each section the room sweep reached
($WL2_WORK/sweep/<stage>_i<door>.st), Wario walks right for 200 frames (a jump now and then); every frame must be wide,
the self-check must cover the level under the clouds (at least 15,000 of the middle's 23,040 pixels, against about 2,300
on 0.15), and wrong pixels stay rare (a coin being taken is a one-frame miss, as elsewhere).

Run: wsl -d Ubuntu -e python3 /home/claude/wl2-dual/tests/rooftest.py   (DRIVE= another driver to compare)
"""
import os, re, subprocess, sys

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ROM = os.environ.get('WL2_ROM', WORK + '/wl2.gbc')
DRIVE = os.environ.get('DRIVE', os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive'))
ROOFS = ['s0F_i05', 's0F_i07', 's0F_i23', 's0F_i28', 's20_i07', 's20_i24', 's20_i26', 's20_i27']
FRAMES = 200

checks = fails = 0
def check(ok, what):
    global checks, fails
    checks += 1; fails += not ok
    print(('PASS ' if ok else 'FAIL ') + what)

for st in ROOFS:
    path = f'{WORK}/sweep/{st}.st'
    if not os.path.exists(path):
        check(False, f'{st}: state missing ({path}; tests/roomsweep.py makes it)'); continue
    lines = ['oc 1', 'view 256', f'load {path}']
    for f in range(FRAMES):
        lines += [f'run 1 {"RA" if (f // 40) % 4 == 3 else "R"}', 'wideinfo', 'peek D535 1']
    out = subprocess.run([DRIVE, ROM, '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True, cwd=WORK).stdout
    rows, room0 = [], None
    for l in out.splitlines():
        if l.startswith('wide '):
            v = list(map(int, re.findall(r'-?\d+', l))); rows.append([v[0], v[4], v[5]])
        elif l.startswith('D535:'):
            rows[-1].append(l[6:].strip())
    room0 = rows[0][3] if rows else None
    roof = [r for r in rows if r[3] == room0]          # until a door or a drop leaves the roof section
    wide = sum(r[0] == 256 for r in roof)
    low = [r[1] for r in roof if r[0] == 256 and r[1] < 15000]
    bad = sum(r[2] for r in roof); px = sum(r[1] for r in roof)
    check(len(roof) >= 20 and wide == len(roof), f'{st}: wide on all {len(roof)} roof frames ({wide})')
    check(not low, f'{st}: the level under the clouds checked every frame (least {min((r[1] for r in roof), default=0)} px'
                   f'{", " + str(len(low)) + " frames under 15000" if low else ""})')
    check(px and bad / px < 0.001, f'{st}: wrong pixels {bad} of {px}')
print(f'ALL PASS ({checks} checks)' if not fails else f'{fails} of {checks} FAILED')
sys.exit(1 if fails else 0)
