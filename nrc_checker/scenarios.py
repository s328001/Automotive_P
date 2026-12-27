"""Builds test scenarios that combine one or more faults in a single request.

IMPORTANT: ``PRIORITY`` is this project's reference profile. It has not been
checked line by line against the paid ISO 14229-1 text. Before reporting a bug
in another project, confirm the expected order for that service in the standard.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Callable, Dict, FrozenSet, List, Tuple

from ecu_sim.uds import (
    DEFAULT_CHECK_ORDER,
    DID_CALIBRATION,
    DID_PROGRAMMING_DATE,
    Nrc,
    SID_CLEAR_DTC,
    SID_READ_DID,
    SID_SECURITY,
    SID_WRITE_DID,
    Session,
)

PRIORITY: Tuple[str, ...] = DEFAULT_CHECK_ORDER

FAULT_NRC: Dict[str, Nrc] = {
    "session": Nrc.SERVICE_NOT_IN_SESSION,
    "length": Nrc.INCORRECT_LENGTH,
    "subfunction": Nrc.SUBFUNCTION_NOT_SUPPORTED,
    "range": Nrc.REQUEST_OUT_OF_RANGE,
    "security": Nrc.SECURITY_ACCESS_DENIED,
    "conditions": Nrc.CONDITIONS_NOT_CORRECT,
}

UNKNOWN_DID = bytes([0x12, 0x34])


def _did_bytes(did: int) -> bytes:
    return did.to_bytes(2, "big")


def _read_did(faults: FrozenSet[str]) -> bytes:
    did = UNKNOWN_DID if "range" in faults else _did_bytes(DID_CALIBRATION)
    extra = b"\x00" if "length" in faults else b""
    return bytes([SID_READ_DID]) + did + extra


def _write_did(faults: FrozenSet[str]) -> bytes:
    did = UNKNOWN_DID if "range" in faults else _did_bytes(DID_PROGRAMMING_DATE)
    data = b"" if "length" in faults else bytes([0x20, 0x26, 0x12, 0x01])
    return bytes([SID_WRITE_DID]) + did + data


def _clear_dtc(faults: FrozenSet[str]) -> bytes:
    group = b"\x12\x34\x56" if "range" in faults else b"\xff\xff\xff"
    extra = b"\x00" if "length" in faults else b""
    return bytes([SID_CLEAR_DTC]) + group + extra


def _request_seed(faults: FrozenSet[str]) -> bytes:
    subfunction = 0x05 if "subfunction" in faults else 0x01
    extra = b"\x00" if "length" in faults else b""
    return bytes([SID_SECURITY, subfunction]) + extra


@dataclass(frozen=True)
class _Case:
    name: str
    faults: Tuple[str, ...]
    build: Callable[[FrozenSet[str]], bytes]
    base_session: Session
    needs_unlock: bool


_CASES = (
    _Case("ReadDataByIdentifier", ("length", "range", "security"), _read_did, Session.EXTENDED, True),
    _Case(
        "WriteDataByIdentifier",
        ("session", "length", "range", "security", "conditions"),
        _write_did,
        Session.EXTENDED,
        True,
    ),
    _Case("ClearDTC", ("length", "range", "conditions"), _clear_dtc, Session.DEFAULT, False),
    _Case(
        "SecurityAccess",
        ("session", "length", "subfunction"),
        _request_seed,
        Session.EXTENDED,
        False,
    ),
)


@dataclass(frozen=True)
class Scenario:
    service: str
    faults: FrozenSet[str]
    request: bytes
    session: Session
    unlock: bool
    moving: bool
    expected: Nrc

    @property
    def is_combined(self) -> bool:
        return len(self.faults) > 1

    @property
    def id(self) -> str:
        ordered = [fault for fault in PRIORITY if fault in self.faults]
        return f"{self.service}[{'+'.join(ordered)}]"


def expected_nrc(faults: FrozenSet[str]) -> Nrc:
    """The expected error is the highest-priority fault in the request."""
    return next(FAULT_NRC[fault] for fault in PRIORITY if fault in faults)


def _is_reachable(case: _Case, faults: FrozenSet[str]) -> bool:
    """The ECU always locks in the default session, so 'unlocked' can't exist there."""
    return not (case.needs_unlock and "session" in faults and "security" not in faults)


def build_scenarios() -> List[Scenario]:
    scenarios: List[Scenario] = []
    for case in _CASES:
        for size in range(1, len(case.faults) + 1):
            for chosen in combinations(case.faults, size):
                faults = frozenset(chosen)
                if not _is_reachable(case, faults):
                    continue
                scenarios.append(
                    Scenario(
                        service=case.name,
                        faults=faults,
                        request=case.build(faults),
                        session=Session.DEFAULT if "session" in faults else case.base_session,
                        unlock=case.needs_unlock and "security" not in faults,
                        moving="conditions" in faults,
                        expected=expected_nrc(faults),
                    )
                )
    return scenarios


def _swap(first: str, second: str) -> Tuple[str, ...]:
    order = list(DEFAULT_CHECK_ORDER)
    a, b = order.index(first), order.index(second)
    order[a], order[b] = order[b], order[a]
    return tuple(order)


# Realistic bugs: two neighbouring checks written in the wrong order.
# "subfunction" and "range" are not swapped because no service here can fail
# both, so swapping them would not change the ECU's behaviour.
BUG_VARIANTS: Dict[str, Tuple[str, ...]] = {
    "length-before-session": _swap("session", "length"),
    "subfunction-before-length": _swap("length", "subfunction"),
    "security-before-range": _swap("range", "security"),
    "conditions-before-security": _swap("security", "conditions"),
}
