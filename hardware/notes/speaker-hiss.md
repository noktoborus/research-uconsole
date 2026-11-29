# The speakers hiss at a low charge

## Question

Why do the speakers hiss when the battery is low, and how to stop it?

## What is reported

- Owners of the HackerGadgets 21700 board hear noise from the speakers
  below 50 % (`sources/forum/t23216.md`, post 21). vileer of
  HackerGadgets: "That's the issue with the CM5" (post 22).
- One owner heard it at 80-90 %; a weak spring of the cell holder was
  named as a cause (same file, posts 59, 61).
- The workarounds of forum topic 21014 turn off the power save of the
  sound driver or of the sound server: `power_save=0`, no
  `module-suspend-on-idle`, `suspend-timeout-seconds 0`. One owner of
  six reports a result
  (https://forum.clockworkpi.com/t/audio-noise-when-low-power-workaround/21014,
  read 2026-10-24).
- The gauge is wrong at a low charge: the percents above say little
  about the voltage ([discharge-cm5.md](discharge-cm5.md)).

## Hypothesis

Not checked on the device.

The sound path, from
`docs/clockworkpi/clockwork_Mainboard_V3.14_V5_Schematic.pdf`:

- The module gives the sound as PWM, AUD_PWM0 and AUD_PWM1.
- U401, NC7WZ16, buffers the PWM. Its supply, pin 5, is AUD_3V3.
- An RC filter, the switch U402 (WAS4729, supply AUD_3V3) and the
  amplifiers U403, U404 (AW8110, supply SYS_5V) follow.
- AUD_3V3 is ALDO1 of the AXP228 (the table of joined nets on the
  same sheet). ALDO1 is a linear regulator; its input ALDOIN is IPS,
  the battery behind the power path.
- The overlay sets ALDO1 to 3.3 V, name `audio-vdd`
  (`clockwork-uconsole-linux/sources/kernel/dts/clockworkpi-uconsole-cm5-overlay.dts`).

The swing of the PWM out of U401 is its supply. Noise on AUD_3V3 goes
into the sound as it is.

The claim: when the battery under load falls near 3.3 V plus the
dropout of ALDO1, ALDO1 stops to regulate. AUD_3V3 then follows IPS
with all its ripple: the load of the CPU, the current of the 5 V boost.
That ripple is the hiss.

What fits it:

- The hiss starts at a low charge and grows as the battery falls.
- A bad contact of a cell adds resistance and sag; the hiss starts
  earlier (posts 59, 61).
- The CM5 draws more than a CM4, so the sag and the ripple are larger
  ("the issue with the CM5").
- The amplifiers take SYS_5V, a regulated rail; they are less likely
  the cause.
- In the discharge of 2026-10-24 the battery fell below 3.5 V under
  1.6-1.7 A with about 28 % of the charge left
  ([discharge-cm5.md](discharge-cm5.md)).

## How to check it

1. **Lower ALDO1 while it hisses.** Register 28H sets ALDO1: 0.7 V +
   0.1 V a step, bits 4-0 (`docs/x-powers/axp228-v1.1.pdf`, REG 28H).
   `-f` is needed: the driver holds the address.

   ```sh
   sudo i2cget -f -y 3 0x34 0x28          # 0x1a = 3.3 V expected
   sudo i2cset -f -y 3 0x34 0x28 0x17     # 3.0 V
   sudo i2cset -f -y 3 0x34 0x28 0x15     # 2.8 V
   sudo i2cset -f -y 3 0x34 0x28 0x1a     # back to 3.3 V
   ```

   The hypothesis holds if the hiss stops at 3.0 V or 2.8 V and comes
   back at 3.3 V. The value is lost at the next boot. The bus is 3 on
   a CM5, 0 on a CM4.

2. **Measure AUD_3V3.** On C113, the capacitor of ALDO1, with a
   multimeter or better a scope, against the battery. The hypothesis
   holds if AUD_3V3 falls below 3.3 V and carries ripple when the hiss
   starts.

