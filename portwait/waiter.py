"""Core waiting logic for the portwait CLI."""

from __future__ import annotations

import json
import socket
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterator


class TargetError(ValueError):
    """Raised when a host:port target cannot be parsed."""


@dataclass(frozen=True)
class Attempt:
    number: int
    elapsed: float
    delay: float
    connected: bool
    error: str | None = None


@dataclass
class WaitResult:
    target: tuple[str, int]
    connected: bool
    attempts: list[Attempt] = field(default_factory=list)
    elapsed: float = 0.0

    def as_dict(self) -> dict:
        return {
            "host": self.target[0],
            "port": self.target[1],
            "connected": self.connected,
            "elapsed": round(self.elapsed, 3),
            "attempts": [
                {
                    "number": item.number,
                    "elapsed": round(item.elapsed, 3),
                    "delay": round(item.delay, 3),
                    "connected": item.connected,
                    "error": item.error,
                }
                for item in self.attempts
            ],
        }


def parse_target(value: str) -> tuple[str, int]:
    text = value.strip()
    if not text:
        raise TargetError("target is empty")
    if text.startswith("["):
        end = text.find("]")
        if end == -1 or end + 1 >= len(text) or text[end + 1] != ":":
            raise TargetError(f"bad bracketed target: {value!r}")
        host, port_text = text[1:end], text[end + 2 :]
    else:
        host, sep, port_text = text.rpartition(":")
        if not sep:
            raise TargetError(f"missing port in target: {value!r}")
    if not host:
        host = "127.0.0.1"
    try:
        port = int(port_text, 10)
    except ValueError as exc:
        raise TargetError(f"port is not a number: {port_text!r}") from exc
    if not 1 <= port <= 65535:
        raise TargetError(f"port out of range: {port}")
    return host, port


def backoff_delays(
    interval: float,
    factor: float = 1.6,
    max_interval: float = 5.0,
    limit: int = 500,
) -> Iterator[float]:
    if interval <= 0:
        raise ValueError("interval must be positive")
    if factor < 1.0:
        raise ValueError("factor must be at least 1.0")
    if max_interval < interval:
        raise ValueError("max interval must not be below interval")
    delay = interval
    for _ in range(limit):
        yield round(min(delay, max_interval), 4)
        delay = min(delay * factor, max_interval)


def tcp_probe(host: str, port: int, timeout: float) -> tuple[bool, str | None]:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True, None
    except OSError as exc:
        return False, exc.__class__.__name__


def append_log(path: Path, result: WaitResult) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(result.as_dict(), sort_keys=True) + "\n")


def wait_for_port(
    host: str,
    port: int,
    timeout: float = 30.0,
    interval: float = 0.5,
    max_interval: float = 5.0,
    factor: float = 1.6,
    probe: Callable[[str, int, float], tuple[bool, str | None]] = tcp_probe,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    log_path: Path | None = None,
) -> WaitResult:
    if timeout <= 0:
        raise ValueError("timeout must be positive")
    started = clock()
    result = WaitResult(target=(host, port), connected=False)
    delays = backoff_delays(interval, factor, max_interval)
    number = 0
    while True:
        number += 1
        remaining = timeout - (clock() - started)
        if remaining <= 0:
            result.elapsed = clock() - started
            break
        probe_timeout = min(remaining, max(interval, 1.0))
        ok, error = probe(host, port, probe_timeout)
        elapsed = clock() - started
        delay = next(delays)
        result.attempts.append(
            Attempt(
                number=number,
                elapsed=elapsed,
                delay=delay,
                connected=ok,
                error=error,
            )
        )
        if ok:
            result.connected = True
            result.elapsed = elapsed
            break
        if elapsed + delay >= timeout:
            result.elapsed = elapsed
            break
        sleep(delay)
        result.elapsed = clock() - started
    if log_path is not None:
        append_log(log_path, result)
    return result
