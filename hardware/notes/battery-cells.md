# Cells for the battery boards

## Question

Which cells are recommended for each battery board of the uConsole, and
by whom?

A word on "recommended": no maker names a cell in a document. ClockworkPi
gives only the size of the holder. HackerGadgets gives limits. The names
come from the forum: Rex (the maker of the images), vileer (HackerGadgets)
and owners. The table says who.

Datasheets of the cells: `hardware/cells/<vendor>/`, index in
[Cell datasheet index](../docs/cells/README.md).

## Stock ClockworkPi board, two 18650 cells

Limits: holder for Φ18 ± 0.5 mm, 65-69 mm long, from the ClockworkPi page
as quoted in [t9157.md](../sources/forum/t9157.md) post 9 and [t14288.md](../sources/forum/t14288.md) post 2. Cells
in parallel ([t14526.md](../sources/forum/t14526.md) post 22).

| cell | who | file |
|---|---|---|
| Samsung INR18650-35E, 3500 mAh, flat top | Rex: "the go to 18650", 5-6.5 h; button tops fit but tight | [t14526.md](../sources/forum/t14526.md) post 6, [t14984.md](../sources/forum/t14984.md) posts 2, 5, [t22540.md](../sources/forum/t22540.md) post 3 |
| Samsung 35E | owners: about 4 h of video, CM4 with the HackerGadgets NVMe board | [t22540.md](../sources/forum/t22540.md) post 10, [t22410.md](../sources/forum/t22410.md) post 1 |
| Samsung, LG, Panasonic, Sony, 3200-3500 mAh | owners | [t22540.md](../sources/forum/t22540.md) post 2, [t14526.md](../sources/forum/t14526.md) post 15 |
| Panasonic NCR18650GA 3500 mAh, Samsung 30Q 3000 mAh 15 A | asked about; any good branded cell does | [t14526.md](../sources/forum/t14526.md) posts 14-21 |
| Molicel P30B 3000 mAh 30 A | owner, for high load (SDR) on a CM5: "the most reliable" | [t22410.md](../sources/forum/t22410.md) post 10 |
| Molicel M35A 3500 mAh | owner | [t22410.md](../sources/forum/t22410.md) post 10 |
| Molicel 3500 mAh | owner | [t22540.md](../sources/forum/t22540.md) post 17 |
| Panasonic NCR18650B 3400 mAh, protected, button top | owner; within 69 mm | [t9157.md](../sources/forum/t9157.md) post 10 |
| Nitecore NL1840HP 4000 mAh, 69.8 mm | at or past the limit: one owner says it fits, another returned it | [t14526.md](../sources/forum/t14526.md) post 12, [t14288.md](../sources/forum/t14288.md) posts 2, 4 |

Warnings: a 18650 over 3500 mAh is most likely fake ([t14526.md](../sources/forum/t14526.md) posts 1-6,
[t22540.md](../sources/forum/t22540.md) post 2). Buy from a battery store, not a marketplace
([t22540.md](../sources/forum/t22540.md) post 4, [t9157.md](../sources/forum/t9157.md) post 18). Protected cells are often near or
over 69 mm ([t9157.md](../sources/forum/t9157.md) post 18).

## HackerGadgets NVMe board, dual 18650 holder

The same 18650 cells as the stock board. The shop page names no cell
([nvme.json](../sources/hackergadgets/nvme.json)).

## HackerGadgets NVMe board, dual 21700 holder

Limits from the shop page ([nvme.json](../sources/hackergadgets/nvme.json)): button top
or flat top, no protection board, at most 73.5 mm; Nitecore NL2155HP
(75.3 mm) does not fit. Cells in parallel ([t23476.md](../sources/forum/t23476.md) post 7). The board
has no temperature sensor (vileer, [t23216_page2.md](../sources/forum/t23216_page2.md) post 109).

| cell | who | file |
|---|---|---|
| EVE INR21700-58E, 5800 mAh, 16.8 A | "recommended by vileer", as two owners report; one owner gets good runtime with it | [t23216.md](../sources/forum/t23216.md) posts 15, 40, [t23476.md](../sources/forum/t23476.md) posts 21, 24 |
| Samsung INR21700-58E, 10.7 A | owner; enough for light use, 20 A cells for heavy load | [t23216_page2.md](../sources/forum/t23216_page2.md) posts 124, 125 |
| Molicel INR21700-P50B, 5000 mAh | owners | [t23216.md](../sources/forum/t23216.md) posts 4, 56 |
| Molicel INR21700-M65A, 6500 mAh, 26 A | wanted by owners; out of stock | [t23216.md](../sources/forum/t23216.md) posts 3, 45, 49 |
| Molicel INR21700-P42A, 4200 mAh, 45 A | owner; worked once both cells made contact | [t23476.md](../sources/forum/t23476.md) posts 1, 10 |
| EVE INR21700-40PL, 4000 mAh, 70 A | owner; sensitive to heat near 60 °C | [t23216.md](../sources/forum/t23216.md) posts 16, 52 |
| Samsung INR21700-50E, 5000 mAh, 15 A | owner, plan | [t23216.md](../sources/forum/t23216.md) post 23 |
| Reliance RS50, 70 A; Linkdata 60P, 65P | owner, plan; BAK 65E dropped for its 60 °C limit | [t23216.md](../sources/forum/t23216.md) posts 36, 50 |
| Vapcell 6800 mAh | owner, plan | [t23216.md](../sources/forum/t23216.md) post 25 |

