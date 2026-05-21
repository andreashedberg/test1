import pytest
from canbus.profile import VehicleProfile, BRAND_DEFAULTS


def test_from_dict_defaults():
    p = VehicleProfile.from_dict({"brand": "toyota", "interface": "virtual", "channel": "test"})
    assert p.brand == "toyota"
    assert p.bitrate == 500_000
    assert p.bus_name == "HS-CAN"


def test_from_dict_override_bitrate():
    p = VehicleProfile.from_dict({
        "brand": "generic", "interface": "virtual", "channel": "test", "bitrate": 250_000
    })
    assert p.bitrate == 250_000


def test_unknown_brand_falls_back_to_generic():
    p = VehicleProfile.from_dict({"brand": "lada", "interface": "virtual", "channel": "test"})
    assert p.bitrate == BRAND_DEFAULTS["generic"]["bitrate"]


def test_validate_bad_interface():
    p = VehicleProfile.from_dict({"brand": "generic", "interface": "banana", "channel": "test"})
    with pytest.raises(ValueError, match="Unsupported interface"):
        p.validate()


def test_validate_missing_dbc(tmp_path):
    p = VehicleProfile.from_dict({
        "brand": "generic", "interface": "virtual", "channel": "test",
        "dbc_path": str(tmp_path / "nonexistent.dbc"),
    })
    with pytest.raises(FileNotFoundError):
        p.validate()


def test_builtin_brands():
    brands = VehicleProfile.builtin_brands()
    assert "toyota" in brands
    assert "volkswagen" in brands
