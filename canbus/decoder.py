from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import cantools
import can


@dataclass
class DecodedFrame:
    arbitration_id: int
    data: bytes
    timestamp: float
    is_extended_id: bool
    message_name: Optional[str] = None
    signals: Optional[dict] = None
    decode_error: Optional[str] = None

    @property
    def id_str(self) -> str:
        width = 8 if self.is_extended_id else 3
        return f"{self.arbitration_id:0{width}X}"

    @property
    def data_hex(self) -> str:
        return self.data.hex(" ").upper()

    def __str__(self) -> str:
        base = f"[{self.timestamp:12.4f}] {self.id_str}  {self.data_hex:<24}"
        if self.message_name and self.signals:
            signals_str = "  ".join(f"{k}={v}" for k, v in self.signals.items())
            return f"{base}  {self.message_name}: {signals_str}"
        if self.decode_error:
            return f"{base}  ({self.decode_error})"
        return base


class CANDecoder:
    def __init__(self, dbc_path: Optional[Path] = None) -> None:
        self._db: Optional[cantools.database.Database] = None
        if dbc_path:
            self.load_dbc(dbc_path)

    def load_dbc(self, path: Path) -> None:
        self._db = cantools.database.load_file(str(path))

    @property
    def has_dbc(self) -> bool:
        return self._db is not None

    def decode(self, msg: can.Message) -> DecodedFrame:
        frame = DecodedFrame(
            arbitration_id=msg.arbitration_id,
            data=bytes(msg.data),
            timestamp=msg.timestamp,
            is_extended_id=msg.is_extended_id,
        )

        if self._db is None:
            return frame

        try:
            db_msg = self._db.get_message_by_frame_id(msg.arbitration_id)
            signals = db_msg.decode(msg.data, decode_choices=True)
            frame.message_name = db_msg.name
            frame.signals = {k: self._fmt_signal(v) for k, v in signals.items()}
        except KeyError:
            frame.decode_error = "unknown ID"
        except Exception as exc:  # cantools raises various errors on bad frames
            frame.decode_error = str(exc)

        return frame

    @staticmethod
    def _fmt_signal(value) -> str:
        if isinstance(value, float):
            return f"{value:.3g}"
        return str(value)
