# ECU Diagnostic Test Framework (simulated CAN)

A Python test framework for a simulated car ECU, running on a virtual CAN bus. No hardware needed.

Its main feature is an **NRC priority checker**. When one UDS diagnostic request has several problems,
the ECU can return only one error. This tool checks that the right error wins.

## The problem

Suppose a request has a bad length and security is also locked. If an ECU runs those two checks in the
wrong order, it returns the wrong error. Tests that use one fault at a time never notice, because both
versions of the code behave the same when only one thing is wrong.

## Results

| Check | Result |
| --- | --- |
| Automated pytest tests | 103 passing |
| Fault scenarios across 4 UDS services | 44 (13 single-fault, 31 combined-fault) |
| Planted check-order bugs | 4 of 4 caught by combined-fault scenarios |
| Same bugs caught by single-fault scenarios | 0 of 4 |

## What it contains

| Part | What it does |
| --- | --- |
| `dbc/engine.dbc` | Defines the RPM, speed and coolant temperature signals |
| `ecu_sim/ecu.py` | Simulated ECU that sends engine data every 100 ms and answers diagnostics |
| `ecu_sim/uds.py` | UDS services, sessions, security access, fault codes and error handling |
| `ecu_sim/client.py` | Tester that sends raw requests, including deliberately broken ones |
| `nrc_checker/` | Generates fault combinations, runs them and writes a report |
| `firmware/` | The ECU in C behind a CAN hardware abstraction layer, in progress (see [FIRMWARE.md](FIRMWARE.md)) |
| `bench/` | Python side of the CAN link to the C firmware, plus a frame listener |
| [REQUIREMENTS.md](REQUIREMENTS.md) | Each requirement and the tests that prove it, checked in CI |
| `tests/` | CAN timing, signal, UDS, NRC priority, session timeout and lockout delay tests |
| `.github/workflows/tests.yml` | Runs the tests and checker on every push |

UDS services covered: `0x10`, `0x14`, `0x19`, `0x22`, `0x27`, `0x2E`, `0x3E`.

## How to run

```bash
python -m venv .venv
```

```bash
.venv\Scripts\activate
```

```bash
pip install -r requirements.txt
```

Run all tests with an HTML report:

```bash
python -m pytest --html=reports/test_report.html --self-contained-html
```

Check the correct ECU:

```bash
python -m nrc_checker --ecu correct --html reports/nrc_report.html
```

Check an ECU with a planted bug:

```bash
python -m nrc_checker --ecu security-before-range --html reports/buggy_report.html
```

## Limitations

- The ECU is simulated. This has not been run on real ECU or HIL hardware.
- The expected error order is a reference profile. It has not been verified line by line against the
  paid ISO 14229-1 standard.
- The bugs found so far were planted on purpose. No defect in a third-party UDS stack has been reported yet.
- The security key algorithm is a demo and is not secure.
- The 5 s session timeout and 10 s lockout delay are this project's settings. Real ECUs take them from their specification.

## Learning

See [WALKTHROUGH.md](WALKTHROUGH.md) to understand the code, and [LEARNING.md](LEARNING.md) for the original step-by-step plan.
