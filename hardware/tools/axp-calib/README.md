# axp-calib

Calibrates the gauge of the AXP228. It records a run of the battery
under its own load, works out the values, writes them into the PMIC, and
says what to set in the system. Python 3 and stress-ng. It runs as
root, and only for a calibration: no service, nothing installed. The
gauge: [notes/battery-gauge.md](../../notes/battery-gauge.md).

```sh
./axp-calib.py record DIR    # log one run into DIR, with the load
./axp-calib.py report DIR    # the values of the logs, against the PMIC
./axp-calib.py write DIR     # write them into the PMIC; what to set
```

There are no options: the values of the run are constants at the head of
the script.

## A calibration

1. On the charger, before the end of the charge: `record DIR`. The log
   has the charge and the point where it is done.
2. The charge is done: pull the charger. `record` loads the CPUs and
   keeps the backlight at one level. Let it run to the end: the PMIC goes
   silent, `record` runs poweroff.
3. On the charger, boot, and charge to the end. When the charger has
   ended the charge: `write DIR`. It sets the coulomb meter to the
   capacity, a point the charger marks itself. It asks before it writes.
   Right after the run, empty, works too: then the coulomb meter is set
   to 0 by the OCV, a little off by the charge in since the boot.
4. Set the system as `write` says: `config.txt`, `UPower.conf`. Reboot.
5. `report DIR` at any time, on the device or on another machine.

upowerd powers off or sleeps at its own low level, before the end. The
tool does not stop it. At the start it says whether upowerd runs, and
what to do: `systemctl stop upower`, or in `/etc/UPower/UPower.conf`
`CriticalPowerAction=Ignore` with `AllowRiskyCriticalPowerAction=true`.

`record` stops before the run if a source of the log is missing. It
lists each one with its fix:

| source | fix |
|---|---|
| root | `sudo` |
| the battery, the charger in `/sys/class/power_supply`, their values | `modprobe axp20x_battery`, `axp20x_ac_power`; the overlay of the device in `config.txt` |
| IIO `axp22x-adc`, its channels | `modprobe axp20x_adc` |
| `/dev/i2c-<bus>`, an answer of the PMIC | `modprobe i2c-dev`; `i2cdetect -y <bus>` |
| `vcgencmd pmic_read_adc`, `get_throttled` | `vcgencmd` of raspi-utils; a CM5 for `pmic_read_adc` |
| `/dev/kmsg` | root |
| the AXP interrupts in `/proc/interrupts` | `interrupts` of the PMIC node in the overlay |
| `regulator_summary` | `mount -t debugfs none /sys/kernel/debug` |
| cpufreq, the thermal zone of the CPU, `/sys/class/backlight`, `/sys/class/hwmon` | the drivers |
| `stress-ng` | `emerge app-benchmarks/stress-ng`; `apt install stress-ng` |
| DIR | a writable directory |

The IIO device of the ADC is found by its `name`, else by its parent,
the platform device `axp22x-adc`: matched by the device tree, the driver
`axp20x_adc` sets no name, and the file `name` is not there
(`axp20x_probe` takes `platform_get_device_id(pdev)->name`, NULL then). Patch 0012 of the kernel of `linux` gives it the name.

`vcgencmd` and `stress-ng` are not in the Gentoo image yet: there
`record` stops on them.

## record

One file a run: `DIR/<UTC time>-<run>.jsonl`, JSON Lines, a record a
line, its kind in `type`. Each line is flushed; the file is synced every
5 seconds and at each event.

