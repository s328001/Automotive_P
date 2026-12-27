"""Timing behaviour: session timeout (S3) and the security lockout delay.

Most tests use a fake clock, so they are exact and take no real time. The last
two go over CAN with a short real timeout, to show the whole ECU does it too.
"""

import time

import pytest

from ecu_sim import Nrc, SimulatedEcu, UdsClient, UdsServer, compute_key
from ecu_sim.uds import LOCKOUT_DELAY, S3_TIMEOUT, Session

READ_SECURED_DID = b"\x22\xF1\xA0"


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def server(clock):
    return UdsServer(clock=clock)


def unlock(server):
    server.handle(b"\x10\x03")
    seed = server.handle(b"\x27\x01")[2:]
    assert server.handle(b"\x27\x02" + compute_key(seed)) == b"\x67\x02"


def send_wrong_key(server):
    seed = server.handle(b"\x27\x01")[2:]
    wrong = bytes(byte ^ 0xFF for byte in compute_key(seed))
    return server.handle(b"\x27\x02" + wrong)


def lock_out(server):
    server.handle(b"\x10\x03")
    for _ in range(3):
        send_wrong_key(server)


# Session timeout: test just before and just after the limit ----------------


@pytest.mark.req("REQ-S3-01")
def test_session_survives_just_before_s3(server, clock):
    unlock(server)
    clock.advance(S3_TIMEOUT - 0.001)
    assert server.handle(READ_SECURED_DID)[0] == 0x62
    assert server.session == Session.EXTENDED


@pytest.mark.req("REQ-S3-02")
def test_session_drops_and_locks_at_s3(server, clock):
    unlock(server)
    clock.advance(S3_TIMEOUT)
    assert server.handle(READ_SECURED_DID) == bytes([0x7F, 0x22, Nrc.SECURITY_ACCESS_DENIED])
    assert server.session == Session.DEFAULT
    assert not server.unlocked


@pytest.mark.req("REQ-S3-03")
@pytest.mark.parametrize("keep_alive", [b"\x3E\x00", b"\x3E\x80"], ids=["reply", "no-reply"])
def test_tester_present_keeps_session_alive(server, clock, keep_alive):
    unlock(server)
    for _ in range(5):
        clock.advance(S3_TIMEOUT - 1)
        server.handle(keep_alive)
    assert server.handle(READ_SECURED_DID)[0] == 0x62


# Security lockout delay ----------------------------------------------------


@pytest.mark.req("REQ-LOCK-01")
def test_lockout_holds_until_the_delay_ends(server, clock):
    lock_out(server)
    clock.advance(LOCKOUT_DELAY - 0.001)
    server.handle(b"\x10\x03")  # The session timed out while waiting.
    assert server.handle(b"\x27\x01") == bytes([0x7F, 0x27, Nrc.TIME_DELAY_NOT_EXPIRED])


@pytest.mark.req("REQ-LOCK-02")
def test_lockout_ends_after_the_delay(server, clock):
    lock_out(server)
    clock.advance(LOCKOUT_DELAY)
    unlock(server)


@pytest.mark.req("REQ-LOCK-02")
def test_attempt_counter_restarts_after_the_delay(server, clock):
    lock_out(server)
    clock.advance(LOCKOUT_DELAY)
    server.handle(b"\x10\x03")
    assert send_wrong_key(server) == bytes([0x7F, 0x27, Nrc.INVALID_KEY])


@pytest.mark.req("REQ-LOCK-01")
def test_changing_session_does_not_skip_the_lockout(server):
    lock_out(server)
    server.handle(b"\x10\x01")
    server.handle(b"\x10\x03")
    assert server.handle(b"\x27\x01") == bytes([0x7F, 0x27, Nrc.TIME_DELAY_NOT_EXPIRED])


# Over CAN, with real time --------------------------------------------------


@pytest.mark.req("REQ-S3-02")
def test_silent_tester_loses_the_session_over_can(channel):
    with SimulatedEcu(channel, s3_timeout=0.3), UdsClient(channel) as client:
        assert client.request(b"\x10\x03")[0] == 0x50
        time.sleep(0.6)
        assert client.request(b"\x27\x01") == bytes([0x7F, 0x27, Nrc.SERVICE_NOT_IN_SESSION])


@pytest.mark.req("REQ-S3-03")
def test_tester_present_holds_the_session_over_can(channel):
    with SimulatedEcu(channel, s3_timeout=1.0), UdsClient(channel) as client:
        assert client.request(b"\x10\x03")[0] == 0x50
        for _ in range(6):  # 1.5 s in total, longer than the timeout.
            time.sleep(0.25)
            assert client.request(b"\x3E\x00") == b"\x7E\x00"
        assert client.request(b"\x27\x01")[0] == 0x67
