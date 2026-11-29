# Sensors stop working with the CM5

## Problem

The sensors worked with a CM4. With a CM5 they do not work. The setup
uses the HackerGadgets adapter and the HackerGadgets RJ45 Ethernet and
USB 3.0 board.

The sensors are a BMP580 at 0x47 and a DS3231 RTC. Both sit on SDA0 and
SCL0 of the header of the RJ45 board (the user's word). They are on I2C,
not on SPI.

## The device

Read on 2026-10-19 over ssh, nothing changed:

- Raspberry Pi Compute Module 5 Lite Rev 1.0, kernel 6.12.93-v8+,
  Debian 13.
- config.txt: `[all]` has `dtoverlay=bmp580-hwmon`, which puts the BMP580
  on `i2c1`. `[pi4]` has `dtoverlay=i2c-rtc,ds3231`. `[pi5]` has no RTC
  line.
- dmesg: `bmp280 1-0047: failed to read chip id`, then `probe with driver
  bmp280 failed with error -121`. Nothing answers at 0x47 on `i2c1`.
- Live device tree: `i2c1` is RP1 `i2c@74000` with pins
  `rp1_i2c1_2_3` (GPIO2, GPIO3). RP1 `i2c@88000` (`i2c6`, symbol
  `i2c_csi_dsi0`) has pins `rp1_i2c6_38_39` and is `disabled`.

## Cause

SDA0 and SCL0 of the header come from pins 82 and 80 of the module:
module, adapter (SO-DIMM GPIO44, GPIO45), mainboard J4 pins 50 and 52,
expansion card ([aio-v2-expansion-connector.png](../sources/hackergadgets/images/aio-v2-expansion-connector.png),
[mainboard-v5-j4-expansion.png](img/mainboard-v5-j4-expansion.png)).

| | CM4 | CM5 |
|---|---|---|
| pins 82, 80 of the module | BCM2711 GPIO44, GPIO45 (`cm4-datasheet.pdf`) | RP1 GPIO38, GPIO39 (`cm5-datasheet.pdf`) |
| `i2c1` | GPIO44, GPIO45 (`clockworkpi-uconsole-overlay.dts`) | GPIO2, GPIO3 (`clockworkpi-uconsole-cm5-overlay.dts`, fragment 2) |
| bus on pins 82, 80 | `i2c1` | `i2c6`, disabled |

On the CM4 `i2c1` is the bus of the header. On the CM5 `i2c1` moves to
GPIO2 and GPIO3, which go to J3 of the mainboard, not to the expansion
slot. The bus of the header is `i2c6`, and nothing enables it.

## Fix

The paths and install commands below are from the original test notes. The old boot configuration and overlay source are missing from the current workspace.

Not applied on the device by me; the result on the device is not
reported yet.

Files:

- `clockwork-uconsole-linux/files/boot/overlays/bmp580-hwmon.dts`, the overlay. With no parameter
  it puts the BMP580 on `i2c1` (CM4). With `i2c_csi_dsi0` it puts it on
  `i2c_csi_dsi0` (CM5) and turns that bus on. It also adds an `iio-hwmon`
  node, so the temperature shows in hwmon.
- `clockwork-uconsole-linux/files/boot/config.txt`, the config.txt of the device with the fix.
  `bmp580-hwmon` leaves `[all]`; `[pi4]` and `[pi5]` load it each with
  their bus, and the DS3231 the same way.

Install:

```sh
sudo cp /boot/firmware/overlays/bmp580-hwmon.dtbo ~/bmp580-hwmon.dtbo.old
sudo dtc -@ -Wno-unit_address_vs_reg -I dts -O dtb \
    -o /boot/firmware/overlays/bmp580-hwmon.dtbo clockwork-uconsole-linux/files/boot/overlays/bmp580-hwmon.dts
sudo cp clockwork-uconsole-linux/files/boot/config.txt /boot/firmware/config.txt
sudo reboot
```

Check:

```sh
dmesg | grep -E 'bmp280|rtc'      # no error -121; the bus is not 1
cat /sys/bus/iio/devices/iio:device*/name
sensors                           # bmp580_hwmon with temp1
ls /dev/rtc*                      # rtc1 is the DS3231
```

Both overlays set the bus to `okay`, so no `dtparam` is needed. The same
fix made a PCF85063A work on a CM5 ([t17875_286.md](../sources/forum/t17875_286.md)).

### Without a new overlay

The stock overlay `i2c-sensor` knows the BMP580 (`bmp58x`; checked with
`dtoverlay -h i2c-sensor` on the device). It adds no hwmon node:

```ini
[pi5]
dtoverlay=i2c-sensor,bmp58x,addr=0x47,i2c_csi_dsi0
dtoverlay=i2c-rtc,ds3231,i2c_csi_dsi0
```

`addr=0x47` is needed: the default of `bmp58x` is 0x46.

### What hwmon can show

The driver `bmp280` gives the BMP580 two IIO channels: 0 is pressure, 1
is temperature (`bmp580_channels` in `drivers/iio/pressure/bmp280-core.c`,
rpi-6.12.y). `iio-hwmon` takes only voltage, temperature, current, power
and humidity; any other type fails the whole node with -EINVAL
(`drivers/hwmon/iio_hwmon.c`). So `io-channels` names channel 1 only.
The pressure is read from IIO: `in_pressure_input`, in kPa.

### Warnings of dtc

dtc warns `unit_address_vs_reg` on `fragment@2` and `fragment@3`. dtc
knows `__overlay__` but not `__dormant__`, so it checks these two as
plain nodes. The warning is harmless. The kernel builds its overlays with
`-Wno-unit_address_vs_reg` (`scripts/Makefile.dtbs`).

### The RTC

The CM5 has its own RTC, `rtc0`. The DS3231 becomes `rtc1`, and the
system reads `rtc0`. `dtparam=rtc=off` turns off the RTC of the CM5; the
line is in `clockwork-uconsole-linux/files/boot/config.txt`, commented out.

## Other findings

- `vibra-gpio4` drives a vibration motor on GPIO4. On the HackerGadgets
  adapter GPIO4 goes to the RPITX connector. It reaches the mainboard
  only with a 0 Ω resistor soldered ([adapter-cm4-cm5-photo.jpeg](../sources/hackergadgets/images/adapter-cm4-cm5-photo.jpeg)). Not
  checked: the user `ai` has no root.
- SPI is not used. On the CM4 the overlay `clockworkpi-uconsole` makes
  `/dev/spidev4.0` on GPIO6 (MOSI), GPIO7 (SCLK), chip select GPIO4. The
  CM5 overlay makes no SPI device. `/dev/spidev10.0` on the CM5 is the SPI
  of the bootloader EEPROM (`bcm2712-rpi-cm5.dtsi`, `&spi10`).
- `dtparam=spi=on` breaks the panel on the CM5: SPI0 takes GPIO8, the
  panel reset ([t18421_10.md](../sources/forum/t18421_10.md)).
- SPI1 has the same copper path on the CM4 and the CM5: module GPIO18-21,
  17, 16; SO-DIMM GPIO28-31, 41, 40; J4 pins 18-24, 44, 42; header IO18-21,
  IO17, IO16 (`clockwork_Adapter_CM4_Schematic.pdf`,
  [adapter-cm4-radxa-cm5-v1.2-sheet2.jpeg](../sources/hackergadgets/images/adapter-cm4-radxa-cm5-v1.2-sheet2.jpeg)).

## Open questions

- Does the fix work on the device? See "Check" above.
- Was the vibration motor working with the CM5?
