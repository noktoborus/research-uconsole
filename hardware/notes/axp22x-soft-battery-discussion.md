# Discussion

The log, by date. Each round: what was asked, what was proposed, what the
user answered. The decisions are numbered in `decisions.md`.

## 2026-11-12

### The task

The user: a kernel module for repo-uconsole that gives the battery by
itself, in place of the scheme of now. It starts the learning at the full
charge (a marker of the AXP) and ends it when the AXP goes off. At the
end a program, started by udev, saves the learning and runs `poweroff`.
The patch 0010 is not needed then. (D1, D2, D3)

Read for it: the patch 0010, `axp20x_battery.c` of the branch
`uconsole-7.3`, `uconsole/linux/notes/custom-battery.md`,
`notes/axp-poweroff.md`, `uconsole/hardware/notes/battery-gauge.md`,
`notes/discharge-cm5.md`.

Why it can work: the cells gave 9067 mAh down to the silence of the AXP
(3.10 V at 1.9 A); the gauge of the AXP is wrong (5 % for 2.5 h; its
learning gives 13.5 Ah for 9 Ah; E2:E3 does not stop on a charge).

Proposed, with questions:

1. `axp20x_battery` sets the PMIC up but shows a second battery: (a) a
   parameter that keeps it from registering a battery, (b) the module
   takes `battery@0`.
2. Where the code lives: a patch of the series, or a module out of the
   tree.
3. 0010 goes against `kernel.series`: done on the word of the user.
4. The charge after a boot: (a) a point saved in the buffer of the AXP
   0x04-0x0F, (b) by the voltage, (c) unknown until a full charge.
5. The AXP cuts by `V_OFF` and does not go silent: close the learning by
   the last point?
6. The capacity depends on the load: the last run or a mean.
7. After the silence the power off of the AXP does not reach it; DCDC1
   and the LED drain the cells.

### The level of the charge

The user: a module that shows the right level of the charge by the
learned model is needed too. (D7)

Proposed: one module of three parts (count, learning, level), since both
need the count and the marker; the model as above (`plan.md`); the
default model from the device tree and the run of 2026-11-08.

Found: the conflict of the learning and the level. A right level shows
0 % before the AXP goes silent, and upower powers off; the learning never
ends.

### Answers, round 1

1. The user: "can the node not be turned off in the DTS?" Checked:
   `mfd-core.c:198` makes no device for a node with `status = "disabled"`.
   So yes; the module takes over the set up of the PMIC. An overlay of
   its own cannot take a label of `clockworkpi-uconsole-cm5` (as found for
   0011), so the module finds the AXP by its compatible and reads the ADC
   by the regmap. (D5)
2. The user: first the kernel module in a package (ebuild) of its own.
   (D6)

### Answers, round 2

3. The user: in this way the patch 10 is not needed. (D4)
4. The user: how can the learned model be loaded at boot? The AXP is
   ignored in full: it forgets what was written into its registers. (D8)
   Proposed: options of modprobe in `/etc/modprobe.d/`, written by the
   program; or `request_firmware()`; or a write into sysfs by udev.
   Not answered yet.
5. The user: ok. (D9) Since the buffer of the AXP is out (D8), the saved
   point moves to the disk: a uevent each 50 mAh, a rule of udev; a mark
   of a clean power off.
6. The user: does the module count the capacity by itself? Can it go by
   the voltage, since a boot in the middle of a discharge knows nothing of
   the charge out? Answered: the capacity is counted by the module from
   the current of the ADC; the voltage gives the start, OCV ≈ V + I × R,
   with an error of about 4 % in the middle and 2.5 % near the end; then
   the count, corrected slowly by the voltage.
7. The user: assume `poweroff` on the CM5 cuts the power in full. (D10)

### Answers, round 3

- Proposed: if user space does not power off in T seconds after the
  silence, the module calls `hw_protection_trigger()`. The user: the
  module does not power off; only user space decides. (D11)
- Proposed: the module sends the uevent again every 10 s while the AXP is
  silent, so that a lost event does not drain the cells. The user: no; no
  more logic and no workarounds in the kernel module; if it is needed, it
  is a separate module. (D12)
- By D12 the proposal to hold the level at 1 % or more during the
  learning goes: it is a workaround of upower in the module. The program
  that starts the learning turns off the action of upower instead.
- The user: make the repository `/workspace/uconsole-battery` and keep
  the decisions, the plan and the discussion there.

### The model at boot and a module built in

- The user: does modprobe.d work when the module is built in (`=y`), not
  `=m`?
- Answered: no. modprobe reads `/etc/modprobe.d/` only when it loads a
  module; for a module built in it does nothing. A parameter of a module
  built in comes from the command line of the kernel
  (`uconsole_battery.q_full=...` in `cmdline.txt`), or from
  `/sys/module/uconsole_battery/parameters/` after the boot when its mode
  lets a write. A module of a package of its own (D6) is always `=m`.
  A way for both: the program of user space writes the model into sysfs
  at boot; until then the module goes by the default model.

### An event of udev to load the model

- The user: is there an event of udev like "ready to load" for the
  model?
- Answered: the event `add` of the power supply is that event. The probe
  registers the power supply, and the kernel sends `add`. With `=y` it
  comes before udev, and the coldplug of `systemd-udev-trigger` gives it
  again, so it works for `=m` and `=y`. No program is needed: a rule with
  `IMPORT{file}` and `ATTR{}` writes the model into sysfs. Limits: `/var`
  is to be mounted at the event; until the write the module goes by the
  default model.
- The user: yes, in place of modprobe.d. (D13)

### The start of the learning, dmesg, the memory

- The user: the learning starts each time a charge ends in full (D14).
  The module says in dmesg that it is loaded, the model is awaited, the
  learning started, the learning done, and others, to discuss (D15).
  While the learning runs it is in the memory of the module only, and
  that memory is to be small; at its end a uevent makes user space write
  the state file (D16).
- Proposed: the list of messages, the memory of about 2.2 KiB (512
  points of 4 B, a step of `charge_full_design` / 256), the curve as a
  binary attribute since a uevent holds at most 2048 B, the model made by
  user space (`plan.md`).
- Found: D16 goes against D9; the learning on each cycle goes against
  the power off of upower at a low level; the silence with no learning
  needs the uevent too. Asked (`plan.md`, "Open questions").
- Gone from the plan: `learn=1`, the points sent to the disk each
  50 mAh, the charge saved at a clean power off.

### Answers on the conflicts

1. D16 against D9. The user: a broken learning is ignored, a failed
   learning; the next full charge starts a new one. (D17, D9 replaced)
2. upower. The user: upower stays; the module knows nothing of it; when
   and by whom the system powers off is no matter of the module. When the
   module finds the end of the work of the AXP, the learning ends; else
   it does nothing. (D18)
3. The silence with no learning. The user: a good proposal. The program
   takes two events: the AXP silent (a forced power off); the AXP silent
   and data of the model (it writes the state file, then a forced power
   off). (D19)
4. Who makes the model. The user: the module, since the program is not
   to run all the time or start too often to write to the disk. (D20)
   Then the model is small (about 300 B as text) and goes into the uevent
   whole, in the keys of `model.env`; the curve stays in the module.

### What 0 % is

The user asked for this question in more detail. The answer:

- The end is the silence of the AXP. It comes at a voltage under load:
  3.10 V at 1.9 A in the run of 2026-11-08. So the charge out at the end
  depends on the load: more current, more sag (I × R), an earlier end.
- R from that run: the AXP gives OCV 4133 mV at 4028 mV and 1436 mA, and
  3287 mV at 3147 mV and 1907 mA (`hardware/notes/discharge-cm5.md`):
  about 73 mOhm both times. It is the estimate of the AXP (its RDC), not a
  measure of ours.
- At the end of that run OCV was about 3.10 + 1.907 × 0.073 = 3.24 V.
  Near the end the OCV falls about 130 mV per 907 mAh (10 % to 0 %).
- A, 0 % = the end of the learned run: level = (Q_full − out) / Q_full.
  - At 2.5 A the end comes at OCV 3.28 V: about 40 mV, about 300 mAh
    (3 %) earlier; the device dies at about 3 % shown.
  - At 1.0 A it comes at OCV 3.17 V: 70 mV past the learned end. The
    curve is not known there and is steeper; a guess of 2-5 % more. The
    level stays at 0 % while the device runs.
- B, 0 % = the point where OCV(out) − I × R = `V_end` at the current of
  now: right at a heavier load. Against it: the level moves with the load
  (a burst of the CPU drops it some %, then it comes back), so I must be
  a mean over minutes; it is not monotone; there are no points past the
  learned end, so at a lighter load it can only stop at the end, as A;
  one R for the whole charge and for the cold.
- C: A in the middle, B blended in over the last 10 %: the way of the
  gauges of phones. More logic in the module.
- Proposed: A. It fits D12. The learning on each cycle (D14) moves the
  model to the load of use. The line of dmesg at the silence can give the
  level at that moment: with a model of an earlier cycle in use, it
  measures the error of A at the load of use. B or C later, if those
  numbers ask for it.
- The cause of the silence at 3.10 V is a guess (IPSOUT too low for the
  LDOs, `hardware/notes/discharge-cm5.md`); at another load the voltage
  of the silence may differ too.

### How to get OCV

- The user: how to get OCV? The AXP gives the voltage of the cells now,
  under load, not at rest.
- Answered: OCV cannot be measured while the device runs; the CM5 alone
  draws about 1 A. Ways:
  - OCV ≈ V + I × R with R from dV/dI at steps of the current. A step of
    1 s sees the resistance and the fast part of the polarization only;
    the slow part (tens of seconds to hours) it does not see. With the
    whole current of 1.6 A an error of 20 mOhm is 32 mV, 4 % in the
    middle.
  - The register BC:BD of the AXP is its own estimate (V and its RDC). It
    is the gauge of the AXP (`module.axp`), and the regmap gives it from
    the cache.
  - Rest comes only on the charger after the end of the charge: the
    current of the cells is near 0, the voltage near OCV. That is the 100 %
    point only.
- Proposed: no OCV. The table keeps V and I under load as measured in the
  learning, each 5 %. A voltage of now is put on the table by
  V_t(q) − (I − I_t(q)) × R. R then moves the curve by the difference of
  the currents only; the polarization at a near current is near the same
  and drops out. At 0.5 A of difference an error of 20 mOhm is 10 mV:
  about 1.5 % in the middle, under 1 % near the end.

### The end by 3.2 V

- The user: with no model, can the end be 3.2 V by default, and with a
  model the voltage lower or higher?
- Answered: yes.
  - In the run of 2026-11-08 the cells reached 3.2 V under load at 8577
    mAh out, 490 mAh (5 %) before the silence at 3.10 V
    (`hardware/notes/discharge-cm5.md`). So 3.2 V is a margin: with no
    model 0 % comes before the silence, not after it.
  - If the silence comes when the voltage of the cells falls under a
    level (a guess: IPSOUT too low for the LDOs), an end by the voltage
    under load follows the load by itself: at a heavier load the sag
    brings it earlier, as it brings the silence.
  - A voltage alone gives only the end. Between 100 % and the end the
    curve is not straight (3.7 V is about 50 %), so the default curve of
    the run of 2026-11-08 stays, cut at 3.2 V.
  - The value: a property of the node of the module in its own overlay,
    `uconsole,end-microvolt = <3200000>`; the overlay is in the package
    of the module. `voltage-min-design-microvolt` (2.9 V) is `V_OFF` of
    the AXP and is not taken for it.
  - With a model: its `V_end`, the last sample before the silence, lower
    or higher than 3.2 V. The samples are 1 s apart: the last one may be
    in a burst of the load.
- The user: yes, a decision. (D21)

### The level after D21

The user asked for the next open question in detail: what 0 % is, A, B
or C. D21 changed it: the end is now a voltage, `V_end`. So the module
has two signs of the end: the count reaches `Q_full`, and the voltage
reaches `V_end`. They differ when the load differs from that of the
learning, or when the model is the default one.

- A', the count only: level = (Q_full − out) / Q_full. The voltage is
  used for the start at boot only. At 2.5 A (learned at 1.6 A) the device
  dies at about 3 %; at 1.0 A it runs on at 0 %.
- B', the voltage only: the point on the table under load. No drift, but
  the level moves with the load and is not monotone; in the middle the
  curve is flat (75 mV per 10 %), so 10 mV of noise is 1.5 %.
- C', the count scaled by the voltage: the count gives the shape and
  smoothness, the voltage tells where the end is. While the cells
  discharge the level falls at the speed of the count times
  f = (left by the voltage) / (left by the count), f in 0.5..2. The
  level never rises on a discharge: when the voltage says "more left", it
  falls slower; when it says "less", faster. Both come to 0 % together at
  `V_end`.
  - The voltage weighs nothing above 30 % (flat curve, the error is
    larger than the gain) and in full at 10 % (130 mV per 10 %).
  - Example: 2.5 A against 1.6 A of the learning: the voltage is lower by
    0.9 A × 73 mOhm ≈ 66 mV, the table puts it about 5 % lower near the
    end; f > 1 brings the level to 0 % near the silence, not at 3 %.
  - On the charger the voltage is not on the table (the phase of
    constant voltage): the count only; the end of the charge sets 100 %.
- C' is the main work of the gauge of the module, not a guard against
  user space, so D12 does not forbid it.
- C' needs the table under load (V and I each 5 %), proposed in "How to
  get OCV" and not decided yet; A' needs it for the start at boot only.
- Proposed: C'. The values (30 s, 0.5..2, 30 %, 10 %) are a first
  guess; the line of dmesg at the silence with the level of that moment
  shows how far off they are.
- The user: C' and the table under load are taken. (D22, D23)

### One module or two

The user asked for the next open question in detail.

The parts of the work:

1. the set up of the PMIC at the probe (current of the charge, `V_OFF`,
   the writes of Rex);
2. each 1 s: the read of 0x00, 0x01 and the ADC 0x78..0x7D; the count of
   the charge and the energy;
3. the end of a charge: 100 % for the level, the start for the learning;
4. the silence of the AXP: the end of the learning, the uevent (D19);
5. the learning: the points, the model at `done` (D20);
6. the level: the model in `model_*` (D13), C' (D23), the power supply.

Parts 2 and 3 are used by the learning and by the level both.

- One module, one platform driver, one node of the device tree, one work
  each 1 s that reads, counts, steps the learning and the level.
  - The model is learned on the same count that uses it.
  - One uevent at the silence, with the model when there is one (D19).
  - No symbol shared between modules, no order of load.
  - The code is in files by part: set up, sample and count, learning,
    level, sysfs. A split later is cheap.
- Two modules, learning and level, with no link in the kernel. The model
  can go from one to the other through user space: the learning puts it
  in its sysfs, the program writes `model.env`, at boot udev writes it
  into the level (D13). But:
  - each reads the ADC and counts by itself: two reads of the bus each
    second on `i2c-gpio`, which spins the CPU while it sends the bits
    (about 1 ms each); two counts that differ a little;
  - each finds the end of a charge by itself;
  - two nodes in the overlay; the set up of the PMIC goes to one of them;
  - the silence: if the learning module sends it, a system with the
    level only has no uevent and no power off; if both send, the program
    gets two events for one silence and must join them.
  - Gain: the level can be reloaded with no loss of a learning of hours.
    Writable parameters for the values of C' give the same with one
    module.
- With a module of the core that reads and counts, and two modules over
  it: shared symbols, an order of load, three modules for one device.
- D12 asks for a separate module for a guard against a failure of user
  space. The level is not such a guard.
- Proposed: one module.
- The user: why would two modules be needed? Answered: for no reason of
  the work. The question came from the words "a module that shows the
  right level is needed too" (D7), read as maybe a second module. One
  module. (D24)

### The package of the program

- The user: a package of its own for the program; the program in Rust.
  (D25)
- Proposed: the package holds all of user space (the program, both
  rules of udev, the service); the program takes only `std`, so the
  ebuild fetches no crates.

### The line of config.txt

The user asked for the next open question in detail.

What is known:

- `/boot/config.txt` is a file of `sys-boot/uconsole-pi-firmware`, under
  `CONFIG_PROTECT` (`uconsole/linux/gentoo-builder/repo-uconsole/sys-boot/uconsole-pi-firmware/`).
  A new version of it on a device that has it comes as
  `._cfg0000_config.txt`; the user merges it by hand (`dispatch-conf`).
- The firmware applies `dtoverlay` lines in the order of the file. Our
  overlay changes nodes made by `clockworkpi-uconsole-cm5`, so its line
  comes after that one, in `[pi5]`. On the CM4 the overlay of the device
  is another one; the work is for the CM5 only.
- The line is the switch between the two ways. With no line: no node
  `uconsole,battery`, the module is not loaded, `axp20x_battery` works as
  now. With the line and no module: no battery at all, no set up of the
  PMIC (the current of the charge of the AXP by default), no uevent at
  the silence.
- The default capacity of the module (no model) is
  `charge-full-design-microamp-hours` of `/battery@0`, which the line of
  `clockworkpi-custom-battery` in `[all]` changes. So that line has to be
  right for the cells.

Ways:

- (a) A USE flag of `uconsole-pi-firmware` puts the line into its
  `config.txt` and pulls the package of the module. A device that has the
  file gets a `._cfg` file to merge; each change of the flag gives one
  more.
- (b) By hand: `pkg_postinst` of the package of the module says the line.
  Clear, but a new image does not have it unless a step of the image or
  the motd says so.
- (c) `pkg_postinst` writes into `/boot/config.txt`: a file of another
  package, under `CONFIG_PROTECT`; the line stays when the package goes.
  Not good.
- (d) `include`: the firmware reads `include <file>` in `config.txt`.
  `config.txt` of `uconsole-pi-firmware` gets at its end, once,
  `include uconsole-battery.txt`. The package of the module installs
  `/boot/uconsole-battery.txt`:
  ```
  [pi5]
  dtoverlay=uconsole-battery
  ```
  The package in place turns the new way on; the package gone takes the
  file with it, and the old way comes back. One merge of `config.txt`,
  once, on a device that has it.
  - To check on the device: the boot goes on when the file of `include`
    is missing; a section `[pi5]` in the included file filters its lines,
    and the line `include` at the end of the file leaves the rest of the
    file as it was.
- One risk in all ways: a new kernel, the module failed to build for it,
  the overlay in place. Then no battery and no set up of the PMIC.
  dist-kernel builds the module again with each kernel, on the builder
  of the binhost: a failed build is seen there, before the device takes
  the kernel. Whether `emerge` stops the kernel then is not checked.
- Proposed: (d); (a) if the check of `include` fails.

### The name

- The user: is `uconsole-soft-battery` a fit name for the module and the
  packages? Answered: yes; "soft" tells it from the gauge of the AXP and
  from `axp20x_battery`. A weak point: "soft battery" may read as a cell
  of a soft pouch. No limit of length is hit (a module name up to 55
  characters, a line of `config.txt` up to 98).
- The user: rename the repository too; the package of the program is
  `-tools`, not `-save`. (D26) The repository moved from
  `/workspace/uconsole-battery` to `/workspace/uconsole-soft-battery`.
  The entries above keep the old names as they were said.

### Why a service

- The user: why is a service of systemd needed?
- Answered: it is not needed. It was proposed from `udev(7)`: `RUN` is
  for short work, and what it leaves running is killed at the end of the
  event. The work at the silence is short:
  - write about 500 B into `model.env`; `fsync` of the file and its
    directory, not a `sync` of the whole system;
  - `systemctl poweroff --force`: it asks systemd by D-Bus and returns
    at once; systemd then kills the processes and unmounts the file
    systems by itself.
  So the program can run right in `RUN`.
- What a service would give: the output of the program in the journal
  (from `RUN` it goes to the debug log of udev only), and no sandbox of
  `systemd-udevd.service`. The program can write its lines into
  `/dev/kmsg` in its place: they are then in dmesg, next to the lines
  of the module (D15).
- To check on the device: `systemctl cat systemd-udevd`, that its
  sandbox lets a program of `RUN` write into `/var/lib` and call
  `systemctl`.
- Proposed: no service; the program right in `RUN`, its lines into
  `/dev/kmsg`.
- The user: no service. (D27)

### The sandbox of udevd

The user gave `systemctl cat systemd-udevd` of the device (2026-11-12).
What it says for a program of `RUN`:

- No `ProtectSystem`, `ProtectHome`, `ReadOnlyPaths`, `ReadWritePaths`:
  the file systems are writable; `/var/lib/uconsole-soft-battery/` can be
  written.
- `PrivateMounts=yes`: a mount namespace of its own; the mounts of the
  host come into it. The file goes to the same file system.
- `RestrictAddressFamilies=AF_UNIX AF_NETLINK AF_INET AF_INET6`: AF_UNIX
  is there, so `systemctl` reaches systemd.
- `SystemCallFilter=@system-service @module @raw-io bpf`, `~@clock`:
  `@system-service` has `fsync`, the calls of files, and the write of
  `/dev/kmsg`; no call of the clock is needed.
- `CapabilityBoundingSet=~CAP_SYS_TIME CAP_WAKE_ALARM`: root has all the
  rest.
- `SystemCallArchitectures=native`: the program is built for aarch64,
  as it is.
- `MemoryDenyWriteExecute=yes`: a program of Rust with no JIT does not
  need such memory.
- So the check of D27 passes; the work in `RUN` is not stopped by the
  sandbox. Not tried yet: a run of the program in `RUN`.

### The source of the ebuilds

The user asked for the next open question in detail. (The line of
`config.txt` is worked out above and waits for an answer.)

What binds it:

- `package.self` of `uconsole/linux/AGENTS.md`: an ebuild of
  repo-uconsole depends on nothing outside its directory; `files/` has
  what it needs.
- `layout.large` there: a large download is not in git; it is fetched and
  checked.
- How it is done now: the kernel takes the tarball of a commit of
  GitHub (`SRC_URI`, a line in `Manifest`) and its series from `files/`;
  `kernel/bump.sh --sum` writes the sum of `files/` into the ebuild, so a
  change with no new version is seen. `uconsole-pi-desktop` takes all
  from `files/`.
- The builder builds from repo-uconsole as mounted in its container; it
  does not see `/workspace/uconsole-soft-battery`.
- This repository has no remote: it is not published.

Ways:

- (a) A tarball of a tag of a published repository, in `SRC_URI`, with
  its line in `Manifest`, as the kernel. Clean for Gentoo, one source.
  But the repository has to be published first, and each change needs a
  tag, a push and a new `Manifest`.
- (b) `git-r3`, `EGIT_REPO_URI` with a pinned `EGIT_COMMIT`. The network
  at the build; no sum in `Manifest`; a `file://` path to the workspace
  breaks `package.self` and is not in the container of the builder.
- (c) The source copied into `files/` of the package. A script of this
  repository (`make export`, say) copies the module (`src/`, `Kbuild`,
  the overlay, the `include` file) into
  `sys-power/uconsole-soft-battery/files/`, and the program (the crate,
  the rules of udev) into `sys-power/uconsole-soft-battery-tools/files/`;
  it writes the sum of `files/` into each ebuild, as `bump.sh --sum`.
  - Fits `package.self`; no network; the builder sees it as it is.
  - Two copies of the source: the one here is the true one; `files/` is
    made only by the script. A check (`--check`) fails when the sum is
    old.
  - The program takes no crate (`std` only), so `cargo` builds offline
    from `files/`, with no `CRATES`.
  - The version stays until a first release, as for the kernel
    (`kernel.version` of `uconsole/linux/AGENTS.md`).
- (d) The source lives in `files/` of the packages and this repository
  keeps the documents only. One copy, but the history of the code is
  then in the history of `uconsole/linux`, and the build and the tests
  of the module and of the program go there.
- Proposed: (c) now; (a) when the repository is published.
- The user: for now, a copy of the source in `files/`. (D28)

### The last run or a mean

The user asked for the next open question in detail. (The line of
`config.txt` still waits for an answer.)

What binds it:

- The module makes the model at `done` (D20) and keeps nothing over a
  boot (D16). At `done` it has two models: the one in use, written at
  boot from `model.env` (D13), and the run just learned.
- A run differs from another by the load and the cold: at 2.5 A the end
  comes about 3 % earlier than at 1.6 A ("What 0 % is"); a cold run gives
  less, and a higher R.
- The cells age slowly: of the order of 0.05 % of the capacity per
  cycle (some tens of % over some hundreds of cycles).

Ways:

- (1) The last run only. The model follows the load of now. One run that
  is not usual (a game, the cold) takes the place of the model whole.
- (2) The mean of the last N runs. Each run is to be kept: N models in
  the state file and N sets of attributes at boot, or a program that
  makes the mean (against D20: the program is short and rare).
