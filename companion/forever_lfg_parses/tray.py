"""Windows tray icon and menu."""

from __future__ import annotations

import logging
import os
import threading
import time

from PIL import Image, ImageDraw
import pystray

from .config import log_path
from .ui import prompt_config
from .worker import CompanionWorker

log = logging.getLogger("forever_lfg_parses")


def _icon_image() -> Image.Image:
    image = Image.new("RGB", (64, 64), "#1b1b1b")
    draw = ImageDraw.Draw(image)
    draw.ellipse((8, 8, 56, 56), fill="#c8a24a")
    draw.rectangle((28, 18, 36, 46), fill="#1b1b1b")
    return image


class TrayApp:
    def __init__(self, config: dict):
        self.config = config
        self.worker = CompanionWorker(config)
        self.icon = pystray.Icon("ForeverLFGParses", _icon_image(), "Forever LFG Parses", self._menu())

    def _menu(self):
        return pystray.Menu(
            pystray.MenuItem(self._status_text, None, enabled=False),
            pystray.MenuItem(self._pause_text, self._toggle_pause),
            pystray.MenuItem("Open config", self._open_config),
            pystray.MenuItem("Open log", self._open_log),
            pystray.MenuItem("Quit", self._quit),
        )

    def _status_text(self, _item=None) -> str:
        status = self.worker.status
        return (
            f"{status.get('state')}: queue {status.get('queue')} · "
            f"done {status.get('done')} · "
            f"points {status.get('points_spent')}/{status.get('limit')} · "
            f"last cost {status.get('last_cost')}"
        )

    def _refresh_tooltip(self) -> None:
        while True:
            status = self.worker.status
            self.icon.title = (
                f"Forever LFG Parses: queue {status.get('queue')} · done {status.get('done')}"
            )
            time.sleep(2)

    def _pause_text(self, _item=None) -> str:
        return "Resume" if self.worker.paused else "Pause"

    def _toggle_pause(self, _icon=None, _item=None) -> None:
        self.worker.set_paused(not self.worker.paused)
        self.config["paused"] = self.worker.paused
        self.icon.update_menu()

    def _open_config(self, _icon=None, _item=None) -> None:
        def edit():
            updated = prompt_config(force=True)
            self.config.update(updated)
            self.worker.config = self.config
            self.worker.reload_client()

        threading.Thread(target=edit, daemon=True).start()

    def _open_log(self, _icon=None, _item=None) -> None:
        path = log_path()
        path.touch(exist_ok=True)
        os.startfile(path)  # noqa: S606 - Windows tray action opens the user's log

    def _quit(self, _icon=None, _item=None) -> None:
        self.worker.stop()
        self.icon.stop()

    def run(self) -> None:
        self.worker.start()
        threading.Thread(target=self._refresh_tooltip, name="forever-lfg-tooltip", daemon=True).start()
        self.icon.run()
