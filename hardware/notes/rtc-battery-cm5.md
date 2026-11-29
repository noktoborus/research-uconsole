# The RTC battery of the CM5 on the HackerGadgets adapter

## Question

Which plug does the battery need for the RTC battery connector of the
HackerGadgets adapter?

## Answer

A two pin Molex 51146 plug, pitch 1.25 mm, of the ultra thin type. The
forum calls it "MX1.25 ultra-thin".

- vileer of HackerGadgets: "You will need to find a battery with the
  MX1.25 ultra-thin connector" ([t22640_4.md](../sources/forum/t22640_4.md)).
- proteus used the plug "MOLEX 51146 -Ultra Thin Type-" on this adapter
  ([t20019_1003.md](../sources/forum/t20019_1003.md)).
- The RTC battery of the Raspberry Pi 5 has a JST SH 1.0 mm plug. It does
  not fit. A Molex 51146 plug that is not thin does not fit either
  ([t20019_1005.md](../sources/forum/t20019_1005.md)).
- Cable of proteus: https://ja.aliexpress.com/item/1005011557685518.html.
  A holder like his: https://ja.aliexpress.com/item/1005006365822576.html.
  The switch of the holder stays on ([t20019_1005.md](../sources/forum/t20019_1005.md)).
- Toml_12953 shows a ready battery with this plug, held in a free space
  with blue tack. The post names no model ([t20019_1006.md](../sources/forum/t20019_1006.md)).

## Use

- The connector powers the RTC of the CM5. It is not connected when the
  module is a CM4 ([t20019_1.md](../sources/forum/t20019_1.md), item 7).
- The battery is all the built in RTC needs (Rex,
  [t22640_2.md](../sources/forum/t22640_2.md)).
- VBAT is pin 76 of the module: 2.5 V to 3.5 V, typically 3 V. The RTC
  takes 1.7 uA with the CM5 on and 6 uA with it off. A CR2032 lasts more
  than 3 years with the CM5 off
  ([cm5-datasheet.txt](../docs/raspberrypi/text/cm5-datasheet.txt)).
- The RTC of the CM5 is `rtc0`. With the DS3231 as well, the system reads
  `rtc0` ([sensors-cm5.md](sensors-cm5.md), "The RTC").

## Open questions

- Which pin of the connector is plus? No post says. Check the cable with a
  meter before it is plugged in.
- What is the model of the battery of Toml_12953?
