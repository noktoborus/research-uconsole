# axp-log

Logs the battery of the uConsole until the power goes. Builds a discharge
curve from the log. Python 3, no other package. The gauge it serves:
[notes/battery-gauge.md](../../notes/battery-gauge.md).

## Why not the calibrate mode alone

The calibrate mode of the AXP228 needs a discharge down to its own cut off
(`V_OFF`, 3.3 V). The protection of the cells cuts the power before that.
The gauge never sees the end, so it learns nothing. This log keeps every
sample up to the last second, so the curve is built outside the PMIC.

## Record

From a full charge, with the charger off. First, on the device:

```sh
sudo systemctl stop upower         # upowerd powers off at its own low level
```

Then on another machine; the log stays there when the uConsole dies:

```sh
ssh pi@uconsole 'sudo ~/axp-log/axp-log.py record' > axp-log.jsonl
ssh pi@uconsole 'sudo ~/axp-log/axp-log.py record --calibrate' > axp-log.jsonl
```

One sample a second by default (`-i` changes it): the protection of the
cells cuts on a short sag, and a sparse log misses it. The log goes to
stdout, one flushed line per record; the start values and the progress
go to stderr (`-q` hides them). When ssh goes away the tool stops.

A run stopped by Ctrl-C, SIGHUP or SIGTERM ends with an `end` record.
Over ssh with no terminal, Ctrl-C stops ssh on the other machine; the
tool on the device only loses its reader, and the log gets no `end`.
`-t` gives a terminal, and Ctrl-C reaches the tool; the terminal merges
stderr into the log, so `-q` too:

```sh
ssh -t pi@uconsole 'sudo ~/axp-log/axp-log.py record -q --calibrate' > axp-log.jsonl
```

Or on the device alone, to a file:

```sh
sudo ./axp-log.py record -o ~/axp-log.jsonl
```

Each line is appended and synced to the disk at once. A new start
appends to the same file with a new `run` id. The SD card may still lose
the last writes at the cut; the copy over ssh does not depend on it.

- `--calibrate` writes 1 to `calibrate` of the battery before the run:
  the driver sets bits 5 and 4 of B8, the calibration of the maximum
  capacity; `calibrate` then reads 48. The tool does not turn it off.
  The calibration starts only below `shutdown_pct` + 3 % by OCV
  ([notes/battery-gauge.md](../../notes/battery-gauge.md)).
- The registers are read straight from the bus, `/dev/i2c-<bus>`, with
  `I2C_RDWR`: the register, then the byte, in one transfer. It needs the
  module `i2c-dev` and the group `i2c` or root; without them `regs` stays
  empty and the rest works. The regmap of the driver in debugfs is no
  source: it caches every gauge register but B9, and ends at E6.
- `--calibrate` writes to sysfs and needs root.
- The tool refuses to start while `upowerd` runs. It prints the lines of
  `UPower.conf` that act on a low battery. `--allow-upower` runs anyway.
- The bus of the PMIC differs: `0-0034` on a CM4, `3-0034` on a CM5. The
  tool finds it from the battery: the parent of `axp20x-battery` is the
  i2c device `<bus>-<address>`. The battery and the ADC are found by type
  and name.
- Keep the load of the run steady: the curve is good for that load only.
  Write down what ran.

## The log

JSON Lines: one JSON object a line; `type` says which record it is. A
missing value is `null`.

| type | when | what |
|---|---|---|
| `start` | once, before the first sample | what does not change during the run |
| `sample` | every interval | one sample |
| `end` | when the run is stopped | `reason`: `interrupt` (Ctrl-C), `hangup` (SIGHUP, the end of the ssh session), `terminated` (SIGTERM); `elapsed_s`. A run with no `end` ended with the power, or lost its reader |

`start`:

