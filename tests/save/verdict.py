"""tests/save (0.20): the game's own verdict on a save, run as MainActivity.gameCheck runs it: the ROM loaded, the file put
in save RAM (no reset), SaveFile.CHECK_FRAMES frames with no buttons, then save RAM bank 0 compared with the file's.
The game checks its save within 20 frames and rewrites any part that fails its own checks.

Secret of Mana Dual's lesson (porting-log 0.32/0.38): a check built from one emulator's empty bytes refused another's
files. So here every kind of file is booted, and nothing about empty bytes is assumed.
    python3 tests/save/verdict.py"""
import os, random, subprocess, sys

W = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
D = os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive')
S = W + '/save'
os.makedirs(S, exist_ok=True)
ROM = W + '/wl2.gbc'
FRAMES = 120
BANK0 = 0x2000
user = open(W + '/user.srm', 'rb').read()
ok = bad = 0


def boot(data, oc):
    open(S + '/t.srm', 'wb').write(data)
    if os.path.exists(S + '/o.srm'): os.remove(S + '/o.srm')
    prog = 'oc %d\nsramload %s/t.srm\nrun %d\nsramsave %s/o.srm\n' % (oc, S, FRAMES, S)
    subprocess.run([D, ROM, '-'], input=prog.encode(), capture_output=True, check=True)
    return open(S + '/o.srm', 'rb').read()


def keeps(data, oc):
    o = boot(data, oc)
    return o[:BANK0] == data[:BANK0], sum(1 for k in range(BANK0) if o[k] != data[k])


def check(what, c):
    global ok, bad
    ok += c; bad += not c
    print(('ok   ' if c else 'FAIL ') + what)


# a save the game made itself from nothing (a fresh start's formatted save)
open(S + '/blank.srm', 'wb').write(b'\xff' * 32768)
fresh = boot(b'\xff' * 32768, 1)
rnd = random.Random(19)
cases = []
cases.append(('the user\'s 100% save (from another emulator)', user, True))
cases.append(('a fresh save the game formatted itself', fresh, True))
# bank 1 is scratch: the game redraws it and keeps the progress. Banks 2 and 3 are checked: the game resets progress in
# bank 0 when they fail (found Dec 8 2026 with this test; the first guess was that all of 1-3 was scratch)
b1 = bytearray(user); b1[BANK0:2 * BANK0] = bytes(rnd.randrange(256) for _ in range(BANK0))
cases.append(('the user\'s save with bank 1 random (the game redraws it)', bytes(b1), True))
for bank in (2, 3):
    bk = bytearray(user); bk[bank * BANK0:(bank + 1) * BANK0] = bytes(rnd.randrange(256) for _ in range(BANK0))
    cases.append(('the user\'s save with bank %d random (the game resets its progress)' % bank, bytes(bk), False))
b13 = bytearray(user); b13[BANK0:] = b'\x60' * (32768 - BANK0)
cases.append(('the user\'s 8 KB padded with 0x60 to 32 KB (a fill, not the game\'s own banks)', bytes(b13), False))
b13 = bytearray(user); b13[BANK0:] = b'\x00' * (32768 - BANK0)
cases.append(('the user\'s 8 KB padded with 00', bytes(b13), False))
for name, fill in (('all 00', 0), ('all FF', 0xFF), ('all 60 (Snes9x\'s fill)', 0x60)):
    cases.append((name, bytes([fill]) * 32768, False))
for at in (0x407, 0x807, 0x100, 0x1F00):
    d = bytearray(user); d[at] ^= 0x55
    changed_used = user[at] != fresh[at]
    cases.append(('the user\'s save with byte 0x%X changed%s' % (at, '' if changed_used else ' (unused there)'), bytes(d), None))
cases.append(('random bytes', bytes(rnd.randrange(256) for _ in range(32768)), False))
shifted = user[1:] + user[:1]
cases.append(('the user\'s save shifted by one byte (a cut header)', shifted, False))

for oc in (1, 0):
    print('-- NO SLOWDOWN %s (the core\'s overclock)' % ('on' if oc else 'off'))
    for name, data, want in cases:
        k, n = keeps(data, oc)
        if want is None:
            print('     %s: game %s (%d bytes rewritten)' % (name, 'keeps it' if k else 'rewrites it', n))
            continue
        check('%s: %s (%d bytes rewritten)' % (name, 'taken' if k else 'refused', n), k == want)

# the bytes the game checks: how many single-byte changes in bank 0 does it refuse? (every 7th used byte)
used = [i for i in range(BANK0) if user[i] != fresh[i]]
refused = 0
sample = used[::7]
for i in sample:
    d = bytearray(user); d[i] ^= 0x55
    refused += not keeps(bytes(d), 1)[0]
# (information: a byte the game doesn't check is one it takes as it is, so an import would too)
print('     single-byte changes in the used part of bank 0: %d of %d refused by the game' % (refused, len(sample)))
print('%d ok, %d failed' % (ok, bad))
sys.exit(1 if bad else 0)
