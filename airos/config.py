"""Configuration management with persistent JSON profile support."""

from dataclasses import asdict, dataclass
import json
from pathlib import Path

PROFILE_PATH = Path.home() / ".airos_profile.json"


@dataclass
class AirOSConfig:
    camera_index: int = 0
    cam_width: int = 640
    cam_height: int = 480

    # Active control box margins (pixels)
    frame_reduction_x: int = 110
    frame_reduction_y: int = 90

    # Adaptive EMA cursor smoothing
    smoothening_min: float = 3.5
    smoothening_max: float = 8.5
    velocity_threshold: float = 45.0

    # Scale-invariant thresholds (normalized by palm size: wrist 0 to middle MCP 9)
    pinch_enter_ratio: float = 0.28
    pinch_exit_ratio: float = 0.36
    volume_min_ratio: float = 0.25
    volume_max_ratio: float = 1.45

    # Swipe & scroll sensitivity
    swipe_history_len: int = 6
    swipe_palm_multiplier: float = 1.15
    scroll_sensitivity: int = 20

    # Debounce & cooldown timers (seconds / frames)
    gesture_debounce_frames: int = 3
    click_cooldown: float = 0.40
    drag_hold_delay: float = 0.28
    tab_switch_cooldown: float = 0.85
    media_toggle_cooldown: float = 1.20
    fist_hold_required: float = 0.50

    # MediaPipe confidence & runtime flags
    min_detection_confidence: float = 0.75
    min_tracking_confidence: float = 0.75
    show_hud: bool = True

    @classmethod
    def load(cls, path: Path = PROFILE_PATH) -> "AirOSConfig":
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                valid_keys = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
                return cls(**valid_keys)
            except Exception:
                pass
        cfg = cls()
        cfg.save(path)
        return cfg

    def save(self, path: Path = PROFILE_PATH) -> None:
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")