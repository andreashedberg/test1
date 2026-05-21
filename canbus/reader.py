import time
from typing import Callable, Iterator, Optional
import can

from .profile import VehicleProfile
from .decoder import CANDecoder, DecodedFrame


class CANReader:
    """
    Wraps python-can Bus with decoding and filtering.
    Supports socketcan, slcan, pcan, kvaser, and virtual interfaces.
    """

    def __init__(self, profile: VehicleProfile) -> None:
        self._profile = profile
        self._decoder = CANDecoder(profile.dbc_path)
        self._bus: Optional[can.BusABC] = None

    def open(self) -> None:
        kwargs: dict = {
            "interface": self._profile.interface,
            "channel": self._profile.channel,
            "bitrate": self._profile.bitrate,
        }
        if self._profile.fd:
            kwargs["fd"] = True
            kwargs["data_bitrate"] = self._profile.data_bitrate

        self._bus = can.interface.Bus(**kwargs)

    def close(self) -> None:
        if self._bus:
            self._bus.shutdown()
            self._bus = None

    def __enter__(self) -> "CANReader":
        self.open()
        return self

    def __exit__(self, *_) -> None:
        self.close()

    def read_frames(
        self,
        duration: Optional[float] = None,
        count: Optional[int] = None,
        id_filter: Optional[set[int]] = None,
        on_frame: Optional[Callable[[DecodedFrame], None]] = None,
    ) -> Iterator[DecodedFrame]:
        """
        Yield decoded frames until duration (seconds) or count is reached.
        Pass id_filter to whitelist specific arbitration IDs.
        Pass on_frame callback for side-effects without consuming the iterator.
        """
        if self._bus is None:
            raise RuntimeError("Bus not open. Use open() or context manager.")

        start = time.monotonic()
        received = 0

        while True:
            if duration and (time.monotonic() - start) >= duration:
                break
            if count and received >= count:
                break

            # timeout=0.1 lets the loop check stop conditions frequently
            msg = self._bus.recv(timeout=0.1)
            if msg is None:
                continue
            if id_filter and msg.arbitration_id not in id_filter:
                continue

            frame = self._decoder.decode(msg)
            received += 1

            if on_frame:
                on_frame(frame)
            yield frame

    def send(self, arbitration_id: int, data: bytes, extended_id: bool = False) -> None:
        if self._bus is None:
            raise RuntimeError("Bus not open.")
        msg = can.Message(arbitration_id=arbitration_id, data=data, is_extended_id=extended_id)
        self._bus.send(msg)
