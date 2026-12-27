import can

sender = can.Bus(interface="virtual",channel="lession1")
receiver = can.Bus(interface="virtual",channel="lession1")

message = can.Message(
    arbitration_id=0x7ff,
    data=[0x11, 0x22, 0x33, 0x44],
    is_extended_id=False,
    check=True
    
)

sender.send(message)
print("sent",message)

received=receiver.recv(timeout=.001)
print("received",received)

sender.shutdown()
receiver.shutdown()
