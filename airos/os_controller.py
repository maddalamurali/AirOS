"""Cross-platform OS-level mouse, drag-and-drop, scroll, volume, and tab controls."""

import math
import platform
import subprocess
import numpy as np
import pyautogui

pyautogui.PAUSE = 0
pyautogui.FAILSAFE = True


class OSController:
    """Executes adaptive-smoothed desktop actions across Windows, macOS, and Linux."""

    def __init__(self, cfg) -> None:
        self.cfg = cfg
        self.os_name = platform.system()
        self.screen_width, self.screen_height = pyautogui.size()
        self.prev_x = self.screen_width / 2.0
        self.prev_y = self.screen_height / 2.0
        self.is_dragging = False
        self.volume_interface = self._init_windows_audio() if self.os_name == "Windows" else None

    @staticmethod
    def _init_windows_audio():
        try:
            from ctypes import POINTER, cast
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            return cast(interface, POINTER(IAudioEndpointVolume))
        except Exception:
            return None

    def move_cursor(self, raw_x: int, raw_y: int) -> tuple[int, int]:
        """Maps active-box webcam coordinates to screen with velocity-adaptive smoothing."""
        target_x = np.interp(
            raw_x,
            (self.cfg.frame_reduction_x, self.cfg.cam_width - self.cfg.frame_reduction_x),
            (0, self.screen_width),
        )
        target_y = np.interp(
            raw_y,
            (self.cfg.frame_reduction_y, self.cfg.cam_height - self.cfg.frame_reduction_y),
            (0, self.screen_height),
        )

        dist = math.hypot(target_x - self.prev_x, target_y - self.prev_y)
        # Fast hand motion lowers smoothing for snappy jumps; slow motion raises smoothing for precision
        alpha = np.interp(
            dist,
            (0.0, self.cfg.velocity_threshold),
            (self.cfg.smoothening_max, self.cfg.smoothening_min),
        )

        curr_x = self.prev_x + (target_x - self.prev_x) / alpha
        curr_y = self.prev_y + (target_y - self.prev_y) / alpha

        clamped_x = int(np.clip(curr_x, 1, self.screen_width - 2))
        clamped_y = int(np.clip(curr_y, 1, self.screen_height - 2))

        pyautogui.moveTo(clamped_x, clamped_y)
        self.prev_x, self.prev_y = curr_x, curr_y
        return clamped_x, clamped_y

    @staticmethod
    def left_click() -> None:
        pyautogui.click()

    @staticmethod
    def right_click() -> None:
        pyautogui.rightClick()

    def start_drag(self) -> None:
        if not self.is_dragging:
            pyautogui.mouseDown(button="left")
            self.is_dragging = True

    def end_drag(self) -> None:
        if self.is_dragging:
            pyautogui.mouseUp(button="left")
            self.is_dragging = False

    def scroll(self, delta_y: float) -> None:
        scroll_amount = int(-delta_y * self.cfg.scroll_sensitivity)
        if scroll_amount != 0:
            pyautogui.scroll(scroll_amount)

    def set_volume_percentage(self, percent: float) -> int:
        vol_pct = int(np.clip(percent, 0, 100))
        if self.os_name == "Windows" and self.volume_interface is not None:
            self.volume_interface.SetMasterVolumeLevelScalar(vol_pct / 100.0, None)
        elif self.os_name == "Darwin":
            subprocess.run(
                ["osascript", "-e", f"set volume output volume {vol_pct}"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        elif self.os_name == "Linux":
            subprocess.run(
                ["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{vol_pct}%"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        return vol_pct

    def switch_tab(self, direction: str) -> None:
        if self.os_name == "Darwin":
            if direction == "next":
                pyautogui.hotkey("command", "option", "right")
            else:
                pyautogui.hotkey("command", "option", "left")
        else:
            if direction == "next":
                pyautogui.hotkey("ctrl", "tab")
            else:
                pyautogui.hotkey("ctrl", "shift", "tab")

    @staticmethod
    def toggle_media() -> None:
        pyautogui.press("playpause")