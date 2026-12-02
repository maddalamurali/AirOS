"""Debounced gesture state machine with Schmitt-trigger hysteresis and drag support."""

from collections import deque
import numpy as np


class GestureEngine:
    """Translates raw hand geometry into stable, debounced OS actions."""

    def __init__(self, cfg, controller) -> None:
        self.cfg = cfg
        self.ctrl = controller

        # Debounce tracking
        self._raw_pose: str = "IDLE"
        self._pose_streak: int = 0
        self.stable_pose: str = "IDLE"

        # Hysteresis & gesture states
        self._pinch_active: bool = False
        self._pinch_start_time: float | None = None
        self._right_pinch_active: bool = False
        self._fist_start_time: float | None = None
        self._prev_scroll_y: int | None = None
        self._wrist_history: deque[int] = deque(maxlen=cfg.swipe_history_len)

        # Cooldown timestamps
        self._last_click_time: float = 0.0
        self._last_tab_time: float = 0.0
        self._last_media_time: float = 0.0

    def _classify_raw_pose(self, fingers: list[int]) -> str:
        if fingers == [0, 1, 0, 0, 0]:
            return "POINTER"
        if fingers == [0, 1, 1, 0, 0]:
            return "TWO_FINGER"
        if fingers == [0, 1, 1, 1, 0]:
            return "THREE_FINGER"
        if fingers == [1, 1, 0, 0, 0]:
            return "VOLUME"
        if fingers == [1, 1, 1, 1, 1]:
            return "OPEN_PALM"
        if fingers == [0, 0, 0, 0, 0]:
            return "FIST"
        return "IDLE"

    def _update_debounced_pose(self, raw_pose: str) -> str:
        if raw_pose == self._raw_pose:
            self._pose_streak += 1
        else:
            self._raw_pose = raw_pose
            self._pose_streak = 1

        if self._pose_streak >= self.cfg.gesture_debounce_frames:
            self.stable_pose = raw_pose
        return self.stable_pose

    def reset(self) -> None:
        """Safely releases any active mouse drag and clears transient states."""
        self.ctrl.end_drag()
        self._pinch_active = False
        self._pinch_start_time = None
        self._right_pinch_active = False
        self._fist_start_time = None
        self._prev_scroll_y = None
        self._wrist_history.clear()
        self.stable_pose = "IDLE"

    def process(self, detector, now: float, frame=None) -> tuple[str, int | None]:
        """Evaluates one frame of hand landmarks and dispatches actions."""
        if not detector.landmarks:
            self.reset()
            return "NO HAND", None

        fingers = detector.fingers_up()
        pose = self._update_debounced_pose(self._classify_raw_pose(fingers))

        _, wrist_x, _ = detector.landmarks[0]
        _, index_x, index_y = detector.landmarks[8]
        _, middle_x, middle_y = detector.landmarks[12]
        palm = detector.palm_size()

        # Release drag if hand leaves POINTER mode
        if pose != "POINTER" and self.ctrl.is_dragging:
            self.ctrl.end_drag()
            self._pinch_active = False
            self._pinch_start_time = None

        # 1. POINTER: Cursor Move + Thumb-Index Pinch for Left Click / Hold-to-Drag
        if pose == "POINTER":
            self._prev_scroll_y = None
            self._fist_start_time = None
            self._wrist_history.clear()

            # Check thumb-to-index-PIP pinch ratio for click & drag while pointing
            pinch_ratio, _ = detector.normalized_distance(4, 6, frame=None, draw=False)
            enter_thresh = self.cfg.pinch_enter_ratio
            exit_thresh = self.cfg.pinch_exit_ratio

            if not self._pinch_active and pinch_ratio < enter_thresh:
                self._pinch_active = True
                self._pinch_start_time = now
            elif self._pinch_active and pinch_ratio > exit_thresh:
                # Released pinch: if held briefly, finish drag; if quick tap, trigger click
                if self.ctrl.is_dragging:
                    self.ctrl.end_drag()
                elif (
                    self._pinch_start_time is not None
                    and now - self._last_click_time > self.cfg.click_cooldown
                ):
                    self.ctrl.left_click()
                    self._last_click_time = now
                self._pinch_active = False
                self._pinch_start_time = None

            if (
                self._pinch_active
                and self._pinch_start_time is not None
                and (now - self._pinch_start_time) >= self.cfg.drag_hold_delay
            ):
                self.ctrl.start_drag()

            self.ctrl.move_cursor(index_x, index_y)
            if self.ctrl.is_dragging:
                return "DRAGGING", None
            return ("PINCH HOLD" if self._pinch_active else "CURSOR"), None

        # 2. TWO_FINGER: Pinch to Left-Click OR Spread to Vertical Scroll
        if pose == "TWO_FINGER":
            self._fist_start_time = None
            self._wrist_history.clear()
            ratio, _ = detector.normalized_distance(8, 12, frame=frame, draw=frame is not None)

            if ratio < self.cfg.pinch_enter_ratio:
                self._prev_scroll_y = None
                if now - self._last_click_time > self.cfg.click_cooldown:
                    self.ctrl.left_click()
                    self._last_click_time = now
                return "LEFT CLICK", None

            avg_y = (index_y + middle_y) // 2
            if self._prev_scroll_y is not None:
                dy = avg_y - self._prev_scroll_y
                if abs(dy) > 2:
                    self.ctrl.scroll(dy)
            self._prev_scroll_y = avg_y
            return "SCROLL", None

        # 3. THREE_FINGER: Index + Middle close together -> Right Click
        if pose == "THREE_FINGER":
            self._prev_scroll_y = None
            self._fist_start_time = None
            self._wrist_history.clear()
            ratio, _ = detector.normalized_distance(8, 12, frame=frame, draw=frame is not None)
            if (
                ratio < self.cfg.pinch_enter_ratio
                and not self._right_pinch_active
                and now - self._last_click_time > self.cfg.click_cooldown
            ):
                self.ctrl.right_click()
                self._right_pinch_active = True
                self._last_click_time = now
                return "RIGHT CLICK", None
            if ratio > self.cfg.pinch_exit_ratio:
                self._right_pinch_active = False
            return "3-FINGER READY", None

        # 4. VOLUME: Thumb + Index span mapped smoothly to 0-100%
        if pose == "VOLUME":
            self._prev_scroll_y = None
            self._fist_start_time = None
            self._wrist_history.clear()
            span_ratio, _ = detector.normalized_distance(4, 8, frame=frame, draw=frame is not None)
            vol_pct = np.interp(
                span_ratio, (self.cfg.volume_min_ratio, self.cfg.volume_max_ratio), (0, 100)
            )
            applied_vol = self.ctrl.set_volume_percentage(vol_pct)
            return "VOLUME", applied_vol

        # 5. OPEN_PALM: Scale-invariant horizontal swipe for tab switching
        if pose == "OPEN_PALM":
            self._prev_scroll_y = None
            self._fist_start_time = None
            self._wrist_history.append(wrist_x)
            swipe_threshold = palm * self.cfg.swipe_palm_multiplier

            if (
                len(self._wrist_history) == self.cfg.swipe_history_len
                and now - self._last_tab_time > self.cfg.tab_switch_cooldown
            ):
                delta_x = self._wrist_history[-1] - self._wrist_history[0]
                if delta_x > swipe_threshold:
                    self.ctrl.switch_tab("next")
                    self._last_tab_time = now
                    self._wrist_history.clear()
                    return "NEXT TAB", None
                if delta_x < -swipe_threshold:
                    self.ctrl.switch_tab("prev")
                    self._last_tab_time = now
                    self._wrist_history.clear()
                    return "PREV TAB", None
            return "SWIPE READY", None

        # 6. FIST: Hold briefly to toggle Media Play/Pause
        if pose == "FIST":
            self._prev_scroll_y = None
            self._wrist_history.clear()
            if self._fist_start_time is None:
                self._fist_start_time = now
            elif (
                now - self._fist_start_time >= self.cfg.fist_hold_required
                and now - self._last_media_time > self.cfg.media_toggle_cooldown
            ):
                self.ctrl.toggle_media()
                self._last_media_time = now
                self._fist_start_time = None
                return "PLAY / PAUSE", None
            return "MEDIA HOLD", None

        self._prev_scroll_y = None
        self._fist_start_time = None
        self._wrist_history.clear()
        return "IDLE", None