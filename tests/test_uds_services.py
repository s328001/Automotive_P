import pytest

from ecu_sim import Nrc, UdsServer, compute_key


def negative(sid, nrc):
    return bytes([0x7F, sid, int(nrc)])


def enter_extended(client):
    assert client.request(b"\x10\x03")[:2] == b"\x50\x03"


def unlock(client):
    enter_extended(client)
    seed = client.request(b"\x27\x01")[2:]
    assert client.request(b"\x27\x02" + compute_key(seed)) == b"\x67\x02"


@pytest.mark.req("REQ-DID-01")
def test_read_vin_uses_multi_frame_transport(client):
    assert client.request(b"\x22\xF1\x90") == b"\x62\xF1\x90" + b"1HGBH41JXMN109186"


@pytest.mark.req("REQ-SVC-01")
def test_unknown_service_is_rejected(client):
    assert client.request(b"\x31\x01") == negative(0x31, Nrc.SERVICE_NOT_SUPPORTED)


@pytest.mark.req("REQ-SES-01")
def test_session_change_returns_timing(client):
    assert client.request(b"\x10\x03") == b"\x50\x03\x00\x32\x01\xF4"


@pytest.mark.req("REQ-SES-02")
def test_unknown_session_is_rejected(client):
    assert client.request(b"\x10\x09") == negative(0x10, Nrc.SUBFUNCTION_NOT_SUPPORTED)


@pytest.mark.req("REQ-TP-01")
def test_tester_present(client):
    assert client.request(b"\x3E\x00") == b"\x7E\x00"


@pytest.mark.req("REQ-TP-02")
def test_tester_present_can_suppress_response(client):
    assert client.request(b"\x3E\x80", timeout=0.2) is None
    assert client.request(b"\x3E\x00") == b"\x7E\x00"


@pytest.mark.req("REQ-SEC-01")
def test_secured_did_needs_unlock(client):
    enter_extended(client)
    assert client.request(b"\x22\xF1\xA0") == negative(0x22, Nrc.SECURITY_ACCESS_DENIED)
    unlock(client)
    assert client.request(b"\x22\xF1\xA0") == b"\x62\xF1\xA0\xCA\x1B\x00\x01"


@pytest.mark.req("REQ-DID-02")
def test_write_then_read_back(client):
    unlock(client)
    assert client.request(b"\x2E\xF1\x99\x20\x27\x01\x15") == b"\x6E\xF1\x99"
    assert client.request(b"\x22\xF1\x99") == b"\x62\xF1\x99\x20\x27\x01\x15"


@pytest.mark.req("REQ-SAFE-01")
def test_write_is_blocked_while_moving(ecu, client):
    unlock(client)
    ecu.vehicle_speed = 20
    assert client.request(b"\x2E\xF1\x99\x20\x27\x01\x15") == negative(
        0x2E, Nrc.CONDITIONS_NOT_CORRECT
    )


@pytest.mark.req("REQ-SES-03")
def test_returning_to_default_session_locks_ecu(client):
    unlock(client)
    assert client.request(b"\x10\x01")[:2] == b"\x50\x01"
    enter_extended(client)
    assert client.request(b"\x22\xF1\xA0") == negative(0x22, Nrc.SECURITY_ACCESS_DENIED)


@pytest.mark.req("REQ-SEC-02")
def test_key_without_seed_is_a_sequence_error(client):
    enter_extended(client)
    assert client.request(b"\x27\x02\x00\x00\x00\x00") == negative(
        0x27, Nrc.REQUEST_SEQUENCE_ERROR
    )


@pytest.mark.req("REQ-SEC-03")
def test_seed_is_zero_when_already_unlocked(client):
    unlock(client)
    assert client.request(b"\x27\x01") == b"\x67\x01\x00\x00\x00\x00"


@pytest.mark.req("REQ-SEC-04")
def test_three_wrong_keys_lock_out_security(client):
    enter_extended(client)
    expected = [Nrc.INVALID_KEY, Nrc.INVALID_KEY, Nrc.EXCEEDED_ATTEMPTS]
    for nrc in expected:
        seed = client.request(b"\x27\x01")[2:]
        wrong_key = bytes(byte ^ 0xFF for byte in compute_key(seed))
        assert client.request(b"\x27\x02" + wrong_key) == negative(0x27, nrc)
    assert client.request(b"\x27\x01") == negative(0x27, Nrc.TIME_DELAY_NOT_EXPIRED)


@pytest.mark.req("REQ-DTC-01")
def test_fault_lifecycle_inject_read_clear(ecu, client):
    assert client.request(b"\x19\x02\xFF") == b"\x59\x02\xFF"
    ecu.server.inject_fault(0xC07300)
    assert client.request(b"\x19\x02\xFF") == b"\x59\x02\xFF\xC0\x73\x00\x09"
    assert client.request(b"\x14\xFF\xFF\xFF") == b"\x54"
    assert client.request(b"\x19\x02\xFF") == b"\x59\x02\xFF"


@pytest.mark.req("REQ-DTC-02")
def test_dtc_status_mask_filters_results(ecu, client):
    ecu.server.inject_fault(0xC07300)
    assert client.request(b"\x19\x02\x40") == b"\x59\x02\xFF"


@pytest.mark.req("REQ-SAFE-02")
def test_clear_dtc_blocked_while_moving_keeps_fault(ecu, client):
    ecu.server.inject_fault(0xC07300)
    ecu.vehicle_speed = 20
    assert client.request(b"\x14\xFF\xFF\xFF") == negative(0x14, Nrc.CONDITIONS_NOT_CORRECT)
    assert ecu.server.stored_dtcs() == [0xC07300]


@pytest.mark.req("REQ-ROB-01")
@pytest.mark.parametrize(
    "request_bytes",
    [b"\x10", b"\x14", b"\x19", b"\x22", b"\x2E", b"\x3E", b"\x22\xF1", b"\x2E\xF1\x99"],
)
def test_truncated_requests_never_crash(request_bytes):
    response = UdsServer().handle(request_bytes)
    assert response is not None and response[0] == 0x7F


@pytest.mark.req("REQ-ROB-02")
def test_empty_request_gets_no_response():
    assert UdsServer().handle(b"") is None


def test_invalid_check_order_is_rejected():
    with pytest.raises(ValueError):
        UdsServer(check_order=("session", "length"))
