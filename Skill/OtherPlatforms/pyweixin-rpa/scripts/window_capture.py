"""Capture a single top-level Windows HWND with PrintWindow and return a Pillow image."""

from __future__ import annotations

import argparse
import io
import subprocess
import re
from contextlib import contextmanager
import ctypes as C
from ctypes import wintypes as W
from dataclasses import dataclass
import os
from pathlib import Path
import sys
import tempfile

from PIL import Image


class CaptureError(RuntimeError):
    """A capture problem with a machine-readable code."""

    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(f"[{code}] {message}")


class _BitmapInfoHeader(C.Structure):
    _fields_ = [
        ("size", W.DWORD), ("width", W.LONG), ("height", W.LONG),
        ("planes", W.WORD), ("bit_count", W.WORD), ("compression", W.DWORD),
        ("image_size", W.DWORD), ("x_pixels_per_meter", W.LONG),
        ("y_pixels_per_meter", W.LONG), ("colors_used", W.DWORD),
        ("colors_important", W.DWORD),
    ]


class _BitmapInfo(C.Structure):
    _fields_ = [("header", _BitmapInfoHeader), ("colors", W.DWORD * 1)]


PW_RENDERFULLCONTENT = 2
GA_ROOT = 2
DWMWA_CLOAKED = 14
DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE = -3
_DIB_FILL = 5
_MAX_PIXELS = 64 * 1024 * 1024
_INVALID_GDI_OBJECT = C.c_void_p(-1).value


def _bind(dll, name, restype, *argtypes):
    function = getattr(dll, name)
    function.restype = restype
    function.argtypes = argtypes
    return function


if sys.platform == "win32":
    _user32 = C.WinDLL("user32", use_last_error=True)
    _gdi32 = C.WinDLL("gdi32", use_last_error=True)
    _dwmapi = C.WinDLL("dwmapi", use_last_error=True)
    _get_owner = _bind(_user32, "GetWindowThreadProcessId", W.DWORD, W.HWND, C.POINTER(W.DWORD))
    _get_ancestor = _bind(_user32, "GetAncestor", W.HWND, W.HWND, W.UINT)
    _is_iconic = _bind(_user32, "IsIconic", W.BOOL, W.HWND)
    _is_visible = _bind(_user32, "IsWindowVisible", W.BOOL, W.HWND)
    _get_window_rect = _bind(_user32, "GetWindowRect", W.BOOL, W.HWND, C.POINTER(W.RECT))
    _get_client_rect = _bind(_user32, "GetClientRect", W.BOOL, W.HWND, C.POINTER(W.RECT))
    _map_client_rect = _bind(_user32, "MapWindowPoints", C.c_int, W.HWND, W.HWND, C.POINTER(W.RECT), W.UINT)
    _dwm_get_attribute = _bind(_dwmapi, "DwmGetWindowAttribute", W.LONG, W.HWND, W.DWORD, C.c_void_p, W.DWORD)
    _print_window = _bind(_user32, "PrintWindow", W.BOOL, W.HWND, W.HDC, W.UINT)
    _compatible_dc = _bind(_gdi32, "CreateCompatibleDC", W.HDC, W.HDC)
    _create_dib = _bind(_gdi32, "CreateDIBSection", W.HBITMAP, W.HDC, C.POINTER(_BitmapInfo),
                        W.UINT, C.POINTER(C.c_void_p), W.HANDLE, W.DWORD)
    _select_object = _bind(_gdi32, "SelectObject", W.HGDIOBJ, W.HDC, W.HGDIOBJ)
    _delete_object = _bind(_gdi32, "DeleteObject", W.BOOL, W.HGDIOBJ)
    _delete_dc = _bind(_gdi32, "DeleteDC", W.BOOL, W.HDC)
    _gdi_flush = _bind(_gdi32, "GdiFlush", W.BOOL)


@dataclass(frozen=True)
class _Layout:
    size: tuple[int, int]
    client: tuple[int, int, int, int] | None


@contextmanager
def _physical_pixels():
    try:
        set_dpi = _bind(_user32, "SetThreadDpiAwarenessContext", W.HANDLE, W.HANDLE)
    except AttributeError as exc:
        raise CaptureError("UNSUPPORTED_WINDOWS", "需要 Windows 10 1607 或更新版本。") from exc
    previous = set_dpi(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE)
    if not previous:
        raise CaptureError("DPI_FAILED", "无法使用物理像素读取窗口尺寸。")
    try:
        yield
    finally:
        set_dpi(previous)


def _owner(hwnd: int) -> tuple[int, int]:
    pid = W.DWORD()
    tid = _get_owner(hwnd, C.byref(pid))
    if not tid:
        raise CaptureError("INVALID_HWND", "找不到这个窗口。请重新获取 HWND。")
    return pid.value, tid


