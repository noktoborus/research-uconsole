# The panel is DSI-2 on the CM5

## Problem

On the CM4 the panel of the uConsole is the output DSI-1. On the CM5 it
is DSI-2. Settings of sway and waybar written for DSI-1 do not apply.

## Cause

The name is set by an alias of the device tree, not by order.

- `drm_connector_init()` looks for the alias `drm-<type><N>` of the node
  of the DRM device. If there is one, the connector gets the number N.
  If not, it gets the first free number from 1
  (`drivers/gpu/drm/drm_connector.c`, rpi-6.12.y).
- `bcm2712-rpi.dtsi` has `drm-dsi1 = &dsi0;` and `drm-dsi2 = &dsi1;`.
- The overlay `clockworkpi-uconsole-cm5` puts the panel on `&dsi1`, RP1
  `dsi@128000` (`clockworkpi-uconsole-cm5-overlay.dts`, fragment 4). So
  the connector is DSI-2.
- On the CM4 the panel is on the DSI of vc4, which has no such alias. The
  only DSI connector gets number 1.

The name is the same on every boot. It is not a fault.

## The second DSI

The CM5 has two 4-lane MIPI ports. Each one is DSI or CSI
(`cm5-datasheet.pdf`, section 2.5.2).

| RP1 node | alias | port | module pins | name on the CM4 |
|---|---|---|---|---|
| `dsi@110000` (`dsi0`) | `drm-dsi1`, DSI-1 | MIPI0 | 115-141 | CAM1 |
| `dsi@128000` (`dsi1`) | `drm-dsi2`, DSI-2 | MIPI1 | 175-197 | DSI1 |

The pins are in the pin table of `cm5-datasheet.pdf`. The I2C of MIPI0 is
SDA0/SCL0, RP1 GPIO38/39 (section 2.6.1): the bus of the BMP580 and the
DS3231 ([sensors-cm5.md](sensors-cm5.md)).

Where MIPI0 goes:

- ClockworkPi adapter: to the SO-DIMM, then to J4 of the mainboard, pins
  23-49, as camera lanes for an expansion card
  ([mainboard-v5-j4-expansion.png](img/mainboard-v5-j4-expansion.png)).
- HackerGadgets adapter: J4 pins 23-49 carry Ethernet
  ([t20019_1.md](../sources/forum/t20019_1.md), [adapter-cm4-radxa-cm5-v1.2-sheet2.jpeg](../sources/hackergadgets/images/adapter-cm4-radxa-cm5-v1.2-sheet2.jpeg)).
  MIPI0 goes to a 22-pin FPC connector with the pinout of the Raspberry
  Pi 5. On the board it is the vertical connector marked "CSI1", in the
  top right corner of the front side, above "RPITX"
  ([adapter-cm4-cm5-photo.jpeg](../sources/hackergadgets/images/adapter-cm4-cm5-photo.jpeg)).

## Fix

The original Sway and Waybar files from this test are missing from the current workspace. The settings below record what they did.

Name both outputs.

- Sway: `clockwork-uconsole-linux/files/sway/output.conf`. One `output` command takes one name,
  `*` or one identifier, so the settings go into a variable used for
  DSI-1 and DSI-2. Sway keeps the settings of an output that is not
  there. Include it from `~/.config/sway/config` with
  `include ~/.config/sway/output.conf`.
- Waybar: `clockwork-uconsole-linux/files/waybar/config.jsonc`. `"output"` takes an array. The
  first entry that matches wins: `"!name"` hides the bar, `"name"` or
  `"*"` shows it (`isValidOutput` in `src/config.cpp` of Waybar). The
  exclusions must come before `"*"`.

An identifier "Make Model Serial" does not depend on the connector. A
DSI panel often reports `Unknown Unknown Unknown`, which can match other
outputs, so the names are used.

## Open questions

- Is a DSI display usable on the "CSI1" connector of the HackerGadgets
  adapter? The sheet of the Raspberry Pi variant is not published.
