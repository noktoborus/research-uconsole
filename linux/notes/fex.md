# FEX: Linux programs for x86 on the uConsole

## The question

How to install `FEXInterpreter` of `app-emulation/FEX` on Gentoo, and run
Linux programs for x86 (ELF) by binfmt_misc on the CM5 (arm64).

## What is known

### Where the package is

- `app-emulation/FEX` is not in the main tree and not in GURU (searched
  2026-11-03: the tree of gentoo-mirror/guru, gpo.zugaina.org).
- It is in the overlay `asahi`, versions 2605, 2607, 2608, 2610
  (`sources/github/asahi-FEX-2610.ebuild`), `KEYWORDS="-* ~arm64"`
  (line 37).
- The overlay has its own mesa, kernel and other packages for the Mac.
  Only the packages of FEX are taken from it; the rest is masked.
- `app-emulation/fex-xtajit` of the main tree is not this package: it is
  the DLLs of FEX for Wine (`notes/wine-fex.md`).

### What the ebuild needs

- `app-emulation/fex-rootfs-gentoo`, the root file system of x86, from
  the same overlay (line 65).
- USE (line 78): `+fexconfig +qt6 +thunks`.
  - `thunks`: a program of x86 calls the native libraries of arm64 for
    GL, DRM, Wayland, X11 and ALSA (lines 57-64). It needs clang and
    llvm (line 82) and 4 GB of disk to build (line 87).
  - `fexconfig`: FEXConfig, a Qt6 program that edits
    `~/.fex-emu/Config.json`: the RootFS, the thunks, the options of the
    JIT, the log, the options per program. It needs `qt6` (line 81). FEX
    works without it: the JSON is edited by hand, or set by variables
    `FEX_<OPTION>`.
- The ebuild builds with clang, whatever the compiler of the system is
  (lines 121-129).

### Pages of 4K

- FEX needs pages of 4K; with other pages it needs `app-emulation/muvm`
  (line 161).
- The kernel `cm5` has pages of 4K; the kernel with USE `16k` does not
  (`etc/portage/package.use/uconsole-pi-cm5` of the builder). Check:
  `getconf PAGESIZE` is `4096`.

### Install

```sh
emerge -a app-eselect/eselect-repository
eselect repository enable asahi
emaint sync -r asahi

echo '*/*::asahi' >> /etc/portage/package.mask/asahi
printf '%s\n' 'app-emulation/FEX::asahi' 'app-emulation/fex-rootfs-gentoo::asahi' \
    >> /etc/portage/package.unmask/asahi
printf '%s\n' 'app-emulation/FEX ~arm64' 'app-emulation/fex-rootfs-gentoo ~arm64' \
    >> /etc/portage/package.accept_keywords/fex
echo 'app-emulation/FEX -fexconfig -qt6' >> /etc/portage/package.use/fex   # no Qt6

emerge -av app-emulation/FEX
```

### binfmt_misc

- If FEX installs no file into `/usr/lib/binfmt.d`, the files go to
  `/etc/binfmt.d/`, then `systemctl restart systemd-binfmt`:

  `FEX-x86_64.conf`:
  ```
  :FEX-x86_64:M:0:\x7fELF\x02\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x02\x00\x3e\x00:\xff\xff\xff\xff\xff\xfe\xfe\x00\xff\xff\xff\xff\xff\xff\xff\xff\xfe\xff\xff\xff:/usr/bin/FEXInterpreter:POCF
  ```
  `FEX-x86.conf`:
  ```
  :FEX-x86:M:0:\x7fELF\x01\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x02\x00\x03\x00:\xff\xff\xff\xff\xff\xfe\xfe\x00\xff\xff\xff\xff\xff\xff\xff\xff\xfe\xff\xff\xff:/usr/bin/FEXInterpreter:POCF
  ```
- The magic and the masks are the ones of qemu-user for x86_64 and i386.
  `F` opens the interpreter at the registration, so a program runs in a
  chroot or a container too. `C` keeps setuid.
- A `qemu-x86_64` registered before takes the programs first. It is
  removed: `echo -1 > /proc/sys/fs/binfmt_misc/qemu-x86_64`.
- Check: `cat /proc/sys/fs/binfmt_misc/FEX-x86_64` says `enabled` and
  `interpreter /usr/bin/FEXInterpreter`.

### Run

- `FEXRootFSFetcher` downloads a RootFS and writes it into
  `~/.fex-emu/Config.json`, if the RootFS of `fex-rootfs-gentoo` is not
  taken.
- A program of x86 then runs as is: `./program`. `FEXBash` gives a shell
  with the x86 environment.

## Open questions

- Does the CMake of FEX install files into `/usr/lib/binfmt.d`? Not read.
- The magic and the masks above are from memory, in the form of
  qemu-user; to compare with `Data/binfmts/` of the sources of FEX.
- How `fex-rootfs-gentoo` gives its RootFS to FEX, and if
  `FEXRootFSFetcher` is needed with it. Not read.
- FEX not built and not tried on the uConsole. The build on the CM5 is
  long; for the image it goes to the builder, as a copy of the
  ebuild in a repository of the project (`package.self`).
