# One service of build for the CM5: unidev-builder-cm5

## Goal

One service builds the packages of the CM5 and makes the image. It runs
an image of the host architecture, compiles there, and runs a program of
aarch64 under qemu only when a build needs it. It replaces
`builder-cm5`, `crossdev-builder-cm5` and `imager-cm5`.

## Decisions

1. No native build in `chroot /work/root`, and so no `cap_add:
   SYS_ADMIN`: the service has no privilege. A chroot needs `mount` of
   `/proc`, and the seccomp of Docker refuses `mount` and `unshare` with
   no `SYS_ADMIN` (seen on 2026-10-30). It comes back only if the list of
   what does not cross-compile asks for it ("Ways" below). Changed
   2026-10-30: before, the service had `SYS_ADMIN` for the chroot.
   Decided 2026-10-30.
2. A service of compose `binfmt` registers qemu, once per start:
   `docker.io/tonistiigi/binfmt` pinned by its digest, `privileged`,
   `--install all` ([binfmt.md](binfmt.md)). `all` skips what the host runs
   natively, so it does no harm on a host arm64. `unidev-builder-cm5`
   has `depends_on: binfmt` with `service_completed_successfully`; that
   gives the order only, since `binfmt` always exits with 0. Changed
   2026-10-30: before, the service of build registered qemu itself.
   Decided 2026-10-30.
3. At its start `unidev-builder-cm5` runs `/work/root/bin/true`. If it
   does not run, the service stops with an error that names the service
   `binfmt`. Changed 2026-10-30: before, qemu was a package of the image,
   built by Portage. Decided 2026-10-30.
4. On a host arm64 the image has no crossdev: `emerge` with
   `ROOT=/work/root` and the native gcc of the stage3, held at its
   version (`package.mask`): the packages link the `libstdc++` of the
   compiler. The Dockerfile
   takes the way by `TARGETARCH`. Decided 2026-10-30.
5. No service `distcc`: with no chroot nothing of the builder needs it.
   distcc for the uConsole is put off:
   `distcc.md` of the branch `plans` of the builder. Decided 2026-10-30.
6. binfmt is one table of the kernel: a registration is seen by every
   container and by WSL, until the reboot. `--install all` registers
   every foreign architecture of the image, each with the flags `CF`: a
   program setuid of any of them runs as its owner, in every container.
   Taken. Decided 2026-10-30.

7. The service `binhost` stays: nginx gives the volume `gentoo-binpkgs`
   at `http://<host>:8080/cm5`. Giving files is not building: the
   builder need not run. Decided 2026-10-30.
8. The gentoo repository is the one of the image of the builder, not a
   volume (decision 28); the image of the SD card copies it
   (`steps/2-image/040-portage.sh`). The builder, its packages and the
   image have one date. Changed 2026-10-31: before, the volume
   `gentoo-repo`, filled from the image once. Decided 2026-10-30.

9. The packages of the host have one path, `PKGDIR` of the host
   `/var/cache/binpkgs/host-<uname -m>`, and two stores: in `docker
   build` a cache of BuildKit (`RUN --mount=type=cache`, mounted at
   `/var/cache/binpkgs`), in the container the volume `gentoo-binpkgs`,
   beside `cm5/`. A new build of the image takes the toolchain and the
   tools built before; a run (`1-build/020-emerge-host`) builds a package
   of the host once, then installs it. `docker build` cannot mount a
   volume, so the two stores stay apart. `docker builder prune` drops the
   caches. The host takes `--usepkg` and `binpkg-multi-instance` (the
   passes of the gcc of crossdev, with other USE, stay side by side), and
   `ccache` from its first build on: `CCACHE_DIR=/var/cache/ccache`, a
   cache of BuildKit owned by portage (uid and gid 250) in `docker
   build`, the volume `gentoo-ccache` in the container; and sccache for
   rustc the same way (`rust-bin` and sccache before `@world`,
   `RUSTC_WRAPPER`, `SCCACHE_DIR=/var/cache/sccache`, the volume
   `gentoo-sccache`). Changed
   2026-10-31: before, `/var/cache/host-binpkgs/<uname -m>`, a cache of
   BuildKit only, the container kept nothing, and the host had no ccache.
   Decided 2026-10-30.
