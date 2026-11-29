# Suspend to RAM on the CM5

## Question

Are there new patches or changes for sleep, suspend to RAM, on the
Raspberry Pi CM5, and can the uConsole use them? Last checked on 2026-11-28.

## Raspberry Pi 5

- Raspberry Pi merged [PR 7514](https://github.com/raspberrypi/linux/pull/7514)
  into `rpi-6.18.y` on 2026-11-23. The merge is `d4addd1` and has 38
  commits. The JSON files in `sources/github/` are from the October check,
  when the PR was still open.
- The [merged changes](https://github.com/raspberrypi/linux/pull/7514/files)
  add suspend and resume to BCM2712 and RP1 drivers and enable
  `CONFIG_SUSPEND` in the BCM2712 defconfig. The platform code checks
  for `suspend-to-ram = <1>` in `/chosen/bootloader` and disables
  suspend if the property is absent or has a different value.
- The initial PR reported an NVMe resume failure. The final series
  sets `NVME_QUIRK_SIMPLE_SUSPEND` on BCM2712 unless the drive has
  `NVME_QUIRK_FORCE_NO_SIMPLE_SUSPEND`. The PCIe controller takes
  the link down, so the NVMe driver must shut down the drive before
  sleep.
- The [EEPROM release notes](https://github.com/raspberrypi/rpi-eeprom/blob/master/firmware-2712/release-notes.md)
  say that `pieeprom-2026-11-16` became the default release on
  2026-11-23. The release mentions the bootloader's s2ram resume
  state. The notes do not say which boards get the device tree
  property.
- The [Trusted Firmware-A change](https://github.com/raspberrypi/arm-trusted-firmware/pull/1)
  to reset the GIC after S3 was merged into `bcm2712` on 2026-09-29.

## For the uConsole

- The merge is in Raspberry Pi's 6.18 branch. Which changes are in
  the 7.3 kernel of this image still needs a check.
- The uConsole resumed with patched BL31 and its root file system on
  the HackerGadgets NVMe battery board. See the tests below.
- The panel (cwu50), backlight (ocp8178), and AXP228 on the i2c-gpio
  bus need tests after wake. The power key signals an RP1 GPIO through
  the AXP228. The keyboard is on the BCM2712 DWC2 controller. See
  the USB wake test below.
- Read `/sys/power/state` and `/sys/power/mem_sleep` to see which
  modes the running kernel offers. An entry for `deep` means the
  kernel offers suspend to RAM. Successful resume still needs a test.

## Tests on the uConsole with NVMe

The user ran these tests on 2026-11-28 on CM5 Lite, kernel
`7.3.6-uconsole-cm5`, with the root file system on `/dev/nvme0n1p2`.

- With the 2026-10-30 EEPROM, `rtcwake -m mem -s 20` did not bring
  the device back. The power key did not bring it back either. The
  journal from the previous boot did not retain the suspend. The
  user read `suspend-to-ram = <1>` from the bootloader node.
- `pm_test=devices` returned with the NVMe queues restored. The AXP
  power key and AC drivers produced an unbalanced IRQ 174 wake warning.
- `pm_test=core` also restored the PCIe links and NVMe queues. CPU1-3
  failed to come back. `pm_test=processors` reproduced the CPU failure
  with both the 2026-10-30 and 2026-11-16 EEPROM builds.
- With the patched BL31 and the November EEPROM, CPU1 returned after
  a manual hotplug test. `pm_test=processors` returned 0 with all four
  CPUs still online. See [cpu-hotplug-cm5.md](cpu-hotplug-cm5.md).
- With `pm_test=[none]` and `mem_sleep=[deep]`,
  `rtcwake -d /dev/rtc0 -m mem -s 60` returned 0 after 64 seconds.
  The uConsole resumed with all CPUs online and the root still on
  NVMe. A short press of the case power key during sleep did not
  wake it. The RTC woke it at the end of the test.

## Why the case power key does not wake the CM5

- In the user log, the AXP228 parent interrupt was Linux IRQ 172 on
  RP1 GPIO 2. The child IRQs for `PEK_SHORT` and `PEK_LONG` were
  190 and 191. Linux IRQ numbers can change between boots.
- A kretprobe on `irq_set_irq_wake()` showed three calls on the
  parent with `on=1 ret=-6` (`-ENXIO`). Calls with `on=0`
  returned 0 and the kernel warned about an unbalanced wake
  disable. The child's `wake setup: 0` and sysfs `enabled` do
  not show whether the parent was armed.
- In base commit `85ff281d`, `drivers/pinctrl/pinctrl-rp1.c` has no
  `.irq_set_wake` callback. `kernel/irq/manage.c` returns `-ENXIO`
  in that case. `drivers/base/regmap/regmap-irq.c` propagates wake
  changes to the parent but discards its return code.
- [Raspberry Pi commit `1a618f0`](https://github.com/raspberrypi/linux/commit/1a618f0)
  says RP1 Ethernet cannot be armed for system wake. The Pi 5
  power button uses a BCM2712 GPIO.
- The CM5 native button input is `TP42` (`PWR_BUT`), with ground
  at `TP46`. See [power-key-cm5.md](../../hardware/notes/power-key-cm5.md) of the hardware for the
  board routes and the proposed test. The uConsole under test has
  no button on that input.

## USB keyboard wake test

The user ran these tests on 2026-11-28 with the patched BL31.

- The built-in keyboard (`434b:5543`) is USB device `1-1.1`. Its
  path is `1000480000.usb/usb1/1-1/1-1.1`. The platform driver
  is `dwc2`. The keyboard is behind the internal USB hub `1-1`
  on BCM2712. The path does not go through RP1.
- The keyboard's `power/wakeup` was enabled. The root hub `usb1`
  and hub `1-1` were disabled. The DWC2 platform device had no
  `power/wakeup` file. The kernel log showed USB resets on resume,
  including for `1-1` and `1-1.1`.
- The test overlay `dwc2-wake-test` added `snps,need-phy-for-wake`
  to the DWC2 device tree node. After reboot, the controller had
  `power/wakeup`. The test set it to `enabled` on the controller,
  both hubs, and the keyboard before entering sleep.
- With `pm_test=[none]` and `mem_sleep=[deep]`, pressing Space
  did not wake the uConsole. `rtcwake -d /dev/rtc0 -m mem -s 60`
  returned 0 after 64 seconds.
- A kretprobe on `irq_set_irq_wake()` on that run recorded no calls
  for Linux IRQ 33, the DWC2 interrupt in that boot (GICv2 line 105).
  The test enabled tracing and set the filter before entering sleep.
- In base commit `85ff281d`, `drivers/usb/dwc2/platform.c` uses that
  device tree property to mark the controller as wake-capable.
  `drivers/usb/dwc2/hcd.c` uses the controller wake setting and the
  USB descendants to decide whether it can power off the PHY.
  The test confirms the sysfs settings. It does not show whether
  the PHY stayed powered in S3 or whether the firmware can wake
  the CM5 from that USB controller.

### How the USB test was run

The device ran `7.3.6-uconsole-cm5` with the 2026-11-16 EEPROM,
`armstub=bl31-cm5.bin` and root on `/dev/nvme0n1p2`. The user ran
the commands as root on the device.

1. Find USB VID `434b` and PID `5543` in
   `/sys/bus/usb/devices/*/{idVendor,idProduct}`. Resolve the matching
   symlink with `readlink -f`. Inspect the host driver and the wake
   settings from the controller to the keyboard.
2. With `[none]` in `pm_test` and `[deep]` in `mem_sleep`, run
   `rtcwake -d /dev/rtc0 -m mem -s 60`. Press Space 10 to 15 seconds
   after sleep starts. If the device returns at the RTC deadline, the
   key did not wake it in that run. The initial run returned at the
   deadline. Enabling both hubs still gave a resume log with resets
   of `1-1` and `1-1.1`.
3. Check `snps,need-phy-for-wake` in the controller's `of_node`.
   It was absent. Add the property in a test overlay and reboot.
   Put `dtoverlay=dwc2-wake-test` under `[pi5]` in
   `/boot/config.txt`. The overlay was built with these commands:

```sh
usb=/sys/devices/platform/axi/1000480000.usb
node=$(readlink -f "$usb/of_node")
node=${node#/sys/firmware/devicetree/base}
cat >/tmp/dwc2-wake-test.dts <<EOF
/dts-v1/;
/plugin/;
/ {
    fragment@0 {
        target-path = "$node";
        __overlay__ {
            snps,need-phy-for-wake;
        };
    };
};
EOF
dtc -@ -I dts -O dtb -o /boot/overlays/dwc2-wake-test.dtbo /tmp/dwc2-wake-test.dts
```

4. After reboot, set `power/wakeup` to `enabled` on all four
   nodes and read each value back. Set the IRQ filter from
   `/proc/interrupts` on each boot. Register a kretprobe with
   positional arguments and a signed return value. Repeat the RTC
   test and record the elapsed wall time. Read the trace before
   removing the probe.

```sh
usb=/sys/devices/platform/axi/1000480000.usb
for d in "$usb" "$usb/usb1" "$usb/usb1/1-1" "$usb/usb1/1-1/1-1.1"; do
    echo enabled > "$d/power/wakeup"
    printf '%s: ' "${d##*/}"
    cat "$d/power/wakeup"
done
cat /sys/power/pm_test /sys/power/mem_sleep
irq=$(awk '/1000480000[.]usb.*dwc2_hsotg/ {
    sub(/:$/, "", $1)
    print $1
    exit
}' /proc/interrupts)
cd /sys/kernel/tracing
name=dwc2_wake_$$
event="events/kprobes/$name"
printf 'r:%s irq_set_irq_wake irq=$arg1:u32 on=$arg2:u32 ret=$retval:s32\n' "$name" \
    >> kprobe_events
echo "irq == $irq" > "$event/filter"
echo 1 > "$event/enable"
cat tracing_on
sync
start=$(date +%s)
rtcwake -d /dev/rtc0 -m mem -s 60
rc=$?
printf 'rtcwake: status %s, elapsed %s s\n' "$rc" "$(( $(date +%s) - start ))"
grep -F "$name:" trace
echo 0 > "$event/enable"
echo "-:kprobes/$name" >> kprobe_events
```

### USB data from the device

The initial sysfs readings and driver path were:

```text
1000480000.usb: no power/wakeup file
usb1: disabled
1-1: disabled
1-1.1: enabled
../../../../bus/platform/drivers/dwc2
```

The resume log from the run before the test overlay included:

```text
[ 2125.803988] PM: suspend entry (deep)
[ 2130.180209] usb 1-1: reset high-speed USB device number 2 using dwc2
[ 2130.840204] usb 1-1.1: reset full-speed USB device number 7 using dwc2
[ 2131.540293] PM: suspend exit
```

The final run after reboot with the overlay gave:

```text
1000480000.usb: enabled
usb1: enabled
1-1: enabled
1-1.1: enabled
[none] core processors platform devices freezer
[deep]
IRQ filter: irq == 33
tracing_on: 1
rtcwake: wakeup from "mem" using /dev/rtc0 at Sat Nov 28 17:09:20 2026
rtcwake: status 0, elapsed 64 s
Trace matches for dwc2_wake_1695: none
```

The status, elapsed time, and lack of matches are from the user's shell
trace. The label text above is in English.

## Suspend to idle (s2idle)

### Why the CM5 image hides it

- The builder's `uconsole-cm5.config` sets `CONFIG_SUSPEND=y`.
  The running kernel shows only `[deep]` in `/sys/power/mem_sleep`
  and `mem` in `/sys/power/state`.
- In the image's base, commit `85ff281d`,
  [`kernel/power/suspend.c`](https://github.com/raspberrypi/linux/blob/85ff281d538021559342e0593dc68c4a8c83d6ac/kernel/power/suspend.c#L201)
  has the late init function `rpi_disable_s2idle()`. It clears the
  entries for `s2idle` and `freeze` on Raspberry Pi firmware.
  It keeps `deep` when platform suspend ops exist and the
  bootloader device tree node has `suspend-to-ram = <1>`.
- The change came in [Raspberry Pi Linux PR 7514](https://github.com/raspberrypi/linux/pull/7514).
  Commit [`b2c83d9`](https://github.com/raspberrypi/linux/commit/b2c83d9)
  explains the hang on Pi 4 when Linux falls back to s2idle
  without a wake source. Commit
  [`1e89833`](https://github.com/raspberrypi/linux/commit/1e89833)
  explains why the Pi firmware path hides s2idle even when deep
  sleep works. The `rtc-rpi` device has no IRQ for Linux in
  s2idle. The bootloader sees the alarm in S3.

### Published tests on older boards

- Stefan Wahren's [2024 series](https://www.mail-archive.com/dri-devel@lists.freedesktop.org/msg506126.html)
  used debug UART traffic to wake Pi 1 B and Pi 3 B+ from
  `freeze`. The series covered DWC2 recovery and VC4/V3D power
  management. The USB keyboard in the power measurement was
  not a wake source.
- In the [s2idle tracking issue](https://github.com/lategoodbye/rpi-zero/issues/9),
  Wahren reported that CM4 with Linux 6.19 could suspend and wake
  without losing HDMI. The report does not cover Pi 5 or CM5.
- No published test was found for s2idle wake from RP1 GPIO or
  USB on Pi 5 or CM5 on 2026-11-28.

### What a CM5 test would need

- In an experimental kernel, keep the two `PM_SUSPEND_TO_IDLE`
  entries on the success path of `rpi_disable_s2idle()`. This
  exposes `s2idle` alongside `deep` on this CM5. The failure
  paths and the default `deep` selection can stay as they are.
- First check whether the CM5 debug UART can wake Linux. The
  published UART tests are on older boards. The RTC test used
  for `deep` is not a fallback for `s2idle` on this image.
- s2idle does not enter the firmware's S3 state. The kernel
  still suspends devices. In this base
  `brcm_pcie_suspend_noirq()` in
  `drivers/pci/controller/pcie-brcmstb.c` calls
  `brcm_pcie_turn_off()` in s2idle as well. Exposing the sleep
  mode alone does not keep the RP1 link up or arm the AXP228
  IRQ as a wake source.
- The same PCIe code can reset the NVMe link during s2idle.
  Check that the kernel takes the BCM2712
  `NVME_QUIRK_SIMPLE_SUSPEND` path before testing with NVMe
  root. The tested `deep` path does not establish NVMe
  recovery in s2idle.

## RTC polling and deferred PCIe resume

The user saw a case button event in `evtest` after a wake by the RTC.
The event shows that Linux can receive a press after the full resume.
The early read of the AXP228 still needs a test.

Patch `0018-uconsole-rtc-pek-poll.patch` of the builder adds a PSCI
`.suspend_again` callback. The CM5 overlay sets these properties on
the RTC node:

```dts
uconsole,pek-poll-pmic = <&axp22x>;
uconsole,pek-poll-seconds = <5>;
uconsole,pek-poll-defer = <&pcie1>;
```

The first two properties are from 0018. A missing period or zero
disables polling. The `rtc_rpi.pek_poll_seconds` kernel parameter can
override the period. A value of `-1` selects the value from the device
tree. The last property comes from patch
`0019-pm-defer-uconsole-pcie1.patch` of the builder.

1. The RTC driver saves the active alarm, if any. It arms the earlier
   of the next poll and that alarm. It masks the parent AXP228 IRQ
   so that regmap-irq cannot clear the press bits before the poll.
2. After wake, 0019 moves the `pcie1` host and its descendants to a
   separate list before `dpm_resume_noirq()`. The other devices pass
   through `resume_noirq` and `resume_early`. This includes `pcie2`,
   which connects RP1 to the CM5 (`bcm2712-rpi-cm5.dtsi`).
3. The callback checks for a pending RTC alarm and reads the short and
   long press bits of AXP228 register `0x4a`. If there is no press and
   the next alarm can be set, it returns true. The loop in
   `kernel/power/suspend.c` runs `suspend_enter()` again. The devices
   that resumed go through the late and noirq suspend phases again.
   The `pcie1` branch stays suspended and userspace stays frozen.
4. A press, a due alarm, or a failed check or rearm ends the loop.
   PM core runs the deferred noirq and early resume before ordinary
   device resume. The RTC driver unmasks the AXP228 IRQ. It restores
   a saved future alarm or reports a saved alarm that is due.

The build check covered the changed ARM64 objects and the CM5 DTBO.
Hardware tests remain under Open questions.

## Open questions

- Can the early RTC poll read AXP228 on CM5 while userspace is frozen?
- Does `pcie1` stay down between polls? Test first from SD. Trace
  `brcm_pcie_start_link()` for both ports, then check reads from NVMe
  after the full resume.
- Does a press end the cycle, and does an unattended `rtcwake` end
  it at the original deadline? What is the power cost of polling?

- Does s2idle on the CM5 save power over a plain idle, and how much
  (`tools/axp-log` of the hardware)?
- Can the debug UART wake the CM5 from s2idle? Can the AXP228 key
  or the USB keyboard wake it if their controllers stay available?
- Do the drivers of the uConsole (cwu50, ocp8178, the AXP228 on
  i2c-gpio, brcmfmac) come back after s2idle?
- Can a separate button on CM5 `PWR_BUT` wake the uConsole from S3?
- Can BCM2712 route a wake event from DWC2 during S3?
- Does the CM5 keep its own PMIC and the RAM up while the AXP228 keeps
  the 5 V on?
- Which changes from PR 7514 are in the kernel of the image?