- (3) A running mean in the module, at `done`:
  new = old + α × (run − old), for `Q_full`, `E_full`, `R`, `V_end`,
  `I_end`, and each pair (V, I) of the table. No history is kept; the
  weight of a run falls by (1 − α) with each run after it.
  - The pairs (V, I) are mixed as pairs. Under load V ≈ OCV − I × R is
    straight in I, so a mean of two pairs is a point of the same line:
    the table stays true for the mean load.
  - α = 0.5: a run of a heavy load moves the model half way; with a lag
    of about one cycle, the aging is followed.
  - The first learned run takes the place of the default model whole
    (the default is no run). The module tells the two by a flag
    `model_learned`, written with the model.
  - New cells: the module does not find it (D12). `uconsole-soft-battery
    reset` (the package `-tools`, D26) deletes `model.env`; the next
    boot runs with the default model.
- Proposed: (3), α = 0.5, a parameter writable at run time.
- The user: can the program keep some models and make a mean model of
  them? Answered: yes, and it fits better than the mean in the module.
  - The program runs once a cycle, at the silence, as now; D20 was about
    a program that runs often or all the time. The model of the curve
    stays in the module, which has the curve in memory.
  - At `done` the module puts the run as it learned it into `model_*`,
    with no mix. The program writes it into
    `/var/lib/uconsole-soft-battery/runs/<date>.env`, makes the mean of
    the last N runs, and writes it into `model.env`; the rule of D13 reads
    that one file, as before.
  - The mean: each value; the pairs (V, I) of the table as pairs (the
    line V ≈ OCV − I × R, above).
  - The work is small: N files of about 500 B, a mean, one more `fsync`.
  - Gains: the module stays smaller (D12): no mix, no α, no flag of a
    learned model; the rule of the mean (N, a mean or a median, weights)
    changes in the program with no new module; the runs stay for a look
    at the aging of the cells; `reset` moves the runs away.
  - Proposed: all runs kept (about 500 B each), the mean of the last 5,
    N an option of the program.
- The user: the program keeps the models from the module and the mean model it makes. (D29)

### The mean model

The user asked for the next open question in detail: how the program
makes the mean model (D29).

- Which runs are kept: all. A run is about 500 B; one cycle a day is
  about 180 KB a year. They show the aging of the cells.
- The name of a run: `runs/<seq>-<date>.env`. The order is by `seq`, a
  number the program counts up, not by the date: the RTC of the CM5 keeps
  the time only with a battery of its own, found and bought apart
  (`hardware/notes/rtc-battery-cm5.md`); with none, the clock is wrong at
  a boot with no network.
- Which runs make the mean:
  - the last N. Two runs differ by about 3 % with the load ("What 0 %
    is"); a mean of 5 cuts that noise by about √5 ≈ 2.2. The aging is
    about 0.05 % a cycle: 5 runs lag by about 0.25 %, nothing;
  - no older than some days: a run of the summer is not the cells of the
    winter. Proposed 60 days; the last run counts always, so the mean is
    never empty.
  - Proposed N = 5, age 60 days, both options of the program.
- How:
  - a plain mean of each value: `Q_full`, `E_full`, `R`;
  - the table: each run has its points at 5 % steps of its own
    `Q_full`, so point i of each run is the same place in percent; the
    pairs (V, I) are averaged as pairs (V ≈ OCV − I × R, straight in I);
  - `V_end` and `I_end` as a pair too.
  - A median keeps out one odd run, but a median of each value breaks
    the pairs, and a median of runs averages nothing. A trimmed mean
    (drop the run farthest from the median of `Q_full` when there are 4
    or more) is a later step, if the runs ask for it.
- Sane runs: the program checks a run before it counts. Not sane:
  `Q_full` under 30 % or over 200 % of `charge_full_design`; a table
  where V rises with the charge out. Such a run is kept with a mark
  (`VALID=0`), does not count, and the program says so in `/dev/kmsg`.
  These checks are in user space, so D12 does not touch them.
- `reset`: moves `runs/` to `runs.<date>/`, so the history stays, and
  deletes `model.env`; the next boot runs with the default model.

### When the mean is made

- The user: when is the mean model made?
- Answered, as planned: at the silence of the AXP with a model, after
  the run is kept and before the forced power off. The work is reading
  some files of 500 B and writing two; milliseconds. In the run of
  2026-11-08 the CM5 ran 3 min past the silence
  (`hardware/notes/discharge-cm5.md`).
- Another way: at boot. The rule of D13 runs the program by
  `IMPORT{program}="/usr/bin/uconsole-soft-battery model"`, which prints
  the mean of `runs/` as `KEY=value`; no `model.env`.
  - For: less work at the silence; a change of the options takes effect
    at the next boot; no file that can differ from the runs.
  - Against: a program at each boot, early, in udev; its failure leaves
    the default model; the age of a run (60 days) is judged by a clock
    that may be wrong at boot.
- Proposed: at the silence, as planned, and a command by hand,
  `uconsole-soft-battery rebuild`, for a change of the options or of
  `runs/`: it writes `model.env`, and the attributes `model_*` at once,
  so no boot is needed.
- The user: the mean is made when the model is loaded, not when it is
  saved. A mark is needed that the mean did not change between boots, so
  the runs are not read again (the time of change of the files, say).
  The number of runs may change: runs may be deleted. (D30, D13 changed)
- Proposed for it:
  - the rule of D13 runs `uconsole-soft-battery load` by
    `IMPORT{program}` in place of `IMPORT{file}`;
  - the mark: the name, the size and the time of change in ns of each
    run taken, and the options, compared for equality with the line
    `SOURCE=` of `model.env`. Not "the file is newer than": with no RTC
    battery the clock may go back. A run added or deleted changes the
    names taken, so the mark too;
  - the runs are taken by their names only: the check of a run is made
    when it is saved, and a run not sane is named `<seq>.invalid.env`;
  - `model.env` is a cache, written by a file beside it and `rename`;
  - the age of 60 days is dropped: the mark does not see days go by, and
    the clock may be wrong at boot;
  - `rebuild` goes; `load` by hand does its work.
- The user: drop the cache; the program always reads the mean again from
  the files of runs there are. (D31) So no `model.env` and no mark
  `SOURCE=`; `load` reads `runs/` at each boot. Reading 5 files of 500 B
  is nothing next to a boot.

### include in the documentation

The user asked for the next open question in detail: the line of
`config.txt` (worked out above, "The line of config.txt"). Read for it:
https://www.raspberrypi.com/documentation/computers/config_txt.html, on
2026-11-12.

- `include`: "Causes the content of the specified file to be inserted
  into the current file." The example is a bare name,
  `include extraconfig.txt`. Where the file is looked for is not said; the
  example puts it beside `config.txt`.
- A note: "The `bootcode.bin` or EEPROM bootloaders do not support the
  `include` directive." Some settings (`gpu_mem`, `start_file`, others)
  take effect only in `config.txt` itself. `dtoverlay` is not in that
  list. On the CM5 the firmware is in the EEPROM (the comment of the
  ebuild of `uconsole-pi-firmware`), so whether its firmware reads
  `include` is to be seen on the device, not read.
- A missing file of `include`: the page says nothing.
- `include` and sections: the page says nothing. Of sections it says:
  "Filters of the same type replace each other"; "`[all]` ... resets all
  previously set filters".
- The order of `dtoverlay`: the page states no order for overlays; it
  does for `gpio` ("apply in order").
- A filter of the CM5 alone: "`[cm5]` | Compute Module 5 (also sees
  `[pi5]` contents)". `[pi5]` matches the 5, 500, 500+ and the CM5. So the
  included file takes `[cm5]`, and ends with `[all]` so that it leaves no
  filter behind it.

A test on the device, before the way is taken. `vclog -m` shows what
the firmware read (`hardware/notes/config-line-length.md` used it);
`vcgencmd get_config` shows a value the firmware took. `disable_splash`
only hides the rainbow square at the start, so it is safe to test with.

1. `/boot/test-include.txt`:
   ```
   [cm5]
   disable_splash=1
   [all]
   ```
   and `include test-include.txt` as the last line of `config.txt`.
   After a boot: `vclog -m | grep -i -E 'read|include'` shows that the
   file was read; `vcgencmd get_config disable_splash` gives 1: the file
   was read and `[cm5]` in it was taken. Then `[cm5]` changed to `[cm4]`
   and a boot: 0, the filter in the file works.
2. The file deleted, the line of `include` kept. After a boot: the
   system is up; `vclog -m` says what the firmware did with the missing
   file.
   If the boot stops here, the card is fixed from another computer: the
   line of `include` deleted from `config.txt` on the FAT partition.
3. Back: the line and the file deleted.

The order of overlays: our overlay changes nodes made by
`clockworkpi-uconsole-cm5`. That it is applied after it, as it comes
after it in the file, is seen in the test of the module itself (the node
`battery-power-supply` disabled), not here.

### One line

- The user: that is hard; what is to be added to `config.txt`?
- Answered: one line, in `[pi5]`, after
  `dtoverlay=clockworkpi-uconsole-cm5`:
  ```
  dtoverlay=uconsole-soft-battery
  ```
  The line can be in `config.txt` of `uconsole-pi-firmware` for good.
  The switch is then the file `/boot/overlays/uconsole-soft-battery.dtbo`:
  the package of the module installs it and takes it away. With no file
  the firmware does not find the overlay and goes on with the old way.
  That the firmware skips a missing overlay and boots is to be seen once
  on the device: the package of the module not installed, a boot,
  `vclog -m`. The way of `include` and its test are not needed.
- The user: add nothing to `config.txt`; only messages of `elog`. (D32)

### The values, from two logs

The user asked for the next open question in detail: the values of the
model (the step of the current for R, the points of the table) and of C'
(30 s, f in 0.5..2, 30 %, 10 %).

Read: two logs of `axp-log`, both to the silence of the AXP, one sample
a second:

- [cm5-discarge.jsonl.gz](../tools/axp-log/dump/cm5-discarge.jsonl.gz), 2026-10-24, the run of
  `hardware/notes/discharge-cm5.md`: mean 1602 mA;
- [cm5-performance-discharge.log.gz](../tools/axp-log/dump/cm5-performance-discharge.log.gz),
  2026-10-25, a heavier load: mean 2354 mA. No note tells of this run
  yet; what was run is not written down.

Made by `tools/log-r-noise-slope.py` and `tools/log-r-table.py` of this
repository. The voltage and the current are those of the battery in
sysfs (`bat_voltage_uv`, `bat_current_ua`).

| | 1.6 A | 2.35 A |
|---|---|---|
| charge out to the silence | 9067 mAh | 8355 mAh (−8 %) |
| the last 60 s before the silence | 3104 mV at 1939 mA | 3155 mV at 2870 mA |
| 3.2 V reached | 491 mAh before the end | 209 mAh before the end |
| steps of the current in 1 s, ≥ 100 mA | 14 | 1 |
| steps ≥ 30 mA | 50 | 16 |
| R, the median, steps ≥ 30 mA | 79 mOhm | 65 mOhm |
| R, the median, steps ≥ 100 mA | 87 mOhm | (one step) |
| noise of V + I × R, a mean of 30 s, p95 | 2.6 mV | 3.1 mV |

What follows:

- The end moves with the load more than "What 0 % is" guessed: 8 % less
  charge, not 3 %, at 2.35 A against 1.6 A. The voltage of the silence
  is not one value either: 3104 mV at 1.94 A, 3155 mV at 2.87 A. Two
  points fit a line of 55 mOhm to 3.0 V at no current; two points prove
  no line. The end of D21 (3.2 V) still comes before the silence in both.
- R: steps of 100 mA or more are rare under a steady load (14 in 5.7 h;
  1 in 3.7 h). Steps of 30 mA or more give more, with the median near
  the same (79 against 87 mOhm). A held step (the current stays for 10 s)
  gives the same R as a step of 1 s (87, 94 mOhm): the slow part of the
  polarization is small here. Proposed: steps of 30 mA or more, the
  median by a histogram of 5 mOhm bins (80 B); fewer than 10 steps: no R
  is learned in that run.
- The noise is small: 1-1.5 mV at 1 s, p95 under 3.2 mV at 30 s. The
  mean of 30 s of D23 stays.
- The slope of the curve, mV per 1 % of charge (V + I × R, 10 % bins),
  1.6 A / 2.35 A:

  | left | 100-90 | 90-80 | 80-70 | 70-60 | 60-50 | 50-40 | 40-30 | 30-20 | 20-10 | 10-0 |
  |---|---|---|---|---|---|---|---|---|---|---|
  | 1.6 A | 12.9 | 1.8 | 5.3 | 10.7 | 6.5 | 7.7 | 9.4 | 12.1 | 11.7 | 16.9 |
  | 2.35 A | 12.4 | 1.8 | 3.5 | 9.4 | 7.0 | 6.5 | 7.8 | 10.0 | 11.1 | 12.6 |

  At 90-80 % the curve is flat: 10 mV of error is 5 %. Below 60 % the
  slope is 6.5 mV per % or more: 10 mV is 1.5 % or less. The count, with
  a model of another load, is off by up to 8 % at the end. So the voltage
  can weigh from 50 %, not only from 30 %: proposed 0 at 50 %, full at
  20 %. Started earlier, the gap to close is smaller, so f stays in
  0.5..2.
- The table: against the curve of 0.5 % steps, a table of 21 points
  (5 %) is off by up to 1.7 % (near the top, where the curve bends); 41
  points (2.5 %) by 0.5 %. 41 points are 164 B in the module, under
  1 KB as text: the uevent and the files of runs hold them. Proposed: 41,
  a change of D22.
- An error found in D23: the formula of f was upside down. Written:
  f = (left by the voltage) / (left by the count). With the voltage
  saying "less is left", that f is under 1 and the level falls slower;
  the aim is the other way. Fixed: f = (the level shown) / (left by the
  voltage). The aim of D23 does not change.

### A third run

The user put a third log into this repository:
`20261108T162835Z-d0f849ba.jsonl` (UTF-8). It is moved to the other logs:
[20261108T162835Z-d0f849ba.jsonl.gz](../tools/axp-log/dump/20261108T162835Z-d0f849ba.jsonl.gz), with a line
in the index `hardware/tools/axp-log/dump/README.md`. What it is, from its records:

- 2026-11-08, 16:28 to 20:43 UTC; the CM5, our kernel
  `7.3.1-uconsole-cm5`; `charge_full_design` 9067000 in the device tree.
- From the end of a charge (4205 mV, `Charging`), then the charger off,
  down to the silence of the AXP.
- The load is a square: 4 CPUs for 10 min, 1 CPU for 20 min (records
  `event`, `load`). So the current steps by about 1 A many times.
- Records `fast` from 12788 s to the end, one each 0.105 s: the voltage
  and the currents of the ADC.
- At the silence: the tool saw the first failed read at 15284 s; the
  kernel logged "AXP silence watchdog: no answer, 1 of 6: -6" about 6.5 s
  later (it polls each 10 s), then 2 and 3 of 6, each 1 s; the record
  `end` at 15293 s. So patch 0010 is in this kernel and sees the
  silence. Its power off is not seen: axp-log powered the system off at
  its own 10th failed read (record `event`, `poweroff`), before the 6th
  of the kernel. The `axp-log.py` in `hardware` has no such power off: the
  log comes from a newer version of the tool.

The tools of this repository read it (they take UTF-8 now too):

| | 24.10, 6.12 | 25.10, 6.12 | 08.11, 7.3.1 |
|---|---|---|---|
| load | steady | heavier | square 1/4 CPUs |
| mean current | 1602 mA | 2354 mA | 1934 mA |
| charge out to the silence | 9067 mAh | 8355 mAh | 8204 mAh |
| the last 60 s | 3104 mV at 1939 mA | 3155 mV at 2870 mA | 3161 mV at 2452 mA |
| 3.2 V reached | 491 mAh before | 209 mAh before | 236 mAh before |
| steps ≥ 100 mA in 1 s | 14 | 1 | 364 |
| R, median, steps ≥ 30 mA | 79 mOhm | 65 mOhm | 82 mOhm |
| R, median, steps ≥ 100 mA | 87 mOhm | - | 84 mOhm |
| R, a step held 10 s / 30 s | 94 / 87 | - | 87 / 84 |
| noise of V + I × R, 30 s, p95 | 2.6 mV | 3.1 mV | 3.8 mV |

The slope of the curve, mV per 1 %, in this run: 12.9, 1.8, 3.3, 10.3,
6.6, 6.5, 8.0, 10.4, 9.8, 15.6 (from 100-90 % down to 10-0 %): the same
shape as the other two.

What it adds:

- R: with many steps, 82-84 mOhm; a step held 10 s or 30 s gives the
  same. The two runs with steps agree (79-87). The default of 87000 µOhm
  holds.
- The ADC: in the records `fast` the values change about once a second
  though they are read ten times a second. A sample of the module each
  1 s loses nothing.
- The silence comes at a steady voltage: in the last 60 s of `fast`, 3155
  to 3163 mV at 2421 to 2483 mA, no sag before the first failed read. So
  `V_end`, the last sample before the silence, is not a burst; the
  caveat of "The end by 3.2 V" does not hold for this run.
- The charge out does not follow the mean current: 8204 mAh at 1.93 A,
  8355 mAh at 2.35 A. The end came in a phase of 4 CPUs, at 2.45 A. What
  else moves it (the temperature: the PMIC 19.7-28.1 °C in this run, not
  known for the others; the age; the kernel) is not known. Runs differ by
  up to 10 %: a mean of runs (D29) is needed.
- The end of D21, 3.2 V, comes before the silence in all three runs, at
  209 to 491 mAh (2.5 to 5.4 %).
- The proposals of "The values, from two logs" stand: R by steps of
  30 mA or more; 41 points; the weight of the voltage from 50 % to 20 %
  (the slope is the same in the three runs).

### R: a constant, the AXP, or learned

- The user: will R be a constant, or taken from the AXP?
- Answered: neither, as planned.
  - Not from the AXP: its RDC (BA:BB) is a value of its gauge
    (`module.axp`); its unit is not known
    (`hardware/notes/battery-gauge.md`); the regmap gives it from the
    cache.
  - Learned by the module in each run, from what the AXP measures: the
    voltage and the current of the ADC at steps of the current. The run
    gives its R with its model; the program makes the mean of the runs
    (D29); the mean comes back at boot (D13). Through a discharge the R
    of the model in use stays the same.
  - A constant only with no model, or when a run has fewer than 10
    steps: `uconsole,resistance-micro-ohms` of the node of the module,
    87000.
- R is not the same through a discharge. The third run, steps of 30 mA
  or more, by the level left: 100-80 % 67 mOhm (201 steps), 80-60 % 71
  (479), 60-40 % 82 (1309), 40-20 % 84 (1185), 20-0 % 95 (505).
  - The voltage weighs from 50 % down (proposed), so R is taken from the
    steps below 50 % only: about 85-90 mOhm, not 82 of the whole run.
  - With one R there, the error near the end: 10 mOhm × 0.5 A of
    difference of the current = 5 mV; at 10-16 mV per 1 % that is under
    0.5 %. An R per point of the table would need steps at each point;
    a steady load gives too few. Proposed: one R.

### The end of the charge

The user asked for the next open question in detail: which register of
the AXP228 marks the end of a charge. (The values of the model, R and
the weight of the voltage still wait for an answer.)

Read: the five logs of `hardware/tools/axp-log/dump/` (index in its
README.md); each sample has the registers 0x00 and 0x01, read from the
bus.

- The two logs of a charge ([cm5-charge.log.gz](../tools/axp-log/dump/cm5-charge.log.gz), [cm5-charge2.log.gz](../tools/axp-log/dump/cm5-charge2.log.gz)) stop
  before the end of the charge: at their last sample the current is
  still 953 mA and 776 mA; 0x01 is 0x70 all the way, 0x00 is 0xc4.
- The two discharges that start on the charger after a full charge
  ([cm5-discarge.jsonl.gz](../tools/axp-log/dump/cm5-discarge.jsonl.gz), [20261108T162835Z-d0f849ba.jsonl.gz](../tools/axp-log/dump/20261108T162835Z-d0f849ba.jsonl.gz)) show the full
  state: 0x00 = 0xc4, 0x01 = 0x30, 4204-4205 mV, 12-39 mA into the cells.
- So bit 6 of 0x01 (0x70 → 0x30) is 1 while the charge runs and 0 when
  it is full, with the charger in (bit 7 of 0x00). The moment it falls is
  not in any log yet.
- The driver of now says `Charging` in the full state too (`bat_status`
  of both logs, 0x01 = 0x30): its status is not a sign of the end.
- The IRQ of the AXP works on this board: the log of 2026-11-08 counts
  interrupts of `axp22x_irq_chip` and of `axp20x-ac-power-supply`. No
  driver asks for the IRQ "charge done" (0x49, bit 2), so it is not
  counted.

Ways:

- (1) Bit 6 of 0x01, in the read the module makes each 1 s anyway: the
  marker is its fall from 1 to 0 while bit 7 of 0x00 is 1 (the charger
  in). Nothing more is read. The bit is 0 also when the charge stops for
  another cause: the temperature (TS), the timer of the charge. So the
  marker also asks the voltage to be 4.15 V or more: the full state is
  4.2 V.
- (2) The IRQ "charge done": the module asks the IRQ chip of the AXP for
  it (`regmap_irq_get_virq` on the data of the driver `axp20x`). No
  wait of 1 s, but a link to the inner data of another driver, and a
  second path besides the read of each 1 s.
- Proposed: (1). With it:
  - a boot on the charger in the full state (bit 6 is 0, the charger
    in, 4.15 V or more) counts as a marker at the probe: the cells are
    full now;
  - a charge that starts again on the charger (the cells fall to the
    voltage of a new charge, 4.1 V: VRCH of the datasheet, see "Why 50 mV under the full voltage") and ends again gives a
    new marker; the learning starts again (D14), as nothing is lost on
    the charger;
  - the charger out before the end: no marker, no learning in that
    cycle.
- To see on the device: a log of `axp-log` on the charger through the
  end of a charge: 0x01 from 0x70 to 0x30, the current and the voltage
  at that moment.

### The start of the discharge logs

The user: the logs of a discharge start with the cells in full; what can
be taken from that? Read: [cm5-discarge.jsonl.gz](../tools/axp-log/dump/cm5-discarge.jsonl.gz) (24.10),
[cm5-performance-discharge.log.gz](../tools/axp-log/dump/cm5-performance-discharge.log.gz) (25.10), [20261108T162835Z-d0f849ba.jsonl.gz](../tools/axp-log/dump/20261108T162835Z-d0f849ba.jsonl.gz)
(08.11), in `hardware/tools/axp-log/dump/`.

On the charger, in full (43, 54, 11 samples):

| | 24.10 | 25.10 | 08.11 |
|---|---|---|---|
| 0x00 / 0x01 / B9 | c4 / 30 / e4 | c4 / 30 / e4 | c4 / 30 / e4 |
| voltage | 4204-4205 mV | 4203-4204 mV | 4204-4205 mV |
| current into the cells | 12-50 mA, mean 21 | 21-47 mA, mean 29 | 16-39 mA, mean 22 |
| CPU busy | 37 % | 53 % | 2 % |
| status of the driver | Charging | Charging | Charging |

- The full state is the same in the three: the charger in (bit 7 of
  0x00), not charging (bit 6 of 0x01 = 0), 4.204 V. The charger feeds the
  system: the current of the cells stays near 20 mA whatever the CPU
  does.
- So the cells are near rest there: 4.204 V is the voltage at rest at
  100 %. It is the only point of rest the device gives.
- The driver says `Charging` in that state: its status is no sign.

The charger out (the next sample):

- 0x00 goes from 0xc4 to 0x00; 0x01 stays 0x30 to the end of the
  discharge. So bit 6 of 0x01 does not move at the start of a discharge;
  bit 7 of 0x00 does.
- The step of the current from about 20 mA to 1.2-1.8 A, from rest, at
  each start. R by it, (4204 − V) / ΔI:

  | after | 1 s | 5 s | 10 s | 30 s | 60 s | 120 s | 300 s |
  |---|---|---|---|---|---|---|---|
  | 24.10 | 71 | 70 | 72 | 77 | 82 | 92 | 107 |
  | 25.10 | 73 | 73 | 75 | 79 | 84 | 90 | 106 |
  | 08.11 | 70 | 74 | 76 | 81 | 85 | 93 | 109 |

  mOhm. From 60 s on the charge out moves the voltage too (at 1.4 A,
  60 s is 23 mAh, 0.25 %, about 3 mV at 12.9 mV per 1 %); taken off,
  about 80 at 60 s, 87 at 120 s, 95 at 300 s. So at 100 % the fast R is
  70-73 mOhm in all three runs, and the slow part of the polarization
  adds some 20 mOhm over minutes. The steps inside the run (third run,
  by level) gave 67 at 100-80 % and 95 at 20-0 %: R grows to the end.
- The first sample under load, 4068-4120 mV, is the first point of the
  table under load.

What it gives to the design:

