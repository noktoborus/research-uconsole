# rpi-6.18.y to rpi-7.3.y, the parts of the CM5

Made on 2026-10-19 from the Linux source clone ([kernel-cm5-7.x.md](../../../../notes/kernel-cm5-7.x.md)),
as `../rpi-6.12-to-6.18/`: subjects of the commits in `rpi/rpi-7.3.y` and
not in `rpi/rpi-6.18.y` that touch the paths, minus subjects of
`rpi/rpi-6.18.y` since 2025-06-01. The paths are those of
`../rpi-6.12-to-6.18/README.md`, plus:

| file | paths |
|---|---|
| axp-panel-backlight.txt | `drivers/mfd/axp20x*`, `drivers/power/supply/axp20x*`, `drivers/regulator/axp20x*`, `drivers/gpu/drm/panel/panel-ilitek-ili9881c.c`, `drivers/gpu/drm/drm_mipi_dsi.c`, `drivers/video/backlight/backlight.c` |

The other files have the names of `../rpi-6.12-to-6.18/`.
