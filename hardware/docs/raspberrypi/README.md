# Raspberry Pi

Datasheets of Raspberry Pi. Taken on 2026-10-19.

From https://datasheets.raspberrypi.com: `cm5/cm5-datasheet.pdf`,
`cm4/cm4-datasheet.pdf`, `cm4io/cm4io-datasheet.pdf`,
`cm4io/CM4IO-KiCAD.zip`, `rp1/rp1-peripherals.pdf`.

Documentation, taken on 2026-10-24:

- `overclocking.adoc`: the options of the clocks in `config.txt`, from
  https://github.com/raspberrypi/documentation, commit
  41e24fbd459d47e7db979cd084676c790b60a3de,
  `documentation/asciidoc/computers/config_txt/overclocking.adoc`.
- `rpi-eeprom-2712-release-notes.md`: the release notes of the bootloader
  of the BCM2712, from https://github.com/raspberrypi/rpi-eeprom, commit
  6acb16d8d28deba486eee2e68d5915c3e47668d7,
  `firmware-2712/release-notes.md`.

`text/`: the same PDFs as text, made with
`pdftotext -layout`, for grep: `cm4-datasheet.txt`, `cm5-datasheet.txt`,
`rp1-peripherals.txt`.
