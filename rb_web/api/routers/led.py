from fastapi import APIRouter, Depends
from api.deps import get_node
from api.models import APIResponse, LEDColorRequest, LEDPaletteRequest, LEDManualRequest
from utils.color import parse_color

router = APIRouter(prefix="/api/led", tags=["led"])

@router.post("/mode", response_model=APIResponse)
async def set_led_mode(mode: int, node=Depends(get_node)):
    from robohead_interfaces.srv import SimpleCommand
    return await node.call_service("led_mode", SimpleCommand.Request(data=mode))

@router.post("/brightness", response_model=APIResponse)
async def set_led_brightness(value: int, node=Depends(get_node)):
    from robohead_interfaces.srv import SimpleCommand
    return await node.call_service("led_brightness", SimpleCommand.Request(data=int(255 * max(0, min(100, value)) / 100)))

@router.post("/color", response_model=APIResponse)
async def set_led_color(req: LEDColorRequest, node=Depends(get_node)):
    from robohead_interfaces.srv import Color as ColorSrv
    r, g, b = parse_color(req.color)
    return await node.call_service("led_color", ColorSrv.Request(red=r, green=g, blue=b))

@router.post("/palette", response_model=APIResponse)
async def set_led_palette(req: LEDPaletteRequest, node=Depends(get_node)):
    from robohead_interfaces.srv import ColorPalette
    a, b = parse_color(req.color_a), parse_color(req.color_b)
    srv = ColorPalette.Request()
    srv.color_a.red, srv.color_a.green, srv.color_a.blue = a
    srv.color_b.red, srv.color_b.green, srv.color_b.blue = b
    return await node.call_service("led_palette", srv)

@router.post("/manual", response_model=APIResponse)
async def set_led_manual(req: LEDManualRequest, node=Depends(get_node)):
    from robohead_interfaces.msg import ColorArray, Color as ColorMsg
    msg = ColorArray()
    for raw in req.colors[:12]:
        r, g, b = parse_color(raw)
        c = ColorMsg(); c.red, c.green, c.blue = r, g, b
        msg.colors.append(c)
    while len(msg.colors) < 12:
        msg.colors.append(ColorMsg())
    node.pub_led_manual.publish(msg)
    return APIResponse(ok=True)