- The marker of the full charge can be the full state, not its edge:
  each sample with bit 7 of 0x00 = 1, bit 6 of 0x01 = 0 and 4.15 V or more
  starts the learning again. The learning then starts in fact at the last
  full sample before the charger goes out; nothing is counted on the
  charger that matters (20 mA). A probe in the full state needs no case of
  its own. No log shows the edge 0x70 → 0x30, and none is needed.
- The voltage at rest at 100 %, 4.204 V in the three runs, is a check of
  a run: a run whose full state is far from it did not start full.
- R: the step at the start is clean and comes in each run, but it is R at
  100 %; the level uses R below 50 % (proposed). It stays a value to log
  with the run, not the R of the model.

### dmesg and the full state

- The user: will dmesg not be full of lines that the learning started or
  was dropped?
- Answered: with the marker as the full state, yes, if a line went with
  each start: the full state lasts each second the device is on the
  charger in full, for hours. So the lines go with a change of state, not
  with a sample:
  - the full state begins: one line; if a learning ran, the same line
    says it was dropped and how much was counted;
  - each sample in the full state starts the learning again, with no
    line;
  - the charger goes out from the full state: one line, "learning
    started", with the voltage at rest (the last full sample) and the
    first under load;
  - the full state ends by a new charge with the charger in: a line of
    `dev_dbg`, not seen by default;
  - the end: "learning done" and "AXP silent", once each.
  A cycle gives about four lines.
