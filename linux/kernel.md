# Kernel

The kernel of the uConsole: Raspberry Pi rpi-7.3.y with the patches it
needs ([gentoo-image.md](notes/gentoo-image.md), [kernel-rex.md](notes/kernel-rex.md),
[kernel-cm5-6.18.md](notes/kernel-cm5-6.18.md), [kernel-cm5-7.x.md](notes/kernel-cm5-7.x.md)).

## Files

`files/` is the directory of the package:
`sys-kernel/uconsole-pi-kernel/files/` of the overlay `UCONSOLE_REPO` names.

| path | what |
|---|---|
| `files/<release>/uconsole.config` | config lines merged over the defconfig, for both modules; among them 48 bits of virtual address, for FEX |
| `files/<release>/uconsole-cm5.config`, `files/<release>/uconsole-cm5-16k.config`, `files/<release>/uconsole-cm4.config` | config lines of one platform, merged after `uconsole.config`: the name of the release (`CONFIG_LOCALVERSION`), and the pages of the CM5, 4K or 16K (USE `cm5-16k`) |
| `files/<release>/modules-load-ntsync.conf` | `/usr/lib/modules-load.d/ntsync.conf`: loads `ntsync` at boot; `/dev/ntsync` has no alias that would load it |
| `files/7.3.1/patches/` | the 7.3.1 series, on rpi-7.3.y `e4d5c8fdad5e` (7.3.1, 2026-11-06); see below |
| `files/7.3.6/patches/` | the 7.3.6 series on rpi-7.3.y `85ff281d5380`, with AXP228 wake setup logging |
| `files/patches/rex-7.1/` | the 6 own commits of Rex on rpi-7.1.y, `git format-patch -1` each, in the order of [rex-7.1-own.tsv](sources/kernel/compare/rex-7.1-own.tsv). 0001-0004 are the uConsole; 0005 OpenVPN; 0006 M5Stack Cardputer Zero |
| `files/patches/rex-6.12/` | the 10 own commits of Rex on rpi-6.12.y, `git format-patch rpi/rpi-6.12.y..rex/rpi-6.12.y --no-merges` |
| the Linux source clone | bare partial clone; branch `uconsole-7.3` holds the series. See "The clone" |

## The series `files/7.3.1/patches/`

`git format-patch rpi/rpi-7.3.y..uconsole-7.3` from `linux.git`.

