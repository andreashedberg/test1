import csv
import time
from pathlib import Path

from canbus.decoder import DecodedFrame
from canbus.logger import CANLogger


def _frame(arb_id=0x100, data=b"\x01\x02", ts=1.0, name=None, signals=None):
    return DecodedFrame(
        arbitration_id=arb_id,
        data=data,
        timestamp=ts,
        is_extended_id=False,
        message_name=name,
        signals=signals,
    )


def test_logger_writes_csv(tmp_path):
    path = tmp_path / "test.csv"
    with CANLogger(path) as logger:
        logger.log(_frame(0x100, b"\xDE\xAD", 1.5))
        logger.log(_frame(0x200, b"\x01\x02\x03", 2.0, "Msg", {"Speed": "50"}))

    assert logger.count == 2
    rows = list(csv.DictReader(open(path)))
    assert len(rows) == 2
    assert rows[0]["id_hex"] == "100"
    assert rows[0]["data_hex"] == "DE AD"
    assert rows[1]["message_name"] == "Msg"
    assert "Speed=50" in rows[1]["signals"]


def test_logger_count(tmp_path):
    path = tmp_path / "count.csv"
    with CANLogger(path) as logger:
        for i in range(10):
            logger.log(_frame())
    assert logger.count == 10
