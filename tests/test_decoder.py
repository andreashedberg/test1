from pathlib import Path
import time
import can
import pytest

from canbus.decoder import CANDecoder, DecodedFrame

DBC_PATH = Path(__file__).parent.parent / "dbc" / "example.dbc"


def _make_msg(arb_id: int, data: bytes, extended: bool = False) -> can.Message:
    return can.Message(
        arbitration_id=arb_id,
        data=data,
        is_extended_id=extended,
        timestamp=time.time(),
    )


def test_decode_no_dbc():
    dec = CANDecoder()
    msg = _make_msg(0x100, bytes([0x01, 0x02, 0x03]))
    frame = dec.decode(msg)
    assert frame.arbitration_id == 0x100
    assert frame.message_name is None
    assert frame.signals is None


def test_decode_known_message():
    dec = CANDecoder(DBC_PATH)
    # EngineRPM=2000 rpm: raw = 2000/0.25 = 8000 = 0x1F40, little-endian bytes 0-1
    data = (8000).to_bytes(2, "little") + bytes([80, 0x58, 0x00, 0x00, 0x00, 0x00])
    msg = _make_msg(1, data[:8])
    frame = dec.decode(msg)
    assert frame.message_name == "EngineStatus"
    assert "EngineRPM" in frame.signals


def test_decode_unknown_id():
    dec = CANDecoder(DBC_PATH)
    msg = _make_msg(0xABC, bytes(8))
    frame = dec.decode(msg)
    assert frame.decode_error == "unknown ID"


def test_id_str_standard():
    frame = DecodedFrame(0x7DF, b"", 0.0, False)
    assert frame.id_str == "7DF"


def test_id_str_extended():
    frame = DecodedFrame(0x18DB33F1, b"", 0.0, True)
    assert frame.id_str == "18DB33F1"


def test_data_hex():
    frame = DecodedFrame(0x100, bytes([0xDE, 0xAD, 0xBE, 0xEF]), 0.0, False)
    assert frame.data_hex == "DE AD BE EF"
