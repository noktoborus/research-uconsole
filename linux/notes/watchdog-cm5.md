# The watchdog of the CM5

## Question

What timeout has the watchdog of the CM5, what does it do when it fires,
and can the bootloader in the EEPROM start it or make it power off?
Read on 2026-11-16 in the kernel 7.3.1 (rpi-7.3.y, the Linux source clone)
and in the release notes of the bootloader of the 2712
(`rpi-eeprom-2712-release-notes.md` of the hardware).

## The device and the driver

- The watchdog is the block PM of the BCM2712:
  `pm: watchdog@7d200000`, compatible `"brcm,bcm2712-pm",
  "brcm,bcm2835-pm-wdt"` (`arch/arm64/boot/dts/broadcom/bcm2712.dtsi:246`).
- The driver is `bcm2835_wdt`, built in by `bcm2712_defconfig`
  (`CONFIG_BCM2835_WDT=y`); the device is `/dev/watchdog0`.

## The timeout

`drivers/watchdog/bcm2835_wdt.c`:

- A counter of 20 bits, `PM_WDOG_TIME_SET = 0x000fffff`, 65536 ticks a
  second (`SECS_TO_WDOG_TICKS(x) = x << 16`).
- `max_hw_heartbeat_ms` 15999 ms; `.timeout` 15 s by default;
  `.min_timeout` 1 s. The module parameter `heartbeat=`, or the device
  tree, sets it; `nowayout` too.
- A longer time (systemd `RuntimeWatchdogSec=30s`) works: the core of the
  watchdog pings the hardware within 16 s and keeps the longer time
  itself. A hang of the kernel itself fires at about 16 s.
- A watchdog running from the bootloader is taken over
  (`bcm2835_wdt_is_running()`, `WDOG_HW_RUNNING`); it is stopped on a
  reboot (`watchdog_stop_on_reboot`).
- systemd starts it only with `RuntimeWatchdogSec=` (off by default).
  Not read on the device.

## What it does

- A full reset of the chip: `PM_RSTC_WRCFG_FULL_RESET` (`:71`). The
  bootloader starts again and reads the partition from `PM_RSTS`.
- There is no power off by the timer. A halt is the partition 63 of
  `PM_RSTS`: the power off of the kernel, `bcm2835_power_off()` (`:169`),
  resets with it ("We can't really power off, but … most of the chip will
  be powered off"); the bootloader then boots no further.
- With `POWER_OFF_ON_HALT=1` (the default on the CM5, release notes "Set
  POWER_OFF_ON_HALT defaults"), the bootloader turns the PMIC of the CM5
  off on a halt. The AXP228 of the uConsole keeps the board on
  ([power-key-cm5.md](../../hardware/notes/power-key-cm5.md) of the hardware).

## The bootloader

From the release notes of the 2712:

- 2025-06-20, "Add support for a bootloader watchdog":
  `BOOT_WATCHDOG_TIMEOUT=N` (seconds) resets if the OS is not started in
  that time; `BOOT_WATCHDOG_PARTITION=P` gives the bootloader that
  partition after such a reset. It is cleared just before the OS starts,
  "and (optionally) enabling the kernel watchdog".
- 2025-07-17: the hand over to the OS needs the property
  `early-watchdog` of the device tree. How `config.txt` sets it is not
  said; `overlays/README` has only `dtparam=watchdog=off`.
- 2025-08-27: `PARTITION=` overrides the partition of a reboot when it is
  0 or > 31.

## A power off by the watchdog

- The boot watchdog: `BOOT_WATCHDOG_PARTITION=63` would make a reset of
  the boot watchdog a halt. That 63 is taken there is not said; not
  tried.
- The watchdog of the running OS: no setting of the EEPROM. `PARTITION=63`
  would make every plain reboot a halt. Writing 63 into the partition of
  `PM_RSTS` at the start (a patch of the driver) would make a reset of
  the watchdog a halt, a reboot setting its own partition. Not done.

## Open questions

- Which version of the bootloader is on the uConsole
  (`rpi-eeprom-update`)?
- How to set `early-watchdog` from `config.txt`.
- Does `BOOT_WATCHDOG_PARTITION=63` halt?
