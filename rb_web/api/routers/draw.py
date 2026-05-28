import asyncio
import json
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from api.deps import get_node, get_canvas
from utils.color import parse_color

router = APIRouter(prefix="/api", tags=["drawing"])

@router.websocket("/ws")
async def canvas_ws(ws: WebSocket, node=Depends(get_node), canvas=Depends(get_canvas)):
    await ws.accept()
    history = canvas.get_history_snapshot()
    if history:
        await ws.send_json({"type": "canvas_history", "commands": history})
    
    node.ws_clients.add(ws)
    
    async def status_sender():
        while not ws.closed:
            try:
                await ws.send_json({"type": "status", "data": node.state.get_status_dict()})
                await asyncio.sleep(0.5)
            except:
                break
    
    sender = asyncio.create_task(status_sender())
    try:
        async for msg in ws:
            if msg.type == "text":
                data = json.loads(msg.data)
                await handle_ws(data, ws, node, canvas)
    except WebSocketDisconnect:
        pass
    finally:
        sender.cancel()
        node.ws_clients.discard(ws)

async def handle_ws(data: dict, sender_ws, node, canvas):
    kind = data.get("type")
    if kind == "draw":
        with node.mirror_lock:
            if node.mirror_camera:
                await sender_ws.send_json({"type": "error", "error": "camera_mode_active"})
                return
        canvas.draw_line(data["x0"], data["y0"], data["x1"], data["y1"],
                         parse_color(data["color"]), int(data["size"]))
        node.publish_canvas()
        payload = json.dumps(data)
        for client in list(node.ws_clients):
            if client != sender_ws and not client.closed:
                await client.send_text(payload)
    elif kind == "clear":
        with node.mirror_lock:
            if node.mirror_camera:
                await sender_ws.send_json({"type": "error", "error": "camera_mode_active"})
                return
        canvas.clear(parse_color(data.get("color", "#ffffff")))
        node.publish_canvas()
        payload = json.dumps(data)
        for client in list(node.ws_clients):
            if client != sender_ws and not client.closed:
                await client.send_text(payload)
    elif kind == "neck":
        from robohead_interfaces.srv import Move
        req = Move.Request()
        req.angle_a = max(-30, min(30, int(data.get("vertical", 0))))
        req.angle_b = max(-30, min(30, int(data.get("horizontal", 0))))
        req.duration = float(data.get("duration", 0.08))
        node._clients["neck"].call_async(req)