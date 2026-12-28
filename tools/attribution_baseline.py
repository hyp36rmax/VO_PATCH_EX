"""Pinned G02/S04 title expectations for historical whole-image comparisons.

Keep every original equality assertion. Rebuild reference images with precisely
the title blob and the two upstream startup changes pinned below.
"""
import hashlib
OLD = '7ab9b719d3fc4c5416ad14a7bdc8975b455c733287b7a03fbdb6d0d59e0c9509'
PREVIOUS = '95e48921bcda166e52e833c4e1e92dd625bfb777faaf6074ad1944823e667dd0'
S04 = '78198b6b498046a03a468291f9aad5b6bc36ecde6a067ff9a34eb2b5794c5c06'
NEW = 'db8ef24f1dea966f4b99c2e390580bfa0398c3f698e96405f2cfb912e8f9a673'
def align(reference, current):
    old = hashlib.sha256(reference.BLOBS['TITLEVER'][0]).hexdigest()
    new = hashlib.sha256(current.BLOBS['TITLEVER'][0]).hexdigest()
    assert old in (OLD, PREVIOUS, S04, NEW) and new == NEW, 'unreviewed attribution change'
    reference.BLOBS = dict(reference.BLOBS, TITLEVER=current.BLOBS['TITLEVER'])
    # The guarded F11 procedure grows by 18 bytes. Relink every historical
    # annex reference at its new address, preserving the original payloads.
    import subprocess
    from pathlib import Path
    import types
    pin = '7da47156dec7322f0b806a91d2c98a048e73cfa7'
    upstream = types.ModuleType('guard_reference')
    upstream.__file__ = reference.__file__
    exec(subprocess.check_output(['git', 'show', pin + ':v-on-patcher.py'],
                                 cwd=Path(__file__).resolve().parents[1]), upstream.__dict__)
    assert current.BLOBS['DEBUGBOX'] == upstream.BLOBS['DEBUGBOX']
    reference.BLOBS['DEBUGBOX'] = upstream.BLOBS['DEBUGBOX']
    for name in ('PVRWIDE', 'PVRHOLD', 'PVRBOSS', 'F5_PVR'):
        assert current.BLOBS[name] == upstream.BLOBS[name]
    for build in (reference.RETAIL, reference.JPRE):
        source = upstream.BUILDS[build.md5]
        for symbol in ('DLGOK', 'DLGBUSY'):
            build.symbols[symbol] = source.symbols[symbol]
    reference.JPRE.sites[0x9520f] = upstream.JPRE.sites[0x9520f]
    for key, _, _, sites in reference.FEATURES:
        if key == 'padxinput' and not any(off == 0x9520f for off, _, _ in sites):
            sites.append((0x9520f, '185d4900', reference.abs32('JOYCHECKOK')))
    # C01 changes four linked controller tables/routines. Pin both complete
    # sets (including relocation records) before re-linking historical images.
    def controller_digest(module):
        blobs = [module.BLOBS[n] for n in ('RAPH', 'PADX', 'DEVORDER', 'PAD_PROFILES')]
        return hashlib.sha256(repr(blobs).encode()).hexdigest()
    assert controller_digest(current) == '2862d97eb39645f324d8cb9f870e9575261c81f978aa84deb420b3c2c899f7fe'
    # The 3840 test compares public and private builds of the same revision.
    # Leave those controller sites untouched for the exact image comparison.
    if controller_digest(reference) != controller_digest(current):
        assert controller_digest(reference) == '6212cd8af1077fa0d504c1fdd10fd017d43d1ecc3bb7ea976f0bc2c5c91465c0'
        for n in ('RAPH', 'PADX', 'DEVORDER', 'PAD_PROFILES'):
            reference.BLOBS[n] = current.BLOBS[n]
        for build in (reference.RETAIL, reference.JPRE):
            assert build.symbols['DEV_MAX'] == 8
            build.symbols.update(DEV_MAX=10, REFLEX_DC_NAME=('PAD_PROFILES', 'reflex_dc'),
                                 REFLEX_SATURN_NAME=('PAD_PROFILES', 'reflex_saturn'))
        for key, _, _, sites in reference.FEATURES:
            if key == 'padxinput':
                for off, before, after in ((0x42293,'07','08'), (0x1bc126,'07','08'), (0x964c9,'08','09')):
                    i = sites.index((off,before,after))
                    sites[i] = (off,before,'0b' if off == 0x964c9 else '0a')
    def stamp(buf, build=reference.RETAIL):
        at = reference.site('TITLEVER').for_build(build) + len(reference.TITLEVER_CODE) - current.TITLEVER_LEN
        buf[at:at + current.TITLEVER_LEN] = current.title_data()
    reference.stamp_version = stamp
    reference.TITLEVER_CODE = reference.link('TITLEVER', reference.RETAIL)
    # Retail Sym/At values are materialized at import. Re-evaluate their
    # original recipes after the reviewed blob-size change (JPRE does this
    # naturally in features()). Do not copy any sites from the current module.
    def rebuild(value):
        if isinstance(value, (reference.Sym, reference.At)):
            return value.for_build(reference.RETAIL)
        return value
    reference.FEATURES = [(key, label, tip,
                           [tuple(rebuild(x) for x in row) for row in sites])
                          for key, label, tip, sites in reference.FEATURES]
    for key, label, tip, sites in reference.FEATURES:
        if key not in ('hires', 'dinput'):
            reference.BY_KEY[key] = (label, tip, sites)
