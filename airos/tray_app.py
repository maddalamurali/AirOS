"""Background system-tray menu and global pause/resume hotkey controller."""

import threading
from PIL import Image, ImageDraw
import pystray
from pynput import keyboard
from typing import Protocol


class _TrayIcon(Protocol):
    icon: Image.Image

    def update_menu(self) -> None: ...

    def stop(self) -> None: ...

    def run(self) -> None: ...


class AirOSTray:
    """Provides a native system-tray icon and global Ctrl+Alt+A pause shortcut."""

    def __init__(self, on_toggle_pause, on_toggle_hud, on_quit) -> None:
        self.on_toggle_pause = on_toggle_pause
        self.on_toggle_hud = on_toggle_hud
        self.on_quit = on_quit
        self.paused = False
        self.hud_visible = True
        self._icon: _TrayIcon | None = None
        self._hotkey_listener: keyboard.GlobalHotKeys | None = None

    @staticmethod
    def _create_icon_image(active: bool = True) -> Image.Image:
        img = Image.new("RGBA", (64, 64), (18, 22, 30, 255))
        draw = ImageDraw.Draw(img)
        ring_color = (0, 235, 180, 255) if active else (255, 95, 95, 255)
        draw.ellipse((8, 8, 56, 56), outline=ring_color, width=5)
        draw.ellipse((22, 22, 42, 42), fill=ring_color)
        return img

    def toggle_pause(self) -> None:
        self.paused = not self.paused
        self.on_toggle_pause(self.paused)
        if self._icon:
            self._icon.icon = self._create_icon_image(not self.paused)
            self._icon.update_menu()

    def toggle_hud(self) -> None:
        self.hud_visible = not self.hud_visible
        self.on_toggle_hud(self.hud_visible)
        if self._icon:
            self._icon.update_menu()

    def _handle_exit(self, icon, _item) -> None:
        if self._hotkey_listener:
            self._hotkey_listener.stop()
        icon.stop()
        self.on_quit()

    def start(self) -> None:
        self._hotkey_listener = keyboard.GlobalHotKeys({"<ctrl>+<alt>+a": self.toggle_pause})
        self._hotkey_listener.start()

        menu = pystray.Menu(
            pystray.MenuItem(
                lambda _: "Resume Tracking (Ctrl+Alt+A)" if self.paused else "Pause Tracking (Ctrl+Alt+A)",
                lambda _icon, _item: self.toggle_pause(),
            ),
            pystray.MenuItem(
                lambda _: "Hide Camera HUD" if self.hud_visible else "Show Camera HUD",
                lambda _icon, _item: self.toggle_hud(),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit AirOS", self._handle_exit),
        )
        self._icon = pystray.Icon("AirOS", self._create_icon_image(True), "AirOS Controller", menu)
        threading.Thread(target=self._icon.run, daemon=True).start()