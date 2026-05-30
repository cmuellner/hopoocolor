# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

"""Protocol command functions.  Each returns raw bytes or parsed primitives."""

import struct

import serial

from ._exceptions import ProtocolError
from ._transport import read_exact, send_recv, write_command

_PFX = 0x8C
_IDENTIFY_RESPONSE_LEN = 16
_DEVICE_STATUS_RESPONSE_LEN = 9
_INTEGRATION_HEADER_LEN = 7
_MEASUREMENT_HEADER_LEN = 4
_MEASUREMENT_PAYLOAD_LEN = 2996
_MEASUREMENT_RECORD_LEN = _MEASUREMENT_HEADER_LEN + _MEASUREMENT_PAYLOAD_LEN
_ACK_RESPONSE_LEN = 2
_CAL_PARAMS_RESPONSE_LEN = 33
_MODE_STATUS_SHORT_LEN = 2
_MODE_STATUS_EXTENDED_LEN = 14
_FOLLOWUP_BLOCK_LEN = 802

# Device status command variants used by the session workflow.
_STATUS_IDLE = bytes([_PFX, 0x03, 0x00, 0x00, 0x00, 0x00, 0x33, 0x31])
_STATUS_READY_FOR_MEASUREMENT = bytes([_PFX, 0x03, 0x00, 0x01, 0x00, 0x00, 0x00, 0x33, 0x31])


def _hex(data: bytes) -> str:
    return data.hex() if data else "<empty>"


def _require_response(
    cmd_name: str, resp: bytes, echo: bytes, expected_len: int | None = None
) -> None:
    if expected_len is not None and len(resp) != expected_len:
        raise ProtocolError(
            f"{cmd_name}: expected {expected_len} bytes, got {len(resp)} bytes ({_hex(resp)})"
        )
    if len(resp) < len(echo) or resp[: len(echo)] != echo:
        raise ProtocolError(f"{cmd_name}: bad echo ({_hex(resp)})")


def identify(s: serial.Serial) -> tuple[str, int]:
    """Send 8c00; return (model_string, serial_number)."""
    cmd = bytes([_PFX, 0x00])
    resp = send_recv(s, cmd, n=_IDENTIFY_RESPONSE_LEN)
    _require_response("8c00", resp, cmd, expected_len=_IDENTIFY_RESPONSE_LEN)
    model = resp[2:12].split(b"\x00")[0].decode("ascii", errors="replace")
    serial_no = struct.unpack_from("<I", resp, 12)[0]
    return model, serial_no


def read_device_status(
    s: serial.Serial,
    *,
    ready_for_measurement: bool = False,
    timeout: float = 2.0,
) -> bytes:
    """Read the device status/readiness block.

    Device sessions use the idle variant while waiting for user input and the
    ready-for-measurement variant immediately before fetching the measurement
    record. The payload contents are not parsed yet, so callers keep using this
    as a sequencing command rather than a source of measurement data.
    """
    cmd = _STATUS_READY_FOR_MEASUREMENT if ready_for_measurement else _STATUS_IDLE
    resp = send_recv(s, cmd, n=_DEVICE_STATUS_RESPONSE_LEN, timeout=timeout)
    _require_response("8c03", resp, cmd[:2], expected_len=_DEVICE_STATUS_RESPONSE_LEN)
    return resp


def integration_time(s: serial.Serial) -> tuple[int, int, bytes]:
    """Send 8c05; drain all response bytes (including ADC streaming frames).

    Returns (integration_us, flag_byte, raw_extra) where raw_extra holds any
    6-byte ADC progress frames that followed the 7-byte header.
    """
    cmd = bytes([_PFX, 0x05])
    raw = send_recv(s, cmd)
    if len(raw) < _INTEGRATION_HEADER_LEN:
        raise ProtocolError(f"8c05: short response ({len(raw)} bytes, {_hex(raw)})")
    _require_response("8c05", raw, cmd)
    int_us = struct.unpack_from("<I", raw, 2)[0]
    flag = raw[6]
    extra = raw[7:]
    return int_us, flag, extra


def fetch_measurement_record(s: serial.Serial) -> bytes:
    """Request and read the main 3000-byte measurement record."""
    cmd = bytes([_PFX, 0x13])
    write_command(s, cmd)
    hdr = read_exact(s, _MEASUREMENT_HEADER_LEN, timeout=10.0)
    if len(hdr) != _MEASUREMENT_HEADER_LEN:
        raise ProtocolError(
            f"measurement record (8c13): short header ({len(hdr)} bytes, {_hex(hdr)})"
        )
    _require_response("measurement record (8c13)", hdr, cmd)
    payload_len = struct.unpack(">H", hdr[2:4])[0]
    if payload_len != _MEASUREMENT_PAYLOAD_LEN:
        raise ProtocolError(f"measurement record (8c13): unexpected payload length {payload_len}")
    payload = read_exact(s, payload_len, timeout=10.0)
    if len(payload) != payload_len:
        raise ProtocolError(
            f"measurement record (8c13): expected {payload_len} payload bytes, got {len(payload)}"
        )
    data = hdr + payload
    if len(data) != _MEASUREMENT_RECORD_LEN:
        raise ProtocolError(
            f"measurement record (8c13): expected {_MEASUREMENT_RECORD_LEN} bytes, got {len(data)}"
        )
    return data


def ack(s: serial.Serial) -> None:
    """Send 8c25 acknowledgement."""
    cmd = bytes([_PFX, 0x25])
    resp = send_recv(s, cmd, n=_ACK_RESPONSE_LEN)
    _require_response("8c25", resp, cmd, expected_len=_ACK_RESPONSE_LEN)


def cal_params(s: serial.Serial) -> bytes:
    """Send 8c2a; return 33-byte calibration parameter block."""
    cmd = bytes([_PFX, 0x2A])
    resp = send_recv(s, cmd, n=_CAL_PARAMS_RESPONSE_LEN)
    _require_response("8c2a", resp, cmd, expected_len=_CAL_PARAMS_RESPONSE_LEN)
    return resp


def mode_status(s: serial.Serial, value: int = 1) -> bytes:
    """Enter the known measurement-mode status exchange."""
    if value != 1:
        raise ValueError("only 8c0e value 1 is supported")
    cmd = bytes([_PFX, 0x0E, value])
    resp = send_recv(s, cmd, timeout=0.5)
    if len(resp) not in (_MODE_STATUS_SHORT_LEN, _MODE_STATUS_EXTENDED_LEN):
        raise ProtocolError(
            "8c0e: expected "
            f"{_MODE_STATUS_SHORT_LEN} or {_MODE_STATUS_EXTENDED_LEN} bytes, "
            f"got {len(resp)} bytes ({_hex(resp)})"
        )
    _require_response("8c0e", resp, cmd[:2])
    return resp


def read_followup_block(s: serial.Serial) -> bytes:
    """Read the 802-byte follow-up block sent after measurement records."""
    cmd = bytes([_PFX, 0x3A])
    resp = send_recv(s, cmd, n=_FOLLOWUP_BLOCK_LEN, timeout=5.0)
    _require_response("8c3a", resp, cmd, expected_len=_FOLLOWUP_BLOCK_LEN)
    return resp
