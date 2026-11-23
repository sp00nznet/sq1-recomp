"""livetest.py - check that real window input reaches the game.

Runs the built game in its normal window (not --headless, on the wall clock)
on a private, invisible desktop with a unique name, muted, and drives it with
the messages a person's keyboard and mouse send: WM_KEYDOWN/UP, WM_MOUSEMOVE,
WM_LBUTTONDOWN/UP, WM_RBUTTONDOWN/UP posted to its window. Frames come from
the game's own framebuffer (--shot-at). Nothing appears on the real screens.

    py -3 tools/livetest.py [--exe build/Release/sq1.exe] [--out C:/tmp/sq1-live]

The intro runs to the Arcada (about 155 s). Then Enter answers the messages
up, a left click walks Roger left, a right click changes the cursor. Passes
if the keys change the picture and Roger's side of it changes after the click.
"""
import argparse, ctypes, ctypes.wintypes as W, os, subprocess, time

u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
u32.CreateDesktopW.restype = W.HANDLE


class SI(ctypes.Structure):
    _fields_ = [('cb', W.DWORD), ('r', W.LPWSTR), ('desk', W.LPWSTR), ('t', W.LPWSTR)] + \
               [(f'd{i}', W.DWORD) for i in range(8)] + [('show', W.WORD), ('cb2', W.WORD),
               ('r2', ctypes.c_void_p), ('i', W.HANDLE), ('o', W.HANDLE), ('e', W.HANDLE)]


class PI(ctypes.Structure):
    _fields_ = [('hp', W.HANDLE), ('ht', W.HANDLE), ('pid', W.DWORD), ('tid', W.DWORD)]


def window_of(pid, desk):
    found = []
    cb = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def f(h, _):
        p = W.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u32.IsWindowVisible(h):
            found.append(h)
        return True
    u32.EnumDesktopWindows(W.HANDLE(desk), cb(f), 0)
    return found[0] if found else None


def key(h, vk, sc):
    u32.PostMessageW(h, 0x0100, vk, 1 | sc << 16); time.sleep(0.12)
    u32.PostMessageW(h, 0x0101, vk, 1 | sc << 16 | 0xC0000000)


def click(h, gx, gy, right=False):
    """A click at game coordinates (320x200), through the client area."""
    r = W.RECT(); u32.GetClientRect(h, ctypes.byref(r))
    x, y = int((gx + 0.5) * r.right / 320), int((gy + 0.5) * r.bottom / 200)
    lp = (y & 0xFFFF) << 16 | (x & 0xFFFF)
    down, up, mk = (0x0204, 0x0205, 2) if right else (0x0201, 0x0202, 1)
    for _ in range(3):
        u32.PostMessageW(h, 0x0200, 0, lp); time.sleep(0.05)
    u32.PostMessageW(h, down, mk, lp); time.sleep(0.15)
    u32.PostMessageW(h, up, 0, lp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--exe', default='build/Release/sq1.exe')
    ap.add_argument('--out', default='C:/tmp/sq1-live')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    name = f'sq1_live_{os.getpid()}_{int(time.time())}'         # unique per run
    desk = u32.CreateDesktopW(name, None, None, 0, 0x10000000, None)
    T = 160                                                      # the Arcada, narration up
    shots = {'before': T, 'enter': T + 4, 'ready': T + 16, 'walk': T + 24, 'cursor': T + 28}
    cmd = [os.path.abspath(a.exe), '--mute', '--seconds', str(T + 30), '--shot-at',
           ','.join(f'{s * 1000}:{a.out}/{n}.bmp' for n, s in shots.items())]
    for n in shots:
        if os.path.exists(f'{a.out}/{n}.bmp'): os.remove(f'{a.out}/{n}.bmp')
    log = open(f'{a.out}/live.log', 'w')
    import msvcrt
    hl = msvcrt.get_osfhandle(log.fileno()); os.set_handle_inheritable(hl, True)
    si = SI(); si.cb = ctypes.sizeof(si); si.desk = name; si.d7 = 0x100; si.o = si.e = hl
    pi = PI()
    if not k32.CreateProcessW(None, ctypes.create_unicode_buffer(subprocess.list2cmdline(cmd)), None, None,
                              True, 0x400, None, None, ctypes.byref(si), ctypes.byref(pi)):
        raise OSError(ctypes.GetLastError())
    t0 = time.time()
    h = None
    while h is None and time.time() - t0 < 20:
        time.sleep(0.2); h = window_of(pi.pid, desk)
    # The game's clock, not ours: each step waits for the frame the game wrote
    # at that emulated time (a loaded machine runs it slower than real time).
    def after(n):
        while not os.path.exists(f'{a.out}/{n}.bmp') and time.time() - t0 < 900:
            if not k32.WaitForSingleObject(pi.hp, 100):
                c = W.DWORD(); k32.GetExitCodeProcess(pi.hp, ctypes.byref(c))
                print(f'the game exited (code {c.value:#x}) before frame {n}'); return
        time.sleep(0.3)
    after('before'); key(h, 0x0D, 0x1C)                         # Enter answers the message up
    after('enter')
    for _ in range(4):                                           # and the ones the countdown brings
        time.sleep(2.5); key(h, 0x0D, 0x1C)
    after('ready'); click(h, 30, 175)                            # walk left
    after('walk'); click(h, 160, 120, right=True)                # next cursor
    after('cursor')
    k32.WaitForSingleObject(pi.hp, 10000)
    subprocess.run(['taskkill', '/F', '/T', '/PID', str(pi.pid)], capture_output=True)   # by PID only
    u32.CloseDesktop(W.HANDLE(desk)); log.close()
    from PIL import Image, ImageChops
    im = {n: Image.open(f'{a.out}/{n}.bmp').convert('RGB') for n in shots}
    box = (60, 60, 260, 140)                                     # where messages appear
    keys = ImageChops.difference(im['before'].crop(box), im['enter'].crop(box)).getbbox() is not None
    roger = (0, 30, 160, 200)
    moved = ImageChops.difference(im['ready'].crop(roger), im['walk'].crop(roger)).getbbox() is not None
    cur = ImageChops.difference(im['walk'], im['cursor']).getbbox()
    print(f'keys answered: {keys}; roger walked: {moved}; picture changed after right click: {cur}; frames in {a.out}')
    print('PASS' if keys and moved else 'FAIL')


if __name__ == '__main__':
    main()
