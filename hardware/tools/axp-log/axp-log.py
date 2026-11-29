#!/usr/bin/env python3
"""Log the battery of the uConsole (AXP228) until the power goes, and build
a discharge curve from the log.

  axp-log.py record [-o FILE] [-i SECONDS] [--calibrate]
  axp-log.py curve LOG [--run ID] [--svg OUT] [--step PERCENT]
  axp-log.py overlay LOG [--run ID]

The log is JSON Lines: one JSON object a line, its kind in "type".
"start" holds what does not change during the run, read once: the
battery of the device tree, the PMIC set up, the calibrate flag before
and after --calibrate. "sample" is one sample. "end" is written when the
run is stopped by Ctrl-C, SIGHUP or SIGTERM, not cut; a run with no
"end" ended with the power, or lost its reader.

The battery cuts the power with no warning, so the log is best kept on
another machine: record writes to stdout, one flushed line per record,
to be read over ssh:

  ssh pi@uconsole 'sudo axp-log.py record' > log.jsonl

With -o FILE the lines are appended to FILE, each one synced to the
disk at once.
"""

import argparse
import csv
import ctypes
import fcntl
import json
import glob
import os
import shutil
import signal
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone

PSY = "/sys/class/power_supply"
# Registers of the gauge, read straight from the bus and kept raw: power
# status, op mode, V_OFF, B0..B7 (no use known), gauge control, gauge
# result, RDC, OCV, the OCV table, capacity, coulomb meter, percents,
# warning levels, and E8..EB, the tuning of the gauge (AXP288C datasheet,
# tables 10-91 to 10-107). The regmap of the driver in debugfs is no
# source: it caches all of them but 00, 01 and B9, and ends at E6.
REGS = [0x00, 0x01, 0x31] + list(range(0xB0, 0xBE)) + list(range(0xC0, 0xF0))

# Voltages of the 32 points of the OCV table C0..DF (AXP288C datasheet,
# table 9-45; that the AXP228 has the same table is an assumption).
OCV_POINTS_MV = [3132.8, 3273.6, 3344.0, 3414.4, 3484.8, 3555.2, 3590.4, 3608.0,
                 3625.6, 3643.2, 3660.8, 3696.0, 3731.2, 3766.4, 3801.6, 3819.2,
                 3836.8, 3854.4, 3872.0, 3907.2, 3942.4, 3977.6, 4012.8, 4048.0,
                 4083.2, 4118.4, 4136.0, 4153.6, 4188.8, 4224.0, 4259.2, 4294.4]


def read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return ""


def num(text):
    """A number of sysfs as int or float; anything else as it is, None if
    empty."""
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
    """The i2c device of the PMIC: the parent of the battery, named
    <bus>-<address>: 0-0034 on a CM4, 3-0034 on a CM5. Returns the name,
    the bus and the address, or the name and None if it is no i2c device."""
    name = os.path.basename(os.path.dirname(os.path.realpath(bat + "/device")))
    bus, _, addr = name.partition("-")
    try:
        return name, int(bus), int(addr, 16)
    except ValueError:
        return name, None, None


class I2cMsg(ctypes.Structure):
    _fields_ = [("addr", ctypes.c_uint16), ("flags", ctypes.c_uint16),
                ("len", ctypes.c_uint16), ("buf", ctypes.POINTER(ctypes.c_uint8))]


class I2cRdwr(ctypes.Structure):
    _fields_ = [("msgs", ctypes.POINTER(I2cMsg)), ("nmsgs", ctypes.c_uint32)]


I2C_RDWR = 0x0707
I2C_M_RD = 0x0001


