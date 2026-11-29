# The sound of HDMI after a hotplug

## The question

A display is plugged into HDMI after the boot. The picture comes, but
PipeWire has no output of sound to HDMI. The output comes only after a
restart of PipeWire. The CM4 and the CM5 do the same. Who else saw it,
why, and what fixes it?

## The cause

1. vc4-hdmi does not open its PCM while the display is not HDMI. With no
   display there is no EDID, so `display->is_hdmi` is false, and
   `vc4_hdmi_audio_startup()` returns `-ENOTSUPP`
   (`sources/kernel/code/vc4_hdmi.c`, `vc4_hdmi_audio_can_stream()`).
   The cards `vc4hdmi0` and `vc4hdmi1` are there all the time; only the
   open fails.
2. PipeWire (ACP, the code of PulseAudio) probes the profiles of a card
   once, when the card is added. The open of `hdmi-stereo` fails, so the
   profile is dropped (`sources/github/alsa-ucm-conf-issue442-comments.json`,
   perexg: "PW tries to enumerate all devices when started";
   `sources/web/pipewire-issue5347.json`).
3. On a plug the kernel sets the control `HDMI Jack` and sends an event.
   It does so after it reads the EDID (`sources/kernel/code/vc4_hdmi.c`,
   `snd_soc_card_jack_new(... "HDMI Jack" ...)`;
   `sources/github/firmware-issue2037-comments.json`, 6by9). PipeWire
   does not act on it: the profile and its path, with the jack, were
   dropped at the probe, so no code watches the jack and no node comes
   (see below).
4. A restart of WirePlumber adds the card again. The probe runs again,
   now with the display, and `hdmi-stereo` is made.

The kernel is the same on the CM4 and the CM5, so both fail the same way.

PipeWire hears udev, but a plug gives it nothing to act on:

- the card `vc4hdmiN` is there from the boot; a plug adds no card;
- the event of a plug is of `drm`, on the card of the GPU
  (`sources/device/hdmi-audio-2026-11-13.txt`); the monitor of PipeWire
  listens to the subsystem `sound` only
  (`udev_monitor_filter_add_match_subsystem_devtype(..., "sound", NULL)`,
  `sources/pipewire/alsa-udev.c`); a plug sends no event of `sound`;
- even a `change` of `sound` does not probe a card that is already there:
  `process_card()` adds a card only if it is not yet emitted; it is
  probed again only after `remove`;
- the jack is a control of ALSA, not an event of udev; ACP watches only
  the jacks of the paths it kept, and the path of HDMI was dropped.

Once the card was probed with a display in, later plugs work with no
restart. The probe runs only when the card is added; the profiles it
finds are not dropped after it. So `hdmi-stereo`, its path and its jack
stay. Then a plug or an unplug only changes the state of the port:
`report_jack_state()` sets the port available or not, and the profile
with it (`sources/pipewire/acp.c`); the device sends `EnumProfile`
again (`sources/pipewire/alsa-acp-device.c`, `card_profile_available()`);
WirePlumber chooses the profile again
(`sources/wireplumber/select-profile.lua`). The PCM is opened only when
the node runs, with the display in. This lasts until the card is added
again with no display: a boot, a restart of WirePlumber, or a
`RequestRelease` with no display. Seen on the CM5
(`sources/device/hdmi-audio-2026-11-13.txt`) and in PipeWire issue 5347
("subsequent hotplug/unplug events work perfectly",
`sources/web/pipewire-issue5347.json`).

## On the uConsole

From `sources/device/hdmi-audio-2026-11-13.txt` (the CM5):

- the control `HDMI Jack` is there: the kernel has the jack;
- `alsactl monitor` shows an event of `HDMI Jack` on `hw:1` at a plug and
  at an unplug;
- after `systemctl --user restart wireplumber`, with the display in, the
  node `alsa_output.platform-107c701400.hdmi.hdmi-stereo` is there: the
  restart of WirePlumber alone is enough; PipeWire need not restart;
