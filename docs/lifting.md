# Lifting log

What Space Quest I VGA's interpreter needed, in the order it turned up.

## The base

`SCIDHUV.EXE` is LZEXE 0.91 over a 16-bit real-mode program (122 KB
unpacked, DGROUP 18EC, its own startup rather than a C runtime's). That is
pcrecomp's 16-bit path, not the `dos32`/LE one Gabriel Knight 1 takes. The
Stunts recomp was the closest relative: the newest 16-bit runtime (its lifter
already repeats `repnz movs` correctly), a driver read into the heap and far
called, and an OPL2. Its lifter and runtime were copied and reshaped. The
pcrecomp branch `sq1` was `stunts` as it stood; both are on main since
pcrecomp#209.

## The PMachine's opcode table

The script interpreter ends every opcode with `mov bl, es:[si] / inc si /
xor bh,bh / shl bx,1 / jmp [bx+58h]`: a 256-word table in DGROUP with no
bound in the code. `tools/lift.py` (`ds_table`) takes such a table's words
while each names decodable code in the segment, so all opcode handlers are
gotos inside one function. lift16 reads the table live, so a wrong guess
only falls back to the dispatcher.

## The kernel table

Kernel functions are reached through far pointers in DGROUP whose segment
nothing calls directly, and they open with `mov bp, sp` (no `push bp`).
Relocated far pointers in data now count when the target opens like a
function, that prologue included.

## Drivers

`VGA320.DRV`, `IBMKBD.DRV` and `ADL.DRV` are read into the heap and far
called at offset 0. The runtime captures each the first time it is called
(pcrecomp `codeblob.h`), and the next lift lifts it as a code segment of its
own; a capture is matched by its bytes wherever it is loaded later.

## The picture decoder leaves through its helpers

The picture opcode helpers read a byte and, when it is an opcode (>= F0h),
`add sp, 2 / jmp loop`: drop their own return address and rejoin the decoder
loop. Lifted, the caller's C frame stayed live and resumed after the loop's
final `ret`, reading the stream out of step (garbage far jumps, `206F:6F54`,
"To o"). lift16's `unwind_sp` (return when a callee has unwound past this
frame) fixes it; with it the title draws.

## SCI panics

`call 0000:0261` is the "Oops! ... Error %d" box. The lift wraps it to print
its arguments (`[sci] panic PC BP code opcode*2`) and, with
`SCI_PANICDUMP=file`, write memory. `LIFT_TRACE_FNS=407,3CC` (lift time)
logs registers on entry to chosen functions.

## EMS

With EMS, the interpreter swaps resources out to it. Error 1 (bad opcode) at
the end of the intro came from a `calle` into script 20 whose segment held
other data: the script had gone to EMS and come back wrong. For a while the
machine ran without EMS.

The cause was in the EMS driver, which this runtime shared, by copy, with
Corridor 7's and Blake Stone's. Its four windows are plain memory: mapping a
page copies it in, and a window was copied back to its page only when that
window was remapped. The interpreter wrote the script out through windows
0-2, then read part of it back by mapping one of those pages into window 0
while window 1 still held it. Window 0 got the page from the pool, as it was
before the write, because window 1 had never been copied back. The EMS trace
shows it: window 1 maps page 25h, and later window 0 maps 25h too, with no
remap of window 1 in between.

The driver is now pcrecomp's `runtime/recomp16/ems.h` (pcrecomp#238). On
every INT 67h it first writes back the bytes the guest changed in each
window, comparing against a copy of the window as loaded, so a stale alias
cannot undo newer data. Then it runs the call, then reloads every mapped
window. EMS is on again by default (`--no-ems` turns it off). On netlab
(testbox3), the 175 s headless run that used to panic (`[sci] panic 7501
3E3E 0001 0098`) and hang now plays through 171 EMS calls to the Arcada
narration. The ceiling: windows agree at each INT 67h, not between calls.

## The mouse range, and a driver that overwrote itself

In the real window the game died of a host stack overflow a moment after the
first click. The trace build's overflow handler named the video driver
re-entering itself: its dispatch (`call cs:[bp+44h]`) read 0 from its own
table, which `BSTONE_WATCH` showed being overwritten by the driver's own
cursor save-under (`0FC7` -> `107B`). That code clamps X to 319 but not Y,
and copies `width x height` bytes into a 256-byte buffer: a pointer below
row 199 makes the size negative and the copy wraps the segment onto the
table. SCI never sets the int 33h range; it relies on the reset giving the
640x200 virtual screen of mode 13h (and halves X). The runtime's reset kept
the default it had from earlier games, 1280x960, so the window's pointer
went well below 199. Reset now gives 0..639 x 0..199, and `CLICK@X;Y` is in
game pixels whatever the range. (Scripted clicks were landing at half their
X before this: the look at the body was looking at the room.)

The mouse event handler is also never re-entered now, as with a real driver.

## Input

SQ1 VGA is point and click (no parser). Mouse and keys reach it through the
runtime's int 33h and keyboard controller; `tools/livetest.py` checks the real
window path.

## Debugging switches

- `LIFT_TRACE_FNS=407,3CC` (lift): registers on entry and exit.
- `LIFT_DRVCHECK=100000` (lift, trace builds): report a function entered
  three deep, with the recent call ring.
- `-DBSTONE_TRACE=ON` builds: a host stack overflow prints the recent lifted
  calls; `BSTONE_WATCH=<linear hex>` reports writes to a byte with them.
