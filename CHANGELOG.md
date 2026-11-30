# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed
- EMS: on by default again. The EMS driver wrote a window's contents back to
  its page only when that window was remapped. The interpreter swapped a
  script out through windows 0-2, then mapped the same page into window 0
  while window 1 still held it, and window 0 got the page as it was before
  the swap: SCI error 1 (bad opcode) at the end of the intro. The driver is
  now pcrecomp's `runtime/recomp16/ems.h` (pcrecomp#238). Every INT 67h
  writes back the bytes each window changed and reloads every window.
  Checked on netlab: with EMS, the 175 s headless run plays the intro
  through 171 EMS calls to the Arcada narration, where it used to panic and
  hang.

### Added
- `--no-ems`: no EMS driver, as before (the hunk fits in conventional
  memory). `--ems` is still accepted.
- CHANGELOG and ROADMAP.

## [0.1.0] - 2026-11-23

### Added
- `SCIDHUV.EXE` (SCI1.0, `T.A00.081`) lifted on pcrecomp's 16-bit path; the
  video, keyboard and AdLib drivers captured at run time and lifted
  (`codeblob16`). The intro, the title and the Arcada play, with AdLib music.
- Real window input: SCI's mouse range, and the video driver's cursor
  overrun fixed; `tools/livetest.py`.
- Built against pcrecomp `main` (pcrecomp#209).
