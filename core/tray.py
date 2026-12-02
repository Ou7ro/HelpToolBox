import threading
from typing import Callable, Optional

import pystray
from PIL import Image, ImageDraw, ImageFont


def make_icon_image(size: int = 64) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((2, 2, size - 2, size - 2), fill=(31, 106, 165, 255))
    try:
        font = ImageFont.truetype("segoeuib.ttf", int(size * 0.55))
    except Exception:
        font = ImageFont.load_default()
    text = "W"
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(
        ((size - tw) / 2 - bbox[0], (size - th) / 2 - bbox[1]),
        text, font=font, fill=(255, 255, 255, 255),
    )
    return img


class TrayIcon:
    def __init__(self, on_show: Callable[[], None], on_quit: Callable[[], None]):
        self._on_show = on_show
        self._on_quit = on_quit
        self._icon: Optional[pystray.Icon] = None
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if self._icon is not None:
            return
        menu = pystray.Menu(
            pystray.MenuItem("Открыть WinToolbox", self._show, default=True),
            pystray.MenuItem("Выход", self._quit),
        )
        self._icon = pystray.Icon(
            "WinToolbox", make_icon_image(), "WinToolbox", menu,
        )
        self._thread = threading.Thread(target=self._icon.run, daemon=True)
        self._thread.start()

    def notify(self, message: str, title: str = "WinToolbox") -> None:
        if self._icon is not None:
            try:
                self._icon.notify(message, title)
            except Exception:
                pass

    def _show(self, icon=None, item=None) -> None:
        self._on_show()

    def _quit(self, icon=None, item=None) -> None:
        if self._icon is not None:
            self._icon.stop()
            self._icon = None
        self._on_quit()

    def stop(self) -> None:
        if self._icon is not None:
            self._icon.stop()
            self._icon = None