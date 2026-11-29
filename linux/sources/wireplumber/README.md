# WirePlumber

Files of https://gitlab.freedesktop.org/pipewire/wireplumber, tag 0.5.13,
taken on 2026-11-13 from `/-/raw/0.5.13/`.

| file | path | what |
|---|---|---|
| select-profile.lua | src/scripts/device/select-profile.lua | a profile is chosen again on `device-added` and on `device-params-changed` of `EnumProfile` |
| alsa.lua | src/scripts/monitors/alsa.lua | the monitor of ALSA: `SpaDevice("api.alsa.enum.udev")` in WirePlumber, a device by `SpaDevice()`, a node by `Node("adapter")` |
| reserve-device.c | modules/module-reserve-device/reserve-device.c | the D-Bus `org.freedesktop.ReserveDevice1`: `RequestRelease(i priority)` is refused below the priority of WirePlumber, else `release-requested` |
| understanding_session_management.rst | docs/rst/design/understanding_session_management.rst | what a session manager does: the monitors are SPA plugins of PipeWire loaded by WirePlumber |
| wireplumber.service.in | src/systemd/user/wireplumber.service.in | `BindsTo=pipewire.service`, `Restart=on-failure` |
