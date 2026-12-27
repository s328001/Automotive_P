import time

import cantools
import pytest

from ecu_sim import SimulatedEcu
from ecu_sim.ecu import DBC_PATH

ENGINE_DATA_ID = 0x100
CYCLE_TIME = 0.1
AVERAGE_TOLERANCE = 0.02
MAX_SINGLE_GAP = 0.25  # Generous because desktop and CI timers are not real-time.


def engine_frames(bus, count, timeout=2.0):
    frames = []
    deadline = time.monotonic() + timeout
    while len(frames) < count and time.monotonic() < deadline:
        frame = bus.recv(timeout=0.3)
        if frame is not None and frame.arbitration_id == ENGINE_DATA_ID:
            frames.append(frame)
    return frames


def decode(frame):
    return cantools.database.load_file(str(DBC_PATH)).decode_message(
        frame.arbitration_id, frame.data
    )


@pytest.mark.req("REQ-CAN-01")
def test_engine_data_arrives_within_200ms_of_start(monitor, channel):
    with SimulatedEcu(channel):
        assert monitor.recv(timeout=0.2) is not None


@pytest.mark.req("REQ-CAN-02")
def test_engine_data_cycle_time(monitor, channel):
    with SimulatedEcu(channel):
        frames = engine_frames(monitor, 11)
    assert len(frames) == 11
    gaps = [b.timestamp - a.timestamp for a, b in zip(frames, frames[1:])]
    assert sum(gaps) / len(gaps) == pytest.approx(CYCLE_TIME, abs=AVERAGE_TOLERANCE)
    assert max(gaps) < MAX_SINGLE_GAP


@pytest.mark.req("REQ-CAN-03")
def test_engine_data_has_8_bytes(monitor, channel):
    with SimulatedEcu(channel):
        frame = engine_frames(monitor, 1)[0]
    assert frame.dlc == 8


@pytest.mark.req("REQ-CAN-04")
@pytest.mark.parametrize("speed", [0.0, 72.5, 120.25, 250.0])
def test_vehicle_speed_signal(monitor, channel, speed):
    with SimulatedEcu(channel) as ecu:
        ecu.vehicle_speed = speed
        time.sleep(0.15)
        while monitor.recv(timeout=0) is not None:
            pass
        frame = engine_frames(monitor, 1)[0]
    assert decode(frame)["VehicleSpeed"] == pytest.approx(speed)


@pytest.mark.req("REQ-CAN-04")
def test_rpm_and_coolant_signals(monitor, channel):
    with SimulatedEcu(channel) as ecu:
        ecu.engine_rpm = 3000.5
        ecu.coolant_temp = -10
        time.sleep(0.15)
        while monitor.recv(timeout=0) is not None:
            pass
        signals = decode(engine_frames(monitor, 1)[0])
    assert signals["EngineRPM"] == pytest.approx(3000.5)
    assert signals["CoolantTemp"] == -10
