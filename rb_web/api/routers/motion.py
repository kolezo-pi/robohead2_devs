from fastapi import APIRouter, Depends
from robohead_interfaces.srv import Move
from api.deps import get_node
from api.models import APIResponse, NeckRequest, EarsRequest
from utils.color import clamp

router = APIRouter(prefix="/api", tags=["motion"])

@router.post("/neck", response_model=APIResponse)
async def control_neck(req: NeckRequest, node=Depends(get_node)):
    move_req = Move.Request()
    move_req.angle_a = clamp(req.vertical, -30, 30)
    move_req.angle_b = clamp(req.horizontal, -30, 30)
    move_req.duration = req.duration
    node._clients["neck"].call_async(move_req)
    return APIResponse(ok=True)

@router.post("/ears", response_model=APIResponse)
async def control_ears(req: EarsRequest, node=Depends(get_node)):
    move_req = Move.Request()
    move_req.angle_a = clamp(req.left, -90, 90)
    move_req.angle_b = clamp(req.right, -90, 90)
    move_req.duration = req.duration
    return await node.call_service("ears", move_req)