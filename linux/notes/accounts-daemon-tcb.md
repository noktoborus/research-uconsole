# accounts-daemon: "Unable to open /etc/tcb"

The journal of the uConsole shows this line from AccountsService:

```
accounts-daemon[850]: Unable to open /etc/tcb: No such file or directory
```

Read from the sources of AccountsService, commit `88e3de5` of master
(`sources/accountsservice/`), and the ebuild of Gentoo
(`sources/github/gentoo-accountsservice-26.27.3.ebuild`). Not tried on
the device.

## Cause

- The daemon looks for the local users. It reads `/etc/shadow`, then
  always tries the directory `/etc/tcb` (`daemon.c`, function
  `entry_generator_fgetpwent`).
- When `opendir` of `/etc/tcb` fails, the daemon writes the line with
  `g_warning` and goes on. The users of `/etc/shadow` stay; nothing
  breaks (`daemon.c`).
- The daemon reads the users again when `/etc/passwd`, `/etc/shadow`,
  `/etc/group`, wtmp or the file of the display manager changes. Each
  read writes the line again (`daemon.c`, `setup_monitor`,
  `reload_users`).

## No switch

- The check has no `#ifdef` and no option of meson
  (`daemon.c`, `meson_options.txt`).
- The ebuild has no flag for it: `IUSE="doc elogind gtk-doc
  +introspection selinux systemd test vala xcrypt"`. Its patches do not
  touch tcb (`gentoo-accountsservice-26.27.3.ebuild`).
- systemd has no part in it: it only starts `accounts-daemon.service`.

## What can be done

1. An empty directory: `install -d -m 0750 -o root -g root /etc/tcb`.
   `opendir` then works, the loop finds nothing, there is no line.
   tcb is not turned on by it: that is `USE_TCB` of `login.defs` and
   `pam_tcb`.
2. A user patch in `/etc/portage/patches/sys-apps/accountsservice/`:
   `g_debug` in place of `g_warning`, or no line when `errno == ENOENT`.
   It is checked again on each new version.
3. No daemon: `systemctl disable --now accounts-daemon`, or
   `systemctl mask accounts-daemon` when D-Bus starts it. Only when no
   GDM, LightDM or user settings of GNOME or KDE need it.

The choice for the image is 1.

## tcb

- tcb of Openwall keeps the hash of each user in
  `/etc/tcb/<user>/shadow`, owned by the user. `passwd` needs no setuid
  root; `tcb_chkpwd` checks a password with setgid `auth`.
- On by default in Owl and ALT Linux. Mandriva had it as a choice.
  shadow-utils builds it with `--with-tcb`.
- It is of use on a machine with many users that are not trusted. Not
  on the uConsole: its user is root by `sudo`.

## Open questions

- Is the code of the release 26.27.3 the same as that of master at
  `88e3de5`? The tarball was not read.
- `/etc/tcb` in the image of the builder: not done.
