"""The main project test: the right error must win when several faults happen."""

import uuid

import pytest

from ecu_sim import SimulatedEcu, UdsClient
from nrc_checker import (
    BUG_VARIANTS,
    SimulatedTarget,
    build_scenarios,
    run_scenarios,
)

SCENARIOS = build_scenarios()


def run_on(check_order=None, scenarios=SCENARIOS):
    channel = f"nrc-{uuid.uuid4().hex}"
    kwargs = {"check_order": check_order} if check_order else {}
    with SimulatedEcu(channel, **kwargs) as ecu, UdsClient(channel) as client:
        return run_scenarios(SimulatedTarget(ecu, client), scenarios)


@pytest.fixture(scope="module")
def target():
    channel = f"nrc-{uuid.uuid4().hex}"
    with SimulatedEcu(channel) as ecu, UdsClient(channel) as client:
        yield SimulatedTarget(ecu, client)


@pytest.mark.parametrize(
    "scenario",
    [
        pytest.param(s, marks=pytest.mark.req("REQ-NRC-02" if s.is_combined else "REQ-NRC-01"))
        for s in SCENARIOS
    ],
    ids=lambda scenario: scenario.id,
)
def test_correct_ecu_returns_expected_nrc(target, scenario):
    result = run_scenarios(target, [scenario])[0]
    assert result.passed, f"expected {result.expected}, got {result.actual}"


def test_scenarios_are_unique():
    ids = [scenario.id for scenario in SCENARIOS]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("variant", BUG_VARIANTS)
def test_single_fault_tests_miss_the_bug(variant):
    """Shows why this tool is needed: one-fault tests still pass on a buggy ECU."""
    singles = [scenario for scenario in SCENARIOS if not scenario.is_combined]
    assert all(result.passed for result in run_on(BUG_VARIANTS[variant], singles))


@pytest.mark.req("REQ-TOOL-01")
@pytest.mark.parametrize("variant", BUG_VARIANTS)
def test_combined_fault_tests_catch_the_bug(variant):
    combined = [scenario for scenario in SCENARIOS if scenario.is_combined]
    assert not all(result.passed for result in run_on(BUG_VARIANTS[variant], combined))
