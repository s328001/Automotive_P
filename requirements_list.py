"""What the ECU and test bench must do. Tests point here with @pytest.mark.req("ID").

These were written from the project's own design, after the code. They are not
a customer specification or a copy of ISO 14229.
"""

REQUIREMENTS = {
    "CAN": ("Engine data on CAN", {
        "REQ-CAN-01": "The ECU sends EngineData within 200 ms of starting.",
        "REQ-CAN-02": "EngineData is sent every 100 ms (average within 20 ms, no gap of 250 ms or more).",
        "REQ-CAN-03": "EngineData is 8 bytes long.",
        "REQ-CAN-04": "RPM, vehicle speed and coolant temperature decode correctly with the DBC file.",
    }),
    "SVC": ("Basic requests and robustness", {
        "REQ-SVC-01": "An unsupported service is rejected with 0x11.",
        "REQ-ROB-01": "A truncated request gets a negative response and does not crash the ECU.",
        "REQ-ROB-02": "An empty request gets no response.",
    }),
    "SES": ("Sessions and TesterPresent", {
        "REQ-SES-01": "A session change returns the P2 and P2* timing values.",
        "REQ-SES-02": "An unknown session is rejected with 0x12.",
        "REQ-SES-03": "Returning to the default session locks security.",
        "REQ-TP-01": "TesterPresent (3E 00) gets a positive response.",
        "REQ-TP-02": "TesterPresent with the suppress bit (3E 80) gets no response.",
        "REQ-S3-01": "A non-default session stays active for less than 5 s of silence.",
        "REQ-S3-02": "After 5 s of silence the ECU returns to the default session and locks security.",
        "REQ-S3-03": "TesterPresent keeps a non-default session active.",
    }),
    "SEC": ("Security access", {
        "REQ-SEC-01": "A secured data item cannot be read until security is unlocked.",
        "REQ-SEC-02": "A key sent without a seed is rejected with 0x24.",
        "REQ-SEC-03": "An already unlocked ECU returns an all-zero seed.",
        "REQ-SEC-04": "The third wrong key returns 0x36, and new seeds are then refused with 0x37.",
        "REQ-LOCK-01": "The lockout lasts 10 s, and changing session does not shorten it.",
        "REQ-LOCK-02": "After the lockout, attempts start again from zero.",
    }),
    "DATA": ("Data and fault codes", {
        "REQ-DID-01": "The VIN can be read in full over multi-frame transport.",
        "REQ-DID-02": "A written data item can be read back.",
        "REQ-DTC-01": "A stored fault code can be read (0x19) and cleared (0x14).",
        "REQ-DTC-02": "Fault codes are filtered by the status mask.",
        "REQ-SAFE-01": "Writing data is refused with 0x22 while the vehicle is moving.",
        "REQ-SAFE-02": "Clearing fault codes is refused while moving, and the codes are kept.",
    }),
    "NRC": ("Error codes and their priority", {
        "REQ-NRC-01": "A request with one fault returns the error code for that fault.",
        "REQ-NRC-02": "A request with several faults returns the highest-priority error code.",
        "REQ-TOOL-01": "The checker detects an ECU that runs two checks in the wrong order.",
    }),
    "LINK": ("Bench link to the C firmware", {
        "REQ-LINK-01": "A CAN frame survives the trip over UDP unchanged.",
        "REQ-LINK-02": "The UDP packet is 16 bytes, little-endian.",
        "REQ-LINK-03": "Receiving times out when nothing is sent.",
    }),
}
