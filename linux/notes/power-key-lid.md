# The power key as a lid and a power key

## Question

Can a short press of the power key of the uConsole be a lid, and a long
press the power key, so that logind, UPower and sway see a lid? Worked
on 2026-11-16; the patches 0013-0016 of the series ([Kernel guide](../kernel.md)).

## How the system finds a lid

- The kernel reports a lid as `EV_SW`, `SW_LID` (1 closed, 0 open) of an
  input device.
- udev: an input device with `ID_INPUT_SWITCH=1` (set by the builtin
  `input_id` for any device with `EV_SW`,
  `src/udev/udev-builtin-input_id.c:417` of systemd 261.2) or
  `ID_INPUT_KEY=1` gets the tag `power-switch` (`rules.d/70-power-switch.rules`).
- logind takes the devices of that tag (`src/login/logind.c:233`,
  `:1027`) and watches those with `SW_LID` or `SW_DOCK`
  (`src/login/logind-button.c:498-505`). `LidClosed` of the Manager
  sends `PropertiesChanged` (`src/login/logind-dbus.c:3845`). There is no
  call of the bus to set the lid.
- UPower takes any input device whose `capabilities/sw` has `SW_LID`
  (`src/linux/up-input.c`); the lid is closed if any of them says so
  (`up_backend_update_lid_state()`, `src/linux/up-backend.c:97`),
  `LidIsPresent`, `LidIsClosed`; `IgnoreLid=` of `UPower.conf` only
  (UPower main, commit `bc6b320` of 2026-11-12).
- sway sees the lid by libinput: `bindswitch lid:on|off|toggle` (`sway(5)`).
- `SW_TABLET_MODE` (`tablet`) and `SW_KEYPAD_SLIDE` (`keypad_slide`) are
  other switches of sway; logind and UPower take only the lid.

## The power key of the AXP228

- The driver `axp20x-pek` sent `KEY_POWER` down and up on the edges of
  the key (`PEK_DBR`, `PEK_DBF`), and set the times by sysfs only
  (`startup`, `shutdown`); no property of the device tree.
- The AXP22x tells a short and a long press apart itself: IRQ18 and
  IRQ19 (REG 4AH bits 1, 0), enabled by REG 42H bits 1, 0; REG 36H bits
  5-4 the long press, 1, 1.5, 2 or 2.5 s ([axp228-v1.1.txt](../../hardware/docs/x-powers/text/axp228-v1.1.txt)
  of the hardware). `AXP22X_IRQ_PEK_SHORT` and `AXP22X_IRQ_PEK_LONG` are
  in the kernel (`include/linux/mfd/axp20x.h:763`, `drivers/mfd/axp20x.c:602`),
  but the cell of the key did not have them.
- A change on the forum of ClockworkPi did the same for the GameShell in
  2020: the short press `KEY_SUSPEND`, the long `KEY_POWER`
  (`https://forum.clockworkpi.com/t/enabling-standby-mode-using-the-power-key/5695`).
  No patch for the device tree upstream was found.

## Ways weighed

- A program of user space on `uinput` (`evemu-device` and
  `evemu-event`, `evsieve`, or a program of its own). evemu with a
  binding of sway and evsieve cannot tell a short press from a long one;
  only a program of its own could.
- No way with no program: udev (`hwdb`) changes the code of a key, not
  its type; logind has no action "lid" for a key.
- Chosen: the driver of the kernel takes IRQ18 and IRQ19.

## The patches

- 0013 `mfd: axp20x`: `PEK_SHORT`, `PEK_LONG` in the resources of the
  cell of the AXP22x.
- 0014 `Input: axp20x-pek`: the nodes `pek-short-press`,
  `pek-long-press` of the PMIC, with `linux,input-type` (`EV_KEY` by
  default, or `EV_SW`) and `linux,code`, as gpio-keys has them; the long
  one `x-powers,time-ms`; `x-powers,pek-power-off-ms` of the PMIC (0
  turns the hardware power off off). A key goes down and up; a switch
  turns over. With a press node, no `KEY_POWER` on the edges. AXP22x
  only.
- 0015 the binding `x-powers,axp152.yaml`.
- 0016 the overlay of the CM5: the short press `SW_LID`, 2.5 s
  `KEY_POWER`, 10 s the cut of the power.

Built with gcc for x86_64, `W=1`, no warning; `checkpatch.pl` clean but
the trailer; the overlay builds and decompiles to the values.

## The desktop

- sway: `bindswitch --locked lid:on output '*' power off` and `lid:off …
  power on` (repo-uconsole, `sway-bindings.conf`, the session and the
  login screen).
- Put off (the branch `plans` of the builder, `power-key-lid.md`):
  logind `HandlePowerKey=poweroff`, `HandlePowerKeyLongPress=ignore`,
  `HandleLidSwitch=ignore`, `HandleLidSwitchExternalPower=ignore`; the
  udev rule of the 10 s goes. Until then the key powers off by the cut of
  10 s only: a long press sends `KEY_POWER` down and up at once, and
  `HandlePowerKey=ignore` takes nothing.
- libinput turns an internal keyboard off while the lid is closed; the
  keyboard of the uConsole is on USB (434b:5543). A quirk
  `AttrKeyboardIntegration=internal` would make it internal.

## Open questions

- When IRQ18 and IRQ19 come: at the time of the long press or at the
  release; does a long press send a short one too?
- Does libinput turn the keyboard off while the lid is closed?
- `LidClosed`, `LidIsClosed`, the switch in `swaymsg -t get_inputs`, on
  the device.
