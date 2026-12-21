# macemu fork check

Last check: 2026-12-20

Once a month the forks of kanjitalk755/macemu are checked for changes worth
taking into [ouro-macemu](https://github.com/metalsnake-classic-mac-ports/ouro-macemu)
(branch `ouro`). A SessionStart hook in Claude Code (`fork-check.sh due`)
reminds when the date above is more than a month old.

## How to check

1. `./fork-check.sh changed` lists every fork branch that is new or moved
   since `fork-heads.tsv` (repository, branch, old head or `new`).
2. For each, read the new commits (`git fetch --filter=blob:none` into a
   scratch clone of ouro-macemu; never build or run fork code without
   asking). Also check kanjitalk755's `master` for new commits and whether
   `ouro` rebases onto it cleanly.
   For a fork that is new or carries many commits of its own, read its
   README too: a feature can hide behind commit subjects the triage does
   not flag (basilisk68k's gdb stub, 2026-12-20).
3. Worth taking: fixes in the shared core (CPU, interrupts, timers, sound,
   video, ADB, extfs, disks, prefs) that reach the Unix/SDL build on macOS
   arm64; anything for scripting, headless runs, tracing, recording,
   deterministic time. Not: iOS, Android, Windows-only, JIT, Metal/gfxaccel,
   Mac OS X guests - unless a commit also fixes a generic bug.
4. Look at Ploos-AS/MacSandbox, cat7/macemu-cat7 and alollini/ShapeShiftShaver
   even when quiet (below). Emulators that are not macemu forks are in
   `UPSTREAM-CHECK.md`.
   `changed` never lists a branch that has not moved since it entered
   `fork-heads.tsv`. Every branch that was there on 2026-11-06 was reviewed
   once on 2026-11-16 (below); to repeat that for all branches,
   `./fork-check.sh ahead > ahead.tsv` lists every branch with commits its
   base lacks, and `python3 -I fork-triage.py ahead.tsv SCRATCH` fetches
   them blobless and prints the commits left after dropping upstream
   subjects and paths outside our build.
5. Write the findings into "Open" / "Decided" here, set "Last check", then
   `./fork-check.sh snapshot`, and commit both files.

Taking a change: commit it onto `ouro` (cherry-pick `-x`, or a port with
the source named), add it to ouro-macemu's README list, rebuild with
`build-emulators.sh`, test, push. Read the source fork's licence and
credit terms (README, LICENSE, credits files) before the first change
from it, and do what they ask: basilisk68k asks forks to keep its
`docs/credits.md` (kept in ouro-macemu since 2026-12-21, after the fact).

## Open (to decide)

| Fork | Commit | What | Note |
|---|---|---|---|
| nerdistmonk/basilisk68k | `a9a4a797` / `b0da99f4` (CPU speed limit), the fs-uae CPU / FPU fixes from `28d08822` on | Its own Basilisk II line (fork since 2026-11-27, Linux x86-64 and CMake only). A **CPU speed limit** at a real 68030 / 68040's speed (calibrated against MacBench); CPU exception and FPU fixes ported from fs-uae (its FPU fixes are for its x87 FPU, not our MPFR one) | looked at 2026-12-20. Speed limit (`src/core/cpu_speed.cpp`, ~140 lines): counts instructions, not cycles (a constant rate per preset, calibrated with MacBench), sleeps in 2 ms slices from `cpu_do_check_ticks`, which our `uae_cpu` also has; needs `nanosleep` for macOS's missing `clock_nanosleep`. CPU fixes: of the ten commits on `gencpu.c` / `newcpu.cpp`, seven apply as they are (`28d0882`, `b25649f`, `94a14c5`, `9dcb3f8`, `471211a`, `909d387`, `b650fdc`), three need porting by hand (`03c2a7d`, `42ea3ff`, `6435729`: 10 hunks, written after its 68000 removal). Most are exception frames and edge cases; the ones normal code can meet: MULU.L / MULS.L flags, BFINS flags, bit fields that wrap, CAS, DIVS 0x80000000 / -1, ROL / ROR by 32 (undefined shifts in C). Its FPU fixes are in `fpu_ieee.cpp` (x87), not our MPFR FPU. Its test kit (`claude/cputest`: CPU and FPU test programs with fs-uae's results as expected values, paranoia) is taken (2026-12-21, `ouro-macemu/tests/cputest`: its readers run unchanged with `/proc/PID/mem` imitated over our gdb stub, apps built with Retro68; paranoia and sanediff not taken). Our Basilisk II (uae_cpu, MPFR FPU) fails 149 of 574 checks (baseline.txt): CPU stacked PCs, CMP2, CAS/CAS2, bit fields across bit 31, MULx.L flags, odd-address faults, trace, MOVEM An,-(An); FPU default NaN, NaN signs, single overflow and rounding, packed decimal, FMOVECR rounding. Each CPU fix can now be checked against it; seven are taken (see "Decided", 2026-12-21). Its gdb stub is taken (see "Decided"). Switching `ouro` onto basilisk68k was weighed and is more work: its CMake refuses anything but Linux x86-64, its FPU needs the x87 80-bit `long double`, the Time Manager has only the POSIX timer path, `sys_unix` / `serial` / `ether` use Linux headers, and it has no SheepShaver, so ouro-macemu stays anyway and our changes would be kept twice |
| asvitkine/macemu | `9f2d3607` (in its `master` as `67bc7bcc`, #43) | Basilisk II SDL2 / SDL3: input delivered before the VBL, the frame presented after | changes in which frame scripted input reaches the Mac; probably comes upstream with the next merge of asvitkine's fixes. Then compare a scripted run before and after |
| asvitkine/macemu | `de049e0e` (`0c1b8f23`, #45) | kpx_cpu: decode-cache invalidation for self-modifying code | SheepShaver's interpreter, which our build uses: take it (or wait for upstream) when a port's original is PowerPC |
| alollini/ShapeShiftShaver, LoetLuemmel/macemu | `14e5bc0b`, `d370aeab`, `ff07a98d`, `10d1fde9`, `c8309750`, `ae9bcf1d`; `d44141a4` | PowerPC interpreter accuracy found against a real G4: FPU results and FPSCR bits, single precision rounded once, `fnmadd` on arm64, patched code inside a cached block, Execute68k's SR supervisor bit | for a PowerPC port; mixed into release commits (ShapeShiftShaver), would need splitting |
| RandoOnSteam/PocketShaver | `dab4f849`, `3d8c410e`, `495096d4`, `4c08ce77` | SoundBase emulation and VIA redirect (behind `MACEMU_USEVIASOUNDBASE`, ~120 lines in `audio.cpp`): sound for games that write the sound buffer and VIA directly (Populous) | watch: would matter if a port's original plays sound through SoundBase; mixed with SFL / SDL3 changes, would need splitting |
| kanjitalk755/macemu | issues [#333](https://github.com/kanjitalk755/macemu/issues/333) / [#335](https://github.com/kanjitalk755/macemu/issues/335) (alollini, 2026-11-29; the same report twice, the tested patch is in #335's comment) | AltiVec interpreter (`ppc-execute.cpp`) gives wrong results when vD is also a source: 18 instructions (vmrgh*, vpk*, vupkh*, vpkpx, vupkhpx, vperm, vsldoi, vsro) write vD element by element while still reading it. Fix: compute into a `powerpc_vr` temporary, then copy (PocketShaver 1.0b19 already does so for five of the seven executors). Tested by the author on master 0407cbd5: 18 wrong before, 0 after, unchanged results with distinct registers | hits our build exactly (no JIT on Apple silicon, every AltiVec instruction is interpreted), but none of our ports is PowerPC. Take it with the rebase once it is in master; apply the patch ourselves at once if a PowerPC port starts before that |

## Decided

- 2026-12-20, taken: `ouro` rebased onto kanjitalk755 `master`
  `98321066` (37 new commits: asvitkine's fixes - SDL3 init, PRAM, the
  timer thread's lifecycle `92f6dd6a`, ExtFS sizes -, cxmon, serial and
  SheepShaver net fixes, IEEE FPU rounding; and **Basilisk II on arm64
  runs `uae_cpu` with the MPFR FPU instead of `uae_cpu_2021`**, `ea8daf51`).
  Clean rebase, 18 commits; our copy of the Mach timer fix dropped out
  (upstream as `2d6e326e`). Now `ouro` `ce94ea99`, pushed (forced) and
  rebuilt. Before that, built in a scratch clone (the binaries the
  ports use were not touched). Basilisk II (`uae_cpu` + MPFR now) next to
  the current build, both headless with the same steps: System 7.5 boot,
  the Kalisto logo, the title and S.C.Out level 1 give byte-identical
  screenshots; both run level 1 at 60 game frames and 60 Mac ticks per
  second (`SCOUT_FPS=1`), and the Sound Manager plays through the audio
  component (calls 1, 257). SheepShaver boots Mac OS 9.0.4 to the Finder
  with the Unix volume. Harry (68k, System 7.5), old and new build
  side by side: boot, the shareware dialog, the menu and the first room
  byte-identical; the intro's scrolling text was up to 5 s apart early on
  and met again (the moment New Game was clicked, not the core's speed).
  Boot to the Finder alone: 0.9-1.0 s in both builds. Not tested:
  Quagmire, and a level of Harry played through. Found on the way, in the
  old build too: started with `SCOUT_FPS=1`, Basilisk II does not end on
  the monitor's `quit` nor on SIGTERM (without it, `quit` ends it);
  SheepShaver ends.
- 2026-12-20, taken: basilisk68k's gdb stub (`gdb_stub.cpp`; missed in the
  first pass, which judged the fork by commit subjects), as ouro-macemu
  `ea8af092` (the files as they are, author kept) and `826848b2`
  (environment variables `GDB_STUB_PORT` / `GDB_STUB_PORT_FILE` /
  `GDB_STUB_WAIT` instead of the pref, no wait unless asked, attach to a
  running Mac and reconnect, macOS fixes, the monitor's `quit` drops a
  client). Client `tools/gdbstub.py`; checked as `docs/gdbstub.md` lists.
- 2026-12-21, taken: basilisk68k's CPU / FPU test kit (ouro-macemu
  `tests/cputest`, run through the gdb stub; two reconnect races of the
  stub fixed on the way) and the seven CPU fixes that applied as they
  were (`b25649f`, `28d0882`, `94a14c5`, `9dcb3f8`, `471211a` with its JIT
  part, `909d387`, `b650fdc`; uae_cpu parts only, authors kept): 149 → 110
  failing checks, no regression; `b650fdc` checked as a 68030
  (`CPUTEST_CPU=3`). S.C.Out (boot to level) byte-identical before and
  after; Harry identical up to the intro, whose real-time scroll differs
  between two runs of the same build too. Still open there: `03c2a7d`,
  `42ea3ff`, `6435729` (odd-address faults, by hand) and the FPU failures
  (our MPFR FPU; basilisk68k's FPU fixes are for x87); the speed limit.
- 2026-12-21, taken: basilisk68k v3.05's two ClkNoMem fixes (`8b55f62`
  D0 left alone, `0e7c248` reads set only D2's low byte; by hand, the
  context differed). They hit the IIci ROM (garbled multi-byte PRAM reads,
  PRAM reset at every boot); our Performa ROM with System 7.5 was not
  affected, checked through the gdb stub before and after. Found on the
  way and fixed in ouro-macemu: the macOS Unix build ignored the `xpram`
  pref and shared `~/.basilisk_ii_xpram` between all runs.
- 2026-12-20, not taken: asvitkine's
  new branches are cleanups, the launcher / imgui / sandbox, gfxaccel,
  Windows and a unified VM ("chameleon"); its fixes reach upstream by
  merge. cat7 (SCSI bus, vmnet, CD insert, SDL3 dynamic refresh),
  spc6486 `bookmac` (Old World interrupt returns, the POSIX timer path,
  not ours on macOS), LoetLuemmel's `pocketshaver/*` (iOS, PocketBasilisk,
  a control port), guimaraeslucas (x86-64 JIT), taquitos (GTK),
  takasky85 (ImageWriter): nothing our runs need. ekoeppen, silverdr and
  yhaenggi are upstream now.

- 2026-11-25, not taken: RandoOnSteam `41ca2f49` ("a host of stalls,
  hangs, crashes"). Its `adb.cpp` part fixes PocketShaver's own ADB rewrite
  (~3000 lines against upstream's 485): no more `NewPtrSysClear` from the
  ADB interrupt (the scratch block is now allocated in `InstallDrivers`),
  and each click carries the position it was made at, delivered one tick
  after the cursor moved there. Upstream's `adb.cpp`, which `ouro` uses,
  allocates nothing there; clicks from the emulator monitor already wait
  for the move to settle (`Settle()`) before pressing. The audio part is
  `USE_SDL1` only, the rest is JIT, CMake, ether and the monitor client.

- 2026-11-25, taken: `ouro` rebased onto kanjitalk755 `master` `0407cbd5`
  (ExtFS #330, audio_sdl3 #331); the rebase dropped our cherry-picks of
  `e2989b65` / `40bbf669` and the RandoOnSteam extfs `GetFileInfo` fix,
  all upstream now. On top: invariablyafk `c338b1ed` (lost Mach timer
  wake-ups), cherry-picked. Built; SheepShaver boots Mac OS 9.0.4 to the
  Finder with the Unix volume, Basilisk II runs S.C.Out level 1 at 60
  game frames and 60 Mac ticks per second (`SCOUT_FPS=1`, headless through
  the emulator monitor). Not reproduced: the lost wake-up itself (seen by
  its author with MacTCP under network load).

- 2026-11-14, taken onto `ouro` by cherry-pick `-x` (pushed 2026-11-14):
  upstream `e2989b65` (fatal Mach exceptions without GUI teardown) and
  `40bbf669` (`stfiwx`), until `ouro` is next rebased onto `master`; e-z-g
  `4584883c` (`singlemode`, off by default), here also declared as a
  Basilisk II pref. Built and booted headless (SheepShaver / Mac OS 9.0.4,
  Basilisk II / System 7.5) with and without `singlemode`. Headless runs
  cannot show its effect (`SDL_VIDEODRIVER=offscreen` clamps `screen` to the
  dummy display's 1024x768). Tested by hand in a window, Basilisk II /
  System 7.5, `screen win/1200/800`: without `singlemode`, Monitors >
  Options... lists the standard sizes and a size chosen there (800x600)
  lasts through a restart of the Mac, but the next emulator start comes up
  at 1200x800 again; with `singlemode true` it comes up at 1200x800 and
  1200x800 is the only size offered.
- 2026-11-14, not taken: RandoOnSteam `48319f9f` (stops zeroing r28, the
  68k VBR, in `execute_68k`; no reason given beyond a force-quit crash) -
  only if that crash shows up here.
- 2026-11-25, not taken: asvitkine `feat/gfxaccel-*`, `feat/rave-metal`,
  `fix/gfxaccel-*` (gfxaccel / RAVE / Metal backports from PocketShaver;
  `5c8c439b`, which keeps InstallExtFS() from running twice, only matters
  with gfxaccel's accRun sweeps) and `fix/sdl3-recenter-on-resize` (SDL3
  video, we build SDL2); invariablyafk `fix-slirp-syn-template` (slirp TCP,
  networking unused); Cronocide (RAVE / GL); RandoOnSteam (OS X guest, GL
  engine, multi-CPU, SFL, Intel JIT); carbjo / sierra760 PocketShaver
  (iOS, Catalyst); the other invariablyafk and hghpublic branches are old
  kanjitalk755 test branches or match upstream.
- Done 2026-11-25, as our own code after mihaip `77276172` (resource
  loads reported from the `CheckLoad` hook): `MACEMU_TRACE_RSRC` in
  ouro-macemu (`f3401c26`, see its README).
- 2026-11-16, not taken: billcavalieri `sheepforce` (head `6e90d26c`, 301
  commits, ~137,000 lines, 29 commits behind upstream): its own SheepShaver
  line - New World JIT for arm64, Metal / RAVE, a SwiftUI app with several
  VMs and an MCP server, "SheepBlaster" sound, guest tools (Sheep Shears,
  SheepBench), qcow / CHD images. The fixes that look generic are tied to
  that rework: `e1c6cd69` (lha / lhau) is in its own JIT (`nw_jit.cpp`),
  the `ppc-cpu.cpp` part is logging only; `f69ca9aa` and `b9086202` (crash
  at the end of a sound) depend on its SheepBlaster state. Only `7bbd2aa0`
  stands alone (Disk First Aid lists hard disks and CDs as floppies: the
  disk and CD drivers refuse Control 23 and number drives from 3) - a
  cosmetic Disk First Aid issue, not needed for the games.
- Not taken: e-z-g `be111582` (`[present]` lines every ten seconds without
  a switch); everything Android, iOS / Mac Catalyst, Metal gfxaccel, JIT,
  Mac OS X guests; RandoOnSteam `fea656ee` / `c73ed75d` (ISO / TOAST CD
  images, 64-bit file handling - large, conflicts with Windows files; only
  if a game needs a CD image).
- 2026-11-14, not taken: LoetLuemmel `sdl-clipboard` (`47fcfef3`,
  `78df321c`: SDL clipboard for Linux builds; macOS keeps its own); the
  RandoOnSteam `osxguest*` branches (OS X guest JIT, SFL backend, boot GUI,
  new GL engine; `fd91755c`'s `extfs.cpp` change is SFL-only); sierra760
  (gfxaccel / Metal / DrawSprocket, iOS); tordona (Windows ARM64);
  asvitkine `stfiwx*` (same change as upstream `40bbf669`).
- The emulator monitor's newer commands `deploy`, `find`, `cat`, `fetch`
  (RandoOnSteam `4b4b99db`, `72c4b633`) live in the native client
  (`tools/emumonitor.c`), not in the emulator; `disks` is already in `ouro`.

## Review of the first snapshot (2026-11-16)

The branches already in the first `fork-heads.tsv` (2026-11-06) were never
listed by `changed`. `fork-check.sh ahead` found 284 branches in 113
repositories with commits their base lacks; `fork-triage.py` left 1540
distinct commits after dropping 1008 with an upstream subject and 1307 that
touch only paths outside our build. Nothing worth taking:

- Own projects, most of the commits: rcarmo/macemu-jit and dtseto (68k JIT
  for arm64), sirmick (Unicorn core, WebRTC streaming), mihaip (Infinite Mac,
  Emscripten), billcavalieri (sheepforce, see "Decided"), brnrds /
  rscaboyke / carbjo PocketShaver (iOS), raytran08 (NetBSD wscons),
  audiocontrol-org (MIDI over SCSI), Photosounder (WAHE / Wasm), kwhr0 (its
  own 68020 / PPC interpreters), agranlund (Atari), andyvand (Android),
  PegLeg-Computer and GillesXP `zydeco_rootless` (rootless mode), robxnano
  (Meson, Qt prefs), mylordmonkeyman (libretro), Cronocide (RAVE / GL and
  the arm64 JIT; its test-and-set fix `ad80ac80` is the one `ouro` already
  has from e-z-g).
- Small and generic, but nothing a game run needs: Photosounder `1287f5a2`
  (extfs: clamp file sizes over 2 GB), omega1119 (Z8530 SCC emulation),
  DMJC (SDL joystick as ADB), dbarth (`onclose` pref, UDP tunnel,
  IOSurface screen share), mstevenson (window and cursor scaling, Fn-F
  full screen), robxnano `e2a210ef` (no keyboard shortcuts while the mouse
  is grabbed), Motardo (F3 as power key), mborjesson (`sdl_nofsscale`),
  timothy-fuchs (screen rotation), schinkelg (libslirp).
- cebix-era fixes missing from kanjitalk755's master: SLiRP buffer
  overflows (`d26ae37e`), cxmon prompt buffer (`b04dc5e5`) - networking and
  cxmon are not used in our runs.
- Old kanjitalk755 test branches carried by forks (GillesXP, mattjvw,
  armcknight, DrLex0) and build fixes for older or other systems.

## Ploos-AS/MacSandbox

A Basilisk II fork that records CPU and memory "evidence" (memory writes,
runtime sessions) for malware analysis. State on 2026-11-14 (unchanged since
2026-11-06): last commit 2026-09-12; it does not record the guest's A-line traps (Toolbox calls),
and its event counter stops at 4096. Not usable to trace a game yet;
Classetta's `--trace-traps` and Unicorn remain the tools for that.

## cat7/macemu-cat7

Cat_7's (emaculation.com moderator) copy of kanjitalk755/macemu, not a GitHub
fork, so it is listed in `fork-check.sh` by hand. State on 2026-11-26: one
branch, `usb-passthrough`, worked on since 2026-11-23: USB devices of the host
passed through to SheepShaver (root hub, bulk and interrupt transfers,
hotplug; on macOS it restarts as root), sound input, a stand-in
`SndHWUtilitiesLib` for the Sound control panel, a macOS build with SDL3 and
libusb. Nothing our runs need; watch it for fixes in the shared core.
Found through adespoton's "2026 Emulator Rollup" on emaculation.com
(2026-11-25, viewtopic.php?p=83172), which also listed the emulators above.

## alollini/ShapeShiftShaver

A SheepShaver fork by alollini (the author of the AltiVec reports #333 / #335
under "Open"), created as its own repository, not a GitHub fork, so it is
listed in `fork-check.sh` by hand; its history contains kanjitalk755's master
(`0407cbd5`), but `ahead` cannot compare it. Added 2026-12-06, reviewed 2026-12-20
(its PowerPC accuracy fixes are under "Open"). State on 2026-12-06: branches `main` (`4eed33e9`, v0.1.21, several
releases a day since 2026-11-29) and `dist` (release files); no licence file.
Aim: run Mac OS 9.0.4 "bit for bit" like a real G4 (ROM 1.6), checked
against a real G4 with its own processor test (ShapeShift Probe) before
every release; macOS (arm64 / Intel), Linux and Windows builds. Look for:
interpreter and AltiVec fixes in `ppc-execute.cpp` / `ppc-cpu.cpp` and
other shared-core fixes that reach our build (most of it is its own
frontend, slirp, profiles and installers). Matters most once a port's
original is PowerPC.
