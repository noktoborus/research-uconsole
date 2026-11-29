# udev

Rules of udev and code of udevd that act on a sound card. Taken on
2026-11-13.

| file | origin | what |
|---|---|---|
| 78-sound-card.rules | systemd, tag v258, `rules.d/` | `SOUND_INITIALIZED` is set only on `change` of `card*`; an `add` of `controlC*` writes `change` to the card |
| 99-systemd.rules.in | systemd, tag v258, `rules.d/` | `TAG+="systemd"` and `sound.target` on `controlC*`, not on `card*` |
| 73-seat-late.rules.in | systemd, tag v258, `rules.d/` | `uaccess` only for a device with a node (`MAJOR`); skipped on `remove` |
| udev-event.c | systemd, tag v258, `src/udev/` | `event_execute_rules_on_remove()`: a `remove` reads the database, deletes it and the tags, removes a node if the device has one |
| 90-alsa-restore.rules.in | alsa-project/alsa-utils, master, `alsactl/conf/` | `alsactl restore` on `add` of `controlC*` only |
