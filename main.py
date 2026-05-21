#!/usr/bin/env python3
"""
CAN bus reader CLI — supports multiple car brands via vehicle profiles.

Usage examples:
  python main.py --profile profiles/toyota_camry.yaml
  python main.py --brand volkswagen --interface socketcan --channel can0 --bitrate 500000
  python main.py --profile profiles/ford_focus.yaml --log capture.csv --duration 60
  python main.py --brand generic --interface virtual --channel test --count 100
"""
import argparse
import signal
import sys
import time
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich import print as rprint

from canbus import CANReader, CANDecoder, VehicleProfile, CANLogger
from canbus.decoder import DecodedFrame

console = Console()
_stop = False


def _handle_sigint(sig, frame):
    global _stop
    _stop = True


def build_profile_from_args(args) -> VehicleProfile:
    data = {
        "brand": args.brand,
        "model": args.model or "unknown",
        "year": args.year,
        "interface": args.interface,
        "channel": args.channel,
        "fd": args.fd,
    }
    if args.bitrate:
        data["bitrate"] = args.bitrate
    if args.dbc:
        data["dbc_path"] = args.dbc
    return VehicleProfile.from_dict(data)


def print_frame(frame: DecodedFrame, show_raw: bool) -> None:
    if frame.message_name and frame.signals:
        signals_str = "  ".join(
            f"[cyan]{k}[/cyan]=[yellow]{v}[/yellow]" for k, v in frame.signals.items()
        )
        console.print(
            f"[dim]{frame.timestamp:12.4f}[/dim]  "
            f"[bold green]{frame.id_str}[/bold green]  "
            f"[dim]{frame.data_hex:<23}[/dim]  "
            f"[bold]{frame.message_name}[/bold]: {signals_str}"
        )
    else:
        extra = f"  [dim italic]{frame.decode_error}[/dim italic]" if frame.decode_error else ""
        console.print(
            f"[dim]{frame.timestamp:12.4f}[/dim]  "
            f"[bold green]{frame.id_str}[/bold green]  "
            f"{frame.data_hex}{extra}"
        )


def cmd_read(args) -> int:
    if args.profile:
        profile = VehicleProfile.from_yaml(args.profile)
    else:
        profile = build_profile_from_args(args)

    try:
        profile.validate()
    except (ValueError, FileNotFoundError) as exc:
        console.print(f"[red]Profile error:[/red] {exc}")
        return 1

    id_filter: set[int] | None = None
    if args.filter:
        id_filter = {int(x, 16) for x in args.filter.split(",")}

    logger: CANLogger | None = None
    if args.log:
        logger = CANLogger(args.log)
        logger.open()

    console.print(f"\n[bold]Vehicle:[/bold] {profile}")
    if profile.dbc_path:
        console.print(f"[bold]DBC:[/bold] {profile.dbc_path}")
    if id_filter:
        console.print(f"[bold]Filter:[/bold] {', '.join(f'0x{i:X}' for i in id_filter)}")
    console.rule("Reading frames — Ctrl+C to stop")

    signal.signal(signal.SIGINT, _handle_sigint)
    count = 0

    try:
        with CANReader(profile) as reader:
            for frame in reader.read_frames(
                duration=args.duration,
                count=args.count,
                id_filter=id_filter,
            ):
                if _stop:
                    break
                print_frame(frame, show_raw=True)
                if logger:
                    logger.log(frame)
                count += 1
    except Exception as exc:
        console.print(f"[red]Error:[/red] {exc}")
        return 1
    finally:
        if logger:
            logger.close()
            console.print(f"\n[green]Logged {logger.count} frames →[/green] {logger.path}")

    console.rule(f"Done — {count} frames received")
    return 0


def cmd_brands(_args) -> int:
    table = Table(title="Known brand defaults", show_lines=True)
    table.add_column("Brand", style="bold")
    table.add_column("HS bitrate")
    table.add_column("LS bitrate")
    table.add_column("Bus names")

    from canbus.profile import BRAND_DEFAULTS
    for brand, cfg in sorted(BRAND_DEFAULTS.items()):
        ls = f"{cfg['ls_bitrate'] // 1000}kbps" if cfg["ls_bitrate"] else "—"
        table.add_row(
            brand.title(),
            f"{cfg['bitrate'] // 1000}kbps",
            ls,
            ", ".join(cfg["buses"]),
        )
    console.print(table)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="CAN bus reader for multiple car brands",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="cmd")

    # --- read subcommand ---
    p_read = sub.add_parser("read", help="Capture and decode CAN frames")
    src = p_read.add_mutually_exclusive_group()
    src.add_argument("--profile", metavar="FILE", help="Path to vehicle YAML profile")
    src.add_argument("--brand", default="generic",
                     help="Car brand key (toyota, vw, ford, …). Used when no --profile given.")

    p_read.add_argument("--model", help="Model name (informational)")
    p_read.add_argument("--year", type=int)
    p_read.add_argument("--interface", default="socketcan",
                        choices=["socketcan", "slcan", "pcan", "kvaser", "virtual", "udp_multicast"])
    p_read.add_argument("--channel", default="can0")
    p_read.add_argument("--bitrate", type=int, help="Override bitrate (bps)")
    p_read.add_argument("--dbc", metavar="FILE", help="Path to .dbc file for signal decoding")
    p_read.add_argument("--fd", action="store_true", help="Enable CAN FD mode")
    p_read.add_argument("--duration", type=float, metavar="SEC",
                        help="Stop after N seconds")
    p_read.add_argument("--count", type=int, metavar="N",
                        help="Stop after N frames")
    p_read.add_argument("--filter", metavar="IDS",
                        help="Comma-separated hex IDs to capture, e.g. 0x7DF,0x123")
    p_read.add_argument("--log", metavar="FILE", help="Write frames to CSV file")

    # --- brands subcommand ---
    sub.add_parser("brands", help="List known brand defaults")

    args = parser.parse_args()

    if args.cmd == "read":
        return cmd_read(args)
    elif args.cmd == "brands":
        return cmd_brands(args)
    else:
        parser.print_help()
        return 0


if __name__ == "__main__":
    sys.exit(main())
