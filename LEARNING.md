# Learning plan

How this works:
- **You type the code.** Claude explains, reviews and answers questions, but does not write your lesson code for you.
- **One step per sitting, 15 minutes or less.** Each step has a "done when" line. Stop when it's done.
- **Tick the box when done** and note the date. Missed days are fine; just do the next step.
- Each lesson ends with an **interview question** you can now answer. Say the answer out loud once.
- Stuck for more than 10 minutes? Stop and ask Claude. That is part of the plan, not a failure.

## Phase 1: CAN basics (about 1–2 weeks)

- [x] **1. Set up the project.** Create the virtual environment and install packages (commands in README).
  Done when: `python -c "import can; print(can.__version__)"` prints a version.
- [x] **2. Lesson 1: send and receive your first CAN message.** Follow [lessons/01_first_can_message.md](lessons/01_first_can_message.md).
  Done when: your script prints the message it received.
- [x] **3. Play with the frame.** Change the ID and the data bytes, run again, and see what changes.
  Done when: you can explain arbitration ID, data and DLC in your own words.
- [x] **4. Periodic messages.** Send a message every 100 ms, like a real ECU does. Follow [lessons/02_periodic_messages.md](lessons/02_periodic_messages.md).
  Done when: the receiver prints 10 messages with timestamps about 0.1 s apart.
- [ ] **5. Signals by hand.** Put vehicle speed (for example 72.5 km/h) into two bytes using a scale factor, then decode it back.
  Done when: decode(encode(72.5)) gives 72.5.

## Phase 2: DBC file and simulated ECU (about 2 weeks)

- [ ] **6. Write a small DBC file** with one message, EngineData (RPM, speed, coolant temperature).
- [ ] **7. Encode and decode with `cantools`** using your DBC file.
- [ ] **8. Build the ECU simulator:** a Python class that sends EngineData every 100 ms until stopped.

## Phase 3: pytest framework (about 1–2 weeks)

- [ ] **9. First test:** the ECU sends EngineData within 200 ms of starting.
- [ ] **10. Fixtures:** start and stop the bus and the ECU for each test.
- [ ] **11. Range tests** with `pytest.mark.parametrize` (for example, speed always 0–250 km/h).
- [ ] **12. HTML report** with `pytest-html`, plus logging.

## Phase 4: UDS diagnostics (about 2 weeks)

- [ ] **13. Learn what UDS is:** request and response, service IDs 0x22, 0x19 and 0x14, negative response codes.
- [ ] **14. ECU answers 0x22** (ReadDataByIdentifier), for example the VIN.
- [ ] **15. Tests for positive and negative responses.**
- [ ] **16. Faults:** inject a fault, read the DTC with 0x19, clear it with 0x14, and test all three.

## Phase 5: Show it (about 1 week)

- [ ] **17. Put it on GitHub** (git init, first commit, push).
- [ ] **18. GitHub Actions:** tests run on every push.
- [ ] **19. README for employers:** test spec, requirement-to-test table, screenshot of the report.
- [ ] **20. Resume bullet and interview talking points** drawn from what you actually built.

Phases 2–5 are split into 15-minute steps when you reach them.

## Done log

| Date | Step | Note |
| --- | --- | --- |
| 2026-11-19 | 1. Set up the project | Virtual environment and python-can installed |
| 2026-11-19 | 2. Lesson 1 | Typed the script myself, fixed the `Timeout` typo, sent and received a CAN frame |
| 2026-11-19 | 3. Play with the frame | Wrong channel gives None; DLC max 8; standard ID max 0x7FF (11 bits) |
| 2026-11-22 | 4. Periodic messages | Fixed 4 bugs myself; 10 messages, gaps about 0.1 s. Period = how often it sends; timeout = how long the receiver waits |