| patch | from | what |
|---|---|---|
| 0001 | Rex, 7.1 0001, without v4l2loopback; Kconfig of the panels merged by hand | overlays, panel drivers `cwu50` and `cwd686`, `ocp8178` backlight, AXP battery and AC changes, defconfig lines |
| 0002 | Rex, 7.1 0002 | `axp20x_battery`: voltage_now cache fix |
| 0003 | Rex, 7.1 0004 | `ocp8178`: re-enter 1-wire mode only on cold start |
| 0004 | new | overlay `clockworkpi-uconsole-cm5`: GPIO0/1 muxed as GPIO, for strict pinmux of RP1 |
| 0005 | new | defconfigs: no `CONFIG_VIDEO_V4L2_LOOPBACK` (Gentoo has `media-video/v4l2loopback`) |
| 0006 | new | panels `cwd686`, `cwu50`: the panel API of 7.3. `drm_panel_init()` is gone, `devm_drm_panel_alloc()` sets the panel up; `of_drm_get_panel_orientation()` is `drm_of_get_panel_orientation()` of `<drm/drm_of.h>` |
| 0007 | new | `axp20x`: a PMIC with `system-power-controller` takes its power-off handler at `SYS_OFF_PRIO_DEFAULT + 1`; the watchdog of the BCM2712 takes `SYS_OFF_PRIO_DEFAULT` first on 7.3 ([axp-poweroff.md](notes/axp-poweroff.md)) |
| 0008 | new | overlay `clockworkpi-uconsole-cm5`: `system-power-controller` on the AXP228 |
| 0009 | new | overlay `clockworkpi-uconsole-cm5`: the sound card `uConsole`, the amplifier on GPIO11 and the headphone jack on GPIO10 ([audio-jack.md](notes/audio-jack.md)) |
| 0010 | new | `axp20x_battery`: the watchdog of the silence of the AXP22x. It polls register 0x00 every `axp_wd_ms` (10 s), and every `axp_wd_retry_ms` (1 s) after a fail; `axp_wd_fails` (6) fails in a row call `hw_protection_trigger()`. It logs each fail; `axp20x_battery.axp_wd_log_fails=0` logs only the power off; `axp_wd_ms=0` turns it off. Built in `7.3.1-uconsole-cm5`. Seen on the device on 2026-11-08: the AXP went silent at the end of a discharge; the kernel logged `AXP silence watchdog: no answer, 1 of 6: -6` about 6.5 s after the first failed read of axp-log, then 2 and 3 of 6, 1 s apart; axp-log itself powered the system off at its 10th failed read, before the 6th of the kernel, so the power off by `hw_protection_trigger()` is not seen yet ([20261108T162835Z-d0f849ba.jsonl.gz](../hardware/tools/axp-log/dump/20261108T162835Z-d0f849ba.jsonl.gz) of the hardware, records `kmsg` and `event`). To go when the module `uconsole_soft_battery` takes its place (`uconsole-soft-battery`, decision D4) |
| 0011 | new | overlay `clockworkpi-uconsole-cm5`: a node `iio-hwmon` for the five channels of the ADC of the AXP228, hwmon `axp_hwmon`: `temp1` the PMIC, `in1` the battery, `curr1` charge, `curr2` discharge, `in2` TS. In this overlay: it exports no `axp_adc`, and the firmware does not resolve the label from another overlay. Checked on the device on 2026-11-08 as an overlay of its own in place of this one, the same `.dtbo` |
| 0012 | new | `axp20x_adc`: the IIO device takes the name of its MFD cell (`axp22x-adc`). The name came from `platform_get_device_id()`, NULL when the device tree matched the device (the node `adc` of the overlay): the IIO device had no file `name`. Not built yet |
| 0013 | new | `axp20x`: the cell of the key of the AXP22x has its short and long press interrupts, `PEK_SHORT` and `PEK_LONG` (IRQ18, IRQ19; AXP228 datasheet, 9.1 and REG 42H) |
| 0014 | new | `axp20x-pek`: from the node of an AXP22x, the child nodes `pek-short-press` and `pek-long-press` (`linux,input-type` `EV_KEY` or `EV_SW`, `linux,code`; the long one `x-powers,time-ms`, REG 36H bits 5-4) and `x-powers,pek-power-off-ms` (REG 36H bits 3, 1-0; 0 turns it off). With a press node the key sends its events only, not `KEY_POWER` on its edges. Built with gcc for x86_64, `W=1`, no warning |
| 0015 | new | dt-bindings `x-powers,axp152.yaml`: the properties of 0014. `dt_binding_check` not run |
| 0016 | new | overlay `clockworkpi-uconsole-cm5`: a short press is `SW_LID`, a press of 2.5 s `KEY_POWER`, a press of 10 s cuts the power. The desktop does not follow yet (`plans` of the builder, `power-key-lid.md`) |

Left out of Rex's 7.1 set: 0003 (CHGLED fix, in mainline 7.3 as
`mfd: axp20x: Preserve other control bits when powering off`), 0005
(OpenVPN, already a module in the defconfigs of Raspberry Pi), 0006
(M5Stack Cardputer Zero). The series applies with `patch -p1`, as the
ebuild applies it, to `e4d5c8fdad5e` (2026-11-08: no fuzz, an offset in
the defconfigs). On the base before, `6634f17dc134` (7.3.0-rc7), its C
files and overlays built with clang for `bcm2711_defconfig` and
`bcm2712_defconfig` (a check with clang, 2026-10-24). On 7.3.1 they are not built
yet: no LLVM here.

`W=1` gives one warning, of Rex's code, not fixed: `ocp8178_bl.c:218`,
the global `backlight` is set and never read.

## Check

Before the package, the series is checked with clang and clangd: each
patch applies, the C files it touches and the overlays build for arm64
with `W=1`, and clangd reads them. clang finds errors of the API and of
the C, not every warning of gcc. The package, built with gcc, stays the
last test.

To fix a patch: make it in the clone (`linux.git`, branch
`uconsole-7.3`, `git format-patch`) into `files/<release>/patches/`,
check it again, then give the package a new version ("Package").

