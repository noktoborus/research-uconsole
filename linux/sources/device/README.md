# Device

Output of commands run on the uConsole, as the user pasted it.

| file | what |
|---|---|
| vclog-sd-gpt-2026-10-26.txt | `sudo vclog -m` after a boot that skipped the SD card with the GPT image of `image.sh` of the builder (written by rpi-imager on Windows) and went on to NVMe; up to the restart of the log |
| sfdisk-sd-gpt-2026-10-26.txt | `sfdisk -d` and LBA 1 of that SD card, the same day |
| hdmi-audio-2026-11-13.txt | the CM5: the control `HDMI Jack`, its events on a plug and an unplug, the HDMI node after `systemctl --user restart wireplumber`, the cards of the nodes, the names `ReserveDevice1.Audio0` to `Audio3` held by WirePlumber; another boot with a USB sound card: the cards renumbered, `RequestRelease` of `Audio1` (the speakers then) paused the browser; `RequestRelease` on the card of `vc4hdmi0` after a plug brought the HDMI node, the music on the speakers went on; `udevadm monitor` of `drm` as the user: `change` with `HOTPLUG=1`, `CONNECTOR=36`; the profiles of the cards in `pw-dump`: `output:hdmi-stereo` only on the card probed with a display; the journal of the package on plugs and unplugs of XG27ACS and Rokid Max: made again on a new display, left alone on an unplug and on the same display again |
| pwvucontrol-crash-2026-11-13.txt | the CM5: pwvucontrol 0.5.3-r1 of `uconsole-crossbuild` crashes with each GSK renderer; WirePlumber 0.5.18 and PipeWire 1.6.9, the libraries of pwvucontrol, the services; no crash with no PipeWire; `wpctl status` works; `coredumpctl` empty; the debug log up to the crash: `pw_stream_set_control` goes on past its first control into garbage; the prompts cut to `$` |
