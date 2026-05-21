import csv
import time
from pathlib import Path
from typing import Optional, TextIO

from .decoder import DecodedFrame


class CANLogger:
    """
    Writes decoded CAN frames to CSV. Each row: timestamp, id, dlc, data_hex,
    message_name, signals (JSON-like string).
    """

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._file: Optional[TextIO] = None
        self._writer: Optional[csv.DictWriter] = None
        self._count = 0

    FIELDS = ["timestamp", "id_hex", "dlc", "data_hex", "message_name", "signals"]

    def open(self) -> None:
        self._file = open(self._path, "w", newline="")
        self._writer = csv.DictWriter(self._file, fieldnames=self.FIELDS)
        self._writer.writeheader()

    def close(self) -> None:
        if self._file:
            self._file.flush()
            self._file.close()
            self._file = None

    def __enter__(self) -> "CANLogger":
        self.open()
        return self

    def __exit__(self, *_) -> None:
        self.close()

    def log(self, frame: DecodedFrame) -> None:
        if self._writer is None:
            raise RuntimeError("Logger not open.")
        signals_str = ""
        if frame.signals:
            signals_str = "; ".join(f"{k}={v}" for k, v in frame.signals.items())
        self._writer.writerow({
            "timestamp": f"{frame.timestamp:.6f}",
            "id_hex": frame.id_str,
            "dlc": len(frame.data),
            "data_hex": frame.data_hex,
            "message_name": frame.message_name or "",
            "signals": signals_str,
        })
        self._count += 1

    @property
    def count(self) -> int:
        return self._count

    @property
    def path(self) -> Path:
        return self._path
