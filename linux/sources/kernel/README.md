# Kernel

From https://github.com/ak-rex/ClockworkPi-linux, the kernel of the "Rex"
images, unless a line says other. The path in the repository is dropped.
Taken on 2026-10-19.

Commits: 7.1 = branch rpi-7.1.y, 84258d9b0b918966b495f84389959abfdcec77e4;
6.12 = branch rpi-6.12.y, 874351b52621220e99c9a2d3849219fcce39c37f.

## dts/

| file | branch | what |
|---|---|---|
| clockworkpi-uconsole-cm5-overlay.dts | 7.1 | the overlay of the uConsole for the CM5 |
| clockworkpi-uconsole-overlay.dts | 6.12 | the same for the CM4; equal to `clockworkpi-uconsole-cm4-overlay.dts` |
| clockworkpi-uconsole-cm3-overlay.dts | 6.12 | the same for the CM3 |
| clockworkpi-devterm-cm5-overlay.dts | 6.12 | DevTerm with a CM5 |
| spi1-1cs-overlay.dts | 7.1 | stock overlay of SPI1 |
| i2c-sensor-common.dtsi | 6.12 | stock overlay `i2c-sensor`, the part with the sensors (`bmp58x`) |
| overlay_map.dts | 7.1 | which overlay is renamed on which platform |
| overlays-README | 6.12 | `arch/arm/boot/dts/overlays/README`, the help of all overlays |
| bcm2712-rpi.dtsi | 7.1 | common tree of the Pi 5 and the CM5: aliases (`drm-dsi1`, `drm-dsi2`, `spi1`) |
| bcm2712-rpi-cm5.dtsi | 7.1 | tree of the CM5: `&spi10` of the EEPROM |
| bcm2712-rpi-cm5-cm4io.dts | 7.1 | the CM5 on a CM4 IO board |
| rp1.dtsi | 7.1 | RP1: SPI, I2C, pin groups |
| bcm2712.dtsi | rpi 7.3.1 | the cores: `enable-method = "psci"`, the node `psci`, no `idle-states` |

## code/

| file | branch | what |
|---|---|---|
| pinctrl-rp1.c | 7.1 | pin driver of RP1, `legacy_fsel_map` |
| drm_connector.c | 6.12 | connector names from `drm-<type><N>` aliases |
| iio_hwmon.c | 6.12 | which IIO channel types reach hwmon |
| bmp280-core.c | 6.12 | IIO channels of the BMP580 |
| Makefile.dtbs | 6.12 | `-Wno-unit_address_vs_reg` for the overlays |
| raspberrypi-cpufreq.c | rpi 7.3 | the table of CPU rates from the firmware, every 100 MHz |
| cpufreq-dt.c | rpi 7.3 | the cpufreq driver on that table; one policy for all CPUs |
| bcm2712_defconfig | rpi 7.3 | the defconfig of the CM5: governors, cpufreq drivers |
| vc4_hdmi.c | rpi 7.3 (f2b04c0857b73f4014513f0a89cb392fca0b2305, 2026-11-13) | HDMI and its sound: the control `HDMI Jack`; no PCM while the display is not HDMI (`-ENOTSUPP`) |
| hdmi-codec.c | rpi 7.3 (f2b04c0857b73f4014513f0a89cb392fca0b2305, 2026-11-13) | `sound/soc/codecs/hdmi-codec.c`: the control `ELD` (iface PCM); no `snd_ctl_notify()`, so no event when the ELD changes |
| smp.c | rpi 7.3.1 | `arch/arm64/kernel/smp.c`: `__cpu_up()` waits 5 s for a core started by `CPU_ON` |
| psci.c | rpi 7.3.1 | `drivers/firmware/psci/psci.c`: `psci_to_linux_errno()`, an unknown code of PSCI is `-EINVAL` |
| pcm_drm_eld.c | rpi 7.3 (f2b04c0857b73f4014513f0a89cb392fca0b2305, 2026-11-13) | `sound/core/pcm_drm_eld.c`: the limits of the ELD on hw_params; an empty ELD leaves 1 or 2 channels at 32, 44.1, 48 kHz |
| vc4_hdmi_regs.h | rpi 7.3 (f2b04c0857b73f4014513f0a89cb392fca0b2305, 2026-11-13) | `drivers/gpu/drm/vc4/vc4_hdmi_regs.h`: `vc4_hdmi_write()` warns when the block is runtime suspended |
| pcm_lib.c | rpi 7.3 (f2b04c0857b73f4014513f0a89cb392fca0b2305, 2026-11-13) | `sound/core/pcm_lib.c`: `wait_for_avail()` gives `-EIO` ("DMA or IRQ trouble?") when no period comes |
| drm_sysfs.c | rpi 7.3 (f2b04c0857b73f4014513f0a89cb392fca0b2305, 2026-11-13) | `drivers/gpu/drm/drm_sysfs.c`: the uevent of a hotplug (`HOTPLUG=1`, `CONNECTOR=` id, `PROPERTY=`), the files of a connector: `status`, `connector_id` |

rpi 7.3 = https://github.com/raspberrypi/linux, branch rpi-7.3.y, commit
6634f17dc1348df5d3c98023c24ad9891318a600, from the Linux source clone, taken
on 2026-10-24.

## compare/

Output of the GitHub API
`https://api.github.com/repos/raspberrypi/linux/compare/<branch>...ak-rex:ClockworkPi-linux:<branch>`:
the commits and files of Rex that are not in Raspberry Pi.

| file | branch |
|---|---|
| rex-vs-rpi-6.12.y.json | rpi-6.12.y |
| rex-vs-rpi-7.1.y.json | rpi-7.1.y; the API returns at most 300 files |

Made with git from the Linux source clone ([kernel-rex.md](../../notes/kernel-rex.md)):

| file | what |
|---|---|
| rex-6.12-own.tsv | `git log --no-merges rpi/rpi-6.12.y..rex/rpi-6.12.y`: hash, author, date, subject |
| rex-7.1-not-in-rpi.tsv | the same for rpi-7.1.y: 714 commits |
| rpi-6.12-to-6.18/ | subjects of the commits of rpi-6.18.y per area of the CM5; its own index |
| rpi-6.18-to-7.3/ | the same from rpi-6.18.y to rpi-7.3.y; its own index |
| rex-7.1-own.tsv | the lines of `rex-7.1-not-in-rpi.tsv` whose subject is not a subject of `rpi/rpi-7.1.y` since the merge base: the 6 commits of Rex |