def _layout(hwnd: int, owner: tuple[int, int]) -> _Layout:
    if _owner(hwnd) != owner:
        raise CaptureError("WINDOW_CHANGED", "这个 HWND 已指向别的窗口。请重新获取 HWND。")
    if _is_iconic(hwnd):
        raise CaptureError("MINIMIZED", "窗口已最小化。请还原后重试。")
    if not _is_visible(hwnd):
        raise CaptureError("HIDDEN", "窗口已隐藏或关闭。")
    cloaked = W.DWORD()
    if _dwm_get_attribute(hwnd, DWMWA_CLOAKED, C.byref(cloaked), C.sizeof(cloaked)) == 0 and cloaked.value:
        raise CaptureError("HIDDEN", "Windows 当前未显示这个窗口。")

    bounds = W.RECT()
    client = W.RECT()
    if not _get_window_rect(hwnd, C.byref(bounds)) or not _get_client_rect(hwnd, C.byref(client)):
        raise CaptureError("BAD_BOUNDS", "无法读取窗口尺寸。")
    width, height = bounds.right - bounds.left, bounds.bottom - bounds.top
    if width <= 0 or height <= 0 or width * height > _MAX_PIXELS:
        raise CaptureError("BAD_BOUNDS", f"窗口尺寸异常或过大（{width} × {height}）。")

    # Map the client rectangle to screen coordinates, then subtract the window origin.
    C.set_last_error(0)
    if _map_client_rect(hwnd, None, C.byref(client), 2) == 0 and C.get_last_error():
        raise CaptureError("BAD_BOUNDS", "无法定位窗口内容区。")
    left = max(0, client.left - bounds.left)
    top = max(0, client.top - bounds.top)
    right = min(width, client.right - bounds.left)
    bottom = min(height, client.bottom - bounds.top)
    client_box = (left, top, right, bottom) if left < right and top < bottom else None
    if client_box is None:
        raise CaptureError("BAD_BOUNDS", "窗口没有可用内容区。")
    return _Layout((width, height), client_box)


def _render(hwnd: int, size: tuple[int, int]) -> Image.Image | None:
    width, height = size
    dc = _compatible_dc(None)
    if not dc:
        raise CaptureError("GDI_FAILED", "无法创建截图所需的内存设备。")
    bitmap = previous = None
    try:
        info = _BitmapInfo()
        info.header.size = C.sizeof(_BitmapInfoHeader)
        info.header.width = width
        info.header.height = -height  # A top-down, 32-bit BI_RGB bitmap.
        info.header.planes = 1
        info.header.bit_count = 32
        bits = C.c_void_p()
        bitmap = _create_dib(dc, C.byref(info), 0, C.byref(bits), None, 0)
        if not bitmap or not bits.value:
            raise CaptureError("GDI_FAILED", "无法分配截图位图。")
        previous = _select_object(dc, bitmap)
        if previous in (None, 0, _INVALID_GDI_OBJECT):
            raise CaptureError("GDI_FAILED", "无法将截图位图选入内存设备。")

        byte_count = width * height * 4
        C.memset(bits, _DIB_FILL, byte_count)
        if not _print_window(hwnd, dc, PW_RENDERFULLCONTENT):
            return None
        if not _gdi_flush():
            raise CaptureError("GDI_FAILED", "Windows 未完成位图绘制。")
        pixels = C.string_at(bits, byte_count)
        return Image.frombytes("RGBA", size, pixels, "raw", "BGRA")
    finally:
        if previous not in (None, 0, _INVALID_GDI_OBJECT):
            _select_object(dc, previous)
        _delete_dc(dc)
        if bitmap:
            _delete_object(bitmap)


def _check_pixels(image: Image.Image, area: str, allow_solid: bool) -> None:
    extrema = image.getextrema()
    if all(channel == (_DIB_FILL, _DIB_FILL) for channel in extrema):
        raise CaptureError("EMPTY_FRAME", f"{area}没有写入像素。")
    if not allow_solid and all(low == high for low, high in extrema[:3]):
        raise CaptureError("SOLID_FRAME", f"{area}是纯色，疑似空白截图。")


