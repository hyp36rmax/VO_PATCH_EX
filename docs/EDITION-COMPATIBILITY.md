# Windows installation by edition

The patcher identifies the executable by its original contents. Use Install
for a disc image or select the installed executable. Use Restore Original
before changing patch options on an existing patched copy.

| Edition | Executable | Packaged Apply route | Validation |
|---|---|---|---|
| English Retail | v_on.exe | Experience | Original-file regression tests |
| Japanese rerelease | v_on.exe | Experience | Original-file regression tests |
| USA OEM | v_on.exe | Upstream | Synthetic tests only |
| Japanese original | v_on.exe | Upstream | Synthetic tests only |
| PowerVR | vonpvr.exe | Upstream | Synthetic tests only |

Upstream editions retain Gamepad (XInput), Twin-stick (XInput), Keyboard
(Simple) and Keyboard (Real) when XInput support is enabled. The dedicated
controller profiles and F5 Display submenu require Experience. The PowerVR
edition uses SGL. Its optional 1024×576 widescreen setting and renderer
installation prompt follow upstream behavior.

## Development checks

Run `python tools/experience/test_upstream_editions.py PACKAGE [GAME_DIR ...]`
with an extracted development package and separate clean installations.
The test works on temporary copies. Without game directories it exercises
only generated PE fixtures. These check the loader, patch routing, backups,
repeated restore, XInput patch generation and static PowerVR widescreen sites.
They cannot verify original instructions, dynamic HUD hooks or Windows output.

| Required original | MD5 |
|---|---|
| USA OEM | `4c70f780a7f0d98d74be62304fb99021` |
| Japanese original | `9764d946ffc8cee94788707c91753478` |
| PowerVR | `383d3bff66504954f84924a0b41dc3fa` |

Before enabling expanded profiles, verify both players' device dispatch,
F7 and persistence against each original. The 29 additional controller
sites are absent from all three maps. For display support, locate and test
each edition's F5 callback, startup and resize paths. Verify SGL presentation
independently before enabling any PowerVR dual-output mode.

## PVR02 private Windows trial

The table above describes normal launch. Development packages also include
`Test-Editions.cmd`. Choose 1 for controllers only, including PowerVR. Choose 2 for
the optional OEM or original Japanese aspect trial. Use a separate clean directory for each edition. Enable XInput
to install expanded F7 profiles, including Reflex Adapt Dreamcast and Saturn.
The patcher checks the original file and controller dispatch instructions
before applying the trial. If a check fails, retain the offset from the log.

| Edition | Trial single-display choices with resolution patch enabled |
|---|---|
| USA OEM, Japanese original | Native, 1920×1080, 2560×1080, 3840×1080 |
| PowerVR | Controller Expansion only. All aspect overrides ignored. |

Leaving the resolution option unchecked retains native rendering. Restore
Original before changing profiles. F5 Display, dual output and live aspect
switching are unavailable on these editions. Retail and Japanese rerelease
continue through the standard Experience route.

Run `python tools/experience/test_edition_parity.py PATH_TO_JPRE_EXE` to compare
the mapped controller patch with the Japanese rerelease reference. The other
three layouts use synthetic fixtures. Real installation, controller assignment,
rendering and gameplay remain unverified on those editions.

## PVR03 extended display build

The private four-edition build routes USA OEM and Japanese original through
the same F5 Display dialog, startup profiles, configuration store and
Apply/Restore transaction as Retail and Japanese rerelease. Use normal patcher
launch for those editions. F5 selects Single Display (4:3, 16:9, 21:9 or
32:9), Dual Display Versus or Dual Display Mirror. Restart to apply.
PowerVR stays on the upstream SGL path with optional controller trials only.

The checked-in catalog still covers Retail and Japanese rerelease. It does
not contain OEM or Japanese original recipes. The two-edition development
package retains the PVR02 trial above. The extended build requires four
verified original installations, NASM, Capstone and the existing wrapper
build toolchain. Keep original files and generated output outside Git.

From the repository root, substitute the four installation directories in
the following commands. Use a fresh output directory.

    python tools/experience/build_catalog.py ../extended RETAIL JPRE --oem OEM --jp JP
    python tools/experience/test_catalog_identity.py ../extended RETAIL JPRE OEM JP

Build the mode-aware wrapper with the existing build workflow and
`--profiles ../extended/game_profiles.h`. Pass that wrapper directory and
the same catalog to `package_normal.py` with `--build-kind development`.
Run `test_normal_package.py PACKAGE` and
`test_normal_install.py PACKAGE RETAIL JPRE OEM JP` from tools/experience
using absolute paths. The build rejects a mismatched wrapper or incomplete
catalog. Never reuse a two-edition wrapper with the four-edition catalog.

**Verified with synthetic layouts** — Five profile images per additional
edition, startup plan replay, integrated Apply, failed runtime write rollback
and Restore. Run `python tools/experience/test_display_editions.py` without
game files to repeat those checks.

**Needs validation** — The original OEM and Japanese executable layouts,
4,096 real recipe combinations, physical F5 persistence, F4 transitions,
movie playback, dual output, Local VS and controller assignment on Windows.
