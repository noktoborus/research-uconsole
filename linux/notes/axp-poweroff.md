# The uConsole does not power off in full on the Gentoo image

## The question

After `poweroff` on the Gentoo image (the builder, kernel
`uconsole-7.3`) the green LED of the power button stays on: the CM5 is
off, the mainboard is not. On the Raspberry Pi OS image of Rex the LED
goes off (seen by the user, 2026-10-31).

## What is known

- The mainboard is powered by the PMIC AXP228 (X-Powers, the driver
  `axp20x`); the CM5 has a PMIC of its own. The LED goes off only when
  the AXP228 turns its outputs off: its power-off bit, bit 7 of the
  register `0x32` (`axp20x_power_off`, `drivers/mfd/axp20x.c` of the
  branch `uconsole-7.3` of `kernel/linux.git`).
- How the kernel powers off (`kernel/reboot.c` of `uconsole-7.3`, the
  same in `rex/rpi-6.12.y`):
  - `axp20x_device_probe` registers `axp20x_power_off` with
    `SYS_OFF_PRIO_DEFAULT` (`axp20x.c`, line 1462;
    `devm_register_sys_off_handler(..., SYS_OFF_PRIO_DEFAULT, ...)` in
    6.12, line 1450);
  - PSCI, the firmware of the CM5, sets the legacy
    `pm_power_off = psci_sys_poweroff` (`drivers/firmware/psci/psci.c`,
    line 691); `do_kernel_power_off` registers it at power-off time,
    with `SYS_OFF_PRIO_DEFAULT` too (`reboot.c`, lines 678-681);
  - one handler only may take `SYS_OFF_PRIO_DEFAULT`
    (`atomic_notifier_chain_register_unique_prio`, `reboot.c`, line
    470): a second one gets `-EBUSY`. When the AXP driver is loaded, the
    PSCI handler is not registered, and the AXP228 powers off the
    board. With no AXP handler, PSCI powers off the CM5 only.
  - The handler of PSCI with `SYS_OFF_PRIO_FIRMWARE + 2` (`psci.c`, line
    365) is for hibernation only.
  - `axp20x.c` does not check the code of
    `devm_register_power_off_handler`: a refused registration leaves no
    line in the log.
- The image of Rex (`uname -r`: `6.12.93-v8+`), from its `dmesg`:
  `axp20x-i2c 3-0034: AXP20x variant AXP223 found`, `AXP20X driver
  loaded`, the PMIC at `rp1:i2c@70000/i2c-3`. It has no script in
  `/usr/lib/systemd/system-shutdown/`; `rpi-eeprom-config` sets no
  `POWER_OFF_ON_HALT` (the default of the CM5 is 1,
  `sources/github/rpi-eeprom-firmware-2712-release-notes.md`).
- Rex has no code of his own for the power-off. His patch
  `rex-6.12/0006` (`rex-7.1/0003`) sets only bit 7 of `0x32` and keeps
  the bit of CHGLED; 7.3 has the same change
  (`3756bf05c96 mfd: axp20x: Preserve other control bits when powering
  off`). `axp20x_device_probe` and `do_kernel_power_off` are the same in
  `rex/rpi-6.12.y` and `uconsole-7.3`.
- The overlay of Rex (6.12 and 7.1) and ours put the AXP228 on the same
  bus: the node `&i2c0` (`rp1:i2c@70000`) made an `i2c-gpio`, `reg =
  <3>`. The path `rp1:i2c@70000/i2c-3` of the dmesg of Rex is the name of
  that node, not the hardware I2C of RP1.
- The only difference found: `bcm2712_defconfig` of `rex/rpi-6.12.y`
  has `CONFIG_MFD_AXP20X=y`, `CONFIG_MFD_AXP20X_I2C=y`; `rex/rpi-7.1.y`
  and `uconsole-7.3` have `=m`. `CONFIG_I2C_GPIO=m` in all three.
- Our overlay `clockworkpi-uconsole-cm5` makes the bus of the AXP228 an
  `i2c-gpio` on GPIO0/1 (`sources/kernel/dts/clockworkpi-uconsole-cm5-overlay.dts`,
  the patch `uconsole-7.3/0004` muxes them as GPIO for the strict pinmux
  of 7.3, `notes/kernel-cm5-6.18.md`).
- The drivers are modules in `uconsole-7.3` (`CONFIG_MFD_AXP20X=m`,
  `CONFIG_MFD_AXP20X_I2C=m`, `CONFIG_I2C_GPIO=m`, `bcm2712_defconfig`):
  udev loads them at the boot, on the base and on the full image alike.

## How to debug it on the image

1. Is the AXP228 there, and on which bus:

   ```sh
   uname -r
   dmesg | grep -iE "axp|i2c-gpio|power.?off"
   ls /sys/bus/i2c/devices/
   i2cdetect -l
   ```

   With no `AXP20X driver loaded`, the bus or the PMIC is the fault: see
   the overlay and `i2c-gpio`. Then the battery, the regulators and the
   panel would fail too.
2. Does the AXP228 power off the board at all (at once, with no shutdown
   of the system; `<bus>` from `i2cdetect -l`, the bus with `0034`):

   ```sh
   sync; i2cset -y -f <bus> 0x34 0x32 0x80
   ```

   The LED goes off: the path through the AXP228 works, and its handler
   is not taken at `poweroff`.

   The base image has no `i2c-tools`. The same write by Python of the
   stage3, after `modprobe i2c-dev`:

   ```sh
   python3 -c '
   import fcntl, os
   f = os.open("/dev/i2c-<bus>", os.O_RDWR)
   fcntl.ioctl(f, 0x0706, 0x34)          # I2C_SLAVE_FORCE: the driver holds 0x34
   os.write(f, bytes([0x32])); r = os.read(f, 1)[0]
   os.write(f, bytes([0x32, r | 0x80]))
   '
   ```
3. With the driver loaded and the LED on after `poweroff`, another
   handler holds `SYS_OFF_PRIO_DEFAULT` and the AXP driver got
   `-EBUSY`. The handlers are not listed in sysfs; to see them, a build
   of the kernel that prints the code of
   `devm_register_power_off_handler` in `axp20x_device_probe`, or the
   handlers of `power_off_handler_list` (`reboot.c`).
4. The same on the image of Rex, to compare: the lines of step 1.

## What was seen

- 2026-11-01, the base image: after the write of step 2 (by Python) the
  console went off; the backlight of the panel stayed on, the LED of
  the power button stayed on dimly green. The board is not off in
  full: the devices were not shut down, and a GPIO or a rail still
  driven may feed the LED. The LED is bright while the system runs.
  A short press of the power button then makes the LED bright again
  (the AXP228 powers on by its key), but the system does not start.
  So the write turns the AXP228 off; the CM5 may still run (the
  backlight stays on: `backlight-control-gpios` is GPIO 9 of RP1).
  A press of 10 s on the running system (the AXP228 off by its key)
  gives the same: the LED dim, the backlight on. The dim LED and the
  backlight are fed from outside the outputs of the AXP228, most likely
  by the CM5 that still runs and drives its GPIO. The write by hand is
  no test of `poweroff`; the hook of systemd-shutdown is (at the end of
  the shutdown, the devices off). Not known yet: did the
  write reach the AXP228, and what did `0x32` read. The lines of step 1
  are not taken yet.

- 2026-11-01, the base image (`7.3.0-rc7-uconsole-cm5`), step 1:
  `i2c-gpio 1000120000.pcie:rp1:i2c@70000: using lines 569 (SDA) and
  570 (SCL)`, `axp20x-i2c 3-0034: AXP20x variant AXP223 found`, `AXP20X
  driver loaded`; `3-0034` bound to its driver; the modules `axp20x`,
  `axp20x_i2c`, `i2c_gpio` loaded; no `system-power-controller` in the
  device tree; PSCI v1.1 (no `SYSTEM_OFF2`, so no handler of
  hibernation). The handler of the AXP228 is registered at the boot;
  at `poweroff` the board stays on.

## What differs from 6.12 on the path of the write

- `axp20x_power_off` (`regmap_set_bits` of `0x32`, then `mdelay(500)`),
  `do_kernel_power_off`, the PSCI power-off, and the shutdown of RP1
  (no `.shutdown` in `drivers/mfd/rp1.c`, `pcie-brcmstb.c`,
  `pinctrl-rp1.c`; `.can_sleep = false` of the GPIO of RP1) are the
  same in `rex/rpi-6.12.y` and `uconsole-7.3`.
- `drivers/i2c/busses/i2c-gpio.c` differs: `645c3d7d07f i2c: i2c-gpio:
  Enhance driver for buses with shared SCL` gives each adapter lock
  operations of its own (`i2c_gpio_lock_ops`): the lock of the bus and
  a second `rt_mutex` of the SCL line.
- The write of the power-off runs with the interrupts off: the I2C core
  takes the atomic path (`__i2c_lock_bus_helper`, `drivers/i2c/i2c-core.h`):
  a trylock of the bus, and `-EAGAIN` when it fails. `axp20x_power_off`
  does not check the result: a lost write leaves no line in the log. A
  candidate, not proven: no log of the power-off is taken yet.

## Raspberry Pi OS of the NVMe against the Gentoo image

2026-11-01, one uConsole: Gentoo on the card (`7.3.0-rc7-uconsole-cm5`)
powers off with the LED on; Raspberry Pi OS on its NVMe powers the
board off. Its partitions, mounted read only from the Gentoo system:

- Its kernel: `kernel8.img`, `6.12.93-v8+` of Rex; `config-6.12.93-v8+`
  has `CONFIG_MFD_AXP20X=y`, `CONFIG_MFD_AXP20X_I2C=y`, and
  `modules.builtin` lists `axp20x`, `axp20x-i2c`, `axp20x-regulator`,
  `axp20x-pek`. Ours (`/usr/src/linux-7.3.0-rc7-uconsole-cm5/.config`)
  has them `=m`. Both: `CONFIG_I2C_GPIO=m`, `CONFIG_PREEMPT=y`, no
  `CONFIG_HIBERNATION`, `CONFIG_POWER_RESET_GPIO=y`.
- `clockworkpi-uconsole-cm5.dtbo`: the same nodes, but for our
  `fragment@5` (GPIO0/1 muxed as GPIO, the patch `uconsole-7.3/0004`).
- `config.txt` of `[pi5]` is the same; it adds `bmp580-hwmon`,
  `i2c-rtc,ds3231` on `i2c_csi_dsi0`, `vibra-gpio4`, and other values of
  `clockworkpi-custom-battery`. None of them touches the AXP228.
- No script in `system-shutdown/` of systemd; no persistent journal.
  `logind.conf`: `HandlePowerKey=ignore`, `HandlePowerKeyLongPress=poweroff`.
- `drivers/firmware/raspberrypi.c` has the same `.shutdown` in both
  kernels; it registers no power-off handler.

What is left: the kernel (6.12 against 7.3, `i2c-gpio` above) and the
AXP driver built in against a module.

## The hook of systemd-shutdown

2026-11-01, the base image: `/usr/lib/systemd/system-shutdown/axp-off`
sets bit 7 of `0x32` by `/dev/i2c-3` (Python, `I2C_SLAVE_FORCE`, as in
step 2) when its argument is `poweroff`. Before, `0x32` read `0x4b`.
After `systemctl poweroff` the LED went off in full. So the AXP228
powers the whole board off when the bit is set after the services
stop; on 7.3 the write of `axp20x_power_off` in the kernel, later,
does not happen or does not reach the bus.

## Test: the AXP driver built in, on the uConsole

2026-11-01, on the base image, built by `emerge` on the uConsole itself:

- `CONFIG_MFD_AXP20X=y`, `CONFIG_MFD_AXP20X_I2C=y` added to
  `files/uconsole.config` of the copy of `repo-uconsole` on the device
  (`/var/db/repos/uconsole`); the file before it: `/root/uconsole.config.orig`.
- A patch of the test in `/etc/portage/patches/sys-kernel/uconsole-pi-kernel/axp-debug.patch`:
  `axp20x_power_off` prints the result of `regmap_set_bits` by
  `pr_emerg`, waits 10 s, and says when it still runs after them.
- The hook moved to `/root/axp-off.disabled`; the kernel before the test
  is `/boot/kernel_2712.img.orig` and a binary package made by `quickpkg`.

Result, 2026-11-01: the kernel of the builder with `0007` and the AXP
driver built in (`modules.builtin`, `AXP20X driver loaded`), no hook:
after `poweroff` the screen went dark and the LED stayed on. Built in
does not fix it. The panel goes dark before the handler would print: the
lines of `0007` are not seen.

## The cause: the watchdog takes the priority of the AXP228

2026-11-01, on the uConsole (`System.map`, `dmesg`, `/proc/device-tree`):

- `drivers/watchdog/bcm2835_wdt.c` of `uconsole-7.3` registers
  `bcm2835_power_off` with `devm_register_sys_off_handler(...,
  SYS_OFF_PRIO_DEFAULT, ...)` when the node of the PM has
  `system-power-controller`. The node `soc@107c000000/watchdog@7d200000`
  (`brcm,bcm2712-pm`) has it.
- `bcm2835-wdt` probes at 0.12 s, `axp20x-i2c` at 2.49 s. The handler of
  the AXP228 then gets `-EBUSY` (one handler for each priority), and
  `axp20x_device_probe` does not check it: no line in the log. Built in
  or a module, the AXP comes later.
- At `poweroff` the handler of the watchdog runs: a restart into
  partition 63, a halt for the firmware. The CM5 stops; the AXP228 and
  the board stay on.
- In `rex/rpi-6.12.y` the same driver set the legacy `pm_power_off`, and
  only when it was empty; PSCI had set it before ("Poweroff handler
  already present!"). So the AXP228 got `SYS_OFF_PRIO_DEFAULT`.

## How it is fixed

The series `uconsole-7.3`:

- `0007`: `axp20x_device_probe` registers `axp20x_power_off` with
  `SYS_OFF_PRIO_DEFAULT + 1` when the node of the PMIC has
  `system-power-controller`, else with `SYS_OFF_PRIO_DEFAULT` as before.
  The handlers run from the highest priority: the AXP228 first, the halt
  of the watchdog after it.
- `0008`: the overlay `clockworkpi-uconsole-cm5` gives `pmic@34` the
  property `system-power-controller`.
- `uconsole.config` keeps the AXP driver built in (`CONFIG_MFD_AXP20X=y`,
  `CONFIG_MFD_AXP20X_I2C=y`), as in the 6.12 kernel of Rex. The test print
  (the former `0007`) is dropped.

2026-11-01, the kernel of the builder with these on the uConsole, no
hook: after `poweroff` the LED went off. The write of the AXP228 at the
power-off passes the `i2c-gpio` of 7.3.

## Open questions

- None now.