- the node has `"api.alsa.pcm.card": 1`, the number of its card in that
  boot; the numbers change between boots (see "The card made again by
  WirePlumber itself").

## PipeWire and WirePlumber

- PipeWire is the daemon of the graph: nodes, ports, links, and the
  buffers that run on them. On its start it loads modules with
  factories of objects and does nothing more
  (`sources/wireplumber/understanding_session_management.rst`).
- WirePlumber is the session manager, a client of PipeWire. It loads the
  monitors, finds the devices, chooses the profile, the route and the
  default output, links the streams to the outputs, and keeps the state
  in `~/.local/state/wireplumber` (the same file).
- The monitor of ALSA runs in WirePlumber: `SpaDevice("api.alsa.enum.udev")`;
  a card is a `SpaDevice()` there; its nodes are made in PipeWire by
  `Node("adapter")` (`sources/wireplumber/alsa.lua`). ACP, and so the
  probe of the profiles, runs in the process of WirePlumber.
- `wireplumber.service` and `pipewire-pulse.service` have
  `BindsTo=pipewire.service` (`sources/wireplumber/wireplumber.service.in`,
  `sources/pipewire/pipewire-pulse.service.in`): a restart of PipeWire
  restarts them too.

A restart of WirePlumber while sound plays, by the design (not tried
with sound): its devices, their nodes and the links it made go away; the
streams of the programs stay, as they are clients of PipeWire, but are
linked to nothing, so a pause. The new WirePlumber finds the cards again,
probes them again, makes the nodes, sets the default output and the
volume from its state, and links the streams again. Bluetooth takes
longer: the transport is taken again. Tried on the CM5: the HDMI node
comes back after it (`sources/device/hdmi-audio-2026-11-13.txt`).

A restart of PipeWire, by the design (not tried): each client loses its
socket, `pipewire-pulse` and WirePlumber restart too, each stream is
lost. Many programs of the protocol of PulseAudio connect again by
themselves, with a pause; some stop or must be started again; clients of
JACK end; a share of the screen or the camera by the portal stops.

So for the HDMI card a restart of WirePlumber is enough: the probe is in
it.

## The card made again by WirePlumber itself

WirePlumber has no command to probe a card again (`wpctl` has none). But
it holds each card by the D-Bus protocol of device reservation, and gives
it up and takes it again on request:

- for each card WirePlumber owns `org.freedesktop.ReserveDevice1.AudioN`
  on the bus of the user, with the priority -20
  (`sources/wireplumber/alsa.lua`, `applyDefaultDeviceProperties()`,
  `prepareDevice()`; only with the feature `monitor.alsa.reserve-device`);
- `RequestRelease(i priority)` on it: below -20 it is refused; else the
  signal `release-requested` (`sources/wireplumber/reserve-device.c`);
- `release-requested`: `store_managed_object(id, nil)` drops the device of
  the card with its nodes, then `release` gives up the name
  (`alsa.lua`);
- the name is gone: the state is `available`, and WirePlumber at once
  takes the name again (`acquire`); `acquired` runs `createDevice()`
  with the same properties: a new card of ACP, a new probe (`alsa.lua`,
  `reserve-device.c`, `on_name_vanished()`).

So one call of the user, with no root, makes one card again:

```sh
busctl --user call org.freedesktop.ReserveDevice1.Audio1 \
    /org/freedesktop/ReserveDevice1/Audio1 \
    org.freedesktop.ReserveDevice1 RequestRelease i 0
```

This is the way JACK takes a card from PulseAudio or PipeWire.

Tried on the CM5 (`sources/device/hdmi-audio-2026-11-13.txt`):

- WirePlumber holds `Audio0` to `Audio3`;
- on a boot with a USB sound card the cards were renumbered: card 0 the
  USB card, 1 `uConsole` (the speakers), 2 `vc4hdmi0`, 3 `vc4hdmi1`. In
  the boot before, `vc4hdmi0` was card 1;
- `RequestRelease` on `Audio1`, with no display, made the card of the
  speakers again: the stream of the browser on it lost its output, and
  the browser paused. WirePlumber logged "Object activation aborted:
  proxy destroyed". So the call works, and acts on that card only.

The number of the card is never fixed: take it from the event of
`HDMI Jack` (`hw:N`), or find the card by its id, `vc4hdmi0` in
`/sys/class/sound/cardN/id`.

The call on the HDMI card, after a plug that follows a boot with no
display, brings `Built-in Audio Digital Stereo (HDMI)`, and the music
on the speakers goes on with no pause
(`sources/device/hdmi-audio-2026-11-13.txt`). The package that does it
on each plug is in "Decision".

`busctl --user list | grep ReserveDevice1` shows the names.

Which users: each WirePlumber holds `AudioN` only for a card it may open:
`check_access()` wants read and write on `/dev/snd/controlCN` and
`pcmCN*` (`sources/pipewire/alsa-udev.c`). The user of the active seat
has them by the ACL of `uaccess` (`sources/udev/73-seat-late.rules.in`);
a member of the group `audio` has them always, so his WirePlumber holds
the card even when his seat is not active (the group of `/dev/snd` is
not checked on the device). So the call goes to the bus of each user;
where WirePlumber does not hold `AudioN`, it finds no owner and does
nothing. A user that becomes active gets the card when the ACL changes
(inotify, `check_access()`), and WirePlumber probes it then: with a
display in, the output comes; with none, the next plug calls again.

## What others found

| where | what | state |
|---|---|---|
| PipeWire issue 5347 (`sources/web/pipewire-issue5347.json`) | the same on a CM5 and a Pi 4/5, kernel 6.18.34, PipeWire 1.4.2; the cause as above; asks PipeWire to probe again on a jack event | open, no fix (2026-11-13) |
| raspberrypi/firmware issue 2037 (`sources/github/firmware-issue2037*.json`) | the same in GNOME on Ubuntu and on Raspberry Pi OS; 6by9 shows the kernel reports the jack; a patch of vc4 lets the PCM open and prepare with no display, its author says it works well | open; the patch is not in any kernel |
| alsa-ucm-conf issue 442 (`sources/github/alsa-ucm-conf-issue442*.json`) | the same on a Qualcomm SoC; perexg: some drivers return an error instead of a dummy device, the probe of PipeWire is static | closed with no fix |
| forum.raspberrypi.com t=343523 | a Pi 4: picture but no sound after a plug; a restart of PulseAudio helps | |
| forum.clockworkpi.com t/11158 (`sources/forum/t11158.md`) | uConsole: HDMI sound only when booted with the display; `hdmi_force_hotplug=1` does not help | |
| forum.raspberrypi.com t=368491, t=370301 | a Pi 5 with a projector; `vc4.force_hotplug=1`, `video=HDMI-A-1:D` | for the picture; not for the sound |

The thread of forum.clockworkpi.com is kept. The pages of
forums.raspberrypi.com are not: the site sends 403 to a script
(2026-11-13); what they said is from the search only.

## What is done upstream

- The kernel: the jack of vc4 HDMI, by David Turner, was merged to
  drm-misc-next on 2025-03-25 (`sources/web/lkml-vc4-hdmi-jack-v4-merged.html`).
  In mainline it is commit `2f9d51740cc3`, first in 6.16. The rpi-6.12.y
  branch has it too. The kernel 7.3 of the uConsole has it.
- PipeWire 1.1 (commit `0cfe57f3`, 2024-03, `sources/pipewire/0cfe57f3.diff`,
  `sources/pipewire/hdmi-output-0.conf`) knows the jack named `HDMI`
  without `,pcm=N` in the paths of HDMI, so it sees `HDMI Jack` of vc4.
- PipeWire master, merge requests 2922, 2924, 3039, 3072 (July to
  October 2026): a profile that fails the probe is hidden, not dropped,
  and the HDMI profiles are checked again when the ELD changes
  (`sources/web/pipewire-mr2922.json`, `sources/web/pipewire-2a7bd1ae.diff`).
  Not in a release up to 1.6.11. For vc4 it does not help, by a reading
  of the code: the check runs on a change event of the ELD control and
  reads `/proc/asound/cardN/eld#*`; those files are of HDA only, and
  `hdmi-codec` of ASoC sends no change event of its ELD
  (`sources/kernel/code/hdmi-codec.c`). Not tried.

## Why PipeWire has no fix

What the developers said:

- PulseAudio issue 708, "Invalid HDMI profiles after hotplug", open since
  2019 (`sources/web/pulseaudio-issue708*.json`). jprvita tried to probe
  the profile set again when an HDMI jack comes, and it "led to crashes
  all around". tanuk: rebuild the profile set on a change of the HDMI
  jack, "the best solution", but profiles added to and removed from a
  card at run time "hasn't been possible before". jprvita: it needs "some
  major refactor", as the code takes the profiles as made before the card
  is linked and never removed. Nothing was done after 2019. ACP of
  PipeWire is this code.
- PipeWire merge request 2922 (`sources/web/pipewire-mr2922-discussions.json`,
  July 2026). wtaymans asked if the PCM must be opened to read the ELD.
  arun: the first probe opens the PCM; "Once that is done, we don't want
  to reprobe". julian took the ELD from `/proc`, then (merge request
  2924) from the mixer.
