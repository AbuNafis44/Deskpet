import ctypes
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import tempfile
import urllib.parse
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = 8765
TOKEN = ""  # Optional: must match Web Portal token if you set one

VK_CODES = {
    "play_pause": 0xB3,
    "next": 0xB0,
    "prev": 0xB1,
    "vol_up": 0xAF,
    "vol_down": 0xAE,
    "mute": 0xAD,
}

APP_MAP = {
    "chrome": ("cmd", ["start", "", "chrome"]),
    "edge": ("cmd", ["start", "", "msedge"]),
    "vscode": ("cmd", ["code"]),
    "spotify": ("url", "spotify:"),
    "youtube": ("url", "https://www.youtube.com"),
    "ytmusic": ("url", "https://music.youtube.com"),
    "notepad": ("exe", ["notepad.exe"]),
    "calculator": ("exe", ["calc.exe"]),
    "explorer": ("exe", ["explorer.exe"]),
    "terminal": ("exe", ["wt.exe"]),
    "whatsapp": ("url", "whatsapp:"),
}


def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def press_media_key(vk):
    KEYEVENTF_EXTENDEDKEY = 0x0001
    KEYEVENTF_KEYUP = 0x0002
    user32 = ctypes.windll.user32
    user32.keybd_event(vk, 0, KEYEVENTF_EXTENDEDKEY, 0)
    user32.keybd_event(vk, 0, KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP, 0)


def find_youtube_video_id(query):
    try:
        url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(query)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        m = re.search(r'"videoId":"([A-Za-z0-9_-]{11})"', html)
        if m:
            return m.group(1)
    except Exception:
        pass
    return None


def handle_play(data):
    query = (data.get("query") or "").strip()
    platform = (data.get("platform") or "youtube").strip().lower()
    if not query:
        return "Please tell me which song or video to play."

    vid = find_youtube_video_id(query)
    if platform in ("ytmusic", "youtube music", "music"):
        url = f"https://music.youtube.com/watch?v={vid}" if vid else (
            "https://music.youtube.com/search?q=" + urllib.parse.quote_plus(query)
        )
        webbrowser.open(url)
        return f"Playing {query} on YouTube Music."
    else:
        url = f"https://www.youtube.com/watch?v={vid}" if vid else (
            "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(query)
        )
        webbrowser.open(url)
        return f"Playing {query} on YouTube."


def handle_media(data):
    action = (data.get("action") or "").strip().lower()
    if action not in VK_CODES:
        return "Unknown media action."
    steps = 3 if action in ("vol_up", "vol_down") else 1
    for _ in range(steps):
        press_media_key(VK_CODES[action])
    return f"Done: {action.replace('_', ' ')}."


def handle_open(data):
    app = (data.get("app") or "").strip().lower()
    if app not in APP_MAP:
        return f"App '{app}' is not in the allowed list."
    kind, target = APP_MAP[app]
    try:
        if kind == "url":
            webbrowser.open(target)
        elif kind == "cmd":
            subprocess.Popen(["cmd", "/c"] + target, shell=False)
        else:
            subprocess.Popen(target, shell=False)
        return f"Opened {app} on your laptop."
    except Exception as e:
        return f"Could not open {app}: {e}"


def clean_app_name(primary_id):
    if not primary_id:
        return "App"
    name = primary_id.split("!")[-1]
    name = name.split("_")[0]
    name = name.split(".")[-1]
    if "\\" in name:
        name = os.path.basename(name).replace(".exe", "")
    return name or "App"


def handle_notifications():
    local_app = os.environ.get("LOCALAPPDATA", "")
    db_src = os.path.join(local_app, "Microsoft", "Windows", "Notifications", "wpndatabase.db")
    if not os.path.exists(db_src):
        return "Windows notification database was not found on this laptop."

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_copy = os.path.join(tmpdir, "wpndatabase.db")
            shutil.copy2(db_src, db_copy)
            for ext in ("-wal", "-shm"):
                side = db_src + ext
                if os.path.exists(side):
                    try:
                        shutil.copy2(side, db_copy + ext)
                    except Exception:
                        pass

            conn = sqlite3.connect(db_copy)
            cur = conn.cursor()
            cur.execute(
                """
                SELECT h.PrimaryId, n.Payload
                FROM Notification n
                LEFT JOIN NotificationHandler h ON n.HandlerId = h.RecordId
                WHERE n.Type = 'toast' AND n.Payload IS NOT NULL
                ORDER BY n.ArrivalTime DESC
                LIMIT 8
                """
            )
            rows = cur.fetchall()
            conn.close()

        items = []
        for primary_id, payload in rows:
            try:
                xml_str = payload.decode("utf-8", errors="ignore") if isinstance(payload, bytes) else str(payload)
                root = ET.fromstring(xml_str)
                texts = [el.text.strip() for el in root.iter("text") if el.text and el.text.strip()]
                if texts:
                    app = clean_app_name(primary_id)
                    msg = " - ".join(texts[:2])
                    items.append(f"{app}: {msg}")
            except Exception:
                continue
            if len(items) >= 5:
                break

        if not items:
            return "You have no recent notifications on your laptop."
        return "Recent notifications: " + "; ".join(items)
    except Exception as e:
        return f"Could not read notifications: {e}"


class BridgeHandler(BaseHTTPRequestHandler):
    def _send(self, code, msg):
        body = json.dumps({"ok": code == 200, "message": msg, "result": msg}).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if TOKEN:
            hdr = self.headers.get("X-Auth-Token", "")
            if hdr != TOKEN:
                self._send(403, "Invalid bridge token.")
                return

        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8", errors="ignore") if length > 0 else "{}"
        try:
            data = json.loads(raw) if raw.strip() else {}
        except Exception:
            data = {}

        if self.path == "/play":
            msg = handle_play(data)
        elif self.path == "/media":
            msg = handle_media(data)
        elif self.path == "/open":
            msg = handle_open(data)
        elif self.path == "/notifications":
            msg = handle_notifications()
        else:
            self._send(404, "Unknown endpoint.")
            return

        print(f"[{self.path}] -> {msg}")
        self._send(200, msg)

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    ip = get_lan_ip()
    print("Wanda Laptop Bridge running! Paste this into DeskPet Web Portal:")
    print(f"  http://{ip}:{PORT}")
    HTTPServer(("0.0.0.0", PORT), BridgeHandler).serve_forever()