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
- Owners wait for the cells to run out, or add a switch on J6, or "remove
  R120 and bridge CM5 test pins" (the same file, posts 26-30). Which
  board has that R120 is not said.

## Hypothesis

Taken as the working one (the user, 2026-11-16): the AXP22x turns off
its 3.3 V rail, SYS_3V3 from DCDC1, but the Raspberry Pi (the CM5) keeps
its power. Not measured.

The AXP228 turns off its outputs: the panel goes dark, and the LED
goes dim. The CM5 stays powered by another path from the cells.
Candidates:

1. U102 passes the battery voltage to `SYS_5V` while EN is low, if it
   has no load disconnect.
2. The HackerGadgets adapter or battery board feeds the CM5 from the
   cells.

The dim LED is then SYS_3V3 fed back: by the pins of the live CM5, or
from IPSOUT. Not proven.

A start again of the AXP228 (REG 36H bit 2, or a charger) would
rather give a reboot than a dim LED. It is not excluded yet.

If so, every power off by the AXP22x alone leaves the CM5 on: the long
press past OFFLEVEL, a cut by a low battery, and the hardware power off
of the key (10 s in the kernel series of the image, patch 0016 of
clockwork-uconsole-linux, `x-powers,pek-power-off-ms`). The other way
round, a halt of the CM5 (partition 63 of `PM_RSTS`, the power off of
`drivers/watchdog/bcm2835_wdt.c` of the kernel) stops the CM5 only, and
the AXP22x keeps the board on.

REG 36H read on 2026-10-24, on a CM4 with the kernel 7.1.4 of Rex:
`5b`: power on 1 s, long press 1.5 s, the hardware power off on, no
start again after it, OFFLEVEL 10 s
([axp228-2026-10-24.txt](../sources/device/axp228-2026-10-24.txt)). Not read on the CM5.

## Ways out

- A push lock switch on J6, R14 removed: the way of HackerGadgets. It
  takes the cells off.
- The mod with R120 and the test pins of the CM5: no details in the
  sources. Not advised before the photo of post 28 is read.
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
- Which R120 and which test pins the mod of post 27 means.
- Does `poweroff` turn the console fully off with this board?
