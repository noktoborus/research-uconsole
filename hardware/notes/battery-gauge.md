# The battery gauge of the AXP228

## Question

How to calibrate the gauge of the PMIC so that the charge it shows is
right? The calibrate mode alone fails: the device turns off before the
cut off of the PMIC, because the protection of the cells cuts first.

## The PMIC

- The PMIC is an AXP228, not an AXP209. The overlay names it
  `x-powers,axp228` (`clockworkpi-uconsole-cm5-overlay.dts`);
  the driver is `axp20x-i2c` at 0x34 on bus 0
  ([axp228-2026-10-24.txt](../sources/device/axp228-2026-10-24.txt)).
- The device on 2026-10-24: a CM4 Rev 1.1, kernel 7.1.4-v8+, Debian 13,
  overlay `clockworkpi-uconsole-cm4`, no `clockworkpi-custom-battery`
  ([axp228-2026-10-24.txt](../sources/device/axp228-2026-10-24.txt)).

## The datasheets

In `hardware/x-powers/`. The datasheets of the AXP228, AXP221 and
AXP223 describe B8, B9, E0, E1, E6 only. The AXP288C datasheet
(`axp288c-v1.0.pdf`, section 9.7, table 9-45, registers B8..EB)
describes the whole gauge. That the AXP228 has the same gauge is an
assumption; every value the device shows fits it (below).

- B8: bit 7 the gauge, bit 6 the coulomb meter, bit 5 the calibration of
  the maximum capacity, bit 4 its status, bit 3 the calibration of the
  OCV curve ("suggest set this bit as 0"), bit 2 its status (AXP288C
  table 10-91; bits 7-4 the same in `axp221-v1.2-cn.pdf` 10.2.60).
- BA:BB RDC: bit 7 of BA enables its calculation, bit 6 says it was
  detected right; the value is 13 bits. The unit is not given.
- BC:BD OCV: 12 bits, BC the high 8, BD the low 4.
- C0..DF: the percent of each of 32 points of OCV, from 3.1328 V (C0) to
  4.2944 V (DF); 0 % is 2.9920 V, 100 % is 4.3296 V (table 9-45).
- E0:E1 maximum capacity, E2:E3 coulomb meter, unit 1.456 mAh; bit 7 of
  E0 and of E2 says the value is valid.
- E4 the percent by OCV, E5 the percent by the coulomb meter; bit 7: valid.
- E6: bits 7-4 warning level 1, 5-20 %; bits 3-0 warning level 2, the
  shut down level, 0-15 %.
- EA bit 3, the start of the calibration of the maximum capacity: the
  percent by OCV below E6[3:0] + 3, or + 6 (table 10-106).

**Why the calibrate mode fails.** E6 is a0: E6[3:0] = 0. The calibration
starts only when the percent by OCV falls below 3 % (EA bit 3 = 0). By
the table on the device, 3 % is at 3.59 V of OCV (C6). Under load
the cells sag lower; the protection of the cells cuts the power first,
so the calibration never starts. A higher E6[3:0], or EA bit 3 = 1,
starts it earlier. Not tried.

## What the device shows

From [axp228-2026-10-24.txt](../sources/device/axp228-2026-10-24.txt), on charge at 31 %. The dump
is the regmap of the driver in debugfs. The driver marks as volatile only
00-01, the IRQ registers, the GPIO state, 56-7F and B9
(`axp22x_volatile_ranges`, `axp20x.c`);
every other gauge register there is the value the cache got at boot, not
the one of the PMIC. So BC:BD, E2:E3, E4, E5 below are old; B9 is live.
`tools/axp-log` reads the bus, not the regmap.

| register | value | meaning |
|---|---|---|
| 31 | 07 | `V_OFF` = 2.6 V + 7 × 0.1 V = 3.3 V; `voltage_min` 3300000 agrees (`axp20x_battery.c`, `POWER_SUPPLY_PROP_VOLTAGE_MIN`) |
| B8 | c0 | gauge and coulomb meter on; calibration of the capacity (bit 5) off; `calibrate` reads 0 |
| B9 | 9f | bit 7: the result is valid (`AXP22X_FG_VALID`); 0x1f = 31 %, as `capacity` |
| BA:BB | c0 5a | RDC calculation on, detected right; value 0x5a = 90, unit not known |
| BC:BD | e0 07 | OCV 0xe07; × 1.1 mV, the step of the battery ADC, = 3950 mV; the battery then showed 4078 mV at 1.34 A of charge |
| C0..DF | 00 00 00 01 01 02 03 04 05 06 07 0a 0d 10 1a 24 29 2e 32 35 39 3d 43 49 4f 54 58 5c 5e 60 62 64 | the OCV table: 1 % at 3.41 V (C3), 7 % at 3.66 V (CA), 36 % at 3.82 V (CF), 50 % at 3.87 V (D2), 100 % at 4.29 V (DF) |
| E0:E1 | 91 f9 | capacity valid; 0x11f9 × 1.456 mAh = 6699 mAh: the 6700 mAh of the overlay |
| E2:E3 | 85 00 | coulomb meter valid; 0x0500 × 1.456 mAh = 1864 mAh |
| E4 | cb | percent by OCV valid, 75 % (on charge, the OCV is high) |
| E5 | 9f | percent by coulomb meter valid, 31 %, as B9 |
| E6 | a0 | warning at 15 %, shut down level 0 % |
| B0..B7 | 00 | not in the AXP288C table; the coulomb meter is E2:E3 |

