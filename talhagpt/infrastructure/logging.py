"""Application logging configuration and logger factory."""

from __future__ import annotations

import logging
import os
import sys
from datetime import datetime


class _SafeStreamHandler(logging.StreamHandler):
    """Keep terminal logging usable when the active encoding lacks a character."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = self.format(record)
            self.stream.write(message + self.terminator)
            self.flush()
        except UnicodeEncodeError:
            message = self.format(record) + self.terminator
            encoding = getattr(self.stream, "encoding", None) or "utf-8"
            fallback = message.encode(encoding, errors="replace")
            if hasattr(self.stream, "buffer"):
                self.stream.buffer.write(fallback)
                self.flush()
            else:
                self.stream.write(fallback.decode(encoding, errors="replace"))
                self.flush()
        except Exception:
            self.handleError(record)


def configure_logging(log_dir: str = "logs") -> None:
    """Configure console and per-process log output once at startup."""
    logger = logging.getLogger("talhagpt")
    if logger.handlers:
        return

    os.makedirs(log_dir, exist_ok=True)
    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    log_path = os.path.join(
        log_dir,
        f"talha_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log",
    )
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)

    console_handler = _SafeStreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)


def get_logger(name: str = "talhagpt") -> logging.Logger:
    """Return a logger under the application logger namespace."""
    if name == "talhagpt" or name.startswith("talhagpt."):
        return logging.getLogger(name)
    return logging.getLogger(f"talhagpt.{name}")
