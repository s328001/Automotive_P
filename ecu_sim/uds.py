"""UDS (ISO 14229 style) diagnostic logic for the simulated ECU.

This module has no CAN code. It takes request bytes and returns response bytes,
so the rules can be read and tested on their own.

The important idea for this project is ``check_order``. The server runs its
validation checks in that order and returns the error from the first one that
fails. Changing the order creates a realistic bug that only shows up when a
request has two or more problems at once.
"""

from __future__ import annotations

import os
import threading
import time
from enum import IntEnum
from typing import Callable, Dict, List, Optional, Sequence, Tuple


class Session(IntEnum):
    DEFAULT = 0x01
    EXTENDED = 0x03


class Nrc(IntEnum):
    """Negative Response Codes: the reason a request was rejected."""

    SERVICE_NOT_SUPPORTED = 0x11
    SUBFUNCTION_NOT_SUPPORTED = 0x12
    INCORRECT_LENGTH = 0x13
    CONDITIONS_NOT_CORRECT = 0x22
    REQUEST_SEQUENCE_ERROR = 0x24
    REQUEST_OUT_OF_RANGE = 0x31
    SECURITY_ACCESS_DENIED = 0x33
    INVALID_KEY = 0x35
    EXCEEDED_ATTEMPTS = 0x36
    TIME_DELAY_NOT_EXPIRED = 0x37
    SERVICE_NOT_IN_SESSION = 0x7F


# Service IDs
SID_SESSION = 0x10
SID_CLEAR_DTC = 0x14
SID_READ_DTC = 0x19
SID_READ_DID = 0x22
SID_SECURITY = 0x27
SID_WRITE_DID = 0x2E
SID_TESTER_PRESENT = 0x3E

NEGATIVE_RESPONSE = 0x7F
POSITIVE_OFFSET = 0x40
SUPPRESS_POSITIVE_BIT = 0x80

# Data identifiers (DIDs)
DID_VIN = 0xF190
DID_PROGRAMMING_DATE = 0xF199
DID_CALIBRATION = 0xF1A0

ALL_DTC_GROUPS = b"\xff\xff\xff"
DTC_STATUS_ACTIVE = 0x09  # testFailed + confirmedDTC
DTC_STATUS_AVAILABILITY = 0xFF

MAX_KEY_ATTEMPTS = 3
S3_TIMEOUT = 5.0  # Seconds of silence before falling back to the default session.
LOCKOUT_DELAY = 10.0  # Seconds to wait after too many wrong keys.
SECURITY_BYTES = 4
SECURITY_MASK = 0x5A17C3E9  # Demo only. Real ECUs use proper cryptography.

DEFAULT_CHECK_ORDER: Tuple[str, ...] = (
    "session",
    "length",
    "subfunction",
    "range",
    "security",
    "conditions",
)

_ALL_SESSIONS = frozenset(Session)
_SERVICE_SESSIONS = {
    SID_SESSION: _ALL_SESSIONS,
    SID_CLEAR_DTC: _ALL_SESSIONS,
    SID_READ_DTC: _ALL_SESSIONS,
    SID_READ_DID: _ALL_SESSIONS,
    SID_SECURITY: frozenset({Session.EXTENDED}),
    SID_WRITE_DID: frozenset({Session.EXTENDED}),
    SID_TESTER_PRESENT: _ALL_SESSIONS,
}
_SUBFUNCTIONS = {
    SID_SESSION: {Session.DEFAULT, Session.EXTENDED},
    SID_READ_DTC: {0x02},
    SID_SECURITY: {0x01, 0x02},
    SID_TESTER_PRESENT: {0x00},
}
_WRITABLE_DID_SIZES = {DID_PROGRAMMING_DATE: 4}
_SECURED_READ_DIDS = {DID_CALIBRATION}


def compute_key(seed: bytes) -> bytes:
    """Work out the security key for a seed (a simple demo algorithm)."""
    value = int.from_bytes(seed, "big") ^ SECURITY_MASK
    return value.to_bytes(SECURITY_BYTES, "big")


def _subfunction(request: bytes) -> Optional[int]:
    return request[1] & 0x7F if len(request) >= 2 else None


def _did(request: bytes) -> Optional[int]:
    return int.from_bytes(request[1:3], "big") if len(request) >= 3 else None


