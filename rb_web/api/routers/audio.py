import asyncio
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from api.deps import get_node, get_state
from api.models import APIResponse, TTSRequest, VolumeRequest

router = APIRouter(prefix="/api", tags=["audio"])

@router.post("/tts", response_model=APIResponse)
async def text_to_speech(req: TTSRequest, node=Depends(get_node)):
    from robohead_interfaces.srv import Speak
    voices = {"aidar": 0, "baya": 1, "kseniya": 2, "eugene": 3, "xenia": 4}
    speak_req = Speak.Request()
    speak_req.text = req.text
    speak_req.voice = int(voices.get(req.voice, req.voice if isinstance(req.voice, int) else 3))
    speak_req.path_to_save = req.path_to_save
    speak_req.put_accent = req.put_accent
    speak_req.put_yo = req.put_yo
    speak_req.play = req.play
    return await node.call_service("speak", speak_req, timeout=20.0)

@router.post("/volume", response_model=APIResponse)
async def set_volume(req: VolumeRequest, node=Depends(get_node)):
    from robohead_interfaces.srv import SimpleCommand
    vol_req = SimpleCommand.Request()
    vol_req.data = req.value
    return await node.call_service("set_volume", vol_req)

@router.websocket("/audio_ws")
async def audio_stream(ws: WebSocket, node=Depends(get_node), state=Depends(get_state)):
    await ws.accept()
    await ws.send_json({"type": "config", "sampleRate": 16000})
    last_seq = -1
    try:
        while True:
            seq, chunk = state.get_audio_chunk(last_seq)
            if chunk:
                last_seq = seq
                await ws.send_bytes(chunk)
            await asyncio.sleep(0.01)
    except WebSocketDisconnect:
        pass