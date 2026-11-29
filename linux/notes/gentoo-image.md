# Gentoo image for the uConsole

## Goal

A kernel and an `.img` file to write to an SD card: Gentoo for the
uConsole with a CM5.

## Decisions

1. Kernel: the newest branch of Raspberry Pi in 7.x, rpi-7.3.y, with the
   patches it needs from Rex's set (`repo-uconsole/sys-kernel/uconsole-pi-kernel/patches/rex-7.1/` of the builder) and the
   fixes it needs for 7.3. Decided 2026-10-19.
2. The kernel is not built in this container; the next one builds it
   with `kernel/build.sh`. Decided 2026-10-19.
3. The next container is `crossdev/` (now `crossdev/` of the builder): Gentoo amd64 with crossdev
   `aarch64-unknown-linux-gnu`, gcc, binutils and glibc of the same
   versions as the arm64 stage3 of `` of the builder. One compiler for
   the kernel, the modules built on the uConsole, and distcc. Not the
   cross gcc of Debian: it is gcc 12, the uConsole has gcc 16. Decided
   2026-10-19.

4. The first image has a console only: systemd, NetworkManager with
   nmtui, the Wi-Fi firmware, root as the only user, no ssh. The builder
   makes it with the steps of `steps/2-image/` of the builder, with no
   privileges. GPT; the root grows to the card on the first boot
   (systemd-repart, x-systemd.growfs). Decided 2026-10-24. The image is
   written on Linux: Windows corrupts the GPT ([gpt-windows.md](gpt-windows.md)).
   Changed by decision 13: NetworkManager is not in the image.

5. The set `@uconsole-full` (`etc/portage/sets/uconsole-full` of the builder) holds
   Wayland, sway, waybar, tuned, Firefox and Chromium too, beside
   NetworkManager and the Wi-Fi firmware: the image gets a desktop.
   waybar and tuned have no stable arm64 keyword; they take `~arm64` by
   name in `package.accept_keywords/uconsole` (decision 10 of
   [unidev-builder.md](unidev-builder.md)). Decided 2026-10-24.

6. A kernel per module: `cm5` (bcm2712_defconfig with 4K pages,
   `kernel_2712.img`) and `cm4` (bcm2711_defconfig, `kernel8.img`). 4K
   on the CM5 too: the packages of the builder are made with 4K pages,
   and jemalloc, 32-bit programs and some JITs need them. Decided
   2026-10-24.

7. The kernel becomes a package of Portage, `sys-kernel/uconsole-pi-kernel`
   in `portage/repo` of the builder, built in the builder as each other
   package and given by the binhost. It downloads nothing: it takes a
   clean tree of the base commit from a fixed path, mounted read-only.
   The patches and the fragments of the configuration come from
   `kernel/`, mounted read-only into the builder: one copy for
   `check.sh` and the ebuild (variant A). The platform is
   a USE flag of the package (`cm5`, `cm4`). `eapply` of the
   series, then `eapply_user`; the version is the base and the time of
   the series. Decided 2026-10-24.
8. The ebuild is the only build of the kernel: `kernel/build.sh` and the
   service `kernel` of crossdev are gone, and so decisions 2 and 3 for
   the kernel; crossdev stays for distcc. The package installs the tree
   for external modules, and `virtual/dist-kernel` of `portage/repo`
   points to it, so the modules of packages (`linux-mod-r1`, USE
   `dist-kernel`) are built again with each new kernel. Decided
   2026-10-24.
9. The ebuild of the kernel takes the tarball of the base commit from
   GitHub (a few hundred MB, kept in `gentoo-distfiles`), not
   the Linux source clone. That clone is partial (`blob:none`): of the base
   commit it held 6508 of about 102000 objects on 2026-10-24, and a
   walk of the commit on 9p took 5.5 minutes. The ebuild needs nothing
   but its directory. Changed 2026-10-27: before, a tree made by
   `kernel/base.sh` was mounted into the builder.
   Decided 2026-10-24.
