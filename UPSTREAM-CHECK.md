# Upstream check: emulators and tools

Last check: 2026-12-20

Once a month the emulators and tools we use or keep an eye on - but do not
fork - are checked for changes worth having. The list, with what to look
for in each project, is `PROJECTS` at the top of `upstream-check.py`
(groups: emulators, analysis tools, archive and disk tools, ideas); to
watch another project, add it there. A SessionStart hook in Claude Code
(`upstream-check.py hook`) reminds when the date above is more than a
month old. The macemu forks (Basilisk II, SheepShaver) have their own
check, `FORK-CHECK.md`.

## How to check

1. `python3 -I upstream-check.py changed` lists, per project, what is new
   since `upstream-state.json`: releases, commits (big repositories only on
   the watched paths, with the files they touch; at most 15 shown, the
   rest linked), a repository that went archived, new revisions of the
   MAME wiki's Mac pages (with a diff link), and whether Homebrew has a
   newer MAME than the one installed.
2. Read what sounds relevant (`gh api repos/OWNER/REPO/commits/SHA`, or the
   pull request). Worth having, by group:
   - **Emulators**: fixes to the machines and CPUs we use (MAME: Quadra
     700 / 630 / 900, IIci, SE/30, Plus, Classic, `pmac6100`,
     `pwrmacg3`; the 68040's timing, FPU, MMU; ASC sound, SCSI, floppy,
     ADB, video); anything for scripting, headless runs, screenshots,
     save states, debugging, deterministic runs; new working machines.
     DingusPPC and Snow: what would make them usable here (see their
     notes in the README and the skill's related-projects.md).
   - **Analysis tools** (Unicorn, Capstone, Ghidra, Retro68): fixes to
     m68k / PowerPC emulation, disassembly or decompilation - a Unicorn
     fix can change what a harness records, so rerun the differential
     tests after updating it; breaking API changes.
   - **Archive and disk tools**: new formats (Tomes, Apple Backup,
     DiskDoubler / StuffIt methods), fixes to forks or Finder info.
   - **Ideas**: whatever changes the verdict written next to the project.
   - Not: other systems, networking, BeBox / Model 3, iOS / Android.
3. Write the findings into "Open" / "Decided", set "Last check", run
   `python3 -I upstream-check.py snapshot` and commit both files.

Taking a change: MAME comes from Homebrew (`brew upgrade mame` when a new
release is there; `build-emulators.sh mame`); a fix we need before a
release would mean building MAME from source (large: ask first). After an
update, run the S.C.Out check in the README ("MAME") again. Python tools
(unicorn, capstone) are updated in the venv - then run the ports'
differential tests. DingusPPC and Snow are not built here yet: build them
when we need them.

## Emulators to watch

Emulators that could replace or back up one of ours, not used yet (moved
here from `FORK-CHECK.md` on 2026-12-20). `upstream-check.py` lists their
releases and commits with the others; note what changed in "Seen".

| Project | Seen | What | Why not yet | Look for |
|---|---|---|---|---|
| [md0-code/Livadix](https://github.com/md0-code/Livadix) | 2026-12-20: v0.37.28, docs only since the first public version v0.37.27 of 2026-11-25 (one squashed commit, GPL-3.0, C) | Chip-level emulator of 125 68k and Old World PowerPC Macs and the Pippin, with Apple's ROMs; 68k with Motorola's cycle timing, PowerPC a flat cost per instruction. Headless runs: `--hidden`, `--frames N --screenshot`, `--key CODE@N` (ADB), `--wav`, `--unthrottled` | Windows and Linux builds only (no macOS); no debugger, memory access or monitor port, so it replaces neither emumonitor nor MAME's Lua nor Unicorn; unknown author and history. Would only be a second hardware-level reference where Basilisk II / SheepShaver differ from real hardware (timing, sound chip, VIA) - MAME covers that today | a macOS build, a debugger or scripting of the running machine; release binaries are not run, only builds from source after asking |
| [pappadf/granny-smith](https://github.com/pappadf/granny-smith) | 2026-12-20: since v0.10.1 (2026-11-26) an MC68020 core with MC68851 PMMU (Mac II, II FDHD, LC), every device an object with exact checkpoints by object path, screen and sound recording on the guest's clock; active since 2026-02 (MIT, C) | Browser-first hardware-level emulator of 24 models, Lisa 2 to Beige G3 and the Apple Network Server, with unpatched ROMs; NuBus / PCI video cards (Rage 128 and Voodoo2 3D over WebGPU). An object model of every subsystem, reachable from a console and from **Lua scripts: breakpoints, watchpoints, logpoints**; a native headless build (`make headless`) | not built or tried yet; browser first (the native build is a CLI) | the strongest candidate here: when a hardware-level comparison is needed, try it next to MAME (headless build on macOS, Lua reading the running original) |
| [mcbridet/Blue](https://github.com/mcbridet/Blue) | 2026-12-20: v2026.12.3; licence now AGPL-3.0-only (was GPL-2.0-only, changed 2026-11-30 to ship Ghostscript); launcher, printing, serial port, seamless mode; first commits 2026-11-15 (C) | Runs Mac OS 8.5 - 9.2.2 by replacing only the NanoKernel; the machine looks like an original iMac (New World, boots the "Mac OS ROM" file). PowerPC JIT on Apple silicon, RAVE / OpenGL on Metal, InputSprocket pads; runs without a window, input scripts, and **reproducible runs** in instruction time (the same run every time, down to the instruction) | our ports are 68k games; only Mac OS 8.5+; very new | a deterministic SheepShaver replacement for a later PowerPC game (screenshots and input scripted, the same run twice) |
| [habib256/pom68k](https://github.com/habib256/pom68k) | 2026-12-20: v0.3.6 (JIT for the 68040, save state format v45, Windows builds); first commit 2026-11-22 | 68k Macs, 58 profiles from the 128K to the Quadra 950; Moira interpreter as accuracy oracle (the Plus cycle-exact) plus a JIT; firmware-level ADB / Egret / Cuda with user dumps; **debugger window** (registers, memory, disassembly, breakpoints, watchpoints, histories), save states; macOS Universal 2 builds | four days old; its debugger is a GUI, nothing drives it from outside | a scripting or remote interface to the debugger, a headless mode that reads memory |
| [amcchord/ClassicMac](https://github.com/amcchord/ClassicMac) | 2026-12-20: v6.0.0 (RetroBoot 7.5.1 images, a Macintosh Garden software tab); active since 2026-06 (MIT; many `codex/*` and `agent/*` branches, several releases a week) | A macOS / Windows / Linux app around its own QEMU builds (11.0.2, 10.0.13, 11.1.50 for the G5): 68040 Quadra 800 (`q800`, System 7.1 - Mac OS 8.1), Power Mac G4 (Mac OS 8/9 and X), G5, Pippin, experimental Power Mac 7500 (Copland); emulated ATI Radeon 3D, Platinum UI, ready-made Mac OS images. Sister project [amcchord/RetroBoot](https://github.com/amcchord/RetroBoot) (the same QEMU stack as a boot-to-Mac-OS appliance) | an app around QEMU, not a tool for driving a run; not built or tried yet. Its patches are against QEMU, not macemu, so nothing to take into `ouro` | QEMU itself brings what Basilisk II lacks: a gdb stub (breakpoints, memory) and the QMP / HMP monitor (screenshots, input, `stop` / `cont`) - a hardware-level 68040 Mac next to MAME, if `q800` runs a port's original. Watch for `q800` fixes (timing, sound, video) and a headless or scripted mode |

## Open (to decide)

| Project | Commits | What | Note |
|---|---|---|---|
| MAME 0.290 (still not released on 2026-12-15; 0.289 of 2026-07-30 is current, also in Homebrew) | `d0f88216fa`, `bbaf9fff54` | Cuda: MAME exits when the Mac shuts down; PRAM kept across a reset | would let scripts end with Special > Shut Down: clean disks without deleting `Shutdown Check` (Cuda machines only: Quadra 630, PowerMacs; not the Quadra 700). Wait for the release |
| MAME 0.290 | `b7695f673a` | save state fixes (PowerPC DRC, MPC106, PCI, Cuda) | our save state hang was on the Quadra 700 (no Cuda): try again after the update |
| MAME 0.290 | `146a66f90c`, `1bb1bd00f6`, `cd157c9c6a`, `b850d81a30` | 68k MMU state across reset; ASC interrupt on FIFO status write; four 53C96 SCSI differences; VIA PB7 | general accuracy, comes with the update |
| MAME 0.290 | `b4d7ff30e2`, `9517a437cd` | Restart no longer hangs the Plus, Mac II and SE/30 (VIA, SWIM, 5380 reset by RESET); Mac II-family RAM mapped as the GLUE decodes it (MODE32) | scripts that restart the Plus or SE/30 without killing MAME; comes with the update |
| MAME 0.290 | `3a471a0220` | ASC: the last wavetable sample held at the right scale when the chip is switched off | can change a recorded sound's tail (clicks); compare sound captures before and after the update |
| MAME 0.290 | `09b87967d5` | 68881/68882 exception reporting and state frames | FPU accuracy, comes with the update |
| MAME 0.290 | `a2b4e547ab` | PowerPC core: misaligned and little-endian access, `lmw` / `stmw` / string ops on the 601 and 4xx | for a PowerPC game in `pmac6100`; comes with the update |
| MAME 0.290 | (wiki, Driver:Mac PPC) | Beige G3 working, more PowerMacs | for PPC games, next to SheepShaver and DingusPPC |

## Decided

- 2026-12-20: third check, from 2026-12-15. Nothing to take; MAME 0.290
  is still not released (Homebrew 0.289; a PowerPC core fix added under
  "Open"); the MAME wiki pages are unchanged (the script's request timed
  out; checked by hand). DingusPPC Alpha 1.05 is out ("several more apps
  should run"): no screenshots or headless runs yet, verdict unchanged.
  Capstone's PowerPC alias fix is on `next` (6.0) only. systemless
  v0.141-v0.145: catalogue entries and dialog fixes. The five emulators
  moved here, also from their "Seen" date to 2026-12-15 (see the table):
  nothing that changes a verdict; Granny Smith's object checkpoints and
  68020 Macs make it a stronger candidate next to MAME, still not tried.
  AppleBridge: a PocketShaver tunnel and a password-typing verb, verdict
  unchanged. Unicorn, Ghidra, Retro68, QEMU, Snow: nothing.

- 2026-12-20: Granny Smith, POM68K, Livadix, Blue and ClassicMac moved
  here from `FORK-CHECK.md` (they are not macemu forks) and into
  `PROJECTS`. `changed` lists from the last snapshot (2026-12-15), so at
  the next check also look at their commits between the "Seen" date and
  2026-12-15.

- 2026-12-15: second check, from 2026-11-14. Nothing to take now; MAME
  0.290 is still not released (new commits for it under "Open").
  Capstone: M68K fixes (PC-relative displacements, FTANH/FTST, FPU
  branches) only on the 6.0 branch (`next`, alpha); 5.0.8 and 5.0.9 have
  no M68K change, the venv's 5.0.7 stays, and our tools read `op_str`,
  not the new `pc_offset`. Ghidra, Retro68, QEMU, Unicorn: nothing for
  us. DingusPPC prepares 1.05 (display, MPC106 slots): verdict unchanged.
  Snow: a month of NAT networking. systemless: v0.127-v0.140, control
  tracking, clipping, PPC Appearance, 68k Gestalt / Drag Manager: wider
  compatibility, verdict unchanged. AppleBridge now has `mac_mem_read`
  (read-only RAM / ROM) and `mac_trace` (Toolbox calls recorded), both
  through ABCore, a boot INIT that patches trap heads inside the guest;
  the Toolbox reference still sits behind a login. Verdict unchanged:
  the emulator's monitor or MAME read the original from outside without
  changing it (the skill's related-projects.md is updated). The archive
  tools (MacExtract yEnc / BinHex 1984, macextract.py SuperDisk!,
  Aladdin Private File, rusty-backup) read more formats; nothing needed
  now. Also looked at: sp00nznet/macrecomp (68k static recompilation to
  C over a Toolbox HAL): another approach, not watched; two lessons went
  into the skill.

- 2026-11-14: the list widened from MAME and DingusPPC to all emulators
  and tools we use or watch (Snow, QEMU, systemless, Classetta, Unicorn,
  Capstone, Ghidra, Retro68, XADMaster, macextract.py / MacExtract,
  rusty-backup, machfs, AppleBridge, Pomme, utmconfigs); their baseline is
  this date. Not watched: MacWolfSDL (archived), Mini vMac (not on
  GitHub), hfsutils (unmaintained, Homebrew).

- 2026-11-14: first check, from 2026-10-14. Nothing to do before MAME
  0.290 is released and in Homebrew. DingusPPC: a month of display, MacIO
  interrupt and timer fixes; nothing that changes the README's verdict
  (no screenshots or headless runs yet).
