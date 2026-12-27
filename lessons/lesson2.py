import can

sender= can.Bus(interface="virtual",channel="lession2")
receiver=can.Bus(interface="virtual",channel="lession2")

message=can.Message(
    arbitration_id=0x100,
    data=[0x10,0x10],
    is_extended_id=False,
)

task=sender.send_periodic(message,period=0.1)

previous_time=None
for i in range(10):
    received=receiver.recv(timeout=0.5)
    if received is None:
        print("No Message within 0.5 s!")
        continue
    if previous_time is None:
        gap= 0.0
    else:
        gap= received.timestamp-previous_time
    previous_time=received.timestamp
    print(f"{i + 1:2d} ID:{received.arbitration_id:#x} gap:{gap:.3f}s")

task.stop()
sender.shutdown()
receiver.shutdown()