10. One package can hold the kernels of both modules: USE `cm4` and
    `cm5` together build both, side by side in `/boot`
    (`kernel8.img`, `kernel_2712.img`). The release names the platform,
    `<version>-uconsole-cm4`, `-cm5`, `-cm5-16k`, so each kernel has its
    own `/lib/modules/<release>`. USE `16k` builds the CM5 with 16K
    pages; 4K stays the default (decision 6). Decided 2026-10-29.
11. The FAT partition of the image is mounted at `/boot`, not
    `/boot/firmware`: the packages of Gentoo for the Raspberry Pi
    (`sys-boot/raspberrypi-firmware`) install into `/boot`, as Raspberry
    Pi OS did before Bookworm. Raspberry Pi OS on the device keeps
    `/boot/firmware`. Decided 2026-10-29.
12. All that is installed on the device is a package of `repo-uconsole`,
    named `uconsole-pi-*`; the top `files/` is gone:
    - `sys-kernel/uconsole-pi-kernel` (was `uconsole-kernel`, never
      released: no `profiles/updates`). It sets its own flags:
      `KCFLAGS=-mtune=cortex-a72` (CM4) or `cortex-a76` (CM5); the flags
      of `make.conf` and of the environment are unset;
    - `sys-boot/uconsole-pi-firmware`, in place of
      `sys-boot/raspberrypi-firmware` (blocked): `config.txt` and
      `cmdline.txt` of the uConsole under `CONFIG_PROTECT`, the firmware
      of the CM4 (USE `cm4`). `config.txt` keeps of the overlays only the
      panel, vc4, the battery, `audremap` and `dwc2`: the BMP580 and the
      DS3231 are gone, and so `sys-boot/uconsole-overlays`;
    - `gui-wm/uconsole-pi-desktop`: sway, greetd, `backlight`, the
      presets of the services; its dependencies are the desktop, one line
      in `@uconsole-full`. greetd asks for the user; no one logs in with no
      password (`initial_session` dropped on 2026-10-31). Since
      2026-11-01 Plymouth (its theme of default) shows the boot up to the
      greeter: `splash` in `cmdline.txt`, greetd on VT 1 in place of the
      getty of tty1, after `plymouth-quit`, which leaves its picture
      (`--retain-splash`); Esc shows the log of the boot. Not run yet.
      The power key (2026-11-01, not run yet): logind leaves a short
      press to sway (`HandlePowerKey=ignore`), which locks and turns the
      panel off, or turns it on (`uconsole-screen-toggle`; on the login
      screen with no lock); a press of 5 s powers off
      (`HandlePowerKeyLongPress=poweroff`, 5 s fixed in logind); a udev
      rule sets the cut of the AXP228 itself to 10 s (`shutdown` of
      `axp20x-pek`, 6 s by default), so it does not come in the middle
      of the power-off.
    The IUSE `cm4`, `cm5` have no default:
    `package.use/uconsole-pi-cm5`. The partitions keep their GPT names,
    `uconsole-boot` and `uconsole-root`, but are found by identifiers of
    each image (`steps/2-image/env.sh`, `image`): `/etc/fstab` by the UUIDs
    of the file systems, new for each image, so the base and the full image
    never share one. The kernel finds the root by its name
    (`root=PARTLABEL=uconsole-root` of `cmdline.txt`, as the package has
    it); the user takes the PARTUUID if needed, as the elog of
    `uconsole-pi-firmware` says. Changed 2026-10-31: before, `PARTLABEL`
    in `/etc/fstab` too. Decided 2026-10-29.

13. The base image holds only what boots: the stage3, the kernel,
    `uconsole-pi-firmware` and `linux-firmware`. All the rest is
    installed on the uConsole, NetworkManager first. `/etc/motd` says how,
    and `repo-uconsole/README.md` is the guide on the device
    (`/var/db/repos/uconsole/README.md`). Decided 2026-10-30.
14. The root of the image is the stage3 arm64 desktop-systemd of
    distfiles.gentoo.org, its signature checked by the release key of
    Gentoo. A stage `stage3` of both Dockerfiles downloads it, with no
    qemu; it gives `/var/lib/stage3.tar.xz`, the list of its packages
    and its profile. Decided 2026-10-30.
15. The base image holds the sources of `@uconsole-full`, and only
    those, in `/var/cache/distfiles`. The uConsole builds a package the
    binhost lacks with no network: NetworkManager the first. The full
    image has no sources: its packages are installed. Decided 2026-10-30;
    the full image without them 2026-11-01.
16. The cross builder makes the image too: the steps of the image use
    `aarch64-unknown-linux-gnu-emerge` (`unidev-emerge`). Its host takes
    `desktop/systemd` of the version of its stage3, packages of the
    binhost of Gentoo (`getbinpkg`), no man, info and debug files.
    Decided 2026-10-30.
17. No Qt: `*/* -qt5 -qt6` in `package.use/uconsole` and on the host of
    the cross builder; `wpa_supplicant -gui`. Decided 2026-10-30.
18. The desktop: DNS by systemd-resolved, mDNS by avahi; waybar in place
    of swaybar. Decided 2026-10-30.
19. Rust in the cross builder: the std of aarch64 of rust-lang.org, of the
    version of the rust-bin of the host, its signature checked, installed
    into the sysroot of that rustc. Not `dev-lang/rust` with
    `RUST_CROSS_TARGETS`: it builds from the sources with LLVM, for
    hours. A program of aarch64 that a build runs goes to qemu by binfmt
    of the host (`QEMU_LD_PREFIX=/work/root`). Checked on
    `sys-apps/ripgrep` on 2026-10-30. Decided 2026-10-30.

## Where the work stands

- The series is `repo-uconsole/sys-kernel/uconsole-pi-kernel/patches/uconsole-7.3/` of the builder ([Kernel guide](../kernel.md)). It
  applies to rpi-7.3.y `e4d5c8fdad5e`, Linux 7.3.1 (2026-11-08). Patch 0006 moves the panels to
  the panel API of 7.3. Its C files build with clang
  (a check with clang). The package built with the cross gcc in
  `unidev-builder-cm5` on 2026-10-30:
  `uconsole-pi-kernel-7.3.0_rc7_p202610291148`, USE `cm5`; not booted.
- The tree for external modules, as the ebuild installs it
  (`install-extmod-build`), was tried with clang on 2026-10-24: all
  modules of `cm5`, the tree (72 MB), then a test module built against
  it, `vermagic=7.3.0-rc7-uconsole SMP preempt mod_unload modversions
  aarch64`. The kernel had a splash built in until 2026-11-01; it is gone (it
  was seen for too short a time).
- The base before was `6634f17dc134`, 7.3.0-rc7: the build of
  2026-10-30 and the test of the tree for external modules were on it.
  On 7.3.1 the package is not built yet.
- The fix of the CM5 overlay for strict pinmux (patch 0004) is written
  from the source, not tested on the device.

## Next

1. The builder and `@uconsole-full`: [unidev-builder.md](unidev-builder.md), "Next".
2. Boot it on the uConsole with the current Debian, before any image:
   copy `/boot/` of the package (in the builder, or unpacked
   from its binary package) to `/boot/firmware/uconsole/` of the
   uConsole, `/lib/modules/<release>` into `/lib/modules/`, and set
   `os_prefix=uconsole/` in `[pi5]` of config.txt (kernel, dtb and
   overlays are then read from there; removing the line goes back). Check the panel, the backlight, the
   battery, the PMIC bus (i2c-gpio), sound.
3. Then the image: `README.md` of the builder, "Image of the SD card".
   The steps of the image are written, not run yet. In the cross builder
   its base resolves: 4 packages into `/work/root`, none for the host; the fetch
   of `@uconsole-full` resolves.

## Later

- The platform CM4, put off on 2026-10-24: `portage/make.conf/cm4.conf`
  with the flags of the Cortex-A72 (checked with `cpuid2cpuflags` on the
  module), `portage/binrepos/cm4.conf`, a builder of its own with its
  own volume of packages, `/cm4` on the binhost
  (`README.md` of the builder, "Files of Portage"). The kernel has its
  fragment already (`uconsole-cm4.config`).

- One service of build on the host architecture: [unidev-builder.md](unidev-builder.md).
- `BINHOST` is `HOST` in the image unless `.env` sets it.
- `en_US.UTF-8`; `savedconfig` of `linux-firmware`; `jemalloc` for 16K
  pages; the modules with two kernels; the turned panel; a check on the
  device.

## Open questions

- None now.
