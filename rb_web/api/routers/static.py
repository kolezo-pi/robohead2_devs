import asyncio
from fastapi import APIRouter, Request, Depends
from fastapi.responses import FileResponse, StreamingResponse
from api.deps import get_node
from config import settings
from utils.image import encode_jpeg, image_msg_to_bgr

router = APIRouter()

@router.get("/")
async def index():
    return FileResponse(settings.static_dir / "index.html")

@router.get("/app.js")
async def app_js():
    return FileResponse(settings.static_dir / "app.js", media_type="application/javascript")

@router.get("/styles.css")
async def styles_css():
    return FileResponse(settings.static_dir / "styles.css", media_type="text/css")

@router.get("/camera.mjpg")
async def camera_stream(request: Request, node=Depends(get_node)):
    async def generate():
        last_frame_time = 0
        while not await request.is_disconnected():
            with node.state.lock:
                camera_msg = node.state.camera
            frame = image_msg_to_bgr(camera_msg) if camera_msg else None
            if frame is not None:
                jpeg = encode_jpeg(frame, settings.camera_max_width, settings.camera_quality)
                if jpeg:
                    yield b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(jpeg)).encode() + b"\r\n\r\n" + jpeg + b"\r\n"
            await asyncio.sleep(0.05)
    return StreamingResponse(generate(), media_type="multipart/x-mixed-replace; boundary=frame",
                             headers={"Cache-Control": "no-store"})