10. Keywords: stable for all, on the uConsole and in the root of the
    builder (`ACCEPT_KEYWORDS="arm64"` of `cm5.conf`). A testing package
    takes `~arm64` by name in `package.accept_keywords/uconsole`, and a
    package with no arm64 keyword `**`; the file is in git. The host takes
    the same list (decision 31). Changed
    2026-11-01: before, `~arm64` for all, and `sys-apps/groff` held
    stable by `-* arm64` (its documents 1.24.2 the groff 1.23 of the host
    cannot read); stable for all keeps it so. The packages of
    `repo-uconsole` are `arm64`, stable: one device, one kernel, and no
    other version to tell from them (2026-10-31). Decided 2026-10-30.

11. One `unidev/Dockerfile` for both hosts: the stage is chosen by
    `TARGETARCH` (`FROM host-${TARGETARCH}`). amd64: `gentoo/stage3` of
    Docker Hub and crossdev. arm64: the desktop stage3 itself as the host,
    the native gcc, `ACCEPT_KEYWORDS="arm64 ~arm64"`. Both have the
    configuration root `/usr/aarch64-unknown-linux-gnu` and the command
    `aarch64-unknown-linux-gnu-emerge`. Not taken: two Dockerfiles, a
    `case` in the `RUN`s, the image amd64 under qemu, the builder as the
    system of the uConsole. Decided 2026-10-30.

12. The compilers of the CM5 see ROOT by a wrapper, `unidev/sysroot-cc`:
    `/usr/local/bin/aarch64-unknown-linux-gnu-{gcc,g++,cc,c++,cpp,gfortran}`
    (and the plain names on arm64) run the compiler of `/usr/bin` with
    `--sysroot=$SYSROOT`, nothing added when `SYSROOT` is empty or `/`.
    The ebuilds take it: the `PATH` of Portage has `/usr/local/bin`
    before `/usr/bin`; a build of `dev-libs/libevent` called it 513 times
    (2026-10-30). `pkg-config` is `cross-pkg-config` of crossdev on both
    hosts. Decided 2026-10-30.

13. `ldd` reads a program of aarch64: `unidev/sysroot-ldd`, linked as
    `/usr/local/bin/ldd` on amd64, runs the loader of ROOT with `--list`
    under qemu; any other file goes to the ldd of the host. `g-ir-scanner`
    runs ldd on the program it built; the ldd of the host said "not a
    dynamic executable" and `xfce-base/libxfce4util` failed. With the
    wrapper it builds its `.gir` and `.typelib` (2026-10-30). Not on
    arm64: the ldd there reads aarch64. Decided 2026-10-30.

14. `unidev/unidev-emerge` builds in two steps: the packages
    `aarch64-unknown-linux-gnu-emerge` would build for the host
    (`--pretend`, the lines with no ` to /`), by the emerge of the host;
    then the packages of the CM5. Built by the emerge of the CM5, the host
    package `dev-python/pillow` recorded `media-libs/libavif:0/16.4=`, the
    subslot of `/work/root` (~arm64); the host has `0/16.3` and masks
    1.4.2, so the run of `@uconsole` of 2026-10-30 stopped at 346 of 486.
    Decided 2026-10-30.

15. `cross.conf` sets `CC` and `CXX` to the compilers of the CM5. CMake
    gives no `CC` to `g-ir-scanner`, which then compiled its dumper with
    the gcc of the host and the flags of the CM5: `app-text/poppler`
    failed ("bad value 'cortex-a76+crypto' for '-mtune='"). A wrapper of
    `g-ir-scanner` in `PATH` did not help: CMake runs
    `/usr/bin/g-ir-scanner`. With `CC` set, poppler builds
    `Poppler-0.18.gir` (2026-10-30). Decided 2026-10-30.

16. Replaced by decision 30 (2026-11-01): the `RUN` is gone, each
    program is in `BDEPEND` of a copy in `uconsole-crossbuild`. Before:
    programs a build runs on the host but its ebuild names in `DEPEND`
    only, or not at all, went into a `RUN` of their own in
    `unidev/Dockerfile`, one line of reason each: `dev-lang/orc`,
    `dev-libs/appstream`, `dev-perl/Parse-Yapp`, and for `sys-apps/flatpak`
    `sys-fs/fuse:3`, `sys-apps/bubblewrap`, `sys-apps/xdg-dbus-proxy`.
    Not taken: a guess from
    the `DEPEND` of each package built (every package of `DEPEND` that
    puts a program into `/usr/bin` of ROOT, and that the host lacks). On
    the plan of `@uconsole` of 2026-10-30 it found orc, and 69 packages
    more that no build runs (`alsa-lib`, `libvpx`, `x265`, `nss`...);
    it cannot see appstream, which only `meson.build` asks for. Decided
    2026-10-30.

17. A build that looks for a file of ROOT on the host by a variable its
    ebuild does not set gets the path in `etc/portage/env/<cat>/<pkg>`,
    a file bash sources, so `ROOT` and `CHOST` are known; a file of
    `package.env` is read by Portage itself and `${ROOT%/}` gave an empty
    value. `net-fs/samba`: waf found no `krb5-config` in `PATH`, took the
    embedded Heimdal, and failed on `com_err` ("re-defined as LIBRARY -
    was SYSLIB"); with `KRB5_CONFIG` it takes MIT krb5 and builds
    (2026-10-31). A program the host lacks, or a path of the host fixed in
    the ebuild, goes to a copy in `uconsole-crossbuild` (decision 30).
    Since 2026-11-01 the fixes of samba, networkmanager,
    xdg-desktop-portal and xdg-desktop-portal-gtk are in their copies
    there, by `ESYSROOT` and `tc-is-cross-compiler`; `env/` keeps only
    what is not a fix of a cross build (`RUSTC_WRAPPER` of rust and
    sccache). Decided 2026-10-31.

18. `cross.conf` sets `PKG_CONFIG_PATH` and `VALAFLAGS` to ROOT.
    `vala.eclass` sets an empty `PKG_CONFIG_PATH` to
    `/usr/lib64/pkgconfig:/usr/share/pkgconfig` of the host, and meson
    passes it before ROOT: `app-crypt/gcr` took `graphene-1.0.pc` of the
    host and its `-msse`. valac of the host knows only the `.vapi` files
    of vala: `app-crypt/seahorse` did not find `libhandy-1`. With
    `--vapidir` and `--girdir` of ROOT both build (2026-10-31). Decided
    2026-10-31.

19. A clone of this repository on another computer builds all from the
    start to the images by the commands of the repository: the image of
    the builder, the packages of `@uconsole-full`, the image of the SD card.
    No step is done by hand in a container: a fix of a build goes to
    `unidev/Dockerfile`, `etc/portage` or a script, never only into the
    container. The gentoo repository and the stage3 are the latest of the
    day of the build, not pinned: a failure on a newer version is fixed in
    the repository. Decided 2026-10-31.
20. Two images: `base` (the stage3, the kernel, `@uconsole-base`; the
    rest from the binhost) and `full` (all of `@uconsole-full` from the
    packages of `gentoo-binpkgs`, the desktop at the first boot). Decided
    2026-10-31.

21. The steps of `build` and `image` are files of their own, numbered
    with gaps (`010-`, `020-`, …), run in order. Each writes
    `out/logs/<tree>/<k>-<command>/<number>.<n>-<name>.log`, one file for
    each run of a step, `n` counting them, the time of the start on its
    first line: `<tree>` is the time of
    the snapshot of the gentoo repository after the run
    (`metadata/timestamp.chk`, `20261031T0045`), and `summary` keeps the
    time of the start; a step with nothing to
    do writes one line, "nothing to build". The screen shows only the
    header of each step. No log of the whole run: `summary` lists each
    step with its time and exit code, and where the run stopped. The
    `build.log` of a failed package goes to one `failed/` of the run. The
    logs of all runs are kept. Decided 2026-10-31.

22. `image` goes on from the first step that is not done. A step has
    `run` and may have `ok`: with `ok` true the step is skipped; after
    `run`, `ok` must be true, or the step failed. `ok` reads what the step
    made (the packages of the image, the stage3 of the root, the file of
    an image, `out/gentoo-<tree>-cm5-<name>.img`, written as `.part` and
    renamed at the end); a step with nothing else to read keeps
    `<step>.done` in `/work/image.state` (`050-distfiles`).
    A new tree starts from an empty `/work/image` (decision 28). `build` has
    no `ok`:
    `emerge -uDN` goes on by itself, from the packages of
    `gentoo-binpkgs`. Decided 2026-10-31.

23. The runs of a command on one tree go on in one directory of logs,
    `out/logs/<tree>/<k>-<command>/`: a new log file for each run of a
    step (`030.2-emerge-world.log`), `summary` appended, `started` before
    each run and the name of the log on the line of each step. A new tree is a new directory. Changed
    2026-10-31:
    before, `RESUME=0` made a new directory `<k>-<command>-<n>`. Decided
    2026-10-31.

24. `unidev-emerge` knows no package: the packages of the host first,
    then those of the CM5, for any arguments. A package that must come
    before the others is a step of `steps/1-build` or `steps/2-image`: the
    kernel is `steps/1-build/010-emerge-kernel.sh`, skipped when it is in
    ROOT. Changed 2026-10-31: before, `unidev-emerge` put the kernel
    first itself. Decided 2026-10-31.

25. Two sets: `@uconsole-base`, what boots (the kernel,
    `uconsole-pi-firmware`, `linux-firmware`), and `@uconsole-full`,
    `@uconsole-base` and the rest. The base image installs the kernel
    first, then `@uconsole-base`; the full image `@uconsole-full`; `build`
    builds `@uconsole-full`. The runs before 2026-10-31 name the one set
    of then, `@uconsole`. Changed 2026-10-31: before, one set
    `@uconsole`, and the base image a list of packages. Decided
    2026-10-31.

26. One tree for all: the image of the builder brings it (decision 28),
    and on a new tree `/work/root` starts again; `build` works on that
    tree only: the kernel first, the packages
    of the host, `-uDN @world`, `@uconsole-base`, `@uconsole-full`, the
    sources of `@world`; `image` makes both images from the packages,
    `@uconsole-full` and `-uDN @world` in the full one. So each new tree
    is built as on a new computer (decision 19), `@selected` of ROOT is
    the two sets only, and the uConsole of the full image has nothing to
    update. The cost: after each new tree, `build` installs all from the
    packages again. Changed 2026-10-31: before, `build` synced and kept
    `/work/root`, and built `@uconsole-full` only; `FRESH=1` of `image`
    is gone. Decided 2026-10-31.
27. The tree comes from a daily snapshot, not rsync. On
    2026-10-31 `emaint sync` of rsync failed:

    ```
    * Valid OpenPGP signature found:
    * Verifying /var/db/repos/gentoo/.tmp-unverified-download-quarantine ...!!! Manifest verification failed:
    Manifest mismatch for app-vim/project/Manifest
      __exists__: expected: True, have: False
    Action: sync for repo: gentoo, returned code = 1
    ```

    The signed metamanifest names a file the update lacks: the mirror of
    the rotation of `rsync.gentoo.org` held the update only in part.
    Portage threw the update away, and the tree stayed as it was. A
    snapshot is whole or not there; the cost is a tree up to a day old.
    Decided 2026-10-31.
28. The tree is taken only when the image of the builder is built: the
    image `docker.io/gentoo/portage:latest` of Docker Hub, the daily
    snapshot of Gentoo, copied into `unidev/Dockerfile` (`COPY --from`,
    of the platform of the build). `make sync` is `docker compose build
    --pull`: a new snapshot and the latest stage3, and the rest of the
    image is built again on them, most of it from the caches of packages
    (the versions of crossdev follow the stage3, not the tree). The image
    has a tag for each day (`gentoo/portage:<date>`): one line pins the
    tree, if it ever must be. The tree is trusted as an image of Gentoo
    on Docker Hub; its signature is not checked here, as
    `emerge-webrsync` did.
    No volume `gentoo-repo`, no command `sync` in the container: the
    toolchain, the tools of the host, the packages and the images have one
    tree, like `repo-uconsole` and `etc/portage`. The entry starts
    `/work/root` again from the stage3, and drops the files of the image,
    when the tree or the stage3 of the image are not those the root was
    started on (`/work/root.tree`, `/work/root.stage3`). Not taken: the
    tools built after the sync in a container (a container keeps
    nothing), a second, late snapshot (two trees in one image),
    `emerge-webrsync` with `ARG SYNC` (a cache bust of its own, where
    `--pull` and the digest of the image do it). Decided 2026-10-31.

29. `unidev/Dockerfile` installs only what no ebuild names: the tools of
    the steps of the image, each with its program in a comment
    (`mkfs.vfat`, `mcopy`, `glib-compile-schemas`,
    `gtk-update-icon-cache`, `update-mime-database`,
    `update-desktop-database`, `fc-cache`, `systemd-hwdb`, `sfdisk`,
    `mkfs.ext4`, `openssl`), ccache and sccache of `cm5.conf` (the tools
    of decision 16 left it by decision 30). The tools of the kernel are in `BDEPEND` of
    `uconsole-pi-kernel`, and `unidev-emerge` puts them on the host. Not
    there any more: git (crossdev does not need it), tmux (for a bridge no
    longer used), the link of `cups-config` (only gtk+:2 used it), the
    repository `uconsole` in the build: sccache comes from the gentoo
    repository, and the rule of the sandbox and the directories of
    `sccache-portage-sandbox` are written in the Dockerfile, the same as
    the ebuild (a change of `repo-uconsole` no longer drops the cache of
    the image). Decided 2026-10-31.

30. A fix of a cross build that lives in one ebuild goes to a copy of
    that ebuild in the repository `uconsole-crossbuild`
    (`repo-crossbuild/` of the builder): the same version as the CM5 takes
    from the gentoo repository (its keywords; on 2026-11-01 the copies of
    networkmanager 1.58.1-r3 and samba 4.25.1, of `~arm64`, were masked by
    the stable keywords, and networkmanager 1.58.1-r1 of gentoo failed
    again on its man pages), `masters = gentoo` (its eclasses), the fix as short and
    plain as it can be, one line of its reason at the head, and a file
    of its difference from the ebuild of gentoo. A program a build runs
    on the host goes into `BDEPEND` of the copy (`unidev-emerge` builds
    the packages of the host first): it replaces the `RUN` of decision
    16. A path of the host fixed in the ebuild is fixed in the copy, not
    in `env/<cat>/<pkg>` (decision 17). The repository is on the uConsole
    too, as `repo-uconsole` (`2-image/040-portage`): a binary package
    names its repository. The wrappers of the compiler and of ldd,
    `cross.conf`, `bashrc` and the keywords stay (decisions 10, 12-15,
    18): they are not of one ebuild. Taken: a copy that a newer version
    of gentoo leaves behind is not watched. Decided 2026-11-01.

31. One list of keywords for the host and the CM5: `unidev-shell.sh`
    writes `etc/portage/package.accept_keywords/uconsole` on each start
    into `/etc/portage/package.accept_keywords/uconsole` of the host, its
    `~arm64` as the keyword of the host (`~amd64` on amd64). The programs
    a build runs on the host are then the versions of the packages of the
    CM5 (groff 1.23 of the host against 1.24 of ROOT, 2026-10-31). The
    host arm64 takes stable, no more `~arm64` for all. The list of the host
    amd64 for its own tools (`package.accept_keywords/host` of the
    Dockerfile) stays: the image is built before any container. Decided
    2026-11-01.

32. The last step of `build`, `1-build/070-clean-root`, sets ROOT back
    to the stage3: the image takes the packages of `gentoo-binpkgs`, and
    the installed files of ROOT (8.6 GB on 2026-11-01) are of no use to
    it. Not removed in full: the start of the service runs
    `$ROOT/bin/true` (decision 3) and starts ROOT again with no
    `etc/os-release`, which drops the files of the image too.
    `2-image/010-built` checks binpkgs: `-uDN @world @uconsole-full`
    planned into that ROOT with `--usepkg` has no `[ebuild` of the CM5.
    Taken: each `make build` installs all into ROOT again from binpkgs.
    Decided 2026-11-01.

33. In a cross build `etc/portage/bashrc` sets `_PYTHON_SYSCONFIGDATA_PATH`
    and `_PYTHON_SYSCONFIGDATA_NAME` to the sysconfig data of ROOT, when ROOT
    has one python. A build of Python extensions by meson or waf asks
    python of the host for `EXT_SUFFIX`, and named aarch64 code
    `*.cpython-314-x86_64-linux-gnu.so`: python of the uConsole did not load
    it, and `tuned-adm` failed (`No module named '_dbus_bindings'`). On the
    image of 2026-10-31: `dev-python/dbus-python`, `dev-python/pycairo`,
    `sys-apps/portage`, `sys-libs/talloc` (also the name of
    `libpytalloc-util` and its `.pc`), `dev-libs/gobject-introspection`
    (`_giscanner`). gpep517 of distutils-r1 does the same for itself
    (`--sysroot`): the 37 extensions it built had the right name. Checked
    on 2026-11-01 by `ebuild … compile` of dbus-python (meson) and talloc
    (waf): `*.cpython-314-aarch64-linux-gnu.so`. The packages built before
    it are built again. Decided 2026-11-01.

## Where the work stands

On 2026-10-31, on the tree `20261031T0045` (`out/logs/20261031T0045/`):

- `make build` (`1-build`) ran all its steps: the kernel, the packages
  of the host, `-uDN @world`, `@uconsole-base`, `@uconsole-full`, the
  sources of `@world`. groff is held stable (decision 10).
- `make image` (`2-image`) made `-base.img` and stopped at the full
  install: glibc 2.43 of the stage3 against the packages built with
  2.44 (`firefox-bin`); and `eselect-mpg123` and the like (`IDEPEND`)
  had no package of the host in the container of image. Fixed, not run
  yet: `2-image/100-full-install` takes `-uDN @world @uconsole-full`,
  `2-image/020-emerge-host` installs the packages of the host.
- 2026-11-01: `make image` ran up to `130-full-img`: the full install
  with `-uDN` is done (`100-full-install`, 1303 s). The full image did
  not fit on the disk of `out/` (21.6 GB, 4.5 GB free). Since, not run
  yet: the full image has no sources, and the root of each image has no
  free space (`resize2fs -M`); the card grows it.
- The image boots on the uConsole; `poweroff` turns the board off with
  the patches `0007`, `0008` of the kernel ([axp-poweroff.md](axp-poweroff.md)).
- Written since, not run in a container: the tree of `gentoo/portage`
  (decision 28), ccache and sccache from the first build of the host,
  the packages of the host on the volume, the tools of the image in the
  Dockerfile (decision 29), the logs `<number>.<n>-<name>.log`, the
  images named by the tree, an UUID of its own for each image,
  `/usr/lib/clock-epoch`, `pambase[gnome-keyring]`, zram of 1.5 GiB,
  the packages of `repo-uconsole` stable.
- `etc/portage/package.accept_keywords/uconsole`: the testing packages
  by name, in git since 2026-11-01; `cm5.conf` takes stable
  for all.

Before, on 2026-10-30, the image built from `unidev/Dockerfile` of `0ada7dc` runs
on the host amd64 (the container `fdf282c6eee1`, telnet
`172.22.208.1:2323`). Thirteen runs of `unidev-emerge --keep-going @uconsole`
(the logs `/out/uconsole*.log` of the container):

| run | done | stopped by | fixed by |
| --- | --- | --- | --- |
| 1 | 345 of 486, the kernel among them | `libxfce4util` (`ldd`); then the host `pillow` with the subslot of ROOT | decisions 13, 14 |
| 2 | 115 of 206 | `wpa_supplicant` (`privsep`), `poppler` (`g-ir-scanner` under CMake) | USE `-privsep`; decision 15 |
| 3 | 98 of 171 | `gst-plugins-dts` (no `orcc`) | decision 16 |
| 4 | 90 of 153 | `appstream` (no native appstream) | decision 16 |
| 5 | 101 of 145 | `samba` (no `Parse::Yapp`), `gtk+:2` (see below) | decision 16 for samba; USE `-gtk` of `libdbusmenu` |
| 6 | 83 of 126 | `samba` (no `krb5-config`, the embedded Heimdal) | decision 17 |
| 7 | 92 of 126 | `networkmanager` (its man pages: python of the host loads the aarch64 `libnm` by its typelib) | `MYMESONARGS=-Dman=false` in `env/net-misc/networkmanager`; the ebuild installs the man pages of the tarball |
| 8 | 100 of 118 | `flatpak` (no `fusermount3`, `bwrap` on the host; meson runs them, as `meson.eclass` gives an `exe_wrapper`) | decision 16 |
| 9 | 95 of 107 | `xdg-desktop-portal` (`interfaces_dir` of `flatpak.pc` has no sysroot) | decision 17: `-Dflatpak-interfaces-dir` into ROOT in `env/sys-apps/xdg-desktop-portal` |
| 10 | 49 of 101, cancelled | no failure; each atom of `@uconsole` was installed again | `-uDN` from run 11 |
| 11 | 41 of 91, cancelled after llvm | no failure | the new atoms of `@uconsole` |
| 12 | 52 of 54, then 2 of 2 | `gcr` (`-msse` of the host), `seahorse` (no `libhandy-1.vapi`), `xdg-desktop-portal-gtk` (`interfaces_dir` of `xdg-desktop-portal.pc` has no sysroot, and no option) | decision 18; decision 17 by a `post_src_prepare` in `env/sys-apps/xdg-desktop-portal-gtk` |
| 13 | 4 of 4, `RC=0` | none: `@uconsole` is built in full (2026-10-31); `emerge -p -uDN @uconsole` then plans nothing | |

- Each run that has a failed package then stops: emerge cannot resume
  with the old binary packages of `builder-cm5` installed in ROOT,
  `mesa-26.1.8-r1-1` (`libdisplay-info:0/3=`) and `libnotify-0.8.8-1`
  (`virtual/notification-daemon`).
- `x11-libs/gtk+:2`: its ebuild sets
  `CUPS_CONFIG=${EPREFIX}/usr/bin/${CHOST}-cups-config`, a path of the
  host; the script is in `/work/root/usr/bin`. configure does not learn
  the version of CUPS, and the module of CUPS uses the closed `ipp_t`.
  gtk+:2 came only by `xfce4-panel` → `dev-libs/libdbusmenu` USE `gtk`
  (GTK 2); `xfce4-panel` needs `libdbusmenu[gtk3]` only. With
  `dev-libs/libdbusmenu -gtk` (`etc/portage/package.use/uconsole`)
  `emerge -p @uconsole` has no gtk+:2 and no `gtk-engines-adwaita`.
  A link of the script of ROOT at the path of the host would let gtk+:2
  build; it was in `unidev/Dockerfile`, not tried, and was dropped with
  GTK 2 (2026-10-31).
- In the container, by hand, not from the image yet: `sysroot-ldd` as
  `/usr/local/bin/ldd`, an older `unidev-emerge`, a link of
  `cups-config`, `etc/portage/bashrc`, and on the host
  `orc`, `appstream`, `Parse-Yapp`, `pillow` built again, `fuse:3`,
  `bubblewrap`, `xdg-dbus-proxy`.
- Each run planned about 80 reinstalls of binary packages: the packages
  of `@uconsole` itself (90 of 90 in run 10). `emerge @uconsole` with no
  `--update` or `--noreplace` installs each atom it is given again; the
  next runs take `-uDN`.
- A binary package keeps the environment of its build. `cups-2.4.19-1`
  of `builder-cm5` (2026-10-27) has `KERNEL_DIR="/usr/src/linux"`, so
  its `pkg_setup` says "Unable to find kernel sources"; built from the
  ebuild it finds `/work/root/usr/src/linux` (2026-10-31). The packages
  built by `unidev-builder-cm5` keep `/work/root/usr/src/linux`, wrong
  on the uConsole. `pre_pkg_setup` of `etc/portage/bashrc` sets
  `KERNEL_DIR` to the ROOT of the install and unsets the `KV_*` kept;
  in run 8 the old cups said no more "Unable to find kernel sources".

## Next

1. `make image`: the full image (`130-full-img`). Then `make builder`
   (the Dockerfile changed), `make build` and `make image` again.
2. The poweroff of the AXP228 is fixed ([axp-poweroff.md](axp-poweroff.md), patches
   `0007`, `0008`). The kernel keeps its version (one device, no
   release); its ebuild has the new sum of `files/`.
3. The packages of the host in the image of the builder (BDEPEND,
   IDEPEND): now each container installs them from the packages of the
   host.
4. A check of decision 19: a new clone, new volumes, `make all` only.

## Open questions


- The branch arm64 is written, not run: the native gcc with
  `sysroot-cc` is not checked. It can be built on amd64 under qemu
  (`DOCKER_DEFAULT_PLATFORM=linux/arm64`).

## The compiler and ROOT

Why decision 12. The sysroot of the cross gcc is
`/usr/aarch64-unknown-linux-gnu` (`-print-sysroot`); `SYSROOT` of the
environment does not change it. A header only in `/work/root`
(`zlib.h`) is not found; with `--sysroot=/work/root` the same program
builds (seen in `crossdev-builder-cm5` on 2026-10-30). The native gcc
of a host arm64 has the same fault: it sees `/`. Tried on 2026-10-30:

| way | result |
| --- | --- |
| `--sysroot` in `CFLAGS`, `CXXFLAGS`, `LDFLAGS` | not taken: the flags go into files of packages that keep them (`_sysconfigdata` of Python, `Config.pm` of Perl, `*-config`); a build of an extension on the uConsole would then look for `/work/root` |
| `GCC_SPECS` in the environment | does nothing: gcc 16 of Gentoo has no such variable |
| `-specs=<file>` with `*self_spec: + %{!-sysroot=*:--sysroot=/work/root}` | `-print-sysroot` says `/work/root` and the headers are found, but `ld` looks in `/lib64` of the host |
| a wrapper `aarch64-unknown-linux-gnu-gcc` and `-g++` before `PATH`: `exec <real compiler> --sysroot="${SYSROOT:-/work/root}" "$@"` | C and C++ with `zlib.h` build and run under qemu |

- `app-misc/tmux` with `libevent` built into `/work/root` builds with
  the wrapper and without it: `pkg-config` of crossdev takes `SYSROOT`.
  The wrapper is needed by a build that finds headers with no
  `pkg-config`.
- No installed file of `libevent` and `tmux` holds `/work/root`; their
  `CFLAGS` and `LDFLAGS` in `/var/db/pkg` have no `--sysroot`.
- On a host arm64 the native gcc needs the same wrapper, and
  `PKG_CONFIG_SYSROOT_DIR`, `PKG_CONFIG_LIBDIR` for `pkg-config`. Not
  checked: the native gcc does not run under qemu here (`as` of the
  host is taken).
- crossdev refuses a target equal to the host (`Refusing to create a
  cross-compiler using the same target name as your host utils`); a
  target of another vendor gives packages of another `CHOST`.

## Ways for a package that does not cross-compile

| way | how | cost |
| --- | --- | --- |
| native in the chroot | `emerge` of `/work/root` under qemu, C and C++ on distccd; the packages are named in a list | slow: configure, the link, Rust and Go under qemu |
| fix the cross build | a value of autoconf (`ac_cv_*`) or a flag in `env/<cat>/<pkg>`; a patch in `/etc/portage/patches`, as `eapply_user` takes it | work per package; a new version can break it again |
| the binhost of Gentoo for arm64 | `binrepos.conf` of `distfiles.gentoo.org/releases/arm64/binpackages/23.0/arm64`, taken only with the same USE | generic armv8-a, not cortex-a76; the flags of `cm5.conf` are not in it |
| build on the uConsole | native `emerge`, the package sent to the binhost | slow, needs the device |
