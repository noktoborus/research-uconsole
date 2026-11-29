# Flags of the compiler for Gentoo on the CM5

## Question

Which flags of optimization are advised for Gentoo on arm64, and on the
CM5? What does a hardened profile add? Looked on 2026-10-24.

`snapshot` below is the snapshot gentoo-20261018 of the gentoo repository
(https://distfiles.gentoo.org/snapshots/), `stage3` is
stage3-arm64-desktop-systemd-20261018T231554Z. Both were in
`images/` of the builder, which is gone: the images take them from the
network now.

## Answer

The flags of `portage/make.conf/cm5.conf` of the builder stay as they are:

```sh
COMMON_FLAGS="-O2 -pipe -mcpu=cortex-a76+crypto"
RUSTFLAGS="-C target-cpu=cortex-a76"
GOARM64="v8.2,crypto"
```

The protections come from the profile and from the gcc of Gentoo. A
hardened profile adds little on the CM5, at a high cost; it is not
taken.

## The CPU

`/proc/cpuinfo` of the CM5 of the uConsole, 2026-10-24: `CPU part
0xd0b` (Cortex-A76), `Features: fp asimd evtstrm aes pmull sha1 sha2
crc32 atomics fphp asimdhp cpuid asimdrdm lrcpc dcpop asimddp`. There is
no `paca`, `pacg` or `bti`: the CPU has no pointer authentication and no
branch target identification.

## Flags of optimization

| flag | here | why | source |
|---|---|---|---|
| `-O2` | yes | the level the whole tree is tested with; the profile of arm64 sets it | snapshot `profiles/arch/arm64/make.defaults`: `CFLAGS="-O2"`; `gentoo-wiki-safe-cflags.wiki`, line 25 |
| `-pipe` | yes | pipes between the steps of gcc, not temporary files | `gentoo-wiki-safe-cflags.wiki`, line 25 |
| `-mcpu=cortex-a76+crypto` | yes | the instructions and the tuning of the A76 (ARMv8.2: LSE, dotprod, fp16, rcpc); `+crypto` adds AES and SHA2, which the BCM2712 has and plain `cortex-a76` does not take | `gcc-aarch64-options.html`: `-mcpu` is "as if by -march" and by `-mtune` (line 417 of its text), "Feature crypto implies aes, sha2, and simd" (line 908); the cpuinfo above |
| `+crc` | no | CRC is part of ARMv8.1 and later: redundant, not harmful | Gentoo forums, a moderator: https://forums.gentoo.org/viewtopic-p-8806968.html (not kept: the forum gives a login page) |
| `-mtune=cortex-a76` | no | `-mcpu` sets it | `gcc-aarch64-options.html`, line 417 |
| `-march=native` | no | the wiki advises it, but not with distcc; the builder also runs under qemu | `gentoo-wiki-safe-cflags.wiki`, lines 21 and 31 |
| `-ftree-vectorize`, `-fomit-frame-pointer` | no | asked on the forum for the Pi 5; both are on at `-O2` of gcc 12 and later on aarch64, from what is known of gcc, not checked in a kept file | https://forums.gentoo.org/viewtopic-p-8805266.html (not kept) |
| `-O3` | no | larger code and more failed builds for a small gain; for one package by `package.env` at most | the overlay GentooLTO, https://github.com/Francesco149/gentooLTO (not kept) |
| `-flto` | no | "increase compile time by a factor of 2 to 3", and more bugs; under qemu that is a week for the browsers | `gentoo-wiki-lto.wiki`, lines 19 and 22 |
| `LDFLAGS="-Wl,-O1 -Wl,--as-needed"` | yes, by the profile | fewer needless links between libraries | snapshot `profiles/releases/23.0/make.defaults` |

## Protections with no hardened profile

The gcc of the stage3, 16.2.1_p20260926, is built with USE `pie ssp
default-stack-clash-protection default-znow` (stage3
`var/db/pkg/sys-devel/gcc-16.2.1_p20260926/USE`). The 23.0 profile
forces two of them (snapshot `profiles/releases/23.0/package.use.force`:
`>=sys-devel/gcc-12.2 default-znow default-stack-clash-protection`) and
the base profile forces `pie` (`profiles/base/package.use.force`). So
each package gets, with no flag in `make.conf`:

| protection | flag | what it does |
|---|---|---|
| PIE | `-fPIE -pie` | a random load address of the program |
| SSP | `-fstack-protector-strong` | a canary in functions with buffers on the stack |
| stack clash | `-fstack-clash-protection` | no jump over the guard page of the stack |
| RELRO, BIND_NOW | `-Wl,-z,relro -Wl,-z,now` | the GOT is read-only after the load |
| FORTIFY | `-D_FORTIFY_SOURCE=2` | checks of sizes in `memcpy`, `strcpy` and others |

The table of `gentoo-wiki-hardened-toolchain.wiki` (lines 23-29) gives
the same for the default profile.

## What a hardened profile adds

The profiles are there: `default/linux/arm64/23.0/hardened`,
`.../hardened/systemd`, `.../hardened/selinux` (snapshot
`profiles/default/linux/arm64/23.0/`). They add:

| what | effect | cost | source |
|---|---|---|---|
| `-D_FORTIFY_SOURCE=3` | the checks also for sizes known at run time | a little slower | snapshot `eclass/toolchain.eclass`, `GENTOO_FORTIFY_SOURCE_LEVEL=3` with USE `hardened` of gcc; `gentoo-wiki-hardened-toolchain.wiki`, line 23; `gentoo-news-2023-01-01-hardening.html` |
| `-D_GLIBCXX_ASSERTIONS` | checks of bounds in the containers of C++ | slower in code of much C++, as the browsers | the same eclass, `DEF_GENTOO_GLIBCXX_ASSERTIONS`; wiki line 25 |
| USE `-jit` | no JIT where a package can drop it | slower JavaScript, pcre and others | snapshot `profiles/features/hardened/make.defaults` |
| USE `pic`, PaX marks | for kernels of PaX; nothing on this kernel | — | the same file |

Branch protection (`-mbranch-protection=standard`: PAC and BTI) is not
in it, and would do nothing on the CM5:

- USE `cet` of gcc, which turns it on for aarch64, is masked (snapshot
  `eclass/toolchain.eclass`, `enable_cet_for 'aarch64' ... 'standard-branch-protection'`;
  `profiles/base/package.use.mask`: `sys-devel/gcc cet`);
- turning it on for arm64 was "postponed": it "leads to build failures
  in gcc" (`gentoo-wiki-23.0-profile-transition.wiki`, lines 93-95);
- the Cortex-A76 has no PAC and no BTI (the cpuinfo above).

So hardened costs here:

- one profile for all: there is no hardened profile with desktop; the
  USE of the desktop would be set by hand;
- all packages and gcc built again, weeks under qemu;
- slower Firefox and Chromium by `_GLIBCXX_ASSERTIONS`.

The cheap way to the two defines with no change of profile is
`sys-devel/gcc hardened` in `package.use/uconsole`: gcc then sets
`_FORTIFY_SOURCE=3` and `_GLIBCXX_ASSERTIONS` itself (the same eclass).
Not done.

## Open questions

- The cross gcc of `unidev/` of the builder (on a host amd64) is the
  package `cross-aarch64-unknown-linux-gnu/gcc`. The forced USE of the
  profile name `sys-devel/gcc` only, so it may lack `pie`,
  `default-znow` and `default-stack-clash-protection`. It now compiles
  every package of the CM5, so these would differ from a package built
  on the uConsole. Its `gcc -v` (2026-10-30, crossdev-builder-cm5) has
  `--enable-default-pie` and `--enable-default-ssp`; no
  `--enable-default-*` for znow or stack-clash. To check: `gcc -v` of
  the gcc of the uConsole, and the specs of both.
- Frame pointers (`-fno-omit-frame-pointer
  -mno-omit-leaf-frame-pointer`) for `perf` on the uConsole: about 1-2 %
  of speed. Not decided.