| type | when | what |
|---|---|---|
| `start` | once | the battery of the device tree, the registers, 30..36H and 82..85H, the kernel and its command line, the steps of the load, the backlight before and during the run, `get_throttled`, EXT5V and the rails of the CM5, the counts of the AXP interrupts, every file of each hwmon device (labels, limits), the regulator summary of debugfs |
| `kmsg` | the log of the boot, then each new line of `/dev/kmsg` | `prio`, `seq`, `ts_s` (seconds from boot, as `uptime_s`), `msg`; `before_start` for the lines from before the run |
| `sample` | every second | the battery of sysfs and IIO, the registers, the CPU, the backlight, `load_cpus`, `hwmon`, EXT5V and the rails of the CM5, `throttled`, the AXP interrupts, `bus_ok`, `bus_error` |
| `fast` | every 0.1 s below 3400 mV | the battery voltage and currents of the IIO of the driver: the sag at the end |
| `event` | `axp_silent` (each failed poll, with the error), `axp_answers`, `load` (the CPUs loaded now, 0: off), `load_failed`, `poweroff` | |
| `end` | Ctrl-C, SIGTERM | `reason`. A run with no `end` ended with the power |

**The load.** On the battery only: no charger and no USB power. Then
`stress-ng --cpu` at nice 19, so that the samples stay on time, by
steps in a circle: 20 min on all the CPUs, 10 min on one. The steps of
the current give the resistance of the cells, and with it the sag at the
peak current (report, "0 %"). On a charger the load stops. While the
PMIC is silent the load stays as it is. With all the CPUs busy the CM5
can reach its limit of temperature and lower the rate: the samples
have `cpu_freq_khz` and `cpu_temp_mc`.

When stress-ng ends by itself three times, the run goes on with no load
and the event `load_failed`.

**The backlight.** It stays at half of `max_brightness` for the whole
run: each sample sets it again if it changed.

**The end of `record`.** Ctrl-C or SIGTERM. SIGHUP does not end it: a
cut ssh leaves the run going, with no output. On the end, and on an
error too, the load stops and the backlight goes back to the level of
the start.

**hwmon.** Each sample reads every device of `/sys/class/hwmon`: the files
`*_input`, `*_average`, `*_lowest`, `*_highest`, `pwmN`. The key is
`hwmonN <name>`; the `start` record has its path. While the PMIC is
silent a device under the PMIC is not read, nor `axp_hwmon`, the ADC
of the PMIC by `iio-hwmon` (patch 0011 of the kernel of `linux`).

**Registers.** Each sample reads from the bus:
- 00, 01: power status and mode;
- 31: V_OFF;
- 48..4C: IRQ status;
- 78..7D: the ADC of the battery;
- B8..BD: gauge control, result, RDC, OCV;
- C0..EF: the OCV table, capacity, coulomb meter, percents, tuning.

The PMIC updates a value of two registers while it is read: each pair
(BC:BD, E0:E1, E2:E3, 78..7D) is read until two reads agree. `torn`
lists a pair that did not settle. The tool never writes a register in
`record`. A write of 1 to 48..4C would clear an IRQ of the driver.

**The silence of the PMIC.** Each sample begins with a read of 00H.
After 10 failed reads in a row, 10 s at one a second, the tool runs
`poweroff`. While
the PMIC is silent the files of the driver are not read: each would
wait for the timeout of the bus.

**The bus.** Reads and the driver do not mix: one `I2C_RDWR` is one
transfer, under the lock of the adapter. The bus is `i2c-gpio`, driven
by the CPU. A sample is about 80 registers, some ms of CPU a second.
The bus needs the module `i2c-dev`.

## report

It reads every `*.jsonl` and `*.log` of DIR, the logs of `axp-log`
too. The calibration run is the last discharge from a full charge.

**0 %.** The battery voltage under load that is 0 %. It sets the
capacity of `config.txt`, the OCV table and the check of B9. The voltage
is the median of 15 s, so a short sag does not count.

It comes from the calibration run, which must go on to the silence of
the PMIC. Without it `report` shows the runs with no calibration, and
`write` stops. The PMIC goes silent at
V_s of the battery. The higher of two values is taken, rounded up to
10 mV:

- by the sag: V_s + (peak current − mean current) × R + 50 mV. R is the
  resistance by steps of the load. At the peak current the battery sags
  lower than at the mean current, and the PMIC goes silent by the loaded
  voltage.
- by the time: the voltage at which 10 minutes of the mean current are
  left before the silence.

