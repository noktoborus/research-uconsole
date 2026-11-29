# The long press of the power key does not turn off the CM5

## Question

A long press of the power key of the uConsole with a CM5 and the
HackerGadgets board with two 21700 cells does not turn it off. The
green LED goes dim; the console stays on (seen by the user). Why?

## The power key

- The power key is the key PEK of the AXP228. It is not the power key
  of the CM5 ([suspend-cm5.md](../../linux/notes/suspend-cm5.md) of clockwork-uconsole-linux).
- A press longer than OFFLEVEL turns off every output of the AXP228 but
  LDO1. Linux takes no part in it. OFFLEVEL is 6 s by default
  ([axp228-v1.1.txt](../docs/x-powers/text/axp228-v1.1.txt), part "Power Off").
- REG 36H, default 5DH: bit 3 turns on this power off; bits 1-0 set
  the time (01: 6 s); bit 2 starts the AXP228 again after it (1: yes)
  (the same file, "REG 36H:PEK Parameter Set").
- ACIN or VBUS is a power on source of the AXP228 (the same file,
  "Power on Source").

## The native power button of the CM5

- `cm5-datasheet.pdf`, Table 13 and Figure 5: test point `TP42`
  on the back of the CM5 is `PWR_BUT`. Nearby `TP46` is ground.
  The module also exposes `PWR_Button` at contact 92. It has a
  10 kΩ pull-up to 5 V (the pin table).
- The CM5IO schematic has a normally open button, SW1, between
  `PWR_BUT` and ground. A separate button on the uConsole can use
  `TP42` and `TP46` in the same way. Short presses are for the wake
  test. A long hold can force a shutdown. Disconnect batteries and
  USB-C before soldering.
  See [CM5IO datasheet, Figure 5](https://pip-assets.raspberrypi.com/categories/1097-raspberry-pi-compute-module-5-io-board/documents/RP-008182-DS-3-cm5io-datasheet.pdf#page=13).
- On the ClockworkPi v3.14 rev 5 mainboard, `RUN` is on SO-DIMM
  connector `J1`, pin 177. The schematic shows no other use of
  `RUN` and no separate pad for it
  (`clockwork_Mainboard_V3.14_V5_Schematic.pdf`).
- The stock ClockworkPi adapter connects module contact 92, called
  `RUN_PG` on CM4, through 0 Ω `R1` to SO-DIMM 177
  (`clockwork_Adapter_CM4_Schematic.pdf`). The published HackerGadgets
  Radxa CM5 v1.2 sheet shows contact 92 through 0 Ω `R8` to SO-DIMM
  177 ([adapter-cm4-radxa-cm5-v1.2-sheet2.jpeg](../sources/hackergadgets/images/adapter-cm4-radxa-cm5-v1.2-sheet2.jpeg)).
- The Raspberry Pi CM4/5 Adapter Pro has no published schematic in
  the hardware sources. Its photo has no labeled `PWR_BUT` pad
  ([adapter-cm4-cm5-photo.jpeg](../sources/hackergadgets/images/adapter-cm4-cm5-photo.jpeg)). To check the route, remove the
  module and all power, then measure continuity between its contact
  92 socket pad and edge contact 177 on the adapter.

## The press kinds of the PEK

From the AXP228 datasheet ([axp228-v1.1.txt](../docs/x-powers/text/axp228-v1.1.txt)):

- "AXP228 can automatically identify the four status (Long-press,
  Short-press, Key Down, Key Up)" (part "Power Enable Key (PEK)").
- REG 36H bits 7-6: the time to power on, 128 ms, 1 s, 2 s, 3 s; bits
  5-4: the long press, 1 s, 1.5 s, 2 s, 2.5 s; bit 3 the hardware power
  off; bit 2 a start again after it; bits 1-0 OFFLEVEL, 4, 6, 8, 10 s
  ("REG 36H:PEK Parameter Set").
- IRQ18 "PEK short press" and IRQ19 "PEK long press": REG 4AH bits 1,
  0, enabled by REG 42H bits 1 "Short key IRQ Enable" and 0 "Long key
  IRQ Enable", both 1 by default (`3BH`) ("REG 42H:IRQ Enable 3").
- IRQ23 "PEK posedge" and IRQ24 "PEK negedge": REG 4CH bits 6, 5,
  enabled by REG 44H bits 6, 5. The driver `axp20x-pek` takes these
  two (`PEK_DBR`, `PEK_DBF`).
- Read on 2026-10-24, a CM4 with the kernel 7.1.4 of Rex
  ([axp228-2026-10-24.txt](../sources/device/axp228-2026-10-24.txt)): REG 42H `00` (the short and
  long press interrupts masked: no driver asks for them), REG 44H `60`
  (the edges on).
- The patches 0013-0016 of the kernel of the image take the short and
  long press interrupts ([power-key-lid.md](../../linux/notes/power-key-lid.md) of
  clockwork-uconsole-linux).

## The supply of the CM5

- The CM5 takes `CM_VBAT` from `SYS_5V`. The 5 V boost U102 (TPS61178)
  makes it from IPSOUT. Its EN is SYS_3V3, from DCDC1
  ([discharge-cm5.md](discharge-cm5.md), part "How it died").
