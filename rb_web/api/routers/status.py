from fastapi import APIRouter, Depends
from api.deps import get_state
from api.models import APIResponse

router = APIRouter(prefix="/api", tags=["status"])

@router.get("/status", response_model=APIResponse)
async def get_robot_status(state=Depends(get_state)):
    return APIResponse(ok=True, data=state.get_status_dict())