- alsa-ucm-conf issue 442: perexg puts it on the drivers: they return an
  error in place of a dummy device with no cable.
- raspberrypi/firmware issue 2037: Raspberry Pi says its kernel reports the
  jack right; popcornmix does not take questions of GNOME on Ubuntu.
- PipeWire issue 5347: one comment, no label, no one assigned (the
  comment is not readable with no login).

Why, from that:

- the probe at start is the design of PulseAudio; profiles that change at
  run time need a refactor that no one did;
- each side points to another: ALSA to the driver, Raspberry Pi to
  PipeWire, PipeWire waits;
- most machines do not see it: HDA opens its PCM with no display, so its
  HDMI profiles are always there and only the jack changes. It is SoC
  drivers of ASoC that fail the open: vc4, Qualcomm;
- the developers do not want the PCM opened again at run time; the work
  of 2026 checks the ELD instead.

So the patch of ACP should not open the PCM on a jack event. On `HDMI
Jack` on, read the ELD control of the card by the mixer (vc4 has one,
iface PCM, `ELD`), as merge request 2924 does, and mark the profile
supported by its channels.

## The ways

| way | for | against |
|---|---|---|
| `systemctl --user restart wireplumber` by hand | works (tried) | by hand; the streams stop for a moment |
| a service of the user: on `HDMI Jack` on, with no node of its card, restart WirePlumber | works with no root; no udev rule to reach the session of the user | a workaround; a restart breaks the streams for a moment; put off to `plans` |
| a rule of udev on `drm` `change`, a script restarts WirePlumber of the user | the advice of the forums | runs as root; a restart breaks all the streams. The forums say the event may come before the state of the connector; on vc4 the jack and the EDID are set before DRM sends it (`sources/kernel/code/vc4_hdmi.c`) |
| a process of each user that waits for events: `alsactl monitor` (the control `HDMI Jack`) or `udevadm monitor --udev --subsystem-match=drm` | no root; both seen on the device (`sources/device/hdmi-audio-2026-11-13.txt`) | a process for each user all the time; replaced by the rule of udev of the package |
| a rule of udev whose `RUN` calls `busctl` on the bus of each user as that user (`setpriv --reuid`) | no unit | a change of the user in the sandbox of udevd, not tried; replaced by `systemctl --user --machine=USER@` |
| `ENV{SYSTEMD_USER_WANTS}` in the rule | the way of systemd to start a unit from udev | does not act on a `change`, only when a device first becomes active (`sources/systemd/systemd.device.xml`) |
| the patch of vc4 of firmware issue 2037: open the PCM with no display (see below) | the cause at the kernel; then the jack does the rest | not taken upstream; gaps in it; not in the series, by the word of the user |
| `vc4.force_hotplug=1`, `video=HDMI-A-1:D`, `hdmi_force_hotplug=1` | | dropped: the events of a plug of the display are lost (the word of the user, 2026-11-13); no EDID at the boot, `is_hdmi` stays false; it breaks the modes |
| a patch of ACP: on a jack event, probe the hidden profiles of the card again (as merge request 2922 does on the ELD) | the right fix; a user patch of Gentoo | to be written; the request of PipeWire issue 5347 |
| `RequestRelease` of `org.freedesktop.ReserveDevice1.AudioN` on the bus of the user: WirePlumber drops the card and makes it again | no root; one card only; tried: the HDMI node comes, the speakers play on | a workaround; the number of the card must be found each time; used: `media-video/raspberry-pi-wireplumber-hdmi` |
| udev events `remove` then `change` for the card of HDMI only (`udevadm trigger`, a service of root) | PipeWire adds the card again and probes it (`alsa-udev.c` of 1.6.11, `process_card()`); the other cards go on | not tried; `change`, not `add`: `SOUND_INITIALIZED` comes only on `change` (`sources/udev/78-sound-card.rules`); systemd, alsa-restore, `uaccess` do not act on `card*` (`sources/udev/`); put off to `plans` |
| a static ALSA node (`api.alsa.pcm.sink`, `hw:vc4hdmi0`) in the configuration, past ACP | no probe to fail | not tried; no jack, no ELD; an output with nowhere to play |
| PulseAudio in place of PipeWire | | dropped: only PipeWire is used (the word of the user, 2026-11-13); its probe is the same, once |

## The card of HDMI made again by udev

The workaround itself is in branch `plans`, `hdmi-audio-hotplug.md`.
What was found for it:

- `udevadm trigger --action=X /sys/class/sound/cardN` writes X to the
  `uevent` of the card; the kernel sends an event for the card only, not
  for `controlC*` or `pcmC*`. The driver, the card and `/dev/snd/*` stay.
- PipeWire takes `add` and `change` the same (`process_card()`,
  `ACTION_CHANGE`), and `remove` drops the card
  (`sources/pipewire/alsa-udev.c`). It drops an event with no
  `SOUND_INITIALIZED` (`get_card_nr()`).
- `SOUND_INITIALIZED` is set only on `change` of `card*`; at a real plug
  the `add` of `controlCN` writes that `change`
  (`sources/udev/78-sound-card.rules`). So `remove` then `add` leaves the
  card with no `SOUND_INITIALIZED`: PipeWire drops the `add`, and the
  card is gone from PipeWire up to the next `change`. Only `remove`
  then `change` works.
- On `remove` udevd reads the database first, so the event has
  `SOUND_INITIALIZED`; then it deletes the database and the tags of the
  card. The card has no node in `/dev`
  (`sources/udev/udev-event.c`, `event_execute_rules_on_remove()`).
  Between `remove` and `change` the card has no database.
- Others do not act on `card*`: systemd tags `controlC*` only
  (`sources/udev/99-systemd.rules.in`); alsa-restore runs on `add` of
  `controlC*` only (`sources/udev/90-alsa-restore.rules.in`); `uaccess`
  is for a device with a node (`sources/udev/73-seat-late.rules.in`).
  `sources/pipewire/90-pipewire-alsa.rules` sets the same properties
  again on `change`.
- Each WirePlumber that runs (of each user) makes the card again.
- PipeWire also watches `/dev/snd` by inotify: `IN_ATTRIB` on
  `controlCN` runs `check_access()` (`sources/pipewire/alsa-udev.c`). An
  ACL taken from the user and given back drops the card and adds it
  again, with no udev. Not tried.

Not known: a `change` right after `remove` may meet the old device of
WirePlumber, of the same name, not yet gone; a pause is safer.

## The patch of vc4 of firmware issue 2037

The file is `sources/github/firmware-issue2037-vc4-audio-without-sink.patch`.
It has a subject but no author and no date. It applies to the
`vc4_hdmi.c` of rpi 7.3 (`sources/kernel/code/vc4_hdmi.c`): each place it
changes is there once. It is not in the series of the kernel (the word of
the user, 2026-11-13).

What it does, with no HDMI display:

- `vc4_hdmi_audio_startup()` returns 0 in place of `-ENOTSUPP`. It does
  not touch the hardware and leaves `audio.streaming` false;
- `vc4_hdmi_audio_prepare()` returns 0 in place of `-EINVAL`. It does not
  program the MAI;
- `vc4_hdmi_audio_shutdown()` touches no register when `audio.streaming`
  is false.

So the probe of PipeWire opens the PCM, and `hdmi-stereo` stays. When the
display comes, the jack makes the port available.

What can be wrong with it, by a reading of `sources/kernel/code/`
(`vc4_hdmi.c`, `hdmi-codec.c`, `pcm_drm_eld.c`, `pcm_lib.c`,
`vc4_hdmi_regs.h`); not
tried:

1. It reaches its aim, for stereo only. With no display the ELD is
   empty; `snd_pcm_hw_constraint_eld()` then leaves 1 or 2 channels at
   32, 44.1, 48 kHz. `hdmi-stereo` passes the probe; the surround profiles
   do not, and do not come after a plug of a receiver of 5.1.
2. A stream played with no display. `prepare` returns 0 and programs
   nothing; there is no trigger callback to stop it, so the DMA of the
   PCM starts on a MAI that is off, in a block that may be runtime
   suspended. No DREQ, no period: ALSA waits, and after its timeout
   returns `-EIO` ("DMA or IRQ trouble?"). In PipeWire the node stalls;
   if it drives the graph, the streams it drives stall too. A read by DMA
   from a block with its clocks off may also hang the bus: not known for
   the BCM2711 and BCM2712. Before, the open failed at once.
3. Plugged while the PCM is open. `startup` ran with no display, so
   `audio.streaming` is false, the MAI was not reset and
   `phy_rng_enable()` did not run. After the plug, `prepare` programs the
   MAI (on a new prepare or an xrun) and the sound may or may not come;
   at the close `shutdown` skips the stop of the MAI and of the
   infoframe. PipeWire closes an idle PCM, so this may be rare.
4. DVI. `is_hdmi` is false for DVI too; the jack turns on for it. Before,
   the PCM did not open, the profile was dropped. Now `hdmi-stereo` is
   there and its port is available: WirePlumber may choose an output
   that plays nowhere.
5. An output with no display. The profile is there all the time; the
   jack marks its port unavailable. WirePlumber should not choose it,
   but if it does (a saved choice), the sound goes to point 2.
6. The meaning of the driver. The comment of vc4 says "treat the codec
   DAI as missing" in DVI mode; the patch takes that away in all places.
7. Upstream. The file has no author and no `Signed-off-by`, so it
   cannot be sent as it is. Raspberry Pi did not answer on it in issue
   2037.

