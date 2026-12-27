# Firmware lesson 1: CAN hello in C

You will write `firmware/src/main.c`: a tiny ECU that sends a CAN frame every 100 ms.
Five sittings, 15 minutes or less each. Type every line yourself.

## Sitting A: Tools work

1. Close and reopen VS Code (so it finds the new compiler).
2. In the terminal, check:
   ```
   gcc --version
   cmake --version
   ```
3. Create `firmware/src/main.c` with just:
   ```c
   int main(void)
   {
       return 0;
   }
   ```
4. From the project folder, build it:
   ```
   cmake -S firmware -B firmware/build -G Ninja
   cmake --build firmware/build
   ```

**Done when** the build ends with `Linking C executable ecu.exe`, and `firmware\build\ecu.exe` runs and prints nothing.
From now on, only `cmake --build firmware/build` is needed after each change.

## Sitting B: Read the contract

Read [firmware/include/can_hal.h](../firmware/include/can_hal.h). You don't need to read `can_hal_pc.c` yet.

**Done when** you can answer out loud:
- Which function must be called first, and which last?
- What does `can_hal_receive` return if nothing arrives in time?
- Why does the application include `can_hal.h` and never `winsock2.h`?

## Sitting C: Send one frame

In `main.c`:
1. `#include <stdio.h>` and `#include "can_hal.h"`.
2. Call `can_hal_init()`. If it doesn't return `CAN_OK`, print an error and return 1.
3. Make a `can_frame_t` with ID `0x123`, DLC 3, data `11 22 33`. Hint: `can_frame_t frame = {0};` first sets everything to zero.
4. Send it with `can_hal_send(&frame)` and check the return value.
5. Call `can_hal_deinit()`.

Run it with two terminals:
- Terminal 1 (with `.venv` activated): `python -m bench.listen`
- Terminal 2: `firmware\build\ecu.exe`

**Done when** the listener prints `ID 123  [3]  11 22 33`.

## Sitting D: Send every 100 ms

Put the send in a loop that runs 20 times:
- Byte 0 is a counter that goes up by 1 each time (an "alive counter", which real ECUs use so receivers can spot lost frames).
- After each send, call `hal_sleep_ms(100)`.

**Done when** the listener shows 20 frames with the counter going 00, 01, 02 and so on.
Now look at the `gap` column. Is it exactly 0.100? Write down what you see.

## Sitting E: Fix the drift

`sleep(100)` waits 100 ms **after** the send finished, and Windows rounds sleeps up. Each cycle is a bit late, and the lateness adds up.
Real ECUs schedule by **deadline** instead:

```
next = hal_millis() + 100
loop:
    send frame
    wait until hal_millis() has reached next   (sleep 1 ms at a time)
    next = next + 100        <- add to the deadline, not to "now"
```

Write the "has reached" check as `(int32_t)(hal_millis() - next) >= 0`, not `hal_millis() >= next`.

**Done when** 20 frames have an average gap of 0.100 s (single gaps may vary by a few ms, but they no longer add up).

## Interview questions you can now answer

1. **Why use a HAL?** The application calls `can_hal_send`. Only the driver file knows whether that means UDP, the ESP32 TWAI controller or an STM32 bxCAN. Porting means rewriting one file, and the application can be tested on a PC.
2. **Why does `sleep(100)` in a loop drift?** The sleep starts after the work and is rounded up, so every cycle's error adds to the next. Scheduling by deadline (`next += period`) keeps the long-run rate exact.
3. **Why `(int32_t)(now - next) >= 0`?** `hal_millis()` is a 32-bit counter that wraps to 0 after about 49 days. Unsigned subtraction still gives the right difference across the wrap, but `now >= next` gives the wrong answer there. Real ECUs run for longer than 49 days.