## Package

The kernel is the package `sys-kernel/uconsole-pi-kernel` of the repository
`uconsole` (`repo-uconsole/` of the builder). The builder builds it as each
other package, and the uConsole takes its binary package from the
binhost: `README.md` of the builder, "Build packages". There is no other build
of the kernel.

The ebuild needs nothing but its directory. The source is the tarball of
`UCONSOLE_BASE` from GitHub (`SRC_URI`, with its line in `Manifest`);
`files/` has the series (`patches/`), the fragments of the configuration
(`uconsole.config`, `uconsole-cm5.config`, `uconsole-cm5-16k.config`,
`uconsole-cm4.config`).

What it does:

| phase | what |
|---|---|
| `src_prepare` | `eapply` of the series, then `eapply_user` (`/etc/portage/patches/sys-kernel/uconsole-pi-kernel/`, for a test on the builder) |
| `pkg_setup` | the kernels of the USE flags: `cm5`, `cm4`, both (no default: `package.use/uconsole-pi-cm5` of the builder); `cm5-16k` adds the kernel `cm5-16k` beside `cm5`, before it, so `cm5` takes `/usr/src/linux` |
| `src_configure` | for each kernel, in `build-<platform>/`: its defconfig, the fragments merged over it, `olddefconfig`; stops if a line of a fragment is not in the result |
| `src_compile` | `make Image modules dtbs` for each kernel (no `dtbs` for `cm5-16k`: those of `cm5`), with `KCFLAGS=-mtune=` of its CPU (`cortex-a72`, `cortex-a76`), with ccache of the builder; the flags of `make.conf` and of the environment are unset |
| `src_install` | for each kernel: the kernel, the device trees and the overlays into `/boot`, the FAT partition; the modules into `/lib/modules/<release>`; the tree for external modules into `/usr/src/linux-<release>` (`install-extmod-build` of the kernel), with `/lib/modules/<release>/build` pointing to it. `/usr/src/linux` points to the last kernel, the CM5 when it is built: packages of modules are built for it only. Once: `/usr/lib/modules-load.d/ntsync.conf` |

A kernel per platform:

| platform | defconfig | fragments | pages | file | device trees |
|---|---|---|---|---|---|
| `cm5` | `bcm2712_defconfig` | `uconsole.config`, `uconsole-cm5.config` | 4K (the defconfig has 16K) | `kernel_2712.img` | `bcm2712*.dtb` |
| `cm5-16k` (USE `cm5-16k`, beside `cm5`) | `bcm2712_defconfig` | `uconsole.config`, `uconsole-cm5-16k.config` | 16K | `kernel_2712_16k.img` | those of `cm5` |
| `cm4` | `bcm2711_defconfig` | `uconsole.config`, `uconsole-cm4.config` | 4K | `kernel8.img` | `bcm2711-rpi-cm4*.dtb` |

The release is `<version>-uconsole-<platform>` (`CONFIG_LOCALVERSION` of
the fragment of the platform): the kernels of both platforms are in one
package, each with its own `/lib/modules/<release>`. The package needs
`sys-boot/uconsole-pi-firmware`: its `config.txt` and `cmdline.txt` in
`/boot` (`CONFIG_PROTECT`), and the firmware of the CM4.

The file is the name the firmware looks for: on the CM5 it takes
`kernel_2712.img` first, on the CM4 `kernel8.img`.

### A change of the series

The builder takes a binary package of the same version again, and the
uConsole updates only to a new version. So a change of a patch, of a
fragment or of the ebuild is a new version of the package, and of
`virtual/dist-kernel` with it: `7.3.1_p<YYYYMMDD>`, the day of the
change, `-rN` for a second change in one day. The new version of the
virtual builds the packages of modules again.

### A new base

`UCONSOLE_BASE` of the ebuild is the base commit. When it moves (rpi-7.3.y
on a new release, say): set it, check the series, give the package a new
version (a new release of Linux: its number before `_p`), then
`ebuild uconsole-pi-kernel-<version>.ebuild manifest` on a Gentoo host
for the new line of `Manifest`.

## Configuration

The ebuild makes `.config` of a platform in three steps:

1. the defconfig of the target (`bcm2712_defconfig` or
   `bcm2711_defconfig`, with the lines of patches 0001 and 0005);