Not of the patch, but near it: `startup` and `shutdown` write registers
with no `pm_runtime` get, and `vc4_hdmi_write()` warns when the block is
suspended. With a display in but its output off, `is_hdmi` stays true
and the block may be off. This is in the driver as it is.

## ELD

ELD (EDID-Like Data) is the part of the EDID of a display on sound, in a
form of the Intel HD Audio specification. DRM makes it from the EDID; the
driver of the sound gives it out. In it: the version, HDMI or DP, the
delay of the sound, the maker, the model and the name of the display, the
places of the speakers, and the Short Audio Descriptors (SAD): format,
channels, rates, bits. With no audio block of CEA-861 in the EDID (DVI,
or a display with no sound) the ELD is empty.

On vc4 the ELD is the ALSA control `ELD`, iface PCM, 128 bytes
(`sources/kernel/code/hdmi-codec.c`). It sends no event when it changes:
`hdmi-codec.c` has no `snd_ctl_notify()`. Read it by
`amixer -c N cget iface=PCM,name=ELD`, N the card of `vc4hdmi0`. On the
CM5 it is full when the unit of the package runs after a plug: the
script reads the names `XG27ACS` and `Rokid Max` from it
(`sources/device/hdmi-audio-2026-11-13.txt`).

The ELD of a Dell U2718Q on a Pi, from 6by9
(`sources/github/firmware-issue2037-comments.json`), read by hand:

```
10 00 08 00   ELD version 2, the base block 32 bytes
6b            CEA-861 version 3, the name 11 bytes
10            1 SAD, HDMI
01            speakers: FL/FR
...
10 ac ea a0   maker Dell, product 0xa0ea
44 45 4c 4c 20 55 32 37 31 38 51   "DELL U2718Q"
09 1f 07      SAD: LPCM, 2 channels, 32 to 96 kHz, 16/20/24 bits
```

Can it be made up?

- the kernel: `drm.edid_firmware=HDMI-A-1:edid/<file>.bin` gives an EDID,
  and so an ELD; but with no display the connector is off, the EDID is
  not read, `is_hdmi` stays false, the PCM does not open. It needs a
  forced connector, which is dropped; and with a real display it takes
  its place;
- ALSA: the control `ELD` of the kernel is read only; a control of the
  user changes nothing, as the kernel refuses the open of the PCM, not
  the ELD;
- the patch of ACP: the real ELD is there. A jack alone would say stereo
  (an HDMI sink with sound must take 2 channels of LPCM at 32, 44.1,
  48 kHz), but the jack turns on for a DVI display too. An empty ELD
  tells DVI; the SAD tell the channels.

So it is not made up: the patch reads the real one.

## The patch of ACP

### PipeWire in Gentoo

`media-video/pipewire` of gentoo/gentoo, commit `0ebe3aca`, 2026-11-13
(`sources/github/gentoo-pipewire-*.ebuild`):

| ebuild | KEYWORDS of arm64 | source |
|---|---|---|
| 1.6.8 | `arm64` | tag 1.6.8 |
| 1.6.9 | `arm64` | tag 1.6.9 |
| 1.6.9-r1 | `~arm64` | 1.6.9; `selinux? ( sec-policy/selinux-pipewire )` |
| 1.6.11 | `~arm64` | tag 1.6.11 (2026-10-29); gstreamer 1.22 at least |
| 1.6.9999 | none (live) | branch `1.6` |
| 9999 | none (live) | master, version 1.7.0 |

The builder takes `arm64` only (`etc/portage/make.conf/cm5.conf`), and
`package.accept_keywords` names no pipewire: it builds 1.6.9.

### What ACP of 1.6.11 does with HDMI

From `sources/pipewire/alsa-mixer.c` and `sources/pipewire/acp.c` (1.6.11):

- `pa_alsa_profile_set_probe()` opens the PCM of each mapping
  (`mapping_open_pcm()`); a failure sets `p->supported = false`;
- the paths of a mapping, and with them its jacks, are probed only for a
  profile that is supported (`mapping_paths_probe()`); it needs the open
  PCM to find the mixer (`pa_alsa_open_mixer_for_pcm()`);
- `pa_alsa_profile_set_drop_unsupported()` frees the unsupported profiles
  and mappings; `paths_drop_unused()` frees `hdmi-output-0`;
- `init_jacks()` (`acp.c`) watches the jacks of the paths that are left.

So with no display ACP does not watch `HDMI Jack` at all: the event of a
plug reaches no code.

