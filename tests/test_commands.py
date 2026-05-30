# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

import unittest
from unittest.mock import patch

from hopoocolor._commands import ack, fetch_measurement_record, identify, mode_status
from hopoocolor._exceptions import ProtocolError


class FakeSerial:
    pass


class CommandTest(unittest.TestCase):
    def test_identify_parses_model_and_serial(self) -> None:
        response = b"\x8c\x00HPCS-310P\x00" + (334744219).to_bytes(4, "little")
        serial_port = FakeSerial()

        with patch("hopoocolor._commands.send_recv", return_value=response) as send_recv:
            model, serial = identify(serial_port)

        send_recv.assert_called_once_with(serial_port, b"\x8c\x00", n=16)
        self.assertEqual(model, "HPCS-310P")
        self.assertEqual(serial, 334744219)

    def test_identify_rejects_bad_echo(self) -> None:
        with patch("hopoocolor._commands.send_recv", return_value=b"\x8d\x00" + b"\x00" * 14):
            with self.assertRaisesRegex(ProtocolError, "bad echo"):
                identify(FakeSerial())

    def test_fetch_measurement_record_rejects_unexpected_payload_length(self) -> None:
        serial = FakeSerial()

        with (
            patch("hopoocolor._commands.write_command"),
            patch("hopoocolor._commands.read_exact", return_value=b"\x8c\x13\x00\x01"),
        ):
            with self.assertRaisesRegex(ProtocolError, "unexpected payload length"):
                fetch_measurement_record(serial)

    def test_ack_rejects_short_response(self) -> None:
        with patch("hopoocolor._commands.send_recv", return_value=b""):
            with self.assertRaisesRegex(ProtocolError, "expected 2 bytes"):
                ack(FakeSerial())

    def test_mode_status_rejects_unknown_values(self) -> None:
        with self.assertRaisesRegex(ValueError, "only 8c0e value 1"):
            mode_status(FakeSerial(), value=2)


if __name__ == "__main__":
    unittest.main()
