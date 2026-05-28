from fastapi import Depends, HTTPException, status
from ros.node import RoboheadWebNode

_node: RoboheadWebNode | None = None

def set_global_node(node: RoboheadWebNode):
    global _node
    _node = node

def get_node() -> RoboheadWebNode:
    if _node is None:
        raise HTTPException(status_code=503, detail="ROS node not initialized")
    return _node

def get_state(node: RoboheadWebNode = Depends(get_node)):
    return node.state

def get_canvas(node: RoboheadWebNode = Depends(get_node)):
    return node.canvas