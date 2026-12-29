"""Private edition trials. Resolve F7 tables only after original-file verification."""
import copy
import hashlib
import struct
from pathlib import Path


def word(value):
    return struct.pack('<I', value)


def controller_build(scope, original, raw):
    build = copy.copy(original)
    build.sites = dict(original.sites)
    build.symbols = dict(original.symbols)
    reference = scope['JPRE'].symbols
    for name in ('DEV_MAX RAPH_DC_DEVICE RAPH_SATURN_DEVICE DEV_POS DEV_NUM '
                 'CUSTOM_EDIT_DEVICE CUSTOM_DEVICE TANITA_DEVICE HORI_DEVICE').split():
        build.symbols[name] = reference[name]
    for i in range(7):
        key = 'PROFILE_%d' % i
        build.symbols[key] = reference[key]

    def check(pos, expected):
        if pos < 0 or raw[pos:pos+len(expected)] != expected:
            raise ValueError('Unexpected controller layout at file offset %#x' % pos)

    def anchor(key):
        pos, old = original.sites[key]
        check(pos, bytes.fromhex(old))
        return pos

    found = {}

    def add(key, pos, value):
        check(pos, value)
        found[key] = (pos, value.hex())

    for player, key in enumerate((0x422a8, 0x1bc13b), 1):
        pos = anchor(key)
        base = build.va(pos-4)
        local = raw[pos-22:pos-21]
        check(pos-24, b'\x83\x7d'+local+bytes.fromhex('070f872a0000008b45')+local)
        add(key-21, pos-21, b'\x07')
        add(key-11, pos-11, bytes.fromhex('ff2485')+word(base))
        build.symbols['RAPH_DISPATCH%d' % player] = base
        for delta in (12, 16, 20):
            add(key+delta, pos+delta, word(build.symbols['SIMPLESTUB%d' % player]+37))

    # Each table is addressed by jmp [eax*4+base]. Retain the source
    # operands for apply_feature's second check against the actual image.
    for key, prefix, slots in ((0x9520f, 0, (12, 16)), (0x95bdc, 8, (8, 12)),
                               (0x96253, 4, (12, 16, 20)), (0x96731, 0, (8, 12, 16, 20))):
        pos = anchor(key)
        base = pos-prefix
        check(base-7, bytes.fromhex('ff2485')+word(build.va(base)))
        for delta in slots:
            dest, = struct.unpack_from('<I', raw, pos+delta)
            if not pos-2048 <= build.off(dest) <= pos+512:
                raise ValueError('Unexpected F7 jump target at %#x' % (pos+delta))
            add(key+delta, pos+delta, word(dest))
    page = anchor(0x95bdc)+16
    check(page, bytes.fromhex('8b45ec'))
    save = anchor(0x96253)+24
    check(save, b'\x68')
    build.symbols.update(CUSTOM_PAGE_END=build.va(page), SAVENONE=build.va(save))
    for delta in (1, 2, 3):
        add(0x958a1+delta, anchor(0x958a1)+delta, b'\x02')
    pos = anchor(0x9651a)
    add(0x964c9, pos-81, b'\x08')
    for key in (0x964d6, 0x964ec):
        add(key, pos+key-0x9651a, word(build.va(anchor(0x26c218))))
    for key in (0x9522e, 0x95248):
        if original is scope['PVR'] and original.sites[key] is None:
            found[key+13] = None
        else:
            add(key+13, anchor(key)+13, b'\x07')
    if found.keys() != scope['CUSTOM_DISPATCH_SITES']:
        raise ValueError('Incomplete F7 map')
    build.sites.update(found)
    return build


def trial_apply(scope, patcher, raw, wanted, apply, aspect):
    original = patcher.build
    enabled = scope['CUSTOM_BUILDS']
    wide = scope['_PRIVATE_3840']
    root = Path(patcher.exe_path).parent
    helper = root/'vontanita.dll'
    marker = root/'.vo-ex-trial-helper'
    created = False
    ok = False
    try:
        options = dict(wanted)
        # SGL stays entirely under upstream control, including its wide option.
        if original is not scope['PVR'] and options.get('hires') and aspect:
            sizes = {'4:3': False, '16:9': (1920, 1080), '21:9': (2560, 1080),
                     '32:9': (3840, 1080)}
            if aspect not in sizes:
                raise ValueError('Unsupported aspect ratio')
            options['hires'] = sizes[aspect]
            scope['_PRIVATE_3840'] = aspect == '32:9'
        if options.get('padxinput'):
            patcher.build = controller_build(scope, original, raw)
            scope['CUSTOM_BUILDS'] = enabled | {original.md5}
            scope['_check_table'](patcher.build)
            dll = scope['tanita_dll']()
            if helper.is_symlink() or (helper.exists() and helper.read_bytes() != dll):
                raise ValueError('Existing controller helper differs. Use a clean test folder.')
            if not helper.exists():
                with marker.open('xb') as receipt:
                    created = True
                    receipt.write((original.md5+hashlib.sha256(dll).hexdigest()).encode())
        ok, logs = apply(patcher, options)
        return ok, logs + ['Private edition trial. F5 Display and dual output are unavailable.']
    except (ValueError, KeyError, AssertionError, OSError, struct.error) as exc:
        return False, ['Edition trial stopped: '+str(exc)]
    finally:
        patcher.build = original
        scope['CUSTOM_BUILDS'] = enabled
        scope['_PRIVATE_3840'] = wide
        if created and not ok:
            if helper.is_file() and helper.read_bytes() == dll:
                helper.unlink()
            marker.unlink()


def validate_catalog(index, kind):
    editions = ['retail', 'jpre', 'oem', 'jp']
    if kind != 'development' or index['display_editions'] != editions:
        raise ValueError('Unexpected development display editions')
    if index['keys'] != ['hires', 'padxinput', 'nodisc', 'debugbox', 'defaults',
                         'sound', 'movie', 'credits', 'bosses', 'bossunlock']:
        raise ValueError('Unexpected development options')
    expected = {f'{name}/{mask}.json' for name in editions
                for mask in range(1 << len(index['keys']))}
    if set(index['entries']) != expected:
        raise ValueError('Incomplete development display catalog')
