# The values of clockworkpi-custom-battery

## Question

What to write in config.txt for `clockworkpi-custom-battery`, so that
the gauge of the AXP228 knows the cells of the device? What do the
forums advise?

## The overlay

- `clockworkpi-custom-battery` changes the node `/battery@0`:
  `charge-full-design-microamp-hours` and
  `energy-full-design-microwatt-hours`. Parameters `charge_full_design_uah`
  and `energy_full_design_uwh` (`repo-uconsole/sys-kernel/uconsole-pi-kernel/patches/uconsole-7.3/0001-Added-ClockworkPi-Drivers.patch` of the builder,
  `clockworkpi-custom-battery-overlay.dts`).
- `/battery@0` is made by the overlay of the device:
  `clockworkpi-uconsole-cm4`, `-cm5`, and the others. Their default is
  6700000 µAh, 24790000 µWh, "2x3350mAh * 3.7v"
  (`clockworkpi-uconsole-cm5-overlay.dts`).
  So the line of `clockworkpi-custom-battery` comes after the line of the
  overlay of the device, in the same section.
- It does not change `voltage-min-design-microvolt`: 3.3 V in the overlay
  of the CM4, 2.9 V in the one of the CM5.

```ini
dtoverlay=clockworkpi-uconsole-cm5
dtoverlay=clockworkpi-custom-battery,charge_full_design_uah=11200000,energy_full_design_uwh=40320000
```

## What the driver does with them

From `axp20x_battery.c`:

- `charge_full_design_uah` / 1456 goes into E0:E1 of the PMIC, with bit 7
  of E0, "valid", set. It happens on each probe of the driver, that is,
  on each boot. On the device of 2026-10-24 E0:E1 is 0x11f9 = 6700000 /
  1456 ([axp228-2026-10-24.txt](../../hardware/sources/device/axp228-2026-10-24.txt) of the hardware).
- `energy_full_design_uwh` does not reach the PMIC. The driver reports it
  as `energy_full_design` and `energy_full`, and works out `energy_now`
  from it and the percent; upower shows that.

So:

- The value is the capacity the gauge counts in. The percent by the
  coulomb meter (E5) is worked out from it.
- A boot writes it over what the calibrate mode learned in E0:E1
  ([battery-gauge.md](../../hardware/notes/battery-gauge.md) of the hardware).

## How to work them out

```
charge_full_design_uah = cells in parallel × capacity of one cell, mAh × 1000
energy_full_design_uwh = charge_full_design_uah × nominal voltage, V
```

- Capacity: the minimum of the datasheet, not the typical value and not
  the number on the wrap. The datasheet measures it down to 2.5 V; the
  uConsole stops near 3.3 V, so less is used. A value above the real one
  shows charge that is not there, and the device dies at a percent above
  zero.
- Nominal voltage: the one of the datasheet, 3.6 V for most cells, not
  3.7 V.
- Best of all: the capacity measured on the device. `curve` of
  `tools/axp-log` of the hardware works it out from a full discharge
  down to the cut off; then the energy is that × the nominal voltage.

Values for two cells in parallel, from the datasheets in
`hardware/cells/` of the hardware:

| cell | min, mAh | nominal, V | charge_full_design_uah | energy_full_design_uwh | datasheet |
|---|---|---|---|---|---|
| Samsung INR18650-35E | 3350 | 3.6 | 6700000 | 24120000 | `samsung/inr18650-35e.pdf` |
| Samsung INR18650-30Q | 3000 | 3.6 | 6000000 | 21600000 | `samsung/inr18650-30q.pdf` |
| Molicel INR-18650-P30B | 2900 | 3.6 | 5800000 | 20880000 | `molicel/inr-18650-p30b.pdf` |
| Molicel INR-18650-M35A | 3350 | 3.6 | 6700000 | 24120000 | `molicel/inr-18650-m35a.pdf` |
| Panasonic NCR18650GA | 3350 | 3.6 | 6700000 | 24120000 | `panasonic/ncr18650ga.pdf` |
| Panasonic NCR18650B | 3250 | 3.6 | 6500000 | 23400000 | `panasonic/ncr18650b.pdf` |
| EVE INR21700/58E | 5600 | 3.6 | 11200000 | 40320000 | `eve/inr21700-58e-rev-b.pdf` |
| Samsung INR21700-58E | 5330 | 3.64 | 10660000 | 38802400 | `samsung/inr21700-58e.pdf` |
| Molicel INR-21700-P50B | 4850 | 3.6 | 9700000 | 34920000 | `molicel/inr-21700-p50b.pdf` |
| Molicel INR-21700-M65A | 6400 | 3.6 | 12800000 | 46080000 | `molicel/inr-21700-m65a.pdf` |
| Molicel INR-21700-P42A | 4000 | 3.6 | 8000000 | 28800000 | `molicel/inr-21700-p42a.pdf` |
| EVE INR21700/40PL | 4000 | 3.6 | 8000000 | 28800000 | `eve/inr21700-40pl.pdf` |
| Samsung INR21700-50E | 4900 | 3.63 | 9800000 | 35574000 | `samsung/inr21700-50e.pdf` |
| Reliance INR21700-RS50 | 4950 | 3.6 | 9900000 | 35640000 | `reliance/inr21700-rs50.pdf` |
| Linkdata INR21700S-65P | 6370 | 3.6 | 12740000 | 45864000 | [inr21700s-65p-flashlightgo.html](../../hardware/sources/web/inr21700s-65p-flashlightgo.html), a shop page |
| BAK N21700CX-65E | 6350 | 3.5 | 12700000 | 44450000 | `bak/n21700cx-65e.pdf` |

