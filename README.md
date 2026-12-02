# AirOS – Touchless Computer Controller

![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.13-blue?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.10+-green?logo=opencv&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Tasks%20API-orange)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

**AirOS** is a real-time Computer Vision and Human-Computer Interaction (HCI) desktop application that lets you control your laptop completely touch-free using standard webcam hand gestures. It tracks 21 3D hand landmarks in real time and translates scale-invariant hand geometry into smooth cursor movement, clicks, drag-and-drop, scrolling, system volume adjustments, browser tab switching, and media playback controls.

---

## Features

* **Velocity-Adaptive Cursor Control:** Maps an ergonomic active bounding region in your webcam feed to your full monitor resolution using adaptive Exponential Moving Average (EMA) smoothing—eliminating micro-tremors while keeping fast movements responsive.
* **Complete Mouse Actions:** Supports left-click, right-click, vertical scrolling, and hold-to-drag with automatic safety release if your hand exits the frame.
* **Scale-Invariant Gesture Engine:** Normalizes all pinch and span distances by your live palm size (wrist to middle-finger knuckle) so gestures work consistently whether you sit close to or far from your webcam.
* **Jitter & Flicker Protection:** Combines Schmitt-trigger hysteresis, multi-frame pose debouncing, and action cooldowns to prevent accidental double-triggers.
* **Cross-Platform System Controls:** Adjusts master system volume (`pycaw` on Windows, `osascript` on macOS, `pactl` on Linux), switches browser/editor tabs via horizontal palm swipes, and toggles media playback.
* **Background System Tray & Global Hotkey:** Runs silently in the system tray (`pystray`) with a live toggleable HUD overlay and a global **`Ctrl + Alt + A`** pause/resume shortcut.
* **Persistent Calibration Profile:** Automatically saves and loads user calibration settings at `~/.airos_profile.json`.

---

## Project Architecture

```text
AirOS/
├── airos/
│   ├── __init__.py         # Package metadata and version
│   ├── config.py           # Dataclass configuration and JSON profile persistence
│   ├── hand_tracker.py     # MediaPipe HandLandmarker wrapper & palm normalization
│   ├── gesture_engine.py   # Debounced state machine, hysteresis & drag logic
│   ├── os_controller.py    # Cross-platform mouse, scroll, volume & shortcut drivers
│   └── tray_app.py         # Native system-tray menu and global hotkey listener
├── tests/
│   └── test_gestures.py    # Pytest unit tests for state transitions and debouncing
├── main.py                 # Application entry point, camera loop & HUD renderer
├── requirements.txt        # Pinned project dependencies
└── README.md               # Documentation