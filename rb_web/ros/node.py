import cv2
import asyncio
import threading
import logging
import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, BatteryState
from std_msgs.msg import Int32
from robohead_interfaces.msg import AudioData, ColorArray, TouchEvent, Color as ColorMsg
from robohead_interfaces.srv import (
    Color as ColorSrv, ColorPalette, Move, PlayMedia, SimpleCommand, Speak
)
from .state import RobotState
from .canvas import CanvasManager
from utils.image import image_msg_to_bgr
from config import settings

logger = logging.getLogger(__name__)

class RoboheadWebNode(Node):
    def __init__(self):
        super().__init__("robohead_web_node")
        
        self.pub_display = self.create_publisher(Image, "/robohead/media_driver/stream", 1)
        self.pub_led_manual = self.create_publisher(ColorArray, "/robohead/respeaker_driver/set_color_manual", 10)
        
        self._service_clients = {}
        for name, srv_type, topic in [
            ("neck", Move, "/robohead/neck_driver/neck_set_angle"),
            ("ears", Move, "/robohead/ears_driver/ears_set_angle"),
            ("speak", Speak, "/robohead/silero_tts/speak"),
            ("play_media", PlayMedia, "/robohead/media_driver/play_media"),
            ("set_volume", SimpleCommand, "/robohead/media_driver/set_volume"),
            ("led_mode", SimpleCommand, "/robohead/respeaker_driver/set_mode"),
            ("led_brightness", SimpleCommand, "/robohead/respeaker_driver/set_brightness"),
            ("led_color", ColorSrv, "/robohead/respeaker_driver/set_color_all"),
            ("led_palette", ColorPalette, "/robohead/respeaker_driver/set_color_palette"),
        ]:
            self._service_clients[name] = self.create_client(srv_type, topic)
        
        self.state = RobotState()
        self.canvas = CanvasManager()
        self.ws_clients: set = set()
        
        # 📷 Флаг зеркалирования камеры
        self.mirror_camera = False
        self.mirror_lock = threading.Lock()
        
        self.create_subscription(Image, "/robohead/usb_cam/image_raw", self.state.update_camera, 1)
        self.create_subscription(BatteryState, "/robohead/sensor_driver/battery", self.state.update_battery, 10)
        self.create_subscription(Int32, "/robohead/respeaker_driver/doa", self.state.update_doa, 10)
        self.create_subscription(AudioData, "/robohead/respeaker_driver/audio/main", self._on_audio, 20)
        self.create_subscription(TouchEvent, "/robohead/media_driver/touchscreen", self.state.update_touch, 10)
    
    def _on_audio(self, msg: AudioData):
        data = np.asarray(msg.data, dtype=np.int16).tobytes()
        self.state.push_audio(data)
    
    def publish_canvas(self):
        msg = Image()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.height = self.canvas.height
        msg.width = self.canvas.width
        msg.encoding = "rgb8"
        msg.is_bigendian = 0
        msg.step = self.canvas.width * 3
        msg.data = self.canvas.get_canvas_bytes()
        self.pub_display.publish(msg)
    
    def mirror_camera_frame(self) -> bool:
        with self.state.lock:
            msg = self.state.camera
        if msg is None:
            return False
        try:
            frame = image_msg_to_bgr(msg)
            if frame is None:
                return False
            ch, cw = self.canvas.height, self.canvas.width
            h, w = frame.shape[:2]
            scale = min(cw / w, ch / h)
            nw, nh = int(w * scale), int(h * scale)
            resized = cv2.resize(frame, (nw, nh), interpolation=cv2.INTER_LINEAR)
            x_off, y_off = (cw - nw) // 2, (ch - nh) // 2
            
            with self.canvas.lock:
                self.canvas.canvas[:, :] = 0
                self.canvas.canvas[y_off:y_off+nh, x_off:x_off+nw] = resized
            self.publish_canvas()
            return True
        except Exception as e:
            self.get_logger().error(f"Mirror error: {e}")
            return False
    
    async def call_service(self, client_name: str, request, timeout: float = 4.0):
        client = self._service_clients.get(client_name)
        if not client:
            return {"ok": False, "error": "unknown_service"}
        
        # Быстрая проверка готовности
        ready = await asyncio.to_thread(client.service_is_ready)
        if not ready:
            await asyncio.to_thread(client.wait_for_service, timeout_sec=0.3)
            if not await asyncio.to_thread(client.service_is_ready):
                return {"ok": False, "error": "service_unavailable"}
        
        future = client.call_async(request)
        start = asyncio.get_event_loop().time()
        while not future.done():
            if asyncio.get_event_loop().time() - start > timeout:
                return {"ok": False, "error": "timeout"}
            await asyncio.sleep(0.02)
        
        try:
            result = future.result()
            return {"ok": True, "data": int(getattr(result, "data", 0)) if result else None}
        except Exception as e:
            return {"ok": False, "error": str(e)}