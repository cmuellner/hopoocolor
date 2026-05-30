# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

import unittest

from hopoocolor._transport import read_exact, read_until_silence, send_recv, write_command


class FakeSerial:
    def __init__(self, chunks: list[bytes] | None = None) -> None:
        self.timeout = 9.0
        self.chunks = list(chunks or [])
        self.writes: list[bytes] = []
        self.reset_count = 0
        self.flush_count = 0

    def reset_input_buffer(self) -> None:
        self.reset_count += 1

    def write(self, data: bytes) -> None:
        self.writes.append(data)

    def flush(self) -> None:
        self.flush_count += 1

    def read(self, _size: int) -> bytes:
        if not self.chunks:
            return b""
        return self.chunks.pop(0)


class TransportTest(unittest.TestCase):
    def test_write_command_resets_input_and_flushes(self) -> None:
        serial = FakeSerial()

        write_command(serial, b"\x8c\x00")

        self.assertEqual(serial.reset_count, 1)
        self.assertEqual(serial.writes, [b"\x8c\x00"])
        self.assertEqual(serial.flush_count, 1)

    def test_read_exact_restores_previous_timeout(self) -> None:
        serial = FakeSerial([b"abc"])

        self.assertEqual(read_exact(serial, 3, timeout=1.5), b"abc")

        self.assertEqual(serial.timeout, 9.0)

    def test_read_until_silence_restores_previous_timeout(self) -> None:
        serial = FakeSerial([b"ab", b"cd", b""])

        self.assertEqual(read_until_silence(serial, timeout=0.1), b"abcd")

        self.assertEqual(serial.timeout, 9.0)

    def test_send_recv_reads_exact_response_when_length_is_known(self) -> None:
        serial = FakeSerial([b"\x8c\x00response"])

        response = send_recv(serial, b"\x8c\x00", n=10)

        self.assertEqual(response, b"\x8c\x00response")
        self.assertEqual(serial.writes, [b"\x8c\x00"])


if __name__ == "__main__":
    unittest.main()
