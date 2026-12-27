"""Command line: python -m nrc_checker --ecu correct"""

from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

from ecu_sim import DEFAULT_CHECK_ORDER, SimulatedEcu, UdsClient

from .runner import SimulatedTarget, run_scenarios, write_html_report
from .scenarios import BUG_VARIANTS, build_scenarios


def main() -> int:
    parser = argparse.ArgumentParser(description="Check UDS error priority on a simulated ECU.")
    parser.add_argument("--ecu", default="correct", choices=["correct", *BUG_VARIANTS])
    parser.add_argument("--html", type=Path, help="Optional path for an HTML report")
    args = parser.parse_args()

    order = DEFAULT_CHECK_ORDER if args.ecu == "correct" else BUG_VARIANTS[args.ecu]
    channel = f"nrc-{uuid.uuid4().hex}"
    with SimulatedEcu(channel, check_order=order) as ecu, UdsClient(channel) as client:
        results = run_scenarios(SimulatedTarget(ecu, client), build_scenarios())

    single = [result for result in results if not result.scenario.is_combined]
    combined = [result for result in results if result.scenario.is_combined]
    failures = [result for result in results if not result.passed]

    print(f"ECU: {args.ecu}")
    print(f"Single-fault scenarios:   {sum(r.passed for r in single)}/{len(single)} passed")
    print(f"Combined-fault scenarios: {sum(r.passed for r in combined)}/{len(combined)} passed")
    for result in failures:
        print(f"  FAIL {result.scenario.id}: expected {result.expected}, got {result.actual}")

    if args.html:
        write_html_report(results, args.html, f"NRC Priority Report: {args.ecu}")
        print(f"Report: {args.html}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
