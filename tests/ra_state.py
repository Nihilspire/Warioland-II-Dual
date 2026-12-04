"""RetroArch state files for the live Link check (tests/ra_bridge.py). Windows or WSL Python.

  py ra_state.py show RA_STATE                 what a RetroArch state holds (rzip, RASTATE blocks)
  py ra_state.py wrap RA_REF CORE_STATE OUT    a desktop driver / corpus state (raw gambatte serialize) put into the shape
                                               of RA_REF, a state this RetroArch saved itself (SAVE_STATE)

RetroArch 1.22's states are rzip ("#RZIPv\\x01#", zlib chunks) around "RASTATE\\x01" + "MEM " block (+ "END "). Its gambatte
serializes 84,226 bytes; the driver's core (gambatte-libretro 77f2567) 84,205. Gambatte's state is labelled fields, so
the short one padded with zeros to the longer size loads (checked: s13_04.st, mode 3 in stage $13). Uncompressed output;
RetroArch reads that too.
"""
import struct, sys, zlib


def unrzip(b):
    if not b.startswith(b'#RZIPv'): return b
    chunk, total = struct.unpack_from('<IQ', b, 8); p = 20; out = b''
    while p < len(b):
        n = struct.unpack_from('<I', b, p)[0]; p += 4; out += zlib.decompress(b[p:p + n]); p += n
    assert len(out) == total, (len(out), total)
    return out


def blocks(d):
    p = 8; out = []
    while d.startswith(b'RASTATE') and p + 8 <= len(d):
        tag, n = d[p:p + 4], struct.unpack_from('<I', d, p + 4)[0]; out.append((tag, p + 8, n)); p += 8 + ((n + 7) & ~7)
    return out


if sys.argv[1] == 'show':
    d = unrzip(open(sys.argv[2], 'rb').read()); print(len(d), 'bytes', d[:8])
    for tag, at, n in blocks(d): print(' ', tag.decode('latin1'), n)
elif sys.argv[1] == 'wrap':
    ref = unrzip(open(sys.argv[2], 'rb').read()); raw = open(sys.argv[3], 'rb').read()
    if not ref.startswith(b'RASTATE'): sys.exit('reference is not a RASTATE')
    mem = [b for b in blocks(ref) if b[0] == b'MEM '][0]
    if len(raw) < mem[2]: raw += b'\0' * (mem[2] - len(raw))
    out = ref[:8] + b'MEM ' + struct.pack('<I', len(raw)) + raw + b'\0' * (((len(raw) + 7) & ~7) - len(raw))
    out += ref[mem[1] + ((mem[2] + 7) & ~7):]
    open(sys.argv[4], 'wb').write(out); print('wrote', len(out), 'core state', len(raw), 'reference', mem[2])