Values of `clockworkpi-custom-battery` given on the forum for two cells
in parallel: `charge_full_design_uah` = 2 × mAh × 1000,
`energy_full_design_uwh` = that × nominal volts ([t23476.md](../sources/forum/t23476.md) post 23).
Examples: two EVE 58E, 11600000 and 41760000 ([t23216_page2.md](../sources/forum/t23216_page2.md) post 118);
two Samsung 58E, 10660000 and 38802400 (post 125).

## HackerGadgets NVMe board, no holder, LiPo

Limits: the protection board of the pack must let through more than 5 A;
most LiPo packs cut at 3 A (vileer, [t21374.md](../sources/forum/t21374.md) post 8; the shop page).
An owner names a PH 2.0 plug ([t21374.md](../sources/forum/t21374.md) post 7).

| pack | who | file |
|---|---|---|
| 9858110, from taobao.com | vileer, his own | [t21374.md](../sources/forum/t21374.md) post 39 |
| two small LiPo packs in parallel | vileer | [t21374.md](../sources/forum/t21374.md) posts 10, 13 |
| Lishen 9858102 10000 mAh, 3.8 V | owners; 3.8 V cells give about 7000 mAh before the cut off; one copy gave 34.5 Wh | [t21374.md](../sources/forum/t21374.md) posts 16, 44, 46, 73 |
| 805082 4500 mAh, one pack | owner: fails within a minute | [t21374.md](../sources/forum/t21374.md) post 74 |

HackerGadgets itself now advises 21700 over LiPo ([nvme.json](../sources/hackergadgets/nvme.json)).

## Values from the datasheets

From the files of `hardware/cells/` (index: [README.md](../docs/cells/README.md)). A
dash: the source does not say. "Used" means an owner runs the cell;
"plan" means an owner only meant to buy it.

Notes on the columns:

- Capacity: minimum / typical, at 0.2C unless the source tests otherwise.
- Charge: standard / maximum current. Discharge: maximum continuous, and
  a pulse in brackets. A cut off in brackets is the temperature of the
  cell surface the rating needs.
- Temperatures: of the air around the cell, unless marked "surface".
- R: AC 1 kHz / DC. Size: the largest diameter × height.
- Cycles: capacity left after n cycles, under the test of the sheet.
- The uConsole cuts at 3.3 V (`V_OFF`, notes/battery-gauge.md); every
  cell here goes down to 2.5 V. What lies between is not used.

### 18650

| cell | use | capacity, mAh | nominal, V | charge, A | discharge, A | charge, °C | discharge, °C | R, mΩ | size, mm | mass, g | cycles | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Samsung INR18650-35E | used, Rex | 3350 / 3450 | 3.6 | — / 1.5 | 8 (not for cycling) | 0…45 | −10…60 | 19.8 / 34.5, measured | 18.50 × 65.25 | 50 | — | `samsung/inr18650-35e.pdf`, tentative |
| Samsung INR18650-30Q | asked about | 2900 at 10 A / 3000 | 3.6 | 1.5 / 4 | 15 | 0…50 surface | −20…75 surface | ≤ 26 / — | 18.40 × 65.00 | 48 | 60 % after 250 at 15 A | `samsung/inr18650-30q.pdf` |
| Molicel INR-18650-P30B | used | 2900 / 3000 | 3.6 | 3 / 9 | 30 (80 °C) | 0…60 | −40…60 | 8 / 17 | 18.6 × 65.2 | 47 | — | `molicel/inr-18650-p30b.pdf` |
| Molicel INR-18650-M35A | used | 3350 / 3450 | 3.6 | 1.7 / 1.7 | 10 | 0…60 | −40…60 | — | 18.6 × 65.2 | 48 | — | `molicel/inr-18650-m35a.pdf` |
| Panasonic NCR18650GA | asked about | 3350 / 3450 | 3.6 | 1.67 / — | 8 | 10…45 | −20…60 | — | 18.5 × 65.3 | 49.5 | over 60 % after 300 | `panasonic/ncr18650ga.pdf`, values not guaranteed |
| Panasonic NCR18650B | used, protected copy | 3250 / 3350 | 3.6 | 1.625 / — | — (curves to 6.5) | 0…45, 0.25C below 10 | −20…60 | — | 18.5 × 65.3 | 48.5 | — | `panasonic/ncr18650b.pdf` |
| Nitecore NL1840HP | used, tight fit | — / 4000 | 3.6 | — | 10 | — | — | — | 18.9 × 70.1 | 50 | — | [nl1840hp.html](../sources/web/nl1840hp.html), protected |

