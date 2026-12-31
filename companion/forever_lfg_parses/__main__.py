"""Entry point for the tray companion."""

from __future__ import annotations

import logging
import sys

from .config import credentials_ready, load_config, log_path
from .ui import prompt_config


def main() -> int:
    logging.basicConfig(
        filename=str(log_path()),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    config = load_config()
    if not credentials_ready(config):
        config = prompt_config(force=True)
    if not credentials_ready(config):
        logging.error("no Warcraft Logs credentials; exiting")
        return 1
    if sys.platform != "win32":
        logging.error("the tray companion is built for Windows")
        return 1
    from .tray import TrayApp

    TrayApp(config).run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