- How often the full state can begin again on the charger: when the
  cells fall to VRCH, 4.1 V by the datasheet (not the 4.0 V of
  `re-charge-voltage` in `battery@0`; see "Why 50 mV under the full
  voltage"). In the full
  state the cells take about 20 mA from the charger (the three logs), so
  they do not fall: hours or days.
- If the full state flickers at its edge (bit 6, the voltage near
  4.15 V), each change still gives a line. No log shows a flicker: the
  voltage is 4.204 V, far over 4.15 V. If one shows up, the line goes
  through `dev_info_ratelimited`; no other logic in the module (D12).

### The interface of the module

The user asked for the next question in detail. The open questions of
`plan.md` were each worked out above and wait for an answer; the next
part of the design not worked out yet is the interface between the
module and user space: the attributes, their units, the uevent, the keys
of the files. Proposed in `plan.md`, "The interface". The points that
needed a choice:

- Units: those of the power supply class (µV, µA, µAh, µWh); R in µΩ.
  The program and the rule move numbers as they are, with no change of
  unit.
- One value per file, as sysfs asks; the table as two lists of the same
  length (`model_table_uv`, `model_table_ua`), not one file of pairs.
- The model is many files, written one by one by udev. Taken file by
  file, the module would run for some ms on a half new model (a new
  `Q_full` with the old table). So the files are a draft, and a write of
  `1` into `model_commit` checks them together and takes them at once;
  with a bad value the model in use stays and the write fails with
  `-EINVAL`. udev writes `ATTR{}` in the order of the rule, so the commit
  is the last key of the rule.
- The run learned and the model in use are apart: `run_*` (read only)
  and `model_*`. Before, the plan put the run into `model_*` at `done`;
  that would change the model in use under the level, and mix the two
  meanings in one file. The program reads `run_*`.
- `status`: `Full` is the full state of the marker (bit 7 of 0x00, bit 6
  of 0x01 = 0, 4.15 V or more), not a level of 100 %; the driver of now
  says `Charging` there.
- The sign of `current_now`: as the ABI of the power supply class in
  7.3 says; to be read in `Documentation/ABI/testing/sysfs-class-power`
  of the tree before the code.
- The keys of the files of runs and of the output of `load`: the names
  of the attributes in capitals (`RUN_Q_FULL`, `MODEL_Q_FULL`), so the
  program maps a run to a model by the prefix only.

### The work, the lock, the silence

The user asked for the next question in detail. Not worked out yet: how
the module runs in time, what it locks, when it says the AXP is silent.
Proposed in `plan.md`, "The work and the lock"; drawn as a scheme on the
desk `uconsole-soft-battery-work` of showcase.

- How many failed reads make the silence: in the three logs to the
  silence (49,000 samples of 1 s), not one read failed before the
  silence; after it no read worked again (10, 193 and 881 samples to the
  end of each log). So 3 failed reads in a row (3 s) end it, and the work
  stops then. 0010 took 6, but with a poll of 10 s.
- Why the read of I2C is out of the mutex: on `i2c-gpio` a read is some
  ms of the CPU; a reader of sysfs (upower) would wait for it.
- Why `ktime`: a work of the system queue can come late; the charge is
  I × the real time between two samples, not × 1 s.
- Why `power_supply_changed()` only at a change of `status` or of 1 %:
  each call is a uevent `change` and a pass of udev over its rules; once
  a second would be 3600 passes an hour. 1 % is some minutes.

### 21 or 41 points

- The user: why are 41 points better; what changes?
- What the table does: it holds the voltage under load (and the current)
  at fixed steps of the charge out; between two points the module draws a
  straight line. Where the curve bends between two points, the line
  misses it. More points: shorter lines, less miss.
- The earlier figure (21 points: up to 1.7 %; 41: 0.5 %) was the worst
  place of the whole curve: near the top, 92-98 % left. But the voltage
  weighs only below 50 % (proposed); above it the table is used for one
  thing, the start level at a boot in the middle of a discharge.
- By part of the discharge (`tools/log-table-zones.py`, the three logs;
  the miss in mV, and in % of level by the slope there):

  | log | points | 100-50 % | 50-20 % | 20-0 % |
  |---|---|---|---|---|
  | 24.10 | 21 | 21.6 mV, 1.2 % | 2.4 mV, 0.2 % | 7.2 mV, 0.5 % |
  | 24.10 | 41 | 11.8 mV, 0.4 % | 1.7 mV, 0.2 % | 3.0 mV, 0.2 % |
  | 25.10 | 21 | 20.2 mV, 1.0 % | 2.2 mV, 0.3 % | 3.4 mV, 0.3 % |
  | 25.10 | 41 | 8.3 mV, 0.4 % | 1.1 mV, 0.1 % | 2.5 mV, 0.2 % |
  | 08.11 | 21 | 22.9 mV, 1.7 % | 9.4 mV, 1.0 % | 15.8 mV, 1.9 % |
  | 08.11 | 41 | 18.2 mV, 2.0 % | 9.4 mV, 1.0 % | 6.7 mV, 1.3 % |

- Below 50 %, where the level uses the voltage, 41 points gain 0.1-0.3 %
  in the steady runs. In the run of 08.11 the miss is about 1 % with both:
  it comes from the square load (V + I × R with one R), not from the
  points.
- Above 50 % 41 points gain about 0.6-0.8 % in the steady runs, for the
  start level at a boot only.
- The cost of 41: about 150 B more for each model in the module, longer
  attributes and files. Small, but there is no gain to pay for.
- So the proposal of 41 is taken back: 21 points stay, as D22. The
  earlier figure overstated the gain: it was the worst place, in a part
  of the curve the level does not use.

### The weight of the voltage, played on the logs

The user asked to go on by the points; point 2: the weight of the
voltage, 50 → 20 % against 30 → 10 % of D23.

Made: `tools/sim-level.py`. A model is made of one log as the module
would make it (21 points, R 87 mOhm, `Q_full` of that run); the level of
D23 is played over another log, sample by sample; the true level is the
charge left of the played run itself. The nine pairs of the three logs
(24.10 light, 25.10 heavy, 08.11 square), the level shown at the silence:

| model → run | count only | 30 → 10 % | 50 → 20 % | 60 → 20 % |
|---|---|---|---|---|
| a run on itself (3 pairs) | 0.0 | 0.0 | 0.0 | 0.0 |
| 24.10 → 25.10 | 8.2 | 8.0 | 8.1 | 8.1 |
| 24.10 → 08.11 | 7.3 | 7.8 | 7.5 | 7.4 |
| 25.10 → 08.11 | 0.0 (gap 1.7) | same | same | same |
| 08.11 → 25.10 | 1.4 | 1.2 | 1.3 | 1.3 |
| 25.10 → 24.10 | 0.0 (0 % 8.5 % early) | same | same | same |
| 08.11 → 24.10 | 0.0 (0 % 10.5 % early) | same | same | same |

- The weights change the level at the silence by 0.5 % at most. A wider
  f (1/20..20) changes nothing either.
- Why: the voltage says the same as the count. Model 24.10 on run 25.10,
  by the true level 50, 20, 10, 2, 0 %: by the voltage 55.0, 26.7, 16.8,
  10.0, 7.7 %; by the count 53.9, 26.3, 17.1, 9.7, 7.9 %. In all four
  crossed pairs the two agree within about 3 %.
- So the curve of the cells is the same in the three runs, once moved
  by I × R: the cells hold the same charge. What moves is the end: the
  AXP goes silent at another point of the curve. By the curve of 24.10 the
  silence of 25.10 (2.87 A at the end) comes with 7.7 % left, that of
  08.11 (2.45 A) with 5.9 %. The heavier the load at the end, the earlier.
- C' cannot see that: it closes a gap between the count and the voltage,
  and there is none. The proposal 50 → 20 % is taken back: it changes
  nothing. D23 stays as it is.
- The error left is the end, by the load at the end: up to 8 % with a
  model of a light run used at a heavy load, and 0 % reached 8-10 % early
  the other way. The mean of runs (D29) about halves it. To go further
  the end itself has to follow the load: an open question.

### The best end

The user: what is the best way for the end? Discuss.

What "best" means here. The two errors do not cost the same:

- a level over 0 % when the AXP goes silent: the program forces a power
  off at the silence (D19); the user saw some % left and loses the work
  not saved. This one is to be ruled out;
- 0 % before the silence: the device runs on at 0 % for some minutes;
  the user has time to save and plug in. This one is to be small.

Played on the logs (`tools/sim-end.py`, `tools/sim-end-mean.py`; R 87
mOhm, C' of D23). The end by a voltage `V_thr`: the module finds on the
table, moved to the current of now, the point where the voltage reaches
`V_thr`; C' steers the level to 0 % there; and the level is 0 % at once
when the mean of 30 s of the voltage is `V_thr` or under.

With the mean model of the two other runs (D29), each run played in its
turn:

| run played | end | at the silence | 0 % early | jump to 0 % | largest gap |
|---|---|---|---|---|---|
| 24.10 light | end of the table | 0.0 | 6.8 | 0.0 | 7.3 |
| 24.10 light | `V_thr` 3161 mV | 0.0 | 6.8 | 0.0 | 7.3 |
| 25.10 heavy | end of the table | **4.5** | 0.0 | 0.0 | 4.5 |
| 25.10 heavy | `V_thr` 3161 mV | 0.0 | 0.4 | 0.5 | 2.5 |
| 08.11 square | end of the table | **3.2** | 0.0 | 0.0 | 4.7 |
| 08.11 square | `V_thr` 3161 mV | 0.0 | 0.1 | 0.6 | 4.6 |
| 08.11 square | `V_thr` 3180 mV | 0.0 | 1.1 | 1.3 | 4.6 |

With the model of the deepest run alone (24.10) and `V_thr` 3161 mV: the
heavy runs end at 0.0 %, 0 % comes 0.1-0.4 % early, but the level is too
high by 6-8 % in the middle and falls by 0.9-2.0 % at once at the end;
the light run itself comes to 0 % 3.2 % early.

What it shows:

- The end of the table (the end as now) shows 3-4.5 % at the silence at
  a heavy load, even with the mean of runs. Ruled out by the first rule.
- `V_thr` at the highest `V_end` of the runs (3161 mV, 08.11) gives
  0.0 % at the silence in all three, 0 % only 0.1-0.4 % early at a heavy
  load, a fall at the end of 0.5-0.6 %.
- The cost: a light run after a model of heavier runs comes to 0 % 6.8 %
  early. That is the safe side. The level of the light run follows its
  own Q; the model of the heavy runs has no points past their end. Each
  light run raises the mean Q again (D29).
- Why the highest `V_end`, not the mean: the mean of the three is 3140 mV;
  the heavy runs went silent at 3155 and 3161 mV, over it. The highest
  only rises as heavier loads come; a load heavier than any run so far
  may go silent over it once, and that run then raises it.
- `V_thr` is the voltage as measured, not moved by I × R: the silence
  came at 3104 mV (1.94 A), 3161 mV (2.45 A), 3155 mV (2.87 A); no line
  through three points that do not lie on one.
- D21 already takes 3.2 V as the end with no model. With a model D21 says
  "its `V_end`"; the proposal makes that the highest `V_end` of the runs.
- The module: a second place on the table (the end at the current of
  now) besides the place of the voltage, and one comparison of the mean
  of 30 s. It is the level itself, not a guard (D12).
- Proposed: this end. The largest gap in the middle stays 2.5-4.6 % with
  three runs; more runs, a better mean.

### Suspend

- The user: the module is to take suspend into account; a suspend breaks
  the learning. (D33)
- Proposed for it (`plan.md`, "The work and the lock"):
  - at suspend the work is cancelled: the bus sleeps, and failed reads
    then are no silence (0010 did the same); a learning that runs is
    dropped, with one line in dmesg;
  - at resume the time of the last sample is set to now: else the first
    sample would count I × the time of the sleep;
  - the charge that went out in the sleep is not known: the AXP counts it
    in E2:E3, but the AXP is no store and its gauge is not used (D8,
    `module.axp`). So the level starts again by the voltage, as at boot.
  - Suspend on the CM5 is not in the kernel of Raspberry Pi yet
    (`uconsole/linux/notes/suspend-cm5.md`); the path is written but can
    not be tried on the device now.

### Why R

- The user: why is the resistance needed?
- What R is: the voltage of the cells under a current is lower than at
  rest by about I × R (the cells, the wires, the contacts; 82-87 mOhm by
  the logs). The AXP gives only the voltage under load. The same charge
  shows another voltage at another current: 1 A more is about 87 mV less,
  9-13 % of the level by the slope of the curve.
- Where R is used: the level by the voltage, when the current of now is
  not the current of the table. That is the start level at a boot or a
  resume, C' (the place of the voltage), and the place of the end at the
  current of now.
- Played on the logs, R = 0 against R = 87 mOhm, the mean model of two
  logs over the third:
  - the end (`tools/sim-end-mean.py`, `V_thr` 3161 mV): the same or
    better with R = 0. The silence comes at a voltage as measured, under
    load; the voltage of now, not moved, already carries the sag of the
    load. So the end does not need R.
  - the start level by the voltage alone (`tools/sim-start.py`), at each
    60 s of the run:

    | run | R | mean | largest | at I < 1.5 A | at I ≥ 2.2 A |
    |---|---|---|---|---|---|
    | 24.10 light | 0 | −1.6 | −8.4 | −0.4 | - |
    | 24.10 light | 87 | −8.1 | −9.7 | −8.6 | - |
    | 25.10 heavy | 0 | −3.2 | −14.2 | - | −0.8 |
    | 25.10 heavy | 87 | +5.0 | +7.3 | - | +4.8 |
    | 08.11 square | 0 | +5.3 | **+20.0** | +14.7 | +1.6 |
    | 08.11 square | 87 | +4.3 | +6.3 | +3.6 | +3.7 |

    The run of 08.11 is the one where the current changes (1 and 4 CPUs):
    with no R the start level moves by 13 % with the phase of the load,
    up to 20 % too high; with R it is +3.6 % or +3.7 % in either phase,
    6.3 % at most. In the steady runs R cannot show its use; the error
    left there is the gap of `Q` between the runs, not R.
- So R is needed for one thing: that a voltage read at any current tells
  the same level. For the end it is not needed.
- Learned or a constant: by the logs R is 82-87 mOhm in the runs, 67-95
  through a discharge (`R: a constant, the AXP, or learned`). An error of
  10 mOhm at 1 A of difference is 10 mV, 1-1.5 %. To learn it the module
  needs the steps, a histogram, a rule of 10 steps. Proposed: a constant
  of the device tree, 87000 µOhm, not learned; the module is smaller
  (D12). If a cold run shows another R, the learning can come later.

### R from the AXP

- The user: how can R be had? Can the AXP give it?
- The AXP has its own R: RDC, registers BA:BB. Bit 7 of BA turns its
  calculation on, bit 6 says it was found right; the value is 13 bits; the
  datasheets give no unit (`hardware/notes/battery-gauge.md`). E9 and EB
  set when it is worked out: after 180 s of a charge or a discharge, at a
  step of 300 mA or more (the start records of the logs: `rdc_wait_*_s`
  180, `rdc_current_ma` 300).
- In the logs (each sample reads BA:BB from the bus):

  | log | BA:BB | value | through the run |
  |---|---|---|---|
  | 24.10, 25.10, the charge of 24.10 (6.12) | c0 44 | 68 | the same from start to end |
  | 08.11 (7.3.1) | c0 4b | 75 | the same from start to end |
  | the device on 2026-10-24, a CM4 (`hardware/notes/battery-gauge.md`) | c0 5a | 90 | one read |

  Some single samples read another BB (0, 2, 3, 8, 13, 14, 15), with the
  sample before and after it the usual value: a read in the middle of an
  update, most likely.
- Against our R: the step from rest when the charger goes out gave 70-73
  mOhm (1 s) in the same runs; RDC 68 and 75. If its unit is 1 mOhm, RDC
  is the fast R at the top of the charge, within some %. That the unit is
  1 mOhm is a guess that fits two runs, not a fact of a datasheet.
- What RDC does not give: it does not move through a discharge (68 or 75
  from 100 % to the silence), while our R by steps grows from 67 to 95
  mOhm; the level by the voltage is used low, where R is 85-95 with the
  slow part of the polarization (a mean of 30 s). The fast R of the top is
  15-25 % under that.
- Other points: RDC is a value of the gauge of the AXP (`module.axp`: the
  gauge is not used); the regmap does not mark BA:BB volatile, so it gives
  the value of its cache, and a read in the middle of an update gives a
  wrong value.
- The ways to have R:
  1. a constant of the device tree, 87000 µOhm (proposed);
  2. RDC of the AXP, × an unit not known; against `module.axp`; it is the
     fast R of the top;
  3. learned by the module from the steps of the current below 50 % (the
     way proposed before);
  4. learned from the step at the start of each discharge (the charger
     out): clean, in each run, but it is the fast R of the top again
     (70-73).
- Proposed: 1. RDC may serve as a check, by hand: if it moves far from
  68-75 (an aged or a new cell), the constant is to be looked at again.

### R learned at the start of a run

- The user: can R be part of the model? Then: is learning R possible?
- Yes. Each learning starts at the same moment: the charger goes out from
  the full state. There the current of the cells steps from about 20 mA
  into them (rest) to 1.2-1.8 A out of them. The module sees that moment
  anyway; it starts the learning there.
- R by that step, from the logs: the voltage at rest (the mean of the
  last 5 samples on the charger) less the mean voltage of the first
  W seconds under load, over the mean current of those seconds plus the
  current at rest:

  | log | at rest | W = 10 s | W = 30 s | W = 60 s |
  |---|---|---|---|---|
  | 24.10 | 4204 mV, 21 mA in | 70.2 (ΔI 1408 mA) | 73.5 | 76.6 |
  | 25.10 | 4204 mV, 26 mA in | 73.4 (ΔI 1840 mA) | 76.0 | 78.8 |
  | 08.11 | 4204 mV, 21 mA in | 73.9 (ΔI 1794 mA) | 77.2 | 80.2 |

  mOhm. Three runs, three loads: within ±2 mOhm of each other.
- It grows with W: the slow part of the polarization comes in. The
  voltage of the level is taken as a mean of 30 s, and the level by the
  voltage matters low in the charge, where R by the steps was 85-95. So
  the longer W is the nearer: W = 60 s gives 77-80. The charge out in
  60 s (25-30 mAh, 0.3 %) moves the voltage by about 4 mV at the top of
  the curve: about 2 mOhm of the 77-80; it is left in.
- What is left: 80 against 85-95 low in the charge, 5-15 mOhm; at 1 A of
  difference of the current 5-15 mV, 0.5-1.5 % of the level.
- When it gives nothing: a step under 300 mA (an idle device at the
  moment the charger goes out); the 1.1 mV of the ADC is then 2-3 % of the
  drop. Then `run_r` is 0 and the program leaves it out of the mean.
- In the module: the voltage at rest (kept from the last full samples),
  the sums of V and I of the first 60 s, one division at the 60th
  second. No histogram, no search of steps.
- Proposed: R a part of the model, by this step, the mean of runs by the
  program (D29); with no run, 87000 µOhm of the device tree.
- The user: ok. (D34)

### The end, in full

The user asked for the next question that waits, in detail: the end by
the highest `V_end` of the runs ("The best end"). The whole of it, and
the points still to choose:

1. What a run gives: `V_end`, the voltage at the silence. Taken as the
   mean of the last 30 s, as the level compares a mean of 30 s; not the
   last sample. The logs: last sample 3100, 3151, 3157 mV; mean of 60 s
   3104, 3155, 3161 mV. The mean is a few mV higher, so on the safe side.
2. The threshold: `V_thr` = the highest `V_end` of the runs.
   - Of all valid runs since the last `reset`, not of the last 5 of the
     mean: a heavy run that falls out of the last 5 would drop the
     threshold, and the next heavy use would go silent over it. The
     highest only rises.
   - A margin of 10 mV over it. Played (the mean model of the two other
     runs): at 3161 mV 0 % comes 0.1-0.4 % early at a heavy load; at 3171
     mV 0.7-0.8 %, the fall at the end 0.4-1.0 %; at the silence 0.0 % in
     all. 10 mV is the noise of the mean of 30 s twice over (p95 2.6-3.8
     mV, "A third run").
   - With no run: 3.2 V (D21). Played with the curve of 24.10 alone: 0.0 %
     at the silence, 0 % 2.0-2.3 % early, a fall at the end of 0.9-3.3 %.
3. The place of the end: on the table moved to the current of now:
   V_t(x) − (I − I_t(x)) × R = `V_thr` (R of D34). At a heavier current
   the place comes earlier: by the table of 24.10, 98.3 % out at 1.6 A,
   91.8 % at 2.87 A ("What is it", the reply to the user).
4. The level: C' (D23) with "left" = from the place of the voltage of now
   to the place of the end, not to the end of the table. And 0 % at once
   when the mean of 30 s is `V_thr` or under.
5. Not taken: a line of `V_end` against the current ((в)): the three
   points do not lie on one; one threshold and the move by R do the work.
6. The risk left: a load heavier than any run so far may go silent over
   `V_thr` once. That run records its own `V_end`, and the threshold
   rises. Cold may do the same; no cold run is logged.
7. What it changes: D21 says "with a model the end is its `V_end`"; it
   becomes "the highest `V_end` of the runs since `reset`, + 10 mV". The
   program makes it in `load`: `MODEL_V_END` is the highest of `RUN_V_END`
   + 10 mV, not the mean (D29 takes the mean of the other values).

### The mean of V_end against the highest

- The user: if only the mean is taken, what are the problems?
- Played (`tools/sim-end-mean.py`): each run with the mean model of the
  two others, and `V_thr` the mean or the highest of their `V_end`:

  | run played | the other `V_end` | `V_thr` | at the silence | 0 % early |
  |---|---|---|---|---|
  | 24.10 light | 3155, 3161 | mean 3158 | 0.0 | 6.8 |
  | 24.10 light | | highest 3161 | 0.0 | 6.8 |
  | 25.10 heavy | 3104, 3161 | mean 3133 | **1.8** | 0.0 |
  | 25.10 heavy | | highest 3161 | 0.0 | 0.4 |
  | 08.11 square | 3104, 3155 | mean 3130 | **2.8** | 0.0 |
  | 08.11 square | | highest 3155 | **0.9** | 0.0 |
  | 08.11 square | | highest + 10 mV (3165, "The end, in full") | 0.0 | 0.5 |

- With the mean the heavy runs show 1.8-2.8 % at the silence: the
  forced power off comes while the user sees charge left.
- The mean gives nothing back: on the light run both come to 0 % 6.8 %
  early (that is the gap of `Q` between the runs, not the end).
- The mean falls as light runs come: most use is light, so the mean
  goes to the `V_end` of a light run (3104 mV), and each heavy use then
  ends with more % shown. The highest only rises.
- The run of 08.11 against the highest of the two others (3155) is the
  case of a load heavier than any run so far: 0.9 % at the silence. The
  margin of 10 mV covers it here (0.0 %).
- The user: take the highest, + 100 mV; then: better + 50 mV. (D35, D21
  changed)
- Played, each run with the mean model of the two others, `V_thr` the
  highest of their `V_end` plus the margin:

  | run | + 10 mV | + 50 mV | + 100 mV |
  |---|---|---|---|
  | 24.10 light | 0 % 6.8 % early | 6.8 % early | 8.6 % early |
  | 25.10 heavy | 0.8 % early | 2.8 % early | 6.2 % early |
  | 08.11 square | 0.5 % early | 2.4 % early, a fall of 2.0 % at the end | 4.5 % early |

  At the silence 0.0 % in all. With + 50 mV the threshold of now is
  3161 + 50 = 3211 mV, over the 3.2 V of D21 with no run: the end with no
  model comes a little later than with one. It is left so; no run says
  more yet.

### The marker of the full charge, in full

The user asked for the next question that waits, in detail: the marker
of the full charge as a state ("The end of the charge", "The start of
the discharge logs").

The state, read in the sample of each 1 s:

- bit 7 of 0x00: the charger is in (ACIN present);
- bit 6 of 0x01: 0, no charge runs;
- the voltage: near the voltage of the full charge.

Why each part:

- bit 6 alone is 0 in a discharge too (0x01 = 0x30 from the start to the
  silence in the three logs): with no charger it says nothing; so bit 7.
- bit 6 is 0 with the charger in also when the charge stops for another
  cause: a charger too weak for the load (the cells then give current and
  the voltage falls), the temperature of the cells (TS), the timer of the
  charge. The voltage rules out the first and most of the others; a stop
  by the temperature or the timer near the full charge would give a
  marker a little early, with the cells near full. That is left.
- The voltage: the logs show 4204-4205 mV in the full state. Proposed
  first 4.15 V; better as a part of the device tree: `voltage-max-design`
  of `battery@0` − 50 mV. Then a charge to 4.1 V, set by the device tree to
  spare the cells, still gives a marker (4.05 V); a fixed 4.15 V would
  give none, and no learning would ever start.

Why the state and not its edge:

- the edge (bit 6 from 1 to 0) is in no log; the state is in all three;
- a boot or a resume on the charger in full needs no case of its own;
- the learning starts again at each sample of the state, so it starts in
  fact at the last full sample before the charger goes out; the count on
  the charger in full is about 20 mA, nothing.

The cases:

| case | what the marker does |
|---|---|
| full on the charger for hours | the state lasts; the learning starts again each 1 s, silently (dmesg: one line when the state begins) |
| the AXP charges again on the charger (the cells fell to VRCH = VTRGT − 0.1 V, 4.1 V; see "Why 50 mV under the full voltage") | the state ends (a line of `dev_dbg`), then begins again at the end of that charge |
| the charger goes out from the full state | the learning runs from the last full sample; one line |
| the charger in again in the middle of the discharge, out again before the full charge | the learning goes on, the count net (in − out) |
| the charger in again, and the charge ends in full | the state begins: the learning is dropped (one line) and starts again |
| the charger out before the full charge | no marker: no learning in that cycle |
| a boot or a resume on the charger in full | the state at once: as above |

What the logs do not show: the full state for hours, and a new charge on
the charger after it; the three logs have 11-54 s of it each. The
behaviour above follows from the registers, not from a log.

### On the drivers of the AXP

- The user: the plan is a poll of the AXP of our own; can the data of the
  kernel drivers of the AXP be used? What is needed in the kernel; what
  is to be turned off?
- First, what the plan was: no I2C of our own. The module reads by the
  regmap of `axp20x` (the MFD), with its lock; but the poll and the
  registers are its own, and it finds the AXP by its compatible from a
  node of its own (an overlay of its own, D5).
- What the drivers of 7.3 give (`kernel/linux.git`, branch `uconsole-7.3`;
  `bcm2712_defconfig` has all of them `=m`: `MFD_AXP20X`,
  `MFD_AXP20X_I2C`, `AXP20X_ADC`, `CHARGER_AXP20X`, `BATTERY_AXP20X`,
  `AXP20X_POWER`, `IIO`, `SENSORS_IIO_HWMON`):
  - `axp20x` (the MFD): the regmap and the IRQ chip; it makes a platform
    device for each cell; the cell of the battery is named
    `axp20x-battery-power-supply`, compatible
    `x-powers,axp221-battery-power-supply`, with no IRQ
    (`drivers/mfd/axp20x.c`, `axp221_cells`);
  - `axp20x_adc` (IIO): the channels of the battery, and a map for one
    consumer: `IIO_MAP("batt_v", "axp20x-battery-power-supply", "batt_v")`,
    the same for `batt_chrg_i`, `batt_dischrg_i` (`axp22x_maps`). A driver
    bound to the device of that name gets them by
    `devm_iio_channel_get(dev, "batt_v")`, with no node of the device tree;
    that is how `axp20x_battery` gets them;
  - `axp20x_ac_power`: the power supply `axp20x-ac`, `online` by the IRQs
    ACIN_PLUGIN and ACIN_REMOVAL, `power_supply_changed()` at each. A power
    supply that it supplies gets `external_power_changed()` at once;
  - no driver tells bit 6 of 0x01 (charging) but `axp20x_battery`
    through its `status`, and its status is no sign ("The start of the
    discharge logs").
- So another way: our driver binds to the cell of the battery of the MFD,
  in place of `axp20x_battery`:
  - the device is named `axp20x-battery-power-supply`: the IIO channels
    come by the map, the overlay of the CM5 is not touched;
  - the parent is the MFD: `dev_get_regmap(dev->parent)` for 0x00, 0x01
    and the writes of the set up;
  - the node of the cell has `monitored-battery = <&battery>`:
    `power_supply_get_battery_info()` gives the current of the charge,
    the voltages, the capacity of design of `battery@0`, with the
    changes of `clockworkpi-custom-battery`;
  - the charger in or out: by `external_power_changed()` from
    `axp20x-ac`, if our power supply is named as supplied by it; or by
    bit 7 of 0x00 in the poll, as now. The poll stays for the sample of
    each 1 s anyway.
- What is to be turned off: only `axp20x_battery`. Both drivers would
  match the same compatible; udev loads both by the alias, and the first
  to probe takes the device. Ways:
  - the package of the module installs
    `/etc/modprobe.d/uconsole-soft-battery.conf`: `blacklist
    axp20x_battery`; a blacklist stops the load by the alias;
  - or `# CONFIG_BATTERY_AXP20X is not set` in `uconsole.config` of the
    kernel: sure, but the package of the kernel then depends on our
    package for a battery at all.
  Proposed: the blacklist, in our package; removed with it, the old way
  comes back by itself.
- What is needed in the kernel: nothing new. 0010 goes (D4); 0002 (a fix
  of `axp20x_battery`) is then not used, and stays in the series
  (`kernel.series`).
- What goes from our plan: the overlay `uconsole-soft-battery.dtbo`, the
  node `uconsole,soft-battery`, the search of the AXP by its compatible,
  the line of `config.txt` and its `elog` (D32), the turning off of the
  node by the device tree (D5). The values of D21 and D34 of the device
  tree (`uconsole,end-microvolt`, `uconsole,resistance-micro-ohms`) have no
  node then: they become parameters of the module.
- What it costs: two drivers for one compatible, kept apart by a
  blacklist; with no blacklist, which binds is a race. The ADC by IIO is
  three reads of the bus in place of one of 6 bytes; at 1 s, nothing.

### A cell of the MFD; the battery off by the device tree

- The user: what is a cell of the MFD; can the battery be turned off by
  the device tree? The aim: change the order of the drivers as little as
  can be, and load our module by the device tree or a blacklist, with the
  least change of the kernel and of the drivers there are.
- A cell. The AXP228 is one chip with many functions: regulators, an
  ADC, a charger with its gauge, a power key, GPIO. Its kernel driver is
  an MFD (multi-function device): `axp20x` binds to the chip on I2C, makes
  its regmap and its IRQ chip, and makes one platform device for each
  function, a cell (`struct mfd_cell`: a name, a compatible, IRQs). Each of
  those devices then gets a driver of its own: `axp20x_adc`,
  `axp20x_ac_power`, `axp20x_battery`, ... The cell takes the child node of
  the PMIC with its compatible (`drivers/mfd/mfd-core.c`, from line 194):
  its driver reads the properties of that node (`monitored-battery`).
- What the device tree can do with the cell of the battery
  (`mfd-core.c` of `uconsole-7.3`):
  - `status = "disabled"` on `battery-power-supply`: no device is made
    for the cell at all. `axp20x_battery` does not bind; but our driver
    has no device either: it needs a node of its own, made by an overlay
    of its own (the way of D5), and it loses the device name of the IIO
    map and the parent regmap.
  - another compatible on that node: the cell finds no node; the device
    is still made, with no node ("Failed to locate of_node"), and
    matches `axp20x_battery` by its name; that driver then stops at
    `of_device_is_available(NULL)` (`-ENODEV`). Our driver would have a
    device with no node to bind to, by the name only, against
    `axp20x_battery`. Not clean.
  - The device tree turns the cell off or on; it does not give the cell
    to another driver.
- So to give the cell to our driver, with nothing changed in the kernel
  or in the device tree:
  - (a) a blacklist: `blacklist axp20x_battery` in
    `/etc/modprobe.d/uconsole-soft-battery.conf` of our package. Our
    driver has the same compatible in its `of_match_table`; udev loads
    the modules by the alias of the device; `axp20x_battery` is not
    loaded, ours binds. A blacklist stops a load by the alias only; a
    `modprobe axp20x_battery` by hand would still load it, but it would
    find the device taken.
  - (b) `driver_override` of the device, set by a rule of udev before the
    rule that loads the modules (`80-drivers.rules`): only our driver may
    bind to that one device; nothing is blacklisted. More parts than (a),
    and an order of rules to keep.
- The order of the drivers stays as it is: `axp20x` makes the cells,
  udev loads `axp20x_adc`, `axp20x_ac_power`, the regulators, and our
  module in place of `axp20x_battery`. If the IIO channels are not there
  yet at our probe, `devm_iio_channel_get()` gives `-EPROBE_DEFER` and the
  kernel calls the probe again later, as it does for `axp20x_battery`.
- Proposed: (a). No change of the kernel, of its drivers, of the device
  tree, of `config.txt`; one file of modprobe in our package.
- The user: `axp20x_battery` is a module of its own, or a part of the
  driver? Answered: a module of its own, `axp20x_battery.ko`
  (`CONFIG_BATTERY_AXP20X`, `drivers/power/supply/axp20x_battery.c`,
  `module_platform_driver`); the MFD only makes the device of its cell.
  The other drivers of the AXP do not depend on it.
- The user: yes, take `blacklist axp20x_battery`. (D36; D5 replaced; D21,
  D26, D32, D34 noted)

### A conflict in Kconfig

- The user: can Kconfig say that the module conflicts with
  `axp20x_battery`?
- Our module is not in the tree of the kernel: it is built out of the
  tree, by `linux-mod-r1`, against `/usr/src/linux` (D6). Such a module
  has no Kconfig; Kconfig is read only for the code of the tree. So no.
- In the tree it would be `depends on BATTERY_AXP20X != y`. Not
  `depends on !BATTERY_AXP20X`: that also forbids `=m`, which the
  defconfig has, so the kernel would have to change.
- What the conflict really is: `axp20x_battery` built in (`=y`). Then it
  binds at boot before any module, and a blacklist does nothing. With
  `=m` (now) the blacklist is enough.
- What does the same for a module out of the tree:
  - the ebuild: `linux-info` reads the `.config` of the kernel; with
    `CONFIG_BATTERY_AXP20X=y` the ebuild stops with a message
    (`linux_chkconfig_builtin BATTERY_AXP20X`);
  - the source: `#if IS_BUILTIN(CONFIG_BATTERY_AXP20X)` and `#error`: a
    build by hand against such a kernel fails too.
  Both are checks of the build, not logic in the module (D12).

### The module in the tree, put off

- The user: put off the module as a module of the kernel (not a package
  of its own), and what goes with it. Written into
  `/workspace/plans/uconsole-soft-battery-in-tree.md` (`plans` of
  `/workspace/AGENTS.md`); a line in `plan.md`, "Open questions".

### dmesg, the list after D33-D36

The user asked for the next question that waits, in detail. The marker
of the full charge is worked out above and gains nothing from D36 but
the source of `voltage-max-design` (`power_supply_get_battery_info()` on
the cell). Next: the lines of dmesg; the list was made before D33-D36 and
is made again in `plan.md`, "Messages of dmesg". What changed:

- the prefix: the device is now the cell of the MFD, so a line reads
  `uconsole_soft_battery axp20x-battery-power-supply: ...`; a grep by the
  name of the driver finds them;
- out: `loaded: AXP228 at 3-0034` (no search of the AXP), `model made`
  (the model of the run is in the line of `learning done`);
- in: R at the 60th second of a learning (D34), or why there is none;
  the level at 0 % by the voltage (D35); suspend (D33); the level shown at
  the silence in both lines of the silence, so each run tells the error of
  the end;
- the start level at a new model and at resume, not only at the probe;
- a failed read that is not the silence: `dev_warn_ratelimited`.

In a cycle: full, started, R, (0 % by the voltage), silent, done: about
six lines. On the charger in full for days: one line, and two more at each
new charge on the charger (one of them `debug`).

### Why 50 mV under the full voltage

- The user: why is the marker of the full charge 50 mV under?
- From the datasheet of the AXP228 (`hardware/docs/x-powers/text/axp228-v1.1.txt`):
  - the target voltage of the charge, VTRGT: 4.2 V, −0.5 % .. +0.5 %
    (line 449): 4.179-4.221 V on another chip;
  - it can be set to 4.1, 4.2, 4.22, 4.24 V (REG33[6:5], line 1867);
  - "AXP228 will automatically adjust the charge target voltage when
    external power voltage is low" (line 913): a weak charger may end the
    charge lower;
  - the charge starts again by itself at VRCH = VTRGT − 0.1 V (line 915):
    4.1 V, not the 4.0 V of `re-charge-voltage` in `battery@0` that
    "The marker of the full charge, in full" and "dmesg and the full
    state" named; the AXP does it by its own rule;
  - the end of the charge: the current under 10 % or 15 % of the charge
    current in the phase of constant voltage (IEND, line 461);
  - the ADC of the battery voltage: a step of 1.1 mV (line 1135); no
    accuracy given.
- On this device the full state reads 4203-4205 mV (three logs).
- So the threshold sits between two bounds:
  - under the lowest full voltage a chip may have: 4.2 V − 0.5 % =
    4.179 V, less what the ADC may be off. 4.15 V leaves 29 mV for the ADC
    and a lowered target;
  - over the voltage where the AXP charges again, 4.1 V: under it the
    state would hold through the whole time from the end of a charge to
    the next one, and catch more of the stops that are not a full charge.
- What a false marker costs: bit 6 = 0 with the charger in also when the
  charge is stopped by the temperature, the timer or a weak charger. If
  that happens at a voltage over the threshold, the learning takes "full"
  for cells that are not quite full. Near the top the voltage at rest moves
  about 13 mV per 1 % of charge (4204 mV at 100 %, about 4074 mV at 90 %
  by the gauge of the AXP, `hardware/notes/discharge-cm5.md`): 50 mV under
  is about 4 % of charge at most; 100 mV, 8 %; 20 mV, 1.5 %.
- 50 mV is a round value, not a measure. 30 mV would bound a false
  marker to about 2 % and still clear the −0.5 % of VTRGT by 9 mV; 50 mV
  gives more room for the ADC and a lowered target. Proposed: 50 mV,
  `voltage-max-design` − 50 mV (4.15 V for 4.2 V); a parameter of the
  module, `full_margin_uv`, if it is to be moved.

### How the system learns of a full charge now

- The user: how does the system get the news that the battery is full,
  now?
- It does not get news; it reads `status` when it asks, and `status`
  never says `Full` on the charger. From `axp20x_battery.c` of
  `uconsole-7.3`, `POWER_SUPPLY_PROP_STATUS`:
  1. bit 2 of 0x00 (`AXP20X_PWR_STATUS_BAT_CHARGING`, the direction of the
     current of the cells, 1 = into them): `Charging`;
  2. else a current of discharge not 0 (IIO `batt_dischrg_i`):
     `Discharging`;
  3. else B9, the percent of the gauge of the AXP, = 100: `Full`; else
     `Not charging`.
  In the full state the cells take 12-50 mA from the charger (the three
  logs): bit 2 of 0x00 is 1 (0x00 = 0xc4), so step 1 gives `Charging`.
  That is the `Charging` of `bat_status` in the full state of the logs.
  `Full` comes only with no current at all, and with the gauge of the AXP
  at 100 %.
  The driver reads the direction of the current, not bit 6 of 0x01 (the
  charge runs), which the AXP clears at the end of the charge.
- No news: `axp20x_battery` asks for no IRQ and never calls
  `power_supply_changed()`, so its values change with no uevent. The IRQ
  "charge done" of the AXP is asked for by no driver. `axp20x_ac_power`
  has the IRQs of the charger in and out and sends a uevent for
  `axp20x-ac` at each; it names no power supply it supplies, so the
  battery gets no `external_power_changed()`. upower sees the uevent of
  `axp20x-ac`, reads all again then, and reads the battery again by its
  own timer between.
- What our module does in place of it (D36, "The interface"):
  - `status`: `Charging` while bit 6 of 0x01 is 1; `Full` in the full
    state of the marker; `Not charging` with the charger in, bit 6 = 0 and
    the voltage under the threshold (a stop that is not a full charge);
    `Discharging` with no charger;
  - `power_supply_changed()` at each change of `status` and at each 1 %
    of level: a uevent each time, so upower learns of the full charge at
    the second it is seen, not at its next timer.
- The user: was this not decided already? Yes: D15 says the list of
  `plan.md`; the list after D33-D36 and the rule of a line at a change of
  state are written into D15 now.

### Two rules of the module; the review

- The user: the module is to weigh as little as it can on the running
  system: as few locks as it can, the interfaces of the drivers there are
  (D37); and to be small and easy to read (D38). In `AGENTS.md` as
  `module.impact` and `module.small`.
- What D37 changes, proposed (`plan.md`, Q1): the charger in or out from
  `axp20x-ac`. The class calls `external_power_changed()` of a power
  supply that names the changed one in its `supplied_from`
  (`__power_supply_is_supplied_by`, `drivers/power/supply/power_supply_core.c`
  of `uconsole-7.3`); `axp20x_ac_power` calls `power_supply_changed()` at
  the IRQs of the charger in and out. So our power supply gets the change
  with no read of 0x00, and needs no change of `axp20x_ac_power`. Bit 6 of
  0x01 is read only while the charger is in. In a discharge, the most of
  the time, the work does the three reads of IIO and nothing more.
- The user: read the plan and the answers again, find what does not
  agree, mark what is decided, list what is not answered. Done in
  `plan.md`: it is written again, each point with its decision or its
  question Q1-Q7; what did not agree is in "Fixed on the review". One
  fact of a decision was wrong: D21 named the run of 2026-11-08 for the
  default curve; it is the run of 2026-10-24.

### Q1: how axp20x_battery does it

- The user: Q1, how is it done in `axp20x_battery`?
- `axp20x_battery.c` of `uconsole-7.3` (without 0010, which adds the work
  of its watchdog): no work of its own, no IRQ, no `supplied_from`, no
  `external_power_changed()`, no `power_supply_changed()`. It reads only
  when it is asked: each `get_property` reads the registers or IIO then,
  in the context of the reader (upower, a read of sysfs). No lock of its
  own; only the locks of the regmap and of IIO.
  - `present`: bit 5 of 0x01 (the battery is there);
  - `status`: bit 2 of 0x00 (the current goes into the cells) →
    `Charging`; else the current of discharge (IIO) ≠ 0 → `Discharging`;
    else B9 (the gauge of the AXP) = 100 → `Full`, else `Not charging`;
  - `current_now`: bit 2 of 0x00 chooses the IIO channel of charge or of
    discharge;
  - `capacity`: B9;
  - `voltage_now`: IIO.
  It does not look at the charger at all: it reads the direction of the
  current of the cells. It never says `Full` on the charger (the cells
  take 12-50 mA in the full state).
- What can be taken from it (D37):
  - the reads at the time of a `get_property` for what needs no count:
    `present`, `voltage_now`, `current_now`;
  - not the rest: the count needs a sample each 1 s, so our work samples
    IIO anyway, and `status` and the level come from the last sample.
- A way with no read of 0x01 at all, by what the work has anyway: the
  full state = the charger in (`axp20x-ac`, by `external_power_changed()`)
  + the current into the cells under 100 mA + the voltage at least
  `voltage-max-design` − 50 mV. The AXP ends a charge when the current falls
  under 10 % or 15 % of the charge current, IEND (the datasheet, line
  461): 210 or 315 mA at 2.1 A; in the full state the logs show 12-50 mA.
  100 mA lies between. The charge logs stop at 953 and 776 mA, before
  the end: the moment of the end itself is in no log, so the current of
  the last part of a charge is known from the datasheet only.
  - for: no regmap of the parent at all in the work; only the
    interfaces of the drivers (D37);
  - against: the AXP's own word (bit 6) is left for a guess of ours by
    the current; the risk of a weak charger near the full charge is the
    same with both (about 4 % at most).
- The user: the AXP says the current of the charge is 0 when the cells
  are full; can that be used?
- In the logs it is not 0: the IIO channel of the charge in the full state
  (0x00 = c4, 0x01 = 30, 4204-4205 mV), the log of 08.11, the 11 samples
  before the charger went out: 16, 18, 19, 20, 21, 23, 30, 39 mA
  (`hwmon5 axp_hwmon`, `curr1_input`); the two other logs 12-50 mA
  (`bat_current_ua`). The full state in the logs lasts 11-54 s only; that
  it falls to 0 after a longer time is not in any log.
- So the current of the charge can be used, but as a bound, not as 0:
  "under 100 mA" holds 12-50 mA and 0 alike; "= 0" would never hold in the
  three logs, and no learning would start.
- The user: what is D37? It is the rule the user gave: the module weighs
  as little as it can on the running system, as few locks as it can, the
  interfaces of the drivers there are. Written as D37 (D38: small and easy
  to read), and in `AGENTS.md` as `module.impact`, `module.small`.
- The user: yes, the current of the charge under 100 mA. (D39)

### What starts the learning

- The user: how is it decided that a discharge began (the learning
  started), and not that the current swings?
- Not by the current. The start is the edge of the charger going out:
  `axp20x_ac_power` gets the IRQ ACIN_REMOVAL, calls
  `power_supply_changed()` for `axp20x-ac`, and the class calls our
  `external_power_changed()`; `online` goes from 1 to 0. That is one edge
  of a pin of the PMIC, not a value that swings.
- The learning starts at that edge if the last sample before it was in
  the full state. Each sample in the full state restarts the learning, so
  at the edge it holds the count from the last full sample: one second at
  most of the charger; at 20 mA, nothing.
- Swings while the charger is in: a burst of load can take more than the
  charger gives; the cells then give current for some seconds and their
  voltage sags. Those samples are not in the full state (the voltage under
  the threshold, or the current not of the charge); the full state comes
  back with the next sample after the burst. `online` does not move, so no
  learning starts. If the charger goes out in such a second, the learning
  starts from the last full sample, a second or two before: the count
  holds it.
- Swings at the end of a charge: the AXP ends the charge at 210-315 mA
  (IEND) and the current falls to 12-50 mA (the logs). It goes through
  100 mA once. The voltage there is 4.20 V, 50 mV over the threshold.
- A charger that goes out and in again (a bad cable): each out starts a
  learning only from the full state; an in starts a charge, the current
  is over 100 mA, the state is not full; when the charge ends the full
  state comes back and the learning starts again at the next out. In the
  middle of a discharge an in and an out start nothing; the count goes on,
  net.
- What the edge needs of the module: `external_power_changed()` runs in
  the work of the class; it reads `online` of `axp20x-ac`
  (`power_supply_get_property`) and, under our mutex, notes the edge and
  its time; the work of the next second does the rest. No read of the
  PMIC of our own.

### Q1: bit 6 of 0x01 by the driver; the bus or the cache

- The user: Q1, check the register of the AXP too (by the driver); is it
  a read of the bus or of a cache?
- By the driver is by the regmap of `axp20x` (`dev_get_regmap(dev->parent)`);
  no driver has an interface for bit 6. The regmap of the AXP22x has a
  cache (`REGCACHE_MAPLE`, `axp22x_regmap_config`), but 0x00-0x01 are in
  `axp22x_volatile_ranges` (`AXP20X_PWR_INPUT_STATUS` ..
  `AXP20X_PWR_OP_MODE`, `drivers/mfd/axp20x.c` line 138 of
  `uconsole-7.3`): a read of a volatile register always goes to the bus.
  So each read of 0x01 is one transfer on I2C. The registers that are not
  volatile (E0:E1, BA:BB, the table C0..DF) come from the cache.
- The bus is `i2c-gpio` on GPIO0/1 of RP1, `i2c-gpio,delay-us = <2>`
  (the overlay `clockworkpi-uconsole-cm5`): the CPU drives each bit and
  waits in between. A read of one register is about 38 bits; with the
  ways to the GPIO of RP1 over PCIe, some hundred µs to about 1 ms of the
  CPU. (axp-log reads about 80 registers and files in 137-162 ms a sample,
  from user space.)
- The same bus serves the reads of IIO (each channel one transfer of 2
  bytes, `axp20x_read_variable_width`), `axp20x-ac` (0x00 at each of its
  `get_property`), the regulators and the IRQ of the AXP.
- Proposed for Q1, with the user's word to check the register too:
  - the work reads 0x01 only while the charger is in: one transfer a
    second on the charger, none in a discharge;
  - the full state = D39 and bit 6 = 0: the word of the AXP that the
    charge is over, and the current and the voltage that agree;
  - `status` from it: `Charging` while bit 6 = 1; `Full` in the full
    state; `Not charging` with bit 6 = 0 and not full (a charge stopped
    by the AXP for another cause); `Discharging` with no charger;
  - `get_property` reads no register: it gives the last sample. That
    matters: a uevent of a power supply reads each of its properties
    (`power_supply_uevent`), and `power_supply_changed()` sends one; a
    driver that reads the bus in `get_property` does all those reads at
    each change.

### How upower tells full from charging

- The user: how then does upower tell that the battery is full and not
  charging?
- Read: the source of UPower, `git clone --depth 1
  https://gitlab.freedesktop.org/upower/upower.git`, commit `bc6b3200b28d`
  (2026-11-12); the page of the web refused a robot, git did not.
- `up_device_supply_get_state()` (`src/linux/up-device-supply.c`) reads the
  file `status` of the battery as it is:
  `Charging` → charging; `Discharging` → discharging; `Full` → fully
  charged; `Not charging` → pending charge; `Empty` → empty; `Unknown` or
  none → unknown.
- Then, in `src/linux/up-device-supply-battery.c`: if the state is not
  "fully charged" and `current_now` < 0, the state is "discharging". The
  comment there names `axp20x-battery`: "the kernel reports status =
  charging but the battery actually discharges when connecting a
  charger".
- Then, in `up_device_battery_report()` (`src/up-device-battery.c`):
  "unknown" at `capacity` ≥ 90 % (`UP_FULLY_CHARGED_THRESHOLD`) becomes
  "fully charged", under 1 % "empty"; "pending charge" at 90 % or more
  becomes "fully charged" ("Some devices keep reporting PENDING_CHARGE even
  when full").
- When it reads: at each uevent of a power supply, and by a timer, 30 s
  (`UP_DAEMON_SHORT_TIMEOUT`), 5 s while it works out an estimate, 1 s for
  5 s after an event when the state is unknown (`src/up-constants.h`).
- So now, with `axp20x_battery`: the full state on the charger gives
  `status` `Charging` (the cells take 12-50 mA in), `current_now` > 0:
  upower says "charging", at 100 %.
- With our module:
  - the full state gives `status` `Full`: upower says "fully charged"
    by the first rule, at once, since `power_supply_changed()` sends a
    uevent at the change;
  - `Not charging` (the AXP stopped the charge, not full) at 90 % or more:
    upower says "fully charged" by its quirk; under 90 %, "pending
    charge";
  - `current_now` must be negative in a discharge, as `axp20x_battery`
    gives it (the logs: `bat_current_ua` −1395000 at the start of the
    discharge): upower takes a negative current for "discharging" whatever
    `status` says. That settles the sign that the plan left to read.
- The user: take B. (D40)

### Q2: why three, how often, how long a try takes

- The user: Q2, why three fails? How often is the AXP asked; how long does
  a try to reach it take?
- Why three: in the three logs to the silence (about 49,000 samples of
  1 s) not one read failed before the silence, and none worked after it
  (10, 193, 881 failed samples to the end); the error was always −6
  (`-ENXIO`, no answer to the address). By the logs one fail would do. But
  a false silence powers a sound system off and ends a learning with a
  wrong capacity; `i2c-gpio` is a bus driven by the CPU, and a single
  glitch is in no log but not ruled out. Three samples ride over one or
  two. More than three costs some seconds before the power off; the CM5
  ran 3 min past the silence in the run of 24.10, so a few seconds do not
  matter to the cells. (0010 took 6 at a poll of 10 s; axp-log powered off
  at its 10th.)
- Proposed with it: a sample counts as failed only when all its reads of
  IIO give `-ENXIO`; another error or a part failed is a line
  `ADC read failed` (rate limited) and the sample is skipped. The number a
  parameter, `silent_samples`, 3.
- How often: one sample each 1 s: three reads of IIO (the voltage, the
  current of the charge, of the discharge), each one transfer on the bus
  (`axp20x_read_variable_width`, 2 registers); 0x01 one more, only on the
  charger under 100 mA (D40).
- How long, from the code of `uconsole-7.3`:
  - the bus: `i2c-gpio`, `i2c-gpio,delay-us = <2>` (the overlay), no
    `i2c-gpio,timeout-ms`, so the timeout of the clock is 100 ms
    (`i2c-gpio.c`, `HZ / 10`); `i2c-algo-bit` sets `adap->retries = 3`
    (line 650): an address with no answer is tried 4 times
    (`try_address`), with a stop, 2 µs and `yield()` between;
  - a read that works: about 46 bits (the address, the register, the
    address again, 2 bytes), each bit some µs of `udelay` and the ways to
    the GPIO of RP1 over PCIe: some hundred µs; three a second, about
    1 ms of the CPU a second (a guess from the code, not measured; axp-log
    from user space took 137-162 ms for about 80 transfers and files);
  - a try at a silent AXP: the address byte is not answered (NACK): 4
    tries of 9 bits each and the stops, some hundred µs, then `-ENXIO`;
    three reads a sample, about 1 ms; no wait of the timeout of 100 ms,
    which comes only when a device holds the clock low;
  - so the silence is told about 2 s after the first failed sample (the
    samples at t, t + 1, t + 2 s), for some ms of the CPU in all.
- If the AXP ever held SCL low in place of going silent, each read would
  wait the 100 ms of the timeout (`-ETIMEDOUT`); three reads, 0.3 s a
  sample. No log shows it; it would not be counted as the silence by the
  rule above (not `-ENXIO`), only logged.
- The user: 6 polls, not more often than once a second? Yes. (D41)
- The user: "three" was the three reads in a sample, not three samples; ok. (D41 with the rule of a failed sample)

### Q3: the work in time, in full

The user asked for Q3 in detail. With D37 (few locks, the drivers there
are), D38 (small), D39-D41. Read in `uconsole-7.3`.

- The timer. A `delayed_work`, about each 1 s.
  - The queue: `system_power_efficient_wq`: the scheduler may run it on a
    CPU that is awake already, not wake one for it.
  - `round_jiffies_relative(HZ)`: the run falls on the tick of other
    timers of the second, so the wake-ups go together.
  - Not deferrable: a deferrable timer waits for a CPU that wakes for
    another cause, and when the system is idle the samples would come
    seconds apart; the six samples of the silence and the means of 30 s
    want a sample each second.
  - `ktime_get()` gives the time between two samples: a run late by the
    queue or the rounding still counts I × the real time.
- A run, in order:
  1. the reads, with no lock of ours: `iio_read_channel_processed()` of
     the three channels; `regmap_read()` of 0x01 only on the charger
     under 100 mA (D40);
  2. our mutex: the count, the learning, the point of the curve, R at the
     60th second, the level; the flags of what changed;
  3. after the mutex: `power_supply_changed()`, the lines of dmesg, at
     the silence `kobject_uevent_env()` and no new run;
  4. the next run queued.
- When `power_supply_changed()` is called: `status` changed, the
  percent (integer) changed, or `capacity_level` changed. Each call is a
  uevent with each property (`power_supply_uevent` reads them all, from
  our copy, no bus), a pass of udev over its rules, a new read by upower.
  1 % of 9 Ah at 1.6 A is about 3.4 min: some 30 calls in an hour of a
  discharge. `time_to_empty_now` changes each second but needs no call:
  upower reads it by its timer (30 s).
- The charger: `external_power_changed()` runs in the work of the class
  after an IRQ of `axp20x-ac`. In it `power_supply_am_i_supplied()` asks
  `axp20x-ac` for `online`; that driver reads 0x00 then (its
  `get_property`, one read of the bus, at each edge of the charger only).
  Under our mutex: the charger in or out, the time of the edge. The run of
  the next second does the rest (D39).
- `get_property`, the attributes: a copy under the mutex. `model_commit`:
  the lists parsed into a buffer of its own with no lock, checked, then
  the swap under the mutex.
- Our lock: one mutex. Under it only sums and copies; no call to IIO, the
  regmap, the class, no print. A mutex, not a spinlock: all the callers
  are in a process (the work of the class, sysfs, our work), and a mutex
  reads simplest; the time held is microseconds either way.
- The locks of a run that are not ours: for each IIO read the
  `info_exist_lock` of the IIO device (`iio_read_channel_processed_scale`,
  `drivers/iio/inkern.c`), the lock of the regmap of `axp20x`, the lock of
  the I2C bus, the lock of the shared SCL of `i2c-gpio` (`645c3d7d07f`,
  `uconsole/linux/notes/axp-poweroff.md`). 0x01: the last three. That is
  what `axp20x_battery` takes for one read of sysfs; ours are three a
  second, about 1 ms of the CPU.
- probe, in order: the IIO channels (`-EPROBE_DEFER` while
  `axp20x_adc` is not there); `power_supply_get_battery_info()` of the
  cell; the set up of the PMIC (the current of the charge, `V_OFF`, the
  voltage of the full charge, the writes of Rex); the power supply with
  `supplied_from = { "axp20x-ac" }` and `attr_grp`; the charger state by
  `power_supply_am_i_supplied()`; the first run at once.
- remove: `cancel_delayed_work_sync()`; the rest by `devm`; a learning
  that runs is lost (a line of dmesg).
- Proposed: as above.
- The user: ok. (D42)

### Q4: the interface, in full

The user asked for Q4 in detail. Gone over again with D37 (the
interfaces there are) and D38 (small). Read in `uconsole-7.3`:
`include/linux/power_supply.h`, `Documentation/ABI/testing/sysfs-class-power`,
`Documentation/filesystems/sysfs.rst`.

- The class has more than the plan used:
  - `internal_resistance`: "the battery's internal resistance ... ESR",
    read only, "Represented in microohms" (added in August 2025). R of the
    model in use goes there; no attribute of our own is needed to read it.
  - `health`: `Good`, `Dead`, `Unspecified failure`, ... A silent AXP at
    the cut of the cells is `Dead` well enough.
- The silence with no uevent of our own: the module sets `health` to
  `Dead` and calls `power_supply_changed()`; the uevent `change` of the
  class then carries `POWER_SUPPLY_HEALTH=Dead` (each property is in it).
  The rule of udev matches `ENV{POWER_SUPPLY_HEALTH}=="Dead"`; with a run,
  `learn_state` is `done`, and the program reads `run_*`. The work stops at
  the silence, so the uevent comes once. upower does not read `health`
  (its source has no such read). D19 stands (the module always tells the
  silence); only the form changes: the key of the class, not
  `UCONSOLE_SOFT_BATTERY_EVENT` and `..._RUN`.
- Fewer attributes (D38): `axp_state` goes (it is `health`);
  `learn_energy`, `learn_seconds` go (seen in dmesg at the end);
  `learn_charge` stays, to watch a learning that runs.
- The draft and the model in use: `model_*` read and write the draft; at
  the probe the draft holds the default model; `model_commit` makes it the
  model in use; the model in use is read by the class (`charge_full`,
  `energy_full`, `internal_resistance`) and `model_source`. Before, the
  plan said `model_*` was "the model in use", written as a draft: the read
  and the write meant two things. Now they mean one.
- One value per file, or "an array of values of the same type" (sysfs.rst,
  line 62): the table is two lists of numbers, split by spaces.
- The checks at `model_commit`: the lengths equal, 2-64 points (21 now,
  room to change it); the voltage falls along the table; `Q_full`
  0.5-50 Ah; R 10-500 mΩ; `V_end` 2.9-3.8 V.
- The parameters: those of D21, D34, D39, D41 and C' (D24); listed with
  their values in `plan.md`.
- The user: ok. (D43; D19 noted)

### Q5: the memory

- The user: why 50 mAh; what if the cells are of less capacity? Answered:
  50 mAh fixed did not hang on a value of the device tree (`/ 256` of
  `charge_full_design` broke with a wrong one); 512 × 50 mAh = 25.6 Ah,
  twice the largest pair of cells of `custom-battery.md` (2 × M65A,
  12.8 Ah); smaller cells give fewer points, down to one point a step of
  the table at 1 Ah.
- The user: how much memory are 512 points? 2048 B (u16 mV and u16 mA
  each); about 2.6 KiB in all.
- The user: leave `config.txt` aside; what can lessen the memory?
  Proposed: bins of the expected capacity / 40, 80 bins (320 B); the
  models in mV and mA (about 104 B each); about 0.75 KiB.
- The user: can `charge_full_design` be worked out by the module? No: in
  the class it is the capacity of design (of the maker, `battery@0`); the
  capacity learned is `charge_full`. But the bins need no capacity: start
  at 25 mAh, and merge two into one when the 80 are full, the step twice.
  At the end of any run 40-80 bins, 1.25-2.5 % each: the table as good as
  one of 41 points ("21 or 41 points"); no bound of the capacity; about ten
  lines of code.
- The user: can the module work out the capacity itself? Yes, by one full
  run: that is the learning. Before it, only roughly: the charge out over
  the fall of the level by the voltage on the default curve, 10-15 % off;
  not proposed (D38); until the first run `charge_full` is
  `charge_full_design`, and the end is still by the voltage (D35).
- The user: use what is proposed. (D44)

### Where the runs are kept

- The user: where will the runs be kept? Answered: `/var/lib/uconsole-soft-battery/runs/`
  (D29): the state of a program, kept over a boot (FHS); on the root
  partition; made by the package `-tools` (`keepdir`); about 500 B a run;
  written at the silence with `fsync`, read by `load` at boot (`/var`
  mounted then).
- The user: `runs/` for the valid runs, `invalid/` for the bad ones. (D45)
  `load` then reads `runs/` only, with no test of the names.

- The user: one more directory, for the runs set aside after a `reset` or
  by age (more than 5). (D46) Found: D35 takes the highest `V_end` of the
  runs since the last `reset`; a run set aside by age is still since the
  reset and must count, a run before a reset must not. Proposed: one
  directory `archive/` for both, with an empty file `reset-<seq>` as the
  mark of a reset; `load` reads `archive/` after the last mark for the
  highest `V_end`. Moved by `load` at boot, not by `save` at the silence:
  the silence leaves little time, the boot has it.
- The user: no empty file; just put them into the archive. (D47) Then
  `archive/` does not tell a run before a reset from a run set aside by
  age, and D35 ("the highest `V_end` since the last `reset`") needs another
  rule: of `runs/` only, or of `runs/` and `archive/`. Asked.
- The user: (a), `runs/` only. (D48; D35 changed) The cost, as told: a
  heavy run pushed out by five lighter ones no longer holds the threshold;
  a heavy use after that may go silent with 1-3 % shown ("The mean of
  V_end against the highest").

### Q6: the check of a run, seq, load by hand, the crates

- 1, the check of a run: not clear to the user. What it is for: a run in
  `runs/` goes into the mean; a run with a wrong value (a learning that
  did not start full, a fault of a read) would spoil the mean, or make
  `model_commit` refuse the whole mean at boot. Found on the way: the bound
  "30-200 % of `charge_full_design`" leans on the device tree, which may be
  wrong (D44 does not lean on it); with 3337 mAh there a run of 9 Ah would
  fail. Proposed now: the checks of `model_commit` (D43), so that each run
  in `runs/` passes them.
- 2, where `seq` comes from: proposed, at `save`, 1 + the highest number
  among the names in `runs/`, `archive/`, `invalid/`; six digits; no file
  of a counter.
- 3, what attributes `load` writes by hand: the same as the rule of udev,
  `model_q_full` .. `model_table_ua`, then `model_commit` = `1`; with no
  valid run, `default` into `model_commit`, to take the default model
  again with no boot (the module then takes that word too).
- 4: `systemctl poweroff --force`, ok. (D49)
- 5: the user: take the crates that fit; fat LTO. (D50) Proposed: `anyhow`,
  `lexopt`; `lto = "fat"`, `codegen-units = 1`. The ebuild then lists the
  crates (`CRATES`) and `Manifest` has a line each.
- The user: `V_end` may be under 2.9 V, but not under what the device
  tree sets for the AXP. (D51) The bound is `voltage-min-design` of
  `battery@0` (2.9 V in the overlay of the CM5), the value the module writes
  as `V_OFF`; read by `power_supply_get_battery_info()`.
- The user: 2 ok (D52), 3 ok (D53). 5: no `anyhow`; something simpler.
  Proposed: `Box<dyn std::error::Error>` of `std`: `?` works with the errors
  of `std`, our messages by `format!(...).into()`; one crate left,
  `lexopt`.
- The user: Q6 ok. (D54)

### Q7: what upower reads

The user asked for Q7 in detail. Read in the source of UPower (commit
`bc6b3200b28d`, "How upower tells full from charging").

- The unit: `up-device-supply-battery.c`, about line 407: a battery with
  `energy_full` is read in energy, else in charge. In energy:
  `rate` = |`power_now`|, `cur` = |`energy_now`| (line 483); in charge:
  |`current_now`|, |`charge_now`| (line 479). We give `energy_full`, so
  upower reads `power_now` and `energy_now`.
- The times: upower works them out itself (`up-device-battery.c`, line
  369): `time_to_empty` = 3600 × `energy_now` / `rate`, `time_to_full` =
  3600 × (`energy_full` − `energy_now`) / `rate`. It does not read
  `time_to_empty_now` or `time_to_full_now` of sysfs.
- `capacity_level`: read only when `capacity` is 0
  (`up-device-supply.c`, line 334), and then as a guess of a percent. The
  warnings of upower come from its own `PercentageLow`, `PercentageCritical`
  of `UPower.conf`, by `capacity`.
- So:
  - `power_now` is needed: with no `power_now`, or 0 (patch 0002), the rate
    is 0 and upower gives no time. V × I of the last sample, µW, the sign
    of `current_now` (upower takes |...|). Not a mean: the ABI calls
    `current_now` an instant reading; upower reads each 30 s, and its time
    follows the load of that moment;
  - `energy_now` = the level × `E_full` of the model; `charge_now` = the
    level × `Q_full`. Then the time of upower runs to our 0 %, the end of
    D35, not to the end of the table;
  - `time_to_empty_now`, `time_to_full_now`: not read by upower; out
    (D38);
  - `capacity_level`: not read while `capacity` > 0; out (D38). Then
    `power_supply_changed()` is called at a change of `status` or of the
    integer percent; D42 named `capacity_level` too.
- Proposed: as above.
- The user: ok. (D55; D42, D43 noted) No open question is left.

### The writes of Rex

- The user: step 1, find out. Read: `hardware/docs/x-powers/text/axp228-v1.1.txt`,
  REG 30H (line 1789), 32H (1839), 34H (1886), 36H (1919), 90H (2152). The
  writes are `regmap_update_bits(reg, mask, value)` at the end of
  `axp20x_power_probe` (patch 0001, `axp20x_battery.c`):

  | write | bits set | what the datasheet says | default |
  |---|---|---|---|
  | 0x30, mask 0x03, 0x03 | [1:0] = 11 | the current limit of VBUS: "1x - no current limit" | X |
  | 0x32, mask 0x08, 0x08 | [3] = 1 | CHGLED "Controlled by charge module" (0: by REG32[5:4]) | 0 |
  | 0x34, mask 0x30, 0x20 | [5] = 1, [4] = 0 | [5] "Charge Output Off or On when charge finished", 1: On; [4] CHGLED function type A | 0, 0 |
  | 0x36, mask 0x0f, 0x0b | [3] = 1, [2] = 0, [1:0] = 11 | [3] power off by a long press: on; [2] start again after that power off: no; [1:0] the time of that press: 10 s | 1, 1, 01 (6 s) |
  | 0x90, mask 0x07, 0x00 | [2:0] = 000 | GPIO0: output low | 111 (floating) |

- What they mean for the device:
  - 0x30: a limit of VBUS. In the logs 0x00 = 0xc4: the charger is on ACIN
    (bits 7, 6), VBUS is not there (bit 5 = 0). So on this board the write
    changes nothing that is used; it stays, as Rex has it.
  - 0x32: the charge LED shows the charge by the AXP itself; with the
    default the pin is high-Z and the LED is dark.
  - 0x34 bit 5: the output of the charger stays on after the end of the
    charge. That is likely why the cells take 12-50 mA in the full state
    in the logs, not 0 (the user saw 0 at some time: perhaps with this bit
    at 0, under another kernel). D39 takes "under 100 mA", so both fit.
    Bit 4: the pattern of the LED, type A.
  - 0x36: the power key: held 10 s, the AXP cuts the power and does not
    start again by itself (`hardware/notes/power-key-cm5.md` has the long
    press on the device).
  - 0x90: GPIO0 of the AXP driven low. Where it goes on the board is not
    read: the text of the schematic names a net `AGPIO0`, its other end is
    not clear in the text. To see in the PDF.
- The module (D5, D36) makes the same writes at its probe.

### 0010 stays

- The user: step 6: the module (0010) stays, its poll goes to 2 min.
  (D56; D4 changed)
- What it means: 0010 is in `axp20x_battery`; with our package that
  driver is blacklisted (D36) and 0010 does not run. Without our package
  it is the guard of the silence. With a poll of 2 min (`axp_wd_ms` =
  120000) and its retries of 1 s, 6 in a row, the power off comes 6 s to
  about 2 min 6 s after the silence; the CM5 ran 3 min past the silence in
  the run of 24.10.
- How, in `uconsole/linux` (not touched now: the user commits there
  later): `kernel.series` says a patch in the series is not changed; so a
  new patch at the end with the default `axp_wd_ms` = 120000, or an option
  of modprobe, `options axp20x_battery axp_wd_ms=120000`, in a file of the
  kernel package (as `modules-load-ntsync.conf`). To choose.
- The user: what was the poll before? 10 s (`axp_wd_ms` = 10000 of 0010),
  1 s after a fail, 6 fails: the power off 6-16 s after the silence.

### The guard as a module

- The user: can the patch be a short module of its own, calling
  `hw_protection_trigger()` after 12 fails in a row, at a poll of 10 s?
- Yes; it is what D12 asks of a guard against a failure of user space.
  Checked in `uconsole-7.3`: `hw_protection_trigger(reason, ms)` is a
  `static inline` over `__hw_protection_trigger`, exported
  (`kernel/reboot.c`, line 1063); `power_supply_get_by_name`,
  `power_supply_put`, `power_supply_get_property` are exported;
  `system_freezable_wq` too.
- What it reads (D37, the interfaces there are): `online` of `axp20x-ac`.
  Its driver reads 0x00 of the AXP at each `get_property`
  (`axp20x_ac_power.c`, line 92); a silent AXP gives an error there. So the
  guard needs no regmap, no node, no device to bind to: a module with a
  `delayed_work` and a reference to the power supply `axp20x-ac`, taken
  again if it goes (the module of that driver unloaded).
- Suspend: on `system_freezable_wq` the work does not run between the
  freeze and the thaw of a suspend; no code of suspend in the guard.
- The time: 12 fails at 10 s: the power off about 2 min after the
  silence (110-120 s), then up to 20 s for the orderly power off before it
  is forced. Our main module tells the silence in about 5 s (D41), and the
  program powers off at once; the guard comes only if that fails.
- With our package: the main module and the guard both run; without the
  main module (the old way, `axp20x_battery`), the guard still runs. So
  0010 is no more needed: it leaves the series again.
- Proposed in `plan.md`, Q8.
- The user: yes, in the package of the main module. (D57; D56 replaced)

### A daemon that does the work; the module only an interface

- The user: how much better is a program that runs all the time, with
  the module only an interface to the battery that gives the readings of
  now? The program takes the values, reads sysfs, makes the model and the
  rest.
- The two ways:
  - A, as decided: the module counts, learns, makes the model, shows the
    level; the program runs twice a cycle (`load` at boot, `save` at the
    silence).
  - B, asked: a daemon of user space counts, learns, makes the model,
    works out the level; the module reads the AXP when asked and shows
    what the daemon writes into it.
- The module in B, about 200 lines:
  - the probe and the set up of the PMIC (D5, D36, the writes of Rex);
  - `voltage_now`, `current_now`, `power_now` read by IIO at the time of
    the read (as `axp20x_battery`);
  - `status` by D40 (it needs bit 6 of 0x01 and the charger; upower reads
    it);
  - `capacity`, `charge_now`, `energy_now`, `charge_full`, `energy_full`
    written by the daemon, shown as they are; `power_supply_changed()`
    when the daemon writes another percent;
  - no count, no learning, no model, no bins, no C', no attributes of a
    model, no `model_commit`, no uevent of its own.
  The class has such a driver for tests, `test_power` (`CONFIG_TEST_POWER`,
  values set by hand); ours is the same idea with the reads of the AXP.
- The daemon in B: each 1 s it reads `voltage_now`, `current_now`,
  `status` of our battery; counts by `CLOCK_MONOTONIC`; learns; makes the
  model; works out the level (C', the end of D35); writes the values to the
  module; at the silence (the reads of sysfs give `-ENXIO`) it keeps the
  run and powers off itself, with no rule of udev. It reads its model files
  itself at start: no `IMPORT{program}`, no attributes of a model.
- For B:
  - the kernel part is small (D37, D38): no math of the model in the
    kernel, no integers in place of floats, a fault of the logic does not
    touch the kernel;
  - the logic is in Rust: tests on the logs of axp-log (the simulations
    of `tools/` turn into tests), a change with no new module for each
    kernel;
  - fewer mechanisms: no `model_*` and commit, no rule of udev on `add`,
    no `health` = `Dead` for the program; the daemon has the state;
  - the learning can live through a reboot if a checkpoint is wanted
    (D16 says memory only; the daemon can keep it so too).
- Against B:
  - a process for good: a service of systemd with `Restart=always` (D27
    said no service), some MiB of memory against 0.75 KiB;
  - the time before the daemon starts: the module has no level to show.
    upower reads a missing `capacity` as 0 (`isnan` → 0, then clamped):
    0 % may start the critical action of upower. So the module must not
    show a battery before the first write: it registers the power supply
    at the first write of the daemon, or it has no `capacity` until then;
  - a daemon that died or hung: the level stops; upower shows the last
    value. The guard (D57) still powers off at the silence;
  - suspend: the daemon learns of it by itself; `CLOCK_BOOTTIME` −
    `CLOCK_MONOTONIC` grows by the time of a sleep: a check of two clocks,
    no D-Bus;
  - each second the daemon reads three files of sysfs: each read is a
    read of the bus by the module at that time (as now in the work), plus
    the syscalls; small.
- What B changes: D1, D7 (the module shows the level, the daemon works it
  out), D13 (no rule of udev for the model), D16, D19 (no uevent; the
  daemon sees the silence), D20 (the model in user space), D24, D27 (a
  service), D30, D31 (the daemon reads the runs at start), D41, D42, D43,
  D44 (in the daemon), D33 (suspend by the clocks). D40 (status), D36
  (the cell, the blacklist), D57 (the guard) stay.

### B: what the module holds, the battery always there

- The user: what will the module hold? With no model from the daemon,
  the default model of the device tree; the battery is to be there always.
- So the module must show a level with no daemon. Two ways to split:
  - B1: the module has a simple level of its own for the time with no
    daemon; the daemon, once up, works out the level and writes it. Two
    ways to work out the level, and a jump at the hand-over.
  - B2: the module always works out the level, by the model it holds: the
    default of the device tree at the probe, the model of the daemon once
    written. The daemon learns, makes the models, keeps the runs, tells
    the silence, powers off. One way to work out the level; the battery
    and its level are there from the probe; a daemon that died leaves the
    level going on the last model.
- The module in B2:
  1. the set up of the PMIC; the reads of IIO each 1 s; `status` (D40);
     the charger (D39);
  2. the count and the level: C' (D23), the end by `V_thr` (D35), the start
     by the voltage (D22), on the model in use;
  3. the model in use: the default of the device tree, or the one the
     daemon wrote (`model_*`, `model_commit`, D43);
  4. no learning: no bins, no R at the start, no run, no `run_*`; the
     daemon learns from the files of sysfs each second;
  5. the silence: `health` = `Dead` (D43), for the daemon and for anyone.
- The default model of the device tree, what `simple-battery` can hold
  (`Documentation/devicetree/bindings/power/supply/battery.yaml`, read by
  `power_supply_get_battery_info()`):
  - the capacity: `charge-full-design-microamp-hours`,
    `energy-full-design-microwatt-hours`: in `battery@0` now;
  - the table: `ocv-capacity-table-0` (pairs of OCV in µV and percent) with
    `ocv-capacity-celsius`: not in `battery@0` now. It fits our model: a
    table of OCV is a table under load at I = 0; the module puts the
    voltage on it by V + I × R (D22 with I_t = 0);
  - R: `factory-internal-resistance-micro-ohms`: not in `battery@0` now;
  - the end under load (`V_thr`, D21): no property of the binding.
    `voltage-min-design` is `V_OFF` of the AXP (2.9 V), not the end. So the
    end stays the parameter `end_uv` (3.2 V).
- So for a full default model the device tree needs two new properties in
  `battery@0`: the table of OCV of the cells and their R. That is a change
  of the device tree, which D36 avoided. Ways:
  - a patch at the end of the series: the table and R of the run of 24.10
    in `battery@0` of the overlay `clockworkpi-uconsole-cm5`;
  - parameters of `clockworkpi-custom-battery`, so that `config.txt` sets
    them per set of cells: a table of 21 values is past the length of a
    line of `config.txt` (98 characters, `hardware/notes/config-line-length.md`);
  - with no table in the device tree: the default table in the module (the
    run of 24.10), the capacity from the device tree.
- What changes against A: the learning and all its parts leave the module
  (D16, D20, D34 the R at the start, D44 the bins, the `run_*` of D43, the
  uevent of the run); the program becomes a daemon (D27); D13, D30, D31:
  the daemon writes the model at its start, no rule of udev. The level, the
  end, the start by the voltage, `status`, the guard stay as decided.
- The user asked to explain B2 (the module works out the level always,
  the daemon gives it the model). Answered: the module has the "now" (the
  level each second, from the probe on); the daemon has the "later" (what
  the cells are: the model), which can wait; one way to work out the
  level; a daemon that died leaves the level going on the last model.
- The user: with no model, the module works out the percent by the voltage
  alone. (D58)
- What D58 needs:
  - a curve from the voltage to the percent. Li-ion is not a line: 3.7 V
    is about 50 % (the run of 24.10), so a line from the end to the full
    voltage is off by up to some tens of %;
  - the voltage under load moved to rest: OCV ≈ V + I × R, the means of
    30 s (as D23), R `r_uohm` or `factory-internal-resistance-micro-ohms`;
  - 100 % in the full state (D40); 0 % at `V_thr` (`end_uv`, D21);
  - no count: `charge_now`, `energy_now` = the percent × the capacity of
    design of `battery@0`;
  - the level by the voltage moves with the load; within a phase of load
    the means of 30 s hold it (noise 3-4 mV, 0.5 % or less below 60 %),
    a step of the load moves it by the error of R (1-1.5 % a 1 A).
    Whether it may rise on a discharge: open.
  - the curve: open; from `ocv-capacity-table-0` of the device tree when
    it is there, else from the module.

### The default curve, made from the logs

- The user: make the curve from the data there is. Made by
  `tools/make-curve.py 87` over the three logs to the silence: OCV = V + I
  × R (R 87 mOhm, the default `r_uohm`), the means of 60 s, at each 5 % of
  the charge of each run to its silence; the mean of the three. The table
  is in `plan.md`, "The default curve", as a table, an array of C and
  `ocv-capacity-table-0`.
- The spread of the three runs: 2-14 mV from 100 % to 75 %, 24-46 mV from
  70 % to 35 %, 61-88 mV from 30 % to 10 %, 131-132 mV at 5 % and 0 %. At
  the bottom the runs part because each ends at its own silence, which
  comes at another OCV at another load ("The weight of the voltage,
  played on the logs"). There the end by `V_thr` (D35) sets 0 %, not the
  curve.
- The level by the voltage alone with this curve, against the truth, at
  each 30 s: 24.10 mean −2.4 %, largest −4.7 %; 25.10 +2.2 %, +4.3 %;
  08.11 +0.7 %, +3.9 %. With the curve of the two other runs only (as for
  a new set of cells): largest −7.2, +5.5, +4.9 %.
- At the top: 100 % at 4221 mV, 95 % at 4119 mV. The full state at rest
  reads 4204 mV: 99 % by the curve; the full state sets 100 % anyway
  (D40).
- The user: as proposed: `ocv-capacity-table-0` of the device tree if it is
  there, else the curve built in, this one. (D59)
- The user: (a), the level by the voltage does not rise on a discharge. (D60)
- The user looked at the curves of the three runs on the desk
  (`shots/2-curves.png`): take the curve of the mean. That is the curve of
  D59, built into the module.
- The user: mark that the plan splits here into two variants: the module
  with the tools, the module with a daemon of learning. (D61; `plan.md`,
  "Two variants")

### Variant B in full

The user: discuss the module and the daemon of learning (variant B,
D61). Proposed as QB1-QB6 in `plan.md`, "Two variants". The points:

- The module keeps all that works out the level (the count, C', the end,
  the start by the voltage, the default curve) and the model in use; it
  loses all of the learning. It still sees the silence (D41) and shows it
  by `health`; it does not power off (D11).
- How the daemon counts with no drift: the class has `charge_counter`
  (`POWER_SUPPLY_PROP_CHARGE_COUNTER`, `include/linux/power_supply.h`
  line 138 of `uconsole-7.3`): a counter of charge, in µAh. The module
  counts the charge anyway; it shows the net sum since the probe there.
  The daemon takes the difference between two reads: the charge between
  them, whatever the timing of its reads. upower does not read it (its
  source has no `charge_counter`).
- The reads of the daemon cost no bus: `get_property` gives the copy of
  the last sample (D40, D42).
- The start of the daemon by the device: systemd starts the service when
  udev tags our battery (`SYSTEMD_WANTS` on `add`); with `Restart=always`
  a crash starts it again. The level goes on in the module meanwhile, on
  the model it has.
- The learning in the daemon has no limit of memory: the curve at full
  resolution, the bins of D44 not needed. R by the step at the start is
  read from `voltage_now` and `current_now` of the full state and of the
  first 60 s.
- The silence: the module sets `health` = `Dead` (about 5 s after the
  first fail, D41); the daemon reads it each second, keeps the run, makes
  the mean, powers off.
- Suspend: the daemon sees a sleep by two clocks; no D-Bus.
- The log: a service writes to the journal; the lines of the module stay
  in dmesg.

### The daemon with the least tie to the module

- The user: can the daemon hang on the module as little as can be: the
  reads and the rest by the drivers there are, not by the interface of the
  module?
- What a program of user space can read with no module of ours (on the
  kernel of 7.3 with the patches of the series):
  - the voltage, the current of the charge and of the discharge: the IIO
    device `axp22x-adc` (`/sys/bus/iio/devices/iio:device*`, `name` given by
    patch 0012), `in_voltage1`, `in_current1`, `in_current2` (raw × scale),
    or the hwmon `axp_hwmon` of patch 0011 (`in1_input` mV, `curr1_input`,
    `curr2_input` mA). axp-log reads them so (`find_iio("axp22x-adc")`,
    `axp-log.py` line 406). Each read goes to the bus;
  - the charger: `/sys/class/power_supply/axp20x-ac/online` (each read is a
    read of 0x00 by that driver);
  - the values of `battery@0` (`voltage-max-design`, `charge-full-design`,
    ...): `/proc/device-tree/.../battery@0/`, big-endian numbers;
  - the silence: the reads of IIO fail.
- What it cannot read with no module: bit 6 of 0x01 (D40). Only
  `axp20x_battery` reads it, and that driver is blacklisted (D36); a read of
  `/dev/i2c` by force is the bus with no lock of the driver, not taken. So
  the daemon's full state would be D39 alone: the charger in, the current
  of the charge under 100 mA, the voltage at the threshold or over. The
  difference to D40: the case of a weak charger near the full charge (a
  false start of a learning, at most about 4 %).
- What stays tied to the module: the output. The level is in the module
  (B2); the daemon gives it the model by `model_*` and `model_commit`. With
  no module the daemon can still learn and keep runs (on the old way of
  `axp20x_battery` too), and writes nothing.
- The cost: two readers of the same ADC. The module reads 3 channels a
  second for the level; the daemon 3 more for the learning, and `online` of
  `axp20x-ac`: about 7 transfers a second on `i2c-gpio`, against 3-4; some
  ms of the CPU a second in all. A daemon read each 2 s halves its part;
  the count of the charge by trapezoids at 2 s keeps its error small at a
  steady load (to see on the logs).
- The count of the daemon is its own: its samples, `CLOCK_MONOTONIC`; no
  `charge_counter` of the module is needed (QB2 drops it).
- The user: the project is named `axp22x-soft-battery`, the daemon
  `axp22x-soft-battery` (D62); the repository moved to
  `/workspace/axp22x-soft-battery`, the plan put off to
  `/workspace/plans/axp22x-soft-battery-in-tree.md`. The rest of the names
  of D26: asked (Q9).
- The user: ok, the daemon reads the device through the module. (D63;
  QB2)

### charge_counter from the AXP?

- The user: can `charge_counter` come from the interface of the axp22x?
  It had a field that fits.
- What the AXP and its drivers have (`uconsole-7.3`; the logs of axp-log):
  - B0-B7, the counters of charge in and out of 32 bits
    (`AXP20X_CHRG_CC_31_24` .. `AXP20X_DISCHRG_CC_7_0`,
    `include/linux/mfd/axp20x.h` line 381): of the AXP209. On the AXP228
    they read 00 in all the samples of the log of 24.10, through the
    discharge; `hardware/notes/battery-gauge.md` has the same. Not there on
    this chip.
  - E2:E3, the coulomb meter of the gauge (1.456 mAh): no driver of the
    AXP22x gives it (`axp288_fuel_gauge` gives the like of the AXP288 as
    `charge_now`, another chip); the regmap gives it from its cache (not
    volatile); and it is the gauge (D8, `module.axp`). And it is no plain
    counter, by the logs:
    - 24.10: 3542 mAh at the start, 0 at 8504 s, 0 to the end (9067 mAh
      went out): it stops at 0;
    - 08.11: 13576 mAh at the start, 7989 at 2500 s (about 1320 mAh went
      out, the meter fell by 5587), 964 at the silence: it fell by 12612
      for 8204 mAh out. The gauge moves it by its own rules.
  - IIO of `axp20x_adc`: the voltage and the currents; no counter.
- So no: there is no counter of charge on the AXP228 that a driver gives,
  and the one there is (E2:E3) is not a count. `charge_counter` stays the
  count of the module (D63), by the currents of IIO.
- The user read E2:E3 on the device by a script of `i2cget` (read twice
  until two reads agree): `0x9d 0xd2`, and named it `charge_now`: 7634 ×
  1.456 mAh = 11115 mAh. The user asked: what is E2:E3?
- Answered, from what is known:
  - the datasheet of the AXP228 does not name E2:E3; its table of the
    gauge has B8, B9, E0, E1, E6 only (`hardware/docs/x-powers/text/axp228-v1.1.txt`,
    line 1421). The AXP288C datasheet (table 9-45) names E2:E3 the
    coulomb meter, unit 1.456 mAh, bit 7 of E2 "valid"
    (`hardware/notes/battery-gauge.md`);
  - so it is the charge the gauge of the AXP holds as left in the cells,
    worked by the gauge (B8 bit 6, "Coulomb counter Enable", line 2416);
  - it is no plain counter: it stops at 0 on a discharge (24.10, at 8504 s,
    with 5 Ah still to go); it goes past E0:E1 on a charge (152 % of it,
    `battery-gauge.md`, "Writes"); in the run of 08.11 it fell by 12612 for
    8204 mAh out;
  - 11115 mAh now is over what the cells give (8.2-9.1 Ah to the silence):
    the same "past E0:E1" of the end of a charge.
- So it is the guess of the gauge of the AXP, not a count: not a source of
  `charge_counter` (D63 stays), and of the gauge we do not use (D8).
- The user: so E2:E3 is in fact `charge_counter`?
- Checked on the log of 08.11, in windows of 10 min of the discharge: the
  charge out by the current (IIO) against the fall of E2:E3:
  - in 25 of the 26 windows the two agree within about 1 % (327/331,
    238/240, ... 422/427 mAh): between its corrections E2:E3 counts as a
    coulomb counter, by the same current;
  - in the first window it fell by 4649 for 319 out: one fall of 4329 mAh in
    one sample at 344 s, from about 13.4 Ah (past E0:E1 after the charge)
    to about 9.1 Ah, the value of E0:E1 of that boot (9067 mAh of
    `config.txt`): the gauge set it to E0:E1 when the discharge began;
  - single samples fall by 319-345 mAh and come back: reads torn between E2
    and E3 (two reads); a read twice until they agree, as the script of the
    user does, cures it;
  - in the run of 24.10 it stopped at 0 at 8504 s with about 5 Ah to go.
- So: a coulomb counter of the gauge, with clamps (0 at the bottom, E0:E1
  at the start of a discharge) and the corrections of the gauge. As a
  `charge_counter` it would need the clamps undone, a read past the cache
  of the regmap (not volatile), a read of two bytes made whole; and it is
  the gauge (D8). Its count is the same current that the module adds up
  each second; the module's own count agrees with it within 1 % and has no
  clamps. `charge_counter` stays the count of the module (D63).
- The user: can E2:E3 be used in the module? Answered: it can be read
  (past the cache of the regmap, twice until two reads agree), but it is
  the gauge (`module.axp`); its one use would be the charge out during a
  suspend, and suspend is not on the CM5 yet.
- The user: forget E2:E3. Not used, not put off: the module counts by the
  currents of IIO only (D8, D63).
- The user: Q9 ok. (D64; D26, D57 renamed)
- The user: QB6 yes (D67), QB5 ok (D66), QB3: no restart, since after a
  restart no learning is needed (D65).
- The user: the daemon runs always; it watches for the files in sysfs and
  writes the model it has and/or starts a learning. (D68; D65 changed)
- How it watches, proposed: it wakes each second anyway (QB2); it reads
  `model_source` of our battery. No file: the module is not there yet,
  wait. `default` while the daemon has a model: the module came (at boot,
  or loaded again), write the model. `loaded`: nothing to do. inotify does
  not tell of new directories of sysfs; the netlink of uevents would need
  a crate or code of sockets; one read a second is the simplest.
- The learning starts by `status`, from `Full` to `Discharging` (QB4),
  whenever the daemon sees it.
- The user: after the learning is dropped the daemon has no need to run;
  it may exit. (D69)
- What follows, in the same boot after the exit: a later full charge is
  not learned; if the module is loaded again it is not given the model
  and runs on its default (D58-D60) until the next boot. The level in the
  module goes on in both cases. Suspend is not on the CM5 now
  (`uconsole/linux/notes/suspend-cm5.md`), so the case does not come yet.

### QB1: the module of B in full

The user asked for QB1 in detail. Written in `plan.md`, "Two variants",
QB1. The points that are new against the module of A:

- Two ways of the level, by `model_source`:
  - `default` (no model given): the percent by the voltage alone, on
    `ocv-capacity-table-0` or the curve built in (D58-D60); the level does
    not rise on a discharge; 100 % in the full state, 0 % at `V_thr`.
    `charge_now`, `energy_now` = the percent × the capacity of design.
  - `loaded`: the count of the charge, C' to the end by `V_thr`, the start
    by the voltage on the table of the model; as A.
  At `model_commit` the level starts again by the voltage on the new
  table, then goes on by the count.
- `charge_counter` counts in both ways, from the probe: the daemon needs it
  even when the module has no model yet (the first run of a new device).
- `model_commit` takes `default` too (D53): the daemon or the user sends
  the module back to its default with no reload.
- Nothing of a learning is left in the module: no bins, no R at the start,
  no model of a run, no `run_*`, no `learn_*`, no uevent of a run. `health` =
  `Dead` is the one sign of the end it gives; the daemon reads it.
- R in the module is only the R of the model in use (or `r_uohm` with no
  model): to move the voltage to rest. The daemon learns R.
- The memory: about 0.3 KiB; the default curve is `const`, in the code.
- Suspend: the module drops nothing (it has no learning); it starts the
  level again by the voltage at resume (D33 for the level). The daemon
  drops its learning and exits (D66, D69).

### Each second, or events

- The user: must the module read each second? Are there IRQs or other
  ways?
- What needs a read again and again: the count of the charge (the level
  with a model, `charge_counter`): the AXP228 has no counter a driver gives
  (B0-B7 are not there; E2:E3 is out); the silence (no event comes from a
  chip that is silent); the start of a charge and its end (bit 6 of 0x01).
- What comes as an event: the charger in and out, by the IRQ of
  `axp20x-ac` and `external_power_changed()` (D39, in use). The AXP has IRQs
  "charging started" and "charge done" too, but no driver gives them: the
  cell of the battery has no IRQ, and to reach them the module would take
  the IRQ chip out of the data of `axp20x` (`regmap_irq_get_virq`), the
  inside of another driver (D37). Its IRQs of a low level are of the gauge.
  No IRQ tells of a new value of the ADC or of a charge counted.
- How often a read is needed: the values of the ADC change about once a
  second (`fast` of 08.11). The count with samples each N s, trapezoids,
  against each 1 s, the charge to the silence:

  | log | 2 s | 5 s | 10 s | 30 s | 60 s |
  |---|---|---|---|---|---|
  | 24.10 | 0.00 % | −0.02 % | −0.03 % | −0.10 % | −0.20 % |
  | 25.10 | 0.00 % | 0.00 % | 0.00 % | 0.00 % | 0.00 % |
  | 08.11 (square load) | −0.01 % | −0.12 % | −0.19 % | −0.09 % | −0.10 % |

  The loads of the logs are of benchmarks; a use with short bursts adds
  noise, which a count over hours averages out.
- What a longer period costs: the silence, 6 samples (D41), comes 6 ×
  the period after the first fail: 1 min at 10 s (the CM5 ran 3 min past the
  silence in the run of 24.10; the guard of D57 at 2 min stays after it);
  the mean of 30 s of the voltage is 3 samples at 10 s; the level moves by
  1 % in some minutes, so 10 s does not show late.
- Proposed (Q10): 10 s, a parameter `sample_ms`; the charger by the IRQ as
  now; 0x01 at each sample on the charger; the daemon reads each 10 s too.
  A switch to 1 s after a failed read (as 0010) would tell the silence in
  6 s, at the cost of more code (D38); not proposed.
- The user: 10 s ok; make it set by the device tree. (D70; D41, D42
  noted)
- How: the module binds to the cell `battery-power-supply` (D36); that node
  is its own `fwnode`, so `device_property_read_u32(dev, "<name>", &ms)`
  reads a property of it; with none, 10 s. A property of our own wants a
  prefix of its own; proposed `axp22x-soft-battery,sample-interval-ms`
  (Q11). Setting it changes the overlay of the device; with no change the
  default holds.
- The user: build the power off (the guard) into this same module; no
  separate module. (D71; D57 replaced; an exception to D11, D12, written in
  `AGENTS.md` as `EXC`)
- What follows: the work does not stop at the silence: it counts on to 12
  failed samples (2 min at 10 s), then `hw_protection_trigger()`; the daemon
  has the first minute (the silence at 6 samples) to keep the run and power
  off. Without our package there is no guard at all: 0010 is out (D4).
- The user: Q11.1 ok (D72). Q11.2: what are those settings; can we do
  without them?
- The user: by the device tree, with defaults. (D73; D24, D43 noted)

### The model by the device tree

- The user: can the model be written by the device tree; by
  `config.txt`? Answered: a fixed model, yes: the table, R, the capacities
  fit `simple-battery` (the table under load as OCV, V + I × R, D22 with
  I_t = 0), the end is `end-microvolt` (D73). Not the learned model of each
  run: that would need a `.dtbo` made again, a write of `/boot`,
  `config.txt` changed (D32) and a boot. `config.txt` holds the numbers by
  the parameters of an overlay (`clockworkpi-custom-battery` does so for
  the capacity); a table of 21 values is past one line of 98 characters
  and would need some 21 lines; the syntax of setting one cell of an array
  by an overlay parameter is not checked.
- The user: well, the model may be written by the device tree. (D74)
  Proposed for it: `plan.md`, Q12.
- The user: Q12 ok. (D75)
- The user: the module is to tell when it chooses or changes its mode,
  by the model or by the voltage. (D76) Proposed: one line in dmesg at the
  probe and at each change (`plan.md`, "dmesg"), with the source of the
  model or why there is none, and `power_supply_changed()` with it.
- The user: the program has the modes `daemon` (the daemon of learning
  that gives the model) and `gen-dts` (a piece of the device tree with the
  model). (D77) Proposed with them: `reset`; the output of `gen-dts` an
  overlay by `target-path` (`plan.md`, Q13).
- The user: QB1 confirmed (D78). The package: enabled by a preset, no
  rule of udev, the service before upower (D79). Proposed with it:
  `Type=notify` so that upower waits for the write of the model, not only
  for the start. Q13: what does `--run` do (answered below).
- The user: make B first; the discussion goes on. (D80)
- The user: `gen-dts` builds the `.dts` from the runs as it would build
  the model for the module; the output to stdout. (D81; no `--run`)
- The user: the rest of Q13 ok. (D82)
- The user: `Type=notify` ok (D83). QB4 next.

### QB4: the learning of the daemon in full

The user: discuss QB4. Written in `plan.md`, QB4. The points that needed
a measure or a choice:

- R by reads each 10 s: the daemon has 6 reads in the first 60 s, not 60.
  Played on the logs: the voltage at rest of one read before the start,
  the means of the 6 reads, for each phase 0-9 s of the first read:

  | log | at 1 s, 60 s | at 10 s: least / median / most |
  |---|---|---|
  | 24.10 | 76.6 | 75.9 / 76.7 / 77.7 |
  | 25.10 | 78.8 | 77.9 / 78.7 / 79.5 |
  | 08.11 | 80.2 | 79.5 / 80.5 / 81.3 |

  mOhm. Within about 1 mOhm: 6 reads are enough.
- The start: `status` turns from `Full` (D40); the module sets it at the
  edge of the charger (D39), the daemon sees it at its next read, up to
  10 s later; the rest values are those of its last `Full` read, up to
  10 s before the edge; the charge between comes by `charge_counter`.
- The end: the module says `Dead` 6 samples after the first fail (D41),
  about 1 min; the daemon keeps the last good reads to take `V_end` and
  `I_end` as the means of the 30 s before the first fail (D35), not of the
  reads after it.
- A new point, the module loaded again in a run: its `charge_counter`
  starts again from 0. The daemon tells it by the directory gone, or by a
  counter that falls more than a run can give; it drops the run.
- The memory of the daemon is not bounded as that of the module: each read
  is kept (V, I, the charge out), some tens of KiB a run; the table of 21
  points is made at the end by the means about each 5 %, as
  `tools/make-curve.py` does.
- The user: what can be read not from the module? Answered: all but bit 6
  of 0x01 (IIO, hwmon, `axp20x-ac`, `/proc/device-tree`), each by one more
  read of the bus; the temperature of the PMIC only from IIO or hwmon.
- The user: can `charge_counter` serve more than the daemon; does upower
  read it? Answered: upower does not; a read by hand before and after a
  task gives its charge; `node_exporter` exports it.
- The user: ok, the reads stay from our module. (D84; the temperature not
  read)
- The user: the temperature of the PMIC is already given by patches of
  the series and shown in hwmon (`axp_hwmon`, `temp1_input`, patch 0011).
  So nothing of it in the module or the daemon (D84 stands); who needs it
  reads hwmon.
- The user: ok, the daemon records the temperature. (D85; an exception
  to D84)
- The user: take it: `ocv-capacity-celsius` of `gen-dts` = the mean
  temperature of the runs. (D86)

### The module reads the model only from the device tree

- The user: a new concept: the module does not wait for a model from the
  daemon; it reads it only from the device tree. The daemon can make the
  `.dts` (only the `.dts` for now; the user compiles the overlay). So the
  lines of a change of mode are not needed, nor the start of the daemon
  before upower. Check what else is not needed. (D87)
- Not needed in B any more:
  - in the module: the attributes `model_*`, `model_commit` (with `1` and
    `default`), `model_source`, so no `attr_grp` at all; the draft (about
    100 B); the start of the level again at a new model; the lines of a
    change of mode (D76): the mode is fixed at the probe and told in its
    line; the checks of `model_commit` become the checks of the model of
    the device tree at the probe (a bad one: a line of `err`, the voltage
    alone);
  - in the daemon: the watch of `model_source` and the write of a model
    (D68); the mean of the runs at its start (only `gen-dts` makes it);
    the piece of the device tree in the journal after a run (D75);
  - in the service: `Before=upower.service` (D79), `Type=notify` and
    `READY=1` (D83);
  - in the program: `load --apply` and `default` of `model_commit` (D53)
    were of A.
- Still needed: `charge_counter` (the daemon learns by it), `health` =
  `Dead` (the daemon keeps the run and powers off), `status` (the start of
  a run), the guard (D71), the daemon running from the boot (to see the
  start of a run), `gen-dts` and `reset`.
- What follows: a learned model reaches the module only by a new overlay
  and a boot; until then the module goes by the model of the device tree it
  has, or by the voltage alone.

### No daemon: a program at each uevent

- The user: can we do without the daemon: a small program started by the
  events of udev of the new module, the learning so far in `/tmp` (tmpfs),
  at the end the files of `/var/lib`?
- Yes, if the module sends the events with what the learning needs. A
  program of `RUN` gets the keys of the uevent in its environment: a
  uevent of a power supply carries each property (`POWER_SUPPLY_STATUS`,
  `POWER_SUPPLY_CHARGE_COUNTER`, `POWER_SUPPLY_VOLTAGE_NOW`, ...), so it
  reads no sysfs.
- How often: the module calls `power_supply_changed()` at a change of
  `status`, of the integer percent (D55), of `health`: some 100 events a
  run, one each 1 % (about 3 min at 1.6 A, 9 min at 0.6 A).
- What the learning needs, by that:
  - the start: the event of `status` from `Full`; the values at rest: those
    of the event that began the full state (4.204 V holds there);
  - the charge: `charge_counter`, exact whatever the time between events;
  - the energy: Σ V × ΔQ between events; V moves about 13 mV a percent, so
    the mean of the two ends is near: an error well under 0.1 %;
  - the curve: a point each 1 %, about 100 a run, enough for 21 points. One
    sample is noisy under a load; better the means of 30 s the module has
    anyway for C' (D23): the class has `voltage_avg` and `current_avg` for
    them;
  - `V_end`, `I_end`: the event of `health` = `Dead`; the means stop at the
    first failed sample, so `voltage_avg` there is the mean of the 30 s
    before the silence;
  - R (D34) needs a sample 60 s after the start, and the next event comes
    1 % later (minutes): (a) the module sends one more event 60 s after a
    change of `status` (a few lines, it knows nothing of a learning); (b) R
    by the first event of 1 %, less the fall of the curve over that 1 %:
    rough. Proposed (a);
  - suspend: the program keeps the two clocks in its file; a growth of
    their difference between two events drops the run.
- Where: `/run/axp22x-soft-battery/` is tmpfs under systemd; `/tmp` is
  tmpfs only if the image mounts it so (not found in the steps of the
  image). tmpfs: no wear of the card; lost at a reboot, as the learning in
  memory (D16).
- What goes: the daemon, its service and preset (D65, D68, D69, D79),
  the journal (D67): the lines into `/dev/kmsg`, as D27. udev runs the
  events of one device one by one, so two runs of the program do not
  overlap.

### The first learning, with the level by the voltage

- The user: how does the first learning go, when the module works out the
  level by the voltage alone? (Q14, the program at each uevent; R measured
  by the module and shown in `internal_resistance`, proposed.)
- In order:
  1. a charge to the end: the module says `Full` (D40); a uevent; the
     program notes the values at rest;
  2. the charger out: `status` `Discharging`, a uevent; the program starts
     a run in `/run`: `charge_counter` and the values at rest of that
     event (the module has not yet a sample under load);
  3. 60 s later the module has R (the step from rest), a uevent; the
     program keeps it;
  4. the discharge: a uevent at each 1 % of the level by the voltage
     (D58-D60; it does not rise, D60); the program adds a point:
     `charge_counter`, `voltage_avg`, `current_avg`, the clocks, the
     temperature of hwmon (D85). The level by the voltage is off by up to
     about 5 % (`plan.md`, "The default curve"), so the points are not at
     even steps of the charge; the curve is put on the charge out at the
     end, so that does not matter;
  5. the end of the level: 0 % at `V_thr` = 3.2 V under load (D21). Then
     no more uevents of 1 %: the level stays at 0;
  6. the silence: `health` = `Dead` about 1 min after the first fail
     (D41), a uevent: `charge_counter`, `voltage_avg`, `current_avg` frozen
     at the last good sample (`V_end`, `I_end`, D35); the program makes the
     model of the run, checks it (D54), writes `runs/000001.env`, powers
     off (D49);
  7. after it: `gen-dts` makes the `.dts` of that one run; the user makes
     the overlay; at the next boot the module works by the model (D75).
- A gap found: between 0 % at 3.2 V and the silence there are no points.
  In the logs that is 209-491 mAh (2.5-5.4 %); the point of 5 % of the
  table may fall in it, and the curve is drawn by a line from the last
  point of 1 % to the point of `Dead` there. The curve is steep there
  (12-17 mV a percent), so a line over 3-5 % may miss by some tens of mV.
  Ways: (a) take it so; (b) the module sends a uevent also each N mAh of
  `charge_counter` (100 mAh say), whatever the level: the points come at
  even steps of the charge to the end, and the learning no longer leans on
  the level.
- A first boot in the middle of a discharge: no learning until the next
  full charge.
- The user asked: the module tells by a uevent that a learning began; that
  starts the daemon, which then watches and gathers the data. Answered:
  it can be done (one uevent of our own, R measured by the module, a rule
  with `systemctl start`), and compared with the daemon that runs always
  and the program at each uevent.
- The user: the daemon that runs always, with the least code in the
  module. (D88) So Q14 goes, the module measures no R and sends no event of
  its own; the daemon reads each 10 s and learns as QB4 says.

### What to make simpler

- The user: what can be made simpler or better? Proposed: (1) drop C': the
  level always by the voltage on the table (of the device tree or built
  in), OCV ≈ V + I × R, not rising on a discharge, 0 % at `end-microvolt`;
  the voltage alone was off by 2.4 % on the mean, 4.7 % at most, against a
  gap of 2.5-4.6 % of C' with a mean model: the count gains little, as `Q`
  differs by up to 10 % from run to run; on the charger OCV ≈ V − I × R, to
  be checked on the logs of the charge; (2) a run kept as a table of OCV
  (the daemon knows R); (3) a mode `import` that makes a run of a log of
  axp-log: a model of the device tree today from the three logs, and the
  logs as tests; (4) the daemon moves the oldest run to `archive/` (in A
  `load` did it); `reset` is `mv runs/* archive/`.
- The user: why does the daemon need `charge_counter`? For the charge of a
  run (its `Q_full`, the axis of the curve), exact whatever the timing of
  its reads; it came free while the module counted for C'. With (1) the
  module counts for nothing else.
- The user: can the daemon count the charge itself? Yes: `current_now` ×
  Δt by trapezoids, 0.2 % at most at 10 s (the logs).
- The user: mark all that can spoil the count; the daemon exits with a
  line in the journal for it. (D89) The list: a suspend; a gap between two
  reads over 60 s; the directory of the battery gone (the module removed or
  loaded again); a read that fails while `health` is not `Dead`; a value of
  `current_now` past the bounds of the ADC. The charger in during a run
  does not spoil it: the sign of the current makes the count net.
- The user: simplify as proposed. (D90)
- The check of the level by the voltage on the charger, the two logs of a
  charge (from about 0 % after a discharge to the silence), the curve of
  D59, R 87 mOhm, the means of 30 s: OCV ≈ V − I × R (I of the charge)
  against the charge in / 9067 mAh:

  | min | charge in | by V − I × R | by the charge in | by V alone |
  |---|---|---|---|---|
  | 30 | 790 | 12.4 | 8.7 | 24.3 |
  | 120 | 2860 | 30.2 | 31.5 | 44.0 |
  | 240 | 5278 | 57.0 | 58.2 | 67.6 |
  | 360 | 7406 | 74.7 | 81.7 | 96.4 |
  | 432 | 8580 | 90.4 | 94.6 | 97.9 |

  ([cm5-charge.log.gz](../tools/axp-log/dump/cm5-charge.log.gz)); [cm5-charge2.log.gz](../tools/axp-log/dump/cm5-charge2.log.gz) the same to 300 min, then 79.7 % at
  443 min against about 94 %. In the phase of constant voltage (the current
  falls, the voltage near 4.15 V) V − I × R falls behind by up to 14 %: the
  polarization of a charge is not that of a discharge. Then `Full` sets
  100 %: a jump at the end of a charge.
- The user: can a curve of the charge be kept, to show the right percent
  on a charge? Answered: a charge has two phases: constant current (the
  voltage rises with the charge: V − I × R on the curve of the discharge
  holds within 3-4 %) and constant voltage (the voltage stands near 4.2 V,
  the current falls to 210-315 mA: the level must come from the current).
  So a second table, the current → the percent, for the phase of constant
  voltage; learned back from `Full`; the default needs a log of a full
  charge, which no log has (they stop at 953 and 777 mA).
- The user: so two curves, of the discharge and of the charge; yes. (D91)

### What upower reads, and what soft-battery gives

The user: find what properties upower needs for what it works out, and
what soft-battery can give. Read: the source of UPower, commit
`bc6b3200b28d`, `src/linux/up-device-supply-battery.c`,
`src/linux/up-device-supply.c`, `src/up-device-battery.c`,
`src/up-daemon.c`, `etc/UPower.conf`.

| what upower shows or does | the files it reads | soft-battery (B, D87-D91) |
|---|---|---|
| present | `present` | 1 |
| state (charging, fully charged, ...) | `status`; then `current_now` < 0 → discharging | D40; `current_now` negative on a discharge |
| percentage | `capacity` | the level by the voltage (D90, D91) |
| the units | `energy_full` there → energy, else `charge_full` → charge | energy: `energy_full` given |
| energy now, full, design | `energy_now`, `energy_full`, `energy_full_design` | the level × `E_full`; `E_full` of the model of the device tree, else the design; the design of `battery@0` |
| the rate | `power_now` (energy units), its absolute value | V × I of the last sample (D55) |
| time to empty, to full | none: 3600 × `energy_now` / rate; 3600 × (`energy_full` − `energy_now`) / rate | follows from the above; to our 0 % |
| the display device of the desktop | a percentage of 100 × Σ `energy_now` / Σ `energy_full` | must equal `capacity`: it does, `energy_now` = the level × `energy_full` |
| capacity (the health) | `energy_full` / `energy_full_design` × 100, at most 100 | true only if `energy_full` is the learned and `energy_full_design` the design (D75 keeps them apart) |
| voltage | `voltage_now`, else `voltage_avg` | `voltage_now` |
| the voltage of design | `voltage_max_design`, else `voltage_min_design`, else `voltage_now` (used to turn charge into energy) | from `battery@0` |
| technology | `technology` | Li-ion, from `device-chemistry` of `battery@0` |
| temperature | `temp` (tenths of °C) | none: the cells have no thermistor read; the PMIC is not the cells |
| charge cycles | `cycle_count` | none (the module does not count cycles) |
| vendor, model, serial | `manufacturer`, `model_name`, `serial_number` | none needed |
| the level of a warning | none: by `capacity` (`UsePercentageForPolicy=true`, the default) against `PercentageLow`, `PercentageCritical`, `PercentageAction` (20, 5, 2 % by default) | follows from `capacity` |
| the critical action | at `PercentageAction`: `CriticalPowerAction`, default `HybridSleep`, falling to `Hibernate`, then `PowerOff` if not there | see below |
| charge limits | `charge_control_start_threshold`, `charge_control_end_threshold`, `charge_types` | none (the AXP228 can set the voltage of the full charge, 4.1-4.24 V, not a percent) |
| `capacity_level` | only when `capacity` is 0 | not given (D55) |

What follows:

- What soft-battery needs to give: `present`, `status`, `capacity`,
  `current_now` (signed), `voltage_now`, `power_now`, `energy_now`,
  `energy_full`, `energy_full_design`, `voltage_max_design`,
  `voltage_min_design`, `technology`, `health` (for the daemon). Not
  needed by upower when `energy_full` is there: `charge_now`, `charge_full`,
  `charge_full_design` (D55 gave them; they may go, D38).
- A conflict with the learning: upower takes its critical action at
  `PercentageAction` (2 %). The CM5 has no suspend and no hibernation, so
  `HybridSleep` falls to `PowerOff`: the system powers off at 2 %, before
  our 0 % at `end-microvolt`, which itself comes 2.5-5.4 % before the
  silence. A run then never reaches the silence of the AXP: no learning at
  all. D18 keeps the module out of it; it is a setting of upower on the
  device: `CriticalPowerAction=Ignore` with
  `AllowRiskyCriticalPowerAction=true` (in a file of
  `/etc/UPower.conf.d/`), so that the silence and our daemon power off. The
  warnings of 20 % and 5 % stay. Where that file comes from (the package of
  the daemon, `uconsole-pi-desktop`, by hand) is to be chosen.
- The user: why does the daemon need `health`? Answered: to know the
  silence. The daemon reads the copies of the last sample (D40, D42); at the
  silence they stand still and the reads do not fail, so the daemon can not
  tell the silence from a steady load. The module says it by `health` =
  `Dead` (D41). With it, the point "a read fails while `health` is not
  `Dead`" of D89 comes only if the files of the battery go at that moment,
  the same case as the module removed.
- The user: where to take a thermistor of the cells? Read: the AXP228
  sends 20-80 µA (REG84, 80 µA by default) through its TS pin into an NTC
  and reads the voltage (`hardware/docs/x-powers/text/axp228-v1.1.txt`,
  "battery temperature", line 984; a 10 kOhm NTC is advised). In the log of
  08.11 the TS pin stood at 777-782 mV while the PMIC went from 19.7 to
  28.1 °C; 780 mV / 80 µA ≈ 9.75 kOhm; an NTC of 10 kOhm moves about 4 % a
  degree. So a fixed resistor of about 10 kOhm, most likely; where the pin
  goes is not read in the text of the schematic. A thermistor would take a
  change of the hardware (an NTC on a cell, wired to TS).
- The user: write that there is no `temp` for upower and will be none.
  (D92)
- The user: how else can the daemon learn that the AXP no longer answers?
  Answered: an error of the reads of other drivers (hwmon, `axp20x-ac`),
  errors from our module after the silence, a uevent by netlink, dmesg,
  values that stand still, `/dev/i2c`; `health` the cleanest.
- The user: drop `health`; after the silence return `-ENXIO` in place of
  the copy. (D93) Found in `power_supply_sysfs.c` of `uconsole-7.3`: an
  error other than `-ENODATA`, `-ENODEV`, `-EINVAL`, `-EAGAIN` is logged by
  `dev_err_ratelimited` at each read (the lines "driver failed to report
  ... : -6" of `axp20x-battery` in the log of 08.11 are that), and makes a
  uevent of the class fail as a whole; `-ENODATA` is logged by
  `dev_dbg` and leaves the property out of a uevent. Proposed `-ENODATA`
  (Q15).
- The user: yes, `-ENODATA`. (D94)
- The user: why `energy_full`? Answered: it makes upower work in energy
  (else in charge, turned into energy by 4.2 V: watts and watt-hours about
  13 % high), it gives the time to full, the health with the design, the
  percent of the display device; with no `energy_*` nor `charge_*` upower
  shows no times. One set is enough; proposed the energy.
- The user: yes. (D95; D55 noted)

### The plan written again for variant B

- The user: QB4 confirmed (D96); write the plan again for the module and
  the daemon. Done: `plan.md` holds B, A apart at its end.
- The user: leave the settings of upower alone; a daemon stopped before a
  run ends writes that the run was broken off, prints the data, exits.
  (D97) Then: at each exit, for any cause, it prints the data gathered.
  (D98)
- The notes "Fixed on the review" of the plan before, kept here:

#### Fixed on the review (moved from plan.md)

What did not agree, 2026-11-12, and how it stands now:

- The event key: `UCONSOLE_BATTERY_EVENT` (a name before D26) in one place,
  `UCONSOLE_SOFT_BATTERY_EVENT` in another; since D43 neither: the key of
  the class, `POWER_SUPPLY_HEALTH=Dead`.
- The uevent was said to carry the whole model (about 500 B) in two
  places; "The interface" has the program read it from sysfs: the uevent
  carries no model.
- The work was said to read the ADC by the regmap; D36 takes it by IIO.
- The step of the points: "each 50 mAh, about 180 points" in one place,
  "`charge_full_design` / 256, 35 mAh" in another. With
  `charge_full_design_uah=3337000` in `config.txt` of the device
  (`uconsole-pi-firmware`), / 256 gives 13 mAh, and 512 points end at
  6.7 Ah, before the end of cells of 9 Ah. Then a fixed 50 mAh; now 80
  bins that merge when full (D44).
- R "from dV/dI at steps" in "The model": D34 takes it from the step at
  the start.
- The run of 3.10 V at 1.9 A was named the run of 2026-11-08; it is the
  run of 2026-10-24 (`hardware/notes/discharge-cm5.md`). D21 says the same
  and is fixed.
- "The values of C' and the step of R are parameters": the step of R is
  gone (D34); the parameters are listed in "The interface".
- dmesg: "four lines a cycle" and "`dev_*` of the device
  `axp22x-soft-battery`" against "six lines" and the device of the cell:
  six lines, the cell.
- The start level: "means over 30-60 s" against 30 s of D23: 30 s.
- "Open questions" still held the table of 21 points (D22), C' (D23) and
  the end (D35): decided, out of the list.
- Steps: the path of `battery-power-supply` and the edge 0x70 → 0x30 on
  the device are no more needed (D36; the marker is a state).
- The scheme of showcase reads the ADC by the AXP and 0x00 each second:
  to be brought in line (step 2).
- Not ours to fix, noted: `config.txt` of the device has
  `charge_full_design_uah=3337000`; the cells gave 9067 mAh. With no model
  the module takes 3337 mAh as `Q_full`, so the level with no model is
  wrong until the first run, or until that line is set right.

### A run broken off

- The user: can the daemon use the data of a run that did not end, if
  upower powered the system off at 2 % or 5 %?
- Yes, most of it. A run stopped low has: R (at its start), the curve from
  100 % to the stop, the charge and the energy out to the stop. It lacks
  the end: the silence, so `V_end` and the true `Q_full`.
- `Q_full` by the level of the stop: `Q_full` ≈ the charge out / (1 − p),
  p the level by the curve (the mean curve of D59, R 87 mOhm, the means of
  30 s) at the stop. On the three logs, cut where the level first came to
  10, 5, 2 %:

  | log | true | at 10 % | at 5 % | at 2 % |
  |---|---|---|---|---|
  | 24.10 | 9067 | 8727 (−3.8 %) | 8623 (−4.9 %) | 8636 (−4.8 %) |
  | 25.10 | 8355 | 8723 (+4.4 %) | 8631 (+3.3 %) | 8614 (+3.1 %) |
  | 08.11 | 8204 | 8485 (+3.4 %) | 8336 (+1.6 %) | 8312 (+1.3 %) |

  Within 5 %, less than the spread of the runs (up to 10 %). The curve used
  is the mean of these same three runs, so a new set of cells may be off a
  little more.
- `V_end` can not come of it: the end is the silence. So `end-microvolt`
  only of whole runs; with none, the 3.2 V of D21 holds.
- A run stopped high (by hand at 50 %, say) gives `Q_full` too far off (p
  off by 5 % at 50 % is 10 % of `Q_full`): printed (D98), not kept.
- Proposed: `plan.md`, Q16.
- The user: one more directory, "incomplete" or "untrusted" (the better
  name to choose), for the data of an exit before the end; `gen-dts` takes
  a flag `--use-<directory>` to take them into the mean. Taken: `partial/`
  (the data is good, only cut short), `--use-partial`; the bound of 10 % of
  Q16 for what `--use-partial` takes. (D99)
- The user: rename `runs/` to `full/`; all of it under one directory:
  `discharge/full`, ...; `charge/...`; in `charge` there will never be a
  `full`, as its start is not known. (D100) Answered on the charge: its
  start is not known, but its end is: `Full` is 100 %, and D91 puts each
  point back from there; so a charge that reached `Full` is whole for the
  curve of the charge; one cut before `Full` is of no use. Proposed: Q17.
- The user: Q17 taken. (D101)
- The user: no curves of a charge by axp-log; until there is a curve of
  the charge, the curve of the discharge shows the percent. Taken (D102):
  in the phase of constant voltage the level shows 7-14 % low until `Full`
  (the logs of a charge), then 100 %; the curve of the charge comes from
  the daemon by `gen-dts`.

### The paths of the nodes

- The user: why are `battery@0` and `battery-power-supply` needed; can they
  be read in the sources of the kernel?
- Why: `gen-dts` writes an overlay of its own; a label of the overlay
  `clockworkpi-uconsole-cm5` (`&battery`, `&battery_power_supply`) is not
  seen from another overlay (as found for 0011), so its fragments target
  the nodes by `target-path`, the full path in the tree after the overlays.
- From the sources of `uconsole-7.3`:
  - `clockworkpi-uconsole-cm5-overlay.dts`: `fragment@1`, `target-path =
    "/"`, adds `battery: battery@0`: the path `/battery@0`;
  - its `fragment@0`, `target = <&i2c0>`, adds `axp22x: pmic@34` with
    `battery-power-supply` in it;
  - `bcm2712-rpi.dtsi` line 378: `i2c0: &rp1_i2c0`; `rp1.dtsi` line 313:
    `rp1_i2c0: i2c@70000` inside `rp1: rp1`, put under `&rp1_target`;
    `bcm2712-rpi-cm5.dtsi` line 107: `rp1_target: &pcie2`; `bcm2712.dtsi`
    line 536: `pcie2: pcie@1000120000` inside `axi: axi` at the root;
  - so: `/axi/pcie@1000120000/rp1/i2c@70000/pmic@34/battery-power-supply`.
    The log of the kernel of 2026-11-01 named the bus `1000120000.pcie:rp1:i2c@70000`
    (`uconsole/linux/notes/axp-poweroff.md`): the same nodes.
- One look at `/proc/device-tree` on the device confirms them; no more is
  needed.
- The user: in each directory but `full/` at most 100 files. (D103) That
  also answers how much `discharge/partial/` keeps.

### What is already done elsewhere (a search, 2026-11-12)

- The user: search the internet for solutions of our problems.
- The forum of ClockworkPi: many reports of a uConsole that powers off at
  50-80 % of the gauge (CM4 and CM5). The fixes given there:
  - `echo 1 > .../axp20x-battery/calibrate` after a full charge, then a
    full discharge; some say: do it under load;
  - the overlay `clockworkpi-custom-battery` with
    `charge_full_design_uah` and `energy_full_design_uwh`: only the
    capacity of design, not the level;
  - bad contacts of the tray, a weak spring, cells of unlike voltage.
  Nobody reads the level by voltage, nobody learns a curve. One voltage
  is given: 99 % at 3.73 V. The gauge of the AXP is the cause in all of
  them, as in our logs.
- postmarketOS, pmaports issue 2618 (uConsole CM4): `energy_full_design`
  8 Wh, `energy_full` 0. A patch for the A06 is named; not merged; the
  project is archived.
- uconsole-cloud (mikevitelli): logs of curves per cell type; its
  scripts of `V_OFF`, of the low battery and of the minimum voltage of the
  PMIC were removed in v0.3.1 (bus 0 hard coded, wrong on CM5).
- PinePhone (megi, xnux.eu): a patch of `axp20x_battery` that gives the
  level from a detailed OCV table in the device tree; OCV = V + I × R of
  the PMIC. Not upstream. The same idea as our module.
- libbattery (Pavel Machek, 2017-2020): a library of user space for the
  level by voltage; it stayed a proposal.
- The kernel itself, in `uconsole-7.3`:
  `drivers/power/supply/adc-battery-helper.c` (Hans de Goede, 2021-2025),
  used by `ug3105_battery` and `intel_dc_ti_battery`. It does what our
  module does:
  - reads V and I by one callback of the driver;
  - OCV = V - I × R, a mean of 8 polls;
  - the level by `power_supply_batinfo_ocv2cap()` from
    `ocv-capacity-table-0`;
  - R starts at `factory-internal-resistance-micro-ohms` and is learned:
    ΔV / ΔI when the current changes by 65 mA or more; outliers out of
    2/3..4/3 of the mean are dropped; not learned under 3.7 V or at a
    plug or an unplug of the charger;
  - status by the sign of the current (65 mA), `Full` by a GPIO or by OCV
    above `constant-charge-voltage-max` - 38 mV;
  - a poll every 5 s for the first 30, then every 30 s; again 1 s after
    `external_power_changed`;
  - properties: status, voltage_now, voltage_ocv, current_now, capacity,
    present, scope. No energy, no silence of the bus.
- What it means for us:
  - the helper is a hidden symbol (`ADC_BATTERY_HELPER`, no prompt): it is
    built only when a driver selects it. `bcm2711_defconfig` and
    `bcm2712_defconfig` select none, so it is not in our kernel;
  - to use it: a line in `uconsole-<platform>.config` of the kernel series
    (for example `CONFIG_BATTERY_UG3105=m`, which selects it), or a copy of
    the file in our package;
  - it differs from D40, D41, D93-D95: `Full` by OCV, not by bit 6 of
    0x01; no energy; reads of the bus under its mutex; no `-ENODATA` after
    the silence. Our module would wrap it, not replace it.
  - its learning of R (ΔV / ΔI at a step of the load) is what D34 and the
    daemon do with 6 reads after the start.
- Not found: anything that learns the curve from full to the silence of
  the PMIC, or that powers off on that silence.
- Proposed: Q18, whether the module uses `adc-battery-helper` or keeps its
  own code and takes from it only the learning of R.
- The user: take the count of R. (D104) Q18 so closed: the module keeps
  its own code; the daemon learns R as the helper does. Tried on the three
  logs, one read each 10 s (`uconsole/linux/notes/battery-level-software.md`):
  the log of 2026-11-08 gives 80 mΩ of 139 steps (21 outliers); the two
  logs of October have a steady load and give no step, so their runs keep
  R 0 and do not count in the mean of `gen-dts`. The step at the start
  (D34) is not taken: at `Full` the charger holds the voltage, which is not
  the OCV; the helper skips a plug or an unplug for the same cause.
- The user: keep all that was found in the notes of uconsole. Written:
  `uconsole/linux/notes/battery-level-software.md`, a line in its README;
  not committed there.

### The values in the device tree only

- The user: the module takes the values of the registers by the device
  tree; what Rex writes is kept there, with no default in the code. (D105)
- The user: all the defaults go to the device tree, set in full. (D106)
- Taken so:
  - `axp22x-soft-battery,reg-writes`: triples `<reg mask value>` on the
    cell, the five writes of Rex as the value in the overlay of the
    package; the current of the charge, `V_OFF` and the full voltage stay
    in `battery@0` of the overlay of the device, as now;
  - the overlay of the package, `axp22x-soft-battery.dts`, sets every
    setting and the model of the three logs; `gen-dts` sets again only the
    learned values; the module has no table built in;
  - a value missing or bad fails the probe: there is no value to fall back
    to. Without the line of the package in `config.txt` there is no
    battery.
  - `ocv-capacity-table-0` needs `ocv-capacity-celsius`
    (`power_supply_get_battery_info()`, `power_supply_core.c` line 875 of
    `uconsole-7.3`): the overlay of the package gives the mean temperature
    of the PMIC in the three logs.
- What stays in the code: the means of 30 s, the timeout of 20 s of
  `hw_protection_trigger()`, the bounds of the checks. They are not
  settings.
- The user: `gen-dts` makes an overlay of the values of the curves only,
  nothing more. (D107)
- What follows:
  - R, `energy_full` and the end of 0 % are those of the overlay of the
    package (87 mΩ, 24.79 Wh, 3.2 V) until it is changed by hand; what a
    run learns of them is in its file and the journal only;
  - the tables of the runs are made with R of each run (about 80 mΩ by
    the log of 2026-11-08); the module reads the curve with 87 mΩ. At
    1.5 A that is about 10 mV of OCV: about 2 % in the middle of the
    curve (30 mV for 5 %), up to 5 % on its flat part from 90 to 70 %
    (about 10 mV for 5 %). The level then shows that much low on a
    discharge. R of the package set by hand to the mean of the runs
    removes it.

### The packages

- The user: two packages of ebuild, the module and the daemon apart.
  Asked: the ebuilds now with skeletons, or the code first. The user: the
  ebuilds with skeletons. (D108)
- Made:
  - `module/`: `axp22x_soft_battery.c` binds to the cell and fails the
    probe ("not written yet"); `#error` with `CONFIG_BATTERY_AXP20X=y`;
    `Makefile` (`KDIR`); `axp22x-soft-battery.conf`;
    `axp22x-soft-battery.dts`, every value of D106: the curve of D59 as
    `ocv-capacity-table-0` (µV, percent), `ocv-capacity-celsius` 24 (the
    PMIC in the log of 2026-11-08; the other two logs have no temperature
    of the PMIC), the writes of Rex; `dtc -@` takes it;
  - `daemon/`: `lexopt` 0.3.2; the commands `daemon`, `gen-dts
    [--use-partial]`, `import <log>` read, nothing done (exit 1; a bad
    command line exits 2); `lto = "fat"`, `codegen-units = 1`; built here
    with no warning; the unit with `StateDirectory=axp22x-soft-battery`;
  - `package.sh`: the files in git of `module/` and `daemon/` into
    `files/module`, `files/daemon`; the sum into the ebuilds; `--check`;
  - the ebuilds in `uconsole/linux` (not committed there): the module by
    `linux-mod-r1` into `kernel/drivers/power/supply`, `CONFIG_CHECK` of
    `MFD_AXP20X`, `AXP20X_ADC`, `AXP20X_POWER`, a stop when
    `BATTERY_AXP20X` is built in, the elog of the line of `config.txt`;
    the daemon by `cargo`, `CRATES` from `Cargo.lock`, the Manifest by the
    sums of the crate (its sha256 is the one of `Cargo.lock`).
- Not tried: an emerge in unidev (no docker here); a build of the module
  against the tree of the kernel (no flex, no bison here).
- The user: stable arm64. Both ebuilds take `KEYWORDS="arm64"` (D108). An
  `emerge -uDN @world` that has them then takes the skeletons: the module
  fails its probe, and with the blacklist of `axp20x_battery` the system
  has no battery until the module works.
- The user: `gen-dts` writes into the overlay the values it worked out,
  not the curves only. (D109, replaces D107) So the error of R between the
  tables of the runs and the module (above) goes away once a run with
  steps of the load is there.

### More than one curve of the discharge

- The user: can there be more curves of the discharge; how does the kernel
  choose one?
- From `uconsole-7.3`: `ocv-capacity-table-0` .. `-19`
  (`POWER_SUPPLY_OCV_TEMP_MAX` 20, `power_supply.h` line 499), each with
  its temperature in `ocv-capacity-celsius`. The kernel chooses by the
  temperature only: `power_supply_batinfo_ocv2cap(info, ocv, temp)` takes
  the table with the temperature nearest to `temp`
  (`power_supply_find_ocv2cap_table()`, `power_supply_core.c` lines
  1282-1320), with no mix of two tables. `temp` is what the driver passes.
  R by temperature: `resistance-temp-table`, percent of
  `factory-internal-resistance-micro-ohms`.
- For us: no thermistor of the cells (D92). The one temperature is the
  PMIC (`in_temp` of `axp20x_adc`), which heats by the current of the
  charge, not the cells. A curve per load is not a thing of the kernel;
  the load is taken out by OCV = V + I × R.

### The form of the curve of the charge

- Proposed: pairs `<µA percent>`, at most 16; a grid of the percent of
  2 %, not of the current: the runs then give points at the same percents,
  and the mean is simple. The logs [cm5-charge.log.gz](../tools/axp-log/dump/cm5-charge.log.gz) and [cm5-charge2.log.gz](../tools/axp-log/dump/cm5-charge2.log.gz)
  end at 4142 mV and 780 mA, before the phase of constant voltage, so no
  real numbers yet.
- The user: confirmed. (D110)

### A node of its own

- The user: why the path
  `/axi/pcie@1000120000/rp1/i2c@70000/pmic@34/battery-power-supply`?
  Answered by "The paths of the nodes" above.
- The user: can the module be described by a node of its own, for the
  same overlay on other devices?
- Read: the overlays of `uconsole-7.3`: on the CM5 (uConsole, DevTerm)
  `pmic@34` is on `i2c-gpio` under RP1; on the CM4 on `&i2c0if` of the
  bcm2711: another path. `/battery@0` is the same in all;
  `clockworkpi-custom-battery` targets it by `target-path`.
- Proposed: the module stays bound to the cell (the IIO map of
  `axp20x_adc` is made for the name of the cell; the regmap of the parent;
  `supplied_from`; `axp20x_battery` would take the cell anyway); the values
  go to a node of its own at the root with a `simple-battery` of its own,
  found by the compatible, given to the power supply as `fwnode`. A
  binding to the own node was not taken: no IIO map for it, the regmap of
  the PMIC by hand.
- The user: yes. (D111) "The paths of the nodes" is no longer needed for
  the overlays.

### The properties of simple-battery

- The user: what in `simple-battery` is common, what only ours?
- All the properties of `axp22x-soft-battery-cells` are of `battery.yaml`;
  ours have the prefix and are on `axp22x-soft-battery`. `axp20x_battery`
  takes the voltage of the full charge from `voltage-max-design-microvolt`
  (`axp20x_battery.c` line 1105); the standard property of the target of
  the charge is `constant-charge-voltage-max-microvolt`.
  `charge-term-current-microamp` is near `full-current-microamp`, but ours
  is a bound for the read of bit 6 of 0x01, not the end of the charge:
  kept.
- The user: the standard property. (D112)
- The user: GPIO0: keep the write, do not look where it goes. (D113)
- The user: draw the scheme of B again (`3-variant-b.scheme`).

### The module

- The user: write the module in full and add it to repo-uconsole. (D114)
- Read in `uconsole-7.3` while writing:
  - `__power_supply_register()` reads `monitored-battery` of the fwnode of
    the power supply into `psy->battery_info`, then calls `desc->init`,
    then `device_add()` (`power_supply_core.c` lines 1780-1802): the
    checks go into `init`;
  - external_power_changed comes only by `supplied_from` (or
    `power-supplies`); `axp20x_ac_power.c` names the AC of the AXP221
    `axp22x-ac`;
  - `iio_read_channel_processed()` gives 0 on success, mV and mA here;
  - `hw_protection_trigger(reason, ms)` and `disable_delayed_work_sync()`
    are there.
- The check: `/opt/packages.sh` installs flex, bison, libelf-dev and bc
  now; the module built against the tree of `uconsole-7.3` for x86 with
  `W=1`: no warning; `checkpatch --strict`: one long line, a message.
- The user: in the module, a short text in simplified english in place of
  a number of a decision; no comment in the body of a function: a part that
  needs one becomes a function of its own. Then: split the module into
  files by part, not blocks. (D115) Done; built again (x86, `W=1`): no
  warning; `checkpatch --strict`: the one long line, a message.
- The user asked what the rule of udev
  `KERNEL=="axp20x-battery", ATTR{constant_charge_current_max}="2200000", ATTR{constant_charge_current}="2000000"`
  does. Read in `axp20x_battery.c`: it rounds down, the max to 2100000
  (memory only), the current to 1950000 (0x33 code 11), at each uevent of
  `axp20x-battery`. With our module it does nothing: no such device, no
  attribute to write. In our overlay: `constant-charge-current-max-microamp
  = <1950000>`.
- The user: the module must round, tell it in the journal, and take the
  rounded value. (D116) The direction is the safe one: the current and the
  target of the charge down, `V_OFF` up. A value out of the range of the
  register is still refused.
- The user: why does `sys-power/axp22x-soft-battery` pull
  `gentoo-sources` with `uconsole-pi-kernel` installed? `linux-mod-r1` has
  `DEPEND="virtual/linux-sources"` always; the virtual of gentoo lists the
  kernels of gentoo only, so Portage takes the first, `gentoo-sources`.
  Made in `uconsole/linux` (not committed): `virtual/linux-sources` of
  repo-uconsole, to `sys-kernel/uconsole-pi-kernel`, and the one of gentoo
  masked, as `virtual/dist-kernel` is.

### The program

- The user: write the daemon. (D117)
- Tried here: `import` of the three logs (`--r-start 87000 --v-min
  2900000`): 9060, 8351, 8192 mAh; R none, 97 mOhm of 1 step, 80 mOhm of
  139 steps; V_end 3104, 3151, 3160 mV; all three to `discharge/full/`.
  `gen-dts`: E_full 31.30 Wh, end 3210 mV, R 89 mOhm, 24 C, the table
  4219..3354 mV, near the curve of the package (4221..3351); `dtc -@`
  takes it. SIGTERM while it waits for the battery: exit 0.
- Not tried: the daemon on the device (a run to the silence, a charge,
  the power off).
- The user: the charger in or out is seen at once, but the values follow
  at the period. The first run after `external_power_changed()` came at
  once, but the current and bit 6 of 0x01 had not settled, and the next
  run was 10 s later. Now five more runs at 1 s follow, and the run at the
  change always tells upower. (D118) The failed samples of those runs
  count too: a silence then is seen up to 5 samples sooner.
- The user: R in the module too; the daemon keeps its own. Then: the R to
  start from is of the device tree. (D119) The daemon read
  `internal_resistance` to start; that is the R of the module now, so it
  reads `/proc/device-tree/axp22x-soft-battery-cells/factory-internal-resistance-micro-ohms`.
- The user: take points 1 and 2 of `adc-battery-helper`: `voltage_ocv`,
  and 30 samples each 5 s at the start. (D120)
- The user: one timer for the count, the values of now read at once on a
  request; as `adc-battery-helper` (it reads V and I at each request,
  under the lock of its work, with no window); with a window of 1 s. (D121)

### The review of the module

- The user: look for decisions that overlap or conflict; can the module
  be smaller?
- No conflict. Overlaps: two ways to sample sooner (D118, D120), with a
  race on `start_left`; the copy of R. Out of date: the head of
  `props.c`. Proposed: one way, the settings by a table, the check of the
  data in `live.c`. The user: yes. (D122)
- The size went from 1450 lines to the count in git; the table saves less
  than it seemed: its struct and macro take most of what the two chains
  took.
- The user: V_OFF as a `dtparam` of the overlay. (D123)
- The user: why `end-microvolt` and not the 0 % of the table? The table
  is by OCV = V + I × R; the AXP goes silent by V under the load. By the
  log of 2026-10-25 (2.87 A at the end) the table gave about 3 % at the
  silence, and upower acts at 2 %; V against the table would give 0 % at
  about 20 % under that load. Both kept.
- The user: `end-microvolt` as a `dtparam` too. (D124)
- The user: the rule of udev of `axp20x-battery` that sets
  `constant_charge_current_max` and `constant_charge_current`: will it
  work? No: no such device; `constant_charge_current_max` of ours is read
  only; there is no `constant_charge_current`. The user: make these
  properties writable by udev. Put off for a check first.
- The user: first a short shell script with `i2cget`: the value of
  `/proc/device-tree` against the register and against the module.
  Made: `tools/check-regs.sh`. The bus is found by the driver
  `axp20x-i2c`, or given. Tried here on a fake tree, sysfs and
  `i2cget`, with bash and busybox sh; not yet on the device.
- On the device (CM5, bus 3): each value OK; V_OFF 2.7 V by the
  parameter `v_off`. The user: what is "the charge is on" when no charger
  is in? Bit 7 of 0x33 is the enable of the charger, not a charge now.
  The script now tells it so, and adds ACIN and VBUS (0x00 bits 7, 5) and
  the charge now (0x01 bit 6).

## 2026-11-13

- The user: where does `energy-full-design` of upower (24.79 Wh) come
  from? From the overlay of the package. That value is the default of
  `clockworkpi-custom-battery`: 6700 mAh × 3.7 V. The cells in use hold
  about 9 Ah; `energy_full` of `gen-dts` is 32.33 Wh.
- The user: why does `gen-dts` not write it? It writes only what the
  runs give (D109); the design is the value of the maker, kept apart
  from the learned one (D75).
- What upower does with it (master of 2026-11-11): the health,
  `energy_full` / design, at most 100 %; `energy_full` when that is 0;
  the bound of a spike of `energy_now` over `energy_full`; a part of the
  id of the device, so the files of the history change with it. The
  level and the times do not use it.
- The user: why the capacity in Wh and in Ah? Ah is what the gauge of
  the AXP counts (`axp20x_battery` writes it to E0:E1); Wh is what user
  space needs. The module gives energy only (D95).
- The user: add `energy_full_design_uwh` to the overlay of the module.
  (D125)
- The user: past 5 in `charge/full/`, the runs learned on short spans go
  first, then the oldest. Why it matters: `gen-dts` makes the curve of the
  charge only where all the runs have points, so one charge started at
  95 % cuts it to 95-100 %. Options for "short": a run that did not see
  the start of the phase of constant voltage; a bound on its length; a
  sort by length (no: the whole runs differ by noise, and an old long one
  would stay for ever). The user: short = fewer points than the long
  ones; a bound of 80 % of the longest, so whole runs still go by age.
  The user: add the runs that started in the phase of constant voltage
  as the first to go. (D126)
- Not taken now: `gen-dts` could take at each step the mean of the runs
  that have it, not only the span common to all.
- The user: not "short" by groups and a bound, but shorter than the
  others: sort the runs by the voltage at the start, then by `seq`, and
  move out the last. So the order is the span of the reads, then the
  number. A new key `START_V_UV`; the old files have none and go first.
  (D126 changed)
- The user: `in0_min` and `in0_max` of the hwmon of the battery: V_OFF,
  and what else? hwmon takes them from `voltage_min` and `voltage_max`
  (`power_supply_hwmon.c`). `axp20x_battery` gives there V_OFF (0x31) and
  the target of the charge (0x33); the ABI: the lowest safe voltage on a
  discharge, the highest on a charge. So the second is the target of the
  charge, 4.2 V. (D127)
- The user: do all that is left. Taken: the mean of the curve of the
  charge on each step by the runs that have it (D128). The others need
  the device, a value of the user or a choice of the user.
- The plan of the module in the tree moved from `/workspace/plans/` to
  `in-tree.md` of the branch `plans` of this repository.
- The user: the current of the charge by udev is dropped. (D129)
- The user: upower is ignored. (D130)
- The user: `uconsole/linux` is not touched for now, but the patch 0010
  is deleted from `files/patches/uconsole-7.3/`. Its commit stays in
  `kernel/linux.git`, branch `uconsole-7.3-rc7`. `bump.sh --sum` and the
  commit there are left to the user.
- The user sets `energy_full_design_uwh` in `config.txt` of the device.

## 2026-11-19

- The journal of 2026-11-18: the AXP stopped to answer at 09:22:51, with
  the battery at 4.03 V; an undervoltage of the CM5 in the same seconds.
  The daemon read at 09:22:56, took it as the silence, saved the run in
  `discharge/invalid/` and powered the system off. The module had not
  found the silence: no line `AXP silent` in the journal.
- Why: a failed read at a request gives `-ENODATA` (D121), and the daemon
  takes `ENODATA` as the silence (D94). So one failed read was the
  silence, not 6 samples (D41).
- The error must be one the uevent of the class leaves out: `-ENODEV`,
  `-ENODATA` or `-EINVAL` (`add_prop_uevent()` of
  `power_supply_sysfs.c`); another error makes the whole uevent fail.
- Options: A, a failed read gives `-ENODEV`, and the daemon skips that
  read; B, a failed read gives the copy of the last sample of the timer,
  a fallback against `module.minimal`.
- The user: A. (D132)
- The user: a failed read must not be the silence; the module counts it.
  An error past the uevent is lost, and that is accepted. A read at a
  request is the duty of the reader.
- The daemon does not need the module for its data: the ADC is the IIO
  `axp22x-adc` (`axp_hwmon` is the same ADC). From the module it needs the
  status only: bit 6 of 0x01 is nowhere else. `capacity` is needed only
  for `STOP_LEVEL`, and the daemon counts it by OCV on the curve.
- The user: the daemon reads the ADC; the module gives the copy of the
  last sample (D133). Status from the module; with no module or no file,
  the daemon works it out by the current of the charge (D138).
- The user: the daemon waits 1 min: all reads failed for 1 min is the AXP
  gone (D139); always, not only with no module. The module counts its
  own: silence and guard. The user: no word of the daemon in the
  overlay; the values just larger.
- Found: the fast samples after the charger (5 at 1 s) count in the row,
  so the silence came in about 15 s and the guard in about 75 s. The
  user: count time (D134), the fast samples in the device tree.
- The user: `no-hardware-protect` (D135). Drop what is not needed (D136).
- The status had no damping: `Full` and `Not charging` swap while the
  voltage falls past the target less the margin after the end; the daemon
  with no bit 6 would swap `Charging` and `Full` on the current. The user:
  `Full` holds (D137).
- The user: `gen-dts` gives 98 and 100 only for the curve of the charge.
  Five runs of `charge/full/` of the device: the phase of constant voltage
  is 171-320 mAh, 2-3.5 % of 9067 mAh; the grid of 2 % starts at 98. The
  AXP ends the charge at about 215 mA; the current falls in steps (about
  1040 to 840 mA, 505 to 365 mA), the cause not known. The user: whole
  percents (D140). With the runs: `<1090708 97>, <1060354 98>,
  <740678 99>, <214000 100>`.
- The user: upower gives 15-21 days to empty at `Full` on AC. Found:
  upower gives a time to empty in any state but charging
  (`up-device-battery.c`), from `fabs(power_now)`; at `Full` the cells
  take 15-35 mA, and that is taken as a discharge. Its display device
  for more than one battery gives the time only on a discharge.
  xfce4-power-manager issue 240 has the same: 83 days at 100 %.
- Options: the module gives 0 for `power_now` and `current_now` at
  `Full`; or upower is patched. The drivers of the kernel (`axp20x_battery`,
  `bq27xxx`, `sbs-battery`, `max17042`) give the current as it is; a 0
  would be a workaround of upower in the module (`module.minimal`). The
  user: patch upower; the module stays.
- The user: the charger may be too weak for the load, so the charge
  falls on AC. Found: the module then said `Charging`, `Full` or `Not
  charging`, and the level could not fall with the charger in. The
  user: `Discharging` by the current (D141). The user: no threshold is
  needed; the sign is enough, as the cells take current at the full
  state. Not seen yet on the device: no log has a discharge on AC.