2. `uconsole.config`, then `uconsole-<target>.config`
   (`merge_config.sh -m`): a line of a fragment wins over the defconfig,
   a line of `uconsole-<target>.config` over `uconsole.config`;
3. `olddefconfig`: each option not set takes its default, and the
   dependencies are resolved.

### Turn an option on or off

Write a line into a fragment: `uconsole.config` for every platform,
`uconsole-cm5.config`, `uconsole-cm5-16k.config` or `uconsole-cm4.config`
for one.

| to | line |
|---|---|
| build it into the kernel | `CONFIG_BTRFS_FS=y` |
| build it as a module | `CONFIG_NHPOLY1305_NEON=m` |
| set a value | `CONFIG_LOCALVERSION="-uconsole-cm5"` |
| turn off an option the defconfig turns on | `# CONFIG_DEBUG_INFO is not set` |
| go back to the defconfig | delete the line |

An option off is written exactly so: `# CONFIG_<NAME> is not set`.
`CONFIG_<NAME>=n` means the same to Kconfig, but `.config` writes it as
`# ... is not set`, so the check below does not find `=n` and stops. An
option off takes its dependent options with it.

Then check the series again and give the package a new version
("Package").

### When an option does not take

`olddefconfig` drops an option whose dependencies are not met, and says
nothing. So the ebuild looks for each line of the fragments in the final
`.config`, and stops on the first one that is not there:

```
not in .config: CONFIG_NO_SUCH_OPTION=y (uconsole-cm4.config)
```

The name is wrong, or a dependency is off. The dependencies are in
`menuconfig`, on a tree of the base with the series and the `.config`
of the platform:

```sh
cd /var/tmp/uconsole-kernel/linux
make O=../check-cm5 ARCH=arm64 LLVM=1 menuconfig   # "/" and the name: "Depends on"
```

Put the dependency into the fragment too. To see what changed against
the defconfig after a work in `menuconfig`:

```sh
make O=../check-cm5 ARCH=arm64 LLVM=1 savedefconfig
diff arch/arm64/configs/bcm2712_defconfig ../check-cm5/defconfig
```

Move the lines of the diff into a fragment; `menuconfig` itself keeps
nothing.

### See the result

```sh
grep NHPOLY1305 /usr/src/linux/.config                       # the package: builder, uConsole
modprobe configs; zcat /proc/config.gz | grep NHPOLY1305    # the uConsole: IKCONFIG=m
```

Flags of the compiler are not options of the configuration: `KCFLAGS`
in the environment of the build adds them, at the end of the command,
so a `-Wno-...` or `-fno-...` turns off one the kernel sets
(for the package: `KCFLAGS="..."` in
`/etc/portage/env/sys-kernel/uconsole-pi-kernel` of the builder).

## The clone

Fetched on 2026-10-19 with `--filter=blob:none --shallow-since=2025-06-01`
(rpi-7.2.y with `--depth=1`). Remotes: `rex` =
https://github.com/ak-rex/ClockworkPi-linux, `rpi` =
https://github.com/raspberrypi/linux.

```sh
git init --bare linux.git && cd linux.git
git remote add rex https://github.com/ak-rex/ClockworkPi-linux
git remote add rpi https://github.com/raspberrypi/linux
git config gc.auto 0    # lazy blob fetches start a gc each time otherwise
git fetch --filter=blob:none --shallow-since=2025-06-01 rex \
    rpi-6.12.y:refs/remotes/rex/rpi-6.12.y rpi-7.1.y:refs/remotes/rex/rpi-7.1.y
git fetch --filter=blob:none --shallow-since=2025-06-01 rpi \
    rpi-6.12.y:refs/remotes/rpi/rpi-6.12.y rpi-7.1.y:refs/remotes/rpi/rpi-7.1.y \
    rpi-6.18.y:refs/remotes/rpi/rpi-6.18.y rpi-7.3.y:refs/remotes/rpi/rpi-7.3.y
git fetch --filter=blob:none --depth=1 rpi rpi-7.2.y:refs/remotes/rpi/rpi-7.2.y
git branch uconsole-7.3 rpi/rpi-7.3.y   # then git am files/7.3.1/patches/*
```
