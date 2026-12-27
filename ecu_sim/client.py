"""A small diagnostic tester that sends raw UDS requests over CAN.

It sends raw bytes on purpose, because the tests need to send broken requests
that a normal diagnostic library would refuse to build.
"""

from __future__ import annotations

from typing import Optional

import can
import isotp

from .ecu import ISOTP_PARAMS, REQUEST_ID, RESPONSE_ID


class UdsClient:
    def __init__(self, channel: str) -> None:
        self.channel = channel
        self._bus: Optional[can.BusABC] = None
        self._stack: Optional[isotp.CanStack] = None

    def start(self) -> "UdsClient":
        self._bus = can.Bus(interface="virtual", channel=self.channel)
        address = isotp.Address(
            isotp.AddressingMode.Normal_11bits, rxid=RESPONSE_ID, txid=REQUEST_ID
        )
        self._stack = isotp.CanStack(self._bus, address=address, params=ISOTP_PARAMS)
        self._stack.start()
        return self

    def stop(self) -> None:
        if self._stack is not None:
            self._stack.stop()
            self._stack = None
        if self._bus is not None:
            self._bus.shutdown()
            self._bus = None

    def __enter__(self) -> "UdsClient":
        return self.start()

    def __exit__(self, *_exc) -> None:
        self.stop()

    def request(self, payload: bytes, timeout: float = 1.0) -> Optional[bytes]:
        """Send a request and return the response, or None on timeout."""
        self._stack.send(bytes(payload))
        response = self._stack.recv(block=True, timeout=timeout)
        return bytes(response) if response is not None else None
