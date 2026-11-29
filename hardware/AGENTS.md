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
READ   RULE is binding. WHY is context, not negotiable. EX is literal.

## Project

RULE product = findings on the hardware of the ClockworkPi uConsole
RULE device = uConsole, mainboard v3.14 rev 5, a Raspberry Pi CM4 or CM5 on
     the HackerGadgets adapter, the HackerGadgets RJ45 Ethernet and USB 3.0
     board

## Tool environment

RULE tools.env : define the tools used here in this repository's
     `flake.nix` and pin its inputs in `flake.lock`
THEN run those tools with `nix develop --command` or from the dev shell

## Layout

RULE layout.notes = notes/<question>.md, one file per question
THEN put images made for a note in notes/img
RULE layout.dumps : device dumps are in sources/device; battery logs
     are in tools/axp-log/dump
RULE layout.sources : keep forum posts, board images and saved pages
     in sources/ with an index and origin

## Sources

RULE files.index : each group of results has an index with the origin
     of each file or how it was made
THEN add the file and its index entry together
RULE sources.raw : keep saved sources and device dumps as received

## Notes

RULE notes.evidence : a fact in a note names the file it comes from
EX+  GPIO8 is the panel reset (`clockworkpi-uconsole-cm5-overlay.dts`).
EX-  GPIO8 is probably the panel reset.
RULE notes.open : what is not known yet stays under `## Open questions`

## README

RULE readme.index : README.md lists every note with its state
THEN add a new note and its index entry together
