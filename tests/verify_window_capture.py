"""Exercise the capture tool using only HWNDs created by this process."""

import ctypes as C
from ctypes import wintypes as W
import os
from pathlib import Path
from queue import Queue
import subprocess
import sys
import tempfile
import threading
from unittest.mock import patch

from PIL import Image, ImageChops

WORK = Path(__file__).resolve().parent
OUTPUTS = WORK.parent / "Skill" / "OtherPlatforms" / "pyweixin-rpa" / "scripts"
sys.path.insert(0, str(OUTPUTS))
import window_capture as capture


_bind = capture._bind
user = C.WinDLL("user32", use_last_error=True)
gdi = C.WinDLL("gdi32", use_last_error=True)
kernel = C.WinDLL("kernel32", use_last_error=True)
dwm = C.WinDLL("dwmapi", use_last_error=True)
WindowProc = C.WINFUNCTYPE(C.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM)


class WindowClass(C.Structure):
    _fields_ = [
        ("style", W.UINT), ("proc", WindowProc), ("class_extra", C.c_int), ("window_extra", C.c_int),
        ("instance", W.HINSTANCE), ("icon", W.HICON), ("cursor", W.HANDLE),
        ("background", W.HBRUSH), ("menu_name", W.LPCWSTR), ("class_name", W.LPCWSTR),
    ]


class PaintStruct(C.Structure):
    _fields_ = [
        ("dc", W.HDC), ("erase", W.BOOL), ("rect", W.RECT), ("restore", W.BOOL),
        ("update", W.BOOL), ("reserved", W.BYTE * 32),
    ]


module_handle = _bind(kernel, "GetModuleHandleW", W.HMODULE, W.LPCWSTR)
thread_id = _bind(kernel, "GetCurrentThreadId", W.DWORD)
process_handle = _bind(kernel, "GetCurrentProcess", W.HANDLE)
set_process_dpi = _bind(user, "SetProcessDpiAwarenessContext", W.BOOL, W.HANDLE)
get_dpi = _bind(user, "GetDpiForWindow", W.UINT, W.HWND)
register_class = _bind(user, "RegisterClassW", W.ATOM, C.POINTER(WindowClass))
create_window = _bind(user, "CreateWindowExW", W.HWND, W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD,
                      C.c_int, C.c_int, C.c_int, C.c_int, W.HWND, W.HMENU, W.HINSTANCE, C.c_void_p)
