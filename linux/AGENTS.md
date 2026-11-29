# AGENTS

LANG   this file uses the notation below. keep writing it in this notation.
FORM   RULE <topic> = <value>        hard rule
       RULE <topic> : <predicate>    hard rule, predicate form
       WHY  <reason>                 why the rule exists
       THEN <action>                 what to do when the rule triggers
       EX+  <good example>
       EX-  <bad example>
       REF  <path>                   where to look
       EXC  <exception>              where a rule is broken, and on whose word

## Project

RULE product = findings on Linux for the ClockworkPi uConsole
RULE device = uConsole, mainboard v3.14 rev 5, a Raspberry Pi CM4 or CM5 on
     the HackerGadgets adapter

## Tool environment

RULE tools.env : define the tools used here in this repository's
     `flake.nix` and pin its inputs in `flake.lock`
THEN run those tools with `nix develop --command` or from the dev shell

## Layout

RULE layout.notes = notes/<question>.md, one file per question
RULE layout.results : device dumps are in sources/device; kernel
     comparisons are in sources/kernel/compare

## Kernel

RULE kernel.target : only kernels from 7.3 up are of interest; Rex 6.12
     and 7.1 are sources of patches and of comparison, not questions
EX-  an open question on how the image of Rex with 7.1 powers off
RULE kernel.rex : the patches of Rex in the series stay as close to his
     commits as they can
RULE kernel.series : a new change of the kernel is a new patch at the end
     of the series; a patch already in it is not changed
EX-  the property of the PMIC added into 0004 or into the overlay of 0001
RULE kernel.version : a change of files/ or of the ebuild of
     uconsole-pi-kernel is a new version of it and of virtual/dist-kernel,
     one version: `<release>_p<YYYYMMDD>`, `-rN` for a second change in one
     day
WHY  the builder and the uConsole take a new kernel only by a new version;
     a new virtual/dist-kernel builds the modules of the packages again
RULE kernel.base : the base commit is `UCONSOLE_BASE` of the ebuild, no
     other place


## Sources

RULE files.index : each group of results has an index with the origin
     of each file or how it was made
THEN add the file and its index entry together
RULE sources.raw : keep device dumps as they were recorded

## Notes

RULE notes.evidence : a fact in a note names the file it comes from
EX+  GPIO8 is the panel reset (`clockworkpi-uconsole-cm5-overlay.dts`).
EX-  GPIO8 is probably the panel reset.
RULE notes.open : what is not known yet stays under `## Open questions`

## README

RULE readme.index : README.md lists every note with its state
THEN add a new note and its index entry together