The EVE 58E is sold as "5800 mAh"; its datasheet gives 5600 minimum,
5700 nominal.

## What the forums advise

Posts in `sources/forum/` of the hardware unless named here.

- Rex: the capacity is set in the overlay of the device; change it with
  `clockworkpi-custom-battery`, one line in config.txt
  ([t19796_4.md](../sources/forum/t19796_4.md)).
- The same formula as above: cells × mAh × 1000, then × the nominal
  voltage (Wander_Menezes, [t23476.md](../../hardware/sources/forum/t23476.md) post 23; jing.io,
  `jing-uconsole-battery-overlay.html`, with 3.6 V and a
  note to check 3.6 against 3.7 in the datasheet).
- Values given on the forum, with their basis:

  | cells | values | basis | post |
  |---|---|---|---|
  | 2 × Molicel M35A | 7000000 / 25900000 | 3500 typical, 3.7 V | [t22410.md](../../hardware/sources/forum/t22410.md) post 10 |
  | 2 × Molicel P30B | 6000000 / 22200000 | 3000 typical, 3.7 V | [t22410.md](../../hardware/sources/forum/t22410.md) post 10 |
  | 2 × 26650 of 5000 mAh | 4500 per cell, 3.7 V | 10 % below the rated value, on purpose | [t22410.md](../../hardware/sources/forum/t22410.md) post 15 |
  | 2 × EVE 40PL | 8000000 / 29200000 | 4000, 3.65 V | [t23216.md](../../hardware/sources/forum/t23216.md) posts 55, 65 |
  | 2 × Molicel P50B | 10000000 / 36000000 | 5000 typical, 3.6 V | [t23216.md](../../hardware/sources/forum/t23216.md) post 58 |
  | 2 × Molicel P42A | 8400000 / 31080000 | 4200 typical, 3.7 V | [t23476.md](../../hardware/sources/forum/t23476.md) post 23 |
  | 2 × EVE 58E | 11400000 / 41040000 | 5700 nominal, 3.6 V | [t23216_page2.md](../../hardware/sources/forum/t23216_page2.md) post 115 |
  | 2 × EVE 58E | 11600000 / 41760000 | 5800 of the wrap, 3.6 V | [t23216_page2.md](../../hardware/sources/forum/t23216_page2.md) post 118 |
  | 2 × Samsung 58E | 10660000 / 38802400 | 5330 minimum, 3.64 V: the datasheet | [t23216_page2.md](../../hardware/sources/forum/t23216_page2.md) post 125 |

  Most take the typical value or the number on the wrap, some 3.7 V.
  Those values are above the datasheet minimum.
- A wrong line: `energy_full_design_uah` for `_uwh` ([t22410.md](../../hardware/sources/forum/t22410.md) post
  14); post 15 corrects it.
- The order of work of Wander_Menezes ([t23216.md](../../hardware/sources/forum/t23216.md) post 60,
  [t23216_page2.md](../../hardware/sources/forum/t23216_page2.md) post 118): set the line, power off; take the cells
  out for 15-30 minutes so that the counters reset; charge 4-5 hours;
  check with `upower -d`; then `echo 1 > .../calibrate` and two full
  cycles of charge and discharge.
- Calibrate under load, not at idle ([t22410.md](../../hardware/sources/forum/t22410.md) posts 5, 8, 9).

## The charge current

The image of Rex sets it by a udev rule (`/etc/udev/rules.d/99-uconsole-charging.rules`
of his Raspberry Pi OS: `constant_charge_current_max` 2200000,
`constant_charge_current` 2000000), and the forum says the driver
otherwise takes a safe 300 mA. On 7.3 the device tree does it:
`axp20x_battery.c` (line 1047 of `uconsole-7.3`) takes
`constant-charge-current-max-microamp` of the `monitored-battery` and sets
both values to it at the probe. The overlay `clockworkpi-uconsole-cm5`
has `<2100000>` in `battery@0`. Seen on the Gentoo image on 2026-11-01:
`constant_charge_current` and `constant_charge_current_max` 2100000,
charging at 794 mA at 4.136 V (near full, the phase of constant
voltage). No udev rule is needed.

## Open questions

- Does bit 7 of E0, set by the driver on each boot, stop the gauge from
  learning the capacity?
- The capacity of each cell down to the cut off of the uConsole, not
  down to 2.5 V: a full discharge with axp-log answers it per device.
