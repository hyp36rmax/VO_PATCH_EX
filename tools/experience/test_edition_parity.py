"""Check mapped F7 code with synthetic preimages and a known JPRE control."""
import hashlib
import struct
import sys
from pathlib import Path

import unicorn
from unicorn import x86_const
import edition_parity as trial

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import controllertest
import customtest
import raphnettest


def fixture(b):
    image = bytearray(b.size)

    def put(pos, data):
        image[pos:pos+len(data)] = data

    for site in b.sites.values():
        if site:
            put(site[0], bytes.fromhex(site[1]))

    def at(key):
        return b.sites[key][0]

    for key in (0x422a8, 0x1bc13b):
        p = at(key)
        put(p-24, bytes.fromhex('837df0070f872a0000008b45f0ff2485')+trial.word(b.va(p-4)))
        put(p+12, trial.word(b.va(p)-51)*3)
    for key, shift, skip, count in ((0x9520f,0,12,2), (0x95bdc,8,8,2),
                                     (0x96253,4,12,3), (0x96731,0,8,4)):
        p = at(key)
        put(p-shift-7, bytes.fromhex('ff2485')+trial.word(b.va(p-shift)))
        put(p+skip, trial.word(b.va(p)-100)*count)
    put(at(0x95bdc)+16, bytes.fromhex('8b45ec'))
    put(at(0x96253)+24, b'\x68')
    put(at(0x958a1)+1, b'\x02'*3)
    put(at(0x9651a)-81, b'\x08')
    for delta in (68, 46):
        put(at(0x9651a)-delta, trial.word(b.va(at(0x26c218))))
    for key in (0x9522e, 0x95248):
        if b.sites[key]:
            put(at(key)+13, b'\x07')
    return image


def main():
    v = controllertest.load()
    if len(sys.argv) > 1:
        raw = Path(sys.argv[1]).read_bytes()
        assert hashlib.md5(raw).hexdigest() == v.JPRE.md5
        mapped = trial.controller_build(vars(v), v.JPRE, raw)
        assert mapped.sites == v.JPRE.sites and mapped.symbols == v.JPRE.symbols
        for b in (mapped, v.JPRE):
            data = v.apply_selected(bytearray(raw), {'padxinput': True}, b)
            if b is mapped:
                expected = data
            else:
                assert data == expected
        print('PASS JPRE complete controller patch equivalence')
    for edition in (v.OEM, v.JP, v.PVR):
        raw = fixture(edition)
        b = trial.controller_build(vars(v), edition, raw)
        for key in v.CUSTOM_DISPATCH_SITES:
            if b.sites[key]:
                pos = b.sites[key][0]
                corrupt = bytearray(raw)
                struct.pack_into('<I', corrupt, pos, 0xffffffff)
                try:
                    trial.controller_build(vars(v), edition, corrupt)
                except ValueError:
                    continue
                raise AssertionError(hex(key))
        v.CUSTOM_BUILDS |= {b.md5}
        v._check_table(b)
        controllertest.tables(v, b)
        controllertest.emulate(v, b, unicorn, x86_const)
        customtest.check(v, b, unicorn, x86_const)
        raphnettest.integration(v, b)
        print('PASS synthetic mapping and native controller tests', b.short)


if __name__ == '__main__':
    main()
