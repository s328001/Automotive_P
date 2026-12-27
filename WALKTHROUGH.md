# Learn what was built

This project was built with AI first. Use these sittings to understand it well enough to explain it in an interview.

Do **one sitting at a time, 15 minutes or less**. Say each answer out loud, then tick the box.

## Sitting 1: See it work

- [ ] Run `python -m nrc_checker --ecu correct`, then `python -m nrc_checker --ecu security-before-range`.
- [ ] Compare the two outputs.

**Done when** you can say: "Single-fault tests passed on the buggy ECU, but combined-fault tests failed it."

## Sitting 2: Read a CAN signal

- [ ] Open `dbc/engine.dbc` and find `VehicleSpeed`.
- [ ] Work out by hand: at scale 0.01, what raw number is 72.5 km/h?

**Done when** you can answer: "What is a DBC file?"
It defines which bytes of a CAN message hold each signal and how to convert them to real values.

## Sitting 3: Follow the ECU

- [ ] Open `ecu_sim/ecu.py` and read `_send_engine_data`.
- [ ] Read `_serve_diagnostics`.

**Done when** you can explain the ECU's two jobs: send engine data every 100 ms, and answer diagnostic requests.

## Sitting 4: Understand one UDS request

- [ ] Open `ecu_sim/uds.py` and read `handle`.
- [ ] Trace `22 F1 90` (read the VIN) by hand.

**Done when** you can explain a positive reply (`62 F1 90 ...`) and a negative reply (`7F 22 31`).

## Sitting 5: Sessions and security

- [ ] Read `_session_control` and `_security_access`.
- [ ] Read `test_three_wrong_keys_lock_out_security` in `tests/test_uds_services.py`.

**Done when** you can explain seed and key in two sentences.

## Sitting 6: The core bug

- [ ] Read `DEFAULT_CHECK_ORDER` and the loop in `handle`.
- [ ] In `ecu_sim/uds.py`, temporarily swap `"range"` and `"security"` in `DEFAULT_CHECK_ORDER`, run the tests, then undo it.

**Done when** you can explain why the order matters and why one-fault tests miss it.

## Sitting 7: The checker

- [ ] Read `build_scenarios` in `nrc_checker/scenarios.py`.
- [ ] Read `prepare` and `run_scenarios` in `nrc_checker/runner.py`.

**Done when** you can explain how a scenario is created, run and judged.

## Sitting 8: The tests

- [ ] Read `tests/conftest.py`, then `tests/test_nrc_priority.py`.
- [ ] Write one new test yourself.

**Done when** your own test passes.

## Sitting 9: Timing

- [ ] Read `_update_timers` in `ecu_sim/uds.py`.
- [ ] Read `FakeClock` and the first two tests in `tests/test_timing.py`.

**Done when** you can explain why a tester sends `3E 80`, and why each limit is tested just before and at the boundary.

## Interview questions

1. **What problem does this solve?** It checks that an ECU returns the correct error when one request breaks several rules.
2. **Why isn't normal negative testing enough?** It usually breaks one rule at a time, and check-order bugs only appear when rules break together.
3. **How do you know the checker works?** I planted four check-order bugs. Single-fault scenarios missed all four, and combined-fault scenarios caught all four.
4. **What are its limits?** It runs on a simulated ECU, and the expected order still needs checking against the ISO standard.
5. **Did you use AI?** Yes, I built it with AI assistance, then studied and modified the code until I could explain it.

## Before this goes on your resume

- [ ] Finish sittings 1 to 8.
- [ ] Put it in its own GitHub repository and confirm CI passes.
- [ ] Only mention real third-party bugs if you actually confirmed and reported one.

Honest resume bullet once those are done:

> Built a Python and pytest framework for a simulated automotive ECU over virtual CAN, covering UDS diagnostics and CI; created a 44-scenario NRC priority checker that caught 4 of 4 seeded check-order defects missed by single-fault tests.
