#!/usr/bin/env python3
"""Calibration of the battery gauge of the uConsole (AXP228).

  axp-calib.py record DIR
  axp-calib.py report DIR
  axp-calib.py write DIR

record logs one run into DIR, one file a run: DIR/<time>-<run>.jsonl.
Start it on the charger: the log then has the end of the charge. On the
battery it loads the CPUs with stress-ng, by steps; the backlight stays
at one level. It reads the PMIC straight from the bus and does not write
to it. When the PMIC stays silent on I2C for 10 polls in a row, it runs
poweroff: on the uConsole a deep sag leaves the AXP228 silent while the
CM5 runs on.

report reads every log of DIR, works out the values of the battery and
checks them against the registers of the PMIC.

write writes those values into the PMIC: the OCV table, the capacity,
the learning of capacity off, and the coulomb meter when the battery is
full or empty. Run it when the charger has ended the next charge. It
asks first. Then it says what to set in the system.

Runs as root. Needs the module i2c-dev for the bus.
"""

import argparse
import ctypes
import errno
import fcntl
import glob
import json
import os
import re
import shutil
import signal
import statistics
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone

PSY = "/sys/class/power_supply"

# Registers read in each sample. 00 power status, 01 mode and charge,
# 31 V_OFF, 48..4C IRQ status (read only: a write of 1 clears an IRQ of
# the driver), 78..7D the ADC of the battery, B8..BD gauge control,
# result, RDC, OCV, C0..DF the OCV table, E0..EF capacity, coulomb
# meter, percents, warning levels, tuning (AXP228 datasheet; AXP288C
# datasheet, tables 9-45, 10-91..10-109).
REGS = ([0x00, 0x01, 0x31] + list(range(0x48, 0x4D)) + list(range(0x78, 0x7E))
        + list(range(0xB8, 0xBE)) + list(range(0xC0, 0xF0)))
# Read once in the start record: the set up of the charger and power off.
SETUP_REGS = [0x30, 0x32, 0x33, 0x34, 0x36, 0x82, 0x84, 0x85]
# Pairs of registers that hold one value. Each pair is read until two
# reads in a row agree: the PMIC updates them while they are read.
PAIRS = [(0xBC, 0xBD), (0xE0, 0xE1), (0xE2, 0xE3), (0x78, 0x79), (0x7A, 0x7B),
         (0x7C, 0x7D)]

# Voltages of the 32 points of the OCV table C0..DF (AXP288C datasheet,
# table 9-45). That the AXP228 has the same table is an assumption.
OCV_POINTS_MV = [3132.8, 3273.6, 3344.0, 3414.4, 3484.8, 3555.2, 3590.4, 3608.0,
                 3625.6, 3643.2, 3660.8, 3696.0, 3731.2, 3766.4, 3801.6, 3819.2,
                 3836.8, 3854.4, 3872.0, 3907.2, 3942.4, 3977.6, 4012.8, 4048.0,
                 4083.2, 4118.4, 4136.0, 4153.6, 4188.8, 4224.0, 4259.2, 4294.4]
CAP_STEP_MAH = 1.456
THRESHOLDS_MV = [3700, 3600, 3500, 3400, 3300, 3200, 3100]

# record: a sample and a poll of the PMIC a second; below FAST_BELOW_MV the
# battery also every FAST_S; the log synced every SYNC_S and at each
# event; poweroff after SILENT_LIMIT polls in a row with no answer.
INTERVAL_S = 1
FAST_S = 0.1
FAST_BELOW_MV = 3400
SYNC_S = 5
SILENT_LIMIT = 10
# The load of record, on the battery only: stress-ng on all the CPUs, then
# on one, in a circle. The steps of the current give the resistance of
# the cells (report). Seconds, CPUs (0: all).
LOAD_STEPS = [(20 * 60, 0), (10 * 60, 1)]
# 0 % of the calibration: above the silence of the PMIC by the sag of the
# peak current and CUT_MARGIN_MV, and with CUT_RESERVE_MIN minutes of the
# mean current left.
CUT_MARGIN_MV = 50
CUT_RESERVE_MIN = 10
# write: the coulomb meter E2:E3 is set to 0 below this OCV (BC:BD) of
# the battery, to the capacity when the charge is done; else not set.
EMPTY_OCV_MV = 3600


# ---------------------------------------------------------------- system

def read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return ""


def num(text):
    if text == "" or text is None:
        return None
    for t in (int, float):
        try:
            return t(text)
        except (TypeError, ValueError):
            pass
    return text


def find_supply(kind):
    for d in sorted(glob.glob(PSY + "/*")):
        if read(d + "/type") == kind:
            return d
    return None


def find_pmic(bat):
    """The i2c device of the PMIC, the parent of the battery: <bus>-<addr>,
    0-0034 on a CM4, 3-0034 on a CM5."""
    name = os.path.basename(os.path.dirname(os.path.realpath(bat + "/device")))
    bus, _, addr = name.partition("-")
    try:
        return name, int(bus), int(addr, 16)
    except ValueError:
        return name, None, None


def find_iio(name):
    """The IIO device by its name, else by its parent: axp20x_adc matched
    by the device tree sets no name (axp20x_probe takes the name of
    platform_get_device_id(), NULL then), and the file name is not made.
    The parent is the platform device of the MFD cell, <name>[.<n>[.auto]]."""
    for d in sorted(glob.glob("/sys/bus/iio/devices/iio:device*")):
        parent = os.path.basename(os.path.dirname(os.path.realpath(d)))
        if read(d + "/name") == name or re.fullmatch(re.escape(name) + r"(\.\d+(\.auto)?)?", parent):
            return d
    return None


def iio_value(dev, chan):
    """raw, plus offset, times scale: mV, mA or m°C."""
    raw = read("%s/%s_raw" % (dev, chan)) if dev else ""
    if not raw:
        return None
    off = read("%s/%s_offset" % (dev, chan)) or "0"
    scale = read("%s/%s_scale" % (dev, chan)) or "1"
    return round((int(raw) + float(off)) * float(scale))


class I2cMsg(ctypes.Structure):
    _fields_ = [("addr", ctypes.c_uint16), ("flags", ctypes.c_uint16),
                ("len", ctypes.c_uint16), ("buf", ctypes.POINTER(ctypes.c_uint8))]


class I2cRdwr(ctypes.Structure):
    _fields_ = [("msgs", ctypes.POINTER(I2cMsg)), ("nmsgs", ctypes.c_uint32)]


I2C_RDWR = 0x0707
I2C_M_RD = 0x0001


class Bus:
    """/dev/i2c-<bus>. One I2C_RDWR is one transfer under the lock of the
    adapter: it does not mix with the transfers of the driver."""

    def __init__(self, bus, addr):
        self.addr = addr
        self.fd = os.open("/dev/i2c-%d" % bus, os.O_RDWR)

    def read(self, reg):
        out = (ctypes.c_uint8 * 1)(reg)
        inp = (ctypes.c_uint8 * 1)()
        msgs = (I2cMsg * 2)(I2cMsg(self.addr, 0, 1, out),
                            I2cMsg(self.addr, I2C_M_RD, 1, inp))
        fcntl.ioctl(self.fd, I2C_RDWR, I2cRdwr(msgs, 2))
        return inp[0]

    def write(self, reg, val):
        out = (ctypes.c_uint8 * 2)(reg, val)
        msgs = (I2cMsg * 1)(I2cMsg(self.addr, 0, 2, out))
        fcntl.ioctl(self.fd, I2C_RDWR, I2cRdwr(msgs, 1))

    def pair(self, hi, lo):
        prev = None
        for _ in range(4):
            cur = (self.read(hi), self.read(lo))
            if cur == prev:
                return cur, False
            prev = cur
        return prev, True

    def regs(self, regs):
        """{"aa": "vv"} and the pairs that did not settle."""
        out = {r: self.read(r) for r in regs}
        torn = []
        for hi, lo in PAIRS:
            if hi in out and lo in out:
                (out[hi], out[lo]), bad = self.pair(hi, lo)
                if bad:
                    torn.append("%02x" % hi)
        return {"%02x" % r: "%02x" % v for r, v in out.items()}, torn


def open_bus(bus, addr):
    if bus is None:
        return None, "the PMIC is no i2c device"
    try:
        return Bus(bus, addr), None
    except OSError as e:
        return None, "%s (load i2c-dev: modprobe i2c-dev)" % e


def cpu_times():
    t = [int(x) for x in read("/proc/stat").splitlines()[0].split()[1:]]
    return sum(t), t[3] + (t[4] if len(t) > 4 else 0)


def cpu_freq():
    fs = [read(p) for p in glob.glob(
        "/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq")]
    fs = [int(x) for x in fs if x]
    return max(fs) if fs else None


def cpu_temp():
    for z in sorted(glob.glob("/sys/class/thermal/thermal_zone*")):
        if read(z + "/type") in ("cpu-thermal", "cpu_thermal"):
            return num(read(z + "/temp"))
    return num(read("/sys/class/thermal/thermal_zone0/temp"))


def backlight_dev():
    return next(iter(sorted(glob.glob("/sys/class/backlight/*"))), None)


def backlight():
    b = backlight_dev()
    return num(read(b + "/brightness")) if b else None


def set_backlight(level):
    b = backlight_dev()
    try:
        with open(b + "/brightness", "w") as f:
            f.write("%d" % level)
        return True
    except (OSError, TypeError):
        return False


class Load:
    """stress-ng by the steps of LOAD_STEPS, at nice 19, so that the
    samples stay on time. on() starts or keeps the step of now; off()
    stops it."""

    TRIES = 3

    def __init__(self):
        self.proc, self.cpus, self.since = None, None, None
        self.failed = 0  # stress-ng ended by itself; after TRIES no more

    def step(self, t):
        cycle = sum(s for s, _ in LOAD_STEPS)
        x = (t - self.since) % cycle
        for secs, cpus in LOAD_STEPS:
            if x < secs:
                return cpus or os.cpu_count()
            x -= secs
        return LOAD_STEPS[0][1] or os.cpu_count()

    def on(self, t):
        """The CPUs loaded now, if they changed; else None."""
        if self.since is None:
            self.since = t
        cpus = self.step(t)
        if cpus == self.cpus and self.proc and self.proc.poll() is None:
            return None
        if self.proc and self.proc.poll() is not None:
            self.failed += 1
        if self.failed >= self.TRIES:
            self.proc, self.cpus = None, None
            return None
        self.stop()
        self.proc = subprocess.Popen(
            ["nice", "-n", "19", "stress-ng", "--cpu", str(cpus), "--quiet"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        self.cpus = cpus
        return cpus

    def off(self):
        """0 if it was on; else None."""
        if self.proc is None:
            return None
        self.stop()
        self.cpus, self.since = None, None
        return 0

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                os.killpg(self.proc.pid, signal.SIGTERM)
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(self.proc.pid, signal.SIGKILL)
                except OSError:
                    pass
            except OSError:  # it ended between poll() and killpg()
                pass
        self.proc = None


HWMON_VALUE = re.compile(r"^([a-z]+\d*_(input|average|lowest|highest)|pwm\d+)$")


def hwmon(skip=None, full=False):
    """Every hwmon device: {"hwmonN name": {file: value}}. A sample takes the
    values now (*_input, *_average, *_lowest, *_highest, pwmN); full takes
    every readable file, with labels and limits. skip is the i2c device of
    the PMIC: a device under it reads the bus, and is not read while the
    PMIC is silent. So is axp_hwmon, the iio-hwmon of the ADC of the PMIC:
    it is a platform device, not under the PMIC."""
    out = {}
    for d in sorted(glob.glob("/sys/class/hwmon/hwmon*"),
                    key=lambda p: int(re.sub(r"\D", "", os.path.basename(p)) or 0)):
        real = os.path.realpath(d)
        name = read(d + "/name")
        if skip and ("/%s/" % skip in real or name == "axp_hwmon"):
            continue
        vals = {}
        try:
            names = sorted(os.listdir(d))
        except OSError:
            continue
        for f in names:
            p = os.path.join(d, f)
            if f in ("name", "uevent") or not os.path.isfile(p):
                continue
            if not full and not HWMON_VALUE.match(f):
                continue
            if not os.access(p, os.R_OK):
                continue
            v = read(p)
            if v != "":
                vals[f] = num(v)
        key = "%s %s" % (os.path.basename(d), name)
        if full:
            vals = {"path": real, "values": vals}
        out[key] = vals
    return out


def vcgencmd(*args):
    if not shutil.which("vcgencmd"):
        return ""
    try:
        return subprocess.run(["vcgencmd"] + list(args), capture_output=True,
                              text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def pmic_adc():
    """EXT5V, the power of the CM5 and its rails, by the PMIC of the CM5.
    The CM4 firmware has no pmic_read_adc: then all None."""
    out = vcgencmd("pmic_read_adc")
    if "EXT5V" not in out:
        return None, None, None
    amps, volts, ext5v, rails = {}, {}, None, {}
    for line in out.splitlines():
        name, _, val = line.strip().partition(" ")
        val = val.partition("=")[2].rstrip("AV")
        try:
            v = float(val)
        except ValueError:
            continue
        rails[name] = v
        if name == "EXT5V_V":
            ext5v = round(v * 1000)
        elif name.endswith("_A"):
            amps[name[:-2]] = v
        elif name.endswith("_V"):
            volts[name[:-2]] = v
    mw = sum(amps[k] * volts[k] for k in amps if k in volts) * 1000
    return ext5v, round(mw) if amps else None, rails


def throttled():
    """get_throttled of the firmware: bit 0 under-voltage now, bit 16
    under-voltage since boot."""
    out = vcgencmd("get_throttled").strip()
    if "=" not in out:
        return None
    try:
        return int(out.partition("=")[2], 16)
    except ValueError:
        return None


def axp_interrupts():
    """The counts of the interrupts of the AXP in /proc/interrupts."""
    out = {}
    for line in read("/proc/interrupts").splitlines():
        if "axp" not in line.lower():
            continue
        f = line.split()
        counts = [int(x) for x in f[1:] if x.isdigit()]
        out[f[0].rstrip(":") + " " + f[-1]] = sum(counts)
    return out


class Kmsg:
    """/dev/kmsg, read with no wait: one record a read."""

    def __init__(self):
        try:
            self.fd = os.open("/dev/kmsg", os.O_RDONLY | os.O_NONBLOCK)
        except OSError:
            self.fd = None

    def read(self):
        out = []
        while self.fd is not None:
            try:
                raw = os.read(self.fd, 8192)
            except BlockingIOError:
                break
            except OSError as e:
                if e.errno == errno.EPIPE:  # overwritten before it was read
                    continue
                break
            head, _, msg = raw.decode(errors="replace").partition(";")
            f = head.split(",")
            try:
                out.append({"prio": int(f[0]) & 7, "seq": int(f[1]),
                            "ts_s": int(f[2]) / 1e6,
                            "msg": msg.split("\n", 1)[0]})
            except (IndexError, ValueError):
                pass
        return out


def upower_running():
    return bool(subprocess.run(["pgrep", "-x", "upowerd"], capture_output=True).stdout)


def upower_note():
    """upowerd runs its critical action at its own low level, before the
    end of the battery. It is not stopped here: only said."""
    conf = read("/etc/UPower/UPower.conf")
    keys = {}
    for line in conf.splitlines():
        k, _, v = line.partition("=")
        if v and not k.strip().startswith("#"):
            keys[k.strip()] = v.strip()
    action = keys.get("CriticalPowerAction")
    if not upower_running():
        return "upowerd: off"
    if action == "Ignore" and keys.get("AllowRiskyCriticalPowerAction") == "true":
        return "upowerd: on, CriticalPowerAction=Ignore"
    return ("upowerd runs, CriticalPowerAction=%s: it can power off or sleep before the\n"
            "end of the battery, and the run ends early. Before the run, either\n"
            "  systemctl stop upower\n"
            "or in /etc/UPower/UPower.conf, then systemctl restart upower:\n"
            "  CriticalPowerAction=Ignore\n"
            "  AllowRiskyCriticalPowerAction=true" % action)


def say(text):
    """A line to the terminal. With the terminal gone (ssh cut), nothing:
    the run goes on."""
    try:
        print(text, file=sys.stderr, flush=True)
    except OSError:
        pass


def check_sources(args):
    """Each source of the log, or why not and how to fix it. Returns what
    record needs, or exits with every problem at once."""
    bad = []

    def need(ok, what, fix):
        if not ok:
            bad.append((what, fix))
        return ok

    if os.geteuid() != 0:
        sys.exit("run as root: sudo %s" % " ".join(sys.argv))
    bat = find_supply("Battery")
    need(bat, "the battery in %s" % PSY,
         "load the driver: modprobe axp20x_battery; the overlay clockworkpi-uconsole-cm5 "
         "(or -cm4) must be in config.txt")
    ac = find_supply("Mains")
    need(ac, "the charger (type Mains) in %s" % PSY, "load the driver: modprobe axp20x_ac_power")
    adc = find_iio("axp22x-adc")
    need(adc, "the IIO device axp22x-adc", "load the driver: modprobe axp20x_adc")
    if adc:
        for ch in ("in_temp", "in_voltage0", "in_voltage1", "in_current1", "in_current2"):
            need(iio_value(adc, ch) is not None, "IIO %s of axp22x-adc" % ch,
                 "the driver axp20x_adc gives no such channel: check its version")
    bus = pmic = None
    if bat:
        for f in ("status", "capacity", "voltage_now", "current_now"):
            need(read(bat + "/" + f) != "", "%s/%s" % (bat, f),
                 "the driver gives no value: see dmesg | grep -i axp")
        pmic = find_pmic(bat)
        need(pmic[1] is not None, "the PMIC on I2C (the parent of the battery is %s)" % pmic[0],
             "the PMIC is not an i2c device: check the overlay")
        if pmic[1] is not None:
            bus, err = open_bus(pmic[1], pmic[2])
            if need(bus, "/dev/i2c-%d" % pmic[1],
                    "modprobe i2c-dev; to keep it: echo i2c-dev > /etc/modules-load.d/i2c-dev.conf"):
                try:
                    bus.read(0x00)
                except OSError as e:
                    need(False, "the PMIC at 0x%02x on bus %d: %s" % (pmic[2], pmic[1], e),
                         "the PMIC does not answer: see dmesg; i2cdetect -y %d" % pmic[1])
    need(shutil.which("vcgencmd"), "vcgencmd",
         "install it: raspi-utils on Raspberry Pi OS; elsewhere build https://github.com/raspberrypi/utils (vcgencmd); the Gentoo image has none yet")
    if shutil.which("vcgencmd"):
        need(pmic_adc()[0] is not None, "vcgencmd pmic_read_adc (EXT5V)",
             "the firmware has no pmic_read_adc: a CM5 is needed, or newer firmware")
        need(throttled() is not None, "vcgencmd get_throttled",
             "vcgencmd cannot reach the firmware: /dev/vcio must exist")
    try:
        os.close(os.open("/dev/kmsg", os.O_RDONLY | os.O_NONBLOCK))
        need(True, "", "")
    except OSError as e:
        need(False, "/dev/kmsg: %s" % e.strerror, "the kernel needs CONFIG_PRINTK; run as root")
    need(axp_interrupts(), "the interrupts of the AXP in /proc/interrupts",
         "the AXP has no interrupt: check `interrupts` of the PMIC node in the overlay")
    need(read("/sys/kernel/debug/regulator/regulator_summary"),
         "/sys/kernel/debug/regulator/regulator_summary",
         "mount debugfs: mount -t debugfs none /sys/kernel/debug")
    need(cpu_freq() is not None, "cpufreq scaling_cur_freq", "the kernel needs CONFIG_CPU_FREQ")
    need(cpu_temp() is not None, "the thermal zone of the CPU", "the kernel needs the thermal driver")
    need(hwmon(), "/sys/class/hwmon", "the kernel needs CONFIG_HWMON and the drivers of the sensors")
    need(backlight() is not None, "/sys/class/backlight", "load the driver of the backlight: modprobe ocp8178_bl")
    need(shutil.which("stress-ng"), "stress-ng, the load of the run",
         "install it: emerge app-benchmarks/stress-ng; apt install stress-ng")
    try:
        os.makedirs(args.dir, exist_ok=True)
        need(os.access(args.dir, os.W_OK), "write to %s" % args.dir, "give a writable directory")
    except OSError as e:
        need(False, "%s: %s" % (args.dir, e.strerror), "give a writable directory")
    if bad:
        msg = ["cannot record: %d sources are not there" % len(bad)]
        for what, fix in bad:
            msg.append("- %s\n  fix: %s" % (what, fix))
        sys.exit("\n".join(msg))
    return bat, ac, find_supply("USB"), adc, pmic, bus


# ---------------------------------------------------------------- record

def record(args):
    bat, ac, usb, adc, pmic, bus = check_sources(args)
    bus_error = None
    say(upower_note())
    bl = backlight_dev()
    bl_was = backlight()
    bl_level = (num(read(bl + "/max_brightness")) or 2) // 2
    run = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)
    path = os.path.join(args.dir, "%s-%s.jsonl" % (now.strftime("%Y%m%dT%H%M%SZ"), run))
    out = open(path, "a")
    last_sync = [time.monotonic()]

    def emit(rec, sync=False):
        out.write(json.dumps(rec, separators=(",", ":")) + "\n")
        out.flush()
        if sync or time.monotonic() - last_sync[0] >= SYNC_S:
            os.fsync(out.fileno())
            last_sync[0] = time.monotonic()

    regs, torn = ({}, [])
    setup = {}
    if bus:
        try:
            regs, torn = bus.regs(REGS)
            setup = {"%02x" % r: "%02x" % bus.read(r) for r in SETUP_REGS}
        except OSError as e:
            bus_error = str(e)
    ext5v, pmic_mw, rails = pmic_adc()
    emit({
        "type": "start", "run": run, "tool": "axp-calib",
        "time_utc": now.isoformat(timespec="seconds"), "unix": round(now.timestamp(), 1),
        "uptime_s": num(read("/proc/uptime").split()[0]),
        "boot_id": read("/proc/sys/kernel/random/boot_id"),
        "model": read("/proc/device-tree/model").rstrip("\0"),
        "kernel": os.uname().release, "cmdline": read("/proc/cmdline"),
        "interval_s": INTERVAL_S, "fast_interval_s": FAST_S,
        "fast_below_mv": FAST_BELOW_MV, "silent_limit": SILENT_LIMIT, "poweroff": True,
        "load_steps": [{"s": s, "cpus": c or os.cpu_count()} for s, c in LOAD_STEPS],
        "backlight_was": bl_was, "backlight_level": bl_level,
        "battery_path": bat,
        "battery": {k: num(read(bat + "/" + k)) for k in (
            "technology", "charge_full_design", "energy_full_design",
            "voltage_min_design", "voltage_max_design", "voltage_min", "voltage_max",
            "constant_charge_current", "constant_charge_current_max", "calibrate")},
        "pmic": {"device": pmic[0], "bus": pmic[1],
                 "address": "0x%02x" % pmic[2] if pmic[2] is not None else None,
                 "bus_error": bus_error},
        "regs": regs, "torn": torn, "setup_regs": setup,
        "throttled": throttled(), "ext5v_mv": ext5v, "pmic_rails": rails,
        "interrupts": axp_interrupts(), "hwmon": hwmon(full=True),
        "regulators": read("/sys/kernel/debug/regulator/regulator_summary") or None,
        "upower_running": upower_running(), "upower": upower_note(),
    }, sync=True)

    kmsg = Kmsg()
    # The kernel log of the boot up to now, then each new line.
    for k in kmsg.read():
        k.update(type="kmsg", run=run, before_start=True)
        emit(k)

    # A cut ssh gives SIGHUP: the run goes on. Ctrl-C or SIGTERM end it.
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    signal.signal(signal.SIGTERM, on_signal)

    start = time.monotonic()
    prev_cpu = cpu_times()
    fails, powered_off, volt_mv = 0, False, None
    next_full = start
    load = Load()
    say("recording to %s; on the battery stress-ng loads the CPUs; the backlight\n"
        "stays at %d; the silence of the PMIC runs poweroff after %d polls" % (
            path, bl_level, SILENT_LIMIT))
    load_failed = False
    try:
        while True:
            t = time.monotonic()
            for k in kmsg.read():
                k.update(type="kmsg", run=run)
                emit(k)
            if t >= next_full:
                next_full += INTERVAL_S
                if backlight() != bl_level:
                    set_backlight(bl_level)
                tot, idle = cpu_times()
                dt, di = tot - prev_cpu[0], idle - prev_cpu[1]
                prev_cpu = (tot, idle)
                regs, torn, err = {}, [], None
                if bus:
                    try:
                        bus.read(0x00)  # the poll: the PMIC answers or not
                        regs, torn = bus.regs(REGS)
                    except OSError as e:
                        err = "%s" % e
                if bus:
                    if err is None:
                        if fails:
                            emit({"type": "event", "run": run, "name": "axp_answers",
                                  "after_fails": fails, "elapsed_s": round(t - start, 2)},
                                 sync=True)
                        fails = 0
                    else:
                        fails += 1
                        emit({"type": "event", "run": run, "name": "axp_silent",
                              "fails": fails, "error": err,
                              "elapsed_s": round(t - start, 2)}, sync=True)
                ext5v, pmic_mw, rails = pmic_adc()
                now = datetime.now(timezone.utc)
                # A silent PMIC: the files of the driver fail too, each
                # after the timeout of the bus. They are not read, so that
                # the polls stay a second apart.
                silent = bool(bus) and err is not None
                rd = (lambda path: "") if silent else read
                rec = {
                    "type": "sample", "run": run,
                    "time_utc": now.isoformat(timespec="seconds"),
                    "unix": round(now.timestamp(), 2),
                    "uptime_s": num(read("/proc/uptime").split()[0]),
                    "elapsed_s": round(t - start, 2),
                    "bat_status": rd(bat + "/status"),
                    "bat_capacity": num(rd(bat + "/capacity")),
                    "bat_voltage_uv": num(rd(bat + "/voltage_now")),
                    "bat_current_ua": num(rd(bat + "/current_now")),
                    "bat_power_uw": num(rd(bat + "/power_now")),
                    "bat_energy_now_uwh": num(rd(bat + "/energy_now")),
                    "bat_calibrate": num(rd(bat + "/calibrate")),
                    "bat_health": rd(bat + "/health"),
                    "ac_online": num(rd(ac + "/online")) if ac else None,
                    "usb_online": num(rd(usb + "/online")) if usb else None,
                    "pmic_temp_mc": None if silent else iio_value(adc, "in_temp"),
                    "ts_mv": None if silent else iio_value(adc, "in_voltage0"),
                    "cpu_busy_pct": round(100 * (dt - di) / dt, 1) if dt else None,
                    "load1": num(read("/proc/loadavg").split()[0]),
                    "cpu_freq_khz": cpu_freq(), "cpu_temp_mc": cpu_temp(),
                    "backlight": backlight(),
                    "hwmon": hwmon(skip=pmic[0] if silent else None),
                    "ext5v_mv": ext5v, "pmic_mw": pmic_mw, "pmic_rails": rails,
                    "throttled": throttled(), "interrupts": axp_interrupts(),
                    "bus_ok": bool(bus) and err is None, "bus_error": err,
                    "regs": regs, "torn": torn,
                }
                # The load: on while on the battery, off on a charger. A
                # silent PMIC gives no state: the load stays as it is.
                if rec["ac_online"] is not None:
                    on_bat = not rec["ac_online"] and not rec["usb_online"]
                    changed = load.on(t) if on_bat else load.off()
                    if changed is not None:
                        emit({"type": "event", "run": run, "name": "load", "cpus": changed,
                              "elapsed_s": round(t - start, 2)}, sync=True)
                if load.failed >= Load.TRIES and not load_failed:
                    load_failed = True
                    emit({"type": "event", "run": run, "name": "load_failed",
                          "elapsed_s": round(t - start, 2)}, sync=True)
                    say("stress-ng ends by itself: the run goes on with no load")
                rec["load_cpus"] = load.cpus or 0
                rec["sample_ms"] = round((time.monotonic() - t) * 1000)
                emit(rec)
                v = rec["bat_voltage_uv"]
                volt_mv = v / 1000 if isinstance(v, (int, float)) else volt_mv
                say("%s %s%% %s mV %s mA load %d%s" % (
                    rec["time_utc"], rec["bat_capacity"], round(volt_mv or 0),
                    (rec["bat_current_ua"] or 0) // 1000 if isinstance(
                        rec["bat_current_ua"], int) else "?", rec["load_cpus"],
                    "" if rec["bus_ok"] else " AXP silent %d" % fails))
                if bus and fails >= SILENT_LIMIT and not powered_off:
                    powered_off = True
                    emit({"type": "event", "run": run, "name": "poweroff",
                          "fails": fails, "elapsed_s": round(t - start, 2)}, sync=True)
                    say("the PMIC is silent: poweroff")
                    subprocess.Popen([shutil.which("poweroff") or "/sbin/poweroff"])
            # Near the end of the discharge: the battery fast, by the IIO of
            # the driver, to catch the sag.
            fast = (volt_mv is not None and volt_mv < FAST_BELOW_MV
                    and not (bus and fails))
            if fast:
                t = time.monotonic()
                emit({"type": "fast", "run": run, "elapsed_s": round(t - start, 3),
                      "uptime_s": num(read("/proc/uptime").split()[0]),
                      "bat_mv": iio_value(adc, "in_voltage1"),
                      "chrg_ma": iio_value(adc, "in_current1"),
                      "dischrg_ma": iio_value(adc, "in_current2")})
                wake = min(next_full, time.monotonic() + FAST_S)
            else:
                wake = next_full
            time.sleep(max(0, wake - time.monotonic()))
    except KeyboardInterrupt as e:
        try:
            emit({"type": "end", "run": run,
                  "reason": e.args[0] if e.args else "interrupt",
                  "elapsed_s": round(time.monotonic() - start, 2)}, sync=True)
        except OSError:
            pass
    finally:
        # Also on an error: stress-ng runs in a session of its own and would
        # go on with no record.
        load.off()
        if bl_was is not None:
            set_backlight(bl_was)


def on_signal(signum, frame):
    raise KeyboardInterrupt("terminated")


# ---------------------------------------------------------------- logs

def read_log(path):
    """The records of a log; a line cut by the end of the power is skipped.
    Takes the logs of axp-log too, UTF-16 of PowerShell as well."""
    recs, bad = [], 0
    with open(path, "rb") as f:
        enc = "utf-16" if f.read(2) in (b"\xff\xfe", b"\xfe\xff") else "utf-8"
    with open(path, encoding=enc, errors="replace") as f:
        for line in f:
            try:
                rec = json.loads(line)
                rec["type"]
                recs.append(rec)
            except (ValueError, KeyError, TypeError):
                bad += 1
    return recs, bad


def load_runs(d):
    """{run: {"file", "start", "samples", "events", "kmsg", "fast", "end"}}
    in the order of their start."""
    runs = {}
    files = sorted(glob.glob(os.path.join(d, "*.jsonl")) + glob.glob(os.path.join(d, "*.log")))
    for p in files:
        recs, bad = read_log(p)
        for r in recs:
            run = r.get("run")
            if run is None:
                continue
            x = runs.setdefault(run, {"file": p, "start": None, "samples": [],
                                      "events": [], "kmsg": [], "fast": [], "end": None,
                                      "bad": 0})
            t = r["type"]
            if t == "start":
                x["start"] = r
            elif t == "sample":
                x["samples"].append(r)
            elif t == "event":
                x["events"].append(r)
            elif t == "kmsg":
                x["kmsg"].append(r)
            elif t == "fast":
                x["fast"].append(r)
            elif t == "end":
                x["end"] = r
        if bad and recs:
            runs[recs[-1].get("run")]["bad"] = bad
    return dict(sorted(runs.items(), key=lambda kv: (kv[1]["start"] or {}).get("unix", 0)))


def reg(regs, a):
    v = (regs or {}).get("%02x" % a)
    return int(v, 16) if v is not None else None


def pair_val(regs, hi, lo, bits_hi=0x7F):
    h, l = reg(regs, hi), reg(regs, lo)
    if h is None or l is None:
        return None, None
    return (h & bits_hi) << 8 | l, h >> 7


def ocv_mv(regs):
    h, l = reg(regs, 0xBC), reg(regs, 0xBD)
    if h is None or l is None:
        return None
    return round(((h << 4) | (l & 0xF)) * 1.1)


def table_of(regs):
    t = [reg(regs, a) for a in range(0xC0, 0xE0)]
    return None if None in t else t


def v_off_mv(regs):
    r = reg(regs, 0x31)
    return None if r is None else 2600 + 100 * (r & 7)


def cur_ma(s):
    """Discharge current, mA, positive; charge negative."""
    c = s.get("bat_current_ua")
    if not isinstance(c, (int, float)):
        return None
    c = c / 1000
    st = s.get("bat_status")
    if st == "Discharging":
        return abs(c)
    if st in ("Charging", "Full"):
        return -abs(c)
    return -c


def volt(s):
    v = s.get("bat_voltage_uv")
    return v / 1000 if isinstance(v, (int, float)) else None


def segments(samples, status, gap_s=120):
    """Runs of samples with this status, a gap of up to gap_s allowed."""
    segs, cur = [], []
    for s in samples:
        ok = (s.get("bat_status") in status and volt(s) is not None
              and cur_ma(s) is not None)
        if ok:
            if cur and float(s["elapsed_s"]) - float(cur[-1]["elapsed_s"]) > gap_s:
                segs.append(cur)
                cur = []
            cur.append(s)
    if cur:
        segs.append(cur)
    return segs


def integrate(seg):
    """[(q_mah, e_wh)] for each sample, from the first, by the trapezoid."""
    q = e = 0.0
    out = [(0.0, 0.0)]
    for p, s in zip(seg, seg[1:]):
        dt = float(s["elapsed_s"]) - float(p["elapsed_s"])
        ip, i = abs(cur_ma(p)), abs(cur_ma(s))
        q += (ip + i) / 2 * dt / 3600
        e += (ip * volt(p) + i * volt(s)) / 2e6 * dt / 3600
        out.append((q, e))
    return out


def rolling_median(xs, n=15):
    out = []
    for i in range(len(xs)):
        w = [x for x in xs[max(0, i - n + 1):i + 1] if x is not None]
        out.append(statistics.median(w) if w else None)
    return out


# ---------------------------------------------------------------- analysis

def analyse_discharge(run, seg, cut_mv):
    qe = integrate(seg)
    vs = rolling_median([volt(s) for s in seg])
    total_q, total_e = qe[-1]
    a = {"run": run, "samples": len(seg),
         "start_utc": seg[0].get("time_utc"), "end_utc": seg[-1].get("time_utc"),
         "hours": (float(seg[-1]["elapsed_s"]) - float(seg[0]["elapsed_s"])) / 3600,
         "start_mv": volt(seg[0]), "start_ocv_mv": ocv_mv(seg[0].get("regs")),
         "end_mv": volt(seg[-1]), "total_mah": total_q, "total_wh": total_e,
         "mean_ma": statistics.mean(abs(cur_ma(s)) for s in seg),
         "peak_ma": max(abs(cur_ma(s)) for s in seg)}
    a["mean_w"] = total_e / a["hours"] if a["hours"] else None
    a["full_start"] = (a["start_ocv_mv"] or 0) >= 4100
    # Charge and energy out when the battery, median of 15 s, first falls
    # to each threshold: a short sag does not count.
    def crossing(mv):
        for i, v in enumerate(vs):
            if v is not None and v <= mv:
                return {"mah": qe[i][0], "wh": qe[i][1], "utc": seg[i].get("time_utc"),
                        "ocv_mv": ocv_mv(seg[i].get("regs")), "i": i}
        return None
    th = {mv: crossing(mv) for mv in THRESHOLDS_MV}
    a["thresholds"] = {k: v for k, v in th.items() if v}
    a["vs"], a["qe"] = vs, qe
    c = crossing(cut_mv)
    if c:
        a["cut"] = dict(c, mv=cut_mv, reached=True)
    else:
        a["cut"] = {"mv": cut_mv, "mah": total_q, "wh": total_e, "reached": False,
                    "i": len(seg) - 1}
    qcut = a["cut"]["mah"]

    # The OCV table: the percent of the charge left down to the cut, at
    # each point of OCV of the gauge (BC:BD), the value the PMIC compares
    # with its table.
    pts = [(ocv_mv(s.get("regs")), 100 * (qcut - q) / qcut if qcut else None)
           for s, (q, _) in zip(seg, qe)]
    pts = [(o, p) for o, p in pts if o is not None and p is not None]
    table = []
    for mv in OCV_POINTS_MV:
        near = [p for o, p in pts if abs(o - mv) <= 8]
        if near:
            table.append(statistics.median(near))
        elif pts and mv > max(o for o, _ in pts):
            table.append(100.0)
        elif pts and mv < min(o for o, _ in pts):
            table.append(0.0)
        else:
            table.append(None)
    # Fill holes between points, then make it rise.
    for i, v in enumerate(table):
        if v is None:
            lo = next((table[j] for j in range(i - 1, -1, -1) if table[j] is not None), 0.0)
            hi = next((table[j] for j in range(i + 1, len(table)) if table[j] is not None), 100.0)
            table[i] = (lo + hi) / 2
    out, top = [], 0
    for v in table:
        top = max(top, min(100, max(0, round(v))))
        out.append(top)
    out[-1] = 100
    a["ocv_table"] = out if pts else None

    # Resistance by steps of the load: two samples a second apart, the
    # current changed by 300 mA or more.
    rs = []
    for (p, s), (qp, _) in zip(zip(seg, seg[1:]), qe):
        di = abs(cur_ma(s)) - abs(cur_ma(p))
        dt = float(s["elapsed_s"]) - float(p["elapsed_s"])
        if abs(di) >= 300 and dt <= 2.5:
            r = -(volt(s) - volt(p)) / di * 1000
            if 10 <= r <= 1000:
                rs.append((100 * (qcut - qp) / qcut if qcut else 0, r))
    a["r_mohm"] = statistics.median(r for _, r in rs) if rs else None
    a["r_by_left"] = {}
    for lo in range(0, 100, 20):
        b = [r for left, r in rs if lo <= left < lo + 20]
        if b:
            a["r_by_left"]["%d-%d %%" % (lo, lo + 20)] = (statistics.median(b), len(b))
    a["r_steps"] = len(rs)

    # Sag: the lowest voltage and its current.
    m = min(range(len(seg)), key=lambda i: volt(seg[i]))
    a["min_mv"], a["min_at_ma"] = volt(seg[m]), abs(cur_ma(seg[m]))

    # The gauge against the count of this run.
    diffs = []
    for s, (q, _) in zip(seg, qe):
        b9 = reg(s.get("regs"), 0xB9)
        if b9 is not None and b9 >> 7 and qcut:
            diffs.append(((b9 & 0x7F) - 100 * max(0, qcut - q) / qcut, s.get("time_utc")))
    if diffs:
        worst = max(diffs, key=lambda d: abs(d[0]))
        a["gauge_err"] = {"max_pct": worst[0], "at": worst[1],
                          "mean_abs_pct": statistics.mean(abs(d) for d, _ in diffs)}
    # Jumps of the coulomb meter that the current does not explain.
    jumps = []
    for (p, s), (qp, _), (qs, _) in zip(zip(seg, seg[1:]), qe, qe[1:]):
        cp = pair_val(p.get("regs"), 0xE2, 0xE3)[0]
        cs = pair_val(s.get("regs"), 0xE2, 0xE3)[0]
        if cp is None or cs is None:
            continue
        d = (cs - cp) * CAP_STEP_MAH + (qs - qp)
        if abs(d) > 30:
            jumps.append({"utc": s.get("time_utc"), "mah": round(d),
                          "ocv_mv": ocv_mv(s.get("regs")),
                          "e4": (reg(s.get("regs"), 0xE4) or 0) & 0x7F})
    a["cm_jumps"] = jumps
    return a


def analyse_charge(run, seg):
    qe = integrate(seg)
    last = seg[-1]
    r01 = reg(last.get("regs"), 0x01)
    return {"run": run, "samples": len(seg), "start_utc": seg[0].get("time_utc"),
            "end_utc": last.get("time_utc"),
            "hours": (float(last["elapsed_s"]) - float(seg[0]["elapsed_s"])) / 3600,
            "in_mah": qe[-1][0], "in_wh": qe[-1][1], "start_mv": volt(seg[0]),
            "end_mv": volt(last), "end_ma": abs(cur_ma(last)),
            "done": last.get("bat_status") == "Full" or (r01 is not None and not r01 >> 6 & 1)}


def learning(run, samples):
    """The changes of B8 bit 4 (the calibration runs) and of E0:E1."""
    ev, pb8, pcap = [], None, None
    for s in samples:
        rg = s.get("regs")
        b8 = reg(rg, 0xB8)
        cap, valid = pair_val(rg, 0xE0, 0xE1)
        if b8 is not None and pb8 is not None and (b8 >> 4 & 1) != (pb8 >> 4 & 1):
            ev.append((s.get("time_utc"), "calibration %s" % ("starts" if b8 >> 4 & 1 else "ends"),
                       ocv_mv(rg)))
        if cap is not None and pcap is not None and cap != pcap and s.get("torn") is not None \
                and not s.get("torn"):
            ev.append((s.get("time_utc"), "E0:E1 %d -> %d mAh" % (
                round(pcap * CAP_STEP_MAH), round(cap * CAP_STEP_MAH)), ocv_mv(rg)))
        pb8 = b8 if b8 is not None else pb8
        pcap = cap if cap is not None else pcap
    return ev


def analyse_end(x):
    """How the run ended: the silence of the PMIC, what the CM5 saw."""
    s = x["samples"]
    out = {"end_record": (x["end"] or {}).get("reason")}
    ev = x["events"]
    sil = [e for e in ev if e.get("name") == "axp_silent"]
    good = [p for p in s if p.get("bus_ok", bool(p.get("regs")))]
    first_bad = next((p for p in s if not p.get("bus_ok", bool(p.get("regs")))
                      and good and float(p["elapsed_s"]) > float(good[0]["elapsed_s"])), None)
    if sil or first_bad:
        t0 = float(sil[0]["elapsed_s"]) if sil else float(first_bad["elapsed_s"])
        before = [p for p in good if float(p["elapsed_s"]) < t0]
        lg = before[-1] if before else None
        after = [p for p in s if float(p["elapsed_s"]) >= t0]
        out["silent"] = {
            "elapsed_s": t0,
            "utc": (first_bad or {}).get("time_utc") or (lg or {}).get("time_utc"),
            "last_mv": volt(lg) if lg else None, "last_ma": abs(cur_ma(lg)) if lg and cur_ma(lg) is not None else None,
            "last_ocv_mv": ocv_mv(lg.get("regs")) if lg else None,
            "errors": sorted({e.get("error") for e in sil if e.get("error")}),
            "answers_again": sum(1 for e in ev if e.get("name") == "axp_answers"),
            "cm5_after_s": (float(after[-1]["elapsed_s"]) - t0) if after else 0,
            "ext5v_after_mv": [p.get("ext5v_mv") for p in after if p.get("ext5v_mv")][:1]
            + [p.get("ext5v_mv") for p in after if p.get("ext5v_mv")][-1:],
        }
        fast = [f for f in x["fast"] if f.get("bat_mv") and float(f["elapsed_s"]) < t0]
        if fast:
            m = min(fast, key=lambda f: f["bat_mv"])
            out["silent"]["fast_min_mv"] = m["bat_mv"]
            out["silent"]["fast_min_ma"] = m.get("dischrg_ma")
        up0 = (lg or {}).get("uptime_s")
        if up0 is not None:
            out["kmsg"] = [k for k in x["kmsg"] if not k.get("before_start")
                           and up0 - 30 <= k["ts_s"] <= up0 + 600 and
                           (k["prio"] <= 4 or any(w in k["msg"].lower() for w in
                            ("axp", "i2c", "dsi", "voltage", "power")))][:40]
    po = [e for e in ev if e.get("name") == "poweroff"]
    if po:
        out["poweroff_s"] = float(po[0]["elapsed_s"])
    th = [p.get("throttled") for p in s if p.get("throttled") is not None]
    if th:
        out["throttled_seen"] = "0x%x" % (th[-1])
        u = next((p for p in s if (p.get("throttled") or 0) & 1), None)
        out["undervoltage_utc"] = u.get("time_utc") if u else None
        out["undervoltage_mv"] = volt(u) if u else None
    return out


def auto_cut(a, silent, margin_mv, reserve_min):
    """The battery voltage under load that is 0 %, from the run to the
    silence of the PMIC: above the silence by the sag of the peak current
    and a margin, and with reserve_min minutes of the mean load left."""
    vs_mv, last_ma = silent.get("last_mv"), silent.get("last_ma")
    r = a.get("r_mohm")
    sag = (a["peak_ma"] - a["mean_ma"]) * r / 1000 if r else 0
    by_sag = vs_mv + sag + margin_mv
    need = a["mean_ma"] * reserve_min / 60
    total = a["total_mah"]
    by_time = next((v for v, (q, _) in zip(a["vs"], a["qe"])
                    if v is not None and q >= total - need), a["vs"][-1])
    cut = -(-max(by_sag, by_time) // 10) * 10
    return int(cut), {"silent_mv": vs_mv, "silent_ma": last_ma, "r_mohm": r,
                      "peak_ma": a["peak_ma"], "mean_ma": a["mean_ma"], "sag_mv": sag,
                      "margin_mv": margin_mv, "by_sag_mv": by_sag,
                      "reserve_min": reserve_min, "reserve_mah": need,
                      "by_time_mv": by_time}


def analyse(args):
    d = args.dir
    runs = load_runs(d)
    if not runs:
        sys.exit("no logs in %s" % d)
    cut_mv = 3300

    def discharges(cut):
        out = []
        for run, x in runs.items():
            for seg in segments(x["samples"], ("Discharging",)):
                if len(seg) >= 60:
                    out.append(analyse_discharge(run, seg, cut))
        return out

    def pick(dis):
        # The last discharge from a full charge; else the longest.
        p = [a for a in dis if a["full_start"]][-1:] or sorted(
            dis, key=lambda a: a["total_mah"])[-1:]
        return p[-1] if p else None

    dis = discharges(cut_mv)
    cal = pick(dis)
    why = None if cal else "no discharge in the logs: record one from a full charge to the end"
    if cal:
        silent = analyse_end(runs[cal["run"]]).get("silent")
        if not silent or silent.get("last_mv") is None:
            # Without the silence 0 % is not known: no calibration.
            why = ("0 %% comes from a run to the silence of the PMIC; run %s has none: "
                   "record a run to the end" % cal["run"])
            cal = None
        else:
            cut_mv, auto_info = auto_cut(cal, silent, CUT_MARGIN_MV, CUT_RESERVE_MIN)
            dis = discharges(cut_mv)
            cal = pick(dis)
            cal["cut"]["auto"] = auto_info
    chg = []
    for run, x in runs.items():
        for seg in segments(x["samples"], ("Charging", "Full")):
            if len(seg) >= 60:
                chg.append(analyse_charge(run, seg))
    return runs, dis, chg, cal, why


# ---------------------------------------------------------------- live

def live_regs():
    """The registers of the PMIC now, if this runs on the device as root;
    else None and why."""
    bat = find_supply("Battery")
    if not bat:
        return None, "no battery here: not the device"
    pmic = find_pmic(bat)
    bus, err = open_bus(pmic[1], pmic[2])
    if not bus:
        return None, err
    try:
        regs, _ = bus.regs(REGS)
        return regs, "the PMIC now (%s)" % pmic[0]
    except OSError as e:
        return None, "the PMIC does not answer: %s" % e


def settings(cal):
    """The values to set, from the calibration discharge."""
    cut = cal["cut"]
    cap = int(cut["mah"] / CAP_STEP_MAH)
    return {"charge_uah": int(cut["mah"]) * 1000, "energy_uwh": int(cut["wh"] * 1000) * 1000,
            "e0": 0x80 | cap >> 8, "e1": cap & 0xFF, "cap_mah": cap * CAP_STEP_MAH,
            "table": cal["ocv_table"]}


# ---------------------------------------------------------------- report

def p(*a):
    print(*a)


def fmt(v, f="%.0f"):
    return "-" if v is None else f % v


def report(args):
    runs, dis, chg, cal, why = analyse(args)

    p("# Runs in %s" % args.dir)
    for run, x in runs.items():
        st = x["start"] or {}
        s = x["samples"]
        p("- %s %s: %d samples, %s..%s, %s, kernel %s%s" % (
            run, os.path.basename(x["file"]), len(s), s[0].get("time_utc") if s else "-",
            s[-1].get("time_utc") if s else "-",
            "end: %s" % x["end"]["reason"] if x["end"] else "no end record",
            st.get("kernel", "-"),
            "; %d lines cut" % x["bad"] if x["bad"] else ""))

    for a in dis:
        p("\n# Discharge, run %s%s" % (a["run"], "  <- calibration" if a is cal else ""))
        p("%s .. %s, %.2f h; %.0f -> %.0f mV, OCV at start %s mV%s" % (
            a["start_utc"], a["end_utc"], a["hours"], a["start_mv"], a["end_mv"],
            fmt(a["start_ocv_mv"]), "" if a["full_start"] else " (not from a full charge)"))
        p("out: %.0f mAh, %.2f Wh; mean %.0f mA, %s W; peak %.0f mA" % (
            a["total_mah"], a["total_wh"], a["mean_ma"], fmt(a["mean_w"], "%.2f"), a["peak_ma"]))
        p("lowest %.0f mV at %.0f mA" % (a["min_mv"], a["min_at_ma"]))
        p("| battery falls to | out, mAh | out, Wh | OCV, mV | time, UTC |")
        p("|---|---|---|---|---|")
        for mv in THRESHOLDS_MV:
            t = a["thresholds"].get(mv)
            if t:
                p("| %d mV | %.0f | %.2f | %s | %s |" % (mv, t["mah"], t["wh"],
                                                       fmt(t["ocv_mv"]), t["utc"]))
        p("| end of the run | %.0f | %.2f | | %s |" % (a["total_mah"], a["total_wh"], a["end_utc"]))
        p("resistance by load steps: %s mOhm (%d steps)%s" % (
            fmt(a["r_mohm"]), a["r_steps"], "".join(
                "; %s left: %.0f (%d)" % (k, v[0], v[1]) for k, v in a["r_by_left"].items())))
        if a.get("gauge_err"):
            g = a["gauge_err"]
            p("gauge B9 against the count down to %d mV: worst %+.0f %% at %s, mean %.1f %%" % (
                a["cut"]["mv"], g["max_pct"], g["at"], g["mean_abs_pct"]))
        if a["cm_jumps"]:
            p("jumps of the coulomb meter E2:E3 the current does not explain: %d; first: %s" % (
                len(a["cm_jumps"]), ", ".join("%s %+d mAh (OCV %s mV, E4 %d %%)" % (
                    j["utc"], j["mah"], j["ocv_mv"], j["e4"]) for j in a["cm_jumps"][:5])))

    for c in chg:
        p("\n# Charge, run %s" % c["run"])
        p("%s .. %s, %.2f h; in %.0f mAh, %.2f Wh; %.0f -> %.0f mV, end %.0f mA; %s" % (
            c["start_utc"], c["end_utc"], c["hours"], c["in_mah"], c["in_wh"], c["start_mv"],
            c["end_mv"], c["end_ma"], "done" if c["done"] else "NOT done: the end of the charge is not in the log"))

    for run, x in runs.items():
        ev = learning(run, x["samples"])
        if ev:
            p("\n# Learning of the gauge, run %s" % run)
            for t, what, o in ev[:20]:
                p("- %s %s (OCV %s mV)" % (t, what, fmt(o)))

    for run, x in runs.items():
        e = analyse_end(x)
        if "silent" not in e and "throttled_seen" not in e:
            continue
        p("\n# The end of run %s" % run)
        if "silent" in e:
            s = e["silent"]
            p("the PMIC went silent at %s: last battery %s mV at %s mA, OCV %s mV; errors %s" % (
                s["utc"], fmt(s["last_mv"]), fmt(s["last_ma"]), fmt(s["last_ocv_mv"]),
                ", ".join(s["errors"]) or "-"))
            if "fast_min_mv" in s:
                p("lowest battery in the fast samples before it: %s mV at %s mA" % (
                    s["fast_min_mv"], s.get("fast_min_ma")))
            p("the CM5 logged %.0f s after it; EXT5V %s mV; the PMIC answered again %d times" % (
                s["cm5_after_s"], " -> ".join(str(v) for v in s["ext5v_after_mv"]) or "-",
                s["answers_again"]))
        if "poweroff_s" in e:
            p("poweroff run at %.0f s of the run" % e["poweroff_s"])
        if e.get("undervoltage_utc"):
            p("the firmware saw under-voltage first at %s, battery %s mV" % (
                e["undervoltage_utc"], fmt(e["undervoltage_mv"])))
        if e.get("kmsg"):
            p("kernel log near the silence:")
            for k in e["kmsg"]:
                p("  [%10.3f] %s" % (k["ts_s"], k["msg"]))

    if not cal:
        p("\nno calibration: %s" % why)
        return
    check(args, runs, cal)


def check(args, runs, cal):
    want = settings(cal)
    live, src = live_regs()
    if live is None:
        last = next((s for x in reversed(list(runs.values()))
                     for s in reversed(x["samples"]) if s.get("regs")), None)
        regs = last.get("regs") if last else {}
        src = "the last sample with registers, %s (%s)" % (
            last.get("time_utc") if last else "-", src)
    else:
        regs = live
    st = runs[cal["run"]]["start"] or {}
    bat = dict(st.get("battery") or {})
    if live is not None:
        b = find_supply("Battery")
        for k in ("charge_full_design", "energy_full_design"):
            bat[k] = num(read(b + "/" + k))

    p("\n# Against the PMIC: %s" % src)
    p("calibration: run %s, 0 %% at %d mV of the battery%s" % (
        cal["run"], cal["cut"]["mv"],
        "" if cal["cut"]["reached"] else " (not reached: the end of the run)"))
    au = cal["cut"].get("auto")
    if au:
        p("0 %% worked out: the PMIC went silent at %.0f mV, %s mA.\n"
          "- by the sag: %.0f + (peak %.0f - mean %.0f mA) x %s mOhm = %.0f mV sag, + %d mV margin = %.0f mV\n"
          "- by the time: %d min at %.0f mA = %.0f mAh before the silence: %.0f mV\n"
          "- the higher one, up to 10 mV: %d mV; %.0f mAh left after 0 %%" % (
              au["silent_mv"], fmt(au["silent_ma"]), au["silent_mv"], au["peak_ma"],
              au["mean_ma"], fmt(au["r_mohm"]), au["sag_mv"], au["margin_mv"],
              au["by_sag_mv"], au["reserve_min"], au["mean_ma"], au["reserve_mah"],
              au["by_time_mv"], cal["cut"]["mv"], cal["total_mah"] - cal["cut"]["mah"]))
        if not au["r_mohm"]:
            p("  no steps of the load in the run: the sag is not known, only the margin counts")
    p("| value | now | from the log | state |")
    p("|---|---|---|---|")
    cap, valid = pair_val(regs, 0xE0, 0xE1)
    ok = lambda b: "ok" if b else "DIFFERS"
    if cap is not None:
        d = abs(cap * CAP_STEP_MAH - want["cap_mah"])
        p("| E0:E1 capacity | %.0f mAh%s | %.0f mAh | %s |" % (
            cap * CAP_STEP_MAH, "" if valid else " (not valid)", want["cap_mah"],
            ok(d < 0.03 * want["cap_mah"])))
    cfd = bat.get("charge_full_design")
    if cfd:
        p("| charge_full_design (config.txt) | %d uAh | %d uAh | %s |" % (
            cfd, want["charge_uah"], ok(abs(cfd - want["charge_uah"]) < 0.03 * want["charge_uah"])))
    efd = bat.get("energy_full_design")
    if efd:
        p("| energy_full_design (config.txt) | %d uWh | %d uWh | %s |" % (
            efd, want["energy_uwh"], ok(abs(efd - want["energy_uwh"]) < 0.03 * want["energy_uwh"])))
    tab = table_of(regs)
    if tab and want["table"]:
        dif = max(abs(a - b) for a, b in zip(tab, want["table"]))
        p("| C0..DF OCV table | %s | %s | %s (worst %d %%) |" % (
            " ".join("%d" % v for v in tab), " ".join("%d" % v for v in want["table"]),
            ok(dif <= 3), dif))
    b8 = reg(regs, 0xB8)
    if b8 is not None:
        p("| B8 learning of capacity (bit 5) | %s | off: the driver writes E0:E1 on each boot | %s |" % (
            "on" if b8 >> 5 & 1 else "off", ok(not b8 >> 5 & 1)))
    e6 = reg(regs, 0xE6)
    if e6 is not None:
        p("| E6 warning / shut down level | %d %% / %d %% | - | |" % (5 + (e6 >> 4), e6 & 0xF))
    vo = v_off_mv(regs)
    end = analyse_end(runs[cal["run"]])
    sil = end.get("silent", {}).get("last_mv")
    if vo is not None:
        p("| 31 V_OFF | %d mV | above the silence of the PMIC%s | %s |" % (
            vo, " (%.0f mV of the battery)" % sil if sil else "",
            "below the silence: V_OFF never acts" if sil and vo < sil - 150 else "-"))
    gauge = pair_val(regs, 0xE2, 0xE3)[0]
    if gauge is not None and cap:
        p("| E2:E3 coulomb meter | %.0f mAh, %.0f %% of E0:E1 | - | |" % (
            gauge * CAP_STEP_MAH, 100 * gauge / cap))
    p("\n`axp-calib.py write %s` writes the values of the log into the PMIC and\n"
      "says what to set in the system." % args.dir)



# ---------------------------------------------------------------- write

def charge_done(bus):
    """The charger ended the charge (AXP228 datasheet, REG 00H, 01H): input
    there (00H bit 7 ACIN or bit 5 VBUS), battery there (01H bit 5), not
    charging (01H bit 6), not over-temperature (01H bit 7: that stops the
    charge too). Not the status Full of the driver: that needs B9 at
    100 %, the value of the gauge being set. The caller also wants a high
    OCV."""
    r00, r01 = bus.read(0x00), bus.read(0x01)
    return (bool(r00 & 0xA0) and bool(r01 & 0x20) and not r01 & 0x40
            and not r01 & 0x80)


def coulomb_plan(bus, bat, want):
    """E2:E3 by the state of the battery: the capacity when the charge is
    done, 0 when the OCV is low; else nothing, and why."""
    h, l = bus.pair(0xBC, 0xBD)[0]
    ocv = (h << 4 | l & 0x0F) * 1.1
    if charge_done(bus) and ocv >= 4100:
        v, why = want["e0"] << 8 | want["e1"], "full: the charge is done"
    elif ocv < EMPTY_OCV_MV:
        v, why = 0x8000, "empty: OCV %.0f mV, under %d mV" % (ocv, EMPTY_OCV_MV)
    else:
        return [], ("not set: OCV %.0f mV, the charge %s. It is set at the end of a "
                    "charge (full) or after a run to the end (empty)" % (
                        ocv, "done" if charge_done(bus) else "not done"))
    return [(0xE2, v >> 8, "coulomb meter, high + valid, %s" % why),
            (0xE3, v & 0xFF, "coulomb meter, low")], why


def write(args):
    if os.geteuid() != 0:
        sys.exit("run as root: sudo %s" % " ".join(sys.argv))
    runs, dis, chg, cal, why = analyse(args)
    if not cal:
        sys.exit("nothing to write: %s" % why)
    want = settings(cal)
    bat = find_supply("Battery")
    if not bat:
        sys.exit("no battery: run it on the device")
    pmic = find_pmic(bat)
    bus, err = open_bus(pmic[1], pmic[2])
    if not bus:
        sys.exit("no bus of the PMIC: %s" % err)
    plan = [(0xC0 + i, v, "OCV table %.0f mV" % OCV_POINTS_MV[i])
            for i, v in enumerate(want["table"] or [])]
    plan += [(0xE0, want["e0"], "capacity %.0f mAh, high + valid" % want["cap_mah"]),
             (0xE1, want["e1"], "capacity, low")]
    b8 = bus.read(0xB8)
    plan.append((0xB8, b8 & ~0x20 & 0xFF, "learning of capacity off (bit 5)"))
    cm, cm_why = coulomb_plan(bus, bat, want)
    plan += cm
    p("run %s, 0 %% at %d mV; PMIC %s" % (cal["run"], cal["cut"]["mv"], pmic[0]))
    p("| reg | now | new | what |")
    p("|---|---|---|---|")
    for r, v, what in plan:
        p("| %02x | %02x | %02x | %s |" % (r, bus.read(r), v, what))
    p("E2:E3 coulomb meter: %s" % cm_why)
    if not charge_done(bus):
        p("\nwrite is best run at the end of a charge, on the charger: then E2:E3 is\n"
          "set to the capacity, at a point the charger marks itself. Now the charge\n"
          "is not done.")
    try:
        yes = input("\nwrite? [y/N] ").strip().lower() == "y"
    except EOFError:
        yes = False
    if not yes:
        p("not written")
        return
    for r, v, what in plan:
        bus.write(r, v)
    time.sleep(0.2)
    done, bad = [], []
    for r, v, what in plan:
        got = bus.read(r)
        (done if got == v or r == 0xB8 and (got ^ v) & ~0x10 == 0 else bad).append(
            {"reg": "%02x" % r, "value": "%02x" % v, "read": "%02x" % got, "what": what})
    rec = {"time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "run": cal["run"], "cut_mv": cal["cut"]["mv"], "written": done, "differs": bad}
    p("\nwritten %d registers, %d read back different" % (len(done), len(bad)))
    for b in bad:
        p("  %s: wrote %s, reads %s (%s)" % (b["reg"], b["value"], b["read"], b["what"]))
    path = os.path.join(args.dir, "write-%s.json" % datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ"))

    def save():
        with open(path, "w") as f:
            json.dump(rec, f, indent=1)

    # What was written is saved and what to set is said first: Ctrl-C in
    # the wait below loses only the second read of E2:E3.
    save()
    p("saved %s" % path)
    to_set(runs, cal, want, v_off_mv({"31": "%02x" % bus.read(0x31)}))
    if not cm:
        return
    # Whether the PMIC keeps E2:E3 or sets it again by the OCV is not
    # known: read it again after two minutes.
    p("\nE2:E3: read again in 120 s; Ctrl-C skips it, the rest is done ...")
    try:
        time.sleep(120)
    except KeyboardInterrupt:
        p("skipped")
        return
    (h, l), _ = bus.pair(0xE2, 0xE3)
    e5 = bus.read(0xE5)
    rec["coulomb_after_120s"] = {"e2": "%02x" % h, "e3": "%02x" % l, "e5": "%02x" % e5}
    save()
    p("E2:E3 after 120 s: %02x %02x, %.0f mAh; E5 %d %%; added to %s" % (
        h, l, ((h & 0x7F) << 8 | l) * CAP_STEP_MAH, e5 & 0x7F, path))


def to_set(runs, cal, want, vo):
    """What to set in the system: the PMIC keeps C0..DF, but the driver
    writes E0:E1 from config.txt on each boot."""
    sil = analyse_end(runs[cal["run"]]).get("silent", {}).get("last_mv")
    p("\n# What to set")
    p("## config.txt")
    p("After `dtoverlay=clockworkpi-uconsole-cm5`, in place of an older battery line;\n"
      "one parameter a line (the firmware cuts a line past 98 characters):\n")
    p("```ini\ndtoverlay=clockworkpi-custom-battery\ndtparam=charge_full_design_uah=%d\n"
      "dtparam=energy_full_design_uwh=%d\n```" % (want["charge_uah"], want["energy_uwh"]))
    p("The driver writes the charge into E0:E1 on each boot. The energy gives\n"
      "energy_now and the time left of upower. 0 %% is at %d mV of the battery\n"
      "at the load of the run (%.0f mA mean); a heavier load ends earlier." % (
          cal["cut"]["mv"], cal["mean_ma"]))
    p("\n## Device tree: V_OFF")
    if sil:
        p("The PMIC went silent at %.0f mV of the battery; V_OFF is %s mV. V_OFF\n"
          "compares ALDOIN, not the battery: under load ALDOIN is lower. With V_OFF\n"
          "above ALDOIN at the silence, the PMIC turns all its outputs off before it\n"
          "goes silent, and the board does not drain the cells. ALDOIN is not\n"
          "measured: try a step at a time, then record again and see which comes first." % (
              sil, fmt(vo)))
    p("V_OFF is `voltage-min-design-microvolt` of `/battery@0` in the overlay\n"
      "`clockworkpi-uconsole-cm5` (2900000 now). clockworkpi-custom-battery has\n"
      "no parameter for it: it needs an override in\n"
      "`clockworkpi-custom-battery-overlay.dts`, a change of the kernel series:\n")
    p("```dts\nvoltage_min_design_uv = <&frag0>, \"voltage-min-design-microvolt:0\";\n```")
    p("To try it until the next boot:\n")
    p("```sh\necho 3000000 > /sys/class/power_supply/axp20x-battery/voltage_min\n```")
    p("\n## upower: power off before the silence")
    p("0 %% is %d mV of the battery under load. Power off a little above it, while\n"
      "the PMIC answers: then its power off bit (32H bit 7) turns the whole board\n"
      "off. After the silence poweroff stops the CM5 only, and the board drains\n"
      "the cells. In /etc/UPower/UPower.conf, then systemctl restart upower:\n" % cal["cut"]["mv"])
    p("```ini\nUsePercentageForPolicy=true\nPercentageLow=10\nPercentageCritical=5\n"
      "PercentageAction=3\nCriticalPowerAction=PowerOff\n```")
    p("upower wants Low > Critical > Action.")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, func, hlp in (
            ("record", record, "log one run into DIR, with the load on the battery"),
            ("report", report, "the values of the logs of DIR, against the PMIC"),
            ("write", write, "write the values into the PMIC; what to set in the system")):
        c = sub.add_parser(name, help=hlp)
        c.add_argument("dir")
        c.set_defaults(func=func)
    args = ap.parse_args()
    try:
        args.func(args)
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


if __name__ == "__main__":
    main()
