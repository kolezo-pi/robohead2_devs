import asyncio
import signal
import threading
import rclpy
from contextlib import asynccontextmanager
from fastapi import FastAPI
import uvicorn

from config import settings
from ros.node import RoboheadWebNode
from api.deps import set_global_node
from api.routers import status, motion, audio, media, led, draw, display, static

@asynccontextmanager
async def lifespan(app: FastAPI):
    rclpy.init()
    node = RoboheadWebNode()
    executor = rclpy.executors.MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    ros_thread = threading.Thread(target=executor.spin, daemon=True)
    ros_thread.start()
    set_global_node(node)
    
    # Запуск фоновых задач FastAPI
    app._mirror_task = asyncio.create_task(mirror_loop(node))
    
    yield
    
    app._mirror_task.cancel()
    try: await app._mirror_task
    except asyncio.CancelledError: pass
    executor.shutdown()
    node.destroy_node()
    rclpy.shutdown()

async def mirror_loop(node: RoboheadWebNode):
    while True:
        with node.mirror_lock:
            enabled = node.mirror_camera
        if enabled:
            node.mirror_camera_frame()
            await asyncio.sleep(1/30)
        else:
            await asyncio.sleep(0.5)

app = FastAPI(title="Robohead Web API", lifespan=lifespan)
app.include_router(status.router)
app.include_router(motion.router)
app.include_router(audio.router)
app.include_router(media.router)
app.include_router(led.router)
app.include_router(draw.router)
app.include_router(display.router)
app.include_router(static.router)

def run():
    uvicorn.run(app, host=settings.host, port=settings.port, log_level="info")

if __name__ == "__main__":
    run()