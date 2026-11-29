# The AXP228 leaves the I2C bus with a full battery

## Question

Some times the AXP228 stops to answer on I2C. The journal shows
"Undervoltage detected!" at the same time. The service
`axp22x-soft-battery` sees the PMIC silent and turns the system off. The
battery is not low. Why does the PMIC go silent?

## The device

- A CM5, the HackerGadgets board with two 21700 cells (said by the
  user). The panel is DSI-2, so the module is a CM5
  ([display-cm5.md](display-cm5.md)).

## The event of 2026-11-18

From [journal-2026-11-18.txt](../sources/device/journal-2026-11-18.txt), local time (UTC+3: the run
started at 1794978353, 05:05:53 UTC, and lasted 4623 s, to 09:22:56):

| time | what |
|---|---|
| 09:22:51 | waybar: the bar is removed from DSI-2: the panel is gone |
| 09:22:51 | `usb 1-1.1: USB disconnect` |
| 09:22:52 | `hwmon hwmon3: Undervoltage detected!` |
| 09:22:54 | `hwmon hwmon3: Voltage normalised` |
| 09:22:56 | `axp22x-soft-battery`: "the AXP is silent", the run ends, power off |

- The battery was at **4027 mV** at the end of the run (`V_end`). The
  run took 810 mAh in 4623 s, a mean of 0.63 A. So the battery was near
  full: the check of the run wants `V_end` in 2.7..3.8 V and failed.
- The panel and the USB device went first, in the same second; the
  undervoltage was logged after them.
- The undervoltage lasted 2 s or less, and the system ran on: the
  journal was still written at 09:22:56.

## What the parts say

- "Undervoltage detected!" and "Voltage normalised" are the messages of
  the driver `raspberrypi-hwmon` of Linux
  (`drivers/hwmon/raspberrypi-hwmon.c`). It reads the flag of the
  firmware every 2 s. So the drop may have come up to 2 s before the
  line, at 09:22:51 or earlier. The order of the panel and of the drop
  is not known from this log.
- The flag of the firmware is on the 5 V input of the module, the
  `CM_VBAT` of the mainboard. This is how Raspberry Pi describes it; the
  CM5 datasheet here does not name the flag or its level
  ([cm5-datasheet.txt](../docs/raspberrypi/text/cm5-datasheet.txt)). `CM_VBAT` comes from
  `SYS_5V`, made by the boost
  U102 (TPS61178) from IPSOUT; its EN is SYS_3V3, from DCDC1
  ([discharge-cm5.md](discharge-cm5.md), part "How it died").
- The panel takes DISP_3V3 from ALDO2; the USB power switch U502 is
  enabled by `3V3`, from DLDO2..4 (the same part). So the panel and the
  USB device going dark means the LDOs of the AXP228 went off.
- The CM5 ran on, as in the full discharge
  ([discharge-cm5.md](discharge-cm5.md)): the outputs of the LDOs and
  I2C stopped; DCDC1 and the 5 V stayed, or came back at once.
- It is the same picture as the end of the full discharge: the panel
  and I2C gone, the CM5 on. There it came at 3.10 V under 1.94 A; here
  at about 4.0 V.

## Hypotheses

Not proven:

1. A short drop of IPSOUT, from the cells or the HackerGadgets board
   (its contacts, its parts, its cut), puts the AXP228 in a state where
   the LDOs and I2C are off. The 5 V of the CM5 drops with it: the
   undervoltage flag.
2. The AXP228 itself stops (a reset or a fault) and takes the LDOs off;
   the drop of the 5 V follows the change of the load.
3. A load on the 5 V or on the USB (the device 1-1.1) pulls the rail
   down. The USB disconnect is then a cause, not a result.

## Open questions

- Which came first: the drop of the 5 V, or the AXP228 going off.
- What the device 1-1.1 is, and whether it was on the 3V3 switch U502.
- What the CM5 did at that moment: the load, the current.
- Whether the AXP228 answers again without a power cycle. Next time,
  before the power off: `dmesg`, `i2cdetect -y 3`, the regulator
  summary, `vcgencmd get_throttled`. The service turns the system off
  in 5 s; it needs a mode that only logs.
- How often it happens, and whether it happens with other cells or with
  the stock battery board.
- No schematic of the HackerGadgets board
  ([battery-21700.md](battery-21700.md)).
