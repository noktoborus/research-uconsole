# The firmware cuts long lines of config.txt

## Question

Why does the gauge count 1120 mAh when `config.txt` says
`charge_full_design_uah=11200000`? How to avoid it?

## What happens

- Line 35 of `config.txt` is 100 characters long:
  `dtoverlay=clockworkpi-custom-battery,energy_full_design_uwh=40320000,charge_full_design_uah=11200000`
  ([config-line-2026-10-24.txt](../sources/device/config-line-2026-10-24.txt)).
- The firmware reads only the first 99 of them. `vclog -m` shows
  `dtparam: charge_full_design_uah=1120000`: the last `0` is gone. No
  warning is given (same file).
- The device tree then holds `0011 1700` = 1120000 µAh; the energy, `0267
  3c00` = 40320000 µWh, came whole, because it stands before the cut
  (same file).
- The driver writes 1120000 / 1456 = 769 = 0x301 into E0:E1; the log
  shows E0:E1 = `83 01` ([cm5-charge.log.gz](../tools/axp-log/dump/cm5-charge.log.gz)). The
  percent then grows ten times too fast.
- The firmware: bootloader `1accd665`, built 2026-09-25, in the EEPROM
  since 2026-09-29; the running firmware is the one embedded in it
  ([config-line-2026-10-24.txt](../sources/device/config-line-2026-10-24.txt)). On a CM5 the parser of
  `config.txt` is in the EEPROM, not in `/boot/firmware`.

## The limit

- The documentation of `config.txt`, section "File format": "There is a
  98-character line length limit for entries. Raspberry Pi OS ignores
  any characters past this limit." The section `dtparam` repeats it
  (https://www.raspberrypi.com/documentation/computers/config_txt.html,
  read 2026-10-24).
- Older sources give 80 characters: balena
  (https://docs.balena.io/reference/OS/advanced), meta-raspberrypi
  issue 917 (https://github.com/agherzan/meta-raspberrypi/issues/917).
  The section `ramfsfile` of the same documentation still says 80.
- The device kept 99 characters, one more than the documentation says.
  Take 98 as the limit.
- A separate limit on the Pi 5 and CM5: 16 KB per file of `config.txt`
  and per `include`; a bigger file stops the boot
  (https://github.com/raspberrypi/firmware/issues/1848).
- No bug report on the silent cut of a value is found. The limit is
  documented; the firmware gives no warning.

## How to avoid it

1. Keep each line at 98 characters or less.
2. Give the parameters of an overlay on lines of their own: a
   `dtparam` after a `dtoverlay` acts on that overlay.

   ```ini
   dtoverlay=clockworkpi-custom-battery,charge_full_design_uah=11200000
   dtparam=energy_full_design_uwh=40320000
   ```

3. Check what the firmware read, after the boot:

   ```sh
   sudo vclog -m | grep dtparam
   xxd /proc/device-tree/battery@0/charge-full-design-microamp-hours   # 00aa e600 = 11200000
   ```

   With 11200000 µAh, E0:E1 becomes `9e 0c` (7692 × 1.456 mAh).

4. Find long lines before the boot:

   ```sh
   awk 'length > 98 && !/^#/ { print FILENAME ":" FNR ": " length }' /boot/firmware/config.txt
   ```

## Open questions

- Is the limit 98 or 99 characters? Does a CR of a file saved on Windows
  count?
