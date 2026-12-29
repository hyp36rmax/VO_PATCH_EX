"""Exercise the offline display generator without distributing game assets.

Minimal PE sections and dialog/marker fixtures model missing code. The site
maps supply original operands. This cannot establish original-disc compatibility.
"""
from functools import cache
import hashlib
import struct

import build_catalog as catalog
from edition_parity import validate_catalog
from test_edition_parity import fixture

si = catalog.si


def image(v, b):
    raw = fixture(b)
    sections = b.sections[:-1]
    struct.pack_into('<I', raw, 0x3c, 0x80)
    struct.pack_into('<4sHHI', raw, 0x80, b'PE', 0x14c, len(sections), b.stamp)
    struct.pack_into('<H', raw, 0x94, 224)
    struct.pack_into('<III', raw, 0x98+28, 0x400000, 4096, 512)
    struct.pack_into('<I', raw, 0x98+60, sections[0][0])
    for i, (off, va) in enumerate(sections):
        length = b.sections[i+1][0] - off
        struct.pack_into('<8sIIII', raw, 0x98+224+40*i, f'.test{i}'.encode(), length,
                         va-0x400000, length, off)

    def put(pos, data):
        raw[pos:pos+len(data)] = data

    port = v.PORT['%08x' % b.stamp]
    for off, old in port['off'].values():
        if old:
            put(off, bytes.fromhex(old))

    def at(key):
        return port['off'][key][0]

    callback = at(0x272c4)-0xc4
    put(callback, bytes.fromhex('558bec83ec10535657'))
    put(at(0x1c68ec)-0x71, bytes.fromhex('6a0068')+struct.pack('<I',b.va(callback))+bytes.fromhex('8b4508506a7fa1'))
    for left, right in ((0x147b60,0x147cc8),(0x74ed0,0x75038)):
        start = at(left)-0x1a0
        put(start, b'\x90'*(at(right)+22-start))
        put(start, bytes.fromhex('558bec81ece0000000'))
        for key in (left,right):
            put(at(key)-1, bytes.fromhex('3d00150000909090909090909090903d00ebffff'))
        put(at(right)+19,b'\xc3')
    for off, old, _ in reversed(v.by_key(b)['padxinput'][2]):
        if off < b.size:
            put(off,bytes.fromhex(old))
    for i,(label, ident) in enumerate((("Normal",0x420),("Large",0x421))):
        try:
            v._f5_item(raw,label,ident,0x602c00,0x60e000)
        except ValueError:
            pos = 0x60dc00+64*i
            struct.pack_into("<H",raw,pos-6,ident)
            put(pos,(label+"\0").encode("utf-16-le"))
    return raw


def transaction(v, b, raw, wanted, final, index):
    """Use real generated differences and dummy runtime files in a temporary install."""
    import json
    import tempfile
    import zipfile
    from pathlib import Path
    from unittest.mock import patch
    import normal_install
    from release_version import build_identity
    sha = normal_install.sha
    original = next(x for x in (v.OEM,v.JP) if x.short == b.short)
    upstream,_,skipped = v.apply_selected(bytearray(raw),wanted,b)
    assert not skipped
    writes = [[pos,block.hex()] for pos,_,block in si.spans(
        bytes(upstream).ljust(len(final),b'\0'),final)]
    mask = sum(1<<i for i,k in enumerate(index['keys']) if wanted.get(k))
    recipe = dict(original=sha(raw),base=sha(upstream),final=sha(final),size=len(final),
                  writes=writes,edition=b.short,mask=mask)
    name = f'{b.short}/{mask}.json'
    data = json.dumps(recipe).encode()
    index['entries'][name] = dict(sha256=sha(data), final=sha(final))
    v.BUILDS[b.md5] = original
    v.CUSTOM_BUILDS -= {b.md5}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        game = root/'test game'
        game.mkdir()
        exe = game/'v_on.exe'
        exe.write_bytes(raw)
        art = bytes(original.art[1])
        original.art = (original.art[0],len(art),hashlib.md5(art).hexdigest(),*original.art[3:])
        (game/original.art[0]).write_bytes(art)
        (root/'catalog').mkdir()
        (root/'catalog/catalog.json').write_text(json.dumps(index))
        with zipfile.ZipFile(root/'catalog/recipes.zip','w') as z:
            z.writestr(name,data)
        (root/'payload').mkdir()
        files = {}
        for file in ('ddraw.dll','vodisplay.dll'):
            (root/'payload'/file).write_bytes(b'fixture')
            files[file] = sha(b'fixture')
        manifest = dict(version=build_identity('a'*40,'development'),files=files)
        (root/'payload-manifest.json').write_text(json.dumps(manifest))
        class Installer(v.Patcher):
            pass
        normal_install.bind(Installer,vars(v),root)
        p = Installer()
        assert p.load(str(exe))[1]
        write = normal_install.atomic
        def fail_runtime(path, contents):
            if path == game/'vodisplay.dll':
                raise OSError('test rollback')
            write(path, contents)
        with patch.object(normal_install,'atomic',fail_runtime):
            ok,logs = p.apply(wanted)
            assert not ok and 'test rollback' in str(logs), logs
            assert exe.read_bytes()==raw and not (game/'vontanita.dll').exists()
        ok,logs = p.apply(wanted)
        assert ok,logs
        assert exe.read_bytes()==final and p.build is original
        assert all((game/f).read_bytes()==b'fixture' for f in files)
        assert not p.load(str(exe))[1]
        p.restore()
        assert exe.read_bytes()==raw
        assert all(not (game/f).exists() for f in (*files,'vontanita.dll','.vo-ex-backup'))
        print('PASS synthetic integrated Apply, rollback and Restore',b.short)


def main():
    engine = si.mode_profiles.engineering3840
    engine.load_private = cache(engine.load_private)
    v = engine.load_private()
    editions = ['retail','jpre','oem','jp']
    keys = list(v.EXTRA[:7]+v.ABOUT)+['bosses','bossunlock']
    index = dict(display_editions=editions, keys=keys,
                 entries={f'{name}/{mask}.json':{} for name in editions for mask in range(1024)})
    validate_catalog(index,'development')
    for bad,kind in [(dict(index,display_editions=editions+['pvr']),'development'),
                     (index,'release'),(dict(index,entries={}),'development')]:
        try:
            validate_catalog(bad,kind)
        except ValueError:
            continue
        raise AssertionError('unsafe edition catalog accepted')
    for b in (v.OEM,v.JP):
        raw = image(v,b)
        # Fixture identity is registered only in this isolated test module.
        b.md5 = hashlib.md5(raw).hexdigest()
        v.BUILDS[b.md5] = b
        edition = catalog.register_edition(v,raw,b.short)
        wanted = dict(padxinput=True,hires=True)
        base, plans, meta = si.plan(raw,wanted)
        for name, writes in plans.items():
            target = si.mapped(meta['images'][name])
            actual = bytearray(base)
            si.activate(actual,writes)
            assert actual == target.ljust(len(base),b'\0')
        assert len(plans)==5
        final,_ = si.build(raw,wanted)
        assert {b'.vof5',b'.voboot',b'.vovs',b'.vohr'} <= {s['name'] for s in v._PE(final).sections}
        assert edition.short == meta['edition']
        transaction(v,edition,raw,wanted,final,index)
        print('PASS synthetic five-profile activation and startup',b.short)


if __name__ == '__main__':
    main()
