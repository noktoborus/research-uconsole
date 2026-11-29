# Wine and fex-xtajit: Windows programs for x86 on the uConsole

## The question

How to run Windows programs for x86 on the CM5 (arm64), and what
`app-emulation/fex-xtajit` is for.

## What is known

- `app-emulation/fex-xtajit` is only a set of Windows DLLs for Wine. It
  builds FEX as the emulator of Wine: `libwow64fex.dll` (USE `wow64`, x86
  32 bit) and `libarm64ecfex.dll` (USE `arm64ec`, x86_64), in
  `/usr/lib/fex-xtajit` (`sources/github/gentoo-fex-xtajit-2608.ebuild`,
  lines 37, 107, 123). It has no `FEXInterpreter` and no binfmt.
- It is in the main tree of Gentoo, `KEYWORDS="-* ~arm64"` (line 36).
  USE `arm64ec` needs `dev-util/llvm-mingw64[arm64ec-pe]` (line 41).
- Wine on arm64 pulls it by itself (`sources/github/gentoo-wine.eclass`,
  lines 60-61):
  - `arm64? ( wow64? ( fex-xtajit[wow64] ) )`;
  - `arm64ec? ( fex-xtajit[arm64ec] )`.
- From Wine 11, USE `wow64` is on by default, `arm64ec` is off (lines 43,
  48). So Wine runs x86 32 bit programs as is; x86_64 programs need USE
  `arm64ec`.
- Wine finds the emulator by links that the eclass installs (lines 414,
  422): `aarch64-windows/xtajit.dll` for `wow64`,
  `aarch64-windows/xtajit64.dll` for `arm64ec`.
- After an install into an existing prefix, `wineboot -u` updates it
  (`gentoo-fex-xtajit-2608.ebuild`, line 171).
- Install:

  ```sh
  echo 'app-emulation/wine-vanilla ~arm64' >> /etc/portage/package.accept_keywords/wine
  echo 'app-emulation/fex-xtajit ~arm64'   >> /etc/portage/package.accept_keywords/wine
  echo 'app-emulation/wine-vanilla arm64ec' >> /etc/portage/package.use/wine
  emerge -av app-emulation/wine-vanilla
  wineboot -u
  wine program.exe
  ```

- Wine with fex-xtajit needs no binfmt, no `app-emulation/FEX` and no x86
  root file system: the emulation is inside the process of Wine.

- Linux programs for x86 (ELF) by binfmt_misc need `FEXInterpreter` of
  `app-emulation/FEX`, not fex-xtajit: `notes/fex.md`.

## Open questions

- USE `arm64ec` of Wine with USE `mingw`: the eclass takes
  `arm64ec-w64-mingw32-gcc` (`gentoo-wine.eclass`, line 240). It is not
  known if GCC builds ARM64EC; Wine may need USE `-mingw` (clang). Not
  tried.
- Does the CMake of FEX install files into `/usr/lib/binfmt.d`? Not read.
- Wine with fex-xtajit not tried on the uConsole.
