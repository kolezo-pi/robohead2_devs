from pathlib import Path
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8080
    canvas_width: int = 1080
    canvas_height: int = 1080
    max_history_len: int = 3000
    camera_max_width: int = 480
    camera_quality: int = 58
    upload_dir: Path = Path("/tmp/robohead_media")
    static_dir: Path = Path(__file__).parent / "static"

    class Config:
        env_prefix = "ROBOHEAD_"

settings = Settings()