"""The UDP CAN link carries frames exactly, in both directions."""

import can
import pytest

from bench.udpcan import UdpCanBus, pack, unpack


@pytest.fixture
def link():
    # Two buses with swapped ports stand in for "bench" and "ECU".
    bench = UdpCanBus(listen_port=47102, peer_port=47101)
    ecu = UdpCanBus(listen_port=47101, peer_port=47102)
    yield bench, ecu
    bench.shutdown()
    ecu.shutdown()


@pytest.mark.req("REQ-LINK-01")
@pytest.mark.parametrize(
    "msg",
    [
        can.Message(arbitration_id=0x100, is_extended_id=False, data=[0x11, 0x22, 0x33]),
        can.Message(arbitration_id=0x7FF, is_extended_id=False, data=list(range(8))),
        can.Message(arbitration_id=0x18DAF110, is_extended_id=True, data=[0x02, 0x10, 0x03]),
        can.Message(arbitration_id=0x123, is_extended_id=False, data=[]),
    ],
)
def test_frame_round_trip(link, msg):
    bench, ecu = link
    bench.send(msg)
    got = ecu.recv(timeout=1.0)
    assert got is not None
    assert got.arbitration_id == msg.arbitration_id
    assert got.is_extended_id == msg.is_extended_id
    assert got.dlc == msg.dlc
    assert bytes(got.data) == bytes(msg.data)


@pytest.mark.req("REQ-LINK-02")
def test_packet_is_16_bytes_little_endian():
    packet = pack(can.Message(arbitration_id=0x123, is_extended_id=False, data=[0xAB]))
    assert packet == bytes([0x23, 0x01, 0x00, 0x00, 1, 0, 0, 0, 0xAB, 0, 0, 0, 0, 0, 0, 0])
    assert unpack(packet).arbitration_id == 0x123


@pytest.mark.req("REQ-LINK-03")
def test_recv_times_out_when_nothing_is_sent(link):
    bench, _ = link
    assert bench.recv(timeout=0.05) is None
