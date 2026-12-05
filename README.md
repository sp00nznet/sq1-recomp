# Space Quest I: The Sarien Encounter (VGA) — Static Recompilation

Static recompilation of **Space Quest I: The Sarien Encounter**, the 1991 VGA
remake by Sierra On-Line, from its shipping DOS interpreter to C, built as a
native Windows program. The game is Sierra's SCI: `SCIDHUV.EXE` (SCI1.0,
interpreter version `T.A00.081`, a 16-bit real-mode program packed with LZEXE)
runs scripts and resources from `RESOURCE.*`, and loads its video, keyboard and
sound drivers (`*.DRV`) into its heap at run time. Here Sierra's own
interpreter and those drivers are lifted to C and run on a small model of a
1991 PC: DOS, VGA mode 13h, the timer, the keyboard, a mouse and an AdLib
(OPL2). No DOSBox, no emulator, and no reimplementation of SCI.

Built on the [pcrecomp](https://github.com/sp00nznet/pcrecomp) toolchain
(main, from pcrecomp#209), whose 16-bit decoder and lifter do the work, no IDA. The runtime
comes from the [Stunts recomp](https://github.com/sp00nznet/stunts-recomp),
itself from the Wing Commander one; Gabriel Knight 1, a 32-bit SCI1.1 game, is
recompiled in [gk1-recomp](https://github.com/sp00nznet/gk1-recomp).

![On the Arcada, recompiled](docs/screenshots/arcada-walk.png)

## Getting Started

You need **your own copy** of Space Quest I VGA for DOS (the folder with
`SCIDHUV.EXE`, `RESOURCE.MAP`, `RESOURCE.000`-`.004` and the `.DRV` files).
Nothing from the game is in this repository or downloaded for you; everything
is built on your machine from your copy.

### The installer

1. Download `SQ1-Recomp-Installer-windows-x64.exe` from the
   [latest release](https://github.com/sp00nznet/sq1-recomp/releases). It isn't
   signed: if Windows SmartScreen asks, click **More info**, **Run anyway**.
2. Choose the folder holding your copy (`SCIDHUV.EXE` and the rest), then
   **Build**. It downloads this repository and pcrecomp, installs Python, CMake,
   Git and the Visual Studio Build Tools if they are missing, and runs the
   setup script below with a progress bar.
3. Click **Play**.

It is [recomp-launcher](https://github.com/sp00nznet/recomp-launcher) with
this repository's `launcher/launcher.json`; nothing of the game is in it.

### The setup script

1. Download this repository (the green **Code** button, then **Download ZIP**)
   and unzip it somewhere with 1 GB free.
2. Windows: double-click **`Setup.cmd`**. (`setup.sh` only says there is no
   Linux or macOS build yet.)
3. Play with the **`Space Quest I`** shortcut in that folder.

The script checks for Python 3, CMake, git and the Visual Studio 2022 C++
compiler and asks before installing any of them (`-Yes` answers yes to every
install), fetches the pcrecomp toolkit (`main`) beside this folder, asks where
your copy is (`Setup.cmd -GameDir D:\SQ1VGA` skips the question), copies it
into `game\`, lifts, builds and runs the self-test. Then it runs the game once
without a window, which captures the drivers the interpreter loads (below),
and lifts and builds again with them. A rerun skips finished steps; if it
stops, it says why, and the details are in `setup.log`.

### By hand

Prerequisites: Windows 10/11, Python 3.10+ (Pillow for the tests), CMake 3.20+,
Git, Visual Studio 2022 (or its Build Tools) with *Desktop development with C++*.

```
git clone https://github.com/sp00nznet/pcrecomp ..\pcrecomp
rem copy (or unzip) your game files into game\
py tools\lift.py
cmake -B build -A Win32 -DPCRECOMP_HOME=..\pcrecomp
cmake --build build --config Release --target sq1 -- -m
build\Release\sq1.exe
```

The lift takes seconds; the build several minutes. Lifted code goes to
`work\` and is never committed.

The first run captures the drivers the interpreter loads (`work\sq1\blobs`)
and logs any code it reached that was not lifted yet (`work\sq1\misses.txt`);
lift and build again and the next run has them. `game\` is only ever read:
the `RESOURCE.CFG` the game uses (VGA, AdLib, keyboard, as INSTALL would
write it) and saved games go to `saves\sq1\`.

**Playing.** As on DOS: the mouse walks and uses the current cursor, the right
button cycles the cursor (walk, look, hand, talk, ...), the icon bar drops
from the top edge, arrow keys walk, Enter answers a message. Options (the full
list is at the top of [`src/main.c`](src/main.c)): `--scale N`,
`--fullscreen` (Alt+Enter toggles), `--mute`, `--no-ems` (no EMS driver; EMS
is on by default, as EMM386 gave nearly everyone in 1991). Close the window
to quit.

## Status

**v0.1.0, early alpha: the opening plays.** The Sierra logo, the title, the
full intro with its credits and the Sarien attack, and the Arcada: the
narration, the self-destruct countdown, walking by mouse and keyboard, the
icon bar, the cursors and the look verb, with AdLib music.

| Area | State |
|---|---|
| Version | SQ1 VGA 2.000, interpreter `T.A00.081` (SCI1.0 late: 6-byte multi-volume map, `.V56`/`.P56` patches) |
| Lift (`tools/lift.py`) | 828 functions, about 80,000 instructions, 0 unresolved; pcrecomp's own decoder |
| Drivers | `VGA320.DRV`, `IBMKBD.DRV`, `ADL.DRV` captured at run time and lifted (pcrecomp `codeblob16`) |
| Intro, title, credits | Working |
| The Arcada | Working: narration, countdown, walking, icon bar, cursors, look; walks on into the next room |
| Sound | AdLib music through an emulated OPL2 (ymfm, BSD-3-Clause) |
| Live input | Checked: `tools/livetest.py` drives the real window with posted key and mouse messages on a private desktop |
| EMS | On: EMS 4.0 from pcrecomp `recomp16/ems.h`; the intro plays through to the Arcada with the interpreter swapping to EMS (a script used to come back stale, SCI error 1) |
| Further rooms | The next room loads; play past it not yet exercised |

### Checking it

```
build\Release\sq1.exe --headless --mute --seconds 190 --keys "165000:ENTER,182000:ENTER,184000:RCLICK@150;120,186000:CLICK@88;163" --shot-at "189000:look.bmp"
py -3 tools\livetest.py --exe build\Release\sq1.exe
```

Headless runs are deterministic (no window, no sound device; `--shot-at`
writes frames from the game's framebuffer, `--wav` the audio). `--keys` takes
key names, `CLICK@X;Y`, `RCLICK@X;Y` and `MOVE@X;Y` in game coordinates.

## Screenshots

All from the recompiled game's own framebuffer.

| | |
|---|---|
| ![Title](docs/screenshots/title.png) | ![Intro](docs/screenshots/intro.png) |
| ![Credits](docs/screenshots/credits.png) | ![Icon bar](docs/screenshots/icon-bar.png) |
| ![Look](docs/screenshots/look.png) | ![The next room, reached with the real window's mouse](docs/screenshots/next-room.png) |

## Documentation

- [docs/lifting.md](docs/lifting.md): each wall on the way here and its fix
- [ROADMAP.md](ROADMAP.md), [CHANGELOG.md](CHANGELOG.md)

## Credits and references

- The SCI resource map, volume headers and LZW1 compression were checked
  against the public SCI documentation (the SCI Programming wiki and the
  FreeSCI specifications), credited here. No ScummVM code was read or used.
- [ymfm](https://github.com/aaronsgiles/ymfm) by Aaron Giles (BSD-3-Clause)
  for the OPL2.

## License

MIT for the code in this repository ([LICENSE](LICENSE)); ymfm is
BSD-3-Clause. Space Quest is not included and remains its owners'.
