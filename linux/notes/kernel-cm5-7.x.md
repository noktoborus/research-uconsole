# The CM5 in the kernel of Raspberry Pi: 6.18 against 7.x

## Question

What do the 7.x branches of Raspberry Pi bring for the CM5 and the
uConsole, against 6.18?

## Branches

kernel.org on 2026-10-19: 7.3 mainline, 7.2.11 stable, 6.18.57 and
6.12.113 longterm. No 7.x is LTS. Raspberry Pi: rpi-7.1.y stopped at
7.1.13; rpi-7.3.y is 7.3.0, the newest. Compared: rpi-6.18.y and
rpi-7.3.y, which holds all of 7.0-7.3 (the Linux source clone,
`sources/kernel/compare/rpi-6.18-to-7.3/`).

## What changes for the CM5

The device tree of the CM5 is the same: `bcm2712-rpi.dtsi`,
`bcm2712-rpi-cm5.dtsi`, `rp1.dtsi` are equal in both. RP1, its pins,
clocks and DSI get clean-ups only. Strict pinmux of RP1 is in both
([kernel-cm5-6.18.md](kernel-cm5-6.18.md)).

| area | change | for the uConsole |
|---|---|---|
| AXP | `mfd: axp20x: Preserve other control bits when powering off` (Oleg Proshkin, 2026-07-30): the CHGLED fix of Rex's patch set, now in mainline, tested on a uConsole | patch 0003 of `repo-uconsole/sys-kernel/uconsole-pi-kernel/patches/rex-7.1/` of the builder is not needed; it is the conflict of the test apply |
| GPU (v3d) | runtime power management; job submission reworked; V3D 3.3 and 4.1 deprecated (the CM5 is 7.1) | the GPU sleeps when idle: battery |
| SD card (sdhci-brcmstb) | registers saved and restored over suspend; HS200 fix | suspend |
| SPI (DesignWare) | first transfer with DMA no longer falls back to PIO | SPI1 of the expansion slot |
| PCIe (brcmstb) | link speed from the tree, panic handler, rescan lock | NVMe |
| mainline device tree of the Pi 5 | V3D, RNG, PiSP backend, RP1 I2C and CSI nodes | none: Raspberry Pi uses its own tree |
| RP1 overlay | the upstream `rp1-nexus.dtsi`, `rp1-pci.dtso` dropped | none |
| panels | ILI9881C: no probe failure without iovcc, more panels | none: the panel of the uConsole has its own driver |

Nothing else of the uConsole is in mainline: no `cwu50`, `cwd686` or
`ocp8178` driver, no overlay. Only the RISC-V D1 boards of ClockworkPi
have device trees there.

## For the choice of kernel

7.x gives the CM5 little over 6.18: GPU runtime PM, suspend fixes of the
SD card, the AXP fix upstream. It costs a branch that is not LTS: the
Raspberry Pi 7.x branches live a few months each.

## Open questions

- Is the runtime PM of v3d worth a branch without LTS? It could be
  backported to 6.18 if the battery needs it.
