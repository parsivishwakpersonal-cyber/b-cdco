import subprocess
import sys

print("Installing required packages for Remote Desktop...")

packages = [
    "flask",
    "flask-socketio",
    "pillow",
    "mss",
    "pyautogui",
    "opencv-python-headless"
]

for pkg in packages:
    subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])

print("\n✅ All packages installed. You can now run main.py")