- Read from the bus on 2026-10-24 at 81 %, near no current: BC:BD = ee 06,
  0xee6 × 1.1 mV = 4195 mV for 4197 mV of battery, so the step of 1.1 mV
  fits; E4 = e4, 100 % by OCV; E5 = d1, 81 % by the coulomb meter, as B9;
  E2:E3 = 8e 94, 0x0e94 × 1.456 mAh = 5434 mAh; E7..EF = 00, the default
  of the AXP288C datasheet.
- The IIO device `axp22x-adc` gives `in_temp` (PMIC, 24.5 °C),
  `in_voltage0` (TS pin, 789 mV), `in_voltage1` (battery, 4087 mV),
  `in_current1` (charge, 1391 mA), `in_current2` (discharge).
- `upower` is disabled. `UPower.conf` has `PercentageAction=2.0` and
  `CriticalPowerAction=HybridSleep`.
- Owners of the HackerGadgets 21700 board report the same kind of
  wrong percent, and a cut off at 3.3-3.4 V
  ([notes/battery-21700.md](battery-21700.md)).
- A calibration under load works better than one at idle
  ([t22410.md](../sources/forum/t22410.md), posts 5, 8, 9).
- `clockworkpi-custom-battery` sets `charge_full_design_uah` and
  `energy_full_design_uwh` ([t22410.md](../sources/forum/t22410.md), post 10 and 15).
  The driver writes the capacity into E0:E1 on each boot; how to work
  the values out: [custom-battery.md](../../linux/notes/custom-battery.md).

## Writes

A test on 2026-11-08, on the charger at about 1 A
([axp228-write-test-2026-11-08.txt](../sources/device/axp228-write-test-2026-11-08.txt)):

- 04, the data buffer, takes a write and reads it back.
- D0, a point of the OCV table, takes a write and reads it back; set back.
- E2:E3, the coulomb meter, takes a write: set 10 units lower, it went on
  from there by the charge, 22 units (32 mAh) in 2 minutes. The PMIC did
  not set it back by the OCV or by a count of its own. So `axp-calib
  write` can set it at a point where the charge is known.
- E2:E3 was 9487 × 1.456 = 13.8 Ah at the end, 152 % of E0:E1 (9066 mAh),
  with E5 at 100 %: on the charge the coulomb meter does not stop at
  E0:E1 ([discharge-cm5.md](discharge-cm5.md)).

## The learning of capacity

On 2026-11-08 B8 = e0: the learning (bit 5) on. In the morning E0:E1 was
`98 53`, 9066 mAh, the value the driver writes from `config.txt`
([axp228-2026-11-08.txt](../sources/device/axp228-2026-11-08.txt)). After the end of a charge, with
no boot and no write of E0:E1 between, it was `a4 53`, 13539 mAh; E2:E3
then `a8 a0`, 15142 mAh ([axp228-learning-2026-11-08.txt](../sources/device/axp228-learning-2026-11-08.txt)).
The cells gave 9067 mAh down to the silence of the PMIC
([discharge-cm5.md](discharge-cm5.md)). So the PMIC itself set E0:E1, by
the learning, near the coulomb meter at the end of the charge (13.8 Ah in
the write test), and that meter does not stop at E0:E1 on a charge. The
learning then makes the capacity too high; `axp-calib write` turns it
off. That the learning wrote it, and not another thing, is not proven:
B8 bit 4 (the calibration runs) was not logged at that time.

## The plan

1. Log a full discharge with `tools/axp-log` at a steady load, upowerd off.
2. Build the curve: voltage and OCV against the charge left.
3. Write the OCV table (C0..DF) and the capacity (E0:E1) from the curve,
   so that 0 % is the cut off of the cells, not `V_OFF`.

## Open questions

- Does the AXP228 share the gauge of the AXP288C (table 9-45)? No
  datasheet of the AXP228 says so; the values on the device fit, and
  C0..DF and E2:E3 take writes as the AXP288C datasheet says (RW).
- Does the PMIC keep C0..DF over the power off of the board?
- When and from what the learning sets E0:E1. A log of `axp-calib record`
  over the end of a charge with the learning on shows B8 bit 4 and E0:E1.
- The unit of RDC in BA:BB.
- Does a higher E6[3:0] start the calibration before the cut?
- The "AXP288 Battery Calibration Application Guide" named in section
  9.7 is not found.
- At what voltage and current the protection of the cells cuts. The
  log of a full discharge answers it.
- Which battery board and which cells the device has.
