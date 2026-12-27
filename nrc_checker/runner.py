"""Runs scenarios against an ECU and writes the results."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Iterable, List, Optional, Protocol

from ecu_sim import SimulatedEcu, UdsClient, compute_key
from ecu_sim.uds import NEGATIVE_RESPONSE, SID_SECURITY, SID_SESSION

from .scenarios import Scenario


class Target(Protocol):
    """Anything the checker can test. Add an adapter to test another ECU."""

    def request(self, payload: bytes) -> Optional[bytes]: ...

    def set_moving(self, moving: bool) -> None: ...


class SimulatedTarget:
    def __init__(self, ecu: SimulatedEcu, client: UdsClient) -> None:
        self.ecu = ecu
        self.client = client

    def request(self, payload: bytes) -> Optional[bytes]:
        return self.client.request(payload)

    def set_moving(self, moving: bool) -> None:
        self.ecu.vehicle_speed = 40.0 if moving else 0.0


@dataclass(frozen=True)
class Result:
    scenario: Scenario
    response: Optional[bytes]

    @property
    def actual(self) -> str:
        if self.response is None:
            return "no response"
        if (
            len(self.response) == 3
            and self.response[0] == NEGATIVE_RESPONSE
            and self.response[1] == self.scenario.request[0]
        ):
            return f"0x{self.response[2]:02X}"
        return "positive response"

    @property
    def expected(self) -> str:
        return f"0x{int(self.scenario.expected):02X}"

    @property
    def passed(self) -> bool:
        return self.actual == self.expected


def _must_succeed(target: Target, payload: bytes) -> bytes:
    response = target.request(payload)
    if response is None or response[0] != payload[0] + 0x40:
        raise RuntimeError(f"Setup failed for {payload.hex()}: {response!r}")
    return response


def prepare(target: Target, scenario: Scenario) -> None:
    """Put the ECU in the state the scenario needs."""
    target.set_moving(False)
    _must_succeed(target, bytes([SID_SESSION, int(scenario.session)]))
    if scenario.unlock:
        seed = _must_succeed(target, bytes([SID_SECURITY, 0x01]))[2:]
        _must_succeed(target, bytes([SID_SECURITY, 0x02]) + compute_key(seed))
    target.set_moving(scenario.moving)


def run_scenarios(target: Target, scenarios: Iterable[Scenario]) -> List[Result]:
    results = []
    for scenario in scenarios:
        prepare(target, scenario)
        results.append(Result(scenario, target.request(scenario.request)))
        target.set_moving(False)
    return results


def write_html_report(results: List[Result], path: Path, title: str) -> None:
    passed = sum(result.passed for result in results)
    rows = "".join(
        "<tr class='{status}'><td>{id}</td><td>{kind}</td><td><code>{request}</code></td>"
        "<td>{expected}</td><td>{actual}</td><td>{label}</td></tr>".format(
            status="pass" if result.passed else "fail",
            id=escape(result.scenario.id),
            kind="combined" if result.scenario.is_combined else "single",
            request=result.scenario.request.hex(" "),
            expected=result.expected,
            actual=escape(result.actual),
            label="PASS" if result.passed else "FAIL",
        )
        for result in results
    )
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NRC Priority Report</title><style>
body{{font-family:system-ui,sans-serif;margin:24px;color:#1f2933}}
.wrap{{overflow-x:auto}}table{{border-collapse:collapse;width:100%}}
th,td{{border-bottom:1px solid #d9e2ec;padding:8px;text-align:left;white-space:nowrap}}
.pass td:last-child{{color:#176639;font-weight:600}}
.fail{{background:#fdecea}}.fail td:last-child{{color:#a61b1b;font-weight:600}}
</style></head><body><h1>{escape(title)}</h1>
<p>{passed} of {len(results)} scenarios passed.</p>
<div class="wrap"><table><thead><tr><th>Scenario</th><th>Type</th><th>Request</th>
<th>Expected</th><th>Actual</th><th>Result</th></tr></thead><tbody>{rows}</tbody></table></div>
</body></html>"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