- LED D102 is on SYS_3V3 (the same part). It is not known whether the
  green LED is D102.
- The power off of the AXP228 does not take the battery off IPSOUT.
- The battery board has a power switch of its own. "Desolder R14 and
  connect a push-lock switch to J6. The battery will be turned on when
  the switch is locked" ([t20019_1.md](../sources/forum/t20019_1.md), item 3;
  [battery-21700.md](battery-21700.md)). So R14 keeps the battery on;
  the AXP228 does not drive that switch.
- HackerGadgets publishes no schematic ([Board image index](../sources/hackergadgets/images/README.md)).

## What owners report

- After the crash at 3 %: "The hardware is not totally shut down
  though. I need to remove the batteries" ([t23476.md](../sources/forum/t23476.md),
  post 12).
- Owners wait for the cells to run out, add a switch on J6, or point
  to the R120 mod (the same topic, posts 26–30).

## The R120 fix

The [forum thread](../sources/forum/t22729.md) has the wiring and reports
from three working setups. The author used a CM5 Lite 16 GB with the
HackerGadgets adapter. Post 36 confirms the fix with the HackerGadgets
21700 board. The stock case key still acts through the AXP228 PEK.

- R120 is a 0 Ω link on the ClockworkPi v3.14 rev 5 mainboard. It joins
  `SYS_3V3` to `BANK0_VREF`, the reference line that reaches
  `GPIO_VREF` at the CM5. Remove R120 to break that path.
  [Mainboard schematic](https://github.com/clockworkpi/uConsole/blob/master/clockwork_Mainboard_V3.14_V5_Schematic.pdf)
- Feed `GPIO_VREF` from the module's own `CM5_3V3`. The author made the
  link on the adapter. The same link can be made on the CM5 between
  `TP33` (`CM5_3V3`) and `TP77` (`GPIO_VREF`). Post 19 names the
  pads. The first post calls the line `GND_VREF`; use the later pad
  names. A link on the CM5 fixes its GPIO reference at 3.3 V. Keep that
  module away from carriers that drive `GPIO_VREF` at 1.8 V.
  [Posts 19 and 26–29](https://forum.clockworkpi.com/t/finally-hard-reset-button-fix/22729/19)
- The author reports about 1.7 V on the reference path after the AXP228
  turns off `SYS_3V3`. With R120 in place, that path can hold the
  TPS61178 enable input above its 0.4 V low threshold. U102 can then
  keep `SYS_5V` on. Removing R120 isolates the enable line. The exact
  source of the residual voltage inside the CM5 is the author's
  hypothesis. [Posts 5–6](https://forum.clockworkpi.com/t/finally-hard-reset-button-fix/22729/5)
- A test with the CM5 link alone left the backlight, power LED and NVMe
  indicator on. The author confirmed R120 must also come off. The final
  report used both changes. [Posts 34–36](https://forum.clockworkpi.com/t/finally-hard-reset-button-fix/22729/34)

R14 is on the HackerGadgets battery board. Removing it and adding a
switch at J6 is a separate way to disconnect the cells.

## Still to check on this device

The forum reports explain a path that could account for the dim LED.
The voltage on `SYS_3V3` and `SYS_5V` after a long press has yet to be
measured on this device. A start again of the AXP228 (REG 36H bit 2, or
a charger) could also affect the result.

REG 36H read on 2026-10-24, on a CM4 with the kernel 7.1.4 of Rex:
`5b`: power on 1 s, long press 1.5 s, the hardware power off on, no
start again after it, OFFLEVEL 10 s
([axp228-2026-10-24.txt](../sources/device/axp228-2026-10-24.txt)). Not read on the CM5.

## Ways out

- A push lock switch on J6, R14 removed: the way of HackerGadgets. It
  takes the cells off.
- The [R120 fix](#the-r120-fix) restores forced power off in the forum tests.
- `poweroff`, with the long press kept for a hang. Whether `poweroff`
  turns the console fully off with this board is not known.
  `POWER_OFF_ON_HALT=1` in the EEPROM of the CM5 is given on the forum
  ([t23216.md](../sources/forum/t23216.md), line 723).

## Open questions

- Does the HackerGadgets Adapter Pro connect contact 92 to edge
  contact 177? Does it have an accessible pad on that line?
- Does a short press on a button at CM5 `TP42` wake the uConsole
  from deep sleep? The device under test has no native CM5 button.
- After the long press, does the CM5 answer on the network?
- Does the console go dark later, or does the LED stay on until the
  cells run out?
- Is the result the same with no charger plugged in?
- What do REG 36H and REG 32H hold on the device?
  `i2cget -f -y 3 0x34 0x36`, `i2cget -f -y 3 0x34 0x32` (bus 3 as in
  [discharge-cm5.md](discharge-cm5.md); check by `i2cdetect -l`).
- What are the voltages of `SYS_5V` (EXT5V of the CM5) and SYS_3V3 after
  the long press?
- Has the TPS61178 a load disconnect? Its datasheet is not in `docs/`.
- Is the green LED D102, or a LED of a HackerGadgets board?
- Does `poweroff` turn the console fully off with this board?
