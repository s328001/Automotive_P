"""python-can bus that talks to the C firmware over UDP on localhost.

It is the Python end of the "wire" described in firmware/hal/can_hal_pc.c.
Because it is a normal python-can bus, everything you already know works:
send(), recv(), send_periodic(), cantools decoding, and the pytest suite.

    from bench.udpcan import UdpCanBus
    bus = UdpCanBus()            # listens on 47002, sends to the ECU on 47001
    print(bus.recv(timeout=1.0))
"""

from __future__ import annotations

import select
import socket
import struct
import time
from typing import Optional, Tuple

import can

DEFAULT_BENCH_PORT = 47002
DEFAULT_ECU_PORT = 47001
HOST = "127.0.0.1"

# <: little-endian, I: CAN ID (bit 31 = extended), B: DLC, 3x: reserved, 8s: data
PACKET = struct.Struct("<IB3x8s")
EXTENDED_FLAG = 0x8000_0000


def pack(msg: can.Message) -> bytes:
    can_id = msg.arbitration_id | (EXTENDED_FLAG if msg.is_extended_id else 0)
    return PACKET.pack(can_id, msg.dlc, bytes(msg.data).ljust(8, b"\x00"))


def unpack(packet: bytes) -> can.Message:
    can_id, dlc, data = PACKET.unpack(packet)
    if dlc > 8:
        raise ValueError(f"DLC {dlc} is larger than 8")
    return can.Message(
        timestamp=time.time(),
        arbitration_id=can_id & ~EXTENDED_FLAG,
        is_extended_id=bool(can_id & EXTENDED_FLAG),
        dlc=dlc,
        data=data[:dlc],
        is_rx=True,
    )


class UdpCanBus(can.BusABC):
    """A two-node CAN link: this bench on one port, one ECU on the other."""

    def __init__(
        self,
        channel: str = "udpcan",
        listen_port: int = DEFAULT_BENCH_PORT,
        peer_port: int = DEFAULT_ECU_PORT,
        **kwargs,
    ) -> None:
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.bind((HOST, listen_port))
        self._peer = (HOST, peer_port)
        self.channel_info = f"udpcan {HOST}:{listen_port} <-> {peer_port}"
        super().__init__(channel=channel, **kwargs)

    def send(self, msg: can.Message, timeout: Optional[float] = None) -> None:
        self._sock.sendto(pack(msg), self._peer)

    def _recv_internal(
        self, timeout: Optional[float]
    ) -> Tuple[Optional[can.Message], bool]:
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            remaining = None if deadline is None else max(0.0, deadline - time.monotonic())
            ready, _, _ = select.select([self._sock], [], [], remaining)
            if not ready:
                return None, False
            packet = self._sock.recv(64)
            try:
                return unpack(packet), False
            except (struct.error, ValueError):
                continue  # drop malformed packets, like a CAN controller drops bad frames

    def shutdown(self) -> None:
        super().shutdown()
        self._sock.close()
