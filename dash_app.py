from __future__ import annotations

import base64
import io
import json
import os
import random
import secrets

import signal
import socket
import sys
import threading
import time
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

try:
    # Optional: local launcher module that knows how to read/compare versions.
    import dash as dash_launcher  # type: ignore[import-untyped]

    DASH_LAUNCHER_AVAILABLE = True
except Exception:
    dash_launcher = None  # type: ignore[assignment]
    DASH_LAUNCHER_AVAILABLE = False


def _ensure_photo_frame_assets() -> None:
    """Finish an upgrade started by an older launcher's in-memory file list.

    The launcher downloads its own replacement before execing this script. A
    fresh import therefore knows how to fetch new assets the old process missed.
    This runs only on application startup, before any hardware is initialized.
    """
    if not DASH_LAUNCHER_AVAILABLE:
        return
    root = Path(__file__).resolve().parent
    repo = os.getenv("GITHUB_REPO", "MichaelDors/dash").strip()
    branch = os.getenv("GITHUB_BRANCH", "main").strip()
    if not repo:
        return
    for filename in ("photo_frame.py", "web/frame.js", "web/frame.css", "web/frame-setup.html",
                     "web/christmas-lights.css", "web/christmas-lights.js", "web/wifi.html"):
        path = root / filename
        if path.is_file():
            if filename != "web/wifi.html":
                continue
            # Earlier launchers never updated an already-installed Wi-Fi page.
            try:
                if b"/christmas-lights.js" in path.read_bytes():
                    continue
            except OSError:
                pass
        ok, _error = dash_launcher.sync_file(repo, branch, filename)
        if not ok:
            print(f"Dashboard file is unavailable: {filename}. Run Update Software to retry.")


def _ensure_sports_assets() -> None:
    """Let older launchers finish installing the sports app on first upgrade."""
    if not DASH_LAUNCHER_AVAILABLE:
        return
    root = Path(__file__).resolve().parent
    repo = os.getenv("GITHUB_REPO", "MichaelDors/dash").strip()
    branch = os.getenv("GITHUB_BRANCH", "main").strip()
    if not repo:
        return
    for filename in ("screen_cast.py", "web/cast.js", "web/cast.css", "sports.py", "web/sports-wide.js", "web/sports-wide.css",
                     "web/spotify-connect.js", "web/value-motion.js", "web/workspace-state.js", "web/workspace-apps.js", "web/workspace-music.js", "web/workspace.js", "web/workspace.css"):
        if not (root / filename).is_file():
            ok, _error = dash_launcher.sync_file(repo, branch, filename)
            if not ok:
                print(f"Sports file is unavailable: {filename}. Reconnect and restart Dash to retry.")


if __name__ == "__main__":
    _ensure_photo_frame_assets()
    _ensure_sports_assets()

try:
    from sports import SportsManager
except ModuleNotFoundError as exc:
    if exc.name != "sports":
        raise

    class SportsManager:
        """Keep the device usable if a first-time update loses its connection."""
        def __init__(self, _base_dir):
            pass

        def start(self):
            pass

        def stop(self):
            pass

        def get_config(self):
            return {"league": "mlb", "favorite_team_ids": [], "favorites_only": False,
                    "auto_rotate": True, "rotation_seconds": 15,
                    "timezone": "America/New_York", "teams": []}

        def get_payload(self):
            return {"id": "sports", "name": "Sports", "type": "sports", "league": "mlb",
                    "games": [], "selected_game": None, "selected_game_id": None,
                    "teams": [], "config": self.get_config(), "loading": False,
                    "stale": False, "last_updated": None,
                    "error": "Reconnect and restart Dash to finish installing Sports."}

        def update_config(self, _updates):
            raise ValueError("Reconnect and restart Dash to finish installing Sports")

        def select_game(self, _delta):
            pass

        def select_game_id(self, _game_id):
            return False

        def request_refresh(self):
            pass

try:
    from photo_frame import PhotoFrameManager
except ModuleNotFoundError as exc:
    if exc.name != "photo_frame":
        raise

    class PhotoFrameManager:
        """Keep hardware working if a first-time photo upgrade loses network."""

        def __init__(self, _base_dir):
            pass

        def start(self):
            pass

        def stop(self):
            pass

        def get_config(self):
            return {"cloud_url": "", "token_configured": False, "photo_preferences": {}, "rotation_seconds": 900}

        def get_manifest(self):
            return {"batch_id": None, "activated_at": None, "photos": [], "photo_preferences": {},
                    "rotation_seconds": 900, "status": {"configured": False, "syncing": False,
                    "last_sync": None, "last_error": "Photo frame files are missing. Run Update Software to finish installation."}}

        def get_photo(self, _photo_id):
            return None

        def get_foreground(self, _photo_id):
            return None

        def update_config(self, _updates):
            raise ValueError("Run Update Software to finish installing photo frame support")

try:
    import RPi.GPIO as GPIO

    GPIO_AVAILABLE = True
except Exception:
    GPIO_AVAILABLE = False

    class _MockGPIO:
        BOARD = "BOARD"
        IN = "IN"
        HIGH = 1

        @staticmethod
        def setmode(_mode: Any) -> None:
            return

        @staticmethod
        def setup(_pin: int, _mode: Any, **_kwargs: Any) -> None:
            return

        @staticmethod
        def input(_pin: int) -> int:
            return 0

        @staticmethod
        def cleanup() -> None:
            return

    GPIO = _MockGPIO()  # type: ignore[assignment]

try:
    from gpiozero import Button, RotaryEncoder

    GPIOZERO_AVAILABLE = True
except Exception:
    GPIOZERO_AVAILABLE = False
    Button = None  # type: ignore[assignment]
    RotaryEncoder = None  # type: ignore[assignment]

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFont

    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False
    Image = None  # type: ignore[assignment]
    ImageChops = None  # type: ignore[assignment]
    ImageDraw = None  # type: ignore[assignment]
    ImageFont = None  # type: ignore[assignment]

# --- PIN DEFINITIONS ---
# Same as nanobackup.py: RPi.GPIO uses BOARD for motion/display only; gpiozero uses these (BCM) for encoder/buttons
CLK_PIN = 5       # encoder CLK (physical 29)
DT_PIN = 6        # encoder DT (physical 31)
SW_PIN = 13       # main button (physical 33)
BUTTON1_PIN = 23  # button1 (physical 16)
BUTTON2_PIN = 26  # button2 (physical 37)
# BOARD numbering — RPi.GPIO only (motion + display); do not set up encoder/button pins with GPIO
MOTION_PIN = 36    # physical pin 36
OLED_A0_PIN = 22   # physical pin 22
OLED_RESN_PIN = 18 # physical pin 18

# --- MOTION SETTINGS ---
MOTION_DIM_DELAY = 30
MOTION_OFF_DELAY = 90
MOTION_CHECK_INTERVAL = 0.5
MOTION_DEBUG = True
SLEEP_WAKE_HOUR = 8

# --- APP SETTINGS ---
HTTP_HOST = os.getenv("DASH_HOST", "0.0.0.0")
HTTP_PORT = int(os.getenv("DASH_PORT", "8080"))
ALLOW_SYSTEM_POWER_OFF = os.getenv("DASH_ALLOW_POWEROFF", "1") == "1"
OLED_ENABLED = os.getenv("DASH_OLED", "1") == "1"
DIAL_HOLD_WIDGET_SECONDS = 1.0
DIAL_HOLD_EXIT_SECONDS = 3.0
DIAL_EXIT_UNFILL_SECONDS = 0.6
SPOTIFY_ACTIVE_POLL_SECONDS = 1.0
SPOTIFY_BACKGROUND_POLL_SECONDS = 15.0
SPOTIFY_AUTO_SWITCH_IDLE_SECONDS = 60.0
SERVER_BIND_MAX_RETRIES = 5
SERVER_BIND_RETRY_DELAY = 1.0

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"

def get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"

try:
    from oled_driver import (
        DISPLAY_DIM_BRIGHTNESS,
        DISPLAY_FULL_BRIGHTNESS,
        SH1106Driver,
        image_to_sh1106_pages,
    )
except Exception:
    DISPLAY_DIM_BRIGHTNESS = 0x10
    DISPLAY_FULL_BRIGHTNESS = 0xCF
    SH1106Driver = None  # type: ignore[misc, assignment]
    image_to_sh1106_pages = None  # type: ignore[assignment]


def setup_gpio_pins() -> bool:
    """Set up GPIO pins used by the web dashboard runtime and optional OLED."""
    if not GPIO_AVAILABLE:
        print("RPi.GPIO not available; running in software-only mode.")
        return False

    try:
        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BOARD)
        GPIO.setup(MOTION_PIN, GPIO.IN)
        # Display pins for SH1106 (optional; used when OLED is enabled)
        if hasattr(GPIO, "OUT"):
            GPIO.setup(OLED_A0_PIN, GPIO.OUT, initial=GPIO.HIGH)
            GPIO.setup(OLED_RESN_PIN, GPIO.OUT, initial=GPIO.HIGH)
        print("GPIO setup completed (BOARD mode).")
        return True
    except Exception as exc:
        print(f"GPIO setup failed: {exc}")
        return False


def generate_qr_base64(data_str: str) -> str:
    """Generate a base64 encoded PNG of a QR code encoding data_str."""
    try:
        import qrcode
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=2,
            border=2,
        )
        qr.add_data(data_str)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")
    except Exception as e:
        print(f"Error generating QR code: {e}")
        try:
            from PIL import Image, ImageDraw
            img = Image.new("RGB", (50, 50), "white")
            draw = ImageDraw.Draw(img)
            draw.rectangle([5, 5, 45, 45], outline="black", width=2)
            draw.text((10, 18), "QR", fill="black")
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            return base64.b64encode(buf.getvalue()).decode("utf-8")
        except Exception:
            return ""


class WifiManager:
    """Manages Wi-Fi scanning, connection, saved networks, and AP hotspot mode."""

    def __init__(self, settings_store: Optional[SettingsStore] = None):
        self.settings_store = settings_store
        self.ap_mode_active = False
        self.ap_ssid = "Dash-Setup"
        self.connecting = False
        self.last_status_message = ""
        self._lock = threading.Lock()
        self.mock_mode = not self._has_linux_wifi_tools()
        self.mock_networks = [
            {"ssid": "Home_Network_5G", "signal": 92, "security": "WPA2", "in_use": True},
            {"ssid": "Hotel_Guest_WiFi", "signal": 75, "security": "WPA2", "in_use": False},
            {"ssid": "Coffee_Shop", "signal": 40, "security": "Open", "in_use": False},
            {"ssid": "Phone_Hotspot", "signal": 85, "security": "WPA2", "in_use": False},
        ]
        self.connected_ssid = "Home_Network_5G" if self.mock_mode else ""
        self.saved_networks = ["Home_Network_5G", "Phone_Hotspot"]

    def _has_linux_wifi_tools(self) -> bool:
        if sys.platform != "linux":
            return False
        import shutil
        return (shutil.which("nmcli") is not None or 
                shutil.which("wpa_cli") is not None or 
                shutil.which("iwlist") is not None)

    def scan_networks(self) -> List[Dict[str, Any]]:
        """Scan nearby Wi-Fi networks."""
        if self.mock_mode:
            return self.mock_networks

        networks: List[Dict[str, Any]] = []
        try:
            import shutil, subprocess
            if shutil.which("nmcli"):
                res = subprocess.run(
                    ["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list", "--rescan", "yes"],
                    capture_output=True, text=True, timeout=10
                )
                if res.returncode == 0:
                    seen = set()
                    for line in res.stdout.strip().splitlines():
                        parts = line.split(":")
                        if len(parts) >= 4:
                            in_use = (parts[0].strip() == "*")
                            ssid = parts[1].strip()
                            if not ssid or ssid in seen:
                                continue
                            seen.add(ssid)
                            try:
                                signal = int(parts[2])
                            except ValueError:
                                signal = 50
                            sec = parts[3].strip() or "Open"
                            networks.append({
                                "ssid": ssid,
                                "signal": signal,
                                "security": sec,
                                "in_use": in_use
                            })
                            if in_use:
                                self.connected_ssid = ssid
            elif shutil.which("wpa_cli"):
                subprocess.run(["wpa_cli", "scan"], capture_output=True, timeout=5)
                time.sleep(1)
                res = subprocess.run(["wpa_cli", "scan_results"], capture_output=True, text=True, timeout=5)
                if res.returncode == 0:
                    lines = res.stdout.strip().splitlines()
                    seen = set()
                    for line in lines[1:]:
                        parts = line.split("\t")
                        if len(parts) >= 5:
                            ssid = parts[4].strip()
                            if not ssid or ssid in seen:
                                continue
                            seen.add(ssid)
                            try:
                                dbm = int(parts[2])
                                signal = max(0, min(100, 2 * (dbm + 100)))
                            except ValueError:
                                signal = 50
                            sec = "WPA2" if "WPA" in parts[3] else ("WEP" if "WEP" in parts[3] else "Open")
                            networks.append({
                                "ssid": ssid,
                                "signal": signal,
                                "security": sec,
                                "in_use": (ssid == self.connected_ssid)
                            })
        except Exception as e:
            print(f"Error scanning Wi-Fi: {e}")

        if not networks and self.connected_ssid:
            networks.append({"ssid": self.connected_ssid, "signal": 80, "security": "WPA2", "in_use": True})
        return networks

    def get_saved_networks(self) -> List[str]:
        if self.mock_mode:
            return self.saved_networks
        try:
            import shutil, subprocess
            if shutil.which("nmcli"):
                res = subprocess.run(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show"], capture_output=True, text=True, timeout=5)
                if res.returncode == 0:
                    saved = []
                    for line in res.stdout.strip().splitlines():
                        parts = line.split(":")
                        if len(parts) >= 2 and "wireless" in parts[1]:
                            saved.append(parts[0])
                    return saved
        except Exception as e:
            print(f"Error fetching saved networks: {e}")
        return [self.connected_ssid] if self.connected_ssid else []

    def connect_network(self, ssid: str, password: str = "") -> Tuple[bool, str]:
        """Attempt to connect to a Wi-Fi network."""
        with self._lock:
            self.connecting = True
            self.last_status_message = f"Connecting to {ssid}..."
        
        try:
            if self.mock_mode:
                time.sleep(1.2)
                self.connected_ssid = ssid
                if ssid not in self.saved_networks:
                    self.saved_networks.append(ssid)
                for net in self.mock_networks:
                    net["in_use"] = (net["ssid"] == ssid)
                with self._lock:
                    self.connecting = False
                    self.last_status_message = f"Connected to {ssid}"
                if self.ap_mode_active:
                    self.disable_ap_mode()
                return True, f"Connected to {ssid}"

            import shutil, subprocess
            if shutil.which("nmcli"):
                cmd = ["nmcli", "dev", "wifi", "connect", ssid]
                if password:
                    cmd.extend(["password", password])
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
                if res.returncode == 0:
                    self.connected_ssid = ssid
                    if self.ap_mode_active:
                        self.disable_ap_mode()
                    with self._lock:
                        self.connecting = False
                        self.last_status_message = f"Connected to {ssid}"
                    return True, f"Connected to {ssid}"
                else:
                    err = res.stderr.strip() or res.stdout.strip() or "Connection failed"
                    with self._lock:
                        self.connecting = False
                        self.last_status_message = f"Error: {err}"
                    return False, err
        except Exception as e:
            err = str(e)
            with self._lock:
                self.connecting = False
                self.last_status_message = f"Error: {err}"
            return False, err

    def enable_ap_mode(self) -> Tuple[bool, str]:
        self.ap_mode_active = True
        if not self.mock_mode:
            try:
                import shutil, subprocess
                if shutil.which("nmcli"):
                    subprocess.run(
                        ["nmcli", "device", "wifi", "hotspot", "ifname", "wlan0", "ssid", self.ap_ssid],
                        capture_output=True, timeout=10
                    )
            except Exception as e:
                print(f"AP mode start warning: {e}")
        return True, f"AP Hotspot active: {self.ap_ssid}"

    def disable_ap_mode(self) -> None:
        self.ap_mode_active = False
        if not self.mock_mode:
            try:
                import shutil, subprocess
                if shutil.which("nmcli"):
                    subprocess.run(["nmcli", "connection", "down", "Hotspot"], capture_output=True, timeout=10)
            except Exception as e:
                print(f"AP mode stop warning: {e}")


class SettingsStore:
    def __init__(self, filepath: Path):
        self.filepath = filepath
        self._lock = threading.Lock()
        self.max_brightness = 100
        self.dim_brightness = 10
        self.motion_sensor = True
        # Convex Cloud Sync
        self.cloud_sync_enabled = True
        self.convex_url = "https://tremendous-tiger-513.convex.cloud"
        self.convex_query_path = "dashvars:get"
        self.convex_mutation_path = "dashvars:set"
        self.convex_auth_token = ""
        self.cloud_poll_interval = 5
        self.load()

    def load(self) -> None:
        if self.filepath.exists():
            try:
                data = json.loads(self.filepath.read_text(encoding="utf-8"))
                self.max_brightness = data.get("max_brightness", 100)
                self.dim_brightness = data.get("dim_brightness", 10)
                self.motion_sensor = data.get("motion_sensor", True)
                self.cloud_sync_enabled = data.get("cloud_sync_enabled", True)
                self.convex_url = data.get("convex_url", "https://tremendous-tiger-513.convex.cloud")
                self.convex_query_path = data.get("convex_query_path", "dashvars:get")
                self.convex_mutation_path = data.get("convex_mutation_path", "dashvars:set")
                self.convex_auth_token = data.get("convex_auth_token", "")
                self.cloud_poll_interval = data.get("cloud_poll_interval", 5)
            except Exception as exc:
                print(f"Error loading settings: {exc}")

    def save(self) -> None:
        with self._lock:
            data = {
                "max_brightness": self.max_brightness,
                "dim_brightness": self.dim_brightness,
                "motion_sensor": self.motion_sensor,
                "cloud_sync_enabled": self.cloud_sync_enabled,
                "convex_url": self.convex_url,
                "convex_query_path": self.convex_query_path,
                "convex_mutation_path": self.convex_mutation_path,
                "convex_auth_token": self.convex_auth_token,
                "cloud_poll_interval": self.cloud_poll_interval,
            }
            tmp = self.filepath.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
            tmp.replace(self.filepath)


class PhoneStateManager:
    """Manages phone variables synced via Siri Shortcuts or Convex cloud database."""

    def __init__(self, filepath: Path):
        self.filepath = filepath
        self._lock = threading.Lock()
        self.sleep_focus: bool = False
        self.is_home: bool = True
        self.focus_mode: str = "none"
        self._wake_at: Optional[float] = None
        self._manual_sleep_wake = False
        self.battery_level: Optional[int] = None
        self.last_updated: Optional[str] = None
        self.last_sync_source: str = "init"
        self.load()

    def load(self) -> None:
        if self.filepath.exists():
            try:
                data = json.loads(self.filepath.read_text(encoding="utf-8"))
                self.is_home = bool(data.get("is_home", True))
                self.focus_mode = str(data.get("focus_mode", "none"))
                self.sleep_focus = bool(data.get("sleep_focus") or self.focus_mode.strip().lower() == "sleep")
                wake_at = data.get("wake_at")
                self._wake_at = wake_at if isinstance(wake_at, (int, float)) else None
                self._manual_sleep_wake = self.sleep_focus and data.get("manual_sleep_wake") is True
                self.battery_level = data.get("battery_level")
                self.last_updated = data.get("last_updated")
                self.last_sync_source = data.get("last_sync_source", "local")
            except Exception as exc:
                print(f"Error loading phone state: {exc}")

    def save(self) -> None:
        with self._lock:
            data = {
                "sleep_focus": self.sleep_focus,
                "is_home": self.is_home,
                "focus_mode": self.focus_mode,
                "wake_at": self._wake_at,
                "manual_sleep_wake": self._manual_sleep_wake,
                "battery_level": self.battery_level,
                "last_updated": self.last_updated,
                "last_sync_source": self.last_sync_source,
            }
            try:
                tmp = self.filepath.with_suffix(".tmp")
                tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
                tmp.replace(self.filepath)
            except Exception as exc:
                print(f"Error saving phone state: {exc}")

    def update_state(
        self,
        sleep_focus: Optional[bool] = None,
        is_home: Optional[bool] = None,
        focus_mode: Optional[str] = None,
        battery_level: Optional[int] = None,
        source: str = "local",
    ) -> Dict[str, Any]:
        with self._lock:
            now = time.time()
            local_now = datetime.fromtimestamp(now)
            was_sleeping = self.sleep_focus
            if sleep_focus is not None:
                self.sleep_focus = bool(sleep_focus)
                if self.sleep_focus:
                    self.focus_mode = "sleep"
                elif self.focus_mode.strip().lower() == "sleep":
                    self.focus_mode = "none"

            if is_home is not None:
                self.is_home = bool(is_home)

            if focus_mode is not None:
                self.focus_mode = str(focus_mode)
                if self.focus_mode.strip().lower() == "sleep":
                    self.sleep_focus = True
                elif sleep_focus is None:
                    self.sleep_focus = False

            if self.sleep_focus != was_sleeping:
                self._wake_at = None
                if was_sleeping and not self._manual_sleep_wake:
                    morning = local_now.replace(hour=SLEEP_WAKE_HOUR, minute=0, second=0, microsecond=0)
                    self._wake_at = max(now, morning.timestamp())
                self._manual_sleep_wake = False

            if battery_level is not None:
                try:
                    self.battery_level = max(0, min(100, int(battery_level)))
                except (ValueError, TypeError):
                    pass

            self.last_sync_source = source
            self.last_updated = local_now.isoformat(timespec="seconds")

        self.save()
        return self.get_state()

    def manual_wake(self) -> None:
        """Dismiss this sleep period without changing the phone's Focus."""
        with self._lock:
            if not self.is_home or self._manual_sleep_wake:
                return
            if not self.sleep_focus and self._wake_at is None:
                return
            self._manual_sleep_wake = self.sleep_focus
            self._wake_at = None
        self.save()

    def take_due_wake(self, now: float) -> bool:
        """Deliver a scheduled wake once, provided the phone is still awake and home."""
        with self._lock:
            if self._wake_at is None or now < self._wake_at:
                return False
            self._wake_at = None
            should_wake = self.is_home and not self.sleep_focus
        self.save()
        return should_wake

    def get_state(self) -> Dict[str, Any]:
        with self._lock:
            asleep = self.sleep_focus and not self._manual_sleep_wake
            waiting = self._wake_at is not None and time.time() < self._wake_at
            return {
                "sleep_focus": self.sleep_focus,
                "is_home": self.is_home,
                "focus_mode": self.focus_mode,
                "display_suspended": not self.is_home or asleep or waiting,
                "battery_level": self.battery_level,
                "last_updated": self.last_updated,
                "last_sync_source": self.last_sync_source,
            }


class ConvexCloudSyncer:
    """Synchronizes phone state variables with Convex database deployment in background."""

    def __init__(
        self,
        settings: SettingsStore,
        phone_state: PhoneStateManager,
        motion_manager: "MotionSensorManager",
        controller: Optional["DashboardController"] = None,
    ):
        self.settings = settings
        self.phone_state = phone_state
        self.motion_manager = motion_manager
        self.controller = controller
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self.last_sync_time: Optional[float] = None
        self.last_error: Optional[str] = None
        self.sync_count: int = 0
        self.is_connected: bool = False

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._sync_loop, daemon=True)
        self._thread.start()
        print("Convex cloud syncer started.")

    def stop(self) -> None:
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            print("Convex cloud syncer stopped.")

    def get_status(self) -> Dict[str, Any]:
        return {
            "enabled": self.settings.cloud_sync_enabled,
            "convex_url": self.settings.convex_url,
            "convex_query_path": self.settings.convex_query_path,
            "convex_mutation_path": self.settings.convex_mutation_path,
            "poll_interval": self.settings.cloud_poll_interval,
            "connected": self.is_connected,
            "last_sync_time": self.last_sync_time,
            "last_error": self.last_error,
            "sync_count": self.sync_count,
        }

    def fetch_convex_state(self) -> tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
        """Queries the Convex database and returns (success, parsed_state_dict, error_message)."""
        base_url = (self.settings.convex_url or "").strip().rstrip("/")
        if not base_url:
            return False, None, "Convex URL not configured"

        query_path = (self.settings.convex_query_path or "dashvars:get").strip()

        if "/api/query" in base_url or base_url.endswith(".site"):
            url = base_url
        else:
            url = f"{base_url}/api/query"

        body_bytes = json.dumps({"path": query_path, "args": {}}).encode("utf-8")

        headers = {
            "Content-Type": "application/json",
            "User-Agent": "Dash-Convex-Syncer/1.0",
        }
        if self.settings.convex_auth_token:
            headers["Authorization"] = f"Bearer {self.settings.convex_auth_token.strip()}"

        try:
            req = Request(url, data=body_bytes, headers=headers, method="POST")
            with urlopen(req, timeout=8) as resp:
                raw = resp.read().decode("utf-8")
                data = json.loads(raw)
        except HTTPError as err:
            return False, None, f"HTTP {err.code}: {err.reason}"
        except Exception as exc:
            return False, None, str(exc)

        parsed = self._extract_state_from_convex(data)
        return True, parsed, None

    def _extract_state_from_convex(self, data: Any) -> Dict[str, Any]:
        """Extracts sleep_focus, is_home, etc. from various Convex return formats."""
        res: Dict[str, Any] = {}
        if not isinstance(data, dict):
            return res

        val = data.get("value", data)

        if isinstance(val, dict):
            if "sleep_focus" in val or "is_home" in val or "focus_mode" in val:
                for k in ("sleep_focus", "is_home", "focus_mode", "battery_level"):
                    if k in val:
                        res[k] = val[k]
                return res
            for nested in val.values():
                if isinstance(nested, dict) and ("sleep_focus" in nested or "is_home" in nested):
                    for k in ("sleep_focus", "is_home", "focus_mode", "battery_level"):
                        if k in nested:
                            res[k] = nested[k]
                    return res

        elif isinstance(val, list):
            for item in val:
                if isinstance(item, dict):
                    if "sleep_focus" in item or "is_home" in item:
                        for k in ("sleep_focus", "is_home", "focus_mode", "battery_level"):
                            if k in item:
                                res[k] = item[k]
                        return res
                    key = item.get("key") or item.get("name") or item.get("var")
                    val_item = item.get("value") if "value" in item else item.get("val")
                    if key in ("sleep_focus", "is_home", "focus_mode", "battery_level"):
                        res[str(key)] = val_item

        return res

    def _sync_loop(self) -> None:
        while self._running:
            if self.settings.cloud_sync_enabled and self.settings.convex_url:
                success, state_dict, err = self.fetch_convex_state()
                if success and state_dict is not None:
                    self.is_connected = True
                    self.last_error = None
                    self.last_sync_time = time.time()
                    self.sync_count += 1

                    sleep_focus = state_dict.get("sleep_focus")
                    is_home = state_dict.get("is_home")
                    focus_mode = state_dict.get("focus_mode")
                    battery_level = state_dict.get("battery_level")

                    if sleep_focus is not None or is_home is not None or focus_mode is not None or battery_level is not None:
                        previous = self.phone_state.get_state()
                        current = self.phone_state.update_state(
                            sleep_focus=sleep_focus,
                            is_home=is_home,
                            focus_mode=focus_mode,
                            battery_level=battery_level,
                            source="convex",
                        )

                        if any(previous[key] != current[key] for key in ("sleep_focus", "is_home")):
                            self.motion_manager.sync_power_state()
                            if self.controller:
                                self.controller.mark_state_dirty()
                else:
                    self.is_connected = False
                    self.last_error = err

            interval = max(2, int(self.settings.cloud_poll_interval))
            time.sleep(interval)


