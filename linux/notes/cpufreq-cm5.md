# cpufreq and power-profiles-daemon on the CM5

## Question

How do cpufreq-dt and power-profiles-daemon work on the CM5?

## Answer

cpufreq-dt sets the clock of the CPU. power-profiles-daemon does not touch
it on the CM5: it finds no driver for this CPU and only shows a profile.

### cpufreq

Two drivers of the kernel work together (rpi-7.3.y):

1. `raspberrypi-cpufreq` makes the table of frequencies
   (`raspberrypi-cpufreq.c`):
   - it asks the clock of CPU0 for its lowest and highest rate. The
     firmware gives them: `arm_freq_min` and `arm_freq` of `config.txt`
     ("configurable in the Raspberry Pi firmware, so we query them at
     runtime");
   - it adds one entry every 100 MHz (`RASPBERRYPI_FREQ_INTERVAL`) from
     the lowest to the highest. With 1500 and 2400: 1500, 1600, ... 2400;
   - the voltage of each entry is 0. The firmware sets the voltage itself
     (AVS, `overclocking.adoc` of the hardware);
   - then it registers the device `cpufreq-dt`.
2. `cpufreq-dt` uses that table and sets the rate through the clock, so
   through the firmware (`cpufreq-dt.c`). No table in the device tree
   says which CPUs share a clock, so it takes all CPUs as one: "fallback",
   `cpumask_setall`. There is one policy, `policy0`, for the four cores.

`scaling_driver` reads `cpufreq-dt`. The governor chooses the rate:
`ondemand` by default; `powersave`, `userspace`, `conservative`,
`schedutil` are built in (`bcm2712_defconfig`). The driver has no boost.

So `arm_freq_min` and `arm_freq` are the ends of the table, read once at
boot. At run time `scaling_min_freq` and `scaling_max_freq` narrow it,
only inside the table.

```sh
cd /sys/devices/system/cpu/cpufreq/policy0
cat scaling_driver scaling_governor scaling_available_frequencies
cat scaling_min_freq scaling_max_freq scaling_cur_freq
```

### power-profiles-daemon

It has three profiles, `power-saver`, `balanced` and `performance`, on
D-Bus (`org.freedesktop.UPower.PowerProfiles`) and in `powerprofilesctl`.
It takes the first of its drivers that probes:

| driver | what it does | on the CM5 |
|---|---|---|
| `intel_pstate`, `amd_pstate` | EPP of the CPU | no |
| `platform_profile` | the ACPI profile of a laptop | no |
| `cpufreq` | writes 0 or 1 to `cpufreq/boost` | no: only for the scaling driver `apple-cpufreq` (`ppd-driver-cpufreq.c`) |
| `placeholder` | nothing | **this one** |

The placeholder has two profiles, `power-saver` and `balanced`
(`ppd-driver-placeholder.c`). A change of profile changes nothing in the
hardware: not the governor, not the limits. Programs that read the
profile, such as GNOME or a browser, act on it by themselves.

So power-profiles-daemon saves no battery on the uConsole. To switch by
hand:

```sh
P=/sys/devices/system/cpu/cpufreq/policy0
echo powersave > $P/scaling_governor     # stay at the lowest rate
echo schedutil > $P/scaling_governor     # follow the load
echo 1800000 > $P/scaling_max_freq       # a ceiling of 1800 MHz
```

The lowest rate is a separate question:
[arm-freq-min-cm5.md](../../hardware/notes/arm-freq-min-cm5.md) of the hardware.

## Open questions

- Not checked on the device: the values of `policy0` with the current
  `config.txt`.
- The actions of power-profiles-daemon (`trickle_charge`) with the
  AXP228 battery: not looked at.
