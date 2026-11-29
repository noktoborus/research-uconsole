# GitHub

Data of pull requests, from `https://api.github.com/repos/...`, and files
of repositories. Taken on 2026-10-24.

| file | origin |
|---|---|
| linux-pr7514.json | raspberrypi/linux pull request 7514, "Enable suspend/resume on Pi 5": state, base, body |
| linux-pr7514-commits.json | its 35 commits |
| linux-pr7514-comments.json | its comments |
| atf-pr1.json | raspberrypi/arm-trusted-firmware pull request 1, "rpi5: Reinitialise the GIC on suspend finish" |
| sys-mods-pr119.json | RPi-Distro/raspberrypi-sys-mods pull request 119, "Inhibit suspend when it will fail" |
| rpi-eeprom-firmware-2712-release-notes.md | https://raw.githubusercontent.com/raspberrypi/rpi-eeprom/master/firmware-2712/release-notes.md: release notes of the bootloader of the 2712, last entry 2026-10-23 |
| rpi-imager-downloadthread.cpp | raspberrypi/rpi-imager, `src/downloadthread.cpp`, commit baceb67 (2026-10-23), taken on 2026-10-26: the write of an image; zeroes the first and last MB, holds the first block to the end |
| gentoo-wine.eclass | gentoo-mirror/gentoo, `eclass/wine.eclass`, commit 2a6080fc5641dff4896a435f97f84363853ddc88, taken on 2026-11-03: Wine on arm64 pulls fex-xtajit |
| gentoo-fex-xtajit-2608.ebuild | the same commit, `app-emulation/fex-xtajit/fex-xtajit-2608.ebuild`: the DLLs of FEX for Wine |
| asahi-FEX-2610.ebuild | chadmed/asahi-overlay, `app-emulation/FEX/FEX-2610.ebuild`, commit 8d73ba935a2cefa5737629088611cc81e5e1a0a1, taken on 2026-11-03: FEXInterpreter |
| guru-feedbackd-0.8.9.ebuild | gentoo-mirror/guru, `dev-libs/feedbackd/feedbackd-0.8.9.ebuild`, commit 62f15f2bdd1271f1db88e693f8d57670f4e4c3ad, taken on 2026-11-03: no update of the GSettings schemas |
| gentoo-accountsservice-26.27.3.ebuild | gentoo/gentoo, `sys-apps/accountsservice/accountsservice-26.27.3.ebuild`, commit 46ed49d809b3d2ffb1ab8c31f7f188d5ecdcb35f, taken on 2026-11-15: no flag for tcb |
| rpi-imager-devicewrapper.cpp | the same commit, `src/devicewrapper.cpp`: reads the GPT to find the FAT partition; writes no GPT |
| uconsole-cloud-battery.sh | mikevitelli/uconsole-cloud, tree `f0221179` (main, 2026-11-12), device/scripts/power/battery.sh: the percent by the voltage, a curve of a Nitecore NL1834 |
| uconsole-cloud-lib.sh | mikevitelli/uconsole-cloud, tree `f0221179` (main, 2026-11-12), device/lib/lib.sh: read_battery(), the files of axp20x-battery it reads |
| uconsole-cloud-fix-voltage-cutoff.sh | mikevitelli/uconsole-cloud, tree `f0221179` (main, 2026-11-12), device/scripts/power/fix-voltage-cutoff.sh: a rule of udev for V_OFF 2.9 V and a charge of 900 mA |
| firmware-issue2037.json | raspberrypi/firmware issue 2037, taken on 2026-11-13: no HDMI sound in GNOME after a boot with no display |
| firmware-issue2037-comments.json | its comments: the kernel reports `HDMI Jack` (6by9); a patch of vc4 that opens the PCM with no display |
| alsa-ucm-conf-issue442.json | alsa-project/alsa-ucm-conf issue 442, taken on 2026-11-13: HDMI of a Qualcomm SoC only when plugged at the start of PipeWire |
| alsa-ucm-conf-issue442-comments.json | its comments: PipeWire probes the devices once, at start (perexg) |
| firmware-issue2037-vc4-audio-without-sink.patch | the patch attached to raspberrypi/firmware issue 2037 (https://github.com/user-attachments/files/29489194/0001-drm-vc4-hdmi-Allow-audio-PCM-open-prepare-without-a-.patch), given by the user on 2026-11-13; the name changed: vc4 opens and prepares its PCM with no display |
| gentoo-pipewire-1.6.8.ebuild | gentoo/gentoo, `media-video/pipewire/pipewire-1.6.8.ebuild`, commit 0ebe3acafd63435da9ce36889d3e7f4cc50b9df3, taken on 2026-11-13: `arm64` |
| gentoo-pipewire-1.6.9.ebuild | the same commit: `arm64`, the version the builder takes |
| gentoo-pipewire-1.6.9-r1.ebuild | the same commit: `~arm64`; adds `selinux? ( sec-policy/selinux-pipewire )` |
| gentoo-pipewire-1.6.11.ebuild | the same commit: `~arm64` |
| gentoo-pipewire-1.6.9999.ebuild | the same commit: live, branch `1.6`, no KEYWORDS |
| gentoo-pipewire-9999.ebuild | the same commit: live, master, no KEYWORDS |