The
value is good for the load of the run. R grows as the cells age, so a
new run gives a new value. The first run gave 3210 mV: silent at 3100 mV
and 1941 mA, a sag of 56 mV (2229 − 1602 mA × 89 mOhm, from 6 steps).

| part | what |
|---|---|
| runs | each file: samples, time, how it ended |
| discharge | charge and energy out down to 3700..3100 mV and to the end; mean and peak current; the lowest voltage; the resistance by steps of the load; the error of B9 against the count of the run; the jumps of the coulomb meter that the current does not explain |
| charge | charge and energy in, time, current at the end, whether the charge was done |
| learning | B8 bit 4 on and off, the changes of E0:E1 |
| the end | when the PMIC went silent, the last voltage and current, the fast samples before it, how long the CM5 ran on, EXT5V, under-voltage of the firmware, the kernel log near it |
| against the PMIC | E0:E1, `charge_full_design`, `energy_full_design`, C0..DF, B8 bit 5, E6, V_OFF, E2:E3: the value now against the value of the log. On the device as root it reads the PMIC; else the last sample with registers |

**The OCV table.** It is made from the OCV of the gauge (BC:BD), the
value the PMIC compares with its table. The percent of each point is
the charge left down to 0 %. Then 0 % of the table is the 0 % of
`config.txt`.

## write

It writes the values of the calibration run, after a table of each
register now and new, and a question `y/N`:

- C0..DF, the OCV table;
- E0:E1, the capacity;
- B8 bit 5 off: the learning of capacity. It does not start on the
  uConsole (the cells cut the power first), and the driver writes E0:E1
  from `config.txt` on each boot;
- E2:E3, the coulomb meter, by the state of the battery: the capacity
  when the charger has ended the charge and the OCV of the gauge (BC:BD)
  is 4100 mV or more; 0 when the OCV is under 3600 mV; else it is not
  written, and `write` says why. The end of the charge is read from the
  PMIC (AXP228 datasheet, REG 00H, 01H): an input there, the battery
  there, no charge, no over-temperature. Not the status `Full` of the
  driver: it needs B9 at 100 %, the value of the gauge being set
  (`axp20x_battery.c`); in the charge logs of `axp-log` it never came. The coulomb
  meter counts from its own zero and does not stop at E0:E1
  ([notes/discharge-cm5.md](../../notes/discharge-cm5.md)): it is set at
  a point where the charge is known.

When the charge is not done, it says that the end of a charge is the
better time, before it asks. After the write it reads them back, saves all to
`DIR/write-<time>.json`, and says what to set:

- the lines of `config.txt`;
- V_OFF in the device tree, when it is below the silence of the PMIC;
- `UPower.conf`: power off at 3 %, before the silence, while the PMIC
  can still turn the whole board off; low 10 %, critical 5 %: upower
  wants low > critical > action.

After a write of E2:E3 it then waits 2 minutes and reads E2:E3 and E5
again, into the same file: whether the PMIC keeps it is not known. So
`write` takes 2 minutes more; Ctrl-C skips only this read.

The PMIC keeps C0..DF and B8 until a power on reset, that is, until the
cells are taken out. No boot sets them, so one write is enough. The
driver writes E0:E1 from `config.txt` on each boot. So the capacity
stays only with `config.txt` set as `write` says.

## Not checked

- `record` on the device, with the load. Here: the steps of the load
  with a fake `stress-ng` (the arguments, nice 19, the stop, a stress-ng
  that fails); `record` on fake sysfs that ends by an error (the load
  stops, the backlight comes back); the choice of E2:E3 with a fake bus;
  `report` on the logs of `axp-log`, and on a charge only.
- `write` on the device. A write by `i2cset` of 04, D0 and E2:E3 took,
  and E2:E3 stayed ([notes/battery-gauge.md](../../notes/battery-gauge.md),
  "Writes").
- That the AXP228 has the gauge of the AXP288C (the table C0..DF, E0..E3)
  is an assumption ([notes/battery-gauge.md](../../notes/battery-gauge.md)).
- That C0..DF lasts over a reboot and over the power off of the PMIC: read
  it back after the first write.