`sources/pipewire/acp.h` has `ACP_PROFILE_HIDDEN`, and
`sources/pipewire/alsa-acp-device.c` skips a hidden profile in
`EnumProfile`. The event `profile_available` makes the device send
`EnumProfile` again (`card_profile_available()`). WirePlumber 0.5 chooses
a profile again on `device-params-changed` of `EnumProfile`
(`sources/wireplumber/select-profile.lua`).

### The change

1. `pa_alsa_profile_set_probe()`: an output mapping of HDMI (`hdmi:%f`)
   that does not open is kept as waiting. Its profile is not supported,
   but it is not dropped, and the mapping is not cached as broken.
2. The paths of a waiting mapping are probed with the mixer of the card
   (`pa_alsa_open_mixer()` by the index of the card), not of the PCM. So
   `hdmi-output-0` and its jack `HDMI` are known. The device of the ELD
   is not known with no PCM (`mapping_query_hw_device()`); vc4 has one
   PCM, device 0.
3. `add_profiles()`: a waiting profile is `ACP_PROFILE_HIDDEN`, its
   availability no. Its ports are made, so `init_jacks()` watches
   `HDMI Jack`.
4. `report_jack_state()`: a jack of a waiting profile turns on. Read the
   ELD control by the mixer, not the PCM (see "Why PipeWire has no fix").
   If the ELD is valid and has the channels of the mapping: the profile
   is supported, not hidden, its availability from its ports. Emit
   `profile_available`. Else it stays waiting until the next plug.
5. An unplug changes nothing new: the profile stays, the jack makes the
   port unavailable, as after a boot with the display in.

About 100 to 150 lines in `acp.c`, `alsa-mixer.c`, `alsa-mixer.h`. Not
written yet.

Master already keeps an unsupported profile hidden (commit `2a7bd1ae`,
merge request 2922), and checks it by the ELD of the mixer (merge
request 2924). On master the change is points 2 to 4 only: the jack is
the trigger, since the ELD control of vc4 sends no event. That is the
form for PipeWire issue 5347.

What can break:

- the ELD may not be ready at the jack event: the kernel reports the
  jack after it reads the EDID (`sources/kernel/code/vc4_hdmi.c`), so it
  should be; if not, a retry by a timer;
- the profile is marked supported with no open of the PCM: the formats
  and rates are learned only when the node opens it;
- a DVI display: no audio in the ELD, the profile stays hidden. That is
  right; the PCM would not open either (`is_hdmi` false);
- WirePlumber keeps the profile it saved in `~/.local/state/wireplumber`;
  a saved `off` would keep HDMI off. To test.

### Where it goes

- for the device: a patch of 1.6.9 (the version the builder takes), and
  it must apply to 1.6.11 too;
- for upstream: the form for master, in PipeWire issue 5347 or a merge
  request;
- the place in this repository is not chosen: a copy of the ebuild with
  the patch in `files/`, or `/etc/portage/patches` of the builder.

## Decision

The word of the user, 2026-11-13:

- only PipeWire; PulseAudio is dropped;
- a forced hotplug is dropped: the events of a plug of the display are
  lost;
- the patch of vc4 is not put in the series of the kernel;
- the card made again by WirePlumber (`ReserveDevice1`) is used: the
  package `media-video/raspberry-pi-wireplumber-hdmi`;
- it is asked of each user whose WirePlumber holds the card, not of the
  active seat only;
- the restart of WirePlumber and the card made again by udev stay in
  branch `plans`, `hdmi-audio-hotplug.md`;
- the patch of ACP is the real fix; not started.

How the package works:

- a rule of udev on `change` of `drm` with `HOTPLUG=1` runs
  `/usr/libexec/raspberry-pi-wireplumber-hdmi-udev` as root. A user gets
  the event with no root too (`sources/device/hdmi-audio-2026-11-13.txt`),
  but a rule needs no process that waits. There are no rules of udev of
  a user: udevd reads the directories of the system only
  (`sources/systemd/udev.xml`, "Rules Files");
- `SYSTEMD_USER_WANTS` is not used: systemd acts on it only when a
  device first becomes active, not on a `change`
  (`sources/systemd/systemd.device.xml`);
- the script of root, for each user whose manager runs
  (`/run/user/UID/systemd/private`), runs
  `systemctl --user --machine=USER@ --no-block start
  raspberry-pi-wireplumber-hdmi.service`. A connection to the manager of
  a user from root is the way of systemd (`--machine=user@.host`,
  `sources/systemd/user-system-options.xml`); no change of the user by
  `setpriv`, and `--no-block` keeps the work out of `RUN`, which may run
  only short tasks and has its processes killed after the event
  (`sources/systemd/udev.xml`);
