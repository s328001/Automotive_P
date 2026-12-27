# Firmware plan: a real ECU in C

Goal: write the ECU in C, test it with the Python bench you already have, and later move it to an ESP32 by changing one driver file.

**Start this after** finishing [WALKTHROUGH.md](WALKTHROUGH.md) and C basics (phase 0 below). Starting firmware with no C is slow and frustrating, and the Python project gets you job-ready sooner.

Rules (same as your lessons):
- **You type the C.** Claude explains, reviews and helps debug.
- **One sitting, 15 minutes or less.** Each step has a "done when" line.
- Stuck for more than 10 minutes? Ask Claude.

## How the pieces fit

```
 Python test bench                          ECU firmware (C)
 ┌───────────────────────┐   UDP on        ┌──────────────────────────────┐
 │ bench/udpcan.py       │   localhost     │ src/        your application │
 │ pytest, cantools, DBC │◄───────────────►│ include/    can_hal.h        │
 │ NRC checker           │  1 packet =     │ hal/        can_hal_pc.c     │
 └───────────────────────┘  1 CAN frame    │   (later: can_hal_esp32.c)   │
                                           └──────────────────────────────┘
```

Provided for you (like a chip vendor and a test team would): `firmware/include/can_hal.h`, `firmware/hal/can_hal_pc.c`, `firmware/CMakeLists.txt`, `bench/`.
Yours to write: everything in `firmware/src/`.

## Phases

| # | Phase | Done when | Status |
| --- | --- | --- | --- |
| 0 | **C basics through car examples:** types and bytes, bit shifting (packing a signal), structs (a CAN frame), pointers, arrays | You can explain and write `can_frame_t` code without help | Next |
| 1 | **CAN hello in C** ([lesson](lessons/fw_01_can_hello.md)) | Firmware sends a frame every 100 ms with no drift | |
| 2 | **EngineData in C:** pack RPM, speed and temperature exactly as `dbc/engine.dbc` says (big-endian, scale and offset) | cantools decodes your C frames to the right values in a pytest test | |
| 3 | **Scheduler:** a 10 ms task loop, then the FreeRTOS Windows port with two tasks | EngineData still exactly 100 ms while diagnostics run | |
| 4 | **ISO-TP in C:** single frames, then multi-frame with flow control | The 17-byte VIN arrives in one piece | |
| 5 | **UDS server in C:** 0x10, 0x3E, 0x22, 0x27 and NRCs | The existing UDS tests and NRC checker pass against `ecu.exe` | |
| 6 | **DTCs and NVM:** faults stored in "flash" (a file on PC), 0x19 / 0x14, loss-of-communication DTC | DTCs survive restarting `ecu.exe` | |
| 7 | **Quality:** C unit tests (Unity), cppcheck with MISRA rules, Linux build in GitHub Actions | CI builds the firmware and runs all tests on every push | |
| 8 | **ESP32** (when you buy the parts): write `can_hal_esp32.c` | The same pytest suite passes against the real board | |
| 9 | **Show it:** README, demo video, wiring diagram | A recruiter understands it in 60 seconds | |

Phases are split into 15-minute sittings when you reach them.

## Resume bullet (only once it is true)

> Developed a UDS-capable ECU in C (ISO-TP, 0x10/0x22/0x27/0x19/0x14, NRC handling, DTC storage) behind a hardware abstraction layer, verified by a Python/pytest HIL-style bench with 40+ automated scenarios and CI; static analysis with cppcheck MISRA rules.

## Done log

| Date | Step | Note |
| --- | --- | --- |
