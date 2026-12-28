"""Exercise the packaged edition router with synthetic files or private originals.

Synthetic fixtures substitute only the source digest and exercise real patch sites.
The package's file loader, backup, replacement and restore run on temporary copies.
"""
import hashlib
import os
import importlib.util
from pathlib import Path
import shutil
import struct
import sys
import tempfile
from unittest.mock import patch

internal = Path(sys.argv[1]).resolve() / '_internal'
sys.path.insert(0, str(internal))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('edition_test', internal / 'v-on-patcher.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


def exercise(root, edition, synthetic):
    exe = root / edition.exe
    raw = exe.read_bytes()
    assert v.hashlib.md5(raw).hexdigest() == edition.md5
    p = v.Patcher()
    assert p.load(str(exe))[1] and p.build is edition
    wanted = v.default_state()
    wanted.update({key: True for key in v.ESSENTIAL})
    wanted.update({key: False for key in edition.cautions})
    if synthetic:
        wanted = {'framerate': True, 'activate': True}
    backup = Path(str(exe) + '.bak')
    assert not backup.exists()
    journal = root / '.vo-ex-backup'
    journal.mkdir()
    assert not p.apply(wanted)[0] and not backup.exists()
    journal.rmdir()
    backup.write_bytes(b'foreign')
    assert not p.apply(wanted)[0] and exe.read_bytes() == raw
    backup.unlink()
    exe.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
    assert not p.apply(wanted)[0] and not backup.exists()
    exe.write_bytes(raw)
    ok, logs = p.apply(wanted)
    assert ok, logs
    assert backup.read_bytes() == raw and exe.read_bytes() != raw
    assert not p.apply(wanted)[0]
    assert not journal.exists()
    for name in ('vodisplay.dll', 'vontanita.dll', 'experience-version.json'):
        assert not (root / name).exists()
    assert not p.load(str(exe))[1] and p.build is edition
    for _ in range(2):
        p.restore()
        assert exe.read_bytes() == raw and backup.read_bytes() == raw
    print('PASS', edition.name, 'synthetic routing' if synthetic else 'private original Apply/Restore')


for build in (v.OEM, v.JP, v.PVR):
    assert 'Upstream options only' in build.note
    assert v.hires_supported_stamp(build.stamp)
    assert build.md5 not in v.CUSTOM_BUILDS
    assert v.by_key(build)['padxinput'][2]
    assert build.symbols['PROFILE_4'] == 0
    if build is v.PVR:
        assert 'hires' in build.cautions and v.by_key(build)['hires'][2]
        assert build.fixed_ini['Texture'] == '7'
        assert 'sgl.dll' in build.note
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        data = bytearray(build.size)
        struct.pack_into('<I', data, 0x3c, 0x80)
        struct.pack_into('<I', data, 0x88, build.stamp)
        # Minimal PE layout from the edition map, with only the expected
        # preimages for the selected features. No original game is reproduced.
        sections = build.sections[:-1]
        struct.pack_into('<4sHHI', data, 0x80, b'PE', 0x14c, len(sections), build.stamp)
        struct.pack_into('<H', data, 0x94, 224)
        struct.pack_into('<III', data, 0x98+28, 0x400000, 4096, 512)
        struct.pack_into('<I', data, 0x98+60, sections[0][0])
        for i, (off, va) in enumerate(sections):
            length = build.sections[i+1][0] - off
            struct.pack_into('<8sIIII', data, 0x98+224+40*i, b'.test', length,
                             va-0x400000, length, off)
        table = v.by_key(build)
        for key in ('framerate', 'activate', 'padxinput', 'hires'):
            for off, old, _ in reversed(table[key][2] or []):
                if off < build.size:
                    data[off:off+len(old)//2] = bytes.fromhex(old)
        (root / build.exe).write_bytes(data)

        image, applied, skipped = v.apply_selected(bytearray(data), {'padxinput': True}, build)
        assert applied == ['padxinput'] and not skipped and len(image) > build.size
        if build is v.PVR:
            assert v.PVR_WIDE == (1024, 576)
            # Only replay the static sites. Dynamic HUD prologues need the original.
            image = v.apply_annex(bytearray(data), build, {'hires': True})
            v.apply_feature(image, table['hires'][2])
            assert len(table['hires'][2]) == 212

        def fixture_md5(raw):
            if raw == data:
                return type('Digest', (), {'hexdigest': lambda self: build.md5})()
            return hashlib.md5(raw)

        with patch.object(v, 'hashlib', wraps=hashlib) as hashes, patch.object(sys.modules['normal_install'], 'hashlib', hashes):
            hashes.md5.side_effect = fixture_md5
            exercise(root, build, True)
        assert not v.Patcher().load(str(root / build.exe))[1]
        if (internal/'edition_parity.py').exists():
            from test_edition_parity import fixture
            import edition_parity
            with patch.dict(os.environ, VO_EX_EDITION_TEST='1', VO_EX_TEST_ASPECT='32:9'):
                trial = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(trial)
                b = trial.BUILDS[build.md5]
                raw = fixture(b)
                raw[:sections[0][0]] = data[:sections[0][0]]
                candidate = edition_parity.controller_build(vars(trial), b, raw)
                trial.CUSTOM_BUILDS |= {b.md5}
                for pos, old, _ in reversed(trial.by_key(candidate)['padxinput'][2]):
                    if pos < b.size:
                        raw[pos:pos+len(old)//2] = bytes.fromhex(old)
                trial.CUSTOM_BUILDS -= {b.md5}
                data = raw
                game = root/'trial game'
                game.mkdir()
                art = bytes(b.art[1])
                b.art = (b.art[0], len(art), hashlib.md5(art).hexdigest(), *b.art[3:])
                (game/b.art[0]).write_bytes(art)
                exe = game/b.exe
                exe.write_bytes(data)
                with patch.object(trial, 'hashlib', wraps=hashlib) as hashes, patch.object(sys.modules['normal_install'], 'hashlib', hashes):
                    hashes.md5.side_effect = fixture_md5
                    p = trial.Patcher()
                    assert p.load(str(exe))[1]
                    for ratio, size in [('4:3',False), ('16:9',(1920,1080)),
                                        ('21:9',(2560,1080)), ('32:9',(3840,1080))]:
                        def inspect(patcher, options):
                            assert options['hires'] == (True if b is trial.PVR else size)
                            assert trial._PRIVATE_3840 == (b is not trial.PVR and ratio == '32:9')
                            if b is not trial.PVR and size:
                                trial._hires_check_size(*size)
                            return True, []
                        result, logs = edition_parity.trial_apply(vars(trial), p, data,
                                                                   {'hires': True}, inspect, ratio)
                        assert result and not trial._PRIVATE_3840, logs
                    ok, log = p.apply({'padxinput': True})
                    assert ok, log
                    assert (game/'vontanita.dll').read_bytes() == trial.tanita_dll()
                    assert p.build is b and b.md5 not in trial.CUSTOM_BUILDS
                    assert not trial._PRIVATE_3840
                    assert not p.load(str(exe))[1]
                    p.restore()
                    assert exe.read_bytes() == data
                    assert not (game/'vontanita.dll').exists()
                    assert not (game/'.vo-ex-trial-helper').exists()
                    print('PASS trial Apply/Restore', b.short)

for path in map(Path, sys.argv[2:]):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder) / 'game'
        shutil.copytree(path, root)
        exe = root / ('vonpvr.exe' if (root / 'vonpvr.exe').exists() else 'v_on.exe')
        edition = v.BUILDS[hashlib.md5(exe.read_bytes()).hexdigest()]
        assert edition in (v.OEM, v.JP, v.PVR)
        exercise(root, edition, False)
