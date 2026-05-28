import logging
from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, Form
from fastapi.responses import JSONResponse
from api.deps import get_node
from api.models import APIResponse, MediaRequest
from config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["media"])

@router.post("/media", response_model=APIResponse)
async def play_media(req: MediaRequest, node=Depends(get_node)):
    from robohead_interfaces.srv import PlayMedia
    play_req = PlayMedia.Request()
    play_req.path_to_video_file = req.video_path
    play_req.path_to_audio_file = req.audio_path
    play_req.loop = req.loop
    return await node.call_service("play_media", play_req)

@router.post("/media/upload")
async def upload_media(file: UploadFile = Form(...), loop: bool = Form(False), node=Depends(get_node)):
    try:
        content = await file.read()
        ext = Path(file.filename or "").suffix.lower() or ".bin"
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        saved_path = settings.upload_dir / f"media{ext}"
        with open(saved_path, "wb") as f:
            f.write(content)
        logger.info(f"Uploaded: {saved_path} ({len(content)} bytes), loop={loop}")
        
        from robohead_interfaces.srv import PlayMedia
        play_req = PlayMedia.Request()
        play_req.path_to_video_file = str(saved_path)
        play_req.path_to_audio_file = str(saved_path)
        play_req.loop = loop
        result = await node.call_service("play_media", play_req, timeout=10.0)
        return JSONResponse({"ok": True, "path": str(saved_path), "loop": loop, "size": len(content), **result})
    except Exception as e:
        logger.error(f"Upload error: {e}")
        return JSONResponse({"ok": False, "error": str(e)}, status_code=500)