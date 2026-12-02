"""Main entry point for AirOS – Touchless Computer Controller."""

import threading
import time
import cv2
import numpy as np

from airos.config import AirOSConfig
from airos.gesture_engine import GestureEngine
from airos.hand_tracker import HandDetector
from airos.os_controller import OSController
from airos.tray_app import AirOSTray


def render_hud(frame, cfg: AirOSConfig, fps: float, mode: str, volume_pct: int | None) -> None:
    cv2.rectangle(
        frame,
        (cfg.frame_reduction_x, cfg.frame_reduction_y),
        (cfg.cam_width - cfg.frame_reduction_x, cfg.cam_height - cfg.frame_reduction_y),
        (0, 210, 255),
        2,
    )

    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (cfg.cam_width, 42), (18, 22, 30), -1)
    cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)

    cv2.putText(
        frame, f"AirOS | {mode}", (14, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 235, 180), 2
    )
    cv2.putText(
        frame,
        f"FPS: {int(fps)}",
        (cfg.cam_width - 105, 28),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (220, 220, 220),
        2,
    )

    if volume_pct is not None:
        bar_x, bar_top, bar_bottom, bar_w = 28, 120, 360, 22
        fill_y = int(np.interp(volume_pct, (0, 100), (bar_bottom, bar_top)))
        cv2.rectangle(frame, (bar_x, bar_top), (bar_x + bar_w, bar_bottom), (0, 235, 180), 2)
        cv2.rectangle(frame, (bar_x, fill_y), (bar_x + bar_w, bar_bottom), (0, 235, 180), -1)
        cv2.putText(
            frame,
            f"{volume_pct}%",
            (bar_x - 6, bar_bottom + 26),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            2,
        )


def main() -> None:
    cfg = AirOSConfig.load()
    cap = cv2.VideoCapture(cfg.camera_index)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, cfg.cam_width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg.cam_height)

    if not cap.isOpened():
        raise RuntimeError(f"Unable to open camera index {cfg.camera_index}.")

    detector = HandDetector(
        max_hands=1,
        detection_conf=cfg.min_detection_confidence,
        tracking_conf=cfg.min_tracking_confidence,
    )
    controller = OSController(cfg)
    engine = GestureEngine(cfg, controller)

    state = {"paused": False, "show_hud": cfg.show_hud, "running": True}
    lock = threading.Lock()

    def on_toggle_pause(paused: bool) -> None:
        with lock:
            state["paused"] = paused
            if paused:
                engine.reset()

    def on_toggle_hud(visible: bool) -> None:
        with lock:
            state["show_hud"] = visible
            cfg.show_hud = visible
            cfg.save()

    def on_quit() -> None:
        with lock:
            state["running"] = False

    tray = AirOSTray(on_toggle_pause=on_toggle_pause, on_toggle_hud=on_toggle_hud, on_quit=on_quit)
    tray.start()

    prev_time = time.time()
    hud_window_open = False

    try:
        while True:
            with lock:
                running = state["running"]
                paused = state["paused"]
                show_hud = state["show_hud"]

            if not running:
                break

            if paused:
                time.sleep(0.05)
                if hud_window_open and not show_hud:
                    cv2.destroyAllWindows()
                    hud_window_open = False
                continue

            ok, frame = cap.read()
            if not ok:
                break

            frame = cv2.flip(frame, 1)
            frame = detector.find_hands(frame, draw=show_hud)
            detector.get_positions(frame)

            now = time.time()
            mode, active_vol = engine.process(detector, now, frame=frame if show_hud else None)

            fps = 1.0 / max(now - prev_time, 1e-5)
            prev_time = now

            if show_hud:
                render_hud(frame, cfg, fps=fps, mode=mode, volume_pct=active_vol)
                cv2.imshow("AirOS - Touchless Computer Controller", frame)
                hud_window_open = True
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            elif hud_window_open:
                cv2.destroyAllWindows()
                hud_window_open = False
    finally:
        engine.reset()
        detector.close()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()