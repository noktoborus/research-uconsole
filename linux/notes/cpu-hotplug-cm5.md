# A core of the CM5 taken off line and back

## Question

Can a core of the CM5 be taken off line (`/sys/devices/system/cpu/cpuN/online`)
to save power while the system is idle, and brought back?

## Answer

With the EEPROM copy of TF-A, a core taken off line did not come back
until a reboot. With the patched BL31, CPU1 came back on the uConsole.
The test did not measure power use.

## The kernel

Read in the sources of rpi 7.3.1 (`sources/kernel`).

- Each core starts and stops by PSCI: `enable-method = "psci"` on each
  `cpu@` node, and a node `psci` with `arm,psci-1.0`, `method = "smc"`
  (`dts/bcm2712.dtsi`). So Linux asks the firmware (TF-A, `bl31` in the
  bootloader of the BCM2712) by `CPU_OFF` and `CPU_ON`.
- `CONFIG_HOTPLUG_CPU=y` (`code/bcm2712_defconfig`).
- No `idle-states` in `dts/bcm2712.dtsi`, and no `CONFIG_ARM_PSCI_CPUIDLE`
  in `code/bcm2712_defconfig`: an idle core waits in WFI only. So the
  gain of a core off line over an idle core is small, if any.
- One cpufreq policy for the four cores (notes/cpufreq-cm5.md): a core
  off line does not let the others run at a lower rate.
- `__cpu_up()` (`code/smp.c`): after a `CPU_ON` that succeeds, Linux waits
  5 s for the core to run its code. If it does not, "failed to come
  online", then "failed in unknown state" with the boot status of the
  core, and `cpus_stuck_in_kernel` grows. While that is not 0, kexec is
  refused.
- `psci_to_linux_errno()` (`code/psci.c`): `INVALID_PARAMS`,
  `INVALID_ADDRESS` and any code it does not know, `ALREADY_ON` and
  `ON_PENDING` among them, give `-EINVAL` (-22).

## On the device

Tried on 2026-11-17, the uConsole with a CM5, as root:
`echo 0` to `online` of cpu1, cpu2, cpu3, then `echo 1` to cpu3 and cpu2.
The kernel log, as given by the user:

```
[19891.052412] psci: CPU1 killed (polled 0 ms)
[19895.308614] psci: CPU2 killed (polled 0 ms)
[19899.732536] psci: CPU3 killed (polled 0 ms)
[19938.648318] CPU3: failed to come online
[19938.648328] CPU3: failed in unknown state : 0x0
[19939.797255] psci: failed to boot CPU3 (-22)
[19939.797264] CPU3: failed to boot: -22
[19952.044953] psci: failed to boot CPU3 (-22)
[19952.044963] CPU3: failed to boot: -22
[19960.664501] CPU2: failed to come online
[19960.664511] CPU2: failed in unknown state : 0x0
```

- "killed (polled 0 ms)": `CPU_OFF` worked; `AFFINITY_INFO` said the core
  is off at once.
- The first `echo 1`: `CPU_ON` gave success, but the core never ran the
  code of Linux: the boot status 0 means the core wrote nothing.
- Each next `echo 1`: `CPU_ON` gives -22. Likely `ALREADY_ON` or
  `ON_PENDING`: the firmware takes the core as started after the first
  call. Not checked which.
- A reboot brings the cores back.

## Trusted Firmware-A fix

- [Raspberry Pi Linux issue 7291](https://github.com/raspberrypi/linux/issues/7291)
  reports the same failure on CM5 Lite with Raspberry Pi OS and kernel
  `6.12.75+rpt-rpi-2712`.
- [Raspberry Pi TF-A PR 2](https://github.com/raspberrypi/arm-trusted-firmware/pull/2)
  discusses the fix from `bcm2712-cpu-hotplug` into `bcm2712`. The patch is
  `cb336115f57de54da26357eb9033cbd084fb11a7`. The PR was open as a draft
  on 2026-11-28.
- The PR explains that `CPU_OFF` powers down a secondary core that
  `CPU_ON` cannot power back up. The fix makes the core wait with the MMU
  off where `CPU_ON` can release it. Before S3, TF-A powers down the
  waiting cores. The author tested CPU hotplug and RTC wake on Pi 5.
- `sys-boot/rpi-trusted-firmware-a` of the builder applies the patch to
  its parent commit, `96922f8b04da6d00f84cc6e92cab1aecdfa5d781`. The patch
  changes the `rpi5` platform. The `rpi4` build for CM4 uses the same base.
- On CM5, add `armstub=bl31-cm5.bin` under `[pi5]` in `/boot/config.txt`.
  The loader reads this file from the boot partition. The EEPROM stays
  at its installed version. Remove the line and reboot to use its BL31
  again. The debug UART prints the running BL31 build string.

## Test with the patched BL31

On 2026-11-28, the uConsole with CM5 and EEPROM from 2026-11-16 started
with CPUs `0-3` online. Taking CPU1 off line and bringing it back with
the sysfs `online` file ended with CPUs `0-3` online. The user supplied
the command and both readings. This verifies CPU1 hotplug on that boot. `pm_test=processors` also
returned 0 with CPUs `0-3` online. A deep sleep with RTC wake returned
with all four CPUs online. See [suspend-cm5.md](suspend-cm5.md).

## Open questions

- Does `CPU_OFF` of `bl31` cut the power of the core, or only keep it in
  a loop of WFI? Not measured.
- A core stuck after a failed `CPU_ON`: does it spin in the firmware and
  use more power than an idle core? Not measured.
