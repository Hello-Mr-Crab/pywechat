"""Capture only an already identified Weixin top-level window."""
import psutil
from window_capture import CaptureError, capture_checked, main, save_png


def capture_weixin(hwnd: int, *, expected_pid: int, allow_solid=False):
    if type(expected_pid) is not int or not 0 < expected_pid <= 0xffffffff:
        raise CaptureError("PID_MISMATCH", "微信 PID 无效。")
    try:
        process = psutil.Process(expected_pid)
        if process.name().casefold() != "weixin.exe":
            raise CaptureError("WRONG_APP", "目标进程不是 Weixin.exe，已停止截图。")
        image = capture_checked(hwnd, expected_pid=expected_pid, allow_solid=allow_solid)
        try:
            if not process.is_running():
                raise CaptureError("WINDOW_CHANGED", "截图期间微信进程已发生变化。")
            return image
        except BaseException:
            image.close()
            raise
    except (psutil.Error, OverflowError) as exc:
        raise CaptureError("PID_MISMATCH", "无法核实微信进程，已停止截图。") from exc


if __name__ == "__main__":
    raise SystemExit(main(capture_weixin))
