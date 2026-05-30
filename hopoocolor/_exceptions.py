# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

"""Public exception types for hopoocolor."""


class HopooColorError(Exception):
    """Base class for library-specific errors."""


class DeviceNotFoundError(HopooColorError):
    """Raised when no matching USB serial device appears in time."""


class ProtocolError(HopooColorError):
    """Raised when a device response does not match the expected protocol."""


class MeasurementError(HopooColorError):
    """Raised when a measurement transaction completes with unusable data."""


class AutoExposureError(HopooColorError):
    """Raised when the device-managed exposure sequence does not settle."""
