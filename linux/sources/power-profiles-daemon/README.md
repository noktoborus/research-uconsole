# power-profiles-daemon

From https://gitlab.freedesktop.org/upower/power-profiles-daemon, branch
main, commit 1a151ccd8bb42c050960f65ca3dee31effde6b36 (after tag 0.30),
directory `src/`. Taken on 2026-10-24.

| file | what |
|---|---|
| ppd-driver-cpufreq.c | the driver `cpufreq`: writes `cpufreq/boost`, only for `apple-cpufreq` |
| ppd-driver-placeholder.c | the driver when none probes: `power-saver` and `balanced`, no action |
