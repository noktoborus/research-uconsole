# rpi-6.12.y to rpi-6.18.y, the parts of the CM5

Made on 2026-10-19 from the Linux source clone ([kernel-cm5-6.18.md](../../../../notes/kernel-cm5-6.18.md)).
Each file holds the subjects of the commits that are in `rpi/rpi-6.18.y`
and not in `rpi/rpi-6.12.y`, touch the paths below, and have no subject
equal to a commit of `rpi/rpi-6.12.y` since 2025-06-01:

```sh
git log --no-merges --format=%s rpi/rpi-6.12.y..rpi/rpi-6.18.y -- <paths>
```

Raspberry Pi rebuilds its branch for each kernel, so many lines are old
patches of 6.12 in new copies (`drm: Add RP1 DSI driver`). The lists show
where work went, not what is new. What is new is in the note.

| file | paths |
|---|---|
| rp1-core.txt | `drivers/mfd/rp1*`, `drivers/misc/rp1*`, `drivers/clk/clk-rp1.c`, `drivers/pinctrl/pinctrl-rp1.c`, `drivers/firmware/rp1*` |
| dts-bcm2712.txt | `arch/arm64/boot/dts/broadcom/bcm2712*`, `rp1*` |
| drm-rp1-dsi-dpi.txt | `drivers/gpu/drm/rp1` |
| drm-vc4-v3d.txt | `drivers/gpu/drm/vc4`, `drivers/gpu/drm/v3d` |
| camera-isp-codec.txt | `drivers/media/platform/raspberrypi`, `drivers/staging/media/rpivid` |
| pcie.txt | `drivers/pci/controller/pcie-brcmstb.c` |
| usb-dwc3.txt | `drivers/usb/dwc3` |
| eth-macb.txt | `drivers/net/ethernet/cadence` |
| mmc.txt | `drivers/mmc/host/sdhci-brcmstb.c`, `sdhci-of-dwcmshc.c` |
| spi-i2c-dw.txt | `drivers/spi/spi-dw*`, `drivers/i2c/busses/i2c-designware*` |
| pwm-adc-rtc.txt | `drivers/pwm/pwm-rp1.c`, `drivers/hwmon/rp1-adc.c`, `drivers/rtc/rtc-rpi.c` |
| audio.txt | `sound/soc/bcm`, `sound/soc/dwc`, `drivers/gpu/drm/vc4/vc4_hdmi_audio*` |
| power-thermal.txt | `drivers/soc/bcm`, `drivers/pmdomain/bcm`, `drivers/thermal/broadcom`, `drivers/cpufreq/raspberrypi*`, `drivers/firmware/raspberrypi.c` |
| defconfig.txt | `arch/arm64/configs/bcm2712_defconfig` |
