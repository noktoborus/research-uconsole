# uConsole hardware research

Notes on the hardware of a ClockworkPi uConsole. The device: mainboard
v3.14 rev 5, a Raspberry Pi CM5 Lite (a CM4 before) on the HackerGadgets
adapter, the HackerGadgets RJ45 Ethernet and USB 3.0 board, Debian 13,
kernel 6.12.

## Contents

- [Evidence](#evidence)
- [Problems](#problems)
- [Tools](#tools)
- [Reference material](#reference-material)

## Evidence

### MIPI0 on the ClockworkPi adapter

![Crop of the J4 expansion connector on the uConsole mainboard](notes/img/mainboard-v5-j4-expansion.png)

The J4 crop shows the camera lanes on the ClockworkPi path. The
HackerGadgets adapter routes MIPI0 to the connector marked CSI1.
[Display routing](notes/display-cm5.md#the-second-dsi)

### End of the CM5 discharge

| Sample | Time (UTC) | Battery voltage |
|---|---|---|
| Last sample with battery data | 16:41:58 | 3.100 V at 1.94 A |
| AXP228 stops responding | 16:41:59 | No reading |

The run delivered 9067 mAh and 33.3 Wh. The CM5 kept running for about
three minutes after the battery readings stopped.
[Discharge measurements](notes/discharge-cm5.md)

## Problems

| problem | state | note |
|---|---|---|
| BMP580 and DS3231 do not work on the CM5 | bus identified; result of the fix on the device unreported | [notes/sensors-cm5.md](notes/sensors-cm5.md) |
| The panel is DSI-2 on the CM5, not DSI-1 | device tree alias identified | [notes/display-cm5.md](notes/display-cm5.md) |
| Where the second DSI goes | answered | [notes/display-cm5.md](notes/display-cm5.md#the-second-dsi) |
| `rp1_adc` shows 56 °C | normal | [notes/temperature-cm5.md](notes/temperature-cm5.md) |
| The gauge of the AXP228 shows a wrong charge; calibrate mode fails | full discharge logged; calibration runs on the charge | [notes/battery-gauge.md](notes/battery-gauge.md) |
| The HackerGadgets NVMe board with two 21700 cells | collected: product, cells, faults reported | [notes/battery-21700.md](notes/battery-21700.md) |
| Which cells for each battery board | collected from the forum; no maker names a cell | [notes/battery-cells.md](notes/battery-cells.md) |
| A full discharge of the CM5: 9067 mAh, 33.3 Wh; the PMIC goes silent at 3.10 V, the CM5 runs on | measured; cause of the stop open | [notes/discharge-cm5.md](notes/discharge-cm5.md) |
| The firmware cuts a line of `config.txt` longer than 98 characters; a value of the battery overlay lost a zero | explained, fix: one `dtparam` per line | [notes/config-line-length.md](notes/config-line-length.md) |
| The speakers hiss at a low charge | hypothesis: ALDO1 (AUD_3V3) leaves regulation; checks not done | [notes/speaker-hiss.md](notes/speaker-hiss.md) |
| The lowest `arm_freq_min` of the CM5 | answered: the firmware takes 200 and up; 500-600 in use, boot problems reported below 500; small gain | [notes/arm-freq-min-cm5.md](notes/arm-freq-min-cm5.md) |
| The plug of the RTC battery on the HackerGadgets adapter | answered: Molex 51146 ultra thin, 1.25 mm; polarity not known | [notes/rtc-battery-cm5.md](notes/rtc-battery-cm5.md) |
| A long press of the power key does not turn off the CM5 with the 21700 board; the LED goes dim | hypothesis: the CM5 is fed from the cells past the AXP228; native CM5 button pads identified | [notes/power-key-cm5.md](notes/power-key-cm5.md) |
| The AXP228 leaves I2C with a full battery (4.03 V); an undervoltage of the CM5 in the same seconds; `axp22x-soft-battery` powers off | one event logged; order of the drop and the PMIC open | [notes/pmic-silent-undervoltage.md](notes/pmic-silent-undervoltage.md) |

In short:

- **Sensors.** They are on I2C, on SDA0/SCL0 of the RJ45 board. On the CM4
  this is `i2c1`. On the CM5 `i2c1` is GPIO2/3, and SDA0/SCL0 is
  `i2c_csi_dsi0` (RP1 `i2c6`, GPIO38/39), which is off. The overlays must
  name that bus on the CM5.
- **DSI-2.** The kernel names a DSI connector by the alias `drm-dsi<N>`.
  The panel is on `dsi1`, whose alias is `drm-dsi2`.
- **Second DSI.** MIPI0 of the CM5. On the HackerGadgets adapter it is the
  FPC connector "CSI1".

## Tools

Programs to run on the uConsole.

| tool | what it does |
|---|---|
| [tools/axp-log](tools/axp-log/README.md) | logs the battery, the gauge, the PMIC registers, the CPU load and the time until the power goes; builds the discharge curve and the lines of `config.txt` for the battery from the log |
| [tools/axp-calib](tools/axp-calib/README.md) | calibrates the gauge: records a run with the kernel log and the CM5 side, powers off when the PMIC goes silent; reports the values, what to set in `config.txt` and the device tree, and checks them against the PMIC; writes the OCV table and the capacity into the PMIC |

## Reference material

Each group lists its files and where they come from:

- [Hardware reference](docs/README.md): schematics of ClockworkPi (mainboard,
  CM4 adapter, 4G card, keyboard), images of HackerGadgets, datasheets
  of the CM4, CM5, CM4IO, RP1 and of the cells of the battery boards.
- [sources/](sources/README.md): forum posts and the other sources
  the notes cite.
- [sources/device/](sources/device/README.md): dumps taken on the
  uConsole.
- [notes/img/](notes/img/README.md): crops of the schematics.
