# What others did for the level of the battery

## Question

The gauge of the AXP228 shows a wrong percent; the uConsole dies above
0 % ([battery-gauge.md](../../hardware/notes/battery-gauge.md) of the hardware). Is there a solution
already: a driver, a patch, a program? A search of 2026-11-12.

## The forum of ClockworkPi

The same fault on CM4 and CM5: the device powers off while the gauge
shows 50-80 %. The topics are kept raw in
`sources/forum/` of the hardware (`t<topic>.md`).

- Off at 50-55 %; after a charge of 10 minutes it shows 5 %; a reseat of
  the tray "resets" it
  ([t19796](https://forum.clockworkpi.com/t/uconsole-still-often-unpredictably-dying-at-50/19796)).
- Off at 55 %, while a voltage monitor shows 10-15 %; 99 % at 3.73 V
  ([t22400](https://forum.clockworkpi.com/t/turns-off-at-55-charge/22400)).
- 100 % for 2 hours, then off at 75-80 %
  ([t22410](https://forum.clockworkpi.com/t/good-runtime-but-inaccurate-charge-level-indicator-despite-calibration/22410)).
- Off at 75 %; the cause was a loose contact of one slot
  ([t15330](https://forum.clockworkpi.com/t/uconsole-battery-calibration-issue/15330)).

What the forum gives as fixes:

- `echo 1 > /sys/class/power_supply/axp20x-battery/calibrate` after a
  full charge, then a full discharge; better under load (t22410, t22400).
- `clockworkpi-custom-battery` with `charge_full_design_uah` and
  `energy_full_design_uwh` (t19796, t22410): the capacity only
  ([custom-battery.md](custom-battery.md)).
- The contacts and the springs of the tray; cells of one voltage
  (t19796, t15330).

Nobody there reads the level by the voltage or learns a curve.

## Other projects

- postmarketOS, [pmaports issue 2618](https://gitlab.com/postmarketOS/pmaports/-/issues/2618)
  (uConsole CM4): `energy_full_design` 8 Wh, `energy_full` 0. It names a
  patch of the driver for the A06
  ([yatli, f171b5e](https://github.com/yatli/arch-linux-arm-clockworkpi-a06/commit/f171b5e543a216fd148a28051718efa1774a01bc));
  not merged; pmaports on GitLab is archived.
- [uconsole-cloud](https://github.com/mikevitelli/uconsole-cloud): logs
  of curves per type of cell. Its scripts of `V_OFF`, of the low battery
  and of the minimum voltage of the PMIC were removed in v0.3.1: they
  used i2c bus 0, wrong on CM5 (`CHANGELOG.md` there).
- uconsole-cloud, its battery now (main, tree `f0221179`, 2026-11-12;
  `sources/github/uconsole-cloud-*.sh`):
  - `read_battery()` of `lib.sh` reads `axp20x-battery`: status,
    capacity of the gauge, voltage_now, current_now, energy_full;
    `axp22x-ac/online`;
  - `battery.sh` shows on a discharge a percent by the raw voltage, with
    no correction for the current: a line by pieces, "Nitecore NL1834
    3400mAh, measured under ~1A load": 3.0 V 0 %, 3.1 V 15 %, 3.2 V 50 %,
    3.3 V 60 %, 3.4 V 70 %, 3.6 V 80 %, 3.8 V 90 %, 4.05 V 100 %; on a
    charge the percent of the gauge. The time left: energy_full × the
    percent / the power;
  - the web dashboard (`device/webdash/app.py`) and `push-status.sh` show
    the capacity of the gauge as it is;
  - `fix-voltage-cutoff.sh` puts a rule of udev: `voltage_min` 2.9 V and
    a charge of 900 mA (`99-uconsole-battery.rules`), for a cut at 3.3 V,
    the default of the overlay of the CM4.
- PinePhone, megi ([xnux.eu](https://xnux.eu/devices/feature/battery-pp.html)):
  a patch of `axp20x_battery` gives the percent from a detailed table of
  OCV in the device tree; OCV = V + I × R, with R of the PMIC. Commits
  `f814a92`, `5bc4de6` of the branch `pp-5.6` on xff.cz. Not upstream.
- libbattery of Pavel Machek, 2017-2020: a library of user space for the
  level by the voltage ([LKML](https://lkml.rescloud.iu.edu/1710.2/04240.html)).
  It stayed a proposal.
- yatli, [t9318](https://forum.clockworkpi.com/t/axp228-properly-report-energy-power-readings/9318)
  ([t9318.md](../sources/forum/t9318.md)), 2022, for the A06: a patch of
  `axp20x_battery` (`yatli-axp228-f171b5e.patch`):
  - `energy_full` and `energy_full_design` from
    `energy-full-design-microwatt-hours` of the device tree, not 8 Wh;
  - `energy_now` = the percent of the gauge (`AXP20X_FG_RES`) ×
    `energy_full_design`; the old code mapped 90 % to 80 % and less than
    10 % to 0, of 8 Wh;
  - `power_now` = V × I of the last reads of `voltage_now` and
    `current_now`;
  - `calibrate`: bits 5 and 4 of B8; reads 0, 32 (on, not active), 48 (in
    progress); a write of 1 sets both;
  - at the probe: `charge-full-design-microamp-hours` / 1456 into E0:E1,
    bit 7 set ("tell pmic about our battery").
  yatli ported it to the images of Debian and Arch for the CM4 in 2024
  (post 9). The same code is in `axp20x_battery.c` of `uconsole-7.3`
  (lines 86, 517, 886, 1342-1345; the Linux source clone). So it gives the
  energy and the calibration; the percent still comes from the gauge.
  Post 11 (2025-12-30) asks for the percent by the voltage between min
  and max; no answer.
- The DT binding `ocv-capacity-table-N` and `power_supply_batinfo_ocv2cap()`
  came in 2018 ([LKML](https://lkml.iu.edu/hypermail/linux/kernel/1809.3/04419.html)).

## adc-battery-helper of the kernel

`drivers/power/supply/adc-battery-helper.c`, Hans de Goede, 2021-2025;
in `uconsole-7.3` of the Linux source clone. Used by `ug3105_battery` and
`intel_dc_ti_battery`.

- V and I come from one callback of the driver.
- OCV = V − I × R (I positive on a charge), the mean of 8 polls.
- The percent: `power_supply_batinfo_ocv2cap()` on
  `ocv-capacity-table-0`, at 25 °C.
- R starts at `factory-internal-resistance-micro-ohms`. Then, on each poll:
  R = |ΔV| / |ΔI| of two polls, when |ΔI| ≥ 65 mA. Skipped under 3.7 V,
  at a plug or an unplug of the charger, and out of 2/3..4/3 of the mean.
  R in use is the mean of the last 8.
- `status` by the current (±65 mA); `Full` by a GPIO, or by OCV above
  `constant-charge-voltage-max-microvolt` − 38 mV with the charger in.
- A poll each 5 s for the first 30, then each 30 s; 1 s after
  `external_power_changed`.
- Properties: status, voltage_now, voltage_ocv, current_now, capacity,
  present, scope. No energy.
- The device tree must give `factory-internal-resistance-micro-ohms`,
  `constant-charge-voltage-max-microvolt` and `ocv-capacity-table-0`, or
  init fails with `-ENODEV`.
- `ADC_BATTERY_HELPER` is a symbol with no prompt: built only when a
  driver selects it. `bcm2711_defconfig` and `bcm2712_defconfig` select
  none (the Linux source clone, branch `uconsole-7.3`).

The way it learns R, tried on the three logs of
`tools/axp-log/dump/` of the hardware, one read each 10 s
(2026-11-12):

| log | steps ≥ 65 mA taken | outliers | R, mean |
|---|---|---|---|
| [cm5-discarge.jsonl.gz](../../hardware/tools/axp-log/dump/cm5-discarge.jsonl.gz) | 0 | 0 | none: a steady load |
| [cm5-performance-discharge.log.gz](../../hardware/tools/axp-log/dump/cm5-performance-discharge.log.gz) | 1 | 0 | 98 mΩ, one step |
| [20261108T162835Z-d0f849ba.jsonl.gz](../../hardware/tools/axp-log/dump/20261108T162835Z-d0f849ba.jsonl.gz) | 139 | 21 | 80 mΩ |

With 200 or 300 mA as the bound, the third log gives 82 mΩ of about 20
steps. R of the steps of 1 s in those logs is 77-87 mΩ.

## What is not found

Nothing that learns the curve from a full charge to the silence of the
PMIC, and nothing that powers off on that silence. The project
The project axp22x-soft-battery does that.

## Open questions

- None left of the search. The raw topics come by
  `curl https://forum.clockworkpi.com/raw/<topic>`; the tool of the agent
  for web pages is refused there and on web.archive.org.
