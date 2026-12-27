"""Checks that an ECU returns the right error when a request has several faults."""

from .runner import Result, SimulatedTarget, run_scenarios, write_html_report
from .scenarios import (
    BUG_VARIANTS,
    PRIORITY,
    Scenario,
    build_scenarios,
)

__all__ = [
    "BUG_VARIANTS",
    "PRIORITY",
    "Result",
    "Scenario",
    "SimulatedTarget",
    "build_scenarios",
    "run_scenarios",
    "write_html_report",
]
