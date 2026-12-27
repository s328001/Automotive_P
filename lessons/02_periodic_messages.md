# Lesson 2: Periodic messages

Time: about 15 minutes. Done when: the receiver prints 10 messages with gaps of about 0.1 s.

## The idea in 2 minutes

Real ECUs don't send a message once. They send the same message **again and again at a fixed rate**, called the **cycle time**.
For example, the engine ECU might send its speed and RPM every 100 ms, forever, while the car is on.

Why: if a message stops arriving, the other ECUs know something is wrong. The dashboard shows a warning, for example.
So one of the most common automotive tests is: **"Does this message arrive every 100 ms, within tolerance?"**

`python-can` has `send_periodic()`, which keeps sending a message in the background at the rate you choose.

## Type this

Create `lessons/lesson2.py` and type it:

```python
import can

sender = can.Bus(interface="virtual", channel="lesson2")
receiver = can.Bus(interface="virtual", channel="lesson2")

message = can.Message(
    arbitration_id=0x100,
    data=[0x00, 0x48],
    is_extended_id=False,
)

# Start sending this message every 0.1 s (100 ms) in the background
task = sender.send_periodic(message, period=0.1)

previous_time = None
for i in range(10):
    received = receiver.recv(timeout=0.5)
    if received is None:
        print("No message within 0.5 s!")
        continue
    if previous_time is None:
        gap = 0.0
    else:
        gap = received.timestamp - previous_time
    previous_time = received.timestamp
    print(f"{i + 1:2d}  ID: {received.arbitration_id:#x}  gap: {gap:.3f} s")

task.stop()          # stop the background sending
sender.shutdown()
receiver.shutdown()
```

Run it:

```bash
python lessons/lesson2.py
```

You should see something like this (your numbers will differ a little):

```
 1  ID: 0x100  gap: 0.000 s
 2  ID: 0x100  gap: 0.110 s
 3  ID: 0x100  gap: 0.105 s
 4  ID: 0x100  gap: 0.101 s
 ...
10  ID: 0x100  gap: 0.099 s
```

## What the new parts mean

- `send_periodic(message, period=0.1)` sends the message every 0.1 s until you call `task.stop()`.
- `received.timestamp` is the time the message arrived, in seconds.
- `gap` is this message's time minus the previous one's: the measured cycle time.
- `timeout=0.5` waits 5 times the cycle time. That's enough margin that a working ECU never looks broken (see the false-failure note from last time).
- `{received.arbitration_id:#x}` prints the ID in hex with `0x` in front. `{gap:.3f}` prints 3 decimal places.

## Notice this

The gaps are **not exactly 0.100**. They wobble: 0.092, 0.110, and so on. That wobble is called **jitter**.
Real tests never check "exactly 100 ms". They check "100 ms plus or minus a tolerance", for example 90–110 ms.

## Try it (if you have time left)

1. Change `period=0.1` to `period=0.5`. What happens to the gaps?
2. Comment out the `send_periodic` line (put `#` in front) and the `task.stop()` line. What prints? Why?

## Interview question you can now answer

**"How would you test a CAN message's cycle time?"**
Receive the message several times, measure the gap between timestamps, and check each gap is within a tolerance of the expected cycle time,
for example 100 ms plus or minus 10%. Also check for a timeout, in case the message stops completely.
