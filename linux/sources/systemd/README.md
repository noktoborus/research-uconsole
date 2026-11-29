# systemd

Files of https://github.com/systemd/systemd, tag v258, taken on
2026-11-13.

| file | path | what |
|---|---|---|
| systemd.device.xml | man/systemd.device.xml | `SYSTEMD_WANTS=`, `SYSTEMD_USER_WANTS=`: acted on only when a device first becomes active, not on a later `change` |
| busctl.xml | man/busctl.xml | the manual of busctl |
| user-system-options.xml | man/user-system-options.xml | `--machine=user@.host` with `--user`: the user bus of that user |
| udev.xml | man/udev.xml | `RUN`: short tasks only; forked processes are killed after the event; no network, no mounts |
| systemd-udevd.service.in | units/systemd-udevd.service.in | the sandbox of udevd, and so of `RUN`: `PrivateMounts=yes`, `RestrictAddressFamilies=AF_UNIX ...`, `MemoryDenyWriteExecute=yes`, `SystemCallFilter=@system-service ...`, the capabilities but `CAP_SYS_TIME`, `CAP_WAKE_ALARM` |
