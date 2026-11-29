# uConsole research

This repository records findings about the ClockworkPi uConsole, with a
focus on the Raspberry Pi CM5.

- [Hardware](hardware/README.md) covers the board, display, sensors, and
  battery. It includes schematic crops, measurements, and device logs.
- [Linux](linux/README.md) covers Gentoo, kernel changes, and device
  behavior. It includes kernel comparisons and results from on-device
  tests.

## Known problems and workarounds

| Problem | Workaround | Status or limit |
|---|---|---|
| Power. The AXP228 stops too early during discharge, which makes its gauge very hard to calibrate. | Set the battery's open-circuit voltage (OCV) curve by hand in the device tree. The daemon can also learn the curve and write it as an overlay. [axp22x-soft-battery](https://github.com/noktoborus/axp22x-soft-battery) | The daemon only supports the CM5 with the HackerGadgets 21700 battery board. |
| Power. The AXP228 stops responding while the CM5 keeps running. | The soft-battery daemon starts a shutdown when it detects that the AXP228 has stopped responding. [Shutdown code](https://github.com/noktoborus/axp22x-soft-battery/blob/main/daemon/src/daemon.rs) | Uses the same CM5 and 21700 setup. |
| Audio. The speakers hiss when the battery is low. | The device tree patch uses `simple-audio-card` and enables the speaker amplifier only during playback. [Audio patch](https://github.com/noktoborus/uconsole-gentoo/blob/8d6a1ea9bdec9c7ebd98d2f0776813167bbfa31a/sys-kernel/uconsole-pi-kernel/files/patches/uconsole-7.3/0009-overlays-clockworkpi-uconsole-cm5-the-sound-card-wit.patch) | Hiss stops at idle. It can still be heard during playback. |
| Sleep. On stock uConsole hardware, the case button signals the AXP228. Its interrupt goes through RP1 on `pcie2`, which sleeps in deep suspend. The button cannot wake the CM5 directly. | Patched BL31 enables suspend and resume. To wake with the case button on stock hardware, `0018-uconsole-rtc-pek-poll.patch` uses RTC wake cycles to check for a press and goes back to sleep if there was none. [BL31 patch](https://github.com/raspberrypi/arm-trusted-firmware/pull/2) | Suspend and resume work on `7.3.6-uconsole-cm5`. After an RTC wake, `evtest` showed the button press. The early poll still needs a device test. [Research result](linux/notes/suspend-cm5.md#rtc-polling-and-deferred-pcie-resume) |
