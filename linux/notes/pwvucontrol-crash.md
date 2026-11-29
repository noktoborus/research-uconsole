# pwvucontrol crashes at the start

## The question

`pwvucontrol` 0.5.3-r1 on the CM5 ends with `Segmentation fault` at each
start. Why, and how is it fixed?

## What is known

- The crash does not depend on the renderer of GTK: it is the same with
  `GSK_RENDERER=cairo` and `GSK_RENDERER=gl`
  (`sources/device/pwvucontrol-crash-2026-11-13.txt`).
- The versions agree: WirePlumber 0.5.18 and PipeWire 1.6.9 are built
  with and run on the same libraries; pwvucontrol is linked with
  `libwireplumber-0.5.so.0`; pipewire, wireplumber and pipewire-pulse
  are active (`pwvucontrol-crash-2026-11-13.txt`).
- The cross build is not the cause: the ebuild of gentoo with no copy of
  `uconsole-crossbuild`, built on the uConsole, crashes too (seen by the
  user, 2026-11-13).
- With `PIPEWIRE_REMOTE=nonexistent` it does not crash: it waits for
  PipeWire. GTK and libadwaita start. `wpctl status` works: the client
  of libwireplumber is sound (`pwvucontrol-crash-2026-11-13.txt`).
- The debug log ends in `pw_stream_set_control`. The first control is
  the true one: `65544` is `SPA_PROP_channelVolumes`, 1 value, `1.0`.
  Then come controls with ids and counts of garbage, then the crash
  (`pwvucontrol-crash-2026-11-13.txt`).
- `pw_stream_set_control(stream, id, n_values, values, ...)` is variadic.
  It reads `values[0]` for each control, then the next
  `id, n_values, values` from the list, until `id == 0`
  (`sources/pipewire/stream.c`, lines 2347, 2366, 2393-2396).
- `Stream::set_control` of the crate `pipewire` 0.9.2 passes the first
  control and no 0 after it (`sources/pipewire-rs/stream-mod.rs`, line
  215). The C side reads the next registers as more controls. On
  aarch64 they hold garbage; `values[0]` of a pointer of garbage
  crashes. On x86_64 a 0 may be there by chance.
- The same code is on `main` of pipewire-rs (commit
  `71022422eebd1bb2cb5a3259362819639fd29b58`, 2026-08-26) and in the
  crate 0.10.1, the last one (read on 2026-11-13).
- pwvucontrol calls it once: the stream of the level meter, in
  `param_changed` (`sources/pwvucontrol/levelprovider.rs`, line 91).
  `main` of pwvucontrol has the same call, with `pipewire = "0.10"`.
- No report of it, searched on 2026-11-13: the issues of pipewire-rs and
  of pwvucontrol (by `set_control`, `variadic`, `aarch64`, `arm64`,
  `segfault`, `SIGSEGV`, `peak`, `level meter`, `Raspberry`), the bugs of
  Gentoo on pwvucontrol. pwvucontrol #45 is another crash, in
  `gtk_widget_grab_focus` on x86_64.

## The fix

`etc/portage/patches/media-sound/pwvucontrol/set-control-terminator.patch` of the builder:
in `levelprovider.rs` the call of `Stream::set_control` is replaced by
`pipewire::sys::pw_stream_set_control` with `0u32` at the end. `eapply_user`
applies it; the ebuild is not changed. The crate itself cannot be fixed
there: it lies outside the sources of the package
(`README.md` of the builder, "Files of Portage").

With the patch pwvucontrol does not crash (seen by the user on the
uConsole, 2026-11-13).

## Open questions

- The report to pipewire-rs (the fix: `0u32` after the values in
  `Stream::set_control`) and to pwvucontrol is not written.
- `coredumpctl` shows no dump of the crash; where the core goes
  (`core_pattern`, `Storage=` of systemd-coredump) is not checked.
