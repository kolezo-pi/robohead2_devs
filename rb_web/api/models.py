from pydantic import BaseModel, Field
from typing import Literal, Any

class NeckRequest(BaseModel):
    vertical: float = Field(-30, ge=-30, le=30)
    horizontal: float = Field(0, ge=-30, le=30)
    duration: float = Field(0.08, gt=0)

class EarsRequest(BaseModel):
    left: float = Field(0, ge=-90, le=90)
    right: float = Field(0, ge=-90, le=90)
    duration: float = Field(0.25, gt=0)

class TTSRequest(BaseModel):
    text: str
    voice: Literal["aidar", "baya", "kseniya", "eugene", "xenia"] | int = "eugene"
    path_to_save: str = ""
    put_accent: bool = True
    put_yo: bool = True
    play: bool = True

class VolumeRequest(BaseModel):
    value: int = Field(60, ge=0, le=100)

class MediaRequest(BaseModel):
    video_path: str = ""
    audio_path: str = ""
    loop: bool = False

class LEDColorRequest(BaseModel):
    color: str
class LEDPaletteRequest(BaseModel):
    color_a: str = "#24d18b"
    color_b: str = "#ff4d6d"
class LEDManualRequest(BaseModel):
    colors: list[str] = Field(default_factory=list)

class DrawRequest(BaseModel):
    x0: int; y0: int; x1: int; y1: int
    color: str = "#111111"; size: int = Field(12, ge=1)

class ClearRequest(BaseModel):
    color: str = "#ffffff"

class DisplayCameraRequest(BaseModel):
    enable: bool

class APIResponse(BaseModel):
    ok: bool
    error: str | None = None
    data: Any = None