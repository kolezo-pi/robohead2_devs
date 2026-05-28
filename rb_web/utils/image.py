import cv2
import numpy as np
from sensor_msgs.msg import Image

def image_msg_to_bgr(msg: Image) -> np.ndarray | None:
    enc = (msg.encoding or "").lower()
    h, w, step = int(msg.height), int(msg.width), int(msg.step)
    if h <= 0 or w <= 0:
        return None

    data = np.frombuffer(bytes(msg.data), dtype=np.uint8)
    
    if enc in ("bgr8", "rgb8"):
        rows = data[:h * step].reshape((h, step))[:, :w * 3]
        frame = rows.reshape((h, w, 3))
        return cv2.cvtColor(frame, cv2.COLOR_RGB2BGR) if enc == "rgb8" else frame
    
    if enc in ("bgra8", "rgba8"):
        rows = data[:h * step].reshape((h, step))[:, :w * 4]
        frame = rows.reshape((h, w, 4))
        return cv2.cvtColor(frame, cv2.COLOR_RGBA2BGR if enc == "rgba8" else cv2.COLOR_BGRA2BGR)
    
    if enc in ("mono8", "8uc1"):
        rows = data[:h * step].reshape((h, step))[:, :w]
        return cv2.cvtColor(rows, cv2.COLOR_GRAY2BGR)
    
    return None

def encode_jpeg(frame: np.ndarray, max_width: int, quality: int) -> bytes | None:
    h, w = frame.shape[:2]
    if w > max_width:
        scale = max_width / w
        frame = cv2.resize(frame, (max_width, int(h * scale)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    return buf.tobytes() if ok else None