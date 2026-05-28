import threading
from dataclasses import dataclass, field
from typing import Any
from sensor_msgs.msg import BatteryState, Image
from std_msgs.msg import Int32
from robohead_interfaces.msg import TouchEvent

@dataclass
class RobotState:
    lock: threading.Lock = field(default_factory=threading.Lock)
    
    camera: Image | None = None
    battery: BatteryState | None = None
    doa: Int32 | None = None
    audio_data: bytes = b""
    audio_seq: int = 0
    touches: dict[int, TouchEvent] = field(default_factory=dict)
    
    def update_camera(self, msg: Image) -> None:
        with self.lock: self.camera = msg
    def update_battery(self, msg: BatteryState) -> None:
        with self.lock: self.battery = msg
    def update_doa(self, msg: Int32) -> None:
        with self.lock: self.doa = msg
    
    def push_audio(self, data: bytes) -> tuple[int, bytes]:
        with self.lock:
            self.audio_data = data
            self.audio_seq += 1
            return self.audio_seq, data
    
    def get_audio_chunk(self, last_seq: int) -> tuple[int, bytes]:
        with self.lock:
            seq = self.audio_seq
            return (seq, self.audio_data) if seq != last_seq else (seq, b"")
    
    def update_touch(self, msg: TouchEvent) -> None:
        with self.lock:
            tid = int(msg.tracking_id)
            if msg.state == "up":
                self.touches.pop(tid, None)
            else:
                self.touches[tid] = msg
    
    def get_status_dict(self) -> dict[str, Any]:
        with self.lock:
            bat, doa, touches = self.battery, self.doa, list(self.touches.values())
        return {
            "battery": None if bat is None else {
                "voltage": round(float(bat.voltage), 3),
                "current": round(float(bat.current), 3),
                "status": int(bat.power_supply_status),
                "present": bool(bat.present),
            },
            "doa": None if doa is None else int(doa.data),
            "touches": [
                {"slot": int(t.slot), "tracking_id": int(t.tracking_id),
                 "x": int(t.x), "y": int(t.y), "state": str(t.state)}
                for t in touches
            ],
        }