# uConsole Linux research

Linux findings for the ClockworkPi uConsole. See the [hardware overview](../hardware/README.md) for board and battery findings.

## Contents

- [Evidence](#evidence)
- [Notes](#notes)
- [Reference material](#reference-material)

## Evidence

### HDMI hotplug on the CM5

The journal records a fresh probe for each new display. Reconnecting
the same Rokid Max kept the existing profiles.

| Time | Display | Journal message |
|---|---|---|
| 00:07:21 | XG27ACS | `made again: b true` |
| 00:08:10 | Rokid Max | `made again: b true` |
| 00:08:30 | Rokid Max | `the profiles fit` |

[Hotplug finding](notes/hdmi-audio-hotplug.md#decision) ·
[Device journal](sources/device/hdmi-audio-2026-11-13.txt)

## Notes

| question | state | note |
|---|---|---|
| The kernel of Rex: 6.12 against 7.1, porting | compared | [notes/kernel-rex.md](notes/kernel-rex.md) |
| Gentoo image for the SD card | built by the builder (`make build image`); the image boots on the uConsole (2026-10-31) | [notes/gentoo-image.md](notes/gentoo-image.md) |
| The uConsole does not power off in full on the Gentoo image (the LED stays on) | fixed: the patches 0007, 0008 of the kernel | [notes/axp-poweroff.md](notes/axp-poweroff.md) |
| The speakers and the headphone jack | the way of Rex read; the kernel and ALSA UCM chosen, in work | [notes/audio-jack.md](notes/audio-jack.md) |
| No HDMI sound in PipeWire for a display plugged after the start | explained: PipeWire probes the card once, vc4 opens no PCM with no display; no fix upstream; WirePlumber makes the card again by `ReserveDevice1` (package `raspberry-pi-wireplumber-hdmi`; tried on the CM5 with two displays on 2026-11-14), the other workarounds put off to `plans`; a patch of ACP to do | [notes/hdmi-audio-hotplug.md](notes/hdmi-audio-hotplug.md) |
| The CM5 in Raspberry Pi 6.18 against 7.x | compared; little for the CM5, no 7.x LTS | [notes/kernel-cm5-7.x.md](notes/kernel-cm5-7.x.md) |
| The values of `clockworkpi-custom-battery` for the cells | formula, values per cell, forum advice | [notes/custom-battery.md](notes/custom-battery.md) |
| What others did for the level of the battery: forum, patches, `adc-battery-helper` | searched 2026-11-12; nothing learns a curve to the silence of the PMIC | [notes/battery-level-software.md](notes/battery-level-software.md) |
| Suspend to RAM on the CM5 | deep sleep resumes by RTC with patched BL31 and NVMe; case key and USB wake failed; s2idle is hidden by the kernel | [notes/suspend-cm5.md](notes/suspend-cm5.md) |
| Flags of the compiler for Gentoo on arm64 and the CM5 | answered: the flags of `cm5.conf` stay; hardened is not taken; the protections of the cross gcc of the builder to check | [notes/compiler-flags.md](notes/compiler-flags.md) |
| cpufreq-dt and power-profiles-daemon on the CM5 | explained: the table comes from the firmware; the daemon only shows a profile | [notes/cpufreq-cm5.md](notes/cpufreq-cm5.md) |
| A core of the CM5 taken off line and back | CPU1 returns on CM5 with the TF-A hotplug patch; the EEPROM copy failed | [notes/cpu-hotplug-cm5.md](notes/cpu-hotplug-cm5.md) |
| The CM5 in Raspberry Pi 6.12 against 6.18 | compared; strict pinmux of 6.18 breaks the AXP bus of Rex's overlay | [notes/kernel-cm5-6.18.md](notes/kernel-cm5-6.18.md) |
| One service of build for the CM5 on the host architecture, qemu by binfmt | in use: all the packages of the uConsole built on 2026-10-31 (13 runs); next steps in the note | [notes/unidev-builder.md](notes/unidev-builder.md) |
| binfmt_misc and the image `tonistiigi/binfmt`: what a registration does | read from the sources; not run | [notes/binfmt.md](notes/binfmt.md) |
| The GPT image does not boot from the SD card | explained: Windows rewrites the GPT after rpi-imager; write the image on Linux; boot not tried | [notes/gpt-windows.md](notes/gpt-windows.md) |
| The steps of the backlight: `ocp8178_bl_table`, 9 steps against 32 codes of the chip | read from the driver; up to 32 steps possible, the curve not checked on the device | [notes/backlight-steps.md](notes/backlight-steps.md) |
| feedbackd of GURU does not compile its GSettings schema: the daemon aborts | explained; on the device `glib-compile-schemas` is the fix; the ebuild not fixed | [notes/feedbackd-schemas.md](notes/feedbackd-schemas.md) |
| Windows programs for x86 by Wine and fex-xtajit | read from the ebuilds; not tried on the device | [notes/wine-fex.md](notes/wine-fex.md) |
| Linux programs for x86 by FEX and binfmt_misc: `app-emulation/FEX` of the overlay `asahi` | read from the ebuild; not built, not tried on the device | [notes/fex.md](notes/fex.md) |
| pwvucontrol crashes at the start | fixed: `Stream::set_control` of pipewire-rs ends no variadic list; a user patch of the builder, tried on the device; no report upstream yet | [notes/pwvucontrol-crash.md](notes/pwvucontrol-crash.md) |
| accounts-daemon writes "Unable to open /etc/tcb" | explained: a check with no switch in the code and in the ebuild; an empty `/etc/tcb` is the fix; not in the image | [notes/accounts-daemon-tcb.md](notes/accounts-daemon-tcb.md) |
| The Wi-Fi of the CM5: the power save and the region | read from the kernel: the power save is on by default and kept until a command; `iw reg set` is ignored after an intersection with the country of the access point; the fix not tried | [notes/wifi-cm5.md](notes/wifi-cm5.md) |
| The watchdog of the CM5: the timeout, the action, the bootloader | read from the driver and the release notes: about 16 s, a full reset, no power off; `BOOT_WATCHDOG_*` of the EEPROM not tried | [notes/watchdog-cm5.md](notes/watchdog-cm5.md) |
| The power key as a lid (short press) and a power key (long press) | patches 0013-0016 of the kernel, built for x86_64 only; the desktop in part (`sway-bindings.conf`), logind put off; not tried on the device | [notes/power-key-lid.md](notes/power-key-lid.md) |

## Reference material

- [Device dumps](sources/device/README.md)
- [Kernel comparisons](sources/kernel/compare)

Each group lists its files and where they come from:

- [System setup](setup.md): packages, restore steps, and the Gentoo builder.

- [sources/](sources/README.md): kernel files, forum posts and web pages
  on the system, Waybar, the yota9 drivers for a CM5 uConsole.
- [kernel/](kernel.md): clone of the kernels of Rex and Raspberry
  Pi, the patches of Rex.