def capture_window(hwnd: int, *, expected_pid: int | None = None, allow_solid: bool = False) -> Image.Image:
    """Return an RGB capture of hwnd, or raise CaptureError. The caller owns the image."""
    if sys.platform != "win32":
        raise CaptureError("UNSUPPORTED_WINDOWS", "此工具需要 Windows。")
    if isinstance(hwnd, bool) or not isinstance(hwnd, int) or not 0 < hwnd < 1 << (C.sizeof(W.HWND) * 8):
        raise CaptureError("INVALID_HWND", "请传入有效的窗口句柄整数。")
    owner = _owner(hwnd)
    if expected_pid is not None and owner[0] != expected_pid:
        raise CaptureError("PID_MISMATCH", "窗口所属进程和指定 PID 不一致。")
    if _get_ancestor(hwnd, GA_ROOT) != hwnd:
        raise CaptureError("NOT_TOP_LEVEL", "请传入整个窗口的 HWND。")

    with _physical_pixels():
        for _ in range(2):
            layout = _layout(hwnd, owner)
            frame = _render(hwnd, layout.size)
            try:
                # Positions may change. A change in image dimensions or client offsets requires a new frame.
                if _layout(hwnd, owner) != layout:
                    continue
                if frame is None:
                    raise CaptureError("PRINT_FAILED", "PrintWindow 未能绘制这个窗口。")
                _check_pixels(frame, "整张图", allow_solid)
                if layout.client is not None and layout.client != (0, 0, *layout.size):
                    with frame.crop(layout.client) as client_image:
                        _check_pixels(client_image, "窗口内容区", allow_solid)
                # For BI_RGB, the fourth byte is not reliable alpha.
                return frame.convert("RGB")
            finally:
                if frame is not None:
                    frame.close()
    raise CaptureError("RESIZED", "窗口在截图时持续改变尺寸。请等尺寸稳定后重试。")


def save_png(image: Image.Image, path: str | os.PathLike[str]) -> None:
    """Write a PNG and replace its destination only after writing succeeds."""
    destination = Path(path)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, suffix=".png.tmp", delete=False) as temp:
            temp_path = Path(temp.name)
            image.save(temp, format="PNG")
        temp_path.replace(destination)
        temp_path = None
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def _hwnd_argument(value: str) -> int:
    try:
        return int(value, 16 if value.lower().startswith("0x") else 10)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("HWND 应为十进制整数或 0x 开头的十六进制整数。") from exc


def _worker():
    try:
        with capture_window(int(sys.argv[1]), expected_pid=int(sys.argv[2]),
                            allow_solid=sys.argv[3] == "1") as image:
            image.save(sys.stdout.buffer, format="PNG")
    except CaptureError as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


def capture_checked(hwnd: int, *, expected_pid: int, allow_solid=False) -> Image.Image:
    """Run synchronous PrintWindow in an isolated process. Never capture the desktop."""
    if type(hwnd) is not int or not 0 < hwnd < 1 << (C.sizeof(W.HWND) * 8):
        raise CaptureError("INVALID_HWND", "请提供有效的窗口句柄。")
    if type(expected_pid) is not int or not 0 < expected_pid <= 0xffffffff:
        raise CaptureError("PID_MISMATCH", "请提供有效的目标 PID。")
    try:
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", "-c",
             "from window_capture import _worker; raise SystemExit(_worker())",
             str(hwnd), str(expected_pid), str(int(bool(allow_solid)))],
            cwd=Path(__file__).resolve().parent, capture_output=True,
            timeout=8, creationflags=subprocess.CREATE_NO_WINDOW)
    except subprocess.TimeoutExpired as exc:
        raise CaptureError("TIMEOUT", "截图进程超过 8 秒，已结束。") from exc
    if result.returncode:
        error = result.stderr.decode("utf-8", "replace").strip()
        match = re.search(r"\[([A-Z_]+)\] (.*)$", error)
        if match:
            raise CaptureError(*match.groups())
        raise CaptureError("WORKER_FAILED", "截图子进程异常退出。")
    with Image.open(io.BytesIO(result.stdout), formats=["PNG"]) as frame:
        return frame.convert("RGB")


def main(capture_fn=capture_checked) -> int:
    parser = argparse.ArgumentParser(description="按 HWND 截取指定 Windows 窗口并保存 PNG。")
    parser.add_argument("hwnd", type=_hwnd_argument, help="窗口句柄，十进制或 0x 十六进制")
    parser.add_argument("output", type=Path, help="PNG 保存路径")
    parser.add_argument("--pid", required=True, type=int, help="校验窗口所属进程的 PID")
    parser.add_argument("--allow-solid", action="store_true", help="在确认窗口内容确实是纯色时使用")
    args = parser.parse_args()
    try:
        with capture_fn(args.hwnd, expected_pid=args.pid, allow_solid=args.allow_solid) as image:
            width, height = image.size
            save_png(image, args.output)
    except (CaptureError, OSError, MemoryError) as exc:
        print(f"截图失败 {exc}", file=sys.stderr)
        return 1
    print(f"已保存 {args.output}（{width} × {height}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
