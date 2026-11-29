# The steps of the backlight and the codes of the OCP8178

## The question

The backlight of the panel has 9 steps (`max_brightness` = 9). Can it
have more, and what does `ocp8178_bl_table` do?

## What is known

- The chip OCP8178 takes the brightness on one wire (EasyScale): the
  address byte `0x72`, then a data byte. The driver keeps 5 bits of
  the data: `data = byte & 0x1f` in `write_byte`. So the chip has 32
  codes, 0 to 31 (`drivers/video/backlight/ocp8178_bl.c`, patch
  `0001-Added-ClockworkPi-Drivers.patch` of the series `uconsole-7.3`).
- The driver gives sysfs the steps 0 to 9
  (`#define MAX_BRIGHTNESS_VALUE 9`, `props.max_brightness`).
- `ocp8178_bl_table` turns a step into a code of the chip
  (`ocp8178_bl.c`):

  | step | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
  |---|---|---|---|---|---|---|---|---|---|---|
  | code | 0 | 1 | 4 | 8 | 12 | 16 | 20 | 24 | 28 | 31 |

- The table only makes 10 large steps out of 32 codes. A step adds 4
  to the code; the codes 2 and 3 are not used. The steps are equal: the
  table is not a gamma curve.
- With 32 steps, step and code are the same, and the table is not
  needed.
- The same table is in the driver of yota9
  (`sources/yota9-uconsole-cm5/dkms/ocp8178_bl.c`, line 125).
- More than 32 steps needs PWM on the pin CTRL instead of EasyScale.
  The pin is GPIO9 of the RP1 (`backlight-control-gpios = <&rp1_gpio 9 0>`,
  `sources/kernel/dts/clockworkpi-uconsole-cm5-overlay.dts`). GPIO9 has
  no PWM block, only PIO (`docs/raspberrypi/text/rp1-peripherals.txt` of the hardware,
  line 766).
- The step of the device tree is a step, not a code:
  `default-brightness = <5>` (`clockworkpi-uconsole-cm5-overlay.dts`).
  With 32 steps it must change, or the panel starts dim.
- `/usr/bin/backlight` steps by 1 and says "levels 0 to 9"
  (`repo-uconsole/gui-wm/uconsole-pi-desktop/files/backlight` of the builder).

## Open questions

- How the eye sees the codes 0 to 31: equal steps, or not. There is no
  datasheet of the OCP8178 in `docs` of the hardware. To check on
  the device: write the codes 1 to 31 one by one.
- If the steps are not equal to the eye, a new table as a curve is
  needed, not the codes as they are.
