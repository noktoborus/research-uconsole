# The Wi-Fi of the CM5: power save and region

## Question

Is the power save of the Wi-Fi of the CM5 on, who sets it, and what
turns it off? Why does `iw reg set` not change the region? Read on
2026-11-16 in the kernel 7.3.1 (rpi-7.3.y, the Linux source clone), with what
the user read on the uConsole the same day.

## The chip and the tools

- The driver is `brcmfmac`: its lines `brcmf_cfg80211_set_power_mgmt`
  are in dmesg of the uConsole.
- `iw` (net-wireless/iw) speaks nl80211; the image has no `iw` in its
  sets (`etc/portage/sets` of the builder). NetworkManager needs no
  `iw`: it speaks nl80211 itself.
- There is no file of sysfs or procfs for the power save: only nl80211
  (`NL80211_CMD_SET_POWER_SAVE`) or the old Wireless Extensions.

## The power save

- On by default: `CONFIG_CFG80211_DEFAULT_PS` is `default y`
  (`net/wireless/Kconfig:159`), not changed by `bcm2712_defconfig` or
  `bcm2711_defconfig`. It sets `WIPHY_FLAG_PS_ON_BY_DEFAULT`
  (`net/wireless/core.c:685`), and a new interface `wdev->ps = true`
  (`net/wireless/core.c:1657`).
- On each up of an interface of a station, cfg80211 gives the driver the
  value kept in `wdev->ps` (`net/wireless/core.c:1845`), not the
  default. dmesg of the uConsole: `brcmf_cfg80211_set_power_mgmt: power
  save enabled`, three times at the start.
- Only a command changes it: nl80211 `SET_POWER_SAVE` keeps the new value
  in `wdev->ps` (`net/wireless/nl80211.c:14995`); Wireless Extensions the
  same (`net/wireless/wext-compat.c:1164`). It stays after a reconnect,
  on or off, until a reboot or a reload of the driver.
- NetworkManager sets it only with `wifi.powersave` 2 or 3; the default
  leaves the value of the kernel.
- The profile `powersave` of TuneD turns it off at its stop when `iw` is
  there (the note `tuned-ppd.md` of drowse).
- To read it: `iw dev wlan0 get power_save`, or `iwconfig wlan0`, or the
  last line `brcmf_cfg80211_set_power_mgmt` of dmesg.

## The region

Seen on the uConsole (the user, 2026-11-16):

```
iw reg get
global
country 98: DFS-UNSET
...
phy#0
country 99: DFS-UNSET
    (2402 - 2482 @ 40), (6, 20), (N/A)
    (2474 - 2494 @ 20), (6, 20), (N/A)
    (5140 - 5360 @ 160), (6, 20), (N/A)
    (5460 - 5860 @ 160), (6, 20), (N/A)
```

`iw reg set US` and `iw reg reload` change nothing; dmesg has only
`cfg80211: Loading compiled-in X.509 certificates for regulatory
database`, no error of `regulatory.db`. net-wireless/wireless-regdb
20260530 is installed.

- `98` is an intersection of regions, `99` a region the driver built
  (`is_intersected_alpha2()`, `is_unknown_alpha2()`,
  `net/wireless/reg.c:372, 383`).
- A hint of the user after a country of an access point is intersected;
  a hint of the user after an intersected hint of the user is ignored:
  "If the user knows better the user should set the regdom to their
  country before the IE is picked up" (`__reg_process_hint_user()`,
  `net/wireless/reg.c:2726`). So once intersected, `iw reg set` is
  ignored with no message.
- On a disconnect cfg80211 restores the regions and sets the last
  country of the user again (`restore_regulatory_settings()`).
- `CONFIG_CFG80211_CRDA_SUPPORT` is off (`uconsole.config` of the
  kernel package); the kernel reads `regulatory.db` itself
  (`query_regdb_file()`, `reg_reload_regdb()`, `net/wireless/reg.c:1037,
  1059`).

## Open questions

- Which chip the Wi-Fi of the CM5 is (CYW43455 on SDIO is assumed, not
  read in a source of the project).
- Does `nmcli radio wifi off; iw reg set US; iw reg get; nmcli radio wifi
  on` set the region?
- Is cfg80211 built in or a module (`ls /sys/module/cfg80211/initstate`)?
  Built in, it reads `regulatory.db` before the root is mounted, and
  `cfg80211.ieee80211_regdom=` of `cmdline.txt` may fail.
- Does `phy#0` follow the region of the user (brcmfmac and the country of
  its firmware)?
