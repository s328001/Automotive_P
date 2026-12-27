import uuid

import can
import pytest

from ecu_sim import SimulatedEcu, UdsClient


@pytest.fixture
def channel():
    return f"test-{uuid.uuid4().hex}"


@pytest.fixture
def monitor(channel):
    """A passive CAN listener. It starts before the ECU so it sees every frame."""
    bus = can.Bus(interface="virtual", channel=channel)
    yield bus
    bus.shutdown()


@pytest.fixture
def ecu(channel):
    with SimulatedEcu(channel) as simulated_ecu:
        yield simulated_ecu


@pytest.fixture
def client(ecu, channel):
    with UdsClient(channel) as uds_client:
        yield uds_client
