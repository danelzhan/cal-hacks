# control_feetech.py
from scservo_sdk import *   # pip install feetech-servo-sdk
import time

PORT = "/dev/tty.usbmodem5A7A0187521"
BAUD = 1000000

# Feetech control table
ADDR_GOAL = 0x2A
ADDR_PRESENT_POS = 0x38

port = PortHandler(PORT)
packet = protocol_packet_handler()

if not port.openPort():
    raise RuntimeError("Failed to open port")
if not port.setBaudRate(BAUD):
    raise RuntimeError("Failed to set baud rate")

def set_pos_speed(servo_id, pos_0_4095, speed=500, time_ms=0):
    pos = max(0, min(4095, int(pos_0_4095)))
    spd = max(0, min(1023, int(speed)))
    t = max(0, min(0xFFFF, int(time_ms)))
    params = [
        pos & 0xFF, (pos >> 8) & 0xFF,
        t & 0xFF, (t >> 8) & 0xFF,
        spd & 0xFF, (spd >> 8) & 0xFF
    ]
    result, error = packet.writeTxRx(port, servo_id, ADDR_GOAL, len(params), bytes(params))
    if result != COMM_SUCCESS or error != 0:
        print(f"Write failed: {result=} {error=}")

def read_pos(servo_id):
    data, result, error = packet.readTxRx(port, servo_id, ADDR_PRESENT_POS, 2)
    if result != COMM_SUCCESS or error != 0:
        print(f"Read failed: {result=} {error=}")
        return None
    return data[0] | (data[1] << 8)