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
