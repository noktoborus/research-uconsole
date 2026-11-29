# A full discharge of the CM5

## Question

What did the first full discharge of the uConsole with a CM5 measure:
the capacity, the voltage at the end, what the gauge showed, how the
device died?

## The run

- Logs: [cm5-discarge.jsonl.gz](../tools/axp-log/dump/cm5-discarge.jsonl.gz) (the discharge, run
  `4c51398c`), [cm5-charge.log.gz](../tools/axp-log/dump/cm5-charge.log.gz) (the charge after it,
  run `8ee127e8`). Both were saved by PowerShell: UTF-16 with CRLF;
  `axp-log.py` reads them as they are.
- Device: CM5 Lite Rev 1.0, kernel 6.12.93-v8+, `--calibrate` on
  (start record of the discharge log).
- Battery: two 21700 cells in parallel; `config.txt` meant 11.2 Ah,
  40.32 Wh ([config-line-length.md](config-line-length.md)).
- Set up of the PMIC at the start: `V_OFF` 2.9 V (31 = 03), E0:E1 2983
  mAh, warning at 15 %, shut down level 0 %, calibration starts below 3 %
  by OCV (start record).
- Load: CPU 52 % busy on average, 2 GHz, at most 52 °C; backlight 0 to 9,
  mostly 1; the CM5 itself drew 3.4 W (`pmic_mw`). What ran was not
  written down.
- The charger was pulled at 11:02:20 UTC. The recording was stopped by
  hand at 16:45:11; ssh was cut, so the log has no `end` record.

## Results

From `axp-log.py curve` and the samples of the discharge log:

- Charge out: **9067 mAh**; energy out: **33.3 Wh**; time: 5 h 40 min.
- Mean current 1.6 A, mean power 5.9 W, peak 2.23 A.
- The last sample with the battery: 16:41:58, 3.100 V at 1.94 A, OCV
  3243 mV.

The curve, by the charge left (10 % = 907 mAh); voltage, current and
OCV are means near each point:

| left | V, mV | I, mA | OCV, mV | gauge, % |
|---|---|---|---|---|
| 100 % | 4028 | 1436 | 4133 | 100 |
| 90 % | 3966 | 1476 | 4074 | 88 |
| 80 % | 3943 | 1492 | 4052 | 57 |
| 70 % | 3886 | 1515 | 3997 | 27 |
| 60 % | 3783 | 1566 | 3898 | 5 |
| 50 % | 3711 | 1601 | 3828 | 5 |
| 40 % | 3635 | 1595 | 3752 | 5 |
| 30 % | 3532 | 1659 | 3654 | 5 |
| 20 % | 3412 | 1731 | 3539 | 2 |
| 10 % | 3285 | 1805 | 3417 | 1 |
| 0 % | 3147 | 1907 | 3287 | 0 |

When the battery reached a voltage, and the charge out by then:

| event | time, UTC | out, mAh | V, mV |
|---|---|---|---|
| gauge at 15 % | 13:05:41 | 3050 | 3847 |
| gauge at 5 % | 13:17:09 | 3345 | 3813 |
| coulomb meter E2:E3 at 0 | 13:23:20 | 3506 | 3790 |
| 3.5 V | 15:17:59 | 6572 | 3500 |
| 3.3 V | 16:09:46 | 8066 | 3300 |
| gauge at 0 % | 16:19:57 | 8375 | 3243 |
| 3.2 V | 16:26:30 | 8577 | 3198 |
| the PMIC stops | 16:41:59 | 9067 | 3100 |

`axp-log.py overlay` gives for this run:

```ini
dtoverlay=clockworkpi-custom-battery
dtparam=charge_full_design_uah=9067000
dtparam=energy_full_design_uwh=33309000
```

## The gauge

- E0:E1 said 2983 mAh, and the coulomb meter started at 3542 mAh. It
  reached 0 after 3506 mAh, a third of the charge. From then the gauge
  held 5 % for 2.5 h and fell only with the OCV.
- The warning at 15 % came with 6 Ah still in the cells.
- Bit 4 of B8 stayed 0 to the end: the calibration did not start during
  the discharge, though `calibrate` read 48. `calibrate` reads the
  regmap cache of the driver, not the PMIC.
- On the charge after it B8 = f0: the calibration runs. It began after
  the boot, at 1 % by OCV (charge log). It ends at 95 % by OCV with the
  charge done (EA).
- On the charge E0:E1 is 1120 mAh (`83 01`), from the cut line of
  `config.txt` ([config-line-length.md](config-line-length.md)).
- The coulomb meter does not stop at E0:E1 on a charge. On 2026-11-08,
  with E0:E1 9066 mAh from `config.txt` (9067000 µAh), near the end of
  a charge at 529 mA: E2:E3 12984 mAh, 143 % of E0:E1; E5 100 %, E4
  97 %, B9 99 %; B8 = e0, the learning of capacity on, not running
  ([axp228-2026-11-08.txt](../sources/device/axp228-2026-11-08.txt)). E5 stops at 100 %; E2:E3
  does not.

## How it died

- At 16:41:59 the PMIC stopped to answer on I2C: the files of the
  battery and every register read empty. The panel and the keyboard
  went dark; the green LED stayed on (seen by the user).
- The CM5 ran on: samples went on for 3 min 12 s, until the recording
  was stopped, with the CPU busy, EXT5V at 4.92 V, and its own rails
  normal (`pmic_rails`). The network worked.
- By `clockwork_Mainboard_V3.14_V5_Schematic.pdf`:
  - the panel takes DISP_3V3 from ALDO2 and DISP_1V8 from DCDC3;
  - the USB power switch U502 (TPS2553) is enabled by `3V3`, from
    DLDO2..4;
  - the 5 V boost U102 (TPS61178) takes IPSOUT, its EN is SYS_3V3 from
    DCDC1; SYS_5V feeds CM_VBAT;
  - RUN of the module comes from PWROK;
  - LED D102 is on SYS_3V3.
- So it was not the shut down at `V_OFF`: that turns off every output
  but LDO1, DCDC1 too, and the CM5 would have died. DCDC1 and PWROK
  stayed, the LDOs and I2C did not.
- Owners of the 21700 board report that a crash leaves the power on
  ([battery-21700.md](battery-21700.md)).

## Open questions

- Why the PMIC went silent at 3.10 V, above `V_OFF`. A guess: IPSOUT
  under 1.9 A is near 3.0 V, too low for the LDOs at 3.3 V. Not proven.
  Next time: `dmesg`, `i2cdetect -y 3`, the regulator summary over ssh,
  while the network still works.
- Is the green LED D102, or one of the HackerGadgets boards?
- How the HackerGadgets adapter and the 21700 board feed the CM5: no
  schematic.
- What the calibration writes into E0:E1 at its end.
