"""MediaPipe Tasks API hand landmark detection with palm-normalized metrics."""

import math
from pathlib import Path
import urllib.request
import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)
MODEL_PATH = Path.home() / ".airos_hand_landmarker.task"

HAND_CONNECTIONS = (
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
)


def _ensure_model(path: Path = MODEL_PATH) -> str:
    if not path.exists():
        urllib.request.urlretrieve(MODEL_URL, str(path))
    return str(path)


class HandDetector:
    """Extracts 21 hand landmarks, finger states, and scale-invariant ratios."""

    TIP_IDS = (4, 8, 12, 16, 20)

    def __init__(
        self,
        max_hands: int = 1,
        detection_conf: float = 0.75,
        tracking_conf: float = 0.75,
    ) -> None:
        model_file = _ensure_model()
        base_options = mp_python.BaseOptions(model_asset_path=model_file)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=detection_conf,
            min_hand_presence_confidence=detection_conf,
            min_tracking_confidence=tracking_conf,
        )
        self.landmarker = vision.HandLandmarker.create_from_options(options)
        self.results = None
        self.landmarks: list[tuple[int, int, int]] = []
        self.handedness: str = "Right"
        self._timestamp_ms: int = 0

    def find_hands(self, frame, draw: bool = True):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        self._timestamp_ms += 33
        self.results = self.landmarker.detect_for_video(mp_image, self._timestamp_ms)

        if self.results.hand_landmarks:
            h, w, _ = frame.shape
            for idx, hand_lms in enumerate(self.results.hand_landmarks):
                if draw:
                    pts = [(int(lm.x * w), int(lm.y * h)) for lm in hand_lms]
                    for start, end in HAND_CONNECTIONS:
                        cv2.line(frame, pts[start], pts[end], (255, 140, 0), 2)
                    for cx, cy in pts:
                        cv2.circle(frame, (cx, cy), 3, (0, 220, 255), cv2.FILLED)
                if self.results.handedness and idx < len(self.results.handedness):
                    self.handedness = self.results.handedness[idx][0].category_name
        return frame

    def get_positions(self, frame) -> list[tuple[int, int, int]]:
        self.landmarks = []
        if not self.results or not self.results.hand_landmarks:
            return self.landmarks

        h, w, _ = frame.shape
        primary_hand = self.results.hand_landmarks[0]
        for lm_id, lm in enumerate(primary_hand):
            self.landmarks.append((lm_id, int(lm.x * w), int(lm.y * h)))
        return self.landmarks

    def palm_size(self) -> float:
        """Returns pixel distance between wrist (0) and middle finger MCP (9)."""
        if len(self.landmarks) < 10:
            return 100.0
        _, x0, y0 = self.landmarks[0]
        _, x9, y9 = self.landmarks[9]
        return max(math.hypot(x9 - x0, y9 - y0), 1.0)

    def fingers_up(self) -> list[int]:
        """Returns [Thumb, Index, Middle, Ring, Pinky] state (1=up, 0=down)."""
        if len(self.landmarks) < 21:
            return [0, 0, 0, 0, 0]

        fingers = []
        thumb_tip_x = self.landmarks[self.TIP_IDS[0]][1]
        thumb_ip_x = self.landmarks[self.TIP_IDS[0] - 1][1]
        if self.handedness == "Right":
            fingers.append(1 if thumb_tip_x < thumb_ip_x else 0)
        else:
            fingers.append(1 if thumb_tip_x > thumb_ip_x else 0)

        for idx in range(1, 5):
            tip_y = self.landmarks[self.TIP_IDS[idx]][2]
            pip_y = self.landmarks[self.TIP_IDS[idx] - 2][2]
            fingers.append(1 if tip_y < pip_y else 0)

        return fingers

    def normalized_distance(
        self, id1: int, id2: int, frame=None, draw: bool = True
    ) -> tuple[float, tuple[int, int]]:
        """Returns (distance / palm_size, (mid_x, mid_y)) for distance-invariant gestures."""
        _, x1, y1 = self.landmarks[id1]
        _, x2, y2 = self.landmarks[id2]
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        px_dist = math.hypot(x2 - x1, y2 - y1)
        ratio = px_dist / self.palm_size()

        if frame is not None and draw:
            cv2.line(frame, (x1, y1), (x2, y2), (255, 0, 255), 2)
            cv2.circle(frame, (cx, cy), 6, (0, 255, 120), cv2.FILLED)

        return ratio, (cx, cy)

    def close(self) -> None:
        self.landmarker.close()