class UdsServer:
    """Handles UDS requests and keeps the ECU's diagnostic state."""

    def __init__(
        self,
        check_order: Sequence[str] = DEFAULT_CHECK_ORDER,
        s3_timeout: float = S3_TIMEOUT,
        lockout_delay: float = LOCKOUT_DELAY,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        unknown = set(check_order) - set(DEFAULT_CHECK_ORDER)
        if unknown or len(check_order) != len(DEFAULT_CHECK_ORDER):
            raise ValueError(f"Invalid check order: {check_order}")
        self.check_order = tuple(check_order)
        self._lock = threading.RLock()
        self._data: Dict[int, bytes] = {
            DID_VIN: b"1HGBH41JXMN109186",
            DID_PROGRAMMING_DATE: bytes([0x20, 0x26, 0x11, 0x23]),
            DID_CALIBRATION: bytes([0xCA, 0x1B, 0x00, 0x01]),
        }
        self._dtcs: Dict[int, int] = {}
        self.vehicle_speed = 0.0
        self.session = Session.DEFAULT
        self.unlocked = False
        self._seed: Optional[bytes] = None
        self._failed_attempts = 0
        self.s3_timeout = s3_timeout
        self.lockout_delay = lockout_delay
        self._clock = clock  # Tests pass a fake clock so they never have to sleep.
        self._last_request = clock()
        self._locked_until = 0.0

    # Helpers for tests and the simulator ---------------------------------

    def inject_fault(self, dtc: int) -> None:
        """Store a fault code, as if a sensor had just failed."""
        with self._lock:
            self._dtcs[dtc & 0xFFFFFF] = DTC_STATUS_ACTIVE

    def stored_dtcs(self) -> List[int]:
        with self._lock:
            return sorted(self._dtcs)

    # Request handling ----------------------------------------------------

    def handle(self, request: bytes) -> Optional[bytes]:
        """Return the response bytes, or None if no response should be sent."""
        request = bytes(request)
        if not request:
            return None
        sid = request[0]
        with self._lock:
            self._update_timers()
            if sid not in _SERVICE_SESSIONS:
                return self._negative(sid, Nrc.SERVICE_NOT_SUPPORTED)
            for check_name in self.check_order:
                nrc = getattr(self, f"_check_{check_name}")(request)
                if nrc is not None:
                    return self._negative(sid, nrc)
            return self._execute(sid, request)

    def _update_timers(self) -> None:
        """Apply anything that expired since the last request."""
        now = self._clock()
        if self.session != Session.DEFAULT and now - self._last_request >= self.s3_timeout:
            self._enter_session(Session.DEFAULT)
        self._last_request = now  # Any request keeps the session alive.
        if self._failed_attempts >= MAX_KEY_ATTEMPTS and now >= self._locked_until:
            self._failed_attempts = 0

    def _enter_session(self, session: Session) -> None:
        """Changing session always locks security again."""
        self.session = session
        self.unlocked = False
        self._seed = None

    @staticmethod
    def _negative(sid: int, nrc: Nrc) -> bytes:
        return bytes([NEGATIVE_RESPONSE, sid, int(nrc)])

    # Validation checks: each returns an error code, or None if it passes --

    def _check_session(self, request: bytes) -> Optional[Nrc]:
        if self.session not in _SERVICE_SESSIONS[request[0]]:
            return Nrc.SERVICE_NOT_IN_SESSION
        return None

    def _check_length(self, request: bytes) -> Optional[Nrc]:
        return None if self._length_is_valid(request) else Nrc.INCORRECT_LENGTH

    @staticmethod
    def _length_is_valid(request: bytes) -> bool:
        sid = request[0]
        size = len(request)
        if sid == SID_READ_DID:
            return size == 3
        if sid == SID_WRITE_DID:
            if size < 4:
                return False
            expected = _WRITABLE_DID_SIZES.get(_did(request))
            return expected is None or size == 3 + expected
        if sid == SID_CLEAR_DTC:
            return size == 4
        if size < 2:
            return False
        subfunction = _subfunction(request)
        if sid == SID_SECURITY and subfunction == 0x02:
            return size == 2 + SECURITY_BYTES
        if sid == SID_READ_DTC:
            return size == 3 if subfunction == 0x02 else True
        return size == 2

    def _check_subfunction(self, request: bytes) -> Optional[Nrc]:
        allowed = _SUBFUNCTIONS.get(request[0])
        subfunction = _subfunction(request)
        if allowed is not None and subfunction is not None and subfunction not in allowed:
            return Nrc.SUBFUNCTION_NOT_SUPPORTED
        return None

    def _check_range(self, request: bytes) -> Optional[Nrc]:
        sid = request[0]
        did = _did(request)
        if sid == SID_READ_DID and did is not None and did not in self._data:
            return Nrc.REQUEST_OUT_OF_RANGE
        if sid == SID_WRITE_DID and did is not None and did not in _WRITABLE_DID_SIZES:
            return Nrc.REQUEST_OUT_OF_RANGE
        if sid == SID_CLEAR_DTC and len(request) >= 4 and request[1:4] != ALL_DTC_GROUPS:
            return Nrc.REQUEST_OUT_OF_RANGE
        return None

    def _check_security(self, request: bytes) -> Optional[Nrc]:
        if self.unlocked:
            return None
        sid = request[0]
        if sid == SID_WRITE_DID:
            return Nrc.SECURITY_ACCESS_DENIED
        if sid == SID_READ_DID and _did(request) in _SECURED_READ_DIDS:
            return Nrc.SECURITY_ACCESS_DENIED
        return None

    def _check_conditions(self, request: bytes) -> Optional[Nrc]:
        if request[0] in (SID_WRITE_DID, SID_CLEAR_DTC) and self.vehicle_speed > 0:
            return Nrc.CONDITIONS_NOT_CORRECT
        return None

    # Services --------------------------------------------------------------

    def _execute(self, sid: int, request: bytes) -> Optional[bytes]:
        if sid == SID_SESSION:
            return self._session_control(request)
        if sid == SID_TESTER_PRESENT:
            if request[1] & SUPPRESS_POSITIVE_BIT:
                return None
            return bytes([sid + POSITIVE_OFFSET, 0x00])
        if sid == SID_READ_DID:
            did = _did(request)
            return bytes([sid + POSITIVE_OFFSET]) + request[1:3] + self._data[did]
        if sid == SID_WRITE_DID:
            self._data[_did(request)] = request[3:]
            return bytes([sid + POSITIVE_OFFSET]) + request[1:3]
        if sid == SID_SECURITY:
            return self._security_access(request)
        if sid == SID_READ_DTC:
            return self._read_dtcs(request)
        self._dtcs.clear()  # SID_CLEAR_DTC
        return bytes([sid + POSITIVE_OFFSET])

    def _session_control(self, request: bytes) -> Optional[bytes]:
        subfunction = _subfunction(request)
        self._enter_session(Session(subfunction))
        if request[1] & SUPPRESS_POSITIVE_BIT:
            return None
        timing = bytes([0x00, 0x32, 0x01, 0xF4])  # P2 = 50 ms, P2* = 5000 ms
        return bytes([SID_SESSION + POSITIVE_OFFSET, subfunction]) + timing

    def _security_access(self, request: bytes) -> bytes:
        positive = SID_SECURITY + POSITIVE_OFFSET
        if _subfunction(request) == 0x01:
            if self._failed_attempts >= MAX_KEY_ATTEMPTS:
                return self._negative(SID_SECURITY, Nrc.TIME_DELAY_NOT_EXPIRED)
            if self.unlocked:
                return bytes([positive, 0x01]) + bytes(SECURITY_BYTES)
            self._seed = self._new_seed()
            return bytes([positive, 0x01]) + self._seed

        if self._failed_attempts >= MAX_KEY_ATTEMPTS:
            return self._negative(SID_SECURITY, Nrc.EXCEEDED_ATTEMPTS)
        if self._seed is None:
            return self._negative(SID_SECURITY, Nrc.REQUEST_SEQUENCE_ERROR)
        expected = compute_key(self._seed)
        self._seed = None
        if request[2:] != expected:
            self._failed_attempts += 1
            if self._failed_attempts < MAX_KEY_ATTEMPTS:
                return self._negative(SID_SECURITY, Nrc.INVALID_KEY)
            self._locked_until = self._clock() + self.lockout_delay
            return self._negative(SID_SECURITY, Nrc.EXCEEDED_ATTEMPTS)
        self._failed_attempts = 0
        self.unlocked = True
        return bytes([positive, 0x02])

    @staticmethod
    def _new_seed() -> bytes:
        while True:
            seed = os.urandom(SECURITY_BYTES)
            if any(seed):  # An all-zero seed means "already unlocked".
                return seed

    def _read_dtcs(self, request: bytes) -> bytes:
        mask = request[2]
        response = bytearray([SID_READ_DTC + POSITIVE_OFFSET, 0x02, DTC_STATUS_AVAILABILITY])
        for dtc, status in sorted(self._dtcs.items()):
            if status & mask:
                response += dtc.to_bytes(3, "big") + bytes([status])
        return bytes(response)
