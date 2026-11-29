# uConsole Linux setup

## Packages of the uConsole

What is installed on the device is a package of
`repo-uconsole` of the builder; its files are in `files/` of the package.
The sets of `etc/portage/sets/` of the builder take them: `@uconsole-base`
what boots, `@uconsole-full` it and the rest.

| package | what it installs |
|---|---|
| `sys-kernel/uconsole-pi-kernel` | the kernels of the CM5 and the CM4 (USE `cm5`, `cm4`, `cm5-16k`) into `/boot`, their modules, the tree for external modules, `modules-load.d/ntsync.conf` ([kernel guide](kernel.md)) |
| `virtual/dist-kernel` | points to `uconsole-pi-kernel` of the same version: the packages of modules are built again with each kernel |
| `virtual/linux-sources` | nothing: it points to `sys-kernel/uconsole-pi-kernel`, so a package of a module does not pull `gentoo-sources` |
| `sys-boot/uconsole-pi-firmware` | `/boot/config.txt` (the panel, the battery, the sound, USB host), `/boot/cmdline.txt` (the root `PARTLABEL=uconsole-root`, a quiet console), the firmware of the CM4; both files under `CONFIG_PROTECT` |
| `gui-wm/uconsole-pi-desktop` | sway for each user (`/etc/sway/config.d/`), `sway-session.target`, `/usr/bin/backlight`, greetd and gtkgreet (`/etc/greetd/uconsole.toml`; the password of the login unlocks gnome-keyring, `pambase[gnome-keyring]`), the agent of SSH (gcr-ssh-agent, `/etc/profile.d/uconsole-ssh-agent.sh`), Flathub as a remote of Flatpak, a swap of 1.5 GiB in zram (`/usr/lib/systemd/zram-generator.conf.d/50-uconsole.conf`), the presets of the services; its dependencies are the programs of the desktop (`README.md` of the builder, "Desktop") |
| `dev-util/sccache-portage-sandbox` | the directories of sccache and its rule of the sandbox |
| `sys-power/axp22x-soft-battery` | the module `axp22x_soft_battery` (the battery by a model of the device tree), `/etc/modprobe.d/axp22x-soft-battery.conf` (blacklist of `axp20x_battery`), `/boot/overlays/axp22x-soft-battery.dtbo`; not yet tried on the device; its source is axp22x-soft-battery |
| `sys-power/axp22x-soft-battery-daemon` | `/usr/bin/axp22x-soft-battery` (the learning of the cells, `gen-dts`, `import`), its service and preset; not yet tried on the device |
| `media-video/raspberry-pi-wireplumber-hdmi` | the rule of udev `90-raspberry-pi-wireplumber-hdmi.rules`: on a hotplug of DRM, `/usr/libexec/raspberry-pi-wireplumber-hdmi-udev` starts the oneshot user unit `raspberry-pi-wireplumber-hdmi.service` in the manager of each user; it asks WirePlumber (`ReserveDevice1`) to make again each `vc4hdmi` card whose profiles do not fit the display in (no HDMI profile, or another ELD), so the HDMI output comes ([hdmi-audio-hotplug.md](notes/hdmi-audio-hotplug.md)); tried on the CM5 |

The panel and its output, the battery: [display-cm5.md](../hardware/notes/display-cm5.md) of the hardware,
[custom-battery.md](notes/custom-battery.md).

## Restore after a new install

The Gentoo image is a base system: after the first login `/etc/motd`
says the steps, and
`repo-uconsole/README.md` of the builder
has them all (on the uConsole `/var/db/repos/uconsole/README.md`).

On Raspberry Pi OS, `config.txt` from a copy of the builder:

```sh
P=repo-uconsole/sys-boot/uconsole-pi-firmware/files
diff /boot/firmware/config.txt $P/config.txt   # the image may bring its own lines
sudo cp $P/config.txt /boot/firmware/config.txt
sudo reboot
```

Do not turn on `dtparam=spi=on` on the CM5: SPI0 takes GPIO8 and GPIO9,
the reset of the panel and the backlight.

## Gentoo builder

`README.md` of the builder: the containers that build
the packages of the uConsole and its image, in one `compose.yaml`:

- `unidev-builder-cm5`: builds the packages for the CM5 on the
  architecture of the host, amd64 with crossdev or arm64 native
  (`unidev/README.md` of the builder), and the base image of the
  SD card; the rest comes from the binhost;
- `binfmt`: qemu for a program of aarch64 that a build runs;
- `binhost`: the packages for the uConsole, port 8080.
