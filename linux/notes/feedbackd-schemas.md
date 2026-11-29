# feedbackd of GURU does not update the GSettings schemas

## The question

`fbcli` fails on the uConsole (2026-11-03):
`Failed to init libfeedback: Error calling StartServiceByName for
org.sigxcpu.Feedback: Process org.sigxcpu.Feedback received signal 6`.

## What is known

- The log of the user session says why (seen by the user, 2026-11-03):
  `feedbackd[5606]: Settings schema 'org.sigxcpu.feedbackd' is not installed`,
  then a core dump. GLib aborts when a schema is not compiled.
- The package installs the schema:
  `/usr/share/glib-2.0/schemas/org.sigxcpu.feedbackd.gschema.xml`
  (seen by the user on the device).
- The ebuild of GURU does not compile it. It does not inherit
  `gnome2-utils` and has no `gnome2_schemas_update`; `pkg_postinst` and
  `pkg_postrm` only call `udev_reload`
  (`sources/github/guru-feedbackd-0.8.9.ebuild`, lines 7, 81-91).
- So the schema is missing after any install of feedbackd, until some
  other package compiles the schemas.
- The image of the builder compiles all the schemas at step 5
  (`README.md` of the builder). A feedbackd in the image works; a
  feedbackd installed later on the device does not.
- The fix on the device, as root:
  `glib-compile-schemas /usr/share/glib-2.0/schemas/`.

## Open questions

- Fix the ebuild: a copy with `gnome2_schemas_update` in `pkg_postinst`
  and `pkg_postrm`, or a report to GURU.
