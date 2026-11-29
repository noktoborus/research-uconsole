# The CM5 in the kernel of Raspberry Pi: 6.12 against 6.18

## Question

What changed for the CM5 (BCM2712, RP1) from rpi-6.12.y to rpi-6.18.y,
the two LTS branches of Raspberry Pi?

## Method

the Linux source clone, tips of 2026-10-19: rpi-6.12.y is 6.12.113, rpi-6.18.y
is 6.18.57. Files of the CM5 compared tree to tree; commit subjects per
area in `sources/kernel/compare/rpi-6.12-to-6.18/`. Raspberry Pi rebuilds
its branch for each kernel, so a subject list alone overstates: most of
it is the same RP1 support in new copies.

## Already in 6.12

The CM5 works on 6.12: RP1 (`mfd/rp1.c`), its clocks, pins, DSI, DPI,
VEC, the ADC and temperature (`rp1-adc`), PWM, the RTC (`rtc-rpi`), PIO,
the camera path (`rp1_cfe`, `pisp_be`), HEVC, the CM5 device trees
(`bcm2712-rpi-cm5*.dts` are the same files in both).

## What is new or changed in 6.18

| area | change | for the uConsole |
|---|---|---|
| pins of RP1 | **strict pinmux** (`pinctrl: rp1: enable strict pinmux mode`, 2026-07-30): a GPIO request on a pin muxed to a peripheral is refused. Not in 6.12, not in Rex's 7.1; in 7.3 | **breaks the overlay of Rex** (below) |
| RP1 core | the upstream drivers sit beside the downstream ones: `drivers/misc/rp1/`, `rp1-common.dtsi`, `rp1-nexus.dtsi`, clocks in `clk-rp1` | none; the downstream path stays |
| RP1 clocks | audio PLL fixes (`Allow audio out to use PLL_AUDIO_SEC; workaround rounding error`, PLL fixes) | the sound of the uConsole is RP1 audio out; may help |
| PIO | cyclic DMA, interrupts, fixes; new `rp1-pio-uart` driver and overlay | none now |
| Ethernet (macb) | Energy Efficient Ethernet on again for the PHY of the Pi 5 and the CM5, with a `dtparam` `eee` | the RJ45 board; `dtparam=eee=off` if the link drops |
| PCIe (brcmstb) | BCM2712 quirks: no SSC, priority forwarding, AXI bridge, CRS after link-up, safer CLKREQ, longer PERST | the NVMe board |
| power, firmware | BCM2712 in the power domain driver, reboot notice to the firmware, `tryonce` reboot flag | small |
| overlays | new: `gpclk-pi5`, `ramoops-pi5`, `ed-backlight-pwm-pi5`, `draws-pi5`, `rp1-pio-uart` | none |
| vc4, v3d, camera, dwc3, sdhci | many upstream changes of 6.13-6.18 | general fixes |

## Strict pinmux and the overlay of Rex

`clockworkpi-uconsole-cm5-overlay.dts`, fragment 0, turns `i2c0` into an
`i2c-gpio` bus for the AXP228. It keeps `pinctrl-0 = <&i2c0_pins>`, and
`i2c0_pins` is `rp1_i2c0_0_1` with `function = "i2c0"` (`bcm2712-rpi.dtsi`,
`rp1.dtsi` of 6.18). The driver then asks for GPIO0 and GPIO1 as GPIOs.
In strict mode RP1 refuses that request, so the bus to the AXP228 is not
made: no battery, no regulators, no supply for the panel.

Not tested on the device. The fix for 6.18 is in the overlay: a pin
group of GPIO0 and GPIO1 with `function = "gpio"`, or no `pinctrl-0`.

## Open questions

- Does the overlay with GPIO0/1 muxed as GPIO work on 6.18?
- Do the 7.1 patches of Rex build on 6.18 ([kernel-rex.md](kernel-rex.md))?
