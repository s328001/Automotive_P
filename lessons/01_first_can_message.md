# Lesson 1: Your first CAN message

Time: about 15 minutes. Done when: your script prints the message it received.

## The idea in 2 minutes

A car has many small computers called **ECUs** (Electronic Control Units): engine, brakes, airbags, dashboard, and so on.
They talk to each other over a shared pair of wires called the **CAN bus**.

Every ECU can hear every message on the bus. Each message (a "frame") has:

| Part | Meaning | Example |
| --- | --- | --- |
| Arbitration ID | Which message this is. A lower ID wins if two ECUs talk at once. | `0x123` |
| Data | 0 to 8 bytes of payload (classic CAN) | `11 22 33 44` |
| DLC | Data Length Code: how many data bytes | `4` |

Real CAN needs hardware. `python-can` has a **virtual bus** that behaves like one inside your laptop,
so two Python objects on the same channel can talk as if they were two ECUs.

## Type this

Create a file `lessons/lesson1.py` and **type it yourself** (don't copy-paste; typing is how it sticks):

```python
import can

# Two "ECUs" connected to the same virtual bus
sender = can.Bus(interface="virtual", channel="lesson1")
receiver = can.Bus(interface="virtual", channel="lesson1")

# Build one CAN frame
message = can.Message(
    arbitration_id=0x123,
    data=[0x11, 0x22, 0x33, 0x44],
    is_extended_id=False,   # standard 11-bit ID
)

sender.send(message)
print("Sent:    ", message)

# Wait up to 1 second for a frame to arrive
received = receiver.recv(timeout=1.0)
print("Received:", received)

sender.shutdown()
receiver.shutdown()
```

Run it (with the virtual environment active):

```bash
python lessons/lesson1.py
```

You should see something like:

```
Sent:     Timestamp:        0.000000    ID:      123    S Rx                DL:  4    11 22 33 44
Received: Timestamp: 1795104080.069649    ID:      123    S Rx                DL:  4    11 22 33 44                 Channel: lesson1
```

`ID: 123` is the arbitration ID, `S` means standard (11-bit) ID, `DL: 4` is the DLC, and `11 22 33 44` is the data.

## Break it on purpose (this is step 3 in LEARNING.md; do it next time)

1. Change `channel="lesson1"` on the receiver only to `"other"`. What prints? Why?
2. Put 9 bytes in `data` and run. Surprise: it works! The virtual bus doesn't check anything; real CAN hardware would reject it,
   because classic CAN allows 8 bytes at most. Now add `check=True` inside `can.Message(...)` and run again. What error do you get?
3. With `check=True`, change the ID to `0x7FF`, then `0x800`. Why does `0x800` fail with `is_extended_id=False`?
   (Hint: a standard ID has 11 bits. What is the largest 11-bit number?)

Tester's lesson from 2 and 3: a simulator can accept things the real system would reject. A good test framework checks for that itself.

## Interview question you can now answer

**"What is a CAN frame made of?"**
An arbitration ID, which also sets priority (lower wins), up to 8 data bytes in classic CAN,
and a DLC that says how many bytes there are. All ECUs on the bus see every frame and each decides whether it cares about that ID.

Say this out loud once in your own words. Then tick step 2 in LEARNING.md.
