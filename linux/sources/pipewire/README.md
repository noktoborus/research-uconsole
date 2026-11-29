# PipeWire

Files of https://gitlab.freedesktop.org/pipewire/pipewire, tag 1.6.11,
taken on 2026-11-13 from `/-/raw/1.6.11/`. The path in the repository is
dropped.

| file | path | what |
|---|---|---|
| acp.c | spa/plugins/alsa/acp/acp.c | the card of ACP: `add_profiles()`, `report_jack_state()`, `init_jacks()`, `hdmi_eld_changed()` |
| acp.h | spa/plugins/alsa/acp/acp.h | `ACP_PROFILE_HIDDEN`, the events `profile_available`, `props_changed` |
| alsa-mixer.c | spa/plugins/alsa/acp/alsa-mixer.c | `pa_alsa_profile_set_probe()`, `mapping_paths_probe()` (needs the PCM), `pa_alsa_profile_set_drop_unsupported()` |
| alsa-mixer.h | spa/plugins/alsa/acp/alsa-mixer.h | the structures of profiles, mappings, paths, jacks |
| stream.c | src/pipewire/stream.c | `pw_stream_set_control()`, line 2347: reads `values[0]` (line 2366), then the next `id, n_values, values` from the variadic list until `id == 0` (lines 2393-2396) |
| alsa-acp-device.c | spa/plugins/alsa/alsa-acp-device.c | the device of SPA: hidden profiles not in `EnumProfile`; `card_profile_available()` sends `EnumProfile` again |
| alsa-udev.c | spa/plugins/alsa/alsa-udev.c | the monitor of udev: `get_card_nr()` (`SOUND_INITIALIZED`), `process_card()` on `change` and `remove` |
| 90-pipewire-alsa.rules | spa/plugins/alsa/90-pipewire-alsa.rules | quirks on `change` of `card*`: `ACP_IGNORE`, `ACP_PROFILE_SET` by the vendor |
| hdmi-output-0.conf | spa/plugins/alsa/mixer/paths/hdmi-output-0.conf | the path of HDMI: the jacks `HDMI/DP` and `HDMI` |
| pipewire.service.in | src/daemon/systemd/user/pipewire.service.in | the unit of the daemon |
| pipewire-pulse.service.in | src/daemon/systemd/user/pipewire-pulse.service.in | the server of the protocol of PulseAudio: `BindsTo=pipewire.service` |
| 0cfe57f3.diff | https://gitlab.freedesktop.org/pipewire/pipewire/-/commit/0cfe57f3.diff | "Add SOC-style jack names to HDMI audio paths", 2024-03-01 |