### 21700

| cell | use | capacity, mAh | nominal, V | charge, A | discharge, A | charge, °C | discharge, °C | R, mΩ | size, mm | mass, g | cycles | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EVE INR21700/58E | used, "vileer" | 5600 / 5700 | 3.6 | 1.12 / 5.6 | 16.8 (not for cycling) | 0…45; 0…60 surface | −20…70 surface | ≤ 18 / — | 21.70 × 71.00 | 73 | 70 % after 500 at 1C | `eve/inr21700-58e-rev-b.pdf` |
| Samsung INR21700-58E | used | 5330 / — | 3.64 | 2.67 / 5.33 | 10.7 (16 pulse) | 0…45 | −10…60 | — | 21.78 × 71 | 74 | 80 % after 500 at 1C | `samsung/inr21700-58e.pdf`, NKON summary |
| Molicel INR-21700-P50B | used | 4850 / 5000 | 3.6 | 5 / 25 | 60 (80 °C) | −20…60 | −40…60 | 6.5 / 12.8 | 21.55 × 70.15 | 71 | — | `molicel/inr-21700-p50b.pdf` |
| Molicel INR-21700-M65A | wanted | 6400 / 6500 | 3.6 | 6.5 / — | 26 (90 °C) | 0…60 | −30…60 | ≤ 14.5 / ≤ 25 | 21.70 × 71.00 | 74.5 | — | `molicel/inr-21700-m65a.pdf`, version 0.1 |
| Molicel INR-21700-P42A | used | 4000 / 4200 | 3.6 | 4.2 / — | 45 | 0…45 | −40…60 | 10 / 16 | 21.55 × 70.15 | 70 | — | `molicel/inr-21700-p42a.pdf` |
| EVE INR21700/40PL | used | 4000 / — | 3.6 | 2 / 8 | 70 (75…80 °C) | 0…45; 0…60 surface | −20…80 surface | ≤ 5 / — | 21.25 × 70.30 | 67 | 60 % after 400 at 40 A | `eve/inr21700-40pl.pdf` |
| Samsung INR21700-50E | plan | 4900 / — | 3.63 | 2.45 / 4.9 | 9.8 (14.7 pulse) | 0…45 | −20…60 | ≤ 14 ± 5 / — | 21.25 × 70.80 | 69.5 | 80 % after 500 at 1C | `samsung/inr21700-50e.pdf` |
| Reliance INR21700-RS50 | plan | 4950 / — | 3.6 | 2.5 / 15 | 70 (80 °C) | 0…60 surface | −40…80 surface | ≤ 4.0 / — | 21.35 × 70.30 | 67 | — | `reliance/inr21700-rs50.pdf` |
| Linkdata INR21700S-65P | plan | 6370 / 6500 | 3.6 | 3.25 / 13 | 52; 65 (80 °C); 165 for 10 s | from −10 | down to −40 | ≤ 4.5 / — | 21.50 × 70.90 | 70.2 | 80 % after 600 at 6.5 A | [inr21700s-65p-flashlightgo.html](../sources/web/inr21700s-65p-flashlightgo.html), shop page |
| BAK N21700CX-65E | dropped | 6350 / 6500 | 3.5 | 3.175 / 12.7 | 25.4 | 0…45; at most 60 surface | −30…60; at most 70 surface | ≤ 8 / — | 21.7 × 71.0 | 75 | 80 % after 500 at 1C | `bak/n21700cx-65e.pdf` |

Not in the tables: Linkdata 60P and the Vapcell 6800 mAh cell (no
source), the Lishen 9858102 pack (no datasheet).

What matters for the uConsole:

- Current. HackerGadgets asks for 5 A ([nvme.json](../sources/hackergadgets/nvme.json));
  two cells in parallel share it. Every cell here gives that alone.
- Size. 18650: 65-69 mm (stock holder); 21700: at most 73.5 mm, no
  protection board (HackerGadgets). Every 21700 here fits.
- Heat. The cells sit next to the CM5. The lowest discharge limit is
  60 °C (Samsung, Molicel, Panasonic, BAK), the highest 80 °C surface
  (EVE 40PL, Reliance RS50). Charge stops at 45 °C for Samsung, P42A,
  Panasonic and BAK.
- Resistance. A low R keeps the voltage up under load, far from the
  3.3 V cut off: RS50, 65P and 40PL (≤ 5 mΩ), then P50B.
- The nominal voltage of the BAK 65E is 3.5 V: its curve lies lower, so
  more of its charge is below 3.3 V.

## Open questions

- No maker document names a cell. The recommendation of the EVE 58E by
  vileer is second hand.
