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


## Actions
Gesture Reference
Action	Hand Gesture	Trigger / Behavior
Move Cursor	Index finger extended only ([0, 1, 0, 0, 0])	Moves cursor across screen inside the active control box.
Left Click	Index extended + quick tap of Thumb to Index knuckle (or snap Index + Middle together)	Triggers a single left-click with cooldown protection.
Click & Drag	Index extended + pinch Thumb to Index knuckle and hold for 0.28s	Engages mouseDown while moving; release pinch to drop.
Right Click	Index + Middle + Ring extended ([0, 1, 1, 1, 0]) + pinch Index & Middle	Opens the right-click context menu.
Vertical Scroll	Index + Middle extended and spread apart ([0, 1, 1, 0, 0])	Move hand up or down to scroll active window smoothly.
System Volume	Thumb + Index extended ([1, 1, 0, 0, 0])	Widen or narrow the thumb-index span to set volume (0%–100%).
Switch Tabs	Open Palm ([1, 1, 1, 1, 1]) + brisk horizontal swipe	Swipe right for Next Tab (Ctrl+Tab) or left for Previous Tab.
Play / Pause Media	Closed Fist ([0, 0, 0, 0, 0]) held steady for 0.5s	Toggles system media play/pause.
Installation & Setup
1. Clone the Repository
Bash
git clone [https://github.com/](https://github.com/)<your-username>/AirOS.git
cd AirOS
2. Create and Activate a Virtual Environment
Windows Note: Create your virtual environment outside OneDrive-synced folders (e.g., C:\venvs\airos_env) to prevent file-locking issues during package installation.

PowerShell
# Windows (PowerShell)
python -m venv C:\venvs\airos_env
C:\venvs\airos_env\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv airos_env
source airos_env/bin/activate
3. Install Dependencies
Bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Usage & Controls
Run the application from the root directory:

Bash
python main.py
(On first launch, AirOS automatically downloads Google's hand_landmarker.task model to ~/.airos_hand_landmarker.task.)

Ctrl + Alt + A: Pause or resume gesture tracking globally at any time.

System Tray Icon: Right-click the AirOS tray icon to pause tracking, hide/show the webcam HUD, or quit cleanly.

q Key (with HUD focused): Exit the application.

Emergency Failsafe: Move your physical mouse cursor to the top-left corner (0, 0) of your primary monitor to trigger PyAutoGUI's failsafe abort.

Configuration & Calibration
All sensitivity parameters are defined in airos/config.py and persisted in ~/.airos_profile.json. To fine-tune cursor stability or gesture sensitivity:

Edit smoothening_max, pinch_enter_ratio, or gesture_debounce_frames in airos/config.py.

Delete ~/.airos_profile.json so AirOS regenerates your profile with the updated defaults on next launch.

Running Tests & Packaging
Run Unit Tests
Bash
python -m pytest
Build a Standalone Desktop Executable (PyInstaller)
Bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name "AirOS" --collect-all mediapipe main.py

<ElicitationsGroup message="What would you like to do next with your AirOS project?">
  <Elicitation label="Implement custom changes to AirOS" query="I have some specific changes and new features I want to add to the AirOS codebase."/>
  <Elicitation label="Add a live GUI settings window" query="Add a lightweight Tkinter or PyQt settings window so I can tune AirOS smoothing and pinch thresholds live without editing JSON files."/>
</ElicitationsGroup>
