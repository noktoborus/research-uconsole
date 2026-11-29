# The GPT image does not boot from the SD card

## Question

The image of `image.sh` of the builder (now `steps/2-image/` of the builder) with GPT was written to an SD card
by rpi-imager on Windows. The bootloader of the CM5 skips the card and
boots from NVMe. Why?

## What the bootloader sees

From [vclog-sd-gpt-2026-10-26.txt](../sources/device/vclog-sd-gpt-2026-10-26.txt):

- The card answers: 4 bit, 50 MHz.
- The protective MBR (`type: 0xee`) and the GPT header are read. The
  disk GUID `05aa8aa0…acfd` is the one of the image.
- `Partition walk: 1` is followed at once by `Finished partition walk`,
  and by `Retry SD 1`. No line on FAT follows. For NVMe the same log
  reads the FAT: `rsc 32 fat-sectors 2040 …`.
- The GPT line says `pentry 2016 first 0`.

## What is on the card

From [sfdisk-sd-gpt-2026-10-26.txt](../sources/device/sfdisk-sd-gpt-2026-10-26.txt), the primary GPT
header (LBA 1) against the header of the image file:

| field | offset | card | image |
|---|---|---|---|
| backup LBA | 32 | `0x3a4cfff`, the end of the card | `0xaf27ff`, the end of the image |
| last usable LBA | 48 | `0x3a4cfde` | `0xaf27de` |
| partition entry LBA | 72 | `0x7e0` = 2016 | 2 |

- The partition entries of the image are in LBA 2-33. The header on the
  card points to LBA 2016, where the image has zeros.
- Linux reads the backup at the end of the card: "The primary GPT table
  is corrupt, but the backup appears OK, so that will be used". The
  bootloader reads the primary one only, and finds no partition.
- A second write of the image by rpi-imager on Windows gave the same
  result: parted calls the primary table corrupt (the user).

## Who changes the header

- rpi-imager writes no GPT. Before the write it zeroes the first and the
  last MB of the card, on Windows after `diskpart clean`; it holds the
  first block of the image and writes it last
  (`rpi-imager-downloadthread.cpp`). It reads the GPT
  only to find the FAT partition for its customisation
  (`rpi-imager-devicewrapper.cpp`).
- So Windows, most likely, rewrites the GPT after the write: the image is
  smaller than the card, the backup header is not at the end of the
  disk. Not proven: a write from Linux was not tried.

## Fix

The image stays GPT: `systemd-repart` grows the root on the first boot,
and it takes GPT only (`src/repart/repart.c` of systemd: "Disk %s has
no GPT disk label, not repartitioning."). An MBR image was made on
2026-10-26 and dropped the same day.

The image is written on Linux (`README.md` of the builder, "Image of the SD card").

A card already written on Windows can be fixed on Linux: sfdisk reads
the backup and writes both tables again (the steps:
`README.md` of the builder, "Image of the SD card").

```sh
sudo sfdisk -d /dev/mmcblk0 | sudo sfdisk /dev/mmcblk0
```

## Open questions

- Does rpi-imager on Linux, or `dd`, keep the GPT of the image whole?
- What part of Windows rewrites the GPT, and why the entries go to 2016.
- Does the image written on Linux boot, and does `systemd-repart` grow
  the root on the first boot?
