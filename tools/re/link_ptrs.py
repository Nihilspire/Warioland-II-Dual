"""Wario Land 2 Link: find the per-stage pointer tables to the block tables (bank 6 tiles, bank $3C attributes) by
searching the ROM for the stage-order list of their addresses (from tools/re/link_tables.py). python3 tools/re/link_ptrs.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import ROM
rom = open(ROM, 'rb').read()
T = [0x018000, 0x018400, 0x018600, 0x018800, 0x018800, 0x018C00, 0x018E00, 0x019000, 0x019200, 0x019200, 0x019000]
A = [0x0F0000, 0x0F0400, 0x0F0600, 0x0F0800, 0x0F0800, 0x0F0A00, 0x0F0C00, 0x0F1000, 0x0F1200, 0x0F1200, 0x0F1000]
for name, L in (('tiles', T), ('attrs', A)):
    for stride in (2, 3, 4):
        for form in ('ptr', 'bankptr', 'ptrbank', 'hi'):
            pat = bytearray()
            for x in L:
                p = 0x4000 + (x & 0x3FFF); b = x >> 14
                if form == 'ptr': e = bytes([p & 255, p >> 8])
                elif form == 'bankptr': e = bytes([b, p & 255, p >> 8])
                elif form == 'ptrbank': e = bytes([p & 255, p >> 8, b])
                else: e = bytes([p >> 8])
                if len(e) > stride: break
                pat += e + bytes(stride - len(e))
            else:
                # compare only the significant bytes
                idx = 0
                while True:
                    i = rom.find(bytes(pat[:len(e)]), idx)
                    if i < 0: break
                    ok = all(rom[i + k * stride:i + k * stride + len(e)] == pat[k * stride:k * stride + len(e)] for k in range(len(L)))
                    if ok: print(name, form, 'stride', stride, 'at %06X (bank %02X:%04X)' % (i, i >> 14, 0x4000 + (i & 0x3FFF) if i >= 0x4000 else i))
                    idx = i + 1
