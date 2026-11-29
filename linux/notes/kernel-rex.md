# The kernel of Rex: 6.12 and 7.1

## Question

How do the uConsole patches of Rex differ between his branches
rpi-6.12.y and rpi-7.1.y, and what would porting them take?

## Branches

Read on 2026-10-19 (the Linux source clone, `sources/kernel/compare/`).

| branch | tip | version | state of Raspberry Pi |
|---|---|---|---|
| rex/rpi-6.12.y | 2026-07-16 | 6.12.95 | rpi-6.12.y alive, 6.12.113 on 2026-10-19; "oldstable" |
| rex/rpi-7.1.y | 2026-07-28 | 7.1.4 | rpi-7.1.y stopped at 7.1.13 on 2026-09-08 |
| — | — | — | rpi-6.18.y: 6.18.57; the tag `stable_20260911` (Raspberry Pi OS) is 6.18.50 |
| — | — | — | rpi-7.3.y: 7.3.0, the newest |

Rex has no 6.18 branch.

## Own commits of Rex

A plain compare of rex/rpi-7.1.y with rpi/rpi-7.1.y shows 714 commits.
Raspberry Pi rebuilt its rpi-7.1.y after Rex took it: the merge base is
the upstream tag "Linux 7.1.4". 708 of the 714 have the subject of a
commit of Raspberry Pi; they are its own patches in older copies. Rex's
own work is 6 commits on 7.1 and 10 on 6.12
([rex-7.1-own.tsv](../sources/kernel/compare/rex-7.1-own.tsv), `rex-6.12-own.tsv`; patches in
`repo-uconsole/sys-kernel/uconsole-pi-kernel/patches/` of the builder).

| change | 6.12 | 7.1 |
|---|---|---|
| overlays `clockworkpi-uconsole-cm3`, `-cm4`, `-cm4s`, `-cm5`, `-custom-battery`, `devterm-cm5` | yes | yes, the same files |
| overlay `clockworkpi-uconsole` (CM4, old name) | yes | **removed**; use `clockworkpi-uconsole-cm4` |
| overlay `clockworkpi-devterm` | yes | renamed `clockworkpi-devterm-cm4` |
| `panel-cwu50` | CM4/CM5 only | **merged** with the CM3 driver: one module for `cw,cwu50`, `clockwork,cwu50-cm3`, `clockwork,cwu50-cm4s`; +492 −268 |
| `panel-cwu50-cm3` | separate driver | removed, part of `panel-cwu50` |
| `panel-cwd686` | yes | +2 lines of includes |
| `ocp8178_bl` | yes, with the cold start fix | the same; one include changed |
| `axp20x_battery`, `axp20x_ac_power` | yes | the same; `psy_cfg.of_node` became `psy_cfg.fwnode` |
| `axp20x` CHGLED fix | yes | yes |
| defconfig: AXP | MFD, I2C, regulator, PEK built in (`=y`) | **modules** (`=m`) |
| `v4l2loopback` | yes | yes |
| OpenVPN (`CONFIG_OVPN=m`) | no | yes |
| M5Stack Cardputer Zero drivers | no | yes; not for the uConsole |

So 7.1 adds no new support for the uConsole. It merges the two panel
drivers, renames two overlays, follows API changes of the kernel, and
builds the AXP drivers as modules.

A config.txt of 6.12 with `dtoverlay=clockworkpi-uconsole` in `[pi4]`
loads nothing on 7.1: the overlay is gone. On a CM5 nothing changes.

## Porting

`git apply --cached --3way` into an index of the target tree, without a
build:

| patches | target | result |
|---|---|---|
| rex-6.12, all 10 | rpi-6.12.y (6.12.113) | clean |
| rex-7.1, 0001-0004 (uConsole part) | rpi-7.1.y (7.1.13) | clean |
| rex-7.1, 0001-0004 | rpi-6.18.y (6.18.57) | clean |
| rex-7.1, 0001-0004 | rpi-7.3.y (7.3.0) | conflicts in `drivers/gpu/drm/panel/Kconfig` and `drivers/mfd/axp20x.c` |

Clean means the text applies. Whether it builds is not checked yet.

## Open questions

- Which kernel: 6.12 (LTS, the patches of Rex tested there), 6.18 (LTS,
  the kernel of Raspberry Pi OS now), or 7.x?
- Do the 7.1 patches build on 6.18?
