"""The simulated ECU: sends engine data and answers UDS requests over CAN."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Optional, Sequence

import can
import cantools
import isotp

from .uds import DEFAULT_CHECK_ORDER, S3_TIMEOUT, UdsServer

DBC_PATH = Path(__file__).resolve().parent.parent / "dbc" / "engine.dbc"
REQUEST_ID = 0x7E0
RESPONSE_ID = 0x7E8
ISOTP_PARAMS = {"tx_padding": 0x00, "stmin": 0, "blocksize": 0}


class SimulatedEcu:
    """Use as a context manager so its threads always stop cleanly."""

    def __init__(
        self,
        channel: str,
        check_order: Sequence[str] = DEFAULT_CHECK_ORDER,
        cycle_time: float = 0.1,
        s3_timeout: float = S3_TIMEOUT,
    ) -> None:
        self.channel = channel
        self.cycle_time = cycle_time
        self.server = UdsServer(check_order, s3_timeout=s3_timeout)
        self.engine_rpm = 850.0
        self.coolant_temp = 90
        self._message = cantools.database.load_file(str(DBC_PATH)).get_message_by_name(
            "EngineData"
        )
        self._bus: Optional[can.BusABC] = None
        self._stack: Optional[isotp.CanStack] = None
        self._stop = threading.Event()
        self._threads = []

    @property
    def vehicle_speed(self) -> float:
        return self.server.vehicle_speed

    @vehicle_speed.setter
    def vehicle_speed(self, value: float) -> None:
        self.server.vehicle_speed = value

    def start(self) -> "SimulatedEcu":
        self._stop.clear()
        self._bus = can.Bus(interface="virtual", channel=self.channel)
        address = isotp.Address(
            isotp.AddressingMode.Normal_11bits, rxid=REQUEST_ID, txid=RESPONSE_ID
        )
        self._stack = isotp.CanStack(self._bus, address=address, params=ISOTP_PARAMS)
        self._stack.start()
        self._threads = [
            threading.Thread(target=self._send_engine_data, daemon=True),
            threading.Thread(target=self._serve_diagnostics, daemon=True),
        ]
        for thread in self._threads:
            thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=2)
        self._threads = []
        if self._stack is not None:
            self._stack.stop()
            self._stack = None
        if self._bus is not None:
            self._bus.shutdown()
            self._bus = None

    def __enter__(self) -> "SimulatedEcu":
        return self.start()

    def __exit__(self, *_exc) -> None:
        self.stop()

    def _send_engine_data(self) -> None:
        next_send = time.monotonic()
        while not self._stop.is_set():
            data = self._message.encode(
                {
                    "EngineRPM": self.engine_rpm,
                    "VehicleSpeed": self.vehicle_speed,
                    "CoolantTemp": self.coolant_temp,
                }
            )
            self._bus.send(
                can.Message(
                    arbitration_id=self._message.frame_id,
                    data=data,
                    is_extended_id=False,
                )
            )
            next_send += self.cycle_time
            self._stop.wait(max(0.0, next_send - time.monotonic()))

    def _serve_diagnostics(self) -> None:
        while not self._stop.is_set():
            request = self._stack.recv(block=True, timeout=0.02)
            if request is None:
                continue
            response = self.server.handle(bytes(request))
            if response is not None:
                self._stack.send(response)
