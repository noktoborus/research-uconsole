# binfmt_misc and tonistiigi/binfmt

What registers qemu for aarch64, and what a registration does. Read from
the sources of github.com/tonistiigi/binfmt, commit `e41434f`
(2026-07-20): `cmd/binfmt/main.go`, `cmd/binfmt/config.go`, `Dockerfile`,
`docker-bake.hcl`. Not run.

## binfmt_misc

- One table per kernel. A registration is seen by every container and,
  under WSL2, by every distribution: they share one kernel.
- It lives until the reboot, or until `echo -1 > <mount>/<name>`.
- The kernel tries binfmt_misc before its own loader of ELF. An entry
  for the native architecture sends every native program to qemu.
- Flags of an entry:

| flag | meaning |
| --- | --- |
| `F` | the kernel opens the interpreter at the registration and keeps it: it works in a container that does not have the file |
| `C` | the credentials come from the program, not from qemu: a setuid program runs as its owner; without it `sudo` of the foreign architecture does not work |
| `P` | argv[0] is kept as it was |
| `O` | qemu gets the program as an open file |

- A program of the foreign architecture that runs dynamic needs its
  loader and libraries: `QEMU_LD_PREFIX=<root>` for qemu-user.
- Inside a container with no `CAP_SYS_ADMIN` `binfmt_misc` cannot be
  mounted: the seccomp of Docker refuses `mount` and `unshare` (seen in
  `crossdev-builder-cm5` on 2026-10-30). A program of aarch64 runs there
  anyway when the host registered it with `F`.

## The image tonistiigi/binfmt

- `FROM scratch`, no shell. `/usr/bin/binfmt` (Go, static) is the entry
  point; `/usr/bin/qemu-*` are qemu-user, static, built on Alpine with
  musl.
- qemu: `QEMU_VERSION` of `docker-bake.hcl`, `v11.0.2` at that commit.
  Patches: those of Alpine (`community/qemu` of aports), and
  `cpu-max-arm` (the CPU model is `max` by default). The patches
  `buildkit-direct-execve-*` go only to the variant `buildkit`.
- Git tags of the releases: `deploy/v<qemu>-<n>`, for example
  `deploy/v10.2.3-68`. The tags of Docker Hub are not checked: pin the
  image by its digest.

## What `binfmt --install <arch>` does

1. Mounts `binfmt_misc` at `/proc/sys/fs/binfmt_misc` if it is not
   there (needs `--privileged`), and unmounts it at the end.
2. Writes to `register` per architecture:
   `:qemu-aarch64:M:0:<magic>:<mask>:/usr/bin/qemu-aarch64:CF`.
   With `QEMU_PRESERVE_ARGV0` set, the flags are `CFP`.
3. Prints JSON: the platforms supported and the emulators enabled.

| case | what happens |
| --- | --- |
| the flags | always `C` and `F`; `C` cannot be turned off |
| an entry of that name is there | the kernel answers `EEXIST`; it prints "already registered" and goes on; the old entry stays |
| an error | printed only; the exit code is always 0 |
| `--install all` | skips the architectures the host runs natively |
| `--install arm64` on a host arm64 | not skipped: qemu is registered for the native programs |
| `--uninstall qemu-aarch64` | writes `-1` to the entry |

The magic and the mask of aarch64 (`config.go`, after
`scripts/qemu-binfmt-conf.sh` of qemu):

```
magic \x7fELF\x02\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x02\x00\xb7\x00
mask  \xff\xff\xff\xff\xff\xff\xff\x00\xff\xff\xff\xff\xff\xff\xff\xff\xfe\xff\xff\xff
```

## For this project

- `--install arm64` does not do: on a host arm64 it sends every program
  to qemu, and its exit code says nothing.
- Taken: a service of compose with `--install all`, the image pinned by
  its digest; the service of build checks by a run of a program of
  aarch64. [unidev-builder.md](unidev-builder.md), decisions 2 and 3.
- Ways that others use against an entry for the native architecture:
  `qemu-binfmt-conf.sh` of qemu skips the family of `uname -m` (lines
  314-348); BuildKit (`util/archutil`) runs a small program of each
  architecture in a chroot and skips what runs; `--install all` uses
  that; `docker/setup-qemu-action` calls `--install all` by default.