- the user unit is a oneshot with no `[Install]` and no preset; its
  script, in Python, looks at each `vc4hdmi` card with `HDMI Jack` on,
  reads its ELD (`amixer ... cget iface=PCM,name=ELD`) and the profiles
  of its device in `pw-dump`, and calls `RequestRelease` when the
  profiles may not fit the display in now:
  - ELD with sound, no profile `output:hdmi*`: probe;
  - empty ELD (DVI, a display with no sound), an HDMI profile: probe, so
    the profile goes; with no profile: nothing;
  - ELD with sound, an HDMI profile: probe if the ELD is not the one kept
    at the last probe made by the script, or none is kept.

  The ELD is kept in `$XDG_RUNTIME_DIR/raspberry-pi-wireplumber-hdmi/cardN`,
  so it goes at the logout. With none kept, the first plug after a login
  probes once more than needed; nothing plays on HDMI then. The reply
  goes to the journal of the user
  (`journalctl --user -u raspberry-pi-wireplumber-hdmi`);
- why the ELD: the profiles fit the display of the probe. A card probed
  with a receiver of 7.1 keeps `output:hdmi-surround71`; with a display
  of two channels the ELD limits `hw_params` to 2 channels
  (`sources/kernel/code/pcm_drm_eld.c`), and the profile WirePlumber
  takes does not open. A card probed with a display with sound keeps
  `output:hdmi-stereo` for a DVI display, whose PCM does not open
  (`is_hdmi`, `sources/kernel/code/vc4_hdmi.c`). ACP of 1.6 does not see
  a change of the ELD of vc4: its control sends no event
  (`sources/kernel/code/hdmi-codec.c`). Not seen on the device;
- the profile is checked, not the node: after an unplug WirePlumber may
  set the profile `off`, so there is no node while the HDMI profile is
  still there, and WirePlumber turns it on by the jack. On the CM5 the
  card made again with a display has `output:hdmi-stereo`, a card with
  no display has `off` and `pro-audio` only, and `api.alsa.card` is a
  number (`sources/device/hdmi-audio-2026-11-13.txt`); the script
  compares it as text, should it become a string;
- a card with no display is not made again: it keeps its profile, so
  after the first plug the next plugs of the same display need no call;
- no wait after the event: vc4 sets the jack and the EDID before DRM
  sends the event (`sources/kernel/code/vc4_hdmi.c`);
- tried on the CM5 on 2026-11-14 (`sources/device/hdmi-audio-2026-11-13.txt`):
  the unit runs on each plug and unplug, so the rule and
  `systemctl --user --machine=USER@` work from udevd; the ELD is full
  when it runs (`XG27ACS`, `Rokid Max`); a new display makes the card
  again, an unplug leaves it, the same display again finds the
  profiles fit; set as the default (`wpctl set-default`), the HDMI
  output plays;
- on an unplug of the display the player (the browser) pauses, and on
  resume the sound comes from the speakers; the same on an unplug of
  the headphones, a card the package does not touch (the user,
  2026-11-14, `sources/device/hdmi-audio-2026-11-13.txt`). So
  WirePlumber moves the stream to the speakers, and the pause is of the
  player, as when the card of the speakers was made again; the package
  does nothing on an unplug ("no display");
- HPD (hot plug detect) is the line of the HDMI connector by which the
  display tells it is in. A display that drops it (off, a change of
  input, some in standby) is an unplug for the kernel: the jack is off,
  the card is left alone and keeps its profile. A sleep of the output by
  the host (DPMS, `output * power off` of sway) keeps HPD up: no event.
  The pins and the ways of displays are from the HDMI standard and
  common knowledge, not from a kept source;
- the packages: the rule, the scripts and the unit are
  `repo-uconsole/media-video/raspberry-pi-wireplumber-hdmi/` of the builder,
  in the set `@uconsole-full`.

## Open questions

- The patch of ACP: the place in this repository; the saved profile of
  WirePlumber.
- The CM4: not checked that it has `HDMI Jack` with the kernel 7.3.
- A word in PipeWire issue 5347.
- The card made again by udev: not tried on the device (the test is in
  branch `plans`).
- A restart of WirePlumber and of PipeWire while sound plays: what the
  programs do is from the design, not seen.
- The package `raspberry-pi-wireplumber-hdmi`, not yet tried: a boot with
  the display, a USB sound card, a standby of the display, two users, a
  display with no sound or DVI, a receiver of 5.1 or 7.1; that
  WirePlumber gives the sound back to HDMI by itself on a new plug.
- The rights of `/dev/snd` (the group `audio`) on the device: who else
  holds the card.
