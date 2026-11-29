# The speakers and the headphone jack

## The question

The uConsole has two speakers and a 3.5 mm jack. With headphones in, the
speakers must be silent. How did Rex do it, and how is it done on the
Gentoo image?

## The solution of Rex

From the Raspberry Pi OS of Rex on the NVMe of the uConsole, read on
2026-11-01 (`/etc/systemd/system`, `/usr/local/bin`):

- `clockworkpi-audio-patch.service` runs
  `python3 /usr/local/bin/audio_3.5_patch.py`, a link to
  `audio_3.5_patch-v2.py`. Once a second it reads GPIO10 and sets GPIO11:
  GPIO10 low (no headphones) sets GPIO11 high (the amplifier of the
  speakers on); GPIO10 high (headphones in) sets GPIO11 low. v2 uses
  `RPi.GPIO`; `audio_3.5_patch-v1.py` did the same by `pinctrl` and read
  its text.
- `clockworkpi-audio-shutdown.service`: `ExecStop` runs
  `clockworkpi-audio-shutdown.sh`, `pinctrl set 11 dl`: the amplifier off
  at the shutdown.
- `config.txt` of both images sets `gpio=10=ip,np`; GPIO11 is not set
  there.
- GPIO10 and GPIO11 are known from these scripts only: the notes of the
  hardware ([speaker-hiss.md](../../hardware/notes/speaker-hiss.md) of the hardware) name the
  amplifiers U403, U404 (AW8110) but not their pins.

On the Gentoo image GPIO11 is driven by nothing: the headphones do not
silence the speakers.

## The ways

| way | how | for | against |
| --- | --- | --- | --- |
| a service | python and `libgpiod`, by events of GPIO10; GPIO11 low on stop | the behaviour of Rex, proven; about 20 lines; no kernel | the amplifier is on whenever no headphones are in, the hiss when silent too; a process |
| the kernel and the configuration of the sound | the overlay describes the card: `simple-audio-amplifier` on GPIO11 as an aux device, `hp-det-gpios` on GPIO10, the pins `Speaker` and `Headphones` as switches; ALSA UCM tells PipeWire which device the jack picks | the amplifier is on only while sound plays (DAPM); no process; PipeWire knows the jack | a patch of the kernel and a UCM file; the kernel alone does not silence the speaker on insertion: the switch of the pin comes from PipeWire |

The kernel of 7.3 has what the second way needs: the audio out of RP1
(`sound/soc/raspberrypi/rp1_aout.c`, `raspberrypi,rp1-audio-out`) is an
ASoC component for `simple-audio-card`, with the dummy codec
`linux,spdif-dit` (widget `spdif-out`); `sound/soc/codecs/simple-amplifier.c`
(`simple-audio-amplifier`, GPIO `enable`, widgets `INL`, `INR`, `OUTL`,
`OUTR`); `simple-card-utils.c` makes the jack of `hp-det-gpios` with the
pin `Headphones` (control `Headphones Jack`).

## Decision

The kernel and the configuration of the sound (2026-11-01, the word of the
user):

- a patch of the series `uconsole-7.3`: the overlay
  `clockworkpi-uconsole-cm5` describes the sound card `uConsole` itself:
  RP1 audio out on GPIO12 and 13, the dummy codec, the amplifier on
  GPIO11, the jack on GPIO10 (high: headphones in), the pins `Speaker`
  and `Headphones` with switches. `audremap` (`audremap-pi5` on the CM5)
  stays for the CM4 only;
- `CONFIG_SND_SOC_SIMPLE_AMPLIFIER=m` in `uconsole.config`;
- `config.txt`: `gpio=11=op,dl`, the amplifier off until the driver takes
  it;
- an ALSA UCM of the card `uConsole` in `uconsole-pi-desktop`: the devices
  `Speaker` and `Headphones`, each the other's conflict, `Headphones` with
  the higher priority and `JackControl "Headphones Jack"`. WirePlumber
  takes the device the jack makes available; `Speaker Switch` off then
  powers the amplifier down.

Written 2026-11-01: patch `0009`, `uconsole.config`, `config.txt` of
`uconsole-pi-firmware` (`audremap` moved to `[pi4]`), the UCM in
`uconsole-pi-desktop` (`files/ucm/`). Not run yet.

## Open questions

- Is GPIO10 high with the headphones in? The scripts of Rex say so; not
  seen on the device.
- Does the turned-off amplifier stop the hiss of a low charge?
