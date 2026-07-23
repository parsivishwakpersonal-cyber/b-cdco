import socket
import threading
import time
import os
import subprocess
import base64
from flask import Flask, render_template_string
from flask_socketio import SocketIO, emit
import mss
import cv2
import numpy as np
import pyautogui

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

# ========================= CONFIG =========================
PASSWORD = "12345678"
SCREEN_INDEX = 0   # 0 = main screen, 1 = second monitor
QUALITY = 65       # image quality (30-90)
# =========================================================

# Load socket.io.js from the same folder as this script (portable)
def load_socketio_base64():
    script_dir = os.path.dirname(os.path.abspath(__file__))  # folder containing main.py
    js_path = os.path.join(script_dir, "socket.io.js")
    if not os.path.exists(js_path):
        print("❌ socket.io.js NOT FOUND in script folder!")
        print(f"Expected location: {js_path}")
        print("Place the socket.io.js file in the same folder as main.py.")
        exit(1)
    with open(js_path, 'rb') as f:
        data = f.read()
    b64 = base64.b64encode(data).decode('utf-8')
    return f"data:application/javascript;base64,{b64}"

SOCKETIO_DATA_URI = load_socketio_base64()

def get_all_ips():
    ips = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None):
            if info[0] == socket.AF_INET:
                ip = info[4][0]
                if not ip.startswith('127.'):
                    ips.add(ip)
    except:
        pass
    return list(ips)

# HTML with embedded Socket.IO client
HTML_TEMPLATE = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Remote Desktop</title>
    <script src="{SOCKETIO_DATA_URI}"></script>
    <style>
        body {{ margin:0; background:#111; font-family:Arial; color:white; }}
        #screen {{ width:95%; max-width:1200px; margin:10px auto; display:block; border:3px solid #444; }}
        .controls {{ text-align:center; padding:15px; background:#1a1a1a; }}
        button {{ padding:12px 18px; margin:5px; font-size:16px; border:none; border-radius:6px; cursor:pointer; }}
        .red {{ background:#c42; color:white; }}
        .blue {{ background:#28a; color:white; }}
    </style>
</head>
<body>
    <div class="controls">
        <button class="blue" onclick="sendAction('youtube')">🎥 Open YouTube</button>
        <button onclick="sendAction('lock')">🔒 Lock Screen</button>
        <button onclick="sendAction('closeapps')">❌ Close All Apps</button>
        <button class="red" onclick="sendAction('shutdown')">⛔ Shutdown</button>
        <button class="red" onclick="sendAction('restart')">🔄 Restart</button>
    </div>

    <img id="screen" alt="Remote Screen">

    <script>
    const socket = io();
    let authenticated = false;
    const pass = prompt("Enter Password:");
    socket.emit('auth', pass);

    socket.on('auth_result', (success) => {{
        authenticated = success;
        if (!success) {{ alert("Wrong Password!"); location.reload(); }}
    }});

    socket.on('frame', (data) => {{
        if (authenticated) document.getElementById('screen').src = 'data:image/jpeg;base64,' + data;
    }});

    const img = document.getElementById('screen');
    img.addEventListener('mousemove', e => {{
        if(!authenticated) return;
        const r = img.getBoundingClientRect();
        socket.emit('mouse_move', {{x: (e.clientX-r.left)/r.width, y: (e.clientY-r.top)/r.height}});
    }});
    img.addEventListener('click', () => socket.emit('mouse_click', {{button:'left'}}));
    img.addEventListener('contextmenu', e=>{{e.preventDefault(); socket.emit('mouse_click', {{button:'right'}});}});

    document.addEventListener('keydown', e => {{
        if(authenticated) socket.emit('key_press', {{key: e.key}});
    }});

    function sendAction(action) {{
        if(confirm("Are you sure?")) {{
            socket.emit('action', action);
        }}
    }}
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@socketio.on('auth')
def handle_auth(pw):
    emit('auth_result', pw == PASSWORD)

@socketio.on('mouse_move')
def handle_mouse(data):
    try:
        with mss.MSS() as sct:
            mon = sct.monitors[SCREEN_INDEX + 1]
        x = mon["left"] + int(data['x'] * mon["width"])
        y = mon["top"] + int(data['y'] * mon["height"])
        pyautogui.moveTo(x, y, duration=0)
    except: pass

@socketio.on('mouse_click')
def handle_click(data):
    if data['button'] == 'left': pyautogui.click()
    else: pyautogui.rightClick()

@socketio.on('key_press')
def handle_key(data):
    try: pyautogui.press(data['key'])
    except: pass

@socketio.on('action')
def handle_action(action):
    try:
        if action == 'shutdown':
            os.system("shutdown /s /t 5")
        elif action == 'restart':
            os.system("shutdown /r /t 5")
        elif action == 'lock':
            subprocess.run("rundll32.exe user32.dll,LockWorkStation", shell=True)
        elif action == 'youtube':
            subprocess.run('start https://www.youtube.com', shell=True)
        elif action == 'closeapps':
            pyautogui.hotkey('ctrl', 'alt', 'del')
    except: pass

def stream():
    with mss.MSS() as sct:
        while True:
            try:
                mon = sct.monitors[SCREEN_INDEX + 1]
                img = sct.grab(mon)
                frame = cv2.cvtColor(np.array(img), cv2.COLOR_BGRA2BGR)
                _, buf = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, QUALITY])
                socketio.emit('frame', base64.b64encode(buf).decode('utf-8'))
                time.sleep(0.08)
            except:
                time.sleep(0.5)

if __name__ == '__main__':
    print("\n🚀 Remote Desktop Server Started (OFFLINE MODE)")
    ips = get_all_ips()
    if not ips:
        print("⚠ No network interfaces found. Is Wi‑Fi turned on?")
    else:
        print("Available addresses (connect your phone to the hotspot):")
        for ip in ips:
            print(f"   http://{ip}:5000")
    print("\nPassword: 12345678")
    print("Press Ctrl+C to stop.\n")

    threading.Thread(target=stream, daemon=True).start()
    socketio.run(app, host='0.0.0.0', port=5000, debug=False)