default_proc = _bind(user, "DefWindowProcW", C.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
destroy_window = _bind(user, "DestroyWindow", W.BOOL, W.HWND)
show_window = _bind(user, "ShowWindow", W.BOOL, W.HWND, C.c_int)
position_window = _bind(user, "SetWindowPos", W.BOOL, W.HWND, W.HWND,
                        C.c_int, C.c_int, C.c_int, C.c_int, W.UINT)
get_style = _bind(user, "GetWindowLongW", W.LONG, W.HWND, C.c_int)
get_message = _bind(user, "GetMessageW", W.BOOL, C.POINTER(W.MSG), W.HWND, W.UINT, W.UINT)
dispatch_message = _bind(user, "DispatchMessageW", C.c_ssize_t, C.POINTER(W.MSG))
post = _bind(user, "PostThreadMessageW", W.BOOL, W.DWORD, W.UINT, W.WPARAM, W.LPARAM)
update = _bind(user, "UpdateWindow", W.BOOL, W.HWND)
invalidate = _bind(user, "InvalidateRect", W.BOOL, W.HWND, C.POINTER(W.RECT), W.BOOL)
get_window_rect = _bind(user, "GetWindowRect", W.BOOL, W.HWND, C.POINTER(W.RECT))
get_client_rect = _bind(user, "GetClientRect", W.BOOL, W.HWND, C.POINTER(W.RECT))
client_to_screen = _bind(user, "ClientToScreen", W.BOOL, W.HWND, C.POINTER(W.POINT))
is_iconic = _bind(user, "IsIconic", W.BOOL, W.HWND)
is_visible = _bind(user, "IsWindowVisible", W.BOOL, W.HWND)
begin_paint = _bind(user, "BeginPaint", W.HDC, W.HWND, C.POINTER(PaintStruct))
end_paint = _bind(user, "EndPaint", W.BOOL, W.HWND, C.POINTER(PaintStruct))
fill_rect = _bind(user, "FillRect", C.c_int, W.HDC, C.POINTER(W.RECT), W.HBRUSH)
draw_text = _bind(user, "DrawTextW", C.c_int, W.HDC, W.LPCWSTR, C.c_int, C.POINTER(W.RECT), W.UINT)
create_brush = _bind(gdi, "CreateSolidBrush", W.HBRUSH, W.COLORREF)
delete_object = _bind(gdi, "DeleteObject", W.BOOL, W.HGDIOBJ)
set_background = _bind(gdi, "SetBkMode", C.c_int, W.HDC, C.c_int)
set_text_color = _bind(gdi, "SetTextColor", W.COLORREF, W.HDC, W.COLORREF)
flush_dwm = _bind(dwm, "DwmFlush", W.LONG)
get_gui_resources = _bind(user, "GetGuiResources", W.DWORD, W.HANDLE, W.DWORD)

WM_PAINT = 0x000F
WM_QUIT = 0x0012
WM_PRINTCLIENT = 0x0318
WM_RUN = 0x8001
WS_EX_TOPMOST = 0x0008
WS_EX_TOOLWINDOW = 0x0080
WS_EX_NOACTIVATE = 0x08000000
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
BACKGROUND = (25, 38, 55)
TEAL = (54, 202, 180)
GOLD = (250, 188, 102)
COVER = (232, 30, 128)


def colorref(color):
    red, green, blue = color
    return red | (green << 8) | (blue << 16)


def fill(dc, rect, color):
    brush = create_brush(colorref(color))
    try:
        fill_rect(dc, C.byref(rect), brush)
    finally:
        delete_object(brush)


def client_rect(hwnd):
    rect = W.RECT()
    assert get_client_rect(hwnd, C.byref(rect))
    return rect


def bounds(hwnd):
    rect = W.RECT()
    assert get_window_rect(hwnd, C.byref(rect))
    return rect.left, rect.top, rect.right, rect.bottom


def client_box(hwnd):
    window_left, window_top, _, _ = bounds(hwnd)
    origin = W.POINT()
    assert client_to_screen(hwnd, C.byref(origin))
    client = client_rect(hwnd)
    left, top = origin.x - window_left, origin.y - window_top
    return left, top, left + client.right, top + client.bottom


class Fixture:
    def __init__(self):
        self.commands = Queue()
        self.ready = Queue()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.kinds = {}
        self.callback = WindowProc(self.window_proc)

    def paint(self, hwnd, dc):
        area = client_rect(hwnd)
        kind = self.kinds[hwnd]
        if kind == "cover":
            fill(dc, area, COVER)
            return
        if kind in ("black", "white", "seed"):
            shade = {"black": 0, "white": 255, "seed": 5}[kind]
            fill(dc, area, (shade, shade, shade))
            return
        width, height = area.right, area.bottom
        fill(dc, area, BACKGROUND)
        fill(dc, W.RECT(20, height // 3, width // 2 - 8, height - 45), TEAL)
        fill(dc, W.RECT(width // 2 + 8, height // 3, width - 20, height - 45), GOLD)
        set_background(dc, 1)
        set_text_color(dc, colorref((241, 247, 251)))
        draw_text(dc, "WINDOW CAPTURE TEST", -1, C.byref(W.RECT(20, 18, width - 20, 46)), 0x20)
        draw_text(dc, "Synthetic target / two reference colors", -1,
                  C.byref(W.RECT(20, 46, width - 20, 72)), 0x20)
        draw_text(dc, f"Client area: {width} x {height}", -1,
                  C.byref(W.RECT(20, height - 29, width - 20, height)), 0x20)

    def window_proc(self, hwnd, message, wparam, lparam):
        if message == WM_PAINT and hwnd in self.kinds:
            state = PaintStruct()
            dc = begin_paint(hwnd, C.byref(state))
            if dc:
                try:
                    self.paint(hwnd, dc)
                finally:
                    end_paint(hwnd, C.byref(state))
            return 0
        if message == WM_PRINTCLIENT and hwnd in self.kinds:
            self.paint(hwnd, wparam)
            return 0
        return default_proc(hwnd, message, wparam, lparam)

    def run(self):
        try:
            self.tid = thread_id()
            hinstance = module_handle(None)
            cls = WindowClass()
            cls.proc = self.callback
            cls.instance = hinstance
            cls.class_name = "CodexSyntheticWindowCaptureVerification"
            assert register_class(C.byref(cls)), C.WinError(C.get_last_error())
            for name, caption, style in (
                ("target", "PrintWindow synthetic target", 0x00CF0000),
                ("cover", "PrintWindow synthetic occluder", 0x80000000),
                ("black", "PrintWindow solid-frame test", 0x00CF0000),
            ):
                hwnd = create_window(WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW, cls.class_name, caption,
                                     style, 100, 75, 460, 300, None, None, hinstance, None)
                assert hwnd, C.WinError(C.get_last_error())
                setattr(self, name, hwnd)
                self.kinds[hwnd] = name
        except Exception as exc:
            self.ready.put(exc)
            return
        self.ready.put(None)
        try:
            msg = W.MSG()
            while get_message(C.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_RUN:
                    fn, done = self.commands.get()
                    try:
                        fn()
                    except Exception as exc:
                        done.put(exc)
                    else:
                        done.put(None)
                else:
                    dispatch_message(C.byref(msg))
        finally:
            for hwnd in self.kinds:
                destroy_window(hwnd)

    def __enter__(self):
        self.thread.start()
        error = self.ready.get(timeout=10)
        if error:
            raise error
        return self

    def __exit__(self, *_):
        post(self.tid, WM_QUIT, 0, 0)
        self.thread.join(timeout=10)
        assert not self.thread.is_alive()

    def run_ui(self, fn):
        done = Queue(maxsize=1)
        self.commands.put((fn, done))
        assert post(self.tid, WM_RUN, 0, 0), C.WinError(C.get_last_error())
        error = done.get(timeout=10)
        if error:
            raise error

    def place(self, hwnd, x, y, width, height, *, topmost=False):
        def place_window():
            assert position_window(hwnd, -1 if topmost else 0, x, y, width, height,
                                   SWP_NOACTIVATE | SWP_SHOWWINDOW), C.WinError(C.get_last_error())
            invalidate(hwnd, None, False)
            update(hwnd)
            flush_dwm()
        self.run_ui(place_window)


def assert_covered(fixture):
    target, cover = fixture.target, fixture.cover
    assert is_visible(target) and is_visible(cover)
    assert get_style(cover, -20) & WS_EX_TOPMOST and not get_style(target, -20) & WS_EX_TOPMOST
    xl, yt, xr, yb = bounds(target)
    cl, ct, cr, cb = bounds(cover)
    assert cl <= xl < xr <= cr and ct <= yt < yb <= cb


def check_target(image, hwnd, expected_size):
    assert image.mode == "RGB" and image.size == expected_size, (image.mode, image.size, expected_size)
    left, top, right, bottom = client_box(hwnd)
    width, height = right - left, bottom - top
    marker_y = top + height // 2
    actual = (image.getpixel((left + width // 4, marker_y)),
              image.getpixel((left + 3 * width // 4, marker_y)),
              image.getpixel((left + 8, top + 8)))
    assert actual == (TEAL, GOLD, BACKGROUND), actual
    return image.crop((left, top, right, bottom))


def expect(code, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except capture.CaptureError as exc:
        assert exc.code == code, (exc.code, code, str(exc))
    else:
        raise AssertionError(f"Expected {code}")


def cli(hwnd, path, *, hex_handle=False):
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(OUTPUTS / "window_capture.py"),
         hex(hwnd) if hex_handle else str(hwnd), str(path), "--pid", str(os.getpid())],
        capture_output=True, encoding="utf-8", timeout=12, creationflags=subprocess.CREATE_NO_WINDOW,
    )


def main():
    assert set_process_dpi(-4), C.WinError(C.get_last_error())
    with Fixture() as fixture, tempfile.TemporaryDirectory(dir=WORK) as temporary:
        target = fixture.target
        fixture.place(target, 140, 120, 460, 300)
        print(f"Test window DPI: {get_dpi(target)}", flush=True)
        with capture.capture_window(target, expected_pid=os.getpid()) as baseline:
            baseline_client = check_target(baseline, target, (460, 300))
        print("PASS visible 460x300; three known pixels match", flush=True)

        fixture.place(fixture.cover, 100, 80, 735, 490, topmost=True)
        assert_covered(fixture)
        with capture.capture_window(target) as obscured:
            with check_target(obscured, target, (460, 300)) as obscured_client:
                assert ImageChops.difference(baseline_client, obscured_client).getbbox() is None
        print("PASS fully occluded by an owned topmost window; client matches baseline pixel for pixel", flush=True)

        fixture.place(target, 190, 165, 460, 300)
        assert bounds(target)[:2] == (190, 165)
        assert_covered(fixture)
        with capture.capture_window(target) as moved:
            with check_target(moved, target, (460, 300)) as moved_client:
                assert ImageChops.difference(baseline_client, moved_client).getbbox() is None
        baseline_client.close()
        print("PASS moved while occluded; client pixels unchanged", flush=True)

        fixture.place(target, 190, 165, 620, 365)
        assert_covered(fixture)
        destination = Path(temporary) / "synthetic window.png"
        result = cli(target, destination, hex_handle=True)
        assert result.returncode == 0, (result.stdout, result.stderr)
        with Image.open(destination) as png:
            assert png.format == "PNG"
            check_target(png, target, (620, 365)).close()
        sample = destination.read_bytes()
        print("PASS resized while fully occluded; cross-process CLI writes a 620x365 PNG", flush=True)

        def write_part_then_fail(stream, **_):
            stream.write(b"part of an incomplete PNG")
            raise OSError("simulated PNG write failure")

        with capture.capture_window(target) as image:
            initial_files = set(destination.parent.iterdir())
            with patch.object(image, "save", side_effect=write_part_then_fail):
                try:
                    capture.save_png(image, str(destination))
                except OSError as exc:
                    assert str(exc) == "simulated PNG write failure"
                else:
                    raise AssertionError("Expected the simulated save to fail")
            assert set(destination.parent.iterdir()) == initial_files
            assert destination.read_bytes() == sample
            python_png = destination.with_name("Python API image.png")
            capture.save_png(image, python_png)
            with Image.open(python_png) as png:
                check_target(png, target, (620, 365)).close()
        print("PASS Python save_png writes a valid PNG; failed partial writes preserve the old file", flush=True)

        def minimize():
            show_window(target, 7)  # SW_SHOWMINNOACTIVE
            flush_dwm()
        fixture.run_ui(minimize)
        assert is_iconic(target)
        with capture._physical_pixels():
            unguarded = capture._render(target, (620, 365))
        if unguarded is None:
            print("Observed unguarded PrintWindow on the minimized test HWND: returned false", flush=True)
        else:
            with unguarded, unguarded.convert("RGB") as raw_rgb, Image.open(destination) as earlier:
                if ImageChops.difference(raw_rgb, earlier).getbbox() is None:
                    result_description = "returned pixels identical to the earlier visible capture"
                elif all(low == high for low, high in raw_rgb.getextrema()):
                    result_description = "returned a solid frame"
                else:
                    result_description = "returned a nonuniform frame different from the earlier capture"
            print(f"Observed unguarded PrintWindow on the minimized test HWND: {result_description}", flush=True)
        expect("MINIMIZED", capture.capture_window, target)
        result = cli(target, destination)
        assert result.returncode == 1 and "[MINIMIZED]" in result.stderr, (result.stdout, result.stderr)
        assert destination.read_bytes() == sample
        new_path = Path(temporary) / "should not exist.png"
        result = cli(target, new_path)
        assert result.returncode == 1 and not new_path.exists()
        print("PASS minimized; CLI refuses capture and does not create or overwrite an output", flush=True)

        fixture.run_ui(lambda: show_window(target, 4))  # SW_SHOWNOACTIVATE
        assert not is_iconic(target)
        fixture.place(target, 190, 165, 620, 365)
        assert_covered(fixture)
        with capture.capture_window(target) as restored:
            check_target(restored, target, (620, 365)).close()
        print("PASS restored; capture works again with the occluder still in place", flush=True)

        fixture.run_ui(lambda: show_window(fixture.cover, 0))
        fixture.place(fixture.black, 145, 125, 420, 280)
        for kind, shade in (("black", 0), ("white", 255), ("seed", 5)):
            def change_fill():
                fixture.kinds[fixture.black] = kind
                invalidate(fixture.black, None, False)
                update(fixture.black)
                flush_dwm()
            fixture.run_ui(change_fill)
            expect("SOLID_FRAME", capture.capture_window, fixture.black)
            with capture.capture_window(fixture.black, allow_solid=True) as solid:
                with solid.crop(client_box(fixture.black)) as client:
                    assert client.getextrema() == ((shade, shade),) * 3, client.getextrema()
        print("PASS black, white and dark-gray client areas get SOLID_FRAME; intentional fills can be kept", flush=True)

        with patch.object(capture, "_print_window", return_value=True):
            expect("EMPTY_FRAME", capture.capture_window, target, allow_solid=True)
        with patch.object(capture, "_print_window", return_value=False):
            expect("PRINT_FAILED", capture.capture_window, target)
        expect("PID_MISMATCH", capture.capture_window, target, expected_pid=os.getpid() + 1)
        print("PASS injected no pixels and false Win32 result; wrong PID rejected", flush=True)

        real_print = capture._print_window
        print_calls = 0

        def resize_mid_capture(hwnd, dc, flags):
            nonlocal print_calls
            print_calls += 1
            result = real_print(hwnd, dc, flags)
            if print_calls == 1:
                fixture.place(target, 190, 165, 530, 330)
            return result

        with patch.object(capture, "_print_window", side_effect=resize_mid_capture):
            with capture.capture_window(target) as resized:
                check_target(resized, target, (530, 330)).close()
                assert print_calls == 2
        print("PASS in-flight resize; first frame discarded and retried once", flush=True)

        before = get_gui_resources(process_handle(), 0)
        for _ in range(20):
            with capture.capture_window(target):
                pass
        after = get_gui_resources(process_handle(), 0)
        assert before == after, (before, after)
        print(f"PASS 20 repeated captures; GDI object count {before} -> {after}", flush=True)

        fixture.run_ui(lambda: show_window(target, 0))
        expect("HIDDEN", capture.capture_window, target)
        fixture.run_ui(lambda: destroy_window(target))
        expect("INVALID_HWND", capture.capture_window, target, expected_pid=os.getpid())
        print("PASS hidden and destroyed test HWNDs rejected", flush=True)


    print("All checks passed", flush=True)


if __name__ == "__main__":
    main()