| field | from |
|---|---|
| `run`, `time_utc`, `unix`, `uptime_s`, `boot_id` | random id; clocks; `/proc/sys/kernel/random/boot_id` |
| `model`, `kernel`, `interval_s` | `/proc/device-tree/model`, `uname -r`, `-i` |
| `battery` | design values of the battery: `charge_full_design`, `energy_full_design`, `voltage_min_design`, `voltage_max_design`, `voltage_min`, `voltage_max`, `constant_charge_current`, `constant_charge_current_max` (µAh, µWh, µV, µA) |
| `calibrate` | `requested` (`--calibrate`), `before` and `after` it: the value of `calibrate` |
| `pmic` | `device`, `bus`, `address` of the PMIC; `bus_error` when its registers cannot be read |
| `gauge` | the set up of the PMIC, decoded by the AXP288C datasheet: `v_off_mv` (31), `b8` (its bits), `rdc` (BA:BB), `capacity_mah` and `capacity_valid` (E0:E1), `warning_pct` and `shutdown_pct` (E6), `e8`, `e9`, `ea` (start and end of the calibration), `eb`, `ocv_table` (C0..DF: the voltage and percent of each point) |
| `regs` | the raw registers |
| `upower_running` | whether upowerd ran |

`sample`:

| field | from | unit |
|---|---|---|
| `time_utc`, `unix` | system clock | ISO 8601, seconds |
| `uptime_s`, `elapsed_s` | `/proc/uptime`, monotonic clock from the start | s |
| `sample_ms` | how long the sample took | ms |
| `bat_status`, `bat_capacity`, `bat_voltage_uv`, `bat_current_ua`, `bat_power_uw`, `bat_energy_now_uwh`, `bat_calibrate`, `bat_health` | `/sys/class/power_supply/axp20x-battery` | %, µV, µA (negative: discharge), µW, µWh |
| `ac_online`, `usb_online` | power supplies of type Mains and USB | 0/1 |
| `pmic_temp_mc`, `ts_mv` | IIO `axp22x-adc`: `in_temp`, `in_voltage0` (TS pin) | m°C, mV |
| `ocv_mv` | registers BC:BD, 12 bits × 1.1 mV | mV |
| `cpu_busy_pct`, `load1` | `/proc/stat` over the interval, `/proc/loadavg` | % |
| `cpu_freq_khz`, `cpu_temp_mc` | highest `scaling_cur_freq`, thermal zone `cpu-thermal` | kHz, m°C |
| `backlight` | first `/sys/class/backlight/*/brightness` | step |
| `ext5v_mv`, `pmic_mw` | `vcgencmd pmic_read_adc`, CM5 only | mV, mW |
| `pmic_rails` | the same, every line as `NAME=value`, raw | A, V |
| `regs` | the bus, raw | `{"aa": "vv"}` hex |

`regs` holds 00, 01, 31, B0-BD, C0-EF: power status, mode, `V_OFF`,
gauge control, gauge result, RDC, OCV, the OCV table, the capacity, the
coulomb meter, the percents, the warning levels and the tuning of the
gauge.

## Curve

```sh
./axp-log.py curve axp-log.jsonl --svg curve.svg      # the last run
./axp-log.py curve axp-log.jsonl --run 1071538e --step 5
```

The charge out is the integral of the discharge current over
`elapsed_s`, the monotonic clock: the wall clock may jump when NTP sets
it. The last sample of the run is 0 %; curve says whether the run has an
`end`, that is, was stopped and not cut. A line that does not parse,
such as the line cut by the end of ssh or by the cut of the power, is
skipped and counted. A log in UTF-16, as PowerShell saves a redirect,
is read as well. The output is CSV, one line per step of the
charge left: mean battery voltage, current and OCV near it, and the
percent the gauge showed. `--svg` draws the voltage and the gauge against
the charge left.

## Overlay

```sh
./axp-log.py overlay axp-log.jsonl            # the last run
./axp-log.py overlay axp-log.jsonl --run 4c51398c
```

Prints the lines of `config.txt` for `clockworkpi-custom-battery`: the
charge and the energy taken out in the run, by the same integral as
`curve`. The run must go from a full charge to the cut; one that starts
below 4100 mV of OCV gets a warning. The values are good for the load of
the run; a heavier load cuts earlier.

Each parameter is on a line of its own, a `dtparam` after the
`dtoverlay`: the firmware cuts a line of `config.txt` past 98
characters, with no warning
([notes/config-line-length.md](../../notes/config-line-length.md)).
The lines go after `dtoverlay=clockworkpi-uconsole-cm5`, in place of
any older line of `clockworkpi-custom-battery`.
