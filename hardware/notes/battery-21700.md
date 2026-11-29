# The NVMe battery board of HackerGadgets with two 21700 cells

## Question

What is the new NVMe battery board for two 21700 cells, and what do its
owners report?

## The product

From the shop page, taken on 2026-10-24 ([nvme.json](../sources/hackergadgets/nvme.json)):

- One NVMe battery board, three variants: with a dual 21700 holder
  (USD 37, SKU `ucuk-bat-21700`), with a dual 18650 holder (USD 23,
  `ucuk-bat-18650`), with no holder, for a LiPo pack (USD 23,
  `ucuk-bat-lipo`). Still marked pre-order.
- NVMe slot, 2230 to 2280, PCIe from the adapter board.
- 21700: 4 h 31 min of 1080p video against 2 h 27 min with 18650 cells,
  "5A continuous discharge", "stable voltage curve all the way to full
  discharge", fits the original back cover.
- Cells: button top or flat top, with **no** protection board, at most
  73.5 mm long. Most Nitecore cells with protection (NL2155HP, 75.3 mm) do
  not fit.
- Against LiPo: "most LiPo batteries have a 3A protection cutoff —
  uConsole needs 5A under load"; LiPo "voltage drops sharply at low
  charge, causing unexpected reboots before full discharge".
- Protection: reverse polarity protection, with a warning LED.
- Manual on and off: remove R14, wire a push lock switch to J6.
- Warning: the bottom Bluetooth U.FL connector of the AC1200 Wi-Fi card
  can touch a capacitor of the battery rail and short it. Cover it with
  tape. Boards burned this way and ordered before 2026-10-15 are replaced
  by shop@hackergadgets.com. Photos:
  [nvme-21700-ac1200-short.jpg](../sources/hackergadgets/images/nvme-21700-ac1200-short.jpg),
  [nvme-21700-ac1200-tape.jpg](../sources/hackergadgets/images/nvme-21700-ac1200-tape.jpg). The taped part
  of the second photo carries the marking `PS63020 TI`.
- Layout: [nvme-21700-top.png](../sources/hackergadgets/images/nvme-21700-top.png) shows BAT1 at the
  bottom, BAT2 at the top, J6 and R14 above the holder, the text "Battery
  Reverse Warning" with LEDs BAT1 and BAT2.

Cells: [notes/battery-cells.md](battery-cells.md).

## What owners report

From [t23216.md](../sources/forum/t23216.md) (topic 23216) and [t23476.md](../sources/forum/t23476.md)
(topic 23476):

- It fits the stock back cover (t23216 posts 7, 11).
- The two cells are in parallel; the mainboard sees one cell
  (t23476 post 7).
- Cells used: EVE 58E 5800 mAh (recommended by vileer of HackerGadgets,
  t23216 post 15, t23476 post 24), EVE 40PL, Molicel P50B, P42A, M65A,
  Samsung 50E, Linkdata 65P. Post 16 of t23216 warns that the EVE 40PL is
  sensitive to heat near 60 °C.
- Runtime: about 2 h more than 18650 cells (t23216 post 52); 100 % to the
  20 % warning in about 3 h 30 min, against a bit over 2 h (post 41);
  8 h or more of light work on a CM4 (post 51).
- The gauge: `clockworkpi-custom-battery` with `charge_full_design_uah` =
  cells × mAh × 1000 and `energy_full_design_uwh` = that × nominal volts
  (t23476 post 23; t23216 posts 55, 58). Example, two P50B: 10000000 and
  36000000.
- Faults: one slot that does not charge or discharge, percent stuck at
  67-82 %, a crash under load near 3.4 V (t23216 posts 73, 87; t23476
  posts 9-19). HackerGadgets explained one case as the short of the AC1200
  card; the board was replaced (t23476 post 34).
- The crackling of the speakers below 50 % stays; it comes from the CM5
  (vileer, t23216 post 22).
- A crash leaves the power on; the cells must come out, or a switch on J6
  is needed (t23476 posts 12, 26-30).

## The switch on J6

How owners use J6 ([t21553.md](../sources/forum/t21553.md), [t21645.md](../sources/forum/t21645.md), [t21039.md](../sources/forum/t21039.md),
[jing-io-battery-board-switch.html](../sources/web/jing-io-battery-board-switch.html)):

- R14 is taken off, two wires go to the two holes of J6 from the back
  of the board. The jing.io guide names them J16 and takes off R14; the
  photo of t21645 marks them J6. t21553 post 3 takes off R16: another
  revision of the board, or a slip.
- The switches used: MSK12C02, a small SMD slide switch in a printed side
  panel (t21553, jing.io); a Crouzet 83170.4 microswitch pressed through
  the hole of the antenna cables (t21645); a D2MSL microswitch with no
  lever, pressed by a paperclip (t21039); a toggle switch on a JST plug
  (t21645). A push button that is open at rest must be held for the
  console to run (t21645).
- Switch closed: the console runs. Switch open: the console is off at
  once, a hard reset (t21645, jing.io). The NVMe of the board goes off
  too (t21553 post 5). t21553 says the switch "cut off the battery from
  the JS2 connector".
- No owner measured J6 or traced it. No MCU or transistor drives it in
  these posts.

## Open questions

- What J6 switches: the line of the cells, or a signal (the EN of a
  load switch or of the `PS63020`). The tiny MSK12C02 that owners use
  hints at a signal, not 5 A; not measured.
- The value of R14, and whether a logic level on J6 (an open drain)
  can hold the board on.
- No schematic of the board; the voltage at which it, or the cells, cut.
- Is the `PS63020 TI` part a TPS63020 buck-boost, and what rail does it
  make?
- Does the board balance the two cells, or join them with no balance?
