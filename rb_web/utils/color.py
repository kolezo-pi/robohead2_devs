from typing import Any

def clamp(value: Any, low: int, high: int) -> int:
    return max(low, min(high, int(value)))

def parse_color(value: Any) -> tuple[int, int, int]:
    if isinstance(value, str):
        value = value.strip()
        if value.startswith('#') and len(value) == 7:
            return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)
    if isinstance(value, (list, tuple)) and len(value) >= 3:
        return clamp(value[0], 0, 255), clamp(value[1], 0, 255), clamp(value[2], 0, 255)
    return 255, 255, 255