from fastapi import APIRouter, Depends
from api.deps import get_node
from api.models import APIResponse, DisplayCameraRequest

router = APIRouter(prefix="/api/display", tags=["display"])

@router.post("/camera", response_model=APIResponse)
async def toggle_camera_display(req: DisplayCameraRequest, node=Depends(get_node)):
    with node.state.lock:
        camera_available = node.state.camera is not None
    if req.enable and not camera_available:
        return APIResponse(ok=False, error="camera_not_available")
    
    with node.mirror_lock:
        node.mirror_camera = req.enable
    
    if req.enable:
        node.mirror_camera_frame()
    return APIResponse(ok=True, data={"mirror_camera": req.enable})