# Device

Dumps taken on the uConsole over ssh. The first line of each file says
when and on what.

| file | what it is |
|---|---|
| journal-2026-11-18.txt | `journalctl` at the end of a boot: the AXP228 goes silent, an undervoltage, `axp22x-soft-battery` powers off; pasted by the user |
| axp228-learning-2026-11-08.txt | after the end of a charge: B8, B9, E4, E5, E0:E1 (13539 mAh, set by the PMIC), E2:E3; a write test stopped after one line; read by the user |
| axp228-write-test-2026-11-08.txt | a write test of 04, D0 and E2:E3 by `i2cset`, with E2:E3 read every 15 s for 2 minutes; run by the user |
| axp228-2026-11-08.txt | the AXP228 on charge near the end, with `config.txt` of 9067000 µAh: B8, B9, E0..E5 read from the bus, `sensors` with `axp_hwmon`, sysfs of the battery; read by the user |
| axp228-2026-10-24.txt | the AXP228: `/sys/class/power_supply/*`, the IIO `axp22x-adc`, all registers from the regmap in debugfs, `UPower.conf`, the lines of `config.txt` with `batt` or `clockworkpi` |
| config-line-2026-10-24.txt | the battery values in the device tree, the battery lines of `config.txt`, `vclog -m`, the driver of the battery, the version of the firmware |
