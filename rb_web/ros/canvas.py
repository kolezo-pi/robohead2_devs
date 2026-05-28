import threading
import cv2
import numpy as np
from utils.color import parse_color, clamp
from config import settings

class CanvasManager:
    def __init__(self):
        self.width = settings.canvas_width
        self.height = settings.canvas_height
        self.lock = threading.Lock()
        self.history_lock = threading.Lock()
        self.canvas = np.full((self.height, self.width, 3), 255, dtype=np.uint8)
        self.history: list[dict] = [{"type": "clear", "color": "#ffffff"}]
    
    def clear(self, color: tuple[int, int, int] = (255, 255, 255)) -> dict:
        with self.lock:
            self.canvas[:, :] = color
        cmd = {"type": "clear", "color": f"#{color[0]:02x}{color[1]:02x}{color[2]:02x}"}
        with self.history_lock:
            self.history.clear()
            self.history.append(cmd)
        return cmd
    
    def draw_line(self, x0, y0, x1, y1, color, size) -> dict:
        x0, x1 = clamp(x0, 0, self.width-1), clamp(x1, 0, self.width-1)
        y0, y1 = clamp(y0, 0, self.height-1), clamp(y1, 0, self.height-1)
        thickness = max(1, int(size) * 2)
        
        with self.lock:
            cv2.line(self.canvas, (x0, y0), (x1, y1), color, thickness=thickness, lineType=cv2.LINE_AA)
        
        cmd = {"type": "draw", "x0": x0, "y0": y0, "x1": x1, "y1": y1,
               "color": f"#{color[0]:02x}{color[1]:02x}{color[2]:02x}", "size": size}
        with self.history_lock:
            self.history.append(cmd)
            if len(self.history) > settings.max_history_len:
                self.history = self.history[-settings.max_history_len:]
        return cmd
    
    def get_canvas_bytes(self) -> bytes:
        with self.lock:
            return self.canvas.tobytes()
    
    def get_history_snapshot(self) -> list[dict]:
        with self.history_lock:
            return list(self.history)