class Bus:
    """Reads registers straight from /dev/i2c-<bus>. One I2C_RDWR is one
    transfer, the register then the byte, with a repeated start; the kernel
    holds the bus for it, so it does not mix with the driver. I2C_RDWR does
    not care that the driver holds the address. Only reads."""

    def __init__(self, bus, addr):
        self.addr = addr
        self.fd = os.open("/dev/i2c-%d" % bus, os.O_RDWR)

    def read(self, reg):
        out = (ctypes.c_uint8 * 1)(reg)
        inp = (ctypes.c_uint8 * 1)()
        msgs = (I2cMsg * 2)(I2cMsg(self.addr, 0, 1, out),
                            I2cMsg(self.addr, I2C_M_RD, 1, inp))
        data = I2cRdwr(msgs, 2)
        # As a buffer: an int argument is a C int, too small for a pointer.
        fcntl.ioctl(self.fd, I2C_RDWR, data)
        return inp[0]

    def regs(self, regs):
        return {"%02x" % r: "%02x" % self.read(r) for r in regs}


def open_bus(bus, addr):
    """The bus, or None and why not."""
    if bus is None:
        return None, "the PMIC is no i2c device"
    try:
        return Bus(bus, addr), None
    except OSError as e:
        return None, "%s (load i2c-dev: sudo modprobe i2c-dev)" % e


def find_iio(name):
    for d in sorted(glob.glob("/sys/bus/iio/devices/iio:device*")):
        if read(d + "/name") == name:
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


def ocv_mv(regs):
    """BC:BD, the OCV of the gauge: 12 bits, BC the high 8 (AXP288C
    datasheet, tables 10-95, 10-96). The step of 1.1 mV is the one of the
    battery ADC; for the OCV it is an assumption."""
    if "bc" not in regs or "bd" not in regs:
        return None
    return round(((int(regs["bc"], 16) << 4) | (int(regs["bd"], 16) & 0xF)) * 1.1)


def read_regs(bus):
    """Raw registers as {"aa": "vv"}, so that nothing is decoded wrong;
    empty with no bus or when the bus fails."""
    if not bus:
        return {}
    try:
        return bus.regs(REGS)
    except OSError:
        return {}


def gauge_setup(regs):
    """The set up of the gauge, decoded by the AXP288C datasheet."""
    def r(a):
        return int(regs[a], 16) if a in regs else None
    out = {}
    if r("31") is not None:
        out["v_off_mv"] = 2600 + 100 * (r("31") & 7)
    if r("b8") is not None:
        b8 = r("b8")
        out["b8"] = {"gauge": b8 >> 7 & 1, "coulomb_meter": b8 >> 6 & 1,
                     "capacity_calibration": b8 >> 5 & 1,
                     "capacity_calibrating": b8 >> 4 & 1,
                     "ocv_calibration": b8 >> 3 & 1, "ocv_calibrating": b8 >> 2 & 1}
    if r("ba") is not None and r("bb") is not None:
        out["rdc"] = {"calculation": r("ba") >> 7 & 1, "detected": r("ba") >> 6 & 1,
                      "value": (r("ba") & 0x1F) << 8 | r("bb")}
    if r("e0") is not None and r("e1") is not None:
        out["capacity_mah"] = round(((r("e0") & 0x7F) << 8 | r("e1")) * 1.456)
        out["capacity_valid"] = r("e0") >> 7
    if r("e6") is not None:
        out["warning_pct"] = 5 + (r("e6") >> 4)
        out["shutdown_pct"] = r("e6") & 0xF
    if r("e8") is not None:
        out["e8"] = {"percent_update_s": [30, 60, 120, 164, 0, 5, 10, 20][r("e8") & 7]}
    if r("e9") is not None:
        wait = [180, 240, 300, 600, 30, 60, 90, 120]
        out["e9"] = {"ocv_to_coulomb_s": [60, 120, 15, 30][r("e9") >> 6],
                     "rdc_wait_charge_s": wait[r("e9") >> 3 & 7],
                     "rdc_wait_discharge_s": wait[r("e9") & 7]}
    if r("ea") is not None:
        n = [4, 8, 1, 2]
        out["ea"] = {"ocv_debounce": n[r("ea") >> 6], "coulomb_debounce": n[r("ea") >> 4 & 3],
                     "calibration_start_below_pct": out.get("shutdown_pct", 0)
                     + (6 if r("ea") >> 3 & 1 else 3),
                     "calibration_end_ocv_pct": 100 if r("ea") >> 2 & 1 else 95,
                     "calibration_end_waits_charge_done": 1 - (r("ea") >> 1 & 1),
                     "calibration_end_wait_ms": 120 if r("ea") & 1 else 68}
    if r("eb") is not None:
        pct = [4, 5, 6, 7, 0, 1, 2, 3]
        out["eb"] = {"charging_percent_may_fall": 1 - (r("eb") >> 7),
                     "charging_fall_hysteresis_pct": pct[r("eb") >> 4 & 7],
                     "rdc_current_ma": 150 if r("eb") >> 3 & 1 else 300,
                     "rdc_threshold_pct": pct[r("eb") & 7]}
    table = [r("%02x" % a) for a in range(0xC0, 0xE0)]
    if None not in table:
        out["ocv_table"] = [{"mv": v, "pct": p} for v, p in zip(OCV_POINTS_MV, table)]
    return out


def cpu_times():
    f = read("/proc/stat").splitlines()[0].split()[1:]
    t = [int(x) for x in f]
    idle = t[3] + (t[4] if len(t) > 4 else 0)
    return sum(t), idle


def cpu_freq():
    fs = [read(p) for p in glob.glob(
        "/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq")]
    fs = [int(x) for x in fs if x]
    return max(fs) if fs else None


def cpu_temp():
    for z in sorted(glob.glob("/sys/class/thermal/thermal_zone*")):
        if read(z + "/type") in ("cpu-thermal", "cpu_thermal"):
            return read(z + "/temp")
    return read("/sys/class/thermal/thermal_zone0/temp")


def backlight():
    for b in sorted(glob.glob("/sys/class/backlight/*")):
        return read(b + "/brightness")
    return ""


VCGENCMD = None


def pmic_adc():
    """EXT5V, the sum of V*I and every rail of the CM5 PMIC as `NAME=value`,
    if vcgencmd is there. It is the load of the module, not of the whole
    device."""
    global VCGENCMD
    if VCGENCMD is None:
        # The CM4 firmware has no pmic_read_adc: ask once, not every sample.
        VCGENCMD = bool(shutil.which("vcgencmd")) and "EXT5V" in subprocess.run(
            ["vcgencmd", "pmic_read_adc"], capture_output=True, text=True).stdout
    if not VCGENCMD:
        return None, None, None
    try:
        out = subprocess.run(["vcgencmd", "pmic_read_adc"], capture_output=True,
                             text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return None, None, None
    amps, volts, ext5v, rails = {}, {}, None, []
    for line in out.splitlines():
        name, _, val = line.strip().partition(" ")
        val = val.partition("=")[2].rstrip("AV")
        try:
            v = float(val)
        except ValueError:
            continue
        rails.append("%s=%s" % (name, val))
        if name == "EXT5V_V":
            ext5v = round(v * 1000)
        elif name.endswith("_A"):
            amps[name[:-2]] = v
        elif name.endswith("_V"):
            volts[name[:-2]] = v
    mw = sum(amps[k] * volts[k] for k in amps if k in volts) * 1000
    return ext5v, round(mw) if amps else None, " ".join(rails) or None


def check_upower(force):
    """upowerd runs the critical action (power off, hibernate) at its own
    low level, before the battery is empty. The log must reach the end."""
    pids = subprocess.run(["pgrep", "-x", "upowerd"], capture_output=True,
                          text=True).stdout.split()
    if not pids:
        return
    conf = read("/etc/UPower/UPower.conf")
    keys = [l for l in conf.splitlines()
            if l.split("=")[0].strip() in ("UsePercentageForPolicy",
                                           "PercentageAction", "TimeAction",
                                           "CriticalPowerAction", "AllowRiskyCriticalPowerAction")]
    print("upowerd runs (pid %s). It can turn the device off before the "
          "battery is empty." % ",".join(pids), file=sys.stderr)
    for k in keys:
        print("  UPower.conf: " + k, file=sys.stderr)
    print("Stop it: sudo systemctl stop upower; sudo systemctl mask upower\n"
          "Unmask it after the run.", file=sys.stderr)
    if not force:
        sys.exit("refused; --allow-upower runs anyway")


def read_log(path):
    """The records of a log. A line cut short, by the end of ssh or by the
    cut of the power, is skipped and counted."""
    recs, bad = [], 0
    # PowerShell saves a redirect of ssh as UTF-16.
    with open(path, "rb") as f:
        enc = "utf-16" if f.read(2) in (b"\xff\xfe", b"\xfe\xff") else "utf-8"
    with open(path, encoding=enc) as f:
        for line in f:
            try:
                rec = json.loads(line)
                rec["type"]
                recs.append(rec)
            except (ValueError, KeyError, TypeError):
                bad += 1
    return recs, bad


def start_record(run, bat, pmic, bus, bus_error, args, calibrate_before):
    """What does not change during the run, read once."""
    regs = read_regs(bus)
    now = datetime.now(timezone.utc)
    battery = {k: num(read(bat + "/" + k)) for k in (
        "technology", "charge_full_design", "energy_full_design",
        "voltage_min_design", "voltage_max_design", "voltage_min", "voltage_max",
        "constant_charge_current", "constant_charge_current_max")}
    return {
        "type": "start", "run": run,
        "time_utc": now.isoformat(timespec="seconds"), "unix": round(now.timestamp(), 1),
        "uptime_s": num(read("/proc/uptime").split()[0]),
        "boot_id": read("/proc/sys/kernel/random/boot_id"),
        "model": read("/proc/device-tree/model").rstrip("\0"),
        "kernel": os.uname().release,
        "interval_s": args.interval,
        "battery_path": bat, "battery": battery,
        "calibrate": {"requested": args.calibrate, "before": num(calibrate_before),
                      "after": num(read(bat + "/calibrate"))},
        "pmic": {"device": pmic[0], "bus": pmic[1],
                 "address": "0x%02x" % pmic[2] if pmic[2] is not None else None,
                 "bus_error": bus_error},
        "gauge": gauge_setup(regs), "regs": regs,
        "upower_running": bool(subprocess.run(["pgrep", "-x", "upowerd"],
                                              capture_output=True).stdout),
    }


def show_start(st):
    """The start values, readable, to stderr."""
    g, b, c = st["gauge"], st["battery"], st["calibrate"]
    pm = st["pmic"]
    lines = [
        "run %s, %s, kernel %s, every %s s" % (st["run"], st["model"], st["kernel"],
                                              st["interval_s"]),
        "PMIC %s: bus %s, address %s; registers %s" % (
            pm["device"], pm["bus"], pm["address"],
            "read from /dev/i2c-%s" % pm["bus"] if not pm["bus_error"]
            else "not read: %s" % pm["bus_error"]),
        "battery %s: design %s uAh, %s uWh, %s..%s uV, charge %s uA" % (
            st["battery_path"], b["charge_full_design"], b["energy_full_design"],
            b["voltage_min_design"], b["voltage_max_design"], b["constant_charge_current"]),
        "calibrate: before %s, after %s%s" % (c["before"], c["after"],
                                              " (asked)" if c["requested"] else ""),
    ]
    if g:
        lines.append("gauge: V_OFF %s mV, capacity %s mAh (valid %s), warning %s %%, "
                     "shut down %s %%, B8 %s, RDC %s" % (
                         g.get("v_off_mv"), g.get("capacity_mah"), g.get("capacity_valid"),
                         g.get("warning_pct"), g.get("shutdown_pct"), g.get("b8"),
                         g.get("rdc")))
        if "ea" in g:
            lines.append("calibration: starts below %s %% by OCV, ends at %s %%; E8 %s, E9 %s, EB %s"
                         % (g["ea"]["calibration_start_below_pct"],
                            g["ea"]["calibration_end_ocv_pct"], g.get("e8"), g.get("e9"),
                            g.get("eb")))
        if "ocv_table" in g:
            lines.append("OCV table: " + " ".join(
                "%.2fV=%d%%" % (t["mv"] / 1000, t["pct"]) for t in g["ocv_table"]))
    for l in lines:
        print(l, file=sys.stderr)


def record(args):
    check_upower(args.allow_upower)
    bat = find_supply("Battery")
    if not bat:
        sys.exit("no battery in " + PSY)
    ac = find_supply("Mains")
    usb = find_supply("USB")
    adc = find_iio("axp22x-adc")
    pmic = find_pmic(bat)
    bus, bus_error = open_bus(pmic[1], pmic[2])
    if not bus:
        print("no registers in the log: %s" % bus_error, file=sys.stderr)

    calibrate_before = read(bat + "/calibrate")
    if args.calibrate:
        # Sets B8 bits 5 and 4: the calibration of the maximum capacity.
        try:
            with open(bat + "/calibrate", "w") as f:
                f.write("1")
        except OSError as e:
            sys.exit("cannot turn the calibrate mode on: %s" % e)

    out = open(args.output, "a") if args.output else sys.stdout

    def emit(rec):
        out.write(json.dumps(rec, separators=(",", ":")) + "\n")
        out.flush()
        if args.output:
            os.fsync(out.fileno())

    run = uuid.uuid4().hex[:8]
    st = start_record(run, bat, pmic, bus, bus_error, args, calibrate_before)
    emit(st)
    if not args.quiet:
        show_start(st)

    # SIGHUP comes when the ssh session of the run ends, SIGTERM from kill.
    for sig in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(sig, on_signal)

    start = time.monotonic()
    prev = cpu_times()
    nxt = start
    try:
        while True:
            nxt += args.interval
            time.sleep(max(0, nxt - time.monotonic()))
            t0 = time.monotonic()
            tot, idle = cpu_times()
            dt, di = tot - prev[0], idle - prev[1]
            prev = (tot, idle)
            ext5v, pmic_mw, pmic_rails = pmic_adc()
            regs = read_regs(bus)
            now = datetime.now(timezone.utc)
            rec = {
                "type": "sample", "run": run,
                "time_utc": now.isoformat(timespec="seconds"),
                "unix": round(now.timestamp(), 1),
                "uptime_s": num(read("/proc/uptime").split()[0]),
                "elapsed_s": round(t0 - start, 2),
                "bat_status": read(bat + "/status"),
                "bat_capacity": num(read(bat + "/capacity")),
                "bat_voltage_uv": num(read(bat + "/voltage_now")),
                "bat_current_ua": num(read(bat + "/current_now")),
                "bat_power_uw": num(read(bat + "/power_now")),
                "bat_energy_now_uwh": num(read(bat + "/energy_now")),
                "bat_calibrate": num(read(bat + "/calibrate")),
                "bat_health": read(bat + "/health"),
                "ac_online": num(read(ac + "/online")) if ac else None,
                "usb_online": num(read(usb + "/online")) if usb else None,
                # axp22x-adc: in_temp is the PMIC, in_voltage0 the TS pin.
                "pmic_temp_mc": iio_value(adc, "in_temp"),
                "ts_mv": iio_value(adc, "in_voltage0"),
                "ocv_mv": ocv_mv(regs),
                "cpu_busy_pct": round(100 * (dt - di) / dt, 1) if dt else None,
                "load1": num(read("/proc/loadavg").split()[0]),
                "cpu_freq_khz": cpu_freq(),
                "cpu_temp_mc": num(cpu_temp()),
                "backlight": num(backlight()),
                "ext5v_mv": ext5v,
                "pmic_mw": pmic_mw,
                "pmic_rails": pmic_rails,
                "regs": regs,
            }
            rec["sample_ms"] = round((time.monotonic() - t0) * 1000)
            emit(rec)
            if not args.quiet:
                print("%s %s%% %s mV %s mA cpu %s%% calibrate %s" % (
                    rec["time_utc"], rec["bat_capacity"],
                    (rec["bat_voltage_uv"] or 0) // 1000,
                    (rec["bat_current_ua"] or 0) // 1000,
                    rec["cpu_busy_pct"], rec["bat_calibrate"]), file=sys.stderr)
    except KeyboardInterrupt as e:
        try:
            emit({"type": "end", "run": run, "reason": e.args[0] if e.args else "interrupt",
                  "elapsed_s": round(time.monotonic() - start, 2)})
        except OSError:
            pass  # the reader is gone with the ssh session
        raise


def on_signal(signum, frame):
    raise KeyboardInterrupt({signal.SIGHUP: "hangup", signal.SIGTERM: "terminated"}[signum])


def discharge(args):
    """The run of the log and its samples of discharge, each with the
    charge taken out up to it, uAh; and the total charge and energy, uAh
    and uWh."""
    recs, bad = read_log(args.log)
    runs = list(dict.fromkeys(r["run"] for r in recs if "run" in r))
    run = args.run or (runs[-1] if runs else None)
    recs = [r for r in recs if r.get("run") == run]
    rows = [r for r in recs if r["type"] == "sample"]
    if bad:
        print("%d lines skipped, they do not parse" % bad, file=sys.stderr)
    if not any(r["type"] == "end" for r in recs):
        print("run %s has no end record: it ended with the power, or lost its reader" % run, file=sys.stderr)
    else:
        print("run %s was stopped, not cut: its last sample is not 0 %%" % run,
              file=sys.stderr)
    rows = [r for r in rows if r["bat_status"] == "Discharging"
            and r["bat_voltage_uv"] and r["bat_current_ua"]]
    if len(rows) < 2:
        sys.exit("run %s: fewer than two samples of discharge" % run)

    # Charge and energy taken out, by the current of the AXP, trapezoid by
    # time. The time is elapsed_s, of the monotonic clock: the wall clock
    # may jump.
    q, e, pts = 0.0, 0.0, []
    for i, r in enumerate(rows):
        if i:
            p = rows[i - 1]
            dt = float(r["elapsed_s"]) - float(p["elapsed_s"])
            q += (abs(r["bat_current_ua"]) + abs(p["bat_current_ua"])) / 2 * dt / 3600
            e += (abs(r["bat_current_ua"]) * r["bat_voltage_uv"]
                  + abs(p["bat_current_ua"]) * p["bat_voltage_uv"]) / 2e6 * dt / 3600
        pts.append((q, r))
    # Up to the last sample: the cut off is 0 %.
    return run, rows, pts, q, e


def curve(args):
    run, rows, pts, total, _ = discharge(args)

    out = []
    for q, r in pts:
        out.append({
            "left_pct": 100 * (1 - q / total),
            "mv": r["bat_voltage_uv"] / 1000,
            "ma": abs(r["bat_current_ua"]) / 1000,
            "gauge_pct": r["bat_capacity"],
            "ocv_mv": r.get("ocv_mv"),
            "elapsed_s": r["elapsed_s"],
        })
    print("run %s: %d samples, %.0f mAh out, %.1f h, %.0f..%.0f mV" % (
        run, len(rows), total / 1000,
        (float(rows[-1]["elapsed_s"]) - float(rows[0]["elapsed_s"])) / 3600,
        out[0]["mv"], out[-1]["mv"]), file=sys.stderr)

    # One point per step of the charge left: the mean of the lines near it.
    w = csv.writer(sys.stdout)
    w.writerow(["left_pct", "mv", "ma", "ocv_mv", "gauge_pct"])
    step = args.step
    level = 100.0
    while level >= 0:
        near = [o for o in out if abs(o["left_pct"] - level) <= step / 2]
        if near:
            ocv = [o["ocv_mv"] for o in near if o["ocv_mv"]]
            w.writerow(["%.0f" % level,
                        "%.0f" % (sum(o["mv"] for o in near) / len(near)),
                        "%.0f" % (sum(o["ma"] for o in near) / len(near)),
                        "%.0f" % (sum(ocv) / len(ocv)) if ocv else "",
                        near[len(near) // 2]["gauge_pct"]])
        level -= step

    if args.svg:
        write_svg(args.svg, run, out)


def overlay(args):
    """The lines of config.txt for clockworkpi-custom-battery, from the
    charge and energy of a full discharge. The firmware cuts a line of
    config.txt past 98 characters, so each parameter has a line of its own
    (notes/config-line-length.md)."""
    run, rows, _, q, e = discharge(args)
    ocv = rows[0].get("ocv_mv")
    if ocv is None or ocv < 4100:
        print("run %s starts at OCV %s mV, not from a full charge: the values are low"
              % (run, ocv), file=sys.stderr)
    print("run %s: %.0f mAh, %.1f Wh out" % (run, q / 1000, e / 1e6), file=sys.stderr)
    print("dtoverlay=clockworkpi-custom-battery")
    print("dtparam=charge_full_design_uah=%d" % (q // 1000 * 1000))
    print("dtparam=energy_full_design_uwh=%d" % (e // 1000 * 1000))


def write_svg(path, run, out):
    W, H, L, B = 720, 420, 60, 40
    vmin = min(o["mv"] for o in out) // 100 * 100
    vmax = max(o["mv"] for o in out) // 100 * 100 + 100
    x = lambda p: L + (100 - p) / 100 * (W - L - 20)
    yv = lambda v: H - B - (v - vmin) / (vmax - vmin) * (H - B - 20)
    yp = lambda p: H - B - p / 100 * (H - B - 20)
    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
         'font-family="sans-serif" font-size="12">' % (W, H),
         '<rect width="100%" height="100%" fill="white"/>']
    for v in range(int(vmin), int(vmax) + 1, 100):
        s.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#ddd"/>'
                 '<text x="%d" y="%.1f" text-anchor="end">%d</text>' % (
                     L, W - 20, yv(v), yv(v), L - 4, yv(v) + 4, v))
    for p in range(0, 101, 10):
        s.append('<line y1="20" y2="%d" x1="%.1f" x2="%.1f" stroke="#eee"/>'
                 '<text x="%.1f" y="%d" text-anchor="middle">%d</text>' % (
                     H - B, x(p), x(p), x(p), H - B + 16, p))
    s.append('<polyline fill="none" stroke="#1f6fd1" stroke-width="1.5" points="%s"/>'
             % " ".join("%.1f,%.1f" % (x(o["left_pct"]), yv(o["mv"])) for o in out))
    g = [o for o in out if o["gauge_pct"] is not None]
    s.append('<polyline fill="none" stroke="#d1561f" stroke-width="1" points="%s"/>'
             % " ".join("%.1f,%.1f" % (x(o["left_pct"]), yp(float(o["gauge_pct"]))) for o in g))
    s.append('<text x="%d" y="14">run %s: battery mV (blue) and gauge %% '
             '(orange) by charge left %%</text></svg>' % (L, run))
    with open(path, "w") as f:
        f.write("\n".join(s))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record", help="log samples until the power goes")
    r.add_argument("-o", "--output", metavar="FILE",
                   help="append to FILE, each line synced, instead of stdout")
    r.add_argument("--calibrate", action="store_true",
                   help="turn the calibrate mode of the gauge on before the run")
    r.add_argument("-i", "--interval", type=float, default=1,
                   help="seconds between samples; 1 catches the sag before the cut")
    r.add_argument("-q", "--quiet", action="store_true")
    r.add_argument("--allow-upower", action="store_true",
                   help="run even if upowerd runs")
    r.set_defaults(func=record)
    c = sub.add_parser("curve", help="discharge curve of one run, as CSV")
    c.add_argument("log", help="the log of record (JSON Lines)")
    c.add_argument("--run", help="run id; the last changed run by default")
    c.add_argument("--step", type=float, default=5)
    c.add_argument("--svg", help="also draw the curve to this file")
    c.set_defaults(func=curve)
    o = sub.add_parser("overlay", help="lines of config.txt for the battery, from a full discharge")
    o.add_argument("log", help="the log of record (JSON Lines)")
    o.add_argument("--run", help="run id; the last changed run by default")
    o.set_defaults(func=overlay)
    args = ap.parse_args()
    try:
        args.func(args)
    except (BrokenPipeError, KeyboardInterrupt):
        # ssh or the reader went away: stop quietly, with no flush error.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


if __name__ == "__main__":
    main()
