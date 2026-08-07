"""Command line entry point for portwait."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .waiter import TargetError, parse_target, wait_for_port

EXIT_OK = 0
EXIT_TIMEOUT = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="portwait",
        description="Wait until a TCP port accepts connections.",
    )
    parser.add_argument("target", help="host:port, for example db.local:5432")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--interval", type=float, default=0.5)
    parser.add_argument("--max-interval", type=float, default=5.0)
    parser.add_argument("--factor", type=float, default=1.6)
    parser.add_argument("--json", action="store_true", dest="as_json")
    parser.add_argument("--log", type=Path, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        host, port = parse_target(args.target)
    except TargetError as exc:
        print(f"portwait: {exc}", file=sys.stderr)
        return EXIT_USAGE
    try:
        result = wait_for_port(
            host,
            port,
            timeout=args.timeout,
            interval=args.interval,
            max_interval=args.max_interval,
            factor=args.factor,
            log_path=args.log,
        )
    except ValueError as exc:
        print(f"portwait: {exc}", file=sys.stderr)
        return EXIT_USAGE
    if args.as_json:
        print(json.dumps(result.as_dict(), indent=2))
    else:
        state = "open" if result.connected else "closed"
        print(
            f"{host}:{port} {state} after {result.elapsed:.2f}s "
            f"({len(result.attempts)} probes)"
        )
    return EXIT_OK if result.connected else EXIT_TIMEOUT


if __name__ == "__main__":
    raise SystemExit(main())