class MotionSensorManager:
    """Tracks motion and display power states for the dashboard."""

    def __init__(
        self,
        sensor_available: bool,
        settings_store: SettingsStore,
        phone_state: Optional[PhoneStateManager] = None,
    ):
        self.sensor_available = sensor_available
        self.settings = settings_store
        self.phone_state = phone_state
        self.last_activity_time = time.time()
        self.motion_detected = False
        self.display_dimmed = False
        self.display_off = self._phone_display_state()["display_suspended"]
        if os.environ.get("DASH_QUIET_UPDATE") == "1":
            self.last_activity_time = time.time() - 3600
            self.display_off = True
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._display_turn_off: Optional[Any] = None
        self._display_turn_on: Optional[Any] = None
        self._display_set_brightness: Optional[Any] = None

    def set_display_driver(
        self,
        turn_off: Optional[Any] = None,
        turn_on: Optional[Any] = None,
        set_brightness: Optional[Any] = None,
    ) -> None:
        """Set optional display driver callbacks for physical OLED on/dim/off."""
        self._display_turn_off = turn_off
        self._display_turn_on = turn_on
        self._display_set_brightness = set_brightness

    def start_monitoring(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        print("Motion manager started.")

    def stop_monitoring(self) -> None:
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            print("Motion manager stopped.")

    def _phone_display_state(self) -> Dict[str, Any]:
        if self.phone_state:
            return self.phone_state.get_state()
        return {"sleep_focus": False, "is_home": True, "display_suspended": False}

    def _wake_display_locked(self, now: float, *, night: bool = False) -> None:
        self.last_activity_time = now
        self.display_dimmed = False
        self.display_off = False
        brightness = 1 if night else self.settings.max_brightness
        if self._display_set_brightness:
            self._display_set_brightness(int(brightness / 100 * 255))
        if self._display_turn_on:
            self._display_turn_on()

    def _wake_if_due_locked(self, now: float) -> bool:
        if self.phone_state and self.phone_state.take_due_wake(now):
            self._wake_display_locked(now)
            return True
        return False

    def sync_power_state(self) -> None:
        """Apply a phone update to the OLED immediately."""
        with self._lock:
            now = time.time()
            if self._wake_if_due_locked(now):
                return
            phone = self._phone_display_state()
            if phone["display_suspended"]:
                if not self.display_off:
                    self.display_off = True
                    self.display_dimmed = False
                    if self._display_turn_off:
                        self._display_turn_off()
            elif not self.settings.motion_sensor and not phone["sleep_focus"]:
                self._wake_display_locked(now)

    def report_user_activity(self, motion: bool = False) -> None:
        with self._lock:
            phone = self._phone_display_state()
            if motion:
                self.motion_detected = True
                if phone["display_suspended"] or phone["sleep_focus"]:
                    return
            elif self.phone_state:
                self.phone_state.manual_wake()
            self._wake_display_locked(time.time(), night=phone["sleep_focus"])

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            elapsed = max(0, int(time.time() - self.last_activity_time))
            phone = self._phone_display_state()
            return {
                "sensor_available": self.sensor_available,
                "motion_detected": self.motion_detected,
                "display_dimmed": self.display_dimmed,
                "display_off": self.display_off,
                "seconds_since_activity": elapsed,
                "minutes_since_activity": elapsed // 60,
                "sleep_focus": phone["sleep_focus"],
                "is_home": phone["is_home"],
                "motion_suppressed": phone["display_suspended"] or phone["sleep_focus"],
            }

    def _check_motion(self, sensor_motion: bool, now: float) -> None:
        with self._lock:
            if sensor_motion != self.motion_detected and MOTION_DEBUG:
                print("Motion detected." if sensor_motion else "No motion detected.")
            self.motion_detected = sensor_motion
            if self._wake_if_due_locked(now):
                return
            phone = self._phone_display_state()
            motion_allowed = not (phone["display_suspended"] or phone["sleep_focus"])
            if motion_allowed and (sensor_motion or not self.settings.motion_sensor):
                if sensor_motion or self.display_dimmed or self.display_off:
                    self._wake_display_locked(now)
                else:
                    self.last_activity_time = now
                return

            elapsed = now - self.last_activity_time
            if elapsed >= MOTION_OFF_DELAY and not self.display_off:
                self.display_off = True
                self.display_dimmed = False
                if self._display_turn_off:
                    self._display_turn_off()
            elif elapsed >= MOTION_DIM_DELAY and not self.display_dimmed and not self.display_off:
                self.display_dimmed = True
                if self._display_set_brightness:
                    brightness = 1 if phone["sleep_focus"] else self.settings.dim_brightness
                    self._display_set_brightness(int(brightness / 100 * 255))

    def _monitor_loop(self) -> None:
        if MOTION_DEBUG:
            print("Motion monitor loop running.")

        while self._running:
            sensor_motion = False

            if self.sensor_available:
                try:
                    if GPIO_AVAILABLE:
                        sensor_motion = bool(GPIO.input(MOTION_PIN))
                    else:
                        sensor_motion = False
                except Exception as exc:
                    if MOTION_DEBUG:
                        print(f"Motion sensor read error: {exc}")

            self._check_motion(sensor_motion, time.time())
            time.sleep(MOTION_CHECK_INTERVAL)


class Widget:
    """Base widget with a consistent interaction surface."""

    def __init__(self, widget_id: str, name: str):
        self.widget_id = widget_id
        self.name = name
        self.last_button_press_time = 0.0
        self.button_cooldown = 0.15

    def should_process_button_press(self) -> bool:
        now = time.time()
        if now - self.last_button_press_time < self.button_cooldown:
            return False
        self.last_button_press_time = now
        return True

    def get_state(self) -> Dict[str, Any]:
        return {}

    def set_state(self, state: Dict[str, Any]) -> None:
        pass

    def update(self, _now: float) -> None:
        return

    def on_button_press(self) -> None:
        return

    def on_button_hold_start(self) -> None:
        return

    def to_payload(self) -> Dict[str, Any]:
        return {
            "id": self.widget_id,
            "name": self.name,
            "type": "unknown",
        }


class TimeWidget(Widget):
    def __init__(self) -> None:
        super().__init__("time", "Time")

    def to_payload(self) -> Dict[str, Any]:
        now = datetime.now()
        hour_12 = now.hour % 12 or 12
        return {
            "id": self.widget_id,
            "name": self.name,
            "type": "time",
            "time_main": f"{hour_12}:{now.minute:02d}",
            "seconds": f"{now.second:02d}",
            "day_name": now.strftime("%A").upper(),
            "day": now.day,
            "month": now.strftime("%b").upper(),
            "year": now.year,
            "full_date": now.strftime("%b %d, %Y").upper(),
        }


class ClickCounterWidget(Widget):
    def __init__(self) -> None:
        super().__init__("click_counter", "Counter")
        self.click_count = 0

    def get_state(self) -> Dict[str, Any]:
        return {"count": self.click_count}

    def set_state(self, state: Dict[str, Any]) -> None:
        if "count" in state:
            self.click_count = int(state["count"])

    def on_button_press(self) -> None:
        self.click_count += 1
        print(f"Click count: {self.click_count}")

    def on_button_hold_start(self) -> None:
        self.click_count = 0
        print("Click counter reset to 0.")

    def to_payload(self) -> Dict[str, Any]:
        return {
            "id": self.widget_id,
            "name": self.name,
            "type": "click_counter",
            "count": self.click_count,
        }


class TimerWidget(Widget):
    def __init__(self) -> None:
        super().__init__("timer", "Timer")
        self.set_minutes = 5
        self.remaining_seconds = self.set_minutes * 60
        self.running = False
        self.last_update_time: Optional[float] = None
        self.flash_until: Optional[float] = None
        self.flash_state = False

    def get_state(self) -> Dict[str, Any]:
        return {"set_minutes": self.set_minutes}

    def set_state(self, state: Dict[str, Any]) -> None:
        if "set_minutes" in state:
            self.set_minutes = int(state["set_minutes"])
            self.remaining_seconds = self.set_minutes * 60
            self.running = False

    def on_button_press(self) -> None:
        if self.running:
            self._pause_timer()
            print("Timer paused.")
        else:
            self._start_timer()
            print("Timer started.")

    def add_minute(self) -> None:
        if self.running:
            return
        self.set_minutes = min(99, self.set_minutes + 1)
        self.remaining_seconds = self.set_minutes * 60
        print(f"Added 1 minute. New time: {self.set_minutes} minutes.")

    def subtract_minute(self) -> None:
        if self.running:
            return
        self.set_minutes = max(1, self.set_minutes - 1)
        self.remaining_seconds = self.set_minutes * 60
        print(f"Subtracted 1 minute. New time: {self.set_minutes} minutes.")

    def update(self, now: float) -> None:
        if self.running and self.last_update_time is not None:
            elapsed = now - self.last_update_time
            self.remaining_seconds -= elapsed
            if self.remaining_seconds <= 0:
                self.running = False
                self.remaining_seconds = 0
                self.flash_until = now + 3.0
                print("Timer finished.")
        
        self.last_update_time = now
        if self.flash_until and now < self.flash_until:
            self.flash_state = (int(now * 2) % 2) == 0
        else:
            self.flash_state = False

    def _start_timer(self) -> None:
        self.running = True
        self.last_update_time = time.time()

    def _pause_timer(self) -> None:
        self.running = False

    def to_payload(self) -> Dict[str, Any]:
        mins = int(self.remaining_seconds // 60)
        secs = int(self.remaining_seconds % 60)
        return {
            "id": self.widget_id,
            "name": self.name,
            "type": "timer",
            "running": self.running,
            "flash": self.flash_state,
            "minutes": mins,
            "seconds": secs,
            "set_minutes": self.set_minutes,
            "time_text": f"{mins:02d}:{secs:02d}",
        }


class MotionStatusWidget(Widget):
    def __init__(self, motion_manager: MotionSensorManager) -> None:
        super().__init__("motion_status", "Motion Status")
        self.motion_manager = motion_manager

    def to_payload(self) -> Dict[str, Any]:
        status = self.motion_manager.get_status()
        display_state = "ON"
        if status["display_off"]:
            display_state = "OFF"
        elif status["display_dimmed"]:
            display_state = "DIM"

        mode_badge = "NORMAL"
        if status.get("sleep_focus"):
            mode_badge = "SLEEP (1%)"
        elif not status.get("is_home", True):
            mode_badge = "AWAY"

        return {
            "id": self.widget_id,
            "name": self.name,
            "type": "motion_status",
            "motion_detected": status["motion_detected"],
            "sensor_available": status["sensor_available"],
            "display_state": display_state,
            "mode_badge": mode_badge,
            "motion_suppressed": status.get("motion_suppressed", False),
            "sleep_focus": status.get("sleep_focus", False),
            "is_home": status.get("is_home", True),
            "idle": (
                f"{status['minutes_since_activity']:02d}:"
                f"{status['seconds_since_activity'] % 60:02d}"
            ),
        }


WEATHER_CODE_LABELS: dict[int, str] = {
    0: "Clear",
    1: "Mostly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Rime fog",
    51: "Drizzle light",
    53: "Drizzle",
    55: "Drizzle heavy",
    56: "Freezing drizzle",
    57: "Freezing drizzle heavy",
    61: "Rain light",
    63: "Rain",
    65: "Rain heavy",
    66: "Freezing rain",
    67: "Freezing rain heavy",
    71: "Snow light",
    73: "Snow",
    75: "Snow heavy",
    77: "Snow grains",
    80: "Rain showers",
    81: "Rain showers heavy",
    82: "Rain showers violent",
    85: "Snow showers",
    86: "Snow showers heavy",
    95: "Thunderstorm",
    96: "Thunderstorm hail",
    99: "Thunderstorm hail heavy",
}


def _weather_code_label(code: Optional[int]) -> str:
    if code is None:
        return "Unknown"
    try:
        return WEATHER_CODE_LABELS.get(int(code), "Unknown")
    except (TypeError, ValueError):
        return "Unknown"


class WeatherWidget(Widget):
    """Weather widget powered by the free Open-Meteo API (no API key required)."""

    GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
    FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
    USER_AGENT = "Dash-Weather/1.0"
    FETCH_INTERVAL = 10 * 60
    BACKOFF_SECONDS = 120
    MAX_QUERY_LEN = 80

    def __init__(self) -> None:
        super().__init__("weather", "Weather")
        self.location_query: Optional[str] = None
        self.location_label: Optional[str] = None
        self.latitude: Optional[float] = None
        self.longitude: Optional[float] = None

        self.temperature_f: Optional[float] = None
        self.apparent_f: Optional[float] = None
        self.wind_mph: Optional[float] = None
        self.weather_code: Optional[int] = None
        self.is_day: Optional[int] = None
        self.last_updated: Optional[str] = None

        self.last_error: Optional[str] = None
        self._geocode_query: Optional[str] = None
        self._next_fetch_ts = 0.0

    def get_state(self) -> Dict[str, Any]:
        return {"location_query": self.location_query}

    def set_state(self, state: Dict[str, Any]) -> None:
        if "location_query" in state and state["location_query"]:
            self.location_query = state["location_query"]
            self._next_fetch_ts = 0.0

    def set_location(self, query: str) -> Optional[str]:
        cleaned = " ".join((query or "").strip().split())
        if not cleaned:
            self.location_query = None
            self.location_label = None
            self.latitude = None
            self.longitude = None
            self._geocode_query = None
            self._clear_weather()
            self.last_error = None
            self._next_fetch_ts = 0.0
            return None
        if len(cleaned) > self.MAX_QUERY_LEN:
            return f"Location must be {self.MAX_QUERY_LEN} characters or fewer."

        self.location_query = cleaned
        self.location_label = None
        self.latitude = None
        self.longitude = None
        self._geocode_query = None
        self._clear_weather()
        self.last_error = None
        self._next_fetch_ts = 0.0
        return None

    def update(self, now: float) -> None:
        if not self.location_query:
            return
        if now < self._next_fetch_ts:
            return
        try:
            if self._geocode_query != self.location_query or self.latitude is None or self.longitude is None:
                self._geocode_location()
            self._fetch_weather()
            self.last_error = None
            self._next_fetch_ts = now + self.FETCH_INTERVAL
        except Exception as exc:
            self.last_error = str(exc)
            self._next_fetch_ts = now + self.BACKOFF_SECONDS

    def to_payload(self) -> Dict[str, Any]:
        condition = _weather_code_label(self.weather_code)
        return {
            "id": self.widget_id,
            "name": self.name,
            "type": "weather",
            "location_query": self.location_query,
            "location": self.location_label or self.location_query,
            "temperature_f": self.temperature_f,
            "apparent_f": self.apparent_f,
            "wind_mph": self.wind_mph,
            "weather_code": self.weather_code,
            "condition": condition,
            "is_day": self.is_day,
            "last_updated": self.last_updated,
            "error": self.last_error,
            "needs_location": self.location_query is None,
        }

    def _clear_weather(self) -> None:
        self.temperature_f = None
        self.apparent_f = None
        self.wind_mph = None
        self.weather_code = None
        self.is_day = None
        self.last_updated = None

    def _geocode_location(self) -> None:
        if not self.location_query:
            raise ValueError("Location not set.")

        params = {
            "name": self.location_query,
            "count": 1,
            "format": "json",
        }
        data = self._fetch_json(self.GEOCODE_URL, params, timeout=6.0)
        results = data.get("results") or []
        if not results:
            raise ValueError("Location not found.")

        result = results[0] or {}
        self.latitude = self._to_float(result.get("latitude"))
        self.longitude = self._to_float(result.get("longitude"))
        if self.latitude is None or self.longitude is None:
            raise ValueError("Location lookup failed.")

        self.timezone = str(result.get("timezone") or "auto")
        self.location_label = self._format_location_label(result)
        self._geocode_query = self.location_query

    def _fetch_weather(self) -> None:
        if self.latitude is None or self.longitude is None:
            raise ValueError("Location coordinates missing.")

        params = {
            "latitude": f"{self.latitude:.4f}",
            "longitude": f"{self.longitude:.4f}",
            "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m,is_day",
            "temperature_unit": "fahrenheit",
            "wind_speed_unit": "mph",
            "timezone": "auto",
        }
        data = self._fetch_json(self.FORECAST_URL, params, timeout=8.0)
        current = data.get("current") or {}
        if not current:
            raise ValueError("No current weather data.")

        self.temperature_f = self._to_float(current.get("temperature_2m"))
        self.apparent_f = self._to_float(current.get("apparent_temperature"))
        self.wind_mph = self._to_float(current.get("wind_speed_10m"))
        self.weather_code = self._to_int(current.get("weather_code"))
        self.is_day = bool(current.get("is_day")) if current.get("is_day") is not None else None
        self.last_updated = str(current.get("time") or "")

    def _fetch_json(self, base_url: str, params: Dict[str, Any], timeout: float) -> Dict[str, Any]:
        query = urlencode({k: v for k, v in params.items() if v is not None})
        url = f"{base_url}?{query}"
        req = Request(url, headers={"User-Agent": self.USER_AGENT})
        try:
            with urlopen(req, timeout=timeout) as resp:
                payload = resp.read()
        except HTTPError as exc:
            raise ValueError(f"Weather API error: HTTP {exc.code}") from exc
        except (URLError, OSError) as exc:
            raise ValueError("Weather API request failed.") from exc

        try:
            data = json.loads(payload.decode("utf-8"))
        except ValueError as exc:
            raise ValueError("Weather API response invalid.") from exc

        if isinstance(data, dict) and data.get("error"):
            reason = data.get("reason") or "Unknown error."
            raise ValueError(str(reason))
        if not isinstance(data, dict):
            raise ValueError("Weather API response invalid.")
        return data

    def _format_location_label(self, result: Dict[str, Any]) -> Optional[str]:
        name = str(result.get("name") or "").strip()
        admin1 = str(result.get("admin1") or "").strip()
        country = str(result.get("country_code") or result.get("country") or "").strip()
        parts = [p for p in (name, admin1, country) if p]
        return ", ".join(parts) if parts else None

    def _to_float(self, value: Any) -> Optional[float]:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _to_int(self, value: Any) -> Optional[int]:
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return None


class VersionStatusWidget(Widget):
    FETCH_INTERVAL = 30 * 60

    def __init__(self) -> None:
        super().__init__("version_status", "Version Debug")
        self.repo = os.getenv("GITHUB_REPO", "MichaelDors/dash").strip() or "MichaelDors/dash"
        self.branch = os.getenv("GITHUB_BRANCH", "main").strip() or "main"
        self.local_version = "unknown"
        self.remote_version: Optional[str] = None
        self.error: Optional[str] = None
        self.checked_at: Optional[datetime] = None
        self._next_fetch_ts = time.time() + self.FETCH_INTERVAL
        self._compute_versions()

    def update(self, now: float) -> None:
        if now >= self._next_fetch_ts:
            self._compute_versions()
            self._next_fetch_ts = now + self.FETCH_INTERVAL

    def _compute_versions(self) -> None:
        try:
            # Prefer using the launcher helpers if available so version parsing
            # and remote fetching logic stays in one place.
            if DASH_LAUNCHER_AVAILABLE and dash_launcher is not None:
                self.local_version = dash_launcher.read_local_version()
                self.remote_version = dash_launcher.fetch_remote_version(self.repo, self.branch)
                self.checked_at = datetime.now()
            else:
                version_file = BASE_DIR / "VERSION"
                if version_file.exists():
                    self.local_version = version_file.read_text(encoding="utf-8").strip()
        except Exception as exc:
            self.error = str(exc)

    def to_payload(self) -> Dict[str, Any]:
        remote = self.remote_version
        status = "unknown"
        remote_newer = False

        if remote is None:
            status = "no remote"
        else:
            try:
                if DASH_LAUNCHER_AVAILABLE and dash_launcher is not None:
                    if dash_launcher.is_newer(remote, self.local_version):
                        status = "remote newer"
                        remote_newer = True
                    else:
                        status = "up-to-date"
                else:
                    status = "remote available"
            except Exception:
                status = "compare error"

        return {
            "id": self.widget_id,
            "name": self.name,
            "type": "version_status",
            "local": self.local_version,
            "remote": remote,
            "repo": self.repo,
            "branch": self.branch,
            "status": status,
            "remote_newer": remote_newer,
            "checked_at": self.checked_at.isoformat(timespec="seconds") if self.checked_at else None,
            "error": self.error,
        }


class PhotoWidget(Widget):
    """Widget that displays an uploaded photo converted to pure black & white (1-bit)."""

    MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB upload limit
    MAX_DIMENSION = 4096  # reject images larger than 4096 in either axis

    def __init__(self) -> None:
        super().__init__("photo", "Photo")
        self._bw_base64: Optional[str] = None
        self._lock = threading.Lock()

    def get_state(self) -> Dict[str, Any]:
        with self._lock:
            return {"bw_base64": self._bw_base64}

    def set_state(self, state: Dict[str, Any]) -> None:
        if "bw_base64" in state:
            with self._lock:
                self._bw_base64 = state["bw_base64"]

    def set_image(self, raw_bytes: bytes) -> str:
        """Accept raw image bytes, convert to pure black & white, store as base64 PNG.

        Returns an empty string on success or an error message.
        """
        if not PIL_AVAILABLE or Image is None:
            return "Pillow is not installed on the server."
        if len(raw_bytes) > self.MAX_IMAGE_BYTES:
            return "Image exceeds 5 MB limit."
        try:
            img = Image.open(io.BytesIO(raw_bytes))
            img.verify()  # validate image integrity
            # Re-open after verify (verify may leave file pointer in bad state)
            img = Image.open(io.BytesIO(raw_bytes))
            if img.width > self.MAX_DIMENSION or img.height > self.MAX_DIMENSION:
                return f"Image too large ({img.width}x{img.height}). Max {self.MAX_DIMENSION}px per side."
            bw = img.convert("1")  # 1-bit black & white (not greyscale)
            buf = io.BytesIO()
            bw.save(buf, format="PNG")
            encoded = base64.b64encode(buf.getvalue()).decode("ascii")
            with self._lock:
                self._bw_base64 = encoded
            return ""
        except Exception as exc:
            return f"Failed to process image: {exc}"

    def on_button_hold_start(self) -> None:
        with self._lock:
            self._bw_base64 = None
        print("Photo widget image cleared.")

    def to_payload(self) -> Dict[str, Any]:
        with self._lock:
            has_image = self._bw_base64 is not None
            image_data = self._bw_base64
        return {
            "id": self.widget_id,
            "name": self.name,
            "type": "photo",
            "has_image": has_image,
            "image_base64": image_data,
        }


class App:
    """Base class for full-screen apps that can take over the dial."""

    def __init__(self, app_id: str, name: str):
        self.app_id = app_id
        self.name = name

    def reset(self) -> None:
        return

    def update(self, _now: float, _dt: float) -> None:
        return

    def on_encoder(self, _delta: int) -> None:
        return

    def on_button1(self) -> None:
        return

    def on_button2(self) -> None:
        return

    def on_dial_press(self) -> None:
        return

    def to_payload(self) -> Dict[str, Any]:
        return {
            "id": self.app_id,
            "name": self.name,
            "type": "app",
        }


def _sports_oled_summary(payload: Dict[str, Any]) -> Dict[str, str]:
    """One compact presentation shared by hardware and the web OLED preview."""
    game = payload.get("selected_game")
    league = "NBA" if payload.get("league") == "nba" else "MLB"
    if not game:
        empty = "Loading scores" if payload.get("loading") else "Scores unavailable" if payload.get("error") else "No games today"
        filtered = (payload.get("config") or {}).get("favorites_only")
        return {"header": league, "empty": empty,
                "empty_detail": "Check web portal" if payload.get("error") else "For your teams" if filtered else "Check back later",
                "footer": "HOLD DIAL TO EXIT"}
    status = game.get("status")
    header = str(game.get("status_text") or league).upper()
    if status == "live" and game.get("inning"):
        half = str(game.get("inning_half") or "").upper().replace("BOTTOM", "BOT")
        header = f"{half} {game['inning']}"
        if game.get("outs") is not None:
            header += f"  {game['outs']} OUT"
    elif status == "scheduled":
        try:
            from zoneinfo import ZoneInfo
            zone = ZoneInfo((payload.get("config") or {}).get("timezone", "America/New_York"))
            start = datetime.fromisoformat(str(game.get("start_time")).replace("Z", "+00:00")).astimezone(zone)
            header = start.strftime("%I:%M%p %Z").lstrip("0")
        except (ValueError, TypeError, KeyError):
            header = "TIME TBD" if not game.get("start_time") else "SCHEDULED"
    games = payload.get("games") or []
    index = next((i + 1 for i, item in enumerate(games) if item.get("id") == game.get("id")), 1)
    footer = f"{league}  {index}/{len(games) or 1}  TURN DIAL"
    if payload.get("preview"):
        footer = "FOLLOWING LIVE GAME"
    if payload.get("stale") or payload.get("error"):
        footer = "OFFLINE - SAVED SCORE"
    away, home = game.get("away") or {}, game.get("home") or {}
    return {"header": header[:21], "away": str(away.get("abbreviation") or "AWAY")[:4],
            "home": str(home.get("abbreviation") or "HOME")[:4],
            "away_score": str(away["score"]) if away.get("score") is not None else "-",
            "home_score": str(home["score"]) if home.get("score") is not None else "-",
            "footer": footer, "empty": "", "empty_detail": ""}


class SportsApp(App):
    """Simple hardware controls over the shared, cached sports scoreboard."""

    def __init__(self, manager: SportsManager):
        super().__init__("sports", "Sports")
        self.manager = manager
        self.preview = False
        self.game_id = None

    def reset(self) -> None:
        self.preview = False
        self.game_id = None

    def on_encoder(self, delta: int) -> None:
        if self.game_id is not None:
            self.manager.select_game_id(self.game_id)
        self.preview = False
        self.manager.select_game(delta)
        self.game_id = self.manager.get_payload().get("selected_game_id")

    def on_button1(self) -> None:
        self.on_encoder(1)

    def on_button2(self) -> None:
        self.on_encoder(-1)

    def on_dial_press(self) -> None:
        if self.preview:
            return
        self.on_encoder(1)

    def to_payload(self) -> Dict[str, Any]:
        payload = self.manager.get_payload()
        game = next((game for game in payload.get("games", []) if game["id"] == self.game_id), None)
        if game:
            payload = {**payload, "selected_game": game, "selected_game_id": game["id"]}
        payload["preview"] = self.preview
        payload["oled"] = _sports_oled_summary(payload)
        return payload


class PongApp(App):
    """Simple Pong clone for the 128x64 display."""

    FIELD_WIDTH = 128
    FIELD_HEIGHT = 64
    PADDLE_HEIGHT = 14
    PADDLE_WIDTH = 2
    BALL_SIZE = 2
    PLAYER_X = 4
    CPU_X = FIELD_WIDTH - PADDLE_WIDTH - 4
    PLAYER_STEP = 3
    BALL_SPEED = 46.0
    CPU_SPEED = 34.0
    SERVE_PAUSE = 0.4

    def __init__(self) -> None:
        super().__init__("pong", "Pong")
        self.player_y = 0.0
        self.cpu_y = 0.0
        self.ball_x = 0.0
        self.ball_y = 0.0
        self.ball_vx = self.BALL_SPEED
        self.ball_vy = self.BALL_SPEED * 0.6
        self.score_player = 0
        self.score_cpu = 0
        self._serve_until = 0.0
        self.reset()

    def reset(self) -> None:
        self.score_player = 0
        self.score_cpu = 0
        self._reset_round(time.time(), direction=random.choice([-1, 1]))

    def _reset_round(self, now: float, direction: int) -> None:
        self.player_y = (self.FIELD_HEIGHT - self.PADDLE_HEIGHT) / 2
        self.cpu_y = (self.FIELD_HEIGHT - self.PADDLE_HEIGHT) / 2
        self.ball_x = (self.FIELD_WIDTH - self.BALL_SIZE) / 2
        self.ball_y = (self.FIELD_HEIGHT - self.BALL_SIZE) / 2
        self.ball_vx = self.BALL_SPEED * (1 if direction >= 0 else -1)
        self.ball_vy = self.BALL_SPEED * random.choice([-0.6, 0.6])
        self._serve_until = now + self.SERVE_PAUSE

    def on_encoder(self, delta: int) -> None:
        self.player_y = min(
            max(0.0, self.player_y + delta * self.PLAYER_STEP),
            self.FIELD_HEIGHT - self.PADDLE_HEIGHT,
        )

    def update(self, now: float, dt: float) -> None:
        if now < self._serve_until:
            return

        # Simple CPU tracking
        ball_center = self.ball_y + self.BALL_SIZE / 2
        target = ball_center - self.PADDLE_HEIGHT / 2
        if self.ball_vx < 0:
            target = (self.FIELD_HEIGHT - self.PADDLE_HEIGHT) / 2
        max_move = self.CPU_SPEED * dt
        if self.cpu_y < target:
            self.cpu_y = min(self.cpu_y + max_move, target)
        else:
            self.cpu_y = max(self.cpu_y - max_move, target)
        self.cpu_y = min(max(self.cpu_y, 0.0), self.FIELD_HEIGHT - self.PADDLE_HEIGHT)

        # Move ball
        self.ball_x += self.ball_vx * dt
        self.ball_y += self.ball_vy * dt

        if self.ball_y <= 0:
            self.ball_y = 0
            self.ball_vy = abs(self.ball_vy)
        elif self.ball_y + self.BALL_SIZE >= self.FIELD_HEIGHT:
            self.ball_y = self.FIELD_HEIGHT - self.BALL_SIZE
            self.ball_vy = -abs(self.ball_vy)

        # Paddle collisions
        if self.ball_vx < 0 and self._intersects_paddle(self.PLAYER_X, self.player_y):
            self.ball_x = self.PLAYER_X + self.PADDLE_WIDTH + 0.1
            self.ball_vx = abs(self.ball_vx)
            self._apply_deflection(self.player_y)
        elif self.ball_vx > 0 and self._intersects_paddle(self.CPU_X, self.cpu_y):
            self.ball_x = self.CPU_X - self.BALL_SIZE - 0.1
            self.ball_vx = -abs(self.ball_vx)
            self._apply_deflection(self.cpu_y)

        # Scoring
        if self.ball_x + self.BALL_SIZE < 0:
            self.score_cpu += 1
            self._reset_round(now, direction=1)
        elif self.ball_x > self.FIELD_WIDTH:
            self.score_player += 1
            self._reset_round(now, direction=-1)

    def _intersects_paddle(self, paddle_x: int, paddle_y: float) -> bool:
        return (
            self.ball_x < paddle_x + self.PADDLE_WIDTH
            and self.ball_x + self.BALL_SIZE > paddle_x
            and self.ball_y < paddle_y + self.PADDLE_HEIGHT
            and self.ball_y + self.BALL_SIZE > paddle_y
        )

    def _apply_deflection(self, paddle_y: float) -> None:
        paddle_center = paddle_y + self.PADDLE_HEIGHT / 2
        ball_center = self.ball_y + self.BALL_SIZE / 2
        offset = (ball_center - paddle_center) / (self.PADDLE_HEIGHT / 2)
        offset = max(-1.0, min(1.0, offset))
        self.ball_vy = offset * self.BALL_SPEED

    def to_payload(self) -> Dict[str, Any]:
        return {
            "id": self.app_id,
            "name": self.name,
            "type": "pong",
            "field": {
                "width": self.FIELD_WIDTH,
                "height": self.FIELD_HEIGHT,
            },
            "ball": {
                "x": int(self.ball_x),
                "y": int(self.ball_y),
                "size": self.BALL_SIZE,
            },
            "player": {
                "x": self.PLAYER_X,
                "y": int(self.player_y),
                "width": self.PADDLE_WIDTH,
                "height": self.PADDLE_HEIGHT,
            },
            "cpu": {
                "x": self.CPU_X,
                "y": int(self.cpu_y),
                "width": self.PADDLE_WIDTH,
                "height": self.PADDLE_HEIGHT,
            },
            "score": {
                "player": self.score_player,
                "cpu": self.score_cpu,
            },
        }


class AppLauncherWidget(Widget):
    """Widget that launches a full-screen app."""

    def __init__(self, app: App):
        super().__init__(f"app_{app.app_id}", app.name)
        self.app = app
        self.app_id = app.app_id
        self.app_name = app.name

    def to_payload(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "id": self.widget_id,
            "name": self.name,
            "type": "app_launcher",
            "app_id": self.app_id,
            "app_name": self.app_name,
        }
        if self.app_id == "spotify":
            app_payload = self.app.to_payload()
            payload["preview_type"] = "spotify"
            payload["preview"] = {
                "track_name": app_payload.get("track_name"),
                "artist_name": app_payload.get("artist_name"),
                "is_playing": app_payload.get("is_playing"),
                "progress_ms": app_payload.get("progress_ms"),
                "duration_ms": app_payload.get("duration_ms"),
                "authenticated": app_payload.get("authenticated"),
                "progress_text": app_payload.get("progress_text"),
                "duration_text": app_payload.get("duration_text"),
            }
        return payload


class SpotifyClient:
    def __init__(self, token_file: Path):
        self.token_file = token_file
        self.client_id: Optional[str] = None
        self.client_secret: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.redirect_uri: Optional[str] = None
        self.access_token: Optional[str] = None
        self.expires_at: float = 0.0
        self._lock = threading.RLock()
        self.pending = self.blocked = self.problem = None
        self.verified = False
        self.rotation_unsaved = False
        self.retry_at = self.failures = 0
        self.load_config()

    def load_config(self) -> None:
        with self._lock:
            if not self.token_file.exists():
                return
            try:
                data = json.loads(self.token_file.read_text(encoding="utf-8"))
                self.client_id = data.get("client_id")
                self.client_secret = data.get("client_secret")
                self.refresh_token = data.get("refresh_token")
                self.redirect_uri = data.get("redirect_uri")
                if data.get("blocked") in ("reauthorize", "invalid_client"):
                    self.blocked = data["blocked"]
            except Exception:
                print("Could not read Spotify configuration")

    def save_config(self, client_id, client_secret, refresh_token=None, redirect_uri=None, *, blocked=None):
        with self._lock:
            if client_id == self.client_id and refresh_token is None:
                refresh_token = self.refresh_token
            data = dict(client_id=client_id, client_secret=client_secret,
                        refresh_token=refresh_token, redirect_uri=redirect_uri or self.redirect_uri,
                        blocked=blocked)
            tmp = self.token_file.with_suffix(".tmp")
            with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
                json.dump(data, f)
            tmp.replace(self.token_file)
            self.client_id, self.client_secret = client_id, client_secret
            self.refresh_token, self.redirect_uri = refresh_token, data["redirect_uri"]
            self.blocked = blocked
            self.rotation_unsaved = False
            self.access_token = None
            self.verified = False

    def is_configured(self):
        return bool(self.client_id and self.client_secret)

    def is_authenticated(self):
        return self.verified and not self.blocked

    def can_poll(self):
        return (self.is_configured() and bool(self.refresh_token) and not self.blocked
                and time.time() >= self.retry_at)

    def status(self):
        state = self.blocked or self.problem
        if not state:
            state = "connected" if self.is_authenticated() else (
                "checking" if self.can_poll() else "not_connected")
        return dict(configured=self.is_configured(), authenticated=self.is_authenticated(),
                    state=state, redirect_uri=self.redirect_uri or "",
                    retry_after=max(0, int(self.retry_at - time.time() + 0.99)))

    def begin_auth(self, cid, secret, uri, wide):
        if not all(isinstance(field, str) for field in (cid or "", secret or "", uri)):
            raise ValueError("Invalid Spotify settings.")
        if not cid and not secret:
            cid, secret = self.client_id, self.client_secret
        if not cid or not secret:
            raise ValueError("Enter both Client ID and Client Secret.")
        state = secrets.token_urlsafe(32)
        with self._lock:
            self.pending = (state, time.time() + 600, cid, secret, uri, wide)
        return "https://accounts.spotify.com/authorize?" + urlencode(dict(
            client_id=cid, response_type="code", redirect_uri=uri, state=state,
            scope="user-read-playback-state user-modify-playback-state user-read-currently-playing",
            show_dialog="true"))

    def exchange_code(self, state, code, cancelled):
        with self._lock:
            if not self.pending or self.pending[0] != state:
                return "/", "expired"
            _, deadline, cid, secret, uri, wide = self.pending
            self.pending = None
            home = "/wide.html" if wide else "/"
            if time.time() > deadline:
                return home, "expired"
            if not code:
                return home, "cancelled" if cancelled else "failed"
            result = self._token(cid, secret, dict(grant_type="authorization_code",
                                                   code=code, redirect_uri=uri))
            return home, result

    def _backoff(self, problem, seconds=0):
        self.failures = min(7, self.failures + 1)
        self.problem = problem
        self.retry_at = time.time() + max(seconds, min(300, 5 * 2 ** (self.failures - 1)))

    def _healthy(self):
        self.problem = None
        self.retry_at = self.failures = 0

    @staticmethod
    def _error(exc):
        try:
            error = json.loads(exc.read()).get("error")
            return error.get("reason") if isinstance(error, dict) else error
        except Exception:
            return None

    def _limited(self, exc, reason):
        try:
            seconds = int((exc.headers or {}).get("Retry-After", 0))
        except (ValueError, TypeError):
            seconds = 0
        if reason == "QUOTA_EXCEEDED":
            self._backoff("quota", seconds or 86400)
        else:
            self._backoff("rate_limit", seconds)
        return self.problem

    def _token(self, cid, secret, fields):
        refreshing = fields["grant_type"] == "refresh_token"
        basic = base64.b64encode(f"{cid}:{secret}".encode()).decode()
        req = Request("https://accounts.spotify.com/api/token", data=urlencode(fields).encode(),
                      headers={"Authorization": "Basic " + basic,
                               "Content-Type": "application/x-www-form-urlencoded"})
        try:
            with urlopen(req, timeout=8) as resp:
                data = json.load(resp)
            access = data.get("access_token")
            refresh = data.get("refresh_token") or (self.refresh_token if refreshing else None)
            ttl = int(data.get("expires_in", 3600))
            if not all(isinstance(value, str) and value.strip() for value in (access, refresh)) or ttl <= 0:
                raise ValueError()
        except HTTPError as exc:
            with exc:
                reason = self._error(exc)
            if exc.code == 429:
                return self._limited(exc, reason)
            if reason in ("invalid_grant", "invalid_client"):
                if not refreshing:
                    return "expired" if reason == "invalid_grant" else "invalid_client"
                problem = "reauthorize" if reason == "invalid_grant" else "invalid_client"
                try:
                    self.save_config(cid, secret, blocked=problem)
                except OSError:
                    self.blocked = problem
                return problem
            problem = "temporary" if exc.code >= 500 else "failed"
        except (URLError, OSError):
            problem = "network"
        except Exception:
            problem = "temporary"
        else:
            if not refreshing or refresh != self.refresh_token or self.rotation_unsaved:
                try:
                    self.save_config(cid, secret, refresh, fields.get("redirect_uri"))
                except OSError:
                    if refreshing:
                        # Rotation may already have invalidated the old refresh token.
                        self.rotation_unsaved = True
                        self.refresh_token = refresh
                        self._backoff("storage")
                    return "storage"
            self.access_token = access
            self.expires_at = time.time() + ttl - min(60, ttl / 2)
            self.verified = True
            if not refreshing and self.problem not in ("quota", "rate_limit"):
                self._healthy()
            return "success"
        if refreshing:
            self._backoff(problem)
        return problem

    def _get_access_token(self):
        if not self.can_poll():
            return None
        if not self.access_token or time.time() >= self.expires_at:
            if self._token(self.client_id, self.client_secret, dict(
                    grant_type="refresh_token", refresh_token=self.refresh_token)) != "success":
                return None
        return self.access_token

    def _api_request(self, method, endpoint, params=None, json_body=None):
        # Serialize refresh, rotation, and retries across playback and control threads.
        with self._lock:
            url = "https://api.spotify.com/v1" + endpoint
            if params:
                url += "?" + urlencode(params)
            for attempt in range(2):
                token = self._get_access_token()
                if not token:
                    return None
                headers = {"Authorization": "Bearer " + token, "Accept": "application/json"}
                body = None if method == "GET" else b""
                if json_body is not None:
                    headers["Content-Type"] = "application/json"
                    body = json.dumps(json_body).encode()
                req = Request(url, data=body, headers=headers, method=method)
                try:
                    with urlopen(req, timeout=5) as resp:
                        result = {} if method != "GET" or resp.status == 204 else json.load(resp)
                    if method == "GET" and (not isinstance(result, dict) or (
                            endpoint.endswith("/currently-playing") and resp.status != 204
                            and "item" not in result)):
                        raise ValueError()
                    if endpoint.endswith("/currently-playing"):
                        self._healthy()
                    return result
                except HTTPError as exc:
                    with exc:
                        reason = self._error(exc) if exc.code == 429 else None
                    if exc.code == 401:
                        self.access_token = None
                        if not attempt:
                            continue
                        self._backoff("unauthorized", 60)
                    elif exc.code == 429:
                        self._limited(exc, reason)
                    elif endpoint.startswith("/artists/") and exc.code in (403, 404):
                        # Cache unavailable optional artwork without stalling playback.
                        return {}
                    elif exc.code >= 500 or method == "GET":
                        self._backoff("forbidden" if exc.code == 403 else "temporary")
                except (URLError, OSError):
                    self._backoff("network")
                except Exception:
                    self._backoff("temporary")
                return None

    def get_artist(self, artist_id: str) -> Optional[Dict]:
        return self._api_request("GET", f"/artists/{artist_id}")

    def get_currently_playing(self) -> Optional[Dict]:
        return self._api_request("GET", "/me/player/currently-playing")

    def play(self) -> None:
        self._api_request("PUT", "/me/player/play")

    def pause(self) -> None:
        self._api_request("PUT", "/me/player/pause")

    def next_track(self) -> None:
        self._api_request("POST", "/me/player/next")

    def previous_track(self) -> None:
        self._api_request("POST", "/me/player/previous")

    def seek(self, position_ms: int) -> None:
        self._api_request("PUT", "/me/player/seek", params={"position_ms": position_ms})


class SpotifyApp(App):
    def __init__(self, client: SpotifyClient):
        super().__init__("spotify", "Spotify")
        self.client = client
        self.track_name: str = ""
        self.artist_name: str = ""
        self.is_playing: bool = False
        self.progress_ms: int = 0
        self.duration_ms: int = 0
        self.last_fetch_time: float = 0
        self._scrub_target: Optional[int] = None
        self._last_scrub_time: float = 0
        self._last_btn1_time: float = 0
        self._last_btn2_time: float = 0
        self._last_dial_time: float = 0
        self._last_user_action_time: float = 0
        self._playback_stopped_time: float = time.time()
        self._fetch_in_flight = False
        self._playback_started_event = False
        self._playback_stopped_event = False
        self._artist_image_cache: Dict[str, str] = {}
        self.artist_image_url: str = ""

    def reset(self) -> None:
        self._scrub_target = None
        self.last_fetch_time = 0
        self._fetch_now()

    def _fetch_now(self) -> None:
        if self._fetch_in_flight:
            return
        self._fetch_in_flight = True

        def fetch() -> None:
            try:
                previous_playing = self.is_playing
                data = self.client.get_currently_playing()
                now = time.time()
                can_apply_playback_state = now - getattr(self, "_last_user_action_time", 0) > 3.0
                if isinstance(data, dict):
                    item = data.get("item")
                    if item:
                        self.track_name = item.get("name", "")
                        artists = item.get("artists", []) if isinstance(item.get("artists"), list) else []
                        self.artist_name = ", ".join(a.get("name", "") for a in artists if isinstance(a, dict))
                        self.duration_ms = int(item.get("duration_ms", 0) or 0)
                        album_images = item.get("album", {}).get("images", []) if isinstance(item.get("album"), dict) else []
                        if album_images and len(album_images) > 0:
                            sorted_album_imgs = sorted(
                                album_images,
                                key=lambda img: (int(img.get("width") or 0) * int(img.get("height") or 0)) or int(img.get("width") or 0) or int(img.get("height") or 0),
                                reverse=True
                            )
                            self.album_art_url = str(sorted_album_imgs[0].get("url", "") or "")
                        else:
                            self.album_art_url = ""

                        if can_apply_playback_state:
                            self.progress_ms = int(data.get("progress_ms", 0) or 0)
                            self.is_playing = bool(data.get("is_playing", False))

                        # Fetch max resolution artist picture from Spotify API
                        primary_artist_id = artists[0].get("id") if artists and isinstance(artists[0], dict) else None
                        if primary_artist_id:
                            if primary_artist_id not in self._artist_image_cache:
                                self.artist_image_url = ""
                                try:
                                    artist_data = self.client.get_artist(primary_artist_id)
                                    if isinstance(artist_data, dict):
                                        art_imgs = artist_data.get("images", [])
                                        if art_imgs and len(art_imgs) > 0:
                                            sorted_art_imgs = sorted(
                                                art_imgs,
                                                key=lambda img: (int(img.get("width") or 0) * int(img.get("height") or 0)) or int(img.get("width") or 0) or int(img.get("height") or 0),
                                                reverse=True
                                            )
                                            self._artist_image_cache[primary_artist_id] = str(sorted_art_imgs[0].get("url", "") or "")
                                        else:
                                            self._artist_image_cache[primary_artist_id] = ""
                                except Exception:
                                    self._artist_image_cache[primary_artist_id] = ""
                            self.artist_image_url = self._artist_image_cache.get(primary_artist_id, "")
                        else:
                            self.artist_image_url = ""
                    else:
                        self.track_name = ""
                        self.artist_name = ""
                        self.album_art_url = ""
                        self.artist_image_url = ""
                        self.duration_ms = 0
                        self.progress_ms = 0
                        self.is_playing = False

                # None is an unavailable sample. Only a successful empty response stops playback.
                if not previous_playing and self.is_playing:
                    self._playback_started_event = True
                if previous_playing and not self.is_playing:
                    self._playback_stopped_event = True
                    self._playback_stopped_time = now
                self.last_fetch_time = now
            finally:
                self._fetch_in_flight = False
        threading.Thread(target=fetch, daemon=True).start()

    def update(self, now: float, dt: float, *, poll_interval: float = SPOTIFY_ACTIVE_POLL_SECONDS) -> None:
        if not self.client.can_poll():
            return

        if self._scrub_target is not None:
            if now - self._last_scrub_time <= 0.5:
                return
            target = self._scrub_target
            self._scrub_target = None
            self._last_user_action_time = now
            threading.Thread(target=self.client.seek, args=(target,), daemon=True).start()
            self.progress_ms = target
            self.last_fetch_time = now

        if self.is_playing and self.duration_ms > 0:
            self.progress_ms = min(self.duration_ms, self.progress_ms + int(dt * 1000))
            # Check for the next song at the boundary, even on the slower background poll.
            if self.progress_ms == self.duration_ms:
                poll_interval = SPOTIFY_ACTIVE_POLL_SECONDS

        if not self._fetch_in_flight and now - self.last_fetch_time >= poll_interval:
            self.last_fetch_time = now
            self._fetch_now()

    def update_background(self, now: float, dt: float) -> None:
        self.update(now, dt, poll_interval=SPOTIFY_BACKGROUND_POLL_SECONDS)

    def consume_playback_started_event(self) -> bool:
        started = self._playback_started_event
        self._playback_started_event = False
        return started

    def consume_playback_stopped_event(self) -> bool:
        stopped = self._playback_stopped_event
        self._playback_stopped_event = False
        return stopped

    def on_encoder(self, delta: int) -> None:
        if self.duration_ms == 0:
            return
        if self._scrub_target is None:
            self._scrub_target = self.progress_ms
        self._scrub_target += delta * 5000  # 5 seconds per tick
        self._scrub_target = max(0, min(self._scrub_target, self.duration_ms))
        self.progress_ms = self._scrub_target
        self._last_scrub_time = time.time()
        self._last_user_action_time = time.time()

    def on_dial_press(self) -> None:
        now = time.time()
        if now - getattr(self, "_last_dial_time", 0) < 0.5:
            return
        self._last_dial_time = now
        self._last_user_action_time = now
        
        if self.is_playing:
            threading.Thread(target=self.client.pause, daemon=True).start()
            self.is_playing = False
            self._playback_stopped_time = now
        else:
            threading.Thread(target=self.client.play, daemon=True).start()
            self.is_playing = True

    def _switch_track(self, direction: str) -> None:
        self._last_user_action_time = time.time()
        self.progress_ms = 0
        self._scrub_target = None
        if direction == "prev":
            self.client.previous_track()
        else:
            self.client.next_track()
        time.sleep(0.4)
        self._fetch_now()

    def on_button1(self) -> None:
        now = time.time()
        if now - getattr(self, "_last_btn1_time", 0) < 0.5:
            return
        self._last_btn1_time = now
        threading.Thread(target=self._switch_track, args=("next",), daemon=True).start()

    def on_button2(self) -> None:
        now = time.time()
        if now - getattr(self, "_last_btn2_time", 0) < 0.5:
            return
        self._last_btn2_time = now
        threading.Thread(target=self._switch_track, args=("prev",), daemon=True).start()

    def to_payload(self) -> Dict[str, Any]:
        progress_ms = self._scrub_target if self._scrub_target is not None else self.progress_ms
        problem = getattr(self.client, "blocked", None) or getattr(self.client, "problem", None)
        if problem:
            conn_state = problem
        elif not self.client.is_configured():
            conn_state = "not_configured"
        elif not self.client.is_authenticated():
            conn_state = "checking" if self.client.can_poll() else "not_authenticated"
        elif not self.track_name:
            conn_state = "idle"
        else:
            conn_state = "active"

        return {
            "id": self.app_id,
            "name": self.name,
            "type": "spotify",
            "track_name": self.track_name,
            "artist_name": self.artist_name,
            "album_art_url": getattr(self, "album_art_url", ""),
            "artist_image_url": getattr(self, "artist_image_url", ""),
            "is_playing": self.is_playing,
            "progress_ms": progress_ms,
            "duration_ms": self.duration_ms,
            "progress_text": _format_duration_ms(progress_ms),
            "duration_text": _format_duration_ms(self.duration_ms),
            "authenticated": self.client.is_authenticated(),
            "connection_state": conn_state
        }


KEYBOARD_CHARS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!@#$%^&*()_+-=[]{}|;:,.<>/? ") + ["BACK", "DONE"]


class SettingsApp(App):
    def __init__(self, controller: "DashboardController", settings_store: SettingsStore):
        super().__init__("settings", "Settings")
        self.controller = controller
        self.settings = settings_store
        
        self.current_view = "main"
        self.main_menu_idx = 0
        self.main_menu_options = ["Wi-Fi", "Max Brightness", "Dim Brightness", "Motion Sensor", "Updates", "IP Address"]
        
        self.brightness_options = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
        self.motion_options = [True, False]
        
        self.sub_menu_idx = 0

        self.updates_checked = False
        self.update_status = "unknown"
        self.remote_version = None
        self.local_version = "unknown"
        self.checked_at = None
        self.remote_newer = False
        self.updates_focused = 0 # 0 for back arrow, 1 for update button

        # Wi-Fi sub-view states
        self.wifi_menu_idx = 0
        self.wifi_menu_options = ["Scan Networks", "Phone QR Setup", "Saved Networks", "Manual Keyboard", "< Back"]
        self.wifi_scanned_networks: List[Dict[str, Any]] = []
        self.wifi_list_idx = 0
        self.wifi_saved_networks: List[str] = []
        self.wifi_saved_idx = 0
        self.wifi_selected_ssid = ""
        self.wifi_password_buffer = ""
        self.wifi_keyboard_idx = 0
        self.wifi_scanning = False

    def reset(self) -> None:
        self.current_view = "main"
        self.main_menu_idx = 0

    def _trigger_wifi_scan(self) -> None:
        self.wifi_scanning = True
        def do_scan():
            networks = self.controller.wifi_manager.scan_networks()
            self.wifi_scanned_networks = networks
            self.wifi_scanning = False
            self.controller.mark_state_dirty()
        threading.Thread(target=do_scan, daemon=True).start()

    def on_encoder(self, delta: int) -> None:
        if self.current_view == "main":
            self.main_menu_idx = (self.main_menu_idx + delta) % len(self.main_menu_options)
        elif self.current_view in ("max_brightness", "dim_brightness"):
            self.sub_menu_idx = max(0, min(len(self.brightness_options) - 1, self.sub_menu_idx + delta))
            val = self.brightness_options[self.sub_menu_idx]
            if self.controller.motion_manager._display_set_brightness:
                self.controller.motion_manager._display_set_brightness(int(val / 100 * 255))
        elif self.current_view == "motion_sensor":
            self.sub_menu_idx = (self.sub_menu_idx + delta) % len(self.motion_options)
        elif self.current_view == "updates":
            if self.remote_newer:
                self.updates_focused = (self.updates_focused + delta) % 2
        elif self.current_view == "wifi_main":
            self.wifi_menu_idx = (self.wifi_menu_idx + delta) % len(self.wifi_menu_options)
        elif self.current_view == "wifi_list":
            total = len(self.wifi_scanned_networks) + 1  # 0 is < Back
            self.wifi_list_idx = max(0, min(total - 1, self.wifi_list_idx + delta))
        elif self.current_view == "wifi_saved":
            total = len(self.wifi_saved_networks) + 1
            self.wifi_saved_idx = max(0, min(total - 1, self.wifi_saved_idx + delta))
        elif self.current_view == "wifi_keyboard":
            self.wifi_keyboard_idx = (self.wifi_keyboard_idx + delta) % len(KEYBOARD_CHARS)
        self.controller.mark_state_dirty()

    def on_dial_press(self) -> None:
        if self.current_view == "main":
            selected = self.main_menu_options[self.main_menu_idx]
            if selected == "Wi-Fi":
                self.current_view = "wifi_main"
                self.wifi_menu_idx = 0
            elif selected == "IP Address":
                self.current_view = "ip_address"
            elif selected == "Max Brightness":
                self.current_view = "max_brightness"
                try:
                    self.sub_menu_idx = self.brightness_options.index(self.settings.max_brightness)
                except ValueError:
                    self.sub_menu_idx = len(self.brightness_options) - 1
            elif selected == "Dim Brightness":
                self.current_view = "dim_brightness"
                try:
                    self.sub_menu_idx = self.brightness_options.index(self.settings.dim_brightness)
                except ValueError:
                    self.sub_menu_idx = 0
            elif selected == "Motion Sensor":
                self.current_view = "motion_sensor"
                self.sub_menu_idx = 0 if self.settings.motion_sensor else 1
            elif selected == "Updates":
                self.current_view = "updates"
                self.updates_focused = 0
                self._check_updates()

        elif self.current_view == "wifi_main":
            selected = self.wifi_menu_options[self.wifi_menu_idx]
            if selected == "Scan Networks":
                self.current_view = "wifi_list"
                self.wifi_list_idx = 0
                self._trigger_wifi_scan()
            elif selected == "Phone QR Setup":
                self.controller.wifi_manager.enable_ap_mode()
                self.current_view = "wifi_qr"
            elif selected == "Saved Networks":
                self.wifi_saved_networks = self.controller.wifi_manager.get_saved_networks()
                self.wifi_saved_idx = 0
                self.current_view = "wifi_saved"
            elif selected == "Manual Keyboard":
                self.current_view = "wifi_keyboard"
                self.wifi_password_buffer = ""
                self.wifi_keyboard_idx = 0
            elif selected == "< Back":
                self.current_view = "main"

        elif self.current_view == "wifi_list":
            if self.wifi_list_idx == 0:
                self.current_view = "wifi_main"
            else:
                net_idx = self.wifi_list_idx - 1
                if net_idx < len(self.wifi_scanned_networks):
                    net = self.wifi_scanned_networks[net_idx]
                    self.wifi_selected_ssid = net.get("ssid", "")
                    self.wifi_password_buffer = ""
                    self.wifi_keyboard_idx = 0
                    self.current_view = "wifi_keyboard"

        elif self.current_view == "wifi_saved":
            if self.wifi_saved_idx == 0:
                self.current_view = "wifi_main"
            else:
                idx = self.wifi_saved_idx - 1
                if idx < len(self.wifi_saved_networks):
                    ssid = self.wifi_saved_networks[idx]
                    def connect_saved():
                        self.controller.wifi_manager.connect_network(ssid)
                        self.controller.mark_state_dirty()
                    threading.Thread(target=connect_saved, daemon=True).start()
                    self.current_view = "wifi_main"

        elif self.current_view == "wifi_qr":
            self.current_view = "wifi_main"

        elif self.current_view == "wifi_keyboard":
            char = KEYBOARD_CHARS[self.wifi_keyboard_idx]
            if char == "BACK":
                self.wifi_password_buffer = self.wifi_password_buffer[:-1]
            elif char == "DONE":
                ssid = self.wifi_selected_ssid or self.controller.wifi_manager.connected_ssid or "Wi-Fi"
                passw = self.wifi_password_buffer
                def connect_bg():
                    self.controller.wifi_manager.connect_network(ssid, passw)
                    self.controller.mark_state_dirty()
                threading.Thread(target=connect_bg, daemon=True).start()
                self.current_view = "wifi_main"
            else:
                self.wifi_password_buffer += char

        elif self.current_view == "ip_address":
            self.current_view = "main"
        elif self.current_view == "max_brightness":
            self.settings.max_brightness = self.brightness_options[self.sub_menu_idx]
            self.settings.save()
            if self.controller.motion_manager._display_set_brightness:
                self.controller.motion_manager._display_set_brightness(int(self.settings.max_brightness / 100 * 255))
            self.current_view = "main"
        elif self.current_view == "dim_brightness":
            self.settings.dim_brightness = self.brightness_options[self.sub_menu_idx]
            self.settings.save()
            if self.controller.motion_manager._display_set_brightness:
                self.controller.motion_manager._display_set_brightness(int(self.settings.max_brightness / 100 * 255))
            self.current_view = "main"
        elif self.current_view == "motion_sensor":
            self.settings.motion_sensor = self.motion_options[self.sub_menu_idx]
            self.settings.save()
            self.current_view = "main"
            self.controller.motion_manager.report_user_activity()
        elif self.current_view == "updates":
            if self.updates_focused == 0:
                self.current_view = "main"
            elif self.updates_focused == 1 and self.remote_newer:
                self.controller._execute_update_software()
        self.controller.mark_state_dirty()

    def _check_updates(self):
        self.updates_checked = False
        def fetch():
            try:
                repo = os.getenv("GITHUB_REPO", "MichaelDors/dash").strip() or "MichaelDors/dash"
                branch = os.getenv("GITHUB_BRANCH", "main").strip() or "main"
                if DASH_LAUNCHER_AVAILABLE and dash_launcher is not None:
                    self.local_version = dash_launcher.read_local_version()
                    self.remote_version = dash_launcher.fetch_remote_version(repo, branch)
                    self.remote_newer = dash_launcher.is_newer(self.remote_version, self.local_version)
                    if self.remote_newer:
                        self.update_status = "Update available"
                    else:
                        self.update_status = "Up to date"
                else:
                    self.update_status = "Launcher not available"
                self.checked_at = datetime.now()
            except Exception as e:
                self.update_status = f"Error: {e}"
            self.updates_checked = True
            self.controller.mark_state_dirty()
        threading.Thread(target=fetch, daemon=True).start()

    def to_payload(self) -> Dict[str, Any]:
        payload = super().to_payload()
        payload["type"] = "settings"
        payload["current_view"] = self.current_view
        payload["main_menu_idx"] = self.main_menu_idx
        ip_addr = get_local_ip()
        payload["ip_address"] = ip_addr
        
        main_options = []
        for opt in self.main_menu_options:
            val = ""
            if opt == "IP Address":
                val = ip_addr
            elif opt == "Wi-Fi":
                val = self.controller.wifi_manager.connected_ssid or ("AP Setup" if self.controller.wifi_manager.ap_mode_active else "Off")
            elif opt == "Max Brightness":
                val = str(self.settings.max_brightness)
            elif opt == "Dim Brightness":
                val = str(self.settings.dim_brightness)
            elif opt == "Motion Sensor":
                val = "On" if self.settings.motion_sensor else "Off"
            main_options.append({"name": opt, "value": val, "is_subpage": opt in ("Wi-Fi", "Updates", "IP Address")})
        payload["main_menu_options"] = main_options
        
        if self.current_view == "max_brightness":
            payload["sub_menu_options"] = [str(x) for x in self.brightness_options]
            payload["sub_menu_idx"] = self.sub_menu_idx
        elif self.current_view == "dim_brightness":
            payload["sub_menu_options"] = [str(x) for x in self.brightness_options]
            payload["sub_menu_idx"] = self.sub_menu_idx
        elif self.current_view == "motion_sensor":
            payload["sub_menu_options"] = ["On", "Off"]
            payload["sub_menu_idx"] = self.sub_menu_idx
        elif self.current_view == "updates":
            payload["updates_checked"] = self.updates_checked
            payload["update_status"] = self.update_status
            payload["remote_version"] = self.remote_version
            payload["local_version"] = self.local_version
            payload["checked_at"] = self.checked_at.isoformat(timespec="seconds") if self.checked_at else None
            payload["remote_newer"] = self.remote_newer
            payload["updates_focused"] = self.updates_focused
            payload["branch"] = os.getenv("GITHUB_BRANCH", "main").strip() or "main"
        elif self.current_view == "wifi_main":
            payload["wifi_menu_options"] = self.wifi_menu_options
            payload["wifi_menu_idx"] = self.wifi_menu_idx
            payload["wifi_status"] = self.controller.wifi_manager.last_status_message
            payload["wifi_connected_ssid"] = self.controller.wifi_manager.connected_ssid
        elif self.current_view == "wifi_list":
            payload["wifi_scanned_networks"] = self.wifi_scanned_networks
            payload["wifi_list_idx"] = self.wifi_list_idx
            payload["wifi_scanning"] = self.wifi_scanning
        elif self.current_view == "wifi_saved":
            payload["wifi_saved_networks"] = self.wifi_saved_networks
            payload["wifi_saved_idx"] = self.wifi_saved_idx
        elif self.current_view == "wifi_qr":
            url_target = f"http://{ip_addr}:8080/wifi" if ip_addr != "127.0.0.1" else "http://192.168.4.1:8080/wifi"
            payload["wifi_qr_b64"] = generate_qr_base64(url_target)
            payload["wifi_ap_ssid"] = self.controller.wifi_manager.ap_ssid
        elif self.current_view == "wifi_keyboard":
            payload["wifi_selected_ssid"] = self.wifi_selected_ssid
            payload["wifi_password_buffer"] = self.wifi_password_buffer
            payload["wifi_keyboard_idx"] = self.wifi_keyboard_idx
            payload["wifi_keyboard_char"] = KEYBOARD_CHARS[self.wifi_keyboard_idx]
        
        return payload


class DashboardController:
    """Coordinates widgets, motion state, and hardware/button actions."""

    def __init__(self, sensor_available: bool, spotify_client: Optional[SpotifyClient] = None):
        self.settings = SettingsStore(BASE_DIR / "settings.json")
        self.wifi_manager = WifiManager(self.settings)
        self.phone_state = PhoneStateManager(BASE_DIR / "phone_state.json")
        self.motion_manager = MotionSensorManager(sensor_available, self.settings, self.phone_state)
        self.convex_syncer = ConvexCloudSyncer(self.settings, self.phone_state, self.motion_manager, self)
        # Color frame media has its own worker/cache; it never enters OLED widget state.
        self.photo_frame = PhotoFrameManager(BASE_DIR)
        self.sports = SportsManager(BASE_DIR)
        self.spotify_client = spotify_client or SpotifyClient(BASE_DIR / "spotify_tokens.json")
        self.apps: List[App] = [
            PongApp(),
            SpotifyApp(self.spotify_client),
            SettingsApp(self, self.settings),
            SportsApp(self.sports),
        ]
        self._app_by_id = {app.app_id: app for app in self.apps}
        self.active_app: Optional[App] = None
        self._dial_pressed_at: Optional[float] = None
        self._dial_exit_hold_active = False
        self._dial_exit_progress = 0.0
        self._dial_ignore_release = False
        self._power_off_hold_active = False
        self._spotify_app_auto_opened = False
        self._spotify_accumulated_play_time = 0.0
        self._spotify_pause_start_time = 0.0
        self._sports_preview_seen = set()
        self._sports_preview_return_index = None
        self._previous_widget_index: Optional[int] = None
        self._power_off_progress = 0.0
        self._power_off_pressed_at: Optional[float] = None
        self._restart_hold_active = False
        self._restart_progress = 0.0
        self._restart_pressed_at: Optional[float] = None
        self._last_update_time: Optional[float] = None
        self.widgets: List[Widget] = [
            TimeWidget(),
            WeatherWidget(),
            ClickCounterWidget(),
            TimerWidget(),
            MotionStatusWidget(self.motion_manager),
            VersionStatusWidget(),
            PhotoWidget(),
            *[AppLauncherWidget(app) for app in self.apps],
        ]
        self.spotify_app: Optional[SpotifyApp] = next((app for app in self.apps if isinstance(app, SpotifyApp)), None)
        self.timer_widget: Optional[TimerWidget] = next((widget for widget in self.widgets if isinstance(widget, TimerWidget)), None)
        self.current_widget_index = 0
        self._last_interaction_time = time.time()

        self.button1_last_press = 0.0
        self.button2_last_press = 0.0
        self.button_cooldown = 0.1

        self.wide_slots: List[str] = ["spotify", "weather"]
        self._lock = threading.Lock()
        
        self._state_dirty = False
        self._last_save_time = 0.0
        self.load_widget_state()
        self.load_wide_widget_state()

    def mark_state_dirty(self) -> None:
        self._state_dirty = True

    def load_widget_state(self) -> None:
        try:
            path = BASE_DIR / "widget_state.json"
            if path.exists():
                state = json.loads(path.read_text())
                for widget in self.widgets:
                    if widget.widget_id in state:
                        widget.set_state(state[widget.widget_id])
                if "current_widget_index" in state:
                    idx = int(state["current_widget_index"])
                    if 0 <= idx < len(self.widgets):
                        self.current_widget_index = idx
        except Exception as exc:
            print(f"Error loading widget state: {exc}")

    def load_wide_widget_state(self) -> None:
        try:
            path = BASE_DIR / "widget_state_wide.json"
            if path.exists():
                data = json.loads(path.read_text())
                if isinstance(data, dict) and "slots" in data and isinstance(data["slots"], list):
                    self.wide_slots = [str(s) for s in data["slots"] if isinstance(s, str)][:3]
        except Exception as exc:
            print(f"Error loading wide widget state: {exc}")

    def save_wide_slots(self, slots: List[str]) -> List[str]:
        valid_apps = {"spotify", "weather", "timer", "click_counter", "photo", "motion_status", "version_status", "sports"}
        filtered = [s for s in slots if isinstance(s, str) and s in valid_apps][:3]
        with self._lock:
            self.wide_slots = filtered
        try:
            path = BASE_DIR / "widget_state_wide.json"
            tmp_path = path.with_suffix('.tmp')
            tmp_path.write_text(json.dumps({"slots": self.wide_slots}))
            tmp_path.replace(path)
        except Exception as exc:
            print(f"Error saving wide widget state: {exc}")
        return self.wide_slots

    def get_wide_slots(self) -> List[str]:
        with self._lock:
            return list(self.wide_slots)

    def get_wide_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            widget_payloads = {}
            for w in self.widgets:
                widget_payloads[w.widget_id] = w.to_payload()

            app_payloads = {}
            for app in self.apps:
                app_payloads[app.app_id] = app.to_payload()

            motion = self.motion_manager.get_status()
            display_mode = "on"
            if motion["display_off"]:
                display_mode = "off"
            elif motion["display_dimmed"]:
                display_mode = "dim"

            spotify_status = self.spotify_client.status()

            version_str = "1.7.0"
            try:
                version_file = BASE_DIR / "VERSION"
                if version_file.exists():
                    version_str = version_file.read_text().strip()
            except Exception:
                pass

            reload_req = getattr(self, "_reload_web_requested", False)
            if reload_req:
                self._reload_web_requested = False

            return {
                "generated_at": datetime.now().isoformat(timespec="seconds"),
                "version": version_str,
                "reload_requested": reload_req,
                "display_mode": display_mode,
                "motion": motion,
                "phone_state": self.phone_state.get_state(),
                "convex_status": self.convex_syncer.get_status(),
                "spotify_status": spotify_status,
                "settings": {
                    "max_brightness": getattr(self.settings, "max_brightness", 100),
                    "dim_brightness": getattr(self.settings, "dim_brightness", 10),
                    "motion_sensor": getattr(self.settings, "motion_sensor", True),
                    "dim_delay": getattr(self.settings, "dim_delay", 30),
                    "off_delay": getattr(self.settings, "off_delay", 90),
                    "cloud_sync_enabled": getattr(self.settings, "cloud_sync_enabled", True),
                    "convex_url": getattr(self.settings, "convex_url", "https://tremendous-tiger-513.convex.cloud"),
                    "convex_query_path": getattr(self.settings, "convex_query_path", "dashvars:get"),
                    "convex_mutation_path": getattr(self.settings, "convex_mutation_path", "dashvars:set"),
                    "cloud_poll_interval": getattr(self.settings, "cloud_poll_interval", 5),
                },
                "slots": self.wide_slots,
                "widgets": widget_payloads,
                "apps": app_payloads
            }

    def dispatch_wide_action(self, action: str, params: Dict[str, Any]) -> bool:
        with self._lock:
            if action in ("sports_next", "sports_prev", "sports_select"):
                if action == "sports_select":
                    try:
                        selected = self.sports.select_game_id(params.get("game_id"))
                    except (ValueError, TypeError):
                        return False
                    if not selected:
                        return False
                else:
                    self.sports.select_game(1 if action == "sports_next" else -1)
                self.motion_manager.report_user_activity(motion=False)
                return True
            if action in ("activity", "wake", "press"):
                if action == "wake" and not self.phone_state.is_home:
                    return True
                self.motion_manager.report_user_activity(motion=False)
                self.mark_state_dirty()
                return True
            if action == "reload_web_interface" or action == "reload_page":
                self._reload_web_requested = True
                return True
            if action == "set_max_brightness":
                val = params.get("value")
                if val is not None:
                    self.settings.max_brightness = max(10, min(100, int(val)))
                    self.save_widget_state()
                    if self.motion_manager._display_set_brightness:
                        self.motion_manager._display_set_brightness(int(self.settings.max_brightness / 100 * 255))
                return True
            if action == "set_dim_brightness":
                val = params.get("value")
                if val is not None:
                    self.settings.dim_brightness = max(0, min(100, int(val)))
                    self.save_widget_state()
                return True
            if action == "toggle_motion_sensor":
                self.settings.motion_sensor = not getattr(self.settings, "motion_sensor", True)
                self.save_widget_state()
                return True
            if action == "set_phone_state":
                self.phone_state.update_state(
                    sleep_focus=params.get("sleep_focus"),
                    is_home=params.get("is_home"),
                    focus_mode=params.get("focus_mode"),
                    battery_level=params.get("battery_level"),
                    source="web",
                )
                self.motion_manager.sync_power_state()
                self.mark_state_dirty()
                return True
            if action == "toggle_sleep_focus":
                new_val = not self.phone_state.sleep_focus
                self.phone_state.update_state(sleep_focus=new_val, source="web")
                self.motion_manager.sync_power_state()
                self.mark_state_dirty()
                return True
            if action in ("toggle_presence", "toggle_home"):
                new_val = not self.phone_state.is_home
                self.phone_state.update_state(is_home=new_val, source="web")
                self.motion_manager.sync_power_state()
                self.mark_state_dirty()
                return True
            if action == "save_convex_config":
                if "convex_url" in params:
                    self.settings.convex_url = str(params["convex_url"]).strip()
                if "convex_query_path" in params:
                    self.settings.convex_query_path = str(params["convex_query_path"]).strip()
                if "convex_mutation_path" in params:
                    self.settings.convex_mutation_path = str(params["convex_mutation_path"]).strip()
                if "convex_auth_token" in params:
                    self.settings.convex_auth_token = str(params["convex_auth_token"]).strip()
                if "cloud_sync_enabled" in params:
                    self.settings.cloud_sync_enabled = bool(params["cloud_sync_enabled"])
                if "cloud_poll_interval" in params:
                    try:
                        self.settings.cloud_poll_interval = max(2, min(120, int(params["cloud_poll_interval"])))
                    except (ValueError, TypeError):
                        pass
                self.settings.save()
                self.mark_state_dirty()
                return True
            if action == "update_software":
                self._execute_update_software(quiet=False)
                return True
            if action == "restart":
                def do_restart():
                    time.sleep(0.5)
                    os.system("sudo reboot")
                threading.Thread(target=do_restart, daemon=True).start()
                return True
            if action == "shutdown":
                def do_shutdown():
                    time.sleep(0.5)
                    os.system("sudo shutdown -h now")
                threading.Thread(target=do_shutdown, daemon=True).start()
                return True
            if action == "spotify_toggle":
                if self.spotify_app:
                    self.spotify_app.on_dial_press()
                return True
            if action == "spotify_play":
                if self.spotify_app and self.spotify_client.is_authenticated():
                    threading.Thread(target=self.spotify_client.play, daemon=True).start()
                    self.spotify_app.is_playing = True
                return True
            if action == "spotify_pause":
                if self.spotify_app and self.spotify_client.is_authenticated():
                    threading.Thread(target=self.spotify_client.pause, daemon=True).start()
                    self.spotify_app.is_playing = False
                return True
            if action == "spotify_next":
                if self.spotify_app:
                    self.spotify_app.on_button1()
                return True
            if action == "spotify_prev":
                if self.spotify_app:
                    self.spotify_app.on_button2()
                return True
            if action == "spotify_seek":
                pos = params.get("position_ms")
                if pos is not None and self.spotify_app:
                    pos = int(pos)
                    self.spotify_app.progress_ms = pos
                    self.spotify_app._last_user_action_time = time.time()
                    threading.Thread(target=self.spotify_client.seek, args=(pos,), daemon=True).start()
                return True
            if action == "timer_toggle":
                if self.timer_widget:
                    self.timer_widget.on_button_press()
                return True
            if action == "timer_start":
                if self.timer_widget:
                    self.timer_widget._start_timer()
                return True
            if action == "timer_pause":
                if self.timer_widget:
                    self.timer_widget._pause_timer()
                return True
            if action == "timer_reset":
                if self.timer_widget:
                    self.timer_widget.running = False
                    self.timer_widget.remaining_seconds = self.timer_widget.set_minutes * 60
                return True
            if action == "timer_add_min":
                if self.timer_widget:
                    self.timer_widget.add_minute()
                return True
            if action == "timer_sub_min":
                if self.timer_widget:
                    self.timer_widget.subtract_minute()
                return True
            if action == "timer_set_min":
                mins = params.get("minutes")
                if mins is not None and self.timer_widget:
                    self.timer_widget.set_minutes = max(1, min(99, int(mins)))
                    self.timer_widget.remaining_seconds = self.timer_widget.set_minutes * 60
                    self.timer_widget.running = False
                return True
            if action == "counter_inc":
                counter = next((w for w in self.widgets if isinstance(w, ClickCounterWidget)), None)
                if counter:
                    counter.on_button_press()
                return True
            if action == "counter_dec":
                counter = next((w for w in self.widgets if isinstance(w, ClickCounterWidget)), None)
                if counter:
                    counter.click_count = max(0, counter.click_count - 1)
                return True
            if action == "counter_reset":
                counter = next((w for w in self.widgets if isinstance(w, ClickCounterWidget)), None)
                if counter:
                    counter.on_button_hold_start()
                return True
            if action == "simulate_motion":
                self.simulate_motion()
                return True
        return False

    def mark_state_dirty(self) -> None:
        self._state_dirty = True

    def load_widget_state(self) -> None:
        try:
            path = BASE_DIR / "widget_state.json"
            if path.exists():
                state = json.loads(path.read_text())
                for widget in self.widgets:
                    if widget.widget_id in state:
                        widget.set_state(state[widget.widget_id])
                if "current_widget_index" in state:
                    idx = int(state["current_widget_index"])
                    if 0 <= idx < len(self.widgets):
                        self.current_widget_index = idx
        except Exception as exc:
            print(f"Error loading widget state: {exc}")

    def save_widget_state(self) -> None:
        try:
            path = BASE_DIR / "widget_state.json"
            tmp_path = path.with_suffix('.tmp')
            state = {widget.widget_id: widget.get_state() for widget in self.widgets}
            state["current_widget_index"] = self.current_widget_index
            tmp_path.write_text(json.dumps(state))
            tmp_path.replace(path)
        except Exception as exc:
            print(f"Error saving widget state: {exc}")

    def start(self) -> None:
        self.motion_manager.start_monitoring()
        self.convex_syncer.start()
        self.photo_frame.start()
        self.sports.start()

    def stop(self) -> None:
        self.sports.stop()
        self.photo_frame.stop()
        self.convex_syncer.stop()
        self.motion_manager.stop_monitoring()

    def update_widgets(self) -> None:
        now = time.time()
        dt = 0.1
        if self._last_update_time is not None:
            dt = max(0.0, now - self._last_update_time)
        self._last_update_time = now
        with self._lock:
            for widget in self.widgets:
                widget.update(now)
            active_app = self.active_app
            if active_app is not None:
                active_app.update(now, dt)
                self._update_exit_hold_locked(now, dt)
                if isinstance(self.active_app, SpotifyApp):
                    if self.spotify_app is not None:
                        self.spotify_app.consume_playback_stopped_event()
                        if not self.active_app.track_name and getattr(self, "_spotify_app_auto_opened", False):
                            self._exit_app_locked(ignore_release=False)
                            self._spotify_app_auto_opened = False
                            self._spotify_accumulated_play_time = 0.0
                            self._spotify_pause_start_time = 0.0
                    
                    if self.active_app is not None:
                        if self.active_app.is_playing:
                            self._spotify_accumulated_play_time = min(300.0, self._spotify_accumulated_play_time + dt)
                            self._spotify_pause_start_time = 0.0
                        else:
                            if self._spotify_pause_start_time == 0.0:
                                self._spotify_pause_start_time = now
                            
                            if getattr(self, "_spotify_app_auto_opened", False) and self._spotify_pause_start_time > 0.0:
                                dynamic_timeout = min(300.0, max(5.0, self._spotify_accumulated_play_time))
                                if now - self._spotify_pause_start_time >= dynamic_timeout:
                                    self._exit_app_locked(ignore_release=False)
                                    self._spotify_app_auto_opened = False
                                    self._spotify_accumulated_play_time = 0.0
                                    self._spotify_pause_start_time = 0.0
                                    time_widget_index = next((idx for idx, w in enumerate(self.widgets) if isinstance(w, TimeWidget)), 0)
                                    self.current_widget_index = time_widget_index
            else:
                self._dial_exit_progress = 0.0
                self._dial_exit_hold_active = False
            # The web player uses this same playback state while the OLED runs other apps.
            if self.spotify_app is not None and active_app is not self.spotify_app:
                self.spotify_app.update_background(now, dt)
                if self.spotify_app.consume_playback_started_event() and self._should_auto_switch_to_spotify_locked(now):
                    self._launch_app_locked("spotify")
                    self._spotify_app_auto_opened = True
                    self._spotify_accumulated_play_time = 0.0
                    self._spotify_pause_start_time = 0.0
                else:
                    self.spotify_app.consume_playback_stopped_event()
            self._update_power_off_locked(now, dt)
            self._update_sports_preview_locked(now)
            self._update_restart_locked(now, dt)
            
            self._check_auto_update(now)

            if self._state_dirty and now - self._last_save_time > 2.0:
                self.save_widget_state()
                self._state_dirty = False
                self._last_save_time = now

    def _update_sports_preview_locked(self, now: float) -> None:
        payload = self.sports.get_payload()
        fresh = not (payload.get("stale") or payload.get("error") or payload.get("loading"))
        live = payload.get("live_followed_games") or []
        config = payload.get("config") or {}
        if isinstance(self.active_app, SportsApp) and self.active_app.preview:
            game = next((game for game in payload.get("games", []) if game["id"] == self.active_app.game_id), None)
            still_going = game is not None and game.get("status") in {"live", "delayed"}
            if (not config.get("auto_preview", True) or (fresh and not still_going)):
                self._exit_app_locked(ignore_release=False)
                if self._sports_preview_return_index is not None:
                    self.current_widget_index = self._sports_preview_return_index
                self._sports_preview_return_index = None
            return
        phone = self.phone_state.get_state()
        suspended = phone.get("is_home") is False or phone.get("display_suspended")
        spotify_playing = self.spotify_app is not None and self.spotify_app.is_playing
        if (not fresh or not config.get("auto_preview", True) or self.active_app is not None
                or suspended or spotify_playing or (self.timer_widget and self.timer_widget.running)
                or now - self._last_interaction_time < SPOTIFY_AUTO_SWITCH_IDLE_SECONDS):
            return
        game = next((game for game in live if game["id"] not in self._sports_preview_seen), None)
        if game is None:
            return
        self._sports_preview_seen.add(game["id"])
        self._sports_preview_return_index = self.current_widget_index
        self.sports.select_game_id(game["id"])
        self._launch_app_locked("sports", auto_preview=True)
        self.active_app.preview = True
        self.active_app.game_id = game["id"]

    def _check_auto_update(self, now: float) -> None:
        if getattr(self, "_last_auto_update_check", 0) + 60 > now:
            return
        self._last_auto_update_check = now

        now_dt = datetime.now()
        is_night = 1 <= now_dt.hour < 5
        if not is_night:
            return

        status = self.motion_manager.get_status()
        if status["seconds_since_activity"] < 3600:
            return

        version_widget = next((w for w in self.widgets if isinstance(w, VersionStatusWidget)), None)
        if not version_widget:
            return
            
        payload = version_widget.to_payload()
        if payload.get("remote_newer"):
            print("Auto-update conditions met (night time, idle > 1h, update available). Restarting quietly.")
            self._execute_update_software(quiet=True)

    def _find_spotify_widget_index_locked(self) -> Optional[int]:
        for idx, widget in enumerate(self.widgets):
            if isinstance(widget, AppLauncherWidget) and widget.app_id == "spotify":
                return idx
        return None

    def _should_auto_switch_to_spotify_locked(self, now: float) -> bool:
        if self.active_app is not None:
            return False
        if self.timer_widget is not None and self.timer_widget.running:
            return False
        if now - self._last_interaction_time < SPOTIFY_AUTO_SWITCH_IDLE_SECONDS:
            return False
        return True

    def _record_user_interaction(self) -> None:
        with self._lock:
            self._last_interaction_time = time.time()
            self._spotify_app_auto_opened = False
            self._spotify_accumulated_play_time = 0.0
            self._spotify_pause_start_time = 0.0

    def next_widget(self) -> None:
        if self.active_app is not None:
            self.motion_manager.report_user_activity()
            return
        with self._lock:
            self.current_widget_index = (self.current_widget_index + 1) % len(self.widgets)
            current = self.widgets[self.current_widget_index]
            print(f"Switched to widget: {current.name}")
            self.mark_state_dirty()
        self.motion_manager.report_user_activity()

    def previous_widget(self) -> None:
        if self.active_app is not None:
            self.motion_manager.report_user_activity()
            return
        with self._lock:
            self.current_widget_index = (self.current_widget_index - 1) % len(self.widgets)
            current = self.widgets[self.current_widget_index]
            print(f"Switched to widget: {current.name}")
            self.mark_state_dirty()
        self.motion_manager.report_user_activity()

    def dial_rotate(self, delta: int) -> None:
        self._record_user_interaction()
        with self._lock:
            if self.active_app is not None:
                self.active_app.on_encoder(delta)
                app_mode = True
            else:
                app_mode = False
        if app_mode:
            self.motion_manager.report_user_activity()
            return
        if delta > 0:
            self.next_widget()
        else:
            self.previous_widget()

    def dial_rotate_clockwise(self) -> None:
        self.dial_rotate(1)

    def dial_rotate_counterclockwise(self) -> None:
        self.dial_rotate(-1)

    def dial_press_short(self) -> None:
        self._record_user_interaction()
        with self._lock:
            if self.active_app is not None:
                self.active_app.on_dial_press()
                self.motion_manager.report_user_activity()
                return
            self._handle_short_press_locked()
        self.motion_manager.report_user_activity()

    def dial_press_start(self) -> None:
        self._record_user_interaction()
        with self._lock:
            self._dial_pressed_at = time.time()
            self._dial_ignore_release = False
            if self.active_app is not None:
                self._dial_exit_hold_active = True
        self.motion_manager.report_user_activity()

    def dial_press_end(self) -> None:
        self._record_user_interaction()
        now = time.time()
        with self._lock:
            if self._dial_ignore_release:
                self._dial_ignore_release = False
                self._dial_pressed_at = None
                self._dial_exit_hold_active = False
                return
            start = self._dial_pressed_at
            if start is None:
                return
            self._dial_pressed_at = None
            duration = now - start if start is not None else 0.0
            if self.active_app is not None:
                self._dial_exit_hold_active = False
                if duration < 0.5:
                    self.active_app.on_dial_press()
                return
            if duration >= DIAL_HOLD_WIDGET_SECONDS:
                current = self.widgets[self.current_widget_index]
                current.on_button_hold_start()
            else:
                self._handle_short_press_locked()
        self.motion_manager.report_user_activity()

    def main_button_press(self) -> None:
        self.dial_press_short()

    def main_button_hold(self) -> None:
        if self.active_app is not None:
            return
        self._execute_dial_hold_locked()

    def _execute_dial_hold_locked(self) -> None:
        current = self.widgets[self.current_widget_index]
        current.on_button_hold_start()
        self.mark_state_dirty()
        self.motion_manager.report_user_activity()

    def launch_app(self, app_id: str) -> None:
        self._record_user_interaction()
        with self._lock:
            self._launch_app_locked(app_id)
        self.motion_manager.report_user_activity()

    def exit_app(self) -> None:
        self._record_user_interaction()
        with self._lock:
            self._exit_app_locked(ignore_release=False)
        self.motion_manager.report_user_activity()

    def _launch_app_locked(self, app_id: str, *, auto_preview: bool = False) -> None:
        app = self._app_by_id.get(app_id)
        if app is None:
            return
        if app_id == "sports" and not auto_preview:
            self._sports_preview_seen.update(game["id"] for game in self.sports.get_payload().get("live_followed_games", []))
        self.active_app = app
        app.reset()
        self._dial_exit_progress = 0.0
        self._dial_exit_hold_active = False
        self._dial_pressed_at = None
        self._dial_ignore_release = False
        print(f"Launched app: {app.name}")

    def _exit_app_locked(self, ignore_release: bool) -> None:
        if self.active_app is None:
            return
        print(f"Exiting app: {self.active_app.name}")
        if isinstance(self.active_app, SportsApp):
            self.active_app.preview = False
        self.active_app = None
        self._dial_exit_progress = 0.0
        self._dial_exit_hold_active = False
        self._dial_pressed_at = None
        if ignore_release:
            self._dial_ignore_release = True
        self.mark_state_dirty()

    def _handle_short_press_locked(self) -> None:
        current = self.widgets[self.current_widget_index]
        if isinstance(current, AppLauncherWidget):
            self._launch_app_locked(current.app_id)
            self.mark_state_dirty()
            return
        if current.should_process_button_press():
            current.on_button_press()
            self.mark_state_dirty()

    def _update_exit_hold_locked(self, now: float, dt: float) -> None:
        if self.active_app is None:
            self._dial_exit_progress = 0.0
            self._dial_exit_hold_active = False
            return
        if self._dial_exit_hold_active and self._dial_pressed_at is not None:
            progress = (now - self._dial_pressed_at) / max(DIAL_HOLD_EXIT_SECONDS, 0.01)
            self._dial_exit_progress = min(1.0, max(0.0, progress))
            if self._dial_exit_progress >= 1.0:
                self._exit_app_locked(ignore_release=True)
            return
        if self._dial_exit_progress > 0.0:
            decay = dt / max(DIAL_EXIT_UNFILL_SECONDS, 0.01)
            self._dial_exit_progress = max(0.0, self._dial_exit_progress - decay)

    def _update_power_off_locked(self, now: float, dt: float) -> None:
        if self._power_off_hold_active and self._power_off_pressed_at is not None:
            progress = (now - self._power_off_pressed_at) / max(5.0, 0.01)
            self._power_off_progress = min(1.0, max(0.0, progress))
            if self._power_off_progress >= 1.0:
                self._execute_power_off_locked()
            return
        
        if self._power_off_progress > 0.0:
            decay = dt / max(0.5, 0.01)
            self._power_off_progress = max(0.0, self._power_off_progress - decay)

    def _execute_power_off_locked(self) -> None:
        self._power_off_hold_active = False
        self.save_widget_state()
        if ALLOW_SYSTEM_POWER_OFF:
            print("Button2 held for power-off. Shutting down system.")
            os.system("sudo shutdown -h now")
        else:
            print("Button2 held, but power-off is disabled (set DASH_ALLOW_POWEROFF=1 to enable).")

    def _update_restart_locked(self, now: float, dt: float) -> None:
        if self._restart_hold_active and self._restart_pressed_at is not None:
            progress = (now - self._restart_pressed_at) / max(5.0, 0.01)
            self._restart_progress = min(1.0, max(0.0, progress))
            if self._restart_progress >= 1.0:
                self._execute_restart_locked()
            return
        
        if self._restart_progress > 0.0:
            decay = dt / max(0.5, 0.01)
            self._restart_progress = max(0.0, self._restart_progress - decay)

    def _execute_restart_locked(self) -> None:
        self._restart_hold_active = False
        self.save_widget_state()
        if ALLOW_SYSTEM_POWER_OFF:
            print("Button1 held for restart. Rebooting system.")
            os.system("sudo reboot")
        else:
            print("Button1 held, but restart is disabled (set DASH_ALLOW_POWEROFF=1 to enable).")

    def _execute_update_software(self, quiet: bool = False) -> None:
        print("Update Software requested. Restarting dash.py to fetch updates...")
        if quiet:
            os.environ["DASH_QUIET_UPDATE"] = "1"
        else:
            os.environ.pop("DASH_QUIET_UPDATE", None)
        dash_script = Path(__file__).resolve().parent / "dash.py"
        os.execv(sys.executable, [sys.executable, str(dash_script)] + sys.argv[1:])

    def button1_press_start(self) -> None:
        with self._lock:
            if self.active_app is None:
                self._restart_pressed_at = time.time()
                self._restart_hold_active = True
        self.button1_press()

    def button1_press_end(self) -> None:
        with self._lock:
            self._restart_hold_active = False
            self._restart_pressed_at = None

    def button1_press(self) -> None:
        self._record_user_interaction()
        if self.active_app is not None:
            self.active_app.on_button1()
            self.motion_manager.report_user_activity()
            return
        now = time.time()
        if now - self.button1_last_press < self.button_cooldown:
            return
        self.button1_last_press = now

        with self._lock:
            current = self.widgets[self.current_widget_index]
            if hasattr(current, "add_minute"):
                current.add_minute()  # type: ignore
                self.mark_state_dirty()
        self.motion_manager.report_user_activity()

    def button2_press_start(self) -> None:
        with self._lock:
            if self.active_app is None:
                self._power_off_pressed_at = time.time()
                self._power_off_hold_active = True
        self.button2_press()

    def button2_press_end(self) -> None:
        with self._lock:
            self._power_off_hold_active = False
            self._power_off_pressed_at = None

    def button2_press(self) -> None:
        self._record_user_interaction()
        if self.active_app is not None:
            self.active_app.on_button2()
            self.motion_manager.report_user_activity()
            return
        now = time.time()
        if now - self.button2_last_press < self.button_cooldown:
            return
        self.button2_last_press = now

        with self._lock:
            current = self.widgets[self.current_widget_index]
            if hasattr(current, "subtract_minute"):
                current.subtract_minute()  # type: ignore
                self.mark_state_dirty()
        self.motion_manager.report_user_activity()

    def simulate_motion(self) -> None:
        self.motion_manager.report_user_activity(motion=True)

    def request_reload_web(self) -> None:
        with self._lock:
            self._reload_web_requested = True

    def register_activity(self) -> None:
        self._record_user_interaction()
        self.motion_manager.report_user_activity()

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            active_widget = self.widgets[self.current_widget_index]
            widget_tabs = [
                {
                    "id": widget.widget_id,
                    "name": widget.name,
                    "active": idx == self.current_widget_index,
                    "kind": "app" if isinstance(widget, AppLauncherWidget) else "widget",
                }
                for idx, widget in enumerate(self.widgets)
            ]
            active_payload = active_widget.to_payload()
            active_app_payload = self.active_app.to_payload() if self.active_app is not None else None
            app_exit = {
                "progress": self._dial_exit_progress,
                "active": self._dial_exit_hold_active,
            }
            power_off = {
                "progress": self._power_off_progress,
                "active": self._power_off_hold_active,
            }
            restart = {
                "progress": self._restart_progress,
                "active": self._restart_hold_active,
            }

        motion = self.motion_manager.get_status()
        display_mode = "on"
        if motion["display_off"]:
            display_mode = "off"
        elif motion["display_dimmed"]:
            display_mode = "dim"

        return {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "display_mode": display_mode,
            "mode": "app" if active_app_payload is not None else "widgets",
            "widgets": widget_tabs,
            "active_widget": active_payload,
            "active_app": active_app_payload,
            "app_exit": app_exit,
            "power_off": power_off,
            "restart": restart,
            "motion": motion,
            "sports": self.sports.get_payload(),
        }


class HardwareControls:
    """Optional hardware bindings (rotary + buttons)."""

    def __init__(self, controller: DashboardController):
        self.controller = controller
        self.encoder_clk: Optional[Any] = None
        self.encoder_dt: Optional[Any] = None
        self.main_button: Optional[Any] = None
        self.button1: Optional[Any] = None
        self.button2: Optional[Any] = None

    def initialize(self) -> None:
        if not GPIOZERO_AVAILABLE:
            print("gpiozero not available; keyboard/web controls only.")
            return

        try:
            if RotaryEncoder is not None:
                self.encoder = RotaryEncoder(CLK_PIN, DT_PIN, max_steps=0)
                
                def _rotated_cw():
                    self.controller.dial_rotate_clockwise()
                    
                def _rotated_ccw():
                    self.controller.dial_rotate_counterclockwise()
                    
                self.encoder.when_rotated_clockwise = _rotated_cw
                self.encoder.when_rotated_counter_clockwise = _rotated_ccw
                print("Rotary encoder initialized using gpiozero.RotaryEncoder.")
            else:
                self.encoder_clk = Button(CLK_PIN, pull_up=True, bounce_time=0.01)
                self.encoder_dt = Button(DT_PIN, pull_up=True, bounce_time=0.01)

                def _enc_cb():
                    if not self.encoder_dt.is_active:
                        self.controller.dial_rotate_clockwise()
                    else:
                        self.controller.dial_rotate_counterclockwise()

                self.encoder_clk.when_pressed = _enc_cb
                print("Rotary encoder initialized (native bounce_time).")
        except Exception as exc:
            print(f"Failed to initialize rotary encoder: {exc}")

        try:
            self.main_button = Button(SW_PIN, hold_time=DIAL_HOLD_EXIT_SECONDS, hold_repeat=False)
            self.main_button.when_pressed = self.controller.dial_press_start
            self.main_button.when_released = self.controller.dial_press_end
            print("Main button initialized.")
        except Exception as exc:
            print(f"Failed to initialize main button: {exc}")

        try:
            self.button1 = Button(BUTTON1_PIN)
            self.button1.when_pressed = self.controller.button1_press_start
            self.button1.when_released = self.controller.button1_press_end
            print("Button1 initialized.")
        except Exception as exc:
            print(f"Failed to initialize button1: {exc}")

        try:
            self.button2 = Button(BUTTON2_PIN)
            self.button2.when_pressed = self.controller.button2_press_start
            self.button2.when_released = self.controller.button2_press_end
            print("Button2 initialized.")
        except Exception as exc:
            print(f"Failed to initialize button2: {exc}")

    def cleanup(self) -> None:
        for device in [self.encoder_clk, self.encoder_dt, self.main_button, self.button1, self.button2]:
            if device is None:
                continue
            try:
                device.close()
            except Exception:
                pass


def _escape_html(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _format_duration_ms(value_ms: Any) -> str:
    try:
        total_seconds = max(0, int((value_ms or 0) // 1000))
    except Exception:
        total_seconds = 0
    minutes, seconds = divmod(total_seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours > 0:
        return f"{hours:d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:d}:{seconds:02d}"


def _render_oled_widget_html(state: Dict[str, Any]) -> str:
    """Server-side render of active widget/app HTML (mirrors oled.html render functions)."""
    mode = (state.get("mode") or "widgets").lower()
    if mode == "app":
        app = state.get("active_app") or {}
        app_type = (app.get("type") or "").lower()
        if app_type == "sports":
            summary = app.get("oled") or _sports_oled_summary(app)
            progress = min(1.0, max(0.0, float((state.get("app_exit") or {}).get("progress") or 0)))
            esc = lambda key: _escape_html(str(summary.get(key) or ""))
            if summary.get("empty"):
                body = f'<div class="sports-oled-empty">{esc("empty")}<small>{esc("empty_detail")}</small></div>'
            else:
                body = (f'<div class="sports-oled-row"><span>{esc("away")}</span><strong>{esc("away_score")}</strong></div>'
                        f'<div class="sports-oled-row"><span>{esc("home")}</span><strong>{esc("home_score")}</strong></div>')
            return (f'<section class="sports-oled"><header>{esc("header")}</header>{body}'
                    f'<footer>{esc("footer")}</footer><div class="pong-exit" style="height:{progress * 100}%"></div></section>')
        if app_type == "pong":
            field = app.get("field") or {}
            width = float(field.get("width") or 128)
            height = float(field.get("height") or 64)
            ball = app.get("ball") or {}
            player = app.get("player") or {}
            cpu = app.get("cpu") or {}
            score = app.get("score") or {}
            exit_state = state.get("app_exit") or {}
            exit_progress = float(exit_state.get("progress") or 0.0)

            def _pct(val: float, total: float) -> str:
                if total <= 0:
                    return "0%"
                return f"{(val / total) * 100:.2f}%"

            ball_x = float(ball.get("x") or 0)
            ball_y = float(ball.get("y") or 0)
            ball_size = float(ball.get("size") or 2)
            player_x = float(player.get("x") or 0)
            player_y = float(player.get("y") or 0)
            player_w = float(player.get("width") or 2)
            player_h = float(player.get("height") or 12)
            cpu_x = float(cpu.get("x") or 0)
            cpu_y = float(cpu.get("y") or 0)
            cpu_w = float(cpu.get("width") or 2)
            cpu_h = float(cpu.get("height") or 12)
            score_player = _escape_html(str(score.get("player") or 0))
            score_cpu = _escape_html(str(score.get("cpu") or 0))
            return (
                '<section class="app-pong">'
                f'<div class="pong-score">{score_player} : {score_cpu}</div>'
                f'<div class="pong-field" style="--exit-progress:{exit_progress:.3f};">'
                '<div class="pong-divider"></div>'
                f'<div class="pong-paddle player" style="left:{_pct(player_x, width)}; top:{_pct(player_y, height)}; width:{_pct(player_w, width)}; height:{_pct(player_h, height)};"></div>'
                f'<div class="pong-paddle cpu" style="left:{_pct(cpu_x, width)}; top:{_pct(cpu_y, height)}; width:{_pct(cpu_w, width)}; height:{_pct(cpu_h, height)};"></div>'
                f'<div class="pong-ball" style="left:{_pct(ball_x, width)}; top:{_pct(ball_y, height)}; width:{_pct(ball_size, width)}; height:{_pct(ball_size, height)};"></div>'
                '<div class="pong-exit"></div>'
                '</div>'
                '</section>'
            )

        if app_type == "spotify":
            track_name = _escape_html(str(app.get("track_name") or "Waiting for track..."))
            artist_name = _escape_html(str(app.get("artist_name") or ""))
            is_playing = "Playing" if app.get("is_playing") else "Paused"
            progress = float(app.get("progress_ms") or 0)
            duration = float(app.get("duration_ms") or 1)
            pct = min(100.0, max(0.0, (progress / duration) * 100))
            progress_text = _escape_html(str(app.get("progress_text") or _format_duration_ms(progress)))
            duration_text = _escape_html(str(app.get("duration_text") or _format_duration_ms(duration)))
            exit_state = state.get("app_exit") or {}
            exit_progress = float(exit_state.get("progress") or 0.0)
            
            time_str = datetime.now().strftime("%I:%M %p").lstrip("0")
            
            return (
                '<section class="app-spotify" style="position:absolute; top:0; left:0; width:100%; height:100%; display:flex; flex-direction:column; align-items:flex-start; justify-content:center; text-align:left; padding-left:4px; box-sizing:border-box;">'
                f'<div style="position:absolute; right:4px; top:4px; text-align:right;">'
                f'<div style="font-size:0.58rem; text-align:right;">{time_str}</div>'
                f'</div>'
                f'<div style="width:calc(100% - 35px); overflow:hidden; text-align:left;">'
                f'<h2 class="{"marquee-container" if len(track_name) > 13 else ""}" style="--marquee-width:calc(100% - 35px); margin:0; font-size:1.0rem; white-space:nowrap; text-align:left;">{track_name}</h2>'
                f'</div>'
                f'<div style="width:100%; overflow:hidden; text-align:left;">'
                f'<p class="{"marquee-container" if len(artist_name) > 22 else ""}" style="--marquee-width:100%; margin:0.2rem 0; font-size:0.75rem; white-space:nowrap; text-align:left;">{artist_name}</p>'
                f'</div>'
                f'<div style="display:flex; justify-content:space-between; align-items:center; width:100%; margin-top:0.2rem;">'
                f'<p style="margin:0; font-size:0.65rem; text-align:left;">{is_playing}</p>'
                f'<div style="font-size:0.5rem; color:#ccc; margin-right:4px;">{progress_text} / {duration_text}</div>'
                f'</div>'
                f'<div style="position:absolute; left:0; bottom:0; width:100%; height:6px; background:rgba(255,255,255,0.2); border-radius:6px 6px 0 0;">'
                f'<div style="width:{pct}%; height:100%; background:#fff; border-radius:6px 6px 0 0;"></div></div>'
                f'<div class="pong-exit" style="height:{exit_progress * 100}%"></div>'
                '</section>'
            )

        if app_type == "settings":
            view = app.get("current_view", "main")
            exit_state = state.get("app_exit") or {}
            exit_progress = float(exit_state.get("progress") or 0.0)
            
            content = ""
            if view == "main":
                idx = app.get("main_menu_idx", 0)
                options = app.get("main_menu_options", [])
                content = '<div style="display:flex; flex-direction:column; width:100%; height:100%; box-sizing:border-box; padding-top:2px;">'
                for i, opt in enumerate(options):
                    active = 'background:#fff;color:#000;' if i == idx else 'color:#fff;'
                    val = '&gt;' if opt.get("is_subpage") else _escape_html(str(opt.get("value", "")))
                    name = _escape_html(opt.get("name", ""))
                    content += (
                        f'<div style="display:flex; justify-content:space-between; align-items:center; padding:1px 4px; font-size:10px; line-height:14px; {active}">'
                        f'<span>{name}</span><span>{val}</span></div>'
                    )
                content += '</div>'
            elif view == "updates":
                focused = app.get("updates_focused", 0)
                arrow_style = 'background:#fff;color:#000;' if focused == 0 else 'color:#fff;'
                btn_style = 'background:#fff;color:#000;' if focused == 1 else 'color:#fff; border:1px solid #fff;'
                status = _escape_html(app.get("update_status", "Checking..."))
                local = _escape_html(app.get("local_version", "?"))
                branch = _escape_html(app.get("branch", "main"))
                checked_at = app.get("checked_at")
                time_str = ""
                if checked_at:
                    try:
                        d = datetime.fromisoformat(checked_at)
                        time_str = f"{d.hour:02d}:{d.minute:02d}"
                    except Exception:
                        pass
                
                content = (
                    '<div style="display:flex; flex-direction:column; width:100%; height:100%; box-sizing:border-box; padding:2px;">'
                    f'<div style="font-size:10px; padding:0 4px; width: fit-content; {arrow_style}">&lt; Back</div>'
                    f'<div style="font-size:9px; margin-top:2px;">Status: {status}</div>'
                )
                if app.get("remote_newer"):
                    remote_ver = _escape_html(app.get("remote_version", "?"))
                    content += (
                        f'<div style="font-size:9px; margin-top:2px;">v{remote_ver} available</div>'
                        f'<div style="font-size:9px; text-align:center; margin-top:4px; padding:1px; {btn_style}">Update Now</div>'
                    )
                else:
                    content += (
                        f'<div style="font-size:9px; margin-top:2px;">Current: v{local}</div>'
                        f'<div style="font-size:9px; margin-top:2px;">Branch: {branch}</div>'
                        f'<div style="font-size:9px; margin-top:2px;">Checked: {time_str}</div>'
                    )
                content += '</div>'
            elif view == "wifi_main":
                idx = app.get("wifi_menu_idx", 0)
                options = app.get("wifi_menu_options", [])
                connected = _escape_html(app.get("wifi_connected_ssid") or "Disconnected")
                content = f'<div style="font-size:9px; padding:1px 4px; color:#aaa;">Wi-Fi: {connected}</div>'
                content += '<div style="display:flex; flex-direction:column; width:100%; box-sizing:border-box;">'
                for i, opt in enumerate(options):
                    active = 'background:#fff;color:#000;' if i == idx else 'color:#fff;'
                    content += f'<div style="padding:1px 4px; font-size:10px; {active}">{_escape_html(opt)}</div>'
                content += '</div>'
            elif view == "wifi_list":
                networks = app.get("wifi_scanned_networks", [])
                idx = app.get("wifi_list_idx", 0)
                items = ["< Back"] + [f"{net.get('ssid','')} ({net.get('signal',0)}%)" for net in networks]
                display_count = min(len(items), 4)
                start_idx = max(0, min(idx - 1, len(items) - display_count))
                end_idx = start_idx + display_count
                content = '<div style="display:flex; flex-direction:column; width:100%; box-sizing:border-box; padding-top:2px;">'
                for i in range(start_idx, end_idx):
                    active = 'background:#fff;color:#000;' if i == idx else 'color:#fff;'
                    content += f'<div style="padding:1px 4px; font-size:9px; {active}">{_escape_html(items[i])}</div>'
                content += '</div>'
            elif view == "wifi_qr":
                b64 = app.get("wifi_qr_b64", "")
                ssid = _escape_html(app.get("wifi_ap_ssid", "Dash-Setup"))
                content = (
                    '<div style="display:flex; align-items:center; justify-content:space-between; width:100%; height:100%; padding:2px; box-sizing:border-box;">'
                    f'<img src="data:image/png;base64,{b64}" style="width:52px; height:52px;" />'
                    f'<div style="font-size:8px; line-height:1.2; text-align:left; max-width:68px;">Connect:<br/><b style="color:#fff;">{ssid}</b><br/>Scan for Portal</div>'
                    '</div>'
                )
            elif view == "wifi_saved":
                saved = app.get("wifi_saved_networks", [])
                idx = app.get("wifi_saved_idx", 0)
                items = ["< Back"] + saved
                content = '<div style="display:flex; flex-direction:column; width:100%; box-sizing:border-box; padding-top:2px;">'
                for i, opt in enumerate(items[:4]):
                    active = 'background:#fff;color:#000;' if i == idx else 'color:#fff;'
                    content += f'<div style="padding:1px 4px; font-size:10px; {active}">{_escape_html(opt)}</div>'
                content += '</div>'
            elif view == "wifi_keyboard":
                ssid = _escape_html(app.get("wifi_selected_ssid") or "Wi-Fi")
                passw = _escape_html(app.get("wifi_password_buffer") or "")
                char = _escape_html(app.get("wifi_keyboard_char", "A"))
                content = (
                    '<div style="display:flex; flex-direction:column; width:100%; height:100%; padding:2px; box-sizing:border-box;">'
                    f'<div style="font-size:8px; color:#aaa;">{ssid} Pass:</div>'
                    f'<div style="font-size:10px; font-weight:bold; border-bottom:1px solid #fff; white-space:nowrap; overflow:hidden;">{passw}_</div>'
                    f'<div style="display:flex; justify-content:center; align-items:center; margin-top:4px;">'
                    f'<div style="font-size:16px; font-weight:bold; background:#fff; color:#000; padding:2px 8px; border-radius:3px;">{char}</div>'
                    f'</div>'
                    '</div>'
                )
            else:
                idx = app.get("sub_menu_idx", 0)
                options = app.get("sub_menu_options", [])
                display_count = min(len(options), 4)
                start_idx = max(0, min(idx - 1, len(options) - display_count))
                end_idx = start_idx + display_count
                
                content = '<div style="display:flex; flex-direction:column; width:100%; height:100%; box-sizing:border-box; padding-top:2px;">'
                for i in range(start_idx, end_idx):
                    active = 'background:#fff;color:#000;' if i == idx else 'color:#fff;'
                    opt_str = _escape_html(str(options[i]))
                    content += f'<div style="text-align:center; padding:2px; font-size:11px; {active}">{opt_str}</div>'
                content += '</div>'

            return (
                '<section class="app-settings" style="position:absolute; top:0; left:0; width:100%; height:100%;">'
                f'{content}'
                f'<div class="pong-exit" style="height:{exit_progress * 100}%"></div>'
                '</section>'
            )

        return '<section class="widget-time"><div class="time-main">APP</div></section>'

    w = state.get("active_widget") or {}
    wtype = (w.get("type") or "").lower()
    if wtype == "time":
        time_main = _escape_html(str(w.get("time_main") or "--:--"))
        seconds = _escape_html(str(w.get("seconds") or "--"))
        day = w.get("day")
        day_str = str(day) if day is not None else "-"
        month = _escape_html(str(w.get("month") or "---"))
        return (
            f'<section class="widget-time"><div class="time-main">'
            f"{time_main}<span class=\"seconds\">:{seconds}</span></div>"
            f'<div class="time-date"><span class="day">{_escape_html(day_str)}</span> <span class="month">{month}</span></div></section>'
        )
    if wtype == "click_counter":
        count = w.get("count", 0)
        return f'<section class="widget-counter"><div class="counter-number">{_escape_html(str(count))}</div></section>'
    if wtype == "timer":
        flash = " flash" if w.get("flash") else ""
        running = "Run" if w.get("running") else "Stop"
        time_text = _escape_html(str(w.get("time_text") or "05:00"))
        return (
            f'<section class="widget-timer{flash}"><div class="timer-badges">{_escape_html(running)}</div>'
            f'<div class="timer-value">{time_text}</div></section>'
        )
    if wtype == "motion_status":
        motion_yes = "Yes" if w.get("motion_detected") else "No"
        display_state = _escape_html(str(w.get("display_state") or "ON"))
        idle = _escape_html(str(w.get("idle") or "00:00"))
        return (
            f'<section class="widget-motion"><div class="status-grid">'
            f'<div class="status-tile"><div class="status-label">Motion</div><div class="status-value">{motion_yes}</div></div>'
            f'<div class="status-tile"><div class="status-label">Display</div><div class="status-value">{display_state}</div></div>'
            f'<div class="status-tile"><div class="status-label">Idle</div><div class="status-value">{idle}</div></div></div></section>'
        )
    if wtype == "weather":
        if w.get("needs_location"):
            return '<section class="widget-weather"><div class="weather-temp">SET LOCATION</div></section>'
        if w.get("error") and not w.get("temperature_f"):
            return '<section class="widget-weather"><div class="weather-temp">WEATHER ERROR</div></section>'
        location = _escape_html(str(w.get("location") or w.get("location_query") or "Weather"))
        temp_val = w.get("temperature_f")
        temp_text = "--°F"
        if isinstance(temp_val, (int, float)):
            temp_text = f"{round(temp_val)}°F"
        condition = _escape_html(str(w.get("condition") or ""))
        return (
            '<section class="widget-weather">'
            f'<div class="weather-location">{location}</div>'
            f'<div class="weather-temp">{temp_text}</div>'
            f'<div class="weather-meta">{condition}</div>'
            '</section>'
        )
    if wtype == "version_status":
        local = _escape_html(str(w.get("local") or "unknown"))
        remote = _escape_html(str(w.get("remote") or "n/a"))
        status = _escape_html(str(w.get("status") or "unknown"))
        branch = _escape_html(str(w.get("branch") or ""))
        return (
            f'<section class="widget-motion"><div class="status-grid">'
            f'<div class="status-tile"><div class="status-label">Local</div><div class="status-value">{local}</div></div>'
            f'<div class="status-tile"><div class="status-label">Remote</div><div class="status-value">{remote}</div></div>'
            f'<div class="status-tile"><div class="status-label">Status</div><div class="status-value">{status}</div></div>'
            f'<div class="status-tile"><div class="status-label">Branch</div><div class="status-value">{branch}</div></div></div></section>'
        )
    if wtype == "photo":
        image_b64 = w.get("image_base64")
        if image_b64:
            return (
                '<section class="widget-photo">'
                f'<img src="data:image/png;base64,{image_b64}" alt="BW Photo" style="max-width:128px;max-height:64px;" />'
                '</section>'
            )
        return '<section class="widget-photo"><div class="photo-placeholder">No photo</div></section>'
    if wtype == "app_launcher":
        app_name = _escape_html(str(w.get("app_name") or w.get("name") or "APP"))
        if str(w.get("preview_type") or "") == "spotify":
            preview = w.get("preview") or {}
            track_name = _escape_html(str(preview.get("track_name") or "Waiting for track..."))
            artist_name = _escape_html(str(preview.get("artist_name") or ""))
            authenticated = bool(preview.get("authenticated"))
            status_text = "Connect in web UI" if not authenticated else "PRESS DIAL TO OPEN"
            
            time_str = datetime.now().strftime("%I:%M %p").lstrip("0")
            
            return (
                '<section class="app-spotify" style="position:absolute; top:0; left:0; width:100%; height:100%; display:flex; flex-direction:column; align-items:flex-start; justify-content:center; text-align:left; padding-left:4px; box-sizing:border-box;">'
                f'<div style="position:absolute; right:4px; top:4px; text-align:right;">'
                f'<div style="font-size:0.58rem; text-align:right;">{time_str}</div>'
                f'</div>'
                f'<div style="width:calc(100% - 35px); overflow:hidden; text-align:left;">'
                f'<h2 class="{"marquee-container" if len(track_name) > 13 else ""}" style="--marquee-width:calc(100% - 35px); margin:0; font-size:1.0rem; white-space:nowrap; text-align:left;">{track_name}</h2>'
                f'</div>'
                f'<div style="width:100%; overflow:hidden; text-align:left;">'
                f'<p class="{"marquee-container" if len(artist_name) > 22 else ""}" style="--marquee-width:100%; margin:0.2rem 0; font-size:0.75rem; white-space:nowrap; text-align:left;">{artist_name}</p>'
                f'</div>'
                f'<p style="margin-top:0.35rem; font-size:0.62rem; text-align:left;">{_escape_html(status_text)}</p>'
                '</section>'
            )
        return (
            '<section class="widget-counter">'
            f'<div style="font-size:9px;text-align:center;line-height:1.2;">{app_name}<br/>PRESS DIAL</div>'
            '</section>'
        )
    return '<section class="widget-time"><div class="time-main">?</div></section>'


from screen_cast import ScreenCast, CastError


class DashRequestHandler(BaseHTTPRequestHandler):
    controller: DashboardController
    static_root: Path
    screen_cast = ScreenCast()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/cast":
            self._send_json(self.screen_cast.status())
            return

        if path in {"/", "/index.html"}:
            self._serve_file("index.html", "text/html; charset=utf-8")
            return
        if path in {"/wide", "/wide.html", "/touch"}:
            self._serve_file("wide.html", "text/html; charset=utf-8")
            return
        if path == "/frame-setup":
            self._serve_file("frame-setup.html", "text/html; charset=utf-8")
            return
        if path == "/api/frame/photos":
            self._send_json(self.controller.photo_frame.get_manifest())
            return
        if path == "/api/frame/config":
            self._send_json(self.controller.photo_frame.get_config())
            return
        if path.startswith(("/api/frame/photos/", "/api/frame/foregrounds/")):
            foreground = path.startswith("/api/frame/foregrounds/")
            photo_id = path[len("/api/frame/foregrounds/" if foreground else "/api/frame/photos/"):]
            if foreground:
                photo_path = self.controller.photo_frame.get_foreground(photo_id)
            else:
                photo_path = self.controller.photo_frame.get_photo(photo_id)
            if photo_path is None:
                self._send_json({"error": "Photo not found"}, status=HTTPStatus.NOT_FOUND)
                return
            try:
                payload = photo_path.read_bytes()
            except OSError:
                self._send_json({"error": "Photo not found"}, status=HTTPStatus.NOT_FOUND)
                return
            etag = '"' + photo_id + '"'
            if self.headers.get("If-None-Match") == etag:
                self.send_response(HTTPStatus.NOT_MODIFIED)
                self.send_header("ETag", etag)
                self.end_headers()
                return
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "image/png" if foreground else "image/jpeg")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "private, max-age=86400, immutable")
            self.send_header("ETag", etag)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(payload)
            return
        if path == "/wide.css":
            self._serve_file("wide.css", "text/css; charset=utf-8")
            return
        if path == "/wide.js":
            self._serve_file("wide.js", "application/javascript; charset=utf-8")
            return
        if path == "/api/phone/state":
            self._send_json({
                "state": self.controller.phone_state.get_state(),
                "convex": self.controller.convex_syncer.get_status()
            })
            return
        if path == "/api/wide/state":
            self._send_json(self.controller.get_wide_snapshot())
            return
        if path == "/api/sports":
            self._send_json(self.controller.sports.get_payload())
            return
        if path == "/api/sports/config":
            self._send_json({**self.controller.sports.get_config(),
                             "teams": self.controller.sports.get_payload().get("teams", []),
                             "available_teams": self.controller.sports.get_payload().get("available_teams", {})})
            return
        if path == "/api/wide/config":
            self._send_json({"slots": self.controller.get_wide_slots()})
            return
        if path == "/api/state":
            self._send_json(self.controller.snapshot())
            return
        if path == "/oled":
            self._serve_oled_page()
            return
        if path == "/oled.css":
            self._serve_file("oled.css", "text/css; charset=utf-8")
            return
        if path == "/styles.css":
            self._serve_file("styles.css", "text/css; charset=utf-8")
            return
        if path == "/app.js":
            self._serve_file("app.js", "application/javascript; charset=utf-8")
            return

        if path == "/api/spotify/status":
            self._send_json(self.controller.spotify_client.status())
            return

        if path == "/api/spotify/callback":
            from urllib.parse import parse_qs
            query = parse_qs(parsed.query)
            home, result = self.controller.spotify_client.exchange_code(
                query.get("state", [""])[0], query.get("code", [""])[0],
                query.get("error") == ["access_denied"])
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", home + "?spotify=" + result)
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return

        if path in {"/wifi", "/wifi.html"}:
            self._serve_file("wifi.html", "text/html; charset=utf-8")
            return
        if path == "/api/wifi/scan":
            networks = self.controller.wifi_manager.scan_networks()
            status = {
                "connected": bool(self.controller.wifi_manager.connected_ssid),
                "ssid": self.controller.wifi_manager.connected_ssid,
                "ap_active": self.controller.wifi_manager.ap_mode_active,
                "status_message": self.controller.wifi_manager.last_status_message,
            }
            self._send_json({"networks": networks, "status": status})
            return
        if path == "/api/wifi/status":
            self._send_json({
                "connected": bool(self.controller.wifi_manager.connected_ssid),
                "ssid": self.controller.wifi_manager.connected_ssid,
                "ap_active": self.controller.wifi_manager.ap_mode_active,
                "status_message": self.controller.wifi_manager.last_status_message,
                "connecting": self.controller.wifi_manager.connecting,
            })
            return

        if self.controller.wifi_manager.ap_mode_active and path in {"/generate_204", "/hotspot-detect.html", "/ncsi.txt", "/canonical.html"}:
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", "/wifi")
            self.end_headers()
            return

        if path == "/favicon.ico":
            # Avoid noisy 404s in browsers; fall back to the logo if present.
            if self._try_serve_static("favicon.ico"):
                return
            if self._try_serve_static("logo.png"):
                return
            self.send_response(HTTPStatus.NO_CONTENT)
            self.end_headers()
            return

        static_rel = path.lstrip("/")
        if static_rel and self._try_serve_static(static_rel):
            return

        self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)

        if parsed.path == "/api/cast":
            origin = self.headers.get("Origin")
            if origin and urlparse(origin).netloc != self.headers.get("Host"):
                self._send_json({"error": "Origin not allowed"}, status=HTTPStatus.FORBIDDEN)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 131072:
                    raise CastError("Invalid screen-sharing request size.")
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(body, dict):
                    raise CastError("Expected a JSON object.")
                self._send_json(self.screen_cast.action(body))
            except CastError as exc:
                self._send_json({"error": str(exc)}, status=exc.status)
            except (ValueError, UnicodeError):
                self._send_json({"error": "Invalid JSON request."}, status=HTTPStatus.BAD_REQUEST)
            return

        if parsed.path == "/api/sports/config":
            origin = self.headers.get("Origin")
            if origin and urlparse(origin).netloc != self.headers.get("Host"):
                self._send_json({"error": "Origin not allowed"}, status=HTTPStatus.FORBIDDEN)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 16384:
                    raise ValueError("Sports configuration must be between 1 byte and 16 KiB")
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(body, dict):
                    raise ValueError("Sports configuration must be a JSON object")
                config = self.controller.sports.update_config(body)
            except (ValueError, UnicodeError) as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
                return
            except OSError:
                self._send_json({"error": "Could not save sports settings. Please try again."}, status=HTTPStatus.INTERNAL_SERVER_ERROR)
                return
            self._send_json({**config, "teams": self.controller.sports.get_payload().get("teams", []),
                             "available_teams": self.controller.sports.get_payload().get("available_teams", {})})
            return

        if parsed.path == "/api/frame/config":
            # Only the local dashboard configures its private cloud credential.
            origin = self.headers.get("Origin")
            if origin and urlparse(origin).netloc != self.headers.get("Host"):
                self._send_json({"error": "Origin not allowed"}, status=HTTPStatus.FORBIDDEN)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 262144:
                    raise ValueError("Configuration body must be between 1 byte and 256 KiB")
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(body, dict):
                    raise ValueError("Configuration must be a JSON object")
                result = self.controller.photo_frame.update_config(body)
            except (ValueError, UnicodeError) as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
                return
            except OSError:
                self._send_json({"error": "Could not save photo configuration"}, status=HTTPStatus.INTERNAL_SERVER_ERROR)
                return
            self._send_json(result)
            return

        if parsed.path == "/api/phone/state":
            body = self._read_json_body() or {}
            if not body and parsed.query:
                from urllib.parse import parse_qs
                qs = parse_qs(parsed.query)
                if "sleep_focus" in qs:
                    body["sleep_focus"] = qs["sleep_focus"][0].lower() in ("true", "1", "yes", "on")
                if "is_home" in qs:
                    body["is_home"] = qs["is_home"][0].lower() in ("true", "1", "yes", "on", "home")
                if "focus_mode" in qs:
                    body["focus_mode"] = qs["focus_mode"][0]
                if "battery_level" in qs:
                    body["battery_level"] = qs["battery_level"][0]

            sleep_focus = body.get("sleep_focus")
            if sleep_focus is not None and not isinstance(sleep_focus, bool):
                sleep_focus = str(sleep_focus).lower() in ("true", "1", "yes", "on")

            is_home = body.get("is_home")
            if is_home is not None and not isinstance(is_home, bool):
                is_home = str(is_home).lower() in ("true", "1", "yes", "on", "home")

            focus_mode = body.get("focus_mode")
            battery_level = body.get("battery_level")

            updated = self.controller.phone_state.update_state(
                sleep_focus=sleep_focus,
                is_home=is_home,
                focus_mode=focus_mode,
                battery_level=battery_level,
                source="api",
            )
            self.controller.motion_manager.sync_power_state()
            self.controller.mark_state_dirty()
            self._send_json({"success": True, "state": updated})
            return

        if parsed.path == "/api/phone/sleep":
            body = self._read_json_body() or {}
            enabled = body.get("enabled", body.get("sleep_focus"))
            if enabled is None and parsed.query:
                from urllib.parse import parse_qs
                qs = parse_qs(parsed.query)
                if "enabled" in qs:
                    enabled = qs["enabled"][0]
                elif "sleep_focus" in qs:
                    enabled = qs["sleep_focus"][0]
            if enabled is None:
                enabled = True
            elif not isinstance(enabled, bool):
                enabled = str(enabled).lower() in ("true", "1", "yes", "on")

            updated = self.controller.phone_state.update_state(sleep_focus=enabled, source="api")
            self.controller.motion_manager.sync_power_state()
            self.controller.mark_state_dirty()
            self._send_json({"success": True, "state": updated})
            return

        if parsed.path == "/api/phone/presence":
            body = self._read_json_body() or {}
            status = body.get("status", body.get("presence", body.get("is_home")))
            if status is None and parsed.query:
                from urllib.parse import parse_qs
                qs = parse_qs(parsed.query)
                if "status" in qs:
                    status = qs["status"][0]
                elif "is_home" in qs:
                    status = qs["is_home"][0]
            if status is None:
                is_home = True
            elif isinstance(status, bool):
                is_home = status
            else:
                is_home = str(status).lower() in ("home", "true", "1", "yes", "in")

            updated = self.controller.phone_state.update_state(is_home=is_home, source="api")
            self.controller.motion_manager.sync_power_state()
            self.controller.mark_state_dirty()
            self._send_json({"success": True, "state": updated})
            return

        if parsed.path == "/api/phone/convex-config":
            body = self._read_json_body() or {}
            if "convex_url" in body:
                self.controller.settings.convex_url = str(body["convex_url"]).strip()
            if "convex_query_path" in body:
                self.controller.settings.convex_query_path = str(body["convex_query_path"]).strip()
            if "convex_mutation_path" in body:
                self.controller.settings.convex_mutation_path = str(body["convex_mutation_path"]).strip()
            if "convex_auth_token" in body:
                self.controller.settings.convex_auth_token = str(body["convex_auth_token"]).strip()
            if "cloud_sync_enabled" in body:
                self.controller.settings.cloud_sync_enabled = bool(body["cloud_sync_enabled"])
            if "cloud_poll_interval" in body:
                try:
                    self.controller.settings.cloud_poll_interval = max(2, min(120, int(body["cloud_poll_interval"])))
                except (ValueError, TypeError):
                    pass
            self.controller.settings.save()
            success, data, err = self.controller.convex_syncer.fetch_convex_state()
            self._send_json({
                "success": success,
                "data": data,
                "error": err,
                "settings": {
                    "convex_url": self.controller.settings.convex_url,
                    "convex_query_path": self.controller.settings.convex_query_path,
                    "convex_mutation_path": self.controller.settings.convex_mutation_path,
                    "cloud_sync_enabled": self.controller.settings.cloud_sync_enabled,
                    "cloud_poll_interval": self.controller.settings.cloud_poll_interval,
                }
            })
            return

        if parsed.path == "/api/wifi/connect":
            body = self._read_json_body() or {}
            ssid = body.get("ssid")
            password = body.get("password", "")
            if not ssid:
                self._send_json({"success": False, "message": "Missing SSID"}, status=HTTPStatus.BAD_REQUEST)
                return
            success, msg = self.controller.wifi_manager.connect_network(ssid, password)
            self.controller.mark_state_dirty()
            self._send_json({"success": success, "message": msg})
            return

        if parsed.path == "/api/photo/upload":
            self._handle_photo_upload()
            self.controller.mark_state_dirty()
            return

        if parsed.path == "/api/weather/location":
            self._handle_weather_location()
            self.controller.mark_state_dirty()
            return

        if parsed.path == "/api/spotify/config":
            origin = self.headers.get("Origin")
            if origin and urlparse(origin).netloc != self.headers.get("X-Forwarded-Host", self.headers.get("Host")):
                self._send_json({"error": "Invalid origin"}, status=HTTPStatus.FORBIDDEN)
                return
            body = self._read_json_body()
            if body is None:
                self._send_json({"error": "Invalid JSON body"}, status=HTTPStatus.BAD_REQUEST)
                return
            client = self.controller.spotify_client
            host = self.headers.get("Host", "localhost:8080")
            scheme = self.headers.get("X-Forwarded-Proto", "http")
            uri = body.get("redirect_uri") or client.redirect_uri or f"{scheme}://{host}/api/spotify/callback"
            try:
                url = client.begin_auth(body.get("client_id"), body.get("client_secret"),
                                        uri, body.get("wide") is True)
            except ValueError as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
                return
            self._send_json({"auth_url": url})
            return

        if parsed.path == "/api/wide/config":
            body = self._read_json_body() or {}
            slots = body.get("slots", [])
            if not isinstance(slots, list):
                self._send_json({"error": "slots must be a list"}, status=HTTPStatus.BAD_REQUEST)
                return
            saved_slots = self.controller.save_wide_slots(slots)
            self._send_json({"status": "ok", "slots": saved_slots})
            return

        if parsed.path == "/api/wide/action":
            body = self._read_json_body() or {}
            action = str(body.get("action", "")).strip().lower()
            if not self.controller.dispatch_wide_action(action, body):
                self._send_json({"error": f"Unsupported action: {action}"}, status=HTTPStatus.BAD_REQUEST)
                return
            self._send_json(self.controller.get_wide_snapshot())
            return

        if parsed.path != "/api/action":
            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
            return

        body = self._read_json_body()
        if body is None:
            self._send_json({"error": "Invalid JSON body"}, status=HTTPStatus.BAD_REQUEST)
            return

        action = str(body.get("action", "")).strip().lower()
        if not self._dispatch_action(action):
            self._send_json({"error": f"Unsupported action: {action}"}, status=HTTPStatus.BAD_REQUEST)
            return

        self._send_json(self.controller.snapshot())

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def log_message(self, format_string: str, *args: Any) -> None:
        if "/api/spotify/" in getattr(self, "path", ""):
            return
        print(f"[HTTP] {self.address_string()} - {format_string % args}")

    def _dispatch_action(self, action: str) -> bool:
        actions = {
            "next": self.controller.next_widget,
            "previous": self.controller.previous_widget,
            "prev": self.controller.previous_widget,
            "press": self.controller.dial_press_short,
            "hold": self.controller.main_button_hold,
            "dial_hold_start": self.controller.dial_press_start,
            "dial_hold_end": self.controller.dial_press_end,
            "add_minute": self.controller.button1_press,
            "subtract_minute": self.controller.button2_press,
            "activity": self.controller.register_activity,
            "simulate_motion": self.controller.simulate_motion,
            "shutdown": self.controller._execute_power_off_locked,
            "restart": self.controller._execute_restart_locked,
            "update_software": self.controller._execute_update_software,
            "reload_web_interface": self.controller.request_reload_web,
        }

        handler = actions.get(action)
        if handler is None:
            return False

        handler()
        return True

    def _handle_photo_upload(self) -> None:
        """Accept a base64-encoded image, convert to BW via the PhotoWidget, return status."""
        body = self._read_json_body()
        if body is None:
            self._send_json({"error": "Invalid JSON body"}, status=HTTPStatus.BAD_REQUEST)
            return

        image_b64 = body.get("image")
        if not image_b64 or not isinstance(image_b64, str):
            self._send_json({"error": "Missing 'image' field (base64)"}, status=HTTPStatus.BAD_REQUEST)
            return

        # Strip optional data-URI prefix (e.g. "data:image/png;base64,...")
        if "," in image_b64:
            image_b64 = image_b64.split(",", 1)[1]

        try:
            raw_bytes = base64.b64decode(image_b64)
        except Exception:
            self._send_json({"error": "Invalid base64 data"}, status=HTTPStatus.BAD_REQUEST)
            return

        photo_widget: Optional[PhotoWidget] = None
        with self.controller._lock:
            for w in self.controller.widgets:
                if isinstance(w, PhotoWidget):
                    photo_widget = w
                    break

        if photo_widget is None:
            self._send_json({"error": "Photo widget not found"}, status=HTTPStatus.INTERNAL_SERVER_ERROR)
            return

        err = photo_widget.set_image(raw_bytes)
        if err:
            self._send_json({"error": err}, status=HTTPStatus.BAD_REQUEST)
            return

        self._send_json({"ok": True})

    def _handle_weather_location(self) -> None:
        """Accept a user-entered location string and update the WeatherWidget."""
        body = self._read_json_body()
        if body is None:
            self._send_json({"error": "Invalid JSON body"}, status=HTTPStatus.BAD_REQUEST)
            return

        location = body.get("location")
        if location is None:
            location = body.get("query")
        if not isinstance(location, str):
            self._send_json({"error": "Missing 'location' field"}, status=HTTPStatus.BAD_REQUEST)
            return

        weather_widget: Optional[WeatherWidget] = None
        with self.controller._lock:
            for w in self.controller.widgets:
                if isinstance(w, WeatherWidget):
                    weather_widget = w
                    break

            if weather_widget is None:
                self._send_json(
                    {"error": "Weather widget not found"},
                    status=HTTPStatus.INTERNAL_SERVER_ERROR,
                )
                return

            err = weather_widget.set_location(location)

        if err:
            self._send_json({"error": err}, status=HTTPStatus.BAD_REQUEST)
            return

        self._send_json(self.controller.snapshot())

    def _serve_oled_page(self) -> None:
        """Serve oled.html with widget HTML pre-rendered so wkhtmltoimage gets correct content without waiting for JS."""
        path = self.static_root / "oled.html"
        if not path.exists():
            self._send_json(
                {"error": "Missing oled.html"},
                status=HTTPStatus.INTERNAL_SERVER_ERROR,
            )
            return
        try:
            body = path.read_text(encoding="utf-8")
        except Exception:
            self._send_json(
                {"error": "Could not read oled.html"},
                status=HTTPStatus.INTERNAL_SERVER_ERROR,
            )
            return
        state = self.controller.snapshot()
        widget_html = _render_oled_widget_html(state)
        power_off_raw = float((state.get("power_off") or {}).get("progress") or 0.0)
        if power_off_raw > 0:
            widget_html += f'<div class="power-off-exit" style="--power-off-progress:{max(0.0, min(1.0, power_off_raw)):.3f};"></div>'
        state_json = json.dumps(state).replace("</script>", "<\\/script>")
        body = body.replace("{{WIDGET_HTML}}", widget_html)
        body = body.replace("{{INITIAL_STATE}}", state_json)
        payload = body.encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _inject_version_if_html(self, payload: bytes, filename: str) -> bytes:
        if filename.lower().endswith(".html"):
            try:
                version_file = BASE_DIR / "VERSION"
                if version_file.exists():
                    v_str = version_file.read_text(encoding="utf-8").strip()
                    html_str = payload.decode("utf-8", errors="replace")
                    import re
                    html_str = re.sub(r'(\.css|\.js)\?v=[^"\'\s>]+', r'\1?v=' + v_str, html_str)
                    html_str = html_str.replace("__VERSION__", v_str)
                    payload = html_str.encode("utf-8")
            except Exception:
                pass
        return payload

    def _serve_file(self, filename: str, content_type: str) -> None:
        path = self.static_root / filename
        if not path.exists():
            self._send_json(
                {"error": f"Missing frontend file: {filename}"},
                status=HTTPStatus.INTERNAL_SERVER_ERROR,
            )
            return

        payload = path.read_bytes()
        payload = self._inject_version_if_html(payload, filename)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _try_serve_static(self, rel_path: str) -> bool:
        """
        Serve any file that exists in WEB_DIR, with basic extension-based content types.
        Prevents directory traversal and avoids hardcoding every new asset route.
        """
        try:
            rel = Path(rel_path)
        except Exception:
            return False
        if rel.is_absolute() or ".." in rel.parts:
            return False

        file_path = (self.static_root / rel).resolve()
        try:
            static_root = self.static_root.resolve()
        except Exception:
            static_root = self.static_root
        if static_root not in file_path.parents and file_path != static_root:
            return False
        if not file_path.exists() or not file_path.is_file():
            return False

        suffix = file_path.suffix.lower()
        content_type = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".svg": "image/svg+xml",
            ".ico": "image/x-icon",
            ".ttf": "font/ttf",
            ".otf": "font/otf",
            ".woff": "font/woff",
            ".woff2": "font/woff2",
            ".json": "application/json; charset=utf-8",
            ".txt": "text/plain; charset=utf-8",
        }.get(suffix, "application/octet-stream")

        payload = file_path.read_bytes()
        payload = self._inject_version_if_html(payload, file_path.name)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)
        return True

    def _read_json_body(self) -> Optional[Dict[str, Any]]:
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None

        raw = self.rfile.read(content_length)
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except Exception:
            return None

        if isinstance(parsed, dict):
            return parsed
        return None

    def _send_json(self, data: Dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        payload = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(payload)


def widget_update_loop(controller: DashboardController, stop_event: threading.Event) -> None:
    while not stop_event.is_set():
        controller.update_widgets()
        time.sleep(0.1)


def _oled_render_image_from_state(state: Dict[str, Any]) -> Optional["Image.Image"]:
    """Render the current widget state into a 128x64 monochrome image (Pillow), styled like nanobackup.py widgets."""
    if not PIL_AVAILABLE or Image is None or ImageDraw is None or ImageFont is None:
        return None

    img = Image.new("1", (128, 64), 0)  # black background
    draw = ImageDraw.Draw(img)

    widget = state.get("active_widget") or {}
    wtype = str(widget.get("type") or "").lower()

    def _font(size: int) -> Any:
        from pathlib import Path
        custom_font_base = str(Path(__file__).parent / "leggie")
        
        # Pick closest leggie size (bitmap font only supports these)
        if size <= 12:
            leggie_size = 12
        elif size <= 18:
            leggie_size = 18
        else:
            leggie_size = 24
            
        leggie_path = f"{custom_font_base}-{leggie_size}.bdf"
        
        try:
            return ImageFont.truetype(leggie_path, leggie_size)
        except Exception:
            pass

        # Try DejaVuSans on Linux, then Arial on macOS, then default
        for path in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/System/Library/Fonts/Arial.ttf",
        ):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
        return ImageFont.load_default()

    def _text_size(text: str, font: Any) -> tuple[int, int]:
        # Pillow compat across versions (textsize deprecated in newer releases)
        try:
            left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
            return right - left, bottom - top
        except Exception:
            try:
                return draw.textsize(text, font=font)  # type: ignore[attr-defined]
            except Exception:
                return (len(text) * 6, 10)

    def _scaled_text_size(text: str, font: Any, scale: float) -> tuple[int, int]:
        w, h = _text_size(text, font)
        return int(w * scale), int(h * scale)

    def _draw_scaled_text(draw_obj: Any, img_obj: Any, x: int, y: int, text: str, font: Any, scale: float) -> None:
        if scale <= 1.0:
            draw_obj.text((x, y), text, fill=1, font=font)
            return
        
        tw, th = _text_size(text, font)
        if tw <= 0 or th <= 0:
            return
            
        temp_img = Image.new("1", (tw + 4, th + 4), 0)
        temp_draw = ImageDraw.Draw(temp_img)
        try:
            left, top, _, _ = temp_draw.textbbox((0, 0), text, font=font)
        except Exception:
            left, top = 0, 0
            
        temp_draw.text((2 - left, 2 - top), text, fill=1, font=font)
        
        new_w, new_h = int((tw + 4) * scale), int((th + 4) * scale)
        scaled_img = temp_img.resize((new_w, new_h), resample=Image.NEAREST)
        
        paste_x = int(x - 2 * scale)
        paste_y = int(y - 2 * scale)
        img_obj.paste(scaled_img, (paste_x, paste_y), scaled_img)

    def _draw_hourglass(x: int, y: int) -> None:
        # Copied from nanobackup.py's TimerWidget styling
        draw.line((x + 2, y, x + 8, y), fill=1)
        draw.line((x + 3, y + 1, x + 7, y + 1), fill=1)
        draw.line((x + 4, y + 2, x + 6, y + 2), fill=1)
        draw.line((x + 5, y + 3, x + 5, y + 3), fill=1)
        draw.line((x + 5, y + 4, x + 5, y + 6), fill=1)
        draw.line((x + 5, y + 7, x + 5, y + 7), fill=1)
        draw.line((x + 4, y + 8, x + 6, y + 8), fill=1)
        draw.line((x + 3, y + 9, x + 7, y + 9), fill=1)
        draw.line((x + 2, y + 10, x + 8, y + 10), fill=1)

    def _draw_pause_icon(x: int, y: int) -> None:
        # Copied from nanobackup.py's TimerWidget styling
        draw.line((x, y, x, y + 8), fill=1)
        draw.line((x + 1, y, x + 1, y + 8), fill=1)
        draw.line((x + 4, y, x + 4, y + 8), fill=1)
        draw.line((x + 5, y, x + 5, y + 8), fill=1)

    mode = (state.get("mode") or "widgets").lower()
    if mode == "app":
        app = state.get("active_app") or {}
        app_type = str(app.get("type") or "").lower()
        if app_type == "sports":
            summary = app.get("oled") or _sports_oled_summary(app)
            small_font, score_font = _font(10), _font(18)

            def sports_text(x, y, value, font, max_width=124):
                text = str(value)
                while text and _text_size(text, font)[0] > max_width:
                    text = text[:-1]
                # Render visible glyph tops at the requested pixel, independent of font metrics.
                bbox = draw.textbbox((0, 0), text, font=font)
                draw.text((x - bbox[0], y - bbox[1]), text, fill=1, font=font)

            sports_text(2, 1, summary["header"], small_font)
            draw.line((2, 11, 125, 11), fill=1)
            if summary.get("empty"):
                sports_text(2, 22, summary["empty"], small_font)
                sports_text(2, 36, summary["empty_detail"], small_font)
            else:
                for side, y in (("away", 15), ("home", 34)):
                    sports_text(4, y, summary[side], score_font, 70)
                    score = summary[side + "_score"]
                    width, _height = _text_size(score, score_font)
                    sports_text(max(76, 123 - width), y, score, score_font, 47)
            sports_text(2, 52, summary["footer"], small_font)
            progress = float((state.get("app_exit") or {}).get("progress") or 0)
            height = int(64 * min(1.0, max(0.0, progress)))
            if height:
                draw.rectangle((0, 64 - height, 127, 63), fill=1)
            return img

        if app_type == "pong":
            field = app.get("field") or {}
            width = int(field.get("width") or 128)
            height = int(field.get("height") or 64)
            ball = app.get("ball") or {}
            player = app.get("player") or {}
            cpu = app.get("cpu") or {}
            score = app.get("score") or {}
            exit_state = state.get("app_exit") or {}

            score_text = f"{score.get('player', 0)}:{score.get('cpu', 0)}"
            score_font = _font(10)
            score_w, _ = _text_size(score_text, score_font)
            draw.text((max((128 - score_w) // 2, 0), 0), score_text, fill=1, font=score_font)

            for y in range(0, 64, 4):
                draw.line((64, y, 64, min(y + 1, 63)), fill=1)

            px = int(player.get("x") or 0)
            py = int(player.get("y") or 0)
            pw = int(player.get("width") or 2)
            ph = int(player.get("height") or 12)
            cx = int(cpu.get("x") or (width - 4))
            cy = int(cpu.get("y") or 0)
            cw = int(cpu.get("width") or 2)
            ch = int(cpu.get("height") or 12)
            bx = int(ball.get("x") or 0)
            by = int(ball.get("y") or 0)
            bs = int(ball.get("size") or 2)

            draw.rectangle((px, py, px + pw - 1, py + ph - 1), fill=1)
            draw.rectangle((cx, cy, cx + cw - 1, cy + ch - 1), fill=1)
            draw.rectangle((bx, by, bx + bs - 1, by + bs - 1), fill=1)

            progress = float(exit_state.get("progress") or 0.0)
            if progress > 0.0:
                fill_height = int(64 * min(max(progress, 0.0), 1.0))
                if fill_height > 0:
                    draw.rectangle((0, 64 - fill_height, 127, 63), fill=1)

            return img

        if app_type == "settings":
            view = str(app.get("current_view") or "main")
            exit_state = state.get("app_exit") or {}
            exit_progress = float(exit_state.get("progress") or 0.0)
            font = _font(10)
            small_font = _font(9)

            if view == "main":
                idx = int(app.get("main_menu_idx", 0))
                options = app.get("main_menu_options", [])
                
                display_count = min(len(options), 4)
                start_idx = max(0, min(idx - 1, len(options) - display_count))
                end_idx = start_idx + display_count
                
                y = 2
                for i in range(start_idx, end_idx):
                    opt = options[i]
                    name = str(opt.get("name", ""))
                    val = ">" if opt.get("is_subpage") else str(opt.get("value", ""))
                    
                    if i == idx:
                        draw.rectangle((0, y, 127, y + 14), fill=1)
                        text_fill = 0
                    else:
                        text_fill = 1
                        
                    draw.text((4, y + 2), name, fill=text_fill, font=font)
                    vw, _ = _text_size(val, font)
                    draw.text((128 - 4 - vw, y + 2), val, fill=text_fill, font=font)
                    y += 15
                    
            elif view == "ip_address":
                ip = str(app.get("ip_address") or "Unknown")
                vw, vh = _text_size("< Back", font)
                draw.rectangle((2, 1, 6 + vw, 3 + vh), fill=1)
                draw.text((4, 2), "< Back", fill=0, font=font)
                
                draw.text((4, 18), "IP Address:", fill=1, font=small_font)
                draw.text((4, 32), ip, fill=1, font=font)
                draw.text((4, 48), f"Port: {HTTP_PORT}", fill=1, font=small_font)

            elif view == "updates":
                focused = int(app.get("updates_focused", 0))
                status = str(app.get("update_status") or "Checking...")
                
                draw.text((4, 2), "< Back", fill=0 if focused == 0 else 1, font=font)
                if focused == 0:
                    vw, vh = _text_size("< Back", font)
                    draw.rectangle((2, 1, 6 + vw, 3 + vh), fill=1)
                    draw.text((4, 2), "< Back", fill=0, font=font)
                
                draw.text((4, 16), f"Status: {status}", fill=1, font=small_font)
                
                if app.get("remote_newer"):
                    ver = str(app.get("remote_version") or "?")
                    draw.text((4, 28), f"v{ver} available", fill=1, font=small_font)
                    
                    bx, by = 30, 44
                    bw, bh = 68, 14
                    if focused == 1:
                        draw.rectangle((bx, by, bx + bw, by + bh), fill=1)
                        text_fill = 0
                    else:
                        draw.rectangle((bx, by, bx + bw, by + bh), outline=1, fill=0)
                        text_fill = 1
                    
                    tw, _ = _text_size("Update Now", small_font)
                    draw.text((bx + (bw - tw) // 2, by + 2), "Update Now", fill=text_fill, font=small_font)
                else:
                    local = str(app.get("local_version") or "?")
                    branch = str(app.get("branch") or "main")
                    checked = str(app.get("checked_at") or "")
                    if checked:
                        try:
                            d = datetime.fromisoformat(checked)
                            time_str = d.strftime("%I:%M").lstrip("0")
                        except Exception:
                            time_str = ""
                    else:
                        time_str = ""
                    
                    draw.text((4, 28), f"Current: v{local}", fill=1, font=small_font)
                    draw.text((4, 38), f"Branch: {branch}", fill=1, font=small_font)
                    draw.text((4, 48), f"Checked: {time_str}", fill=1, font=small_font)
            else:
                idx = int(app.get("sub_menu_idx", 0))
                options = app.get("sub_menu_options", [])
                
                display_count = min(len(options), 4)
                start_idx = max(0, min(idx - 1, len(options) - display_count))
                end_idx = start_idx + display_count
                
                y = 2
                for i in range(start_idx, end_idx):
                    opt_str = str(options[i])
                    tw, _ = _text_size(opt_str, font)
                    tx = max((128 - tw) // 2, 0)
                    
                    if i == idx:
                        draw.rectangle((0, y, 127, y + 14), fill=1)
                        text_fill = 0
                    else:
                        text_fill = 1
                        
                    draw.text((tx, y + 2), opt_str, fill=text_fill, font=font)
                    y += 15

            if exit_progress > 0.0:
                fill_height = int(64 * min(max(exit_progress, 0.0), 1.0))
                if fill_height > 0:
                    draw.rectangle((0, 64 - fill_height, 127, 63), fill=1)

            return img

        if app_type == "spotify":
            track_name = str(app.get("track_name") or "Waiting for track...")
            artist_name = str(app.get("artist_name") or "")
            progress_text = str(app.get("progress_text") or _format_duration_ms(app.get("progress_ms")))
            duration_text = str(app.get("duration_text") or _format_duration_ms(app.get("duration_ms")))
            progress = float(app.get("progress_ms") or 0)
            duration = float(app.get("duration_ms") or 1)
            is_playing = bool(app.get("is_playing", False))
            pct = min(1.0, max(0.0, progress / duration))
            exit_state = state.get("app_exit") or {}
            
            track_font = _font(12)
            artist_font = _font(10)
            time_font = _font(10)
            
            def get_offset(text_w: int, max_w: int, speed: float = 25.0, pause: float = 3.0) -> int:
                if text_w <= max_w:
                    return 0
                sr = text_w - max_w + 10
                t_move = sr / speed
                cycle = 2 * t_move + 2 * pause
                p = time.time() % cycle
                if p < pause: return 0
                if p < pause + t_move: return int((p - pause) * speed)
                if p < 2 * pause + t_move: return int(sr)
                return int(sr - (p - 2 * pause - t_move) * speed)
                
            now = datetime.now()
            hour_12 = now.hour % 12 or 12
            sys_time = f"{hour_12}:{now.minute:02d}"
            sys_time_w, sys_time_h = _text_size(sys_time, track_font)
            time_x = 128 - sys_time_w - 2
            time_y = 5

            tw, _ = _text_size(track_name, track_font)
            track_max_w = time_x - 6
            tx = 2 - get_offset(tw, track_max_w)
            draw.text((tx, 5), track_name, fill=1, font=track_font, anchor="lt")
            
            aw, _ = _text_size(artist_name, artist_font)
            artist_max_w = 124
            ax = 2 - get_offset(aw, artist_max_w, speed=20.0)
            draw.text((ax, 22), artist_name, fill=1, font=artist_font)
            
            # Mask out the time area so track name doesn't overlap it when scrolling
            draw.rectangle((time_x - 8, 0, 127, time_y + sys_time_h + 2), fill=0)
            draw.text((time_x, time_y), sys_time, fill=1, font=track_font, anchor="lt")

            y_offset = 48
            radius = 6
            bar_height = 22
            
            mask = Image.new("1", (128, 64), 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.rounded_rectangle((0, y_offset, 127, y_offset + bar_height - 1), radius=radius, fill=1)

            fill_img = Image.new("1", (128, 64), 0)
            fill_draw = ImageDraw.Draw(fill_img)
            fill_w = int(128 * pct)
            if fill_w > 0:
                fill_draw.rectangle((0, y_offset, fill_w - 1, y_offset + bar_height - 1), fill=1)

            actual_fill = ImageChops.logical_and(fill_img, mask)

            text_img = Image.new("1", (128, 64), 0)
            text_draw = ImageDraw.Draw(text_img)
            text_draw.text((4, y_offset + 3), progress_text, fill=1, font=time_font)

            if not is_playing:
                pw, _ = _text_size(progress_text, time_font)
                px = 4 + pw + 4
                py = y_offset + 4
                text_draw.rectangle((px, py, px+1, py+8), fill=1)
                text_draw.rectangle((px+3, py, px+4, py+8), fill=1)

            dw, _ = _text_size(duration_text, time_font)
            text_draw.text((128 - 4 - dw, y_offset + 3), duration_text, fill=1, font=time_font)

            combined_progress = ImageChops.logical_xor(actual_fill, text_img)

            outline_img = Image.new("1", (128, 64), 0)
            outline_draw = ImageDraw.Draw(outline_img)
            outline_draw.rounded_rectangle((0, y_offset, 127, y_offset + bar_height - 1), radius=radius, outline=1, fill=0)

            img.paste(outline_img, (0, 0), outline_img)
            img.paste(combined_progress, (0, 0), combined_progress)
                
            progress_exit = float(exit_state.get("progress") or 0.0)
            if progress_exit > 0.0:
                fill_height = int(64 * min(max(progress_exit, 0.0), 1.0))
                if fill_height > 0:
                    draw.rectangle((0, 64 - fill_height, 127, 63), fill=1)
            return img

    if wtype == "time":
        time_main = str(widget.get("time_main") or "--:--")
        seconds = f":{widget.get('seconds') or '--'}"
        day = widget.get("day")
        day_str = str(day) if day is not None else "-"
        month = str(widget.get("month") or "---")

        # Match nanobackup.py TimeWidget styling/positions
        main_font = _font(24)
        main_scale = 1.25
        sec_font = _font(12)
        date_day_font = _font(18)
        date_month_font = _font(12)

        main_time_x = 12
        main_time_y = 6
        _draw_scaled_text(draw, img, main_time_x, main_time_y, time_main, main_font, main_scale)

        # Push seconds further left (close to the main time)
        sec_w, _ = _scaled_text_size(seconds, sec_font, 1.0)
        main_w, _ = _scaled_text_size(time_main, main_font, main_scale)
        seconds_x = main_time_x + main_w + 4  # 4px gap after main time
        if seconds_x + sec_w > 128:
            seconds_x = 128 - sec_w
        if seconds_x < 0:
            seconds_x = 0
        seconds_y = main_time_y + 12
        _draw_scaled_text(draw, img, seconds_x, seconds_y, seconds, sec_font, 1.0)

        date_x = main_time_x
        date_y = 40
        draw.text((date_x, date_y), day_str, fill=1, font=date_day_font)
        day_w, _ = _text_size(day_str, date_day_font)
        month_x = date_x + day_w + 2  # 2px spacing like nanobackup
        month_y = date_y + 5
        draw.text((month_x, month_y), month, fill=1, font=date_month_font)
        return img

    if wtype == "click_counter":
        # Match nanobackup ClickCounterWidget styling (big centered number)
        count_str = str(widget.get("count", 0))
        font = _font(24)
        scale = 2.5

        text_width, text_height = _scaled_text_size(count_str, font, scale)
        x = (128 - text_width) // 2
        y = (64 - text_height) // 2
        x = max(0, min(x, 128 - text_width))
        y = max(0, min(y, 64 - text_height))
        _draw_scaled_text(draw, img, x, y, count_str, font, scale)
        return img

    if wtype == "timer":
        # Match nanobackup TimerWidget styling (hourglass icon; pause icon when stopped; big time)
        time_text = str(widget.get("time_text") or "05:00")
        running = bool(widget.get("running"))

        _draw_hourglass(5, 5)
        if not running:
            _draw_pause_icon(110, 5)

        font = _font(24)
        scale = 2.0
        text_width, text_height = _scaled_text_size(time_text, font, scale)
        x = (128 - text_width) // 2
        y = (64 - text_height) // 2
        x = max(0, min(x, 128 - text_width))
        y = max(0, min(y, 64 - text_height))
        _draw_scaled_text(draw, img, x, y, time_text, font, scale)
        return img

    if wtype == "motion_status":
        motion_yes = "YES" if widget.get("motion_detected") else "NO"
        display_state = str(widget.get("display_state") or "ON").upper()
        idle = str(widget.get("idle") or "00:00")

        # Match nanobackup MotionStatusWidget styling
        title_font = _font(10)
        body_font = _font(9)

        draw.rectangle((0, 0, 127, 63), outline=1, fill=0)  # border
        draw.text((15, 3), "MOTION STATUS", fill=1, font=title_font)
        draw.text((10, 15), f"MOTION: {motion_yes}", fill=1, font=body_font)
        draw.text((10, 27), f"DISPLAY: {display_state}", fill=1, font=body_font)
        draw.text((10, 39), f"IDLE: {idle}", fill=1, font=body_font)
        draw.text((5, 51), "ROTATE TO CHANGE", fill=1, font=body_font)
        return img

    if wtype == "weather":
        if widget.get("needs_location"):
            title_font = _font(10)
            tw, _ = _text_size("SET LOCATION", title_font)
            draw.text((max((128 - tw) // 2, 0), 26), "SET LOCATION", fill=1, font=title_font)
            return img
        if widget.get("error") and not widget.get("temperature_f"):
            title_font = _font(10)
            tw, _ = _text_size("WEATHER ERR", title_font)
            draw.text((max((128 - tw) // 2, 0), 26), "WEATHER ERR", fill=1, font=title_font)
            return img

        location = str(widget.get("location") or widget.get("location_query") or "")
        location = location.split(",")[0].strip()[:12] or "WEATHER"
        temp_val = widget.get("temperature_f")
        temp_text = "--°F"
        try:
            if temp_val is not None:
                temp_text = f"{round(float(temp_val))}°F"
        except (TypeError, ValueError):
            pass
        condition = str(widget.get("condition") or "")

        title_font = _font(9)
        temp_font = _font(28)
        meta_font = _font(8)

        tw, _ = _text_size(location, title_font)
        draw.text((max((128 - tw) // 2, 0), 9), location.upper(), fill=1, font=title_font)

        temp_w, _ = _text_size(temp_text, temp_font)
        draw.text((max((128 - temp_w) // 2, 0), 19), temp_text, fill=1, font=temp_font)

        condition = condition[:18]
        cw, _ = _text_size(condition, meta_font)
        draw.text((max((128 - cw) // 2, 0), 48), condition, fill=1, font=meta_font)
        return img

    if wtype == "version_status":
        local = str(widget.get("local") or "unknown")
        remote = str(widget.get("remote") or "n/a")
        status = str(widget.get("status") or "unknown").upper()
        branch = str(widget.get("branch") or "")

        title_font = _font(10)
        body_font = _font(9)

        draw.rectangle((0, 0, 127, 63), outline=1, fill=0)
        draw.text((18, 5), "VERSION DEBUG", fill=1, font=title_font)
        draw.text((5, 20), f"L: {local}", fill=1, font=body_font)
        draw.text((5, 32), f"R: {remote}", fill=1, font=body_font)
        draw.text((5, 44), f"S: {status}", fill=1, font=body_font)
        if branch:
            draw.text((5, 54), f"B: {branch}", fill=1, font=body_font)
        return img

    if wtype == "photo":
        image_b64 = widget.get("image_base64")
        if image_b64:
            try:
                photo_img = Image.open(io.BytesIO(base64.b64decode(image_b64)))
                photo_img = photo_img.convert("1")
                photo_img.thumbnail((128, 64))
                paste_x = (128 - photo_img.width) // 2
                paste_y = (64 - photo_img.height) // 2
                img.paste(photo_img, (paste_x, paste_y))
                return img
            except Exception:
                pass
        # No image uploaded yet – show placeholder text
        title_font = _font(10)
        tw, _ = _text_size("NO PHOTO", title_font)
        draw.text((max((128 - tw) // 2, 0), 26), "NO PHOTO", fill=1, font=title_font)
        return img

    if wtype == "app_launcher":
        if str(widget.get("preview_type") or "") == "spotify":
            preview = widget.get("preview") or {}
            track_name = str(preview.get("track_name") or "Waiting for track...")
            artist_name = str(preview.get("artist_name") or "")
            authenticated = bool(preview.get("authenticated"))

            track_font = _font(12)
            artist_font = _font(10)
            time_font = _font(8)

            def get_offset(text_w: int, max_w: int, speed: float = 25.0, pause: float = 3.0) -> int:
                if text_w <= max_w:
                    return 0
                sr = text_w - max_w + 10
                t_move = sr / speed
                cycle = 2 * t_move + 2 * pause
                p = time.time() % cycle
                if p < pause: return 0
                if p < pause + t_move: return int((p - pause) * speed)
                if p < 2 * pause + t_move: return int(sr)
                return int(sr - (p - 2 * pause - t_move) * speed)

            now = datetime.now()
            hour_12 = now.hour % 12 or 12
            sys_time = f"{hour_12}:{now.minute:02d}"
            sys_time_w, sys_time_h = _text_size(sys_time, track_font)
            time_x = 128 - sys_time_w - 2
            time_y = 5

            tw, _ = _text_size(track_name, track_font)
            track_max_w = time_x - 6
            tx = 2 - get_offset(tw, track_max_w)
            draw.text((tx, 5), track_name, fill=1, font=track_font, anchor="lt")
            
            aw, _ = _text_size(artist_name, artist_font)
            artist_max_w = 124
            ax = 2 - get_offset(aw, artist_max_w, speed=20.0)
            draw.text((ax, 22), artist_name, fill=1, font=artist_font)
            
            # Mask out the time area so track name doesn't overlap it when scrolling
            draw.rectangle((time_x - 4, 0, 127, time_y + sys_time_h + 2), fill=0)
            draw.text((time_x, time_y), sys_time, fill=1, font=track_font, anchor="lt")
            
            hint_font = _font(8)
            hint = "CONNECT IN WEB UI" if not authenticated else "PRESS DIAL TO OPEN"
            hw, _ = _text_size(hint, hint_font)
            draw.text((2, 45), hint, fill=1, font=hint_font)

            return img

        title_font = _font(10)
        name = str(widget.get("app_name") or widget.get("name") or "APP")
        tw, _ = _text_size(name, title_font)
        draw.text((max((128 - tw) // 2, 0), 18), name.upper(), fill=1, font=title_font)
        hint_font = _font(8)
        hint = "PRESS DIAL"
        hw, _ = _text_size(hint, hint_font)
        draw.text((max((128 - hw) // 2, 0), 34), hint, fill=1, font=hint_font)
        return img

    # Fallback: simple "?" screen
    fallback_font = _font(20)
    w, h = _text_size("?", fallback_font)
    x = max((128 - w) // 2, 0)
    y = max((64 - h) // 2, 0)
    draw.text((x, y), "?", fill=1, font=fallback_font)
    return img


def _oled_display_loop(
    controller: DashboardController,
    oled_driver: Any,
    stop_event: threading.Event,
    port: int,
) -> None:
    """
    Render widgets directly to a 128x64 buffer with Pillow (nanobackup-style)
    and push frames to the SH1106, while keeping the web /oled preview running
    for browser use.
    """
    if image_to_sh1106_pages is None or oled_driver is None:
        return
    if not PIL_AVAILABLE or Image is None:
        print("OLED display: Pillow not available; hardware rendering disabled.")
        return

    interval = 0.1  # ~10 FPS

    while not stop_event.is_set():
        motion = controller.motion_manager.get_status()
        if motion.get("display_off"):
            time.sleep(interval)
            continue
        try:
            state = controller.snapshot()
            img = _oled_render_image_from_state(state)
            if img is None:
                time.sleep(interval)
                continue
            
            po_progress = float(state.get("power_off", {}).get("progress") or 0.0)
            if po_progress > 0.0:
                fill_width = int(128 * min(max(po_progress, 0.0), 1.0))
                if fill_width > 0:
                    ImageDraw.Draw(img).rectangle((0, 0, fill_width - 1, 63), fill=1)
                    
            rs_progress = float(state.get("restart", {}).get("progress") or 0.0)
            if rs_progress > 0.0:
                fill_width = int(128 * min(max(rs_progress, 0.0), 1.0))
                if fill_width > 0:
                    ImageDraw.Draw(img).rectangle((0, 0, fill_width - 1, 63), fill=1)

            pages = image_to_sh1106_pages(img)
            oled_driver.display_frame(pages)
        except Exception as exc:
            if MOTION_DEBUG:
                print(f"OLED display loop: {exc}")
        time.sleep(interval)


def run_dashboard() -> None:
    # Same order as nanobackup.py: RPi.GPIO first (motion + display pins only), then gpiozero for encoder/buttons
    used_rpi_gpio = False
    if GPIO_AVAILABLE:
        try:
            GPIO.setwarnings(False)
            GPIO.cleanup()
        except Exception:
            pass
        sensor_available = setup_gpio_pins()
        used_rpi_gpio = sensor_available
    else:
        sensor_available = False

    controller = DashboardController(sensor_available=False)
    controller.motion_manager.sensor_available = sensor_available
    controls = HardwareControls(controller)

    oled_driver: Optional[Any] = None
    spi: Optional[Any] = None

    if OLED_ENABLED and GPIO_AVAILABLE and SH1106Driver is not None and image_to_sh1106_pages is not None:
        try:
            import spidev  # type: ignore[import-untyped]

            spi = spidev.SpiDev()
            spi.open(0, 0)
            spi.max_speed_hz = 1000000
            spi.mode = 0b00

            def _gpio_output(pin: int, value: int) -> None:
                GPIO.output(pin, value)

            oled_driver = SH1106Driver(spi, _gpio_output, OLED_A0_PIN, OLED_RESN_PIN)
            oled_driver.init_display(quiet=controller.motion_manager.get_status()["display_off"])

            controller.motion_manager.set_display_driver(
                turn_off=oled_driver.turn_off,
                turn_on=oled_driver.turn_on,
                set_brightness=oled_driver.set_contrast,
            )
            print("SH1106 OLED initialized; display thread will render /oled via wkhtmltoimage.")
        except Exception as exc:
            print(f"OLED init failed (running without display): {exc}")
            oled_driver = None
            if spi is not None:
                try:
                    spi.close()
                except Exception:
                    pass
                spi = None

    controls.initialize()
    controller.start()

    DashRequestHandler.controller = controller
    DashRequestHandler.static_root = WEB_DIR

    class ReuseAddressServer(ThreadingHTTPServer):
        allow_reuse_address = True

        def server_bind(self) -> None:
            if hasattr(socket, "SO_REUSEPORT"):
                self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            super().server_bind()

    _MAX_BIND_RETRIES = SERVER_BIND_MAX_RETRIES
    _BIND_RETRY_DELAY = SERVER_BIND_RETRY_DELAY
    server = None
    for _attempt in range(_MAX_BIND_RETRIES):
        try:
            server = ReuseAddressServer((HTTP_HOST, HTTP_PORT), DashRequestHandler)
            break
        except OSError as exc:
            if _attempt < _MAX_BIND_RETRIES - 1:
                print(f"Port {HTTP_PORT} busy (attempt {_attempt + 1}/{_MAX_BIND_RETRIES}): {exc}; retrying in {_BIND_RETRY_DELAY}s...")
                time.sleep(_BIND_RETRY_DELAY)
            else:
                raise
    stop_event = threading.Event()

    def begin_shutdown() -> None:
        if stop_event.is_set():
            return
        stop_event.set()
        controller.save_widget_state()
        threading.Thread(target=server.shutdown, daemon=True).start()

    def _signal_handler(_signum: int, _frame: Any) -> None:
        print("Shutdown signal received.")
        begin_shutdown()

    signal.signal(signal.SIGINT, _signal_handler)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _signal_handler)

    # Run HTTP server in a thread so it is accepting before the OLED thread hits /oled
    server_thread = threading.Thread(
        target=lambda: server.serve_forever(poll_interval=0.2),
        daemon=False,
    )
    server_thread.start()
    time.sleep(0.8)  # let server enter accept loop before OLED tries to load page

    updater = threading.Thread(
        target=widget_update_loop,
        args=(controller, stop_event),
        daemon=True,
    )
    updater.start()

    oled_thread: Optional[threading.Thread] = None
    if oled_driver is not None:
        oled_thread = threading.Thread(
            target=_oled_display_loop,
            args=(controller, oled_driver, stop_event, HTTP_PORT),
            daemon=True,
        )
        oled_thread.start()

    print("Web dashboard is running.")
    print(f"Open http://localhost:{HTTP_PORT} on this machine (preview).")
    if HTTP_HOST == "0.0.0.0":
        print(f"Or open http://<raspberry-pi-ip>:{HTTP_PORT} from another device.")
    if oled_driver is not None:
        print("OLED is the display output; /oled view is rendered to the hardware.")

    try:
        server_thread.join()
    finally:
        stop_event.set()
        updater.join(timeout=1.0)
        if oled_thread is not None:
            oled_thread.join(timeout=2.0)
        if oled_driver is not None:
            try:
                oled_driver.turn_off()
            except Exception:
                pass
        if spi is not None:
            try:
                spi.close()
            except Exception:
                pass
        controls.cleanup()
        controller.stop()
        server.server_close()
        if used_rpi_gpio and GPIO_AVAILABLE:
            try:
                GPIO.cleanup()
            except Exception:
                pass


if __name__ == "__main__":
    if not WEB_DIR.exists():
        raise RuntimeError(f"Missing frontend directory: {WEB_DIR}")
    run_dashboard()
