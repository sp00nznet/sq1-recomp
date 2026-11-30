# Roadmap

## Next
- Play past the Arcada's first rooms: the next rooms load; nothing past them
  has been exercised.
- A conformance harness (REPO_RULES section 9): scripted headless runs with a
  pass count against fixed milestones (title, Arcada, the next room), SKIP
  without game data, wired as the netlab QA.
- Saving and loading.
- `Setup.cmd`, `setup.sh`, the installer: the repo standard.

## Then
- Sound Blaster digitized sound (SQ1 VGA uses the AdLib driver today).
- Linux and macOS: the SDL2 host from Stunts, untested here.
- EMS coherent between INT 67h calls too, if a game ever needs it
  (pcrecomp `recomp16/ems.h` says how).

## Nintendo 3DS
- A strong fit: a 16-bit SCI interpreter, 320x200, point and click (the
  touch screen is the mouse), about 6 MB of data, and OPL2 music through
  ymfm on the New 3DS's second core. Not started.

## Out of scope
- Shipping any game file or generated source.
