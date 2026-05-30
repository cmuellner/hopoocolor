# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

"""Python access to Hopoocolor spectroradiometers."""

from ._exceptions import (
    AutoExposureError,
    DeviceNotFoundError,
    HopooColorError,
    MeasurementError,
    ProtocolError,
)
from ._parser import Measurement
from ._version import __version__
from .device import HopooDevice, connect

__all__ = [
    "AutoExposureError",
    "DeviceNotFoundError",
    "HopooColorError",
    "HopooDevice",
    "Measurement",
    "MeasurementError",
    "ProtocolError",
    "__version__",
    "connect",
]
