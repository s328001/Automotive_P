"""Print every CAN frame the firmware sends, like candump on Linux.

    python -m bench.listen            # run until Ctrl+C
    python -m bench.listen --count 10 # stop after 10 frames
"""

from __future__ import annotations

import argparse

from bench.udpcan import UdpCanBus


def main() -> None:
    parser = argparse.ArgumentParser(description="Print CAN frames from the firmware.")
    parser.add_argument("--count", type=int, default=0, help="stop after this many frames (0 = never)")
    args = parser.parse_args()

    bus = UdpCanBus()
    print(f"Listening on {bus.channel_info}. Start the firmware now. Ctrl+C to stop.")
    previous = None
    received = 0
    try:
        while args.count == 0 or received < args.count:
            msg = bus.recv(timeout=1.0)
            if msg is None:
                continue
            gap = 0.0 if previous is None else msg.timestamp - previous
            previous = msg.timestamp
            received += 1
            data = " ".join(f"{b:02X}" for b in msg.data)
            print(f"{received:4d}  ID {msg.arbitration_id:03X}  [{msg.dlc}]  {data:<23}  gap {gap:.3f}s")
    except KeyboardInterrupt:
        pass
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
