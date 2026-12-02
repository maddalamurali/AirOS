"""Unit tests for AirOS GestureEngine state transitions and debouncing."""

from unittest.mock import MagicMock
from airos.config import AirOSConfig
from airos.gesture_engine import GestureEngine


def _mock_detector(fingers, landmarks=None, palm=100.0, norm_dist=0.5):
    det = MagicMock()
    det.fingers_up.return_value = fingers
    det.palm_size.return_value = palm
    det.normalized_distance.return_value = (norm_dist, (200, 200))
    if landmarks is None:
        landmarks = [(i, 200, 200) for i in range(21)]
    det.landmarks = landmarks
    return det


def test_debounce_requires_consecutive_frames():
    cfg = AirOSConfig(gesture_debounce_frames=3)
    ctrl = MagicMock(is_dragging=False)
    engine = GestureEngine(cfg, ctrl)

    det = _mock_detector([0, 1, 0, 0, 0])
    assert engine.process(det, now=1.0)[0] == "IDLE"
    assert engine.process(det, now=1.03)[0] == "IDLE"
    assert engine.process(det, now=1.06)[0] == "CURSOR"
    ctrl.move_cursor.assert_called_once()


def test_two_finger_pinch_triggers_left_click():
    cfg = AirOSConfig(gesture_debounce_frames=1, pinch_enter_ratio=0.30, click_cooldown=0.2)
    ctrl = MagicMock(is_dragging=False)
    engine = GestureEngine(cfg, ctrl)

    det = _mock_detector([0, 1, 1, 0, 0], norm_dist=0.18)
    mode, _ = engine.process(det, now=2.0)
    assert mode == "LEFT CLICK"
    ctrl.left_click.assert_called_once()


def test_pointer_pinch_hold_engages_and_releases_drag():
    cfg = AirOSConfig(gesture_debounce_frames=1, pinch_enter_ratio=0.30, pinch_exit_ratio=0.40, drag_hold_delay=0.25)
    ctrl = MagicMock(is_dragging=False)
    engine = GestureEngine(cfg, ctrl)

    # Frame 1: Start pinch
    det_pinch = _mock_detector([0, 1, 0, 0, 0], norm_dist=0.20)
    engine.process(det_pinch, now=1.0)
    ctrl.start_drag.assert_not_called()

    # Frame 2: Hold past drag_hold_delay
    engine.process(det_pinch, now=1.35)
    ctrl.start_drag.assert_called_once()
    ctrl.is_dragging = True

    # Frame 3: Release pinch past exit_thresh
    det_release = _mock_detector([0, 1, 0, 0, 0], norm_dist=0.50)
    engine.process(det_release, now=1.50)
    ctrl.end_drag.assert_called_once()