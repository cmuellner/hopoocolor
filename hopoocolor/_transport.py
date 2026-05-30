# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

"""Low-level serial transport: port detection, open, send/recv."""

import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol, cast

import serial
import serial.tools.list_ports

_BAUD = 115200
_USB_VID = 0x0483
_USB_PID = 0x5741
_PORT_OPEN_SETTLE_S = 0.1
_READ_CHUNK_SIZE = 4096


class SerialPort(Protocol):
    timeout: float | None
    dtr: bool
    rts: bool

    def reset_input_buffer(self) -> None: ...

    def write(self, data: bytes) -> int | None: ...

    def flush(self) -> None: ...

    def read(self, size: int) -> bytes: ...

    def close(self) -> None: ...


def find_port() -> str | None:
    """Return the first serial port matching the device's USB VID/PID, or None."""
    for info in serial.tools.list_ports.comports():
        if info.vid == _USB_VID and info.pid == _USB_PID:
            return str(info.device)
    return None


def open_port(port: str) -> SerialPort:
    s = serial.Serial(
        port,
        baudrate=_BAUD,
        bytesize=8,
        parity="N",
        stopbits=1,
        timeout=2.0,
    )
    # The device must see an active host serial session shortly after USB
    # enumeration, otherwise later command reads will fail with USB timeouts.
    s.dtr = True
    s.rts = True
    time.sleep(_PORT_OPEN_SETTLE_S)
    s.reset_input_buffer()
    return cast(SerialPort, s)


def write_command(s: SerialPort, cmd: bytes) -> None:
    """Start a new command transaction."""
    s.reset_input_buffer()
    s.write(cmd)
    s.flush()


@contextmanager
def _temporary_timeout(s: SerialPort, timeout: float) -> Iterator[None]:
    previous_timeout = s.timeout
    s.timeout = timeout
    try:
        yield
    finally:
        s.timeout = previous_timeout


def read_exact(s: SerialPort, n: int, timeout: float = 2.0) -> bytes:
    """Read up to n bytes without disturbing already buffered data."""
    with _temporary_timeout(s, timeout):
        return s.read(n)


def read_until_silence(s: SerialPort, timeout: float = 0.3) -> bytes:
    """Read chunks until the device is silent for one timeout interval."""
    with _temporary_timeout(s, timeout):
        chunks: list[bytes] = []
        while True:
            chunk = s.read(_READ_CHUNK_SIZE)
            if not chunk:
                break
            chunks.append(chunk)
        return b"".join(chunks)


def send_recv(s: SerialPort, cmd: bytes, n: int | None = None, timeout: float = 2.0) -> bytes:
    """Send cmd, then read exactly n bytes (if given) or read until silence."""
    write_command(s, cmd)
    if n is not None:
        return read_exact(s, n, timeout)
    return read_until_silence(s)
