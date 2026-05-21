from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import yaml


SUPPORTED_INTERFACES = {"socketcan", "slcan", "pcan", "kvaser", "virtual", "udp_multicast"}

BRAND_DEFAULTS: dict[str, dict] = {
    "toyota":     {"bitrate": 500_000, "buses": ["HS-CAN", "LS-CAN"],   "ls_bitrate": 125_000},
    "volkswagen": {"bitrate": 500_000, "buses": ["PT-CAN", "Comfort"],  "ls_bitrate": 100_000},
    "audi":       {"bitrate": 500_000, "buses": ["PT-CAN", "Comfort"],  "ls_bitrate": 100_000},
    "ford":       {"bitrate": 500_000, "buses": ["HS-CAN", "MS-CAN"],   "ls_bitrate": 125_000},
    "gm":         {"bitrate": 500_000, "buses": ["HS-CAN", "SW-CAN"],   "ls_bitrate": 33_333},
    "bmw":        {"bitrate": 500_000, "buses": ["PT-CAN", "K-CAN"],    "ls_bitrate": 100_000},
    "mercedes":   {"bitrate": 500_000, "buses": ["CAN-C", "CAN-B"],     "ls_bitrate": 125_000},
    "honda":      {"bitrate": 500_000, "buses": ["HS-CAN", "MS-CAN"],   "ls_bitrate": 125_000},
    "generic":    {"bitrate": 500_000, "buses": ["CAN"],                "ls_bitrate": None},
}


@dataclass
class VehicleProfile:
    brand: str
    model: str
    year: Optional[int]
    interface: str
    channel: str
    bitrate: int
    dbc_path: Optional[Path]
    bus_name: str = "HS-CAN"
    fd: bool = False
    data_bitrate: int = 2_000_000

    @classmethod
    def from_yaml(cls, path: str | Path) -> "VehicleProfile":
        with open(path) as f:
            data = yaml.safe_load(f)
        return cls._from_dict(data)

    @classmethod
    def from_dict(cls, data: dict) -> "VehicleProfile":
        return cls._from_dict(data)

    @classmethod
    def _from_dict(cls, data: dict) -> "VehicleProfile":
        brand = data.get("brand", "generic").lower()
        defaults = BRAND_DEFAULTS.get(brand, BRAND_DEFAULTS["generic"])

        dbc_raw = data.get("dbc_path")
        dbc_path = Path(dbc_raw) if dbc_raw else None

        return cls(
            brand=brand,
            model=data.get("model", "unknown"),
            year=data.get("year"),
            interface=data.get("interface", "socketcan"),
            channel=data.get("channel", "can0"),
            bitrate=data.get("bitrate", defaults["bitrate"]),
            dbc_path=dbc_path,
            bus_name=data.get("bus_name", defaults["buses"][0]),
            fd=data.get("fd", False),
            data_bitrate=data.get("data_bitrate", 2_000_000),
        )

    @classmethod
    def builtin_brands(cls) -> list[str]:
        return sorted(BRAND_DEFAULTS.keys())

    def validate(self) -> None:
        if self.interface not in SUPPORTED_INTERFACES:
            raise ValueError(
                f"Unsupported interface '{self.interface}'. "
                f"Choose from: {', '.join(sorted(SUPPORTED_INTERFACES))}"
            )
        if self.dbc_path and not self.dbc_path.exists():
            raise FileNotFoundError(f"DBC file not found: {self.dbc_path}")

    def __str__(self) -> str:
        dbc = self.dbc_path.name if self.dbc_path else "none"
        return (
            f"{self.brand.title()} {self.model} ({self.year or '?'}) | "
            f"{self.interface}:{self.channel} @ {self.bitrate // 1000}kbps | "
            f"DBC: {dbc}"
        )
