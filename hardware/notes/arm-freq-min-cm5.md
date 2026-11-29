# The lowest arm_freq_min of the CM5

## Question

Which `arm_freq_min` can be set in `config.txt` for the CM5?

## Answer

200 MHz is the lowest value the firmware takes. Below 500 MHz the forum
reports boot problems. 500 or 600 MHz is the value most users run. The
gain over the default of 1500 MHz is small.

- The CM5 is a BCM2712, as the Pi 5. The default of the Pi 5 family is
  `arm_freq=2400` and `arm_freq_min=1500` (`overclocking.adoc`, table of
  defaults, column "Pi 5/500/500+").
- The documentation says that a value below the default "does not result
  in any significant power savings, and is not currently supported"
  (`overclocking.adoc`, `arm_freq_min`).
- The bootloader of 2023-12-06 adds "support for C(arm_min_freq) < 1500
  MHz (must be at >= 200 MHz)" (`rpi-eeprom-2712-release-notes.md`).
  The bootloader of this uConsole is of 2026/09/25
  (`config-line-2026-10-24.txt`), so it has the support.
- dom of Raspberry Pi, 2024-01-30: the RAM needs about 0.7 V, and 1500 MHz
  already runs at that voltage, so "the power saved is negligible". On the
  Pi 4 it is different: 600 MHz there allows a lower voltage (Raspberry Pi
  forum, https://forums.raspberrypi.com/viewtopic.php?t=364590). In the
  same topic rpdom ran a Pi 5 at 600 and 200 MHz; the boot was a little
  slower at 200 MHz.
- mannix on DietPi measured 300-350 mW less in true idle and about 2 °C
  less with `arm_freq_min=600` on a Pi 5. He calls it "not safe": network
  I/O fails first, as packet loss in idle. He sets `sdram_freq_min=4267`
  with it, or "if you lower the arm cores minimum clock below 1500 MHz,
  it'll become unstable" ([t19283_1.md](../sources/dietpi/t19283_1.md)).

Reports for the CM5 in a uConsole:

| who, date | value | result | file |
|---|---|---|---|
| Rex, 2025-05-10 | `arm_freq=1000`, `arm_freq_min=500` | proposed as an underclock of the CM5 | [t15847_433.md](../sources/forum/t15847_433.md) |
| DigitalDreams, 2026-02-26 | `arm_freq_min=500` | "below 500Mhz can cause boot issues", "possibly safer at 600"; idle is usually 1500 | [t21664_2.md](../sources/forum/t21664_2.md) |
| TobiasLeininger, 2025-01-13 | above 600; above about 1000 | boots only with more than 600; the screen works only with more than about 1000 | [t13235_646.md](../sources/forum/t13235_646.md) |
| Wander_Menezes, 2026-07-18 | `arm_freq=1200`, `arm_freq_min=600` | his conservative profile | [t22300_49.md](../sources/forum/t22300_49.md) |
| paragonnov, 2025-03-25 | default | cpufreq gives 1500000 to 2400000 kHz | [t15612_29.md](../sources/forum/t15612_29.md) |
| this uConsole, 2026-10-19 | `arm_freq_min=500` in `[pi5]` | boots | October 2026 boot configuration (file missing) |

On a CM4 the range is other: Bill_P runs `arm_freq_min=200` with
`over_voltage_min=-5`, stable, with little gain for the battery
([t14797_56.md](../sources/forum/t14797_56.md)).

So: 600 MHz is the safe low value; 500 MHz works on this device. Do not go
below 500. If the screen fails after a change, raise the value to 1000 or
more.

Check after a reboot:

```sh
vcgencmd get_config arm_freq_min
cat /sys/devices/system/cpu/cpufreq/policy0/scaling_min_freq   # kHz
vcgencmd measure_clock arm    # the query itself wakes the CPU a little
```

## Open questions

- How much battery does 500 MHz save over 1500 MHz on this uConsole? A
  discharge with `tools/axp-log` at each value would answer.
- Does the screen still fail below 1000 MHz with the current firmware? The
  report is of January 2025.