3. **Log the start of the hiss.** Run `tools/axp-log` and write down the
   time when the hiss starts. The hypothesis holds if it starts at the
   same battery voltage under the same load, whatever the gauge shows.

## If it holds

Keep ALDO1 low enough to stay in regulation down to the cut of the
device, near 3.10 V under load ([discharge-cm5.md](discharge-cm5.md)).
3.0 V is a first choice.

- The sound gets quieter: the swing of the PWM falls with AUD_3V3.
  3.0 V is about -0.8 dB against 3.3 V, 2.8 V about -1.4 dB.
- U401 and U402 must work at that supply. U401 must take 3.3 V inputs
  from the module at a lower supply. Check both datasheets first; they
  are not in `docs/`.

Ways to make it permanent:

1. **The overlay of the device**: a parameter for ALDO1, variant A
   below. The work is in clockwork-uconsole-linux.
2. **An overlay of its own**, loaded after `clockworkpi-uconsole-cm5`:
   variant B below.
3. **`i2cset` at each boot**, by a systemd unit. Easy, but it acts after
   the driver and it is lost if the driver sets the voltage again.
4. **A change of the board**: feed AUD_3V3 from a 3.3 V regulator off
   SYS_5V, which stays at 5 V while the battery falls. The sound keeps its
   level. It needs work on the board.

### Overlays

`aldo1` is made by the overlay of the device, not by the base device
tree. Any overlay that changes it loads after that overlay. The regulator
core sets a fixed voltage (min = max) at the probe of the driver, so the
new value acts from the boot.

**A. A parameter in the overlay of the device.** In
`clockworkpi-uconsole-cm5-overlay.dts` (and the CM4 one), add to
`__overrides__`:

```dts
audio_vdd_uv = <&reg_aldo1>, "regulator-min-microvolt:0",
               <&reg_aldo1>, "regulator-max-microvolt:0";
```

```ini
dtoverlay=clockworkpi-uconsole-cm5
dtparam=audio_vdd_uv=3000000
```

The default stays 3.3 V; one line changes it. It needs a new build of
the overlay in clockwork-uconsole-linux, and a patch to keep with each
kernel.

**B. An overlay of its own, by path.** The label `reg_aldo1` lives in
another overlay; a later overlay can not rely on it. The path of the node
can be read on the device:

```sh
find /proc/device-tree -type d -name aldo1
```

`uconsole-audio-vdd-overlay.dts`, with that path in place of `<PATH>`:

```dts
/dts-v1/;
/plugin/;

/ {
	compatible = "brcm,bcm2835";

	fragment@0 {
		target-path = "<PATH>";
		frag0: __overlay__ {
			regulator-min-microvolt = <3000000>;
			regulator-max-microvolt = <3000000>;
		};
	};

	__overrides__ {
		uv = <&frag0>, "regulator-min-microvolt:0",
		     <&frag0>, "regulator-max-microvolt:0";
	};
};
```

```sh
dtc -@ -I dts -O dtb -o /boot/firmware/overlays/uconsole-audio-vdd.dtbo uconsole-audio-vdd-overlay.dts
```

```ini
dtoverlay=clockworkpi-uconsole-cm5
dtoverlay=uconsole-audio-vdd
dtparam=uv=2800000
```

The overlay of the device stays as it is, and no kernel build is
needed. The path differs between the CM4 and the CM5 (the bus of the
PMIC is not the same); each needs its own path.

**Check after the boot**, for A or B:

```sh
xxd "$(find /proc/device-tree -type d -name aldo1)/regulator-max-microvolt"   # 002d c6c0 = 3000000, 002a b980 = 2800000
sudo i2cget -f -y 3 0x34 0x28    # 0x17 = 3.0 V, 0x15 = 2.8 V
sudo vclog -m | grep -i audio    # the dtparam the firmware read
```

## Open questions

- Is the hypothesis true? None of the checks is done.
- The dropout of ALDO1: not in `axp228-v1.1.pdf`.
- Do U401 and U402 work at 2.8-3.0 V, with 3.3 V inputs?
- Is there noise of another source too: the ripple of SYS_5V into the
  amplifiers, or the PWM of the CM5 itself?
