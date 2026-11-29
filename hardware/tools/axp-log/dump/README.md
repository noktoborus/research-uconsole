# Logs of [axp-log.py record](../../../../../../docs/uconsole/hardware/tools/axp-log/README.md), one record per line.
Use `gzip -dc file.gz > file` to unpack a log before reading it
with `axp-log.py`. PowerShell logs use UTF-16 with CRLF.
The values below come from the records.

| file | run | what |
|---|---|---|
| [cm5-discarge.jsonl.gz](cm5-discarge.jsonl.gz) | `4c51398c` | 2026-10-24, 11:01 to 16:45 UTC, the CM5, kernel 6.12.93-v8+ of Rex; a full discharge to the silence of the AXP at 16:41:59, then 3 min with no battery; no `end`. UTF-16. `../../../notes/discharge-cm5.md` |
| [cm5-charge.log.gz](cm5-charge.log.gz) | `8ee127e8` | 2026-10-24, 16:50 to 2026-10-25 00:02 UTC, 6.12.93-v8+; the charge after that discharge, on the charger all the time. UTF-16. `../../../notes/discharge-cm5.md` |
| [cm5-performance-discharge.log.gz](cm5-performance-discharge.log.gz) | `10592014` | 2026-10-25, 08:03 to 11:51 UTC, 6.12.93-v8+; a discharge at a heavier load (2354 mA mean) to the silence of the AXP at 11:37:13; no `end`. What was run is not written down. UTF-16 |
| [cm5-charge2.log.gz](cm5-charge2.log.gz) | `f0b9635d` | 2026-10-25, 11:52 to 19:15 UTC, 6.12.93-v8+; the charge after it, on the charger all the time. UTF-16 |
| [20261108T162835Z-d0f849ba.jsonl.gz](20261108T162835Z-d0f849ba.jsonl.gz) | `d0f849ba` | 2026-11-08, 16:28 to 20:43 UTC, the CM5, kernel 7.3.1-uconsole-cm5 (Gentoo); from the end of a charge to the silence of the AXP; a load of 4 CPUs for 10 min and 1 CPU for 20 min in turn (records `event`); records `fast` each 0.1 s from 12788 s; the lines of the kernel (`kmsg`), with the watchdog of patch 0010; an `end`. UTF-8. Given by the user on 2026-11-12 |
