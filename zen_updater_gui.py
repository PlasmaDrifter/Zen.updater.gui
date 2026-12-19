#!/usr/bin/env python3
"""
Zen Browser Updater GUI
Provides a native Qt6 interface to check, backup, update, and launch Zen Browser profiles.
"""

import configparser
import glob
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request
from datetime import datetime

from PyQt6.QtCore import (
    QEasingCurve,
    QEvent,
    QProcess,
    QRectF,
    QSize,
    Qt,
    QThread,
    QTimer,
    QUrl,
    QVariantAnimation,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QColor,
    QDesktopServices,
    QFont,
    QIcon,
    QPainter,
    QPalette,
    QPen,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTextBrowser,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

APP_VERSION = "v1.2.3"
APP_REPO = "PlasmaDrifter/Zen.updater.gui"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

DEFAULT_TARBALL_DIR = os.path.expanduser("~/.tarball-installations/zen")
FLATPAK_APP_IDS = ("app.zen_browser.zen", "io.github.zen_browser.zen")
DEFAULT_TIMER_INTERVAL = "24h"

THEME = {
    "bg": "#161618",
    "surface": "#202024",
    "surface_alt": "#26262b",
    "surface_deep": "#111113",
    "border": "#2f2f35",
    "border_strong": "#3a3a42",
    "text": "#f0eee9",
    "text_bright": "#f7f5f0",
    "text_muted": "#8f8d88",
    "text_dim": "#6e6c67",
    "accent": "#f76f53",
    "accent_hover": "#ff8166",
    "accent_pressed": "#e05a3e",
    "accent_soft_bg": "#3a231e",
    "accent_soft_fg": "#ff9c87",
    "accent_soft_border": "#6e3529",
    "switch_off": "#36363e",
    "green": "#22c55e",
    "green_soft_bg": "#1a2a21",
    "green_soft_fg": "#86efac",
    "green_soft_border": "#2f6f44",
    "blue_soft_bg": "#182436",
    "blue_soft_fg": "#93c5fd",
    "blue_soft_border": "#2b4d78",
    "amber_soft_bg": "#332512",
    "amber_soft_fg": "#fcd34d",
    "amber_soft_border": "#7c5315",
    "red_soft_bg": "#361c1d",
    "red_soft_fg": "#fca5a5",
    "red_soft_border": "#7f2d2f",
}

BANNER_STYLES = {
    "checking": ("#232329", "#b8b5ae", "#383842", None, None),
    "update": (THEME["accent_soft_bg"], THEME["accent_soft_fg"], THEME["accent_soft_border"], "#4d2c25", THEME["accent"]),
    "info": (THEME["green_soft_bg"], THEME["green_soft_fg"], THEME["green_soft_border"], None, None),
    "flatpak": (THEME["blue_soft_bg"], THEME["blue_soft_fg"], THEME["blue_soft_border"], None, None),
    "warning": (THEME["amber_soft_bg"], THEME["amber_soft_fg"], THEME["amber_soft_border"], "#463216", "#d97706"),
    "success": (THEME["green_soft_bg"], THEME["green_soft_fg"], THEME["green_soft_border"], None, None),
    "error": (THEME["red_soft_bg"], THEME["red_soft_fg"], THEME["red_soft_border"], None, None),
}

APP_QSS = f"""
    QMainWindow, QWidget#rootWidget {{
        background-color: {THEME["bg"]};
        color: {THEME["text"]};
        font-family: "Inter", "Noto Sans", "Segoe UI", sans-serif;
    }}
    QWidget {{
        color: {THEME["text"]};
    }}
    QFrame#surface {{
        background-color: {THEME["surface"]};
        border: 1px solid {THEME["border"]};
        border-radius: 14px;
    }}
    QFrame#innerSurface {{
        background-color: {THEME["surface_deep"]};
        border: 1px solid #28282e;
        border-radius: 10px;
    }}
    QFrame#tabBar {{
        background-color: {THEME["surface_deep"]};
        border: 1px solid #28282e;
        border-radius: 10px;
    }}
    QFrame#divider {{
        background-color: #2b2b31;
        border: none;
    }}
    QPushButton#tabBtn {{
        background-color: transparent;
        color: {THEME["text_muted"]};
        border: none;
        border-radius: 7px;
        font-size: 11px;
        font-weight: 600;
        padding: 7px 12px;
    }}
    QPushButton#tabBtn:hover {{
        color: {THEME["text"]};
    }}
    QPushButton#tabBtn:checked {{
        background-color: #2a2a30;
        color: {THEME["text_bright"]};
        font-weight: 700;
    }}
    QPushButton#chipBtn {{
        background-color: #28282e;
        color: #c8c5be;
        border: 1px solid #383840;
        border-radius: 7px;
        font-size: 11px;
        font-weight: 600;
        padding: 5px 11px;
    }}
    QPushButton#chipBtn:hover {{
        background-color: #32323a;
        color: {THEME["text_bright"]};
        border-color: #4a4a55;
    }}
    QPushButton#chipBtn:disabled {{
        background-color: #1c1c20;
        color: #5b5955;
        border-color: #2a2a30;
    }}
    QPushButton#iconBtn {{
        background-color: #232328;
        border: 1px solid #35353c;
        border-radius: 8px;
        padding: 2px;
    }}
    QPushButton#iconBtn:hover {{
        background-color: #2f2f37;
        border-color: {THEME["accent"]};
    }}
    QPushButton#linkBtn {{
        background-color: transparent;
        border: none;
        color: {THEME["accent_soft_fg"]};
        font-size: 11px;
        font-weight: 600;
        padding: 2px 4px;
    }}
    QPushButton#linkBtn:hover {{
        color: #ffc2b5;
    }}
    QPushButton#linkBtn:disabled {{
        color: {THEME["text_dim"]};
    }}
    QComboBox {{
        background-color: {THEME["surface_deep"]};
        color: {THEME["text"]};
        border: 1px solid {THEME["border_strong"]};
        border-radius: 8px;
        padding: 5px 10px;
        font-size: 12px;
        min-height: 20px;
    }}
    QComboBox:hover {{
        border-color: #4c4c57;
    }}
    QComboBox:disabled {{
        color: {THEME["text_dim"]};
        border-color: #28282e;
    }}
    QComboBox::drop-down {{
        border: none;
        width: 22px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {THEME["surface"]};
        color: {THEME["text"]};
        selection-background-color: {THEME["accent"]};
        selection-color: #ffffff;
        border: 1px solid {THEME["border_strong"]};
        outline: none;
    }}
    QScrollArea {{
        background: transparent;
        border: none;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 7px;
        border-radius: 3px;
        margin: 2px 0px;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: transparent;
        border: none;
    }}
    QScrollBar::handle:vertical {{
        background-color: #35353d;
        border-radius: 3px;
        min-height: 24px;
    }}
    QScrollBar::handle:vertical:hover {{
        background-color: {THEME["accent"]};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    QProgressBar {{
        background-color: {THEME["surface_deep"]};
        border: 1px solid #2e2e36;
        border-radius: 6px;
        text-align: center;
        color: {THEME["text_bright"]};
        font-size: 10px;
        font-weight: 700;
        height: 20px;
    }}
    QProgressBar::chunk {{
        background-color: {THEME["accent"]};
        border-radius: 5px;
    }}
    QToolTip {{
        background-color: #232328;
        color: {THEME["text"]};
        border: 1px solid #45454f;
        padding: 6px 9px;
        font-size: 11px;
        opacity: 255;
    }}
    QMessageBox {{
        background-color: {THEME["surface"]};
        color: {THEME["text"]};
    }}
    QMessageBox QLabel {{
        color: {THEME["text"]};
    }}
    QMessageBox QPushButton {{
        background-color: #2a2a30;
        color: {THEME["text"]};
        border: 1px solid {THEME["border_strong"]};
        border-radius: 7px;
        padding: 6px 14px;
        font-size: 12px;
        min-width: 70px;
    }}
    QMessageBox QPushButton:hover {{
        background-color: #36363e;
        border-color: {THEME["accent"]};
    }}
"""

SMALL_HELP_BTN_QSS = """
    QPushButton {
        background-color: #28282e;
        color: #9e9b95;
        border: 1px solid #3a3a42;
        border-radius: 8px;
        font-size: 10px;
        font-weight: bold;
        padding: 0px;
    }
    QPushButton:hover {
        background-color: #3a3a42;
        color: #f7f5f0;
        border-color: #f76f53;
    }
"""

ACCORDION_TOGGLE_QSS = """
    QPushButton {
        text-align: left;
        background-color: #26262b;
        border: 1px solid #35353c;
        border-radius: 8px;
        color: #f0eee9;
        font-size: 12px;
        font-weight: 600;
        padding: 8px 12px;
    }
"""

SECONDARY_BTN_QSS = """
    QPushButton {
        background-color: #2a2a30;
        border: 1px solid #3a3a42;
        border-radius: 10px;
        color: #eae8e2;
        font-size: 12px;
        font-weight: 600;
        padding: 8px 16px;
    }
    QPushButton:hover {
        background-color: #35353d;
        color: #ffffff;
        border-color: #50505b;
    }
    QPushButton:disabled {
        background-color: #1c1c20;
        color: #5b5955;
        border-color: #2a2a30;
    }
"""

GREEN_BTN_QSS = f"""
    QPushButton {{
        background-color: {THEME["accent"]};
        color: #ffffff;
        font-weight: 700;
        font-size: 13px;
        border: none;
        border-radius: 10px;
        padding: 10px 20px;
    }}
    QPushButton:hover {{
        background-color: {THEME["accent_hover"]};
    }}
    QPushButton:pressed {{
        background-color: {THEME["accent_pressed"]};
    }}
    QPushButton:disabled {{
        background-color: #2a2a30;
        color: #6e6c67;
        border: 1px solid #34343c;
    }}
"""

BLUE_BTN_QSS = """
    QPushButton {
        background-color: #1e3a5f;
        color: #dbeafe;
        font-weight: 700;
        font-size: 13px;
        border: 1px solid #3b82f6;
        border-radius: 10px;
        padding: 10px 20px;
    }
    QPushButton:hover {
        background-color: #2563eb;
        color: #ffffff;
    }
    QPushButton:disabled {
        background-color: #2a2a30;
        color: #6e6c67;
        border-color: #34343c;
    }
"""

AMBER_BTN_QSS = """
    QPushButton {
        background-color: #3b2a10;
        color: #fde68a;
        font-weight: 700;
        font-size: 13px;
        border: 1px solid #d97706;
        border-radius: 10px;
        padding: 10px 20px;
    }
    QPushButton:hover {
        background-color: #b45309;
        color: #ffffff;
    }
    QPushButton:disabled {
        background-color: #2a2a30;
        color: #6e6c67;
        border-color: #34343c;
    }
"""

RED_OUTLINE_BTN_QSS = """
    QPushButton {
        background-color: #2a2a30;
        color: #fca5a5;
        font-weight: 700;
        font-size: 13px;
        border: 1px solid #7f2d2f;
        border-radius: 10px;
        padding: 10px 20px;
    }
    QPushButton:hover {
        background-color: #3f2022;
        color: #fecaca;
        border-color: #ef4444;
    }
    QPushButton:disabled {
        background-color: #2a2a30;
        color: #6e6c67;
        border-color: #34343c;
    }
"""


def get_cache_dir():
    """Return the XDG cache directory."""
    return os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")


def get_config_dir():
    """Return the Zen Updater configuration directory."""
    xdg_cfg = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(xdg_cfg, "zen-updater")


def get_github_icon():
    """Return the GitHub icon from installed assets or embedded SVG fallback."""
    svg_file = os.path.join(SCRIPT_DIR, "assets", "github.svg")
    if os.path.isfile(svg_file):
        icon = QIcon(svg_file)
        if not icon.isNull():
            return icon
    installed_svg = os.path.expanduser("~/.local/share/icons/zen-updater-github.svg")
    if os.path.isfile(installed_svg):
        icon = QIcon(installed_svg)
        if not icon.isNull():
            return icon
    svg_data = (
        b'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="#c9d1d9">'
        b'<path d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 '
        b'0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-'
        b'.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.'
        b'105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-'
        b'.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-'
        b'1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 0 4.605-2.805 '
        b'5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.'
        b'57A12.02 12.02 0 0024 12c0-6.63-5.37-12-12-12z"/></svg>'
    )
    pm = QPixmap()
    pm.loadFromData(svg_data, "SVG")
    if not pm.isNull():
        return QIcon(pm)
    theme_icon = QIcon.fromTheme("github", QIcon.fromTheme("git"))
    if not theme_icon.isNull():
        return theme_icon
    return QIcon()


def load_app_settings():
    """Load persisted user preferences from settings.json."""
    path = os.path.join(get_config_dir(), "settings.json")
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except (OSError, json.JSONDecodeError, ValueError):
            pass
    return {}


def save_app_setting(key, val):
    """Persist a single setting key into settings.json."""
    config_dir = get_config_dir()
    os.makedirs(config_dir, exist_ok=True)
    path = os.path.join(config_dir, "settings.json")
    settings = load_app_settings()
    settings[key] = val
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
    except OSError as e:
        print("Error saving setting:", e, file=sys.stderr)


def parse_app_version(ver_str):
    """Parse an updater version tag such as v1.0.12 into a 3-integer tuple."""
    clean = re.sub(r'^[^\d]*', '', str(ver_str).strip())
    parts = []
    for part in clean.split('.'):
        digits = re.match(r'^\d+', part)
        if digits:
            parts.append(int(digits.group(0)))
        else:
            break
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def is_newer_app_version(latest_str, cur_str):
    """Return True if latest_str represents a newer Zen Updater version than cur_str."""
    if not latest_str or not cur_str:
        return False
    return parse_app_version(latest_str) > parse_app_version(cur_str)


def parse_zen_version(ver_str):
    """
    Parse Zen Browser version strings (e.g., 1.24.3b, 1.0.2-a.35, 1.25.0t, 1.24.3)
    into a comparable tuple: (core_numbers, stage_rank, suffix_numbers).
    """
    clean = str(ver_str or "").strip().lstrip("vV")
    if not clean or not any(ch.isdigit() for ch in clean):
        return None

    m = re.match(r'^(\d+(?:\.\d+)*)(.*)$', clean)
    if not m:
        return None

    core = tuple(int(x) for x in m.group(1).split('.'))
    rest = m.group(2).lower().strip("-_ ")

    stage_rank = 4  # Full release without pre-release tag
    if rest.startswith("t"):
        stage_rank = 0
    elif rest.startswith("a"):
        stage_rank = 1
    elif rest.startswith("b"):
        stage_rank = 2
    elif rest.startswith("rc"):
        stage_rank = 3

    suffix_nums = tuple(int(n) for n in re.findall(r'\d+', rest))
    return (core, stage_rank, suffix_nums)


def is_newer_zen_version(latest_str, cur_str):
    """Return True only when latest_str is strictly newer than cur_str."""
    if not latest_str or not cur_str:
        return False
    clean_lat = latest_str.strip()
    clean_cur = cur_str.strip()
    if clean_lat.lower() == "unknown" or clean_cur.lower() == "unknown":
        return False
    if clean_lat == clean_cur:
        return False
    parsed_latest = parse_zen_version(clean_lat)
    parsed_cur = parse_zen_version(clean_cur)
    if parsed_latest is None or parsed_cur is None:
        return clean_lat != clean_cur
    return parsed_latest > parsed_cur


def get_update_xml_arch():
    """Return the Mozilla/Zen update.xml architecture token for this host."""
    machine = platform.machine().lower()
    if machine in ("aarch64", "arm64"):
        return "Linux_aarch64-gcc3"
    return "Linux_x86_64-gcc3"


def find_zen_icon():
    """Locate the application icon from repo assets, user icon dirs, or Zen install."""
    candidates = [
        os.path.join(SCRIPT_DIR, "assets", "icon.png"),
        os.path.join(SCRIPT_DIR, "assets", "zen-updater.png"),
        os.path.expanduser("~/.local/share/icons/zen-updater.png"),
        os.path.expanduser("~/.local/share/icons/hicolor/256x256/apps/zen-updater.png"),
        os.path.expanduser("~/.tarball-installations/zen/browser/chrome/icons/default/default128.png"),
        os.path.expanduser("~/.tarball-installations/zen/icons/updater.png"),
        "/usr/share/icons/hicolor/128x128/apps/zen-browser.png",
        "/usr/share/pixmaps/zen.png",
    ]
    for cand in candidates:
        if os.path.isfile(cand):
            return cand
    return ""


def find_helper_script(script_name):
    """Locate a companion shell script in SCRIPT_DIR, ~/.local/bin, or ~/Scripts."""
    candidates = [
        os.path.join(SCRIPT_DIR, script_name),
        os.path.expanduser(f"~/.local/bin/{script_name}"),
        os.path.expanduser(f"~/Scripts/{script_name}"),
    ]
    for cand in candidates:
        if os.path.isfile(cand):
            return cand
    return os.path.join(SCRIPT_DIR, script_name)


def detect_tarball_install_dir():
    """Fast filesystem-only lookup for an installed portable Zen tarball directory."""
    tarball_candidates = [
        DEFAULT_TARBALL_DIR,
        os.path.expanduser("~/.local/share/zen"),
        os.path.expanduser("~/Applications/zen"),
        os.path.expanduser("~/.local/opt/zen"),
        os.path.expanduser("~/.zen-browser"),
        os.path.expanduser("~/zen"),
    ]
    for cand in tarball_candidates:
        ini_file = os.path.join(cand, "application.ini")
        if os.path.isfile(ini_file):
            return cand, ini_file
    return None, None


def detect_zen_installation(check_flatpak=True):
    """
    Detect how Zen Browser is installed on the system:
      - 'type': 'tarball' | 'flatpak' | 'system' | 'none'
      - 'path': directory or Flatpak app ID
      - 'ini': path to application.ini if applicable
      - 'description': human-readable summary
    """
    tar_dir, tar_ini = detect_tarball_install_dir()
    if tar_dir and tar_ini:
        return {
            "type": "tarball",
            "path": tar_dir,
            "ini": tar_ini,
            "description": f"Portable tarball ({tar_dir})",
        }

    if check_flatpak and shutil.which("flatpak"):
        for flatpak_id in FLATPAK_APP_IDS:
            try:
                res = subprocess.run(
                    ["flatpak", "info", flatpak_id],
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=3,
                )
                if res.returncode == 0:
                    flatpak_ver = "Unknown"
                    for line in res.stdout.splitlines():
                        if line.strip().startswith("Version:"):
                            flatpak_ver = line.split(":", 1)[1].strip()
                            break
                    return {
                        "type": "flatpak",
                        "path": flatpak_id,
                        "ini": "",
                        "flatpak_ver": flatpak_ver,
                        "description": f"Flatpak ({flatpak_id})",
                    }
            except (OSError, subprocess.SubprocessError):
                pass

    system_candidates = [
        "/opt/zen",
        "/usr/lib/zen",
        "/usr/lib64/zen",
        "/usr/local/lib/zen",
    ]
    for cand in system_candidates:
        ini_file = os.path.join(cand, "application.ini")
        if os.path.isfile(ini_file):
            return {
                "type": "system",
                "path": cand,
                "ini": ini_file,
                "description": f"System package ({cand})",
            }

    which_zen = shutil.which("zen") or shutil.which("zen-browser")
    if which_zen:
        try:
            real_bin = os.path.realpath(which_zen)
            bin_dir = os.path.dirname(real_bin)
            ini_file = os.path.join(bin_dir, "application.ini")
            if os.path.isfile(ini_file):
                is_user = bin_dir.startswith(os.path.expanduser("~"))
                return {
                    "type": "tarball" if is_user else "system",
                    "path": bin_dir,
                    "ini": ini_file,
                    "description": f"User binary ({bin_dir})" if is_user else f"System package ({bin_dir})",
                }
        except OSError:
            pass

    return {
        "type": "none",
        "path": "",
        "ini": "",
        "description": "Not installed",
    }


ICON_PATH = find_zen_icon()
UPDATE_SCRIPT = find_helper_script("update_zen.sh")


def get_checkmark_icon_path():
    """Return a path to the checkbox checkmark PNG without polluting ~/.local/bin."""
    repo_icon = os.path.join(SCRIPT_DIR, "assets", "checkmark.png")
    if os.path.isfile(repo_icon):
        return repo_icon
    installed_icon = os.path.expanduser("~/.local/share/icons/zen-updater-checkmark.png")
    if os.path.isfile(installed_icon):
        return installed_icon
    return os.path.join(get_cache_dir(), "zen-updater", "checkmark.png")


def ensure_checkmark_icon():
    """Ensure the checkmark PNG icon exists in a valid readable/writable asset path."""
    target = get_checkmark_icon_path()
    if os.path.isfile(target):
        return target
    try:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        pix = QPixmap(14, 14)
        pix.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(
            QColor("#ffffff"),
            2.2,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
        painter.setPen(pen)
        painter.drawLine(2, 7, 5, 11)
        painter.drawLine(5, 11, 12, 3)
        painter.end()
        pix.save(target, "PNG")
    except OSError:
        pass
    return target


def get_checkbox_qss():
    """Return warm-minimal dark QCheckBox stylesheet with custom checkmark graphic."""
    icon_path = ensure_checkmark_icon().replace("\\", "/")
    return f"""
    QCheckBox {{
        color: {THEME["text"]};
        font-size: 12px;
        spacing: 10px;
        padding: 2px 0px;
    }}
    QCheckBox:disabled {{
        color: {THEME["text_dim"]};
    }}
    QCheckBox::indicator {{
        width: 17px;
        height: 17px;
        border-radius: 5px;
        border: 1.5px solid #4d4d57;
        background-color: #26262c;
    }}
    QCheckBox::indicator:hover {{
        border-color: {THEME["accent"]};
        background-color: #2f2f37;
    }}
    QCheckBox::indicator:checked {{
        background-color: {THEME["accent"]};
        border-color: {THEME["accent"]};
        image: url("{icon_path}");
    }}
    QCheckBox::indicator:checked:disabled {{
        background-color: #4a3a37;
        border-color: #6b4e48;
        image: url("{icon_path}");
    }}
    """


def get_backup_summary():
    """Return (snapshot_count, last_date_str) for local snapshots in ~/.zen-backups."""
    backup_dir = os.path.expanduser("~/.zen-backups")
    if not os.path.isdir(backup_dir):
        return 0, ""
    snapshots = []
    try:
        for entry in os.scandir(backup_dir):
            if not entry.is_file():
                continue
            low = entry.name.lower()
            if low.endswith((".tar.zst", ".tar.gz", ".tar.xz", ".tar", ".zst")):
                snapshots.append(entry.stat().st_mtime)
    except OSError:
        return 0, ""
    if not snapshots:
        return 0, ""
    snapshots.sort(reverse=True)
    last_dt = datetime.fromtimestamp(snapshots[0])
    return len(snapshots), last_dt.strftime("%b %d").replace(" 0", " ")


class ToggleSwitch(QAbstractButton):
    """Animated pill toggle switch compatible with QCheckBox signals and API."""

    def __init__(self, checked=False, accent=THEME["accent"], off_bg=THEME["switch_off"], parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(38, 21)
        self._accent = QColor(accent)
        self._off_bg = QColor(off_bg)
        self._thumb_pos = 1.0 if checked else 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(140)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim_value)
        self.toggled.connect(self._animate_to)
        super().setChecked(checked)

    def _on_anim_value(self, value):
        self._thumb_pos = float(value)
        self.update()

    def _animate_to(self, checked):
        target = 1.0 if checked else 0.0
        if self.signalsBlocked() or not self.isVisible():
            self._anim.stop()
            self._thumb_pos = target
            self.update()
            return
        self._anim.stop()
        self._anim.setStartValue(self._thumb_pos)
        self._anim.setEndValue(target)
        self._anim.start()

    def setChecked(self, checked):
        was_blocked = self.signalsBlocked()
        super().setChecked(checked)
        if was_blocked:
            self._anim.stop()
            self._thumb_pos = 1.0 if checked else 0.0
            self.update()

    def sizeHint(self):
        return QSize(38, 21)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        t = max(0.0, min(1.0, self._thumb_pos))
        if self.isEnabled():
            r = int(self._off_bg.red() + (self._accent.red() - self._off_bg.red()) * t)
            g = int(self._off_bg.green() + (self._accent.green() - self._off_bg.green()) * t)
            b = int(self._off_bg.blue() + (self._accent.blue() - self._off_bg.blue()) * t)
            track = QColor(r, g, b)
            thumb = QColor("#ffffff")
        else:
            track = QColor("#2a2a31") if t < 0.5 else QColor("#6e463e")
            thumb = QColor("#8e8c88") if t < 0.5 else QColor("#dcd9d4")

        w = float(self.width())
        h = float(self.height())
        p.setBrush(track)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(0, 0, w, h), h / 2.0, h / 2.0)

        d = h - 6.0
        x = 3.0 + (w - d - 6.0) * t
        p.setBrush(thumb)
        p.drawEllipse(QRectF(x, 3.0, d, d))
        p.end()


class StatusDot(QWidget):
    """Crisp circular status indicator dot."""

    def __init__(self, color=THEME["green"], size=8, parent=None):
        super().__init__(parent)
        self._color = QColor(color)
        self.setFixedSize(size, size)

    def set_color(self, color):
        self._color = QColor(color)
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(self._color)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(0, 0, self.width(), self.height()))
        p.end()


class WindowChromeHelper:
    """Native Wayland/X11 move and edge-resize helpers for frameless windows."""

    EDGE_MARGIN = 6

    def __init__(self, window):
        self.window = window
        self._drag_offset = None

    def edges_at(self, pos):
        w = self.window.width()
        h = self.window.height()
        m = self.EDGE_MARGIN
        edges = Qt.Edge(0)
        if pos.x() <= m:
            edges |= Qt.Edge.LeftEdge
        elif pos.x() >= w - m:
            edges |= Qt.Edge.RightEdge
        if pos.y() <= m:
            edges |= Qt.Edge.TopEdge
        elif pos.y() >= h - m:
            edges |= Qt.Edge.BottomEdge
        return edges

    def cursor_for_edges(self, edges):
        if edges in (Qt.Edge.LeftEdge | Qt.Edge.TopEdge, Qt.Edge.RightEdge | Qt.Edge.BottomEdge):
            return Qt.CursorShape.SizeFDiagCursor
        if edges in (Qt.Edge.RightEdge | Qt.Edge.TopEdge, Qt.Edge.LeftEdge | Qt.Edge.BottomEdge):
            return Qt.CursorShape.SizeBDiagCursor
        if edges & (Qt.Edge.LeftEdge | Qt.Edge.RightEdge):
            return Qt.CursorShape.SizeHorCursor
        if edges & (Qt.Edge.TopEdge | Qt.Edge.BottomEdge):
            return Qt.CursorShape.SizeVerCursor
        return Qt.CursorShape.ArrowCursor

    def start_move(self, global_pos):
        handle = self.window.windowHandle()
        if handle is not None and handle.startSystemMove():
            self._drag_offset = None
            return
        self._drag_offset = global_pos - self.window.frameGeometry().topLeft()

    def continue_move(self, global_pos):
        if self._drag_offset is not None:
            self.window.move(global_pos - self._drag_offset)

    def end_move(self):
        self._drag_offset = None

    def start_resize(self, edges):
        if not edges:
            return False
        handle = self.window.windowHandle()
        if handle is not None:
            return bool(handle.startSystemResize(edges))
        return False


def make_window_ctrl_btn(symbol, tooltip, is_close=False):
    """Create a minimalist flat titlebar button (minimize / close)."""
    btn = QPushButton(symbol)
    btn.setFixedSize(32, 32)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setToolTip(tooltip)
    hover_bg = "#c93b3b" if is_close else "#2e2e36"
    hover_fg = "#ffffff"
    font_size = 20 if is_close else 15
    btn.setStyleSheet(f"""
        QPushButton {{
            background-color: transparent;
            border: none;
            border-radius: 8px;
            color: #9e9b95;
            font-size: {font_size}px;
            font-weight: 600;
            padding: 0px 0px 2px 0px;
        }}
        QPushButton:hover {{
            background-color: {hover_bg};
            color: {hover_fg};
        }}
    """)
    return btn


class ReleaseNotesDialog(QDialog):
    """Dedicated resizable frameless popup for reading markdown release notes."""

    def __init__(self, title, subtitle, markdown_text, release_url="", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMinimumSize(460, 340)
        self.resize(827, 692)
        self._chrome = WindowChromeHelper(self)
        self.setMouseTracking(True)
        self.setStyleSheet(APP_QSS + f"""
            QDialog {{
                background: transparent;
                color: {THEME["text"]};
            }}
            QFrame#dialogFrame {{
                background-color: {THEME["bg"]};
                border: 1px solid {THEME["border_strong"]};
                border-radius: 16px;
            }}
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        frame = QFrame()
        frame.setObjectName("dialogFrame")
        frame.setMouseTracking(True)
        outer.addWidget(frame)

        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 16, 16, 18)
        layout.setSpacing(12)

        # Draggable Header
        self._header_bar = QWidget()
        self._header_bar.setStyleSheet("background: transparent;")
        hdr_row = QHBoxLayout(self._header_bar)
        hdr_row.setContentsMargins(0, 0, 0, 0)
        hdr_row.setSpacing(10)

        hdr = QVBoxLayout()
        hdr.setSpacing(2)
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet(f"color: {THEME['text_bright']}; font-size: 16px; font-weight: 700; background: transparent;")
        hdr.addWidget(lbl_title)
        if subtitle:
            lbl_sub = QLabel(subtitle)
            lbl_sub.setStyleSheet(f"color: {THEME['text_muted']}; font-size: 11px; background: transparent;")
            hdr.addWidget(lbl_sub)
        hdr_row.addLayout(hdr, 1)

        btn_x = make_window_ctrl_btn("×", "Close", is_close=True)
        btn_x.clicked.connect(self.accept)
        hdr_row.addWidget(btn_x, alignment=Qt.AlignmentFlag.AlignTop)
        layout.addWidget(self._header_bar)

        # Markdown viewer inside card
        card = QFrame()
        card.setObjectName("innerSurface")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(4, 4, 4, 4)

        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(True)
        self.browser.setFrameShape(QFrame.Shape.NoFrame)
        self.browser.setStyleSheet("""
            QTextBrowser {
                background-color: transparent;
                color: #e6e3dc;
                font-size: 13px;
                padding: 12px 14px;
                selection-background-color: #f76f53;
                selection-color: #ffffff;
            }
        """)
        self.browser.setMarkdown((markdown_text or "").strip() or "No release notes available.")
        cl.addWidget(self.browser)
        layout.addWidget(card, 1)

        # Footer actions
        foot = QHBoxLayout()
        foot.setSpacing(10)
        foot.setContentsMargins(0, 0, 4, 0)
        if release_url:
            btn_gh = QPushButton("Open on GitHub")
            btn_gh.setObjectName("chipBtn")
            btn_gh.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_gh.setIcon(get_github_icon())
            btn_gh.setIconSize(QSize(14, 14))
            btn_gh.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(release_url)))
            foot.addWidget(btn_gh)
        foot.addStretch()

        btn_close = QPushButton("Close")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet(f"""
            QPushButton {{
                background-color: {THEME["accent"]};
                color: #ffffff;
                font-weight: 700;
                font-size: 12px;
                border: none;
                border-radius: 8px;
                padding: 7px 20px;
            }}
            QPushButton:hover {{
                background-color: {THEME["accent_hover"]};
            }}
        """)
        btn_close.clicked.connect(self.accept)
        btn_close.setDefault(True)
        foot.addWidget(btn_close)
        layout.addLayout(foot)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            edges = self._chrome.edges_at(event.position().toPoint())
            if edges and self._chrome.start_resize(edges):
                event.accept()
                return
            if self._header_bar.geometry().contains(event.position().toPoint()):
                self._chrome.start_move(event.globalPosition().toPoint())
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        edges = self._chrome.edges_at(event.position().toPoint())
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._chrome.continue_move(event.globalPosition().toPoint())
        else:
            self.setCursor(self._chrome.cursor_for_edges(edges))
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._chrome.end_move()
        super().mouseReleaseEvent(event)


class HelpPopover(QFrame):
    """Solid opaque in-window help popover immune to Wayland tooltip translucency."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("helpPopover")
        self.setAutoFillBackground(True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._anchor = None
        self.setFixedWidth(360)
        self.setStyleSheet(f"""
            QFrame#helpPopover {{
                background-color: #232329;
                border: 1px solid #474752;
                border-radius: 10px;
            }}
            QLabel {{
                background: transparent;
                border: none;
                color: {THEME["text"]};
            }}
            QPushButton#popoverClose {{
                background-color: transparent;
                border: none;
                color: #9e9b95;
                font-size: 13px;
                font-weight: 700;
                padding: 0px;
                border-radius: 5px;
            }}
            QPushButton#popoverClose:hover {{
                background-color: #35353e;
                color: #ffffff;
            }}
        """)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(22)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 190))
        self.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 12, 13)
        layout.setSpacing(7)

        hdr = QHBoxLayout()
        hdr.setSpacing(8)
        self.lbl_title = QLabel("")
        self.lbl_title.setStyleSheet("color: #f7f5f0; font-size: 12px; font-weight: 700; background: transparent; border: none;")
        hdr.addWidget(self.lbl_title, 1)

        btn_x = QPushButton("×")
        btn_x.setObjectName("popoverClose")
        btn_x.setFixedSize(20, 20)
        btn_x.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_x.clicked.connect(self.dismiss)
        hdr.addWidget(btn_x)
        layout.addLayout(hdr)

        self.lbl_body = QLabel("")
        self.lbl_body.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_body.setWordWrap(True)
        self.lbl_body.setStyleSheet("color: #d8d5ce; font-size: 11px; background: transparent; border: none;")
        layout.addWidget(self.lbl_body)

        self.hide()

    def show_for(self, anchor, title, html_body):
        if self.isVisible() and self._anchor is anchor:
            self.dismiss()
            return
        self._anchor = anchor
        self.lbl_title.setText(title)
        self.lbl_body.setText(html_body)
        self.adjustSize()

        parent = self.parentWidget()
        if parent is None:
            return
        global_pos = anchor.mapToGlobal(anchor.rect().bottomLeft())
        local_pos = parent.mapFromGlobal(global_pos)
        x = local_pos.x() - 12
        y = local_pos.y() + 8

        margin = 14
        x = max(margin, min(x, parent.width() - self.width() - margin))
        if y + self.height() + margin > parent.height():
            above_global = anchor.mapToGlobal(anchor.rect().topLeft())
            above_local = parent.mapFromGlobal(above_global)
            y = max(margin, above_local.y() - self.height() - 8)

        self.move(x, y)
        self.raise_()
        self.show()

        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

    def dismiss(self):
        if self.isVisible():
            self.hide()
        self._anchor = None
        app = QApplication.instance()
        if app is not None:
            app.removeEventFilter(self)

    def eventFilter(self, obj, event):
        if not self.isVisible():
            return False
        etype = event.type()
        if etype == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape:
            self.dismiss()
            return True
        if etype == QEvent.Type.MouseButtonPress:
            global_pt = event.globalPosition().toPoint()
            local_pt = self.mapFromGlobal(global_pt)
            if self.rect().contains(local_pt):
                return False
            if self._anchor is not None:
                anchor_pt = self._anchor.mapFromGlobal(global_pt)
                if self._anchor.rect().contains(anchor_pt):
                    return False
            self.dismiss()
        return False


def dismiss_zen_notification():
    """Dismiss any active Zen update notification via DBus."""
    nid_file = os.path.join(get_cache_dir(), "zen_update_notification_id")
    target_nid = None
    if os.path.isfile(nid_file):
        try:
            with open(nid_file, "r", encoding="utf-8") as f:
                val = f.read().strip()
                if val.isdigit():
                    target_nid = int(val)
            os.remove(nid_file)
        except OSError:
            pass

    if not target_nid:
        return

    try:
        import dbus
    except ImportError:
        dbus = None

    if dbus is not None:
        try:
            bus = dbus.SessionBus()
            notify_obj = bus.get_object("org.freedesktop.Notifications", "/org/freedesktop/Notifications")
            notify_iface = dbus.Interface(notify_obj, "org.freedesktop.Notifications")
            notify_iface.CloseNotification(dbus.UInt32(target_nid))
            return
        except dbus.DBusException:
            pass

    qdbus_bin = shutil.which("qdbus")
    if qdbus_bin:
        try:
            subprocess.run(
                [
                    qdbus_bin,
                    "org.freedesktop.Notifications",
                    "/org/freedesktop/Notifications",
                    "CloseNotification",
                    str(target_nid),
                ],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=2,
            )
            return
        except (OSError, subprocess.SubprocessError):
            pass

    gdbus_bin = shutil.which("gdbus")
    if gdbus_bin:
        try:
            subprocess.run(
                [
                    gdbus_bin,
                    "call",
                    "--session",
                    "--dest",
                    "org.freedesktop.Notifications",
                    "--object-path",
                    "/org/freedesktop/Notifications",
                    "--method",
                    "org.freedesktop.Notifications.CloseNotification",
                    str(target_nid),
                ],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=2,
            )
        except (OSError, subprocess.SubprocessError):
            pass


def fetch_github_redirect_tag(repo, timeout=8):
    """Resolve the latest release tag via GitHub's HTML redirect (no API rate limit)."""
    url = f"https://github.com/{repo}/releases/latest"
    req = urllib.request.Request(url, headers={"User-Agent": f"ZenUpdater/{APP_VERSION}"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        final_url = resp.geturl()
    if "/releases/tag/" in final_url:
        tag = final_url.rstrip("/").split("/")[-1]
        if tag and tag != "latest":
            return tag, final_url
    return None, ""


class ZenProfileManager:
    """Manages discovering, configuring, and launching Zen Browser profiles."""

    def __init__(self):
        self.config_dir = get_config_dir()
        self.settings_file = os.path.join(self.config_dir, "settings.json")
        self.zen_dir = os.path.expanduser("~/.zen")
        self.ini_path = os.path.join(self.zen_dir, "profiles.ini")
        self.refresh_install_dir()

    def refresh_install_dir(self):
        """Refresh the active Zen portable installation directory."""
        tar_dir, _ = detect_tarball_install_dir()
        if tar_dir and os.path.isdir(tar_dir):
            self.install_dir = tar_dir
        else:
            self.install_dir = DEFAULT_TARBALL_DIR

    def get_profiles(self):
        """Discover Zen profiles across portable, XDG, and Flatpak profile registries."""
        profiles = []
        candidates = [
            os.path.expanduser("~/.config/zen/profiles.ini"),
            os.path.expanduser("~/.zen/profiles.ini"),
        ]
        for flatpak_id in FLATPAK_APP_IDS:
            candidates.append(os.path.expanduser(f"~/.var/app/{flatpak_id}/.zen/profiles.ini"))
            candidates.append(os.path.expanduser(f"~/.var/app/{flatpak_id}/.config/zen/profiles.ini"))

        seen_paths = set()
        desktop_map = self._scan_desktop_files()

        for ini_file in candidates:
            if not os.path.isfile(ini_file):
                continue

            cp = configparser.ConfigParser(interpolation=None)
            try:
                cp.read(ini_file, encoding="utf-8")
            except (OSError, configparser.Error):
                continue

            base_dir = os.path.dirname(ini_file)
            is_flatpak = ".var/app" in ini_file

            # Collect valid Profile sections first to accurately pick Install default
            profile_entries = []
            valid_profile_paths = set()
            for sec in cp.sections():
                if not sec.startswith("Profile"):
                    continue
                name = cp.get(sec, "Name", fallback="").strip()
                path = cp.get(sec, "Path", fallback="").strip()
                is_rel = cp.get(sec, "IsRelative", fallback="1").strip() == "1"
                if not name or not path:
                    continue
                full_profile_path = os.path.normpath(os.path.join(base_dir, path) if is_rel else path)
                if not os.path.isdir(full_profile_path):
                    continue
                valid_profile_paths.add(path)
                profile_entries.append((sec, name, path, full_profile_path))

            # Pick Install* default that actually resolves to an existing profile in this INI
            default_paths = set()
            for sec in cp.sections():
                if sec.startswith("Install") and cp.has_option(sec, "Default"):
                    cand_def = cp.get(sec, "Default").strip()
                    if cand_def in valid_profile_paths and "twilight" not in cand_def.lower():
                        default_paths.add(cand_def)
            if not default_paths:
                for sec in cp.sections():
                    if sec.startswith("Install") and cp.has_option(sec, "Default"):
                        cand_def = cp.get(sec, "Default").strip()
                        if cand_def in valid_profile_paths:
                            default_paths.add(cand_def)
                            break

            for sec, name, path, full_profile_path in profile_entries:
                if full_profile_path in seen_paths:
                    continue
                seen_paths.add(full_profile_path)

                if default_paths:
                    is_def = path in default_paths
                else:
                    is_def = cp.get(sec, "Default", fallback="0").strip() == "1"

                desktop_info = desktop_map.get(name)
                if desktop_info and desktop_info.get("name"):
                    dname = desktop_info["name"]
                    if dname.lower().startswith("zen browser (") and dname.endswith(")"):
                        dname = dname[len("zen browser ("):-1]
                    elif dname.lower().startswith("zen browser"):
                        dname = dname[len("zen browser"):].strip(" -:")
                    display_name = f"{dname} ({name})" if dname and dname.lower() != name.lower() else (dname or name)
                else:
                    display_name = name

                if is_flatpak:
                    display_name = f"{display_name} [Flatpak]"

                if is_def and "default" not in display_name.lower():
                    display_name = f"{display_name} - Default"

                profiles.append({
                    "key": full_profile_path,
                    "name": name,
                    "path": path,
                    "full_path": full_profile_path,
                    "ini_file": ini_file,
                    "is_default": is_def,
                    "display_name": display_name,
                    "desktop_file": desktop_info["file"] if desktop_info else None,
                    "exec_cmd": desktop_info["exec"] if desktop_info else None,
                    "is_flatpak_exec": desktop_info.get("is_flatpak", False) if desktop_info else False,
                })

        profiles.sort(key=lambda p: (not p["is_default"], not bool(p["desktop_file"]), p["display_name"].lower()))
        return profiles

    def _scan_desktop_files(self):
        """Scan desktop entries for Zen profile launchers (-P <profile>)."""
        mapping = {}
        search_dirs = [
            os.path.expanduser("~/.local/share/applications"),
            "/usr/local/share/applications",
            "/usr/share/applications",
        ]
        for sdir in search_dirs:
            if not os.path.isdir(sdir):
                continue
            for fpath in glob.glob(os.path.join(sdir, "*.desktop")):
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                    if "zen" not in content.lower():
                        continue
                    exec_cmd = None
                    app_name = None
                    in_main_entry = False
                    for raw_line in content.splitlines():
                        line = raw_line.strip()
                        if line.startswith("["):
                            in_main_entry = (line == "[Desktop Entry]")
                            continue
                        if not in_main_entry:
                            continue
                        if line.startswith("Exec=") and not exec_cmd:
                            exec_cmd = line[5:].strip()
                        elif line.startswith("Name=") and not app_name:
                            app_name = line[5:].strip()

                    if not exec_cmd:
                        continue

                    try:
                        tokens = shlex.split(exec_cmd)
                    except ValueError:
                        tokens = exec_cmd.split()

                    pname = None
                    for idx, tok in enumerate(tokens):
                        if tok in ("-P", "--profile-name") and idx + 1 < len(tokens):
                            pname = tokens[idx + 1]
                            break
                        if tok.startswith("-P") and len(tok) > 2:
                            pname = tok[2:]
                            break

                    if pname and pname not in mapping:
                        is_fp = bool(tokens and os.path.basename(tokens[0]) == "flatpak")
                        mapping[pname] = {
                            "file": fpath,
                            "name": app_name or pname,
                            "exec": exec_cmd,
                            "is_flatpak": is_fp,
                        }
                except OSError:
                    pass
        return mapping

    def load_selected_profiles(self, profiles):
        """Load selected profile keys while discarding stale profiles no longer on disk."""
        valid_by_key = {p["key"]: p for p in profiles}
        valid_by_name = {}
        for p in profiles:
            valid_by_name.setdefault(p["name"], []).append(p["key"])

        selected = set()
        if os.path.isfile(self.settings_file):
            settings = load_app_settings()
            raw_items = settings.get("selected_profiles")
            if isinstance(raw_items, list):
                for item in raw_items:
                    if item in valid_by_key:
                        selected.add(item)
                    elif item in valid_by_name:
                        # Backward compatibility for settings.json storing profile names
                        for matched_key in valid_by_name[item]:
                            selected.add(matched_key)
                return selected

        for p in profiles:
            if p["is_default"] or p["desktop_file"]:
                selected.add(p["key"])
        return selected

    def save_selected_profiles(self, selected_set, profiles=None):
        """Save selected profile identifiers, preserving human-readable names when unambiguous."""
        if profiles is None:
            save_app_setting("selected_profiles", sorted(selected_set))
            return

        name_counts = {}
        by_key = {}
        for p in profiles:
            name_counts[p["name"]] = name_counts.get(p["name"], 0) + 1
            by_key[p["key"]] = p

        serialized = []
        for key in sorted(selected_set):
            prof = by_key.get(key)
            if prof and name_counts.get(prof["name"], 0) == 1:
                serialized.append(prof["name"])
            else:
                serialized.append(key)
        save_app_setting("selected_profiles", serialized)

    def sync_profile_binaries(self):
        """Ensure isolated custom profile binaries match the main zen binary hardlink."""
        self.refresh_install_dir()
        zen_bin = os.path.join(self.install_dir, "zen")
        if not os.path.isfile(zen_bin):
            return []

        try:
            zen_stat = os.stat(zen_bin)
        except OSError:
            return []

        target_bins = set()
        # Preserve zen-bin only if already present in install_dir
        if os.path.lexists(os.path.join(self.install_dir, "zen-bin")):
            target_bins.add("zen-bin")

        desktop_dir = os.path.expanduser("~/.local/share/applications")
        norm_install = os.path.normpath(self.install_dir)
        if os.path.isdir(desktop_dir):
            for dfile in glob.glob(os.path.join(desktop_dir, "*.desktop")):
                try:
                    with open(dfile, "r", encoding="utf-8", errors="ignore") as f:
                        for raw_line in f:
                            line = raw_line.strip()
                            if not line.startswith("Exec="):
                                continue
                            cmd_str = line[5:].strip()
                            try:
                                parts = shlex.split(cmd_str)
                            except ValueError:
                                parts = cmd_str.split()
                            if not parts:
                                continue
                            exe_path = os.path.normpath(parts[0])
                            if os.path.dirname(exe_path) == norm_install:
                                tbin = os.path.basename(exe_path)
                                if tbin and tbin != "zen":
                                    target_bins.add(tbin)
                except OSError:
                    pass

        relinked = []
        for tbin in sorted(target_bins):
            tpath = os.path.join(self.install_dir, tbin)
            needs_link = False
            if not os.path.lexists(tpath):
                needs_link = True
            else:
                try:
                    tstat = os.stat(tpath)
                    if tstat.st_ino != zen_stat.st_ino or tstat.st_size != zen_stat.st_size:
                        needs_link = True
                except OSError:
                    needs_link = True

            if needs_link:
                try:
                    if os.path.lexists(tpath):
                        os.unlink(tpath)
                    os.link(zen_bin, tpath)
                    relinked.append(tbin)
                except OSError:
                    try:
                        shutil.copy2(zen_bin, tpath)
                        relinked.append(tbin)
                    except OSError:
                        pass

        self.ensure_update_policy()
        return relinked

    def ensure_update_policy(self):
        """Ensure distribution/policies.json disables internal background updates."""
        dist_dir = os.path.join(self.install_dir, "distribution")
        policy_file = os.path.join(dist_dir, "policies.json")
        try:
            os.makedirs(dist_dir, exist_ok=True)
            if not os.path.isfile(policy_file):
                with open(policy_file, "w", encoding="utf-8") as f:
                    json.dump({"policies": {"DisableAppUpdate": True}}, f, indent=2)
            else:
                with open(policy_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if not data.get("policies", {}).get("DisableAppUpdate"):
                    data.setdefault("policies", {})["DisableAppUpdate"] = True
                    with open(policy_file, "w", encoding="utf-8") as f:
                        json.dump(data, f, indent=2)
        except (OSError, json.JSONDecodeError, ValueError):
            pass


class ZenTimerManager:
    """Manages the user-level systemd update checker timer and service."""

    def __init__(self):
        self.systemd_dir = os.path.expanduser("~/.config/systemd/user")
        self.service_path = os.path.join(self.systemd_dir, "zen-update-check.service")
        self.timer_path = os.path.join(self.systemd_dir, "zen-update-check.timer")
        self.has_systemctl = bool(shutil.which("systemctl"))

    def is_available(self):
        return self.has_systemctl

    def get_status(self):
        """Return dict with available, installed, active, enabled, interval, and next_run."""
        res = {
            "available": self.has_systemctl,
            "installed": os.path.isfile(self.timer_path),
            "active": False,
            "enabled": False,
            "interval": DEFAULT_TIMER_INTERVAL,
            "next_run": "Unknown",
        }
        if not self.has_systemctl:
            return res

        if os.path.isfile(self.timer_path):
            try:
                with open(self.timer_path, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.strip().startswith("OnUnitActiveSec="):
                            val = line.strip().split("=", 1)[1].strip()
                            if val:
                                res["interval"] = val
                            break
            except OSError:
                pass

        try:
            proc = subprocess.run(
                ["systemctl", "--user", "is-active", "zen-update-check.timer"],
                check=False,
                capture_output=True,
                text=True,
                timeout=3,
            )
            res["active"] = (proc.stdout.strip() == "active")
        except (OSError, subprocess.SubprocessError):
            res["active"] = False

        try:
            proc = subprocess.run(
                ["systemctl", "--user", "is-enabled", "zen-update-check.timer"],
                check=False,
                capture_output=True,
                text=True,
                timeout=3,
            )
            res["enabled"] = (proc.stdout.strip() == "enabled")
        except (OSError, subprocess.SubprocessError):
            res["enabled"] = False

        try:
            env = os.environ.copy()
            env["LC_ALL"] = "C"
            proc = subprocess.run(
                ["systemctl", "--user", "list-timers", "zen-update-check.timer", "--no-legend", "--full"],
                check=False,
                capture_output=True,
                text=True,
                env=env,
                timeout=3,
            )
            out = proc.stdout.strip()
            # Extract strictly the LEFT column between NEXT timestamp and LAST timestamp/n/a
            m = re.match(
                r'^(?:[A-Za-z]{3}\s+\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\s+\S+)\s+(.+?)\s+'
                r'(?:[A-Za-z]{3}\s+\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\s+\S+|n/a|-)\s+',
                out,
            )
            if m:
                left_val = m.group(1).strip()
                if left_val and left_val not in ("n/a", "-"):
                    res["next_run"] = left_val
        except (OSError, subprocess.SubprocessError):
            pass

        return res

    def _resolve_check_script(self):
        return find_helper_script("check_zen_update.sh")

    def ensure_service_file(self):
        """Create or repair the systemd service file if missing or pointing to a nonexistent script."""
        os.makedirs(self.systemd_dir, exist_ok=True)
        check_script = self._resolve_check_script()
        needs_write = not os.path.isfile(self.service_path)
        if not needs_write:
            try:
                with open(self.service_path, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.strip().startswith("ExecStart="):
                            exe_val = line.strip().split("=", 1)[1].strip()
                            expanded = exe_val.replace("%h", os.path.expanduser("~"))
                            if not os.path.isfile(expanded):
                                needs_write = True
                            break
            except OSError:
                needs_write = True

        if needs_write:
            home_dir = os.path.expanduser("~")
            exec_path = check_script.replace(home_dir, "%h", 1) if check_script.startswith(home_dir) else check_script
            content = (
                "[Unit]\n"
                "Description=Check Zen Browser for Updates\n"
                "After=graphical-session.target\n\n"
                "[Service]\n"
                "Type=oneshot\n"
                f"ExecStart={exec_path}\n"
            )
            with open(self.service_path, "w", encoding="utf-8") as f:
                f.write(content)

    def write_timer_file(self, interval=DEFAULT_TIMER_INTERVAL):
        """Write the timer unit file with the chosen interval."""
        os.makedirs(self.systemd_dir, exist_ok=True)
        content = (
            "[Unit]\n"
            f"Description=Check Zen Browser for Updates every {interval}\n\n"
            "[Timer]\n"
            "OnStartupSec=5min\n"
            f"OnUnitActiveSec={interval}\n"
            "Persistent=true\n\n"
            "[Install]\n"
            "WantedBy=timers.target\n"
        )
        with open(self.timer_path, "w", encoding="utf-8") as f:
            f.write(content)

    def set_timer(self, enabled=True, interval=DEFAULT_TIMER_INTERVAL):
        """Configure and start/stop the systemd user timer."""
        if not self.has_systemctl:
            return False, "systemctl is not available on this system."

        try:
            if enabled:
                self.ensure_service_file()
                self.write_timer_file(interval)
                subprocess.run(["systemctl", "--user", "daemon-reload"], check=True, timeout=5)
                subprocess.run(["systemctl", "--user", "enable", "--now", "zen-update-check.timer"], check=True, timeout=5)
                return True, f"Timer enabled: checking every {interval}."
            subprocess.run(["systemctl", "--user", "disable", "--now", "zen-update-check.timer"], check=True, timeout=5)
            return True, "Timer disabled."
        except (OSError, subprocess.SubprocessError) as e:
            return False, str(e)


def format_iso_date(iso_str):
    """Format an ISO-8601 timestamp string cleanly for display."""
    if not iso_str:
        return "Unknown"
    try:
        clean_str = iso_str.replace("Z", "+00:00")
        dt = datetime.fromisoformat(clean_str)
        return dt.strftime("%b %d, %Y (%H:%M UTC)")
    except ValueError:
        return iso_str.split("T")[0] if "T" in iso_str else iso_str


def format_build_id(build_id):
    """Format a Mozilla BuildID (YYYYMMDD...) into a readable date."""
    if not build_id or len(build_id) < 8:
        return "Unknown"
    try:
        dt = datetime.strptime(build_id[:8], "%Y%m%d")
        return dt.strftime("%b %d, %Y")
    except ValueError:
        return build_id


class StartupStatusWorker(QThread):
    """Background worker to query systemd timer state without blocking UI startup."""
    finished = pyqtSignal(dict)

    def run(self):
        timer_mgr = ZenTimerManager()
        self.finished.emit(timer_mgr.get_status())


class CheckVersionWorker(QThread):
    """Background worker to detect Zen installation and fetch latest GitHub release info."""
    finished = pyqtSignal(dict)

    def run(self):
        install_info = detect_zen_installation(check_flatpak=True)
        result = {
            "current_version": "Unknown",
            "current_date": "Unknown",
            "latest_version": "Unknown",
            "latest_date": "Unknown",
            "release_url": "",
            "release_notes": "",
            "update_available": False,
            "install_info": install_info,
            "error": None,
        }

        # 1. Read Current Version and BuildID
        build_id = None
        if install_info["type"] == "flatpak":
            result["current_version"] = install_info.get("flatpak_ver", "Flatpak")
        elif install_info["ini"] and os.path.isfile(install_info["ini"]):
            try:
                with open(install_info["ini"], "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("Version="):
                            result["current_version"] = line.split("=", 1)[1].strip()
                        elif line.startswith("BuildID="):
                            build_id = line.split("=", 1)[1].strip()
            except OSError as e:
                result["error"] = f"Failed to read application.ini: {e}"

        if build_id:
            result["current_date"] = format_build_id(build_id)

        # 2. Fetch Latest Version (redirect first or API + fallback)
        headers = {"User-Agent": f"Zen-Browser-Updater-GUI/{APP_VERSION}"}
        latest_tag = None
        latest_published_iso = None
        fallback_date_str = None

        try:
            req = urllib.request.Request(
                "https://api.github.com/repos/zen-browser/desktop/releases/latest",
                headers=headers,
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                latest_tag = data.get("tag_name")
                latest_published_iso = data.get("published_at")
                result["release_url"] = data.get("html_url", "")
                result["release_notes"] = (data.get("body") or "").strip()
        except (urllib.error.URLError, json.JSONDecodeError, OSError, ValueError):
            # Fallback 1: rate-limit-free GitHub redirect
            try:
                tag, final_url = fetch_github_redirect_tag("zen-browser/desktop", timeout=10)
                if tag:
                    latest_tag = tag
                    result["release_url"] = final_url
            except (urllib.error.URLError, OSError):
                pass

            # Fallback 2: Mozilla/Zen update.xml
            if not latest_tag:
                try:
                    arch_token = get_update_xml_arch()
                    req_xml = urllib.request.Request(
                        f"https://updates.zen-browser.app/updates/browser/{arch_token}/release/update.xml",
                        headers=headers,
                    )
                    with urllib.request.urlopen(req_xml, timeout=10) as resp_xml:
                        xml_content = resp_xml.read().decode("utf-8", errors="replace")
                        match_ver = re.search(r'displayVersion="([^"]+)"', xml_content)
                        if match_ver:
                            latest_tag = match_ver.group(1)
                        match_bid = re.search(r'buildID="([^"]+)"', xml_content)
                        if match_bid:
                            fallback_date_str = format_build_id(match_bid.group(1))
                except (urllib.error.URLError, OSError) as e_xml:
                    result["error"] = f"Network error: {e_xml}"

        if latest_tag:
            result["latest_version"] = latest_tag
            if not result["release_url"]:
                result["release_url"] = f"https://github.com/zen-browser/desktop/releases/tag/{latest_tag}"
            if latest_published_iso:
                result["latest_date"] = format_iso_date(latest_published_iso)
            elif fallback_date_str:
                result["latest_date"] = fallback_date_str
            else:
                result["latest_date"] = "Unknown"

            if result["current_version"] == latest_tag and result["latest_date"] != "Unknown":
                result["current_date"] = result["latest_date"]
            elif (
                result["current_version"] != "Unknown"
                and result["current_version"] != latest_tag
                and result["current_date"] == "Unknown"
            ):
                try:
                    cur_req = urllib.request.Request(
                        f"https://api.github.com/repos/zen-browser/desktop/releases/tags/{result['current_version']}",
                        headers=headers,
                    )
                    with urllib.request.urlopen(cur_req, timeout=6) as cur_resp:
                        cur_data = json.loads(cur_resp.read().decode("utf-8"))
                        if cur_data.get("published_at"):
                            result["current_date"] = format_iso_date(cur_data.get("published_at"))
                except (urllib.error.URLError, json.JSONDecodeError, OSError, ValueError):
                    pass

            if result["current_version"] != "Unknown":
                result["update_available"] = is_newer_zen_version(latest_tag, result["current_version"])
        else:
            if not result["error"]:
                result["error"] = "Unable to determine latest version."

        self.finished.emit(result)


class CheckAppReleaseWorker(QThread):
    """Background worker to check GitHub Releases for Zen Updater updates."""
    finished = pyqtSignal(dict)

    def run(self):
        result = {
            "has_update": False,
            "latest_version": "Unknown",
            "release_date": "Unknown",
            "release_url": "",
            "tarball_url": "",
            "body": "",
            "error": None,
        }
        url = f"https://api.github.com/repos/{APP_REPO}/releases/latest"
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": f"ZenUpdater/{APP_VERSION}",
                "Accept": "application/vnd.github.v3+json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                latest_tag = data.get("tag_name", "").strip()
                result["latest_version"] = latest_tag
                result["release_url"] = data.get("html_url", "")
                result["tarball_url"] = data.get("tarball_url", "")
                result["body"] = data.get("body", "")
                pub_date = data.get("published_at", "")
                result["release_date"] = format_iso_date(pub_date) if pub_date else "Unknown"
                if latest_tag and is_newer_app_version(latest_tag, APP_VERSION):
                    result["has_update"] = True
        except (urllib.error.URLError, json.JSONDecodeError, OSError, ValueError) as e:
            # Fallback to rate-limit-free GitHub redirect
            try:
                tag, final_url = fetch_github_redirect_tag(APP_REPO, timeout=6)
                if tag:
                    result["latest_version"] = tag
                    result["release_url"] = final_url
                    result["has_update"] = is_newer_app_version(tag, APP_VERSION)
                else:
                    result["error"] = f"HTTP {e.code}: {e.reason}" if isinstance(e, urllib.error.HTTPError) else str(e)
            except (urllib.error.URLError, OSError):
                result["error"] = f"HTTP {e.code}: {e.reason}" if isinstance(e, urllib.error.HTTPError) else str(e)

        self.finished.emit(result)


class ApplyAppUpdateWorker(QThread):
    """Background worker to download and apply a Zen Updater self-update."""
    progress = pyqtSignal(str)
    finished = pyqtSignal(bool, str)

    def __init__(self, target_version):
        super().__init__()
        self.target_version = target_version

    def run(self):
        try:
            self.progress.emit(f"Downloading Zen Updater {self.target_version}...")

            git_dir = os.path.join(SCRIPT_DIR, ".git")
            if os.path.isdir(git_dir):
                self.progress.emit("Updating via git repository...")
                fetch_res = subprocess.run(
                    ["git", "fetch", "--tags", "origin"],
                    cwd=SCRIPT_DIR,
                    check=False,
                    capture_output=True,
                    text=True,
                )
                if fetch_res.returncode != 0:
                    raise RuntimeError(f"git fetch failed: {fetch_res.stderr.strip() or fetch_res.stdout.strip()}")

                # Fast-forward main when on main, otherwise verify requested release tag exists
                branch_res = subprocess.run(
                    ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                    cwd=SCRIPT_DIR,
                    check=False,
                    capture_output=True,
                    text=True,
                )
                current_branch = branch_res.stdout.strip()
                if current_branch == "main":
                    pull_res = subprocess.run(
                        ["git", "pull", "--ff-only", "origin", "main"],
                        cwd=SCRIPT_DIR,
                        check=False,
                        capture_output=True,
                        text=True,
                    )
                    if pull_res.returncode != 0:
                        chk_res = subprocess.run(
                            ["git", "checkout", self.target_version],
                            cwd=SCRIPT_DIR,
                            check=False,
                            capture_output=True,
                            text=True,
                        )
                        if chk_res.returncode != 0:
                            raise RuntimeError(
                                f"Unable to update git working tree: {pull_res.stderr.strip() or chk_res.stderr.strip()}"
                            )
                else:
                    chk_res = subprocess.run(
                        ["git", "checkout", self.target_version],
                        cwd=SCRIPT_DIR,
                        check=False,
                        capture_output=True,
                        text=True,
                    )
                    if chk_res.returncode != 0:
                        raise RuntimeError(f"git checkout failed: {chk_res.stderr.strip() or chk_res.stdout.strip()}")

                inst_sh = os.path.join(SCRIPT_DIR, "install.sh")
                if os.path.isfile(inst_sh):
                    self.progress.emit("Running installer upgrade...")
                    subprocess.run(["bash", inst_sh, "--upgrade"], cwd=SCRIPT_DIR, check=True)
            else:
                download_url = f"https://github.com/{APP_REPO}/archive/refs/tags/{self.target_version}.tar.gz"
                req = urllib.request.Request(
                    download_url,
                    headers={"User-Agent": f"ZenUpdater/{APP_VERSION}"},
                )
                with tempfile.TemporaryDirectory() as tmp_dir:
                    tar_path = os.path.join(tmp_dir, "release.tar.gz")
                    with urllib.request.urlopen(req, timeout=20) as resp, open(tar_path, "wb") as out_f:
                        shutil.copyfileobj(resp, out_f)

                    self.progress.emit("Extracting release files...")
                    with tarfile.open(tar_path, "r:gz") as tar:
                        tar.extractall(path=tmp_dir, filter="data")

                    extracted_root = None
                    for entry in os.listdir(tmp_dir):
                        full_p = os.path.join(tmp_dir, entry)
                        if os.path.isdir(full_p) and entry.startswith("Zen.updater.gui"):
                            extracted_root = full_p
                            break
                    if not extracted_root:
                        for entry in os.listdir(tmp_dir):
                            full_p = os.path.join(tmp_dir, entry)
                            if os.path.isdir(full_p) and entry != "__pycache__":
                                extracted_root = full_p
                                break

                    if not extracted_root:
                        raise RuntimeError("Could not locate extracted release archive directory.")

                    inst_sh = os.path.join(extracted_root, "install.sh")
                    if os.path.isfile(inst_sh):
                        self.progress.emit("Running installer upgrade...")
                        subprocess.run(["bash", inst_sh, "--upgrade"], cwd=extracted_root, check=True)
                    else:
                        bin_dir = os.path.expanduser("~/.local/bin")
                        os.makedirs(bin_dir, exist_ok=True)
                        for fname in ["zen_updater_gui.py", "update_zen.sh", "check_zen_update.sh", "zen_backup.tarignore"]:
                            src = os.path.join(extracted_root, fname)
                            if os.path.isfile(src):
                                dst = os.path.join(bin_dir, fname)
                                shutil.copy2(src, dst)
                                os.chmod(dst, 0o755)

            target_py = os.path.expanduser("~/.local/bin/zen_updater_gui.py")
            if os.path.isfile(target_py):
                comp_res = subprocess.run(
                    [sys.executable, "-m", "py_compile", target_py],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                if comp_res.returncode != 0:
                    raise RuntimeError(f"Syntax validation failed: {comp_res.stderr}")

            self.finished.emit(True, f"Successfully updated Zen Updater to {self.target_version}!")
        except (OSError, subprocess.SubprocessError, urllib.error.URLError, tarfile.TarError, RuntimeError) as e:
            self.finished.emit(False, str(e))


class ZenUpdaterWindow(QMainWindow):
    """Main frameless Qt6 window for Zen Browser Updater."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Zen Browser Updater {APP_VERSION}")
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMinimumSize(540, 640)
        self.resize(560, 665)
        self._chrome = WindowChromeHelper(self)
        self.setMouseTracking(True)
        self.setStyleSheet(APP_QSS + f"""
            QMainWindow {{
                background: transparent;
            }}
            QFrame#windowFrame {{
                background-color: {THEME["bg"]};
                border: 1px solid {THEME["border_strong"]};
                border-radius: 16px;
            }}
        """)

        if ICON_PATH and os.path.isfile(ICON_PATH):
            self.setWindowIcon(QIcon(ICON_PATH))
        else:
            theme_icon = QIcon.fromTheme("zen-browser")
            if not theme_icon.isNull():
                self.setWindowIcon(theme_icon)

        self.profile_mgr = ZenProfileManager()
        self.profiles = self.profile_mgr.get_profiles()
        self.selected_profiles = self.profile_mgr.load_selected_profiles(self.profiles)
        self.profile_mgr.sync_profile_binaries()

        self.timer_mgr = ZenTimerManager()
        self.timer_status = {
            "available": self.timer_mgr.is_available(),
            "installed": os.path.isfile(self.timer_mgr.timer_path),
            "active": False,
            "enabled": False,
            "interval": DEFAULT_TIMER_INTERVAL,
            "next_run": "Checking...",
        }

        self.install_info = {"type": "none", "path": "", "ini": "", "description": "Detecting..."}
        self.zen_update_info = {}
        self.check_worker = None
        self.startup_timer_worker = None
        self.test_notify_process = None
        self.process = None
        self.active_process_mode = "update"
        self.update_available = False
        self._banner_actionable = False
        self._progress_in_extraction = False
        self._auto_launch_pending = False
        self._closing_after_launch = False

        self.app_check_worker = None
        self.app_apply_worker = None
        self.app_update_info = {}
        self._help_popover = None

        dismiss_zen_notification()
        self.setup_ui()

        QTimer.singleShot(80, self.start_startup_timer_query)
        QTimer.singleShot(150, self.start_check)
        if self.load_auto_check_app_setting():
            QTimer.singleShot(800, lambda: self.start_app_update_check(silent=True))

    def setup_ui(self):
        """Construct the compact warm-minimal frameless tabbed interface."""
        root = QFrame()
        root.setObjectName("windowFrame")
        root.setMouseTracking(True)
        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(20, 14, 16, 14)
        main_layout.setSpacing(12)

        # 1. Integrated Draggable Header (no system title bar)
        self._header_bar = QWidget()
        self._header_bar.setMouseTracking(True)
        self._header_bar.setStyleSheet("background: transparent;")
        header_layout = QHBoxLayout(self._header_bar)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(10)

        icon_label = QLabel()
        pix = None
        if ICON_PATH and os.path.isfile(ICON_PATH):
            pix = QPixmap(ICON_PATH)
        else:
            theme_icon = QIcon.fromTheme("zen-browser")
            if not theme_icon.isNull():
                pix = theme_icon.pixmap(38, 38)
        if pix and not pix.isNull():
            icon_label.setPixmap(
                pix.scaled(38, 38, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            )
        icon_label.setFixedSize(38, 38)
        header_layout.addWidget(icon_label)

        title_vbox = QVBoxLayout()
        title_vbox.setSpacing(2)
        title_row = QHBoxLayout()
        title_row.setSpacing(8)

        title_label = QLabel("Zen Browser Updater")
        title_font = QFont()
        title_font.setPointSize(13)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setStyleSheet(f"color: {THEME['text_bright']}; font-size: 15px; font-weight: 700;")

        ver_label = QLabel(APP_VERSION)
        ver_label.setStyleSheet(
            "color: #8f8d88; font-size: 10px; background-color: #232328; "
            "border-radius: 4px; padding: 1px 6px;"
        )

        title_row.addWidget(title_label)
        title_row.addWidget(ver_label)
        title_row.addStretch()
        title_vbox.addLayout(title_row)

        self.lbl_header_subtitle = QLabel("Detecting installation...")
        self.lbl_header_subtitle.setStyleSheet("color: #96938d; font-size: 11px;")
        title_vbox.addWidget(self.lbl_header_subtitle)
        header_layout.addLayout(title_vbox, 1)

        self.badge_app_update = QPushButton("Update Available")
        self.badge_app_update.setCursor(Qt.CursorShape.PointingHandCursor)
        self.badge_app_update.setToolTip("A new release of Zen Updater is available. Click to view.")
        self.badge_app_update.setStyleSheet(f"""
            QPushButton {{
                background-color: {THEME["green_soft_bg"]};
                color: {THEME["green_soft_fg"]};
                border: 1px solid {THEME["green_soft_border"]};
                border-radius: 10px;
                font-size: 10px;
                font-weight: 700;
                padding: 3px 9px;
            }}
            QPushButton:hover {{
                background-color: #22663a;
                color: #ffffff;
                border-color: #34d399;
            }}
        """)
        self.badge_app_update.setVisible(False)
        self.badge_app_update.clicked.connect(self.on_app_update_badge_clicked)
        header_layout.addWidget(self.badge_app_update, alignment=Qt.AlignmentFlag.AlignVCenter)

        self.btn_zen_github = QPushButton()
        self.btn_zen_github.setObjectName("iconBtn")
        self.btn_zen_github.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_zen_github.setToolTip("Open Zen Browser release on GitHub")
        self.btn_zen_github.setIcon(get_github_icon())
        self.btn_zen_github.setIconSize(QSize(15, 15))
        self.btn_zen_github.setFixedSize(30, 30)
        self.btn_zen_github.clicked.connect(self.open_zen_github_release)
        header_layout.addWidget(self.btn_zen_github, alignment=Qt.AlignmentFlag.AlignVCenter)

        win_sep = QFrame()
        win_sep.setFixedSize(1, 18)
        win_sep.setStyleSheet("background-color: #2f2f35; border: none;")
        header_layout.addWidget(win_sep, alignment=Qt.AlignmentFlag.AlignVCenter)

        self.btn_win_min = make_window_ctrl_btn("—", "Minimize")
        self.btn_win_min.clicked.connect(self.showMinimized)
        header_layout.addWidget(self.btn_win_min, alignment=Qt.AlignmentFlag.AlignVCenter)

        self.btn_win_close = make_window_ctrl_btn("×", "Close", is_close=True)
        self.btn_win_close.clicked.connect(self.close)
        header_layout.addWidget(self.btn_win_close, alignment=Qt.AlignmentFlag.AlignVCenter)

        main_layout.addWidget(self._header_bar)

        # 2. Segmented Tab Bar
        tab_bar = QFrame()
        tab_bar.setObjectName("tabBar")
        tab_layout = QHBoxLayout(tab_bar)
        tab_layout.setContentsMargins(4, 4, 4, 4)
        tab_layout.setSpacing(4)

        self.tab_group = QButtonGroup(self)
        self.tab_group.setExclusive(True)
        self.tab_buttons = []
        for idx, label in enumerate(("Overview", "Profiles", "Schedule", "Logs")):
            btn = QPushButton(label)
            btn.setObjectName("tabBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            if idx == 0:
                btn.setChecked(True)
            self.tab_group.addButton(btn, idx)
            self.tab_buttons.append(btn)
            tab_layout.addWidget(btn)
        self.tab_group.idClicked.connect(self.switch_tab)
        main_layout.addWidget(tab_bar)

        # 3. Stacked Pages
        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_overview_page())
        self.pages.addWidget(self._build_profiles_page())
        self.pages.addWidget(self._build_schedule_page())
        self.pages.addWidget(self._build_logs_page())
        main_layout.addWidget(self.pages, 1)

        # 4. Subtle Footer Status Line
        footer = QHBoxLayout()
        footer.setSpacing(7)
        footer.setContentsMargins(2, 0, 2, 0)

        self.footer_dot = StatusDot(THEME["text_dim"], 7)
        footer.addWidget(self.footer_dot, alignment=Qt.AlignmentFlag.AlignVCenter)

        self.lbl_footer_status = QLabel("Background check: checking status...")
        self.lbl_footer_status.setStyleSheet("font-size: 10px; color: #8f8d88;")
        footer.addWidget(self.lbl_footer_status)
        footer.addStretch()

        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.setObjectName("linkBtn")
        self.btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh.setToolTip("Re-check installed and latest Zen Browser versions")
        self.btn_refresh.clicked.connect(self.start_check)
        footer.addWidget(self.btn_refresh)

        main_layout.addLayout(footer)
        self.setCentralWidget(root)

        # Hidden legacy state flags kept for safe compatibility
        self.profiles_expanded = False
        self.timer_expanded = False
        self.app_update_expanded = False

        self._update_header_subtitle()
        self._update_backup_summary()
        self.apply_timer_status_to_ui(self.timer_status)

    def _build_overview_page(self):
        """Build the primary Overview tab."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # Hero Update Card
        hero = QFrame()
        hero.setObjectName("surface")
        hero.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        hl = QVBoxLayout(hero)
        hl.setContentsMargins(18, 15, 18, 16)
        hl.setSpacing(12)

        pill_bar = QWidget()
        pill_bar.setFixedHeight(28)
        pill_bar.setStyleSheet("background: transparent;")
        pill_row = QHBoxLayout(pill_bar)
        pill_row.setContentsMargins(0, 0, 0, 0)
        pill_row.setSpacing(8)
        self.status_banner = QLabel("CHECKING...")
        self.status_banner.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_banner.setWordWrap(False)
        self._set_banner_state("CHECKING...", "checking")
        self.status_banner.mousePressEvent = self.on_banner_clicked
        pill_row.addWidget(self.status_banner, alignment=Qt.AlignmentFlag.AlignVCenter)
        pill_row.addStretch()

        self.btn_zen_notes = QPushButton("Release Notes")
        self.btn_zen_notes.setObjectName("chipBtn")
        self.btn_zen_notes.setFixedHeight(26)
        self.btn_zen_notes.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_zen_notes.setToolTip("Open Zen Browser release notes in a reader window")
        notes_sp = self.btn_zen_notes.sizePolicy()
        notes_sp.setRetainSizeWhenHidden(True)
        self.btn_zen_notes.setSizePolicy(notes_sp)
        self.btn_zen_notes.setVisible(False)
        self.btn_zen_notes.clicked.connect(self.show_zen_release_notes)
        pill_row.addWidget(self.btn_zen_notes, alignment=Qt.AlignmentFlag.AlignVCenter)
        hl.addWidget(pill_bar)

        # Version Delta Row: Current -> Latest
        vrow = QHBoxLayout()
        vrow.setSpacing(16)

        cur_box = QVBoxLayout()
        cur_box.setSpacing(4)
        lbl_cur_title = QLabel("Current")
        lbl_cur_title.setMinimumHeight(16)
        lbl_cur_title.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        lbl_cur_title.setStyleSheet("font-size: 10px; color: #8f8d88; border: none; background: transparent;")
        self.lbl_cur_ver = QLabel("Detecting...")
        self.lbl_cur_ver.setMinimumHeight(30)
        self.lbl_cur_ver.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.lbl_cur_ver.setStyleSheet("font-size: 20px; font-weight: 600; color: #b8b5ae; border: none; background: transparent;")
        self.lbl_cur_date = QLabel("Detecting...")
        self.lbl_cur_date.setMinimumHeight(16)
        self.lbl_cur_date.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.lbl_cur_date.setStyleSheet("font-size: 10px; color: #75736e; border: none; background: transparent;")
        cur_box.addWidget(lbl_cur_title)
        cur_box.addWidget(self.lbl_cur_ver)
        cur_box.addWidget(self.lbl_cur_date)

        self.lbl_ver_arrow = QLabel("→")
        self.lbl_ver_arrow.setStyleSheet(
            f"font-size: 20px; font-weight: 700; color: {THEME['accent']}; border: none; background: transparent;"
        )

        lat_box = QVBoxLayout()
        lat_box.setSpacing(4)
        self.lbl_lat_title = QLabel("Latest")
        self.lbl_lat_title.setMinimumHeight(16)
        self.lbl_lat_title.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.lbl_lat_title.setStyleSheet(
            f"font-size: 10px; color: {THEME['accent_soft_fg']}; border: none; background: transparent;"
        )
        self.lbl_lat_ver = QLabel("Checking...")
        self.lbl_lat_ver.setMinimumHeight(34)
        self.lbl_lat_ver.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.lbl_lat_ver.setStyleSheet("font-size: 24px; font-weight: 700; color: #ffffff; border: none; background: transparent;")
        self.lbl_lat_date = QLabel("Checking online...")
        self.lbl_lat_date.setMinimumHeight(16)
        self.lbl_lat_date.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.lbl_lat_date.setStyleSheet("font-size: 10px; color: #a8a49c; border: none; background: transparent;")
        lat_box.addWidget(self.lbl_lat_title)
        lat_box.addWidget(self.lbl_lat_ver)
        lat_box.addWidget(self.lbl_lat_date)

        vrow.addLayout(cur_box)
        vrow.addWidget(self.lbl_ver_arrow, alignment=Qt.AlignmentFlag.AlignVCenter)
        vrow.addLayout(lat_box)
        vrow.addStretch()
        hl.addLayout(vrow)

        # Optional contextual detail line (shown for errors, flatpak, system packages, etc.)
        self.lbl_banner_detail = QLabel("")
        self.lbl_banner_detail.setWordWrap(True)
        self.lbl_banner_detail.setStyleSheet("font-size: 11px; color: #b8b5ae; border: none; background: transparent;")
        self.lbl_banner_detail.setVisible(False)
        hl.addWidget(self.lbl_banner_detail)

        # Primary Action Buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.btn_run = QPushButton("Checking...")
        self.btn_run.setMinimumHeight(40)
        self.btn_run.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_run.setEnabled(False)
        self.btn_run.setStyleSheet(GREEN_BTN_QSS)
        self.btn_run.clicked.connect(self.run_update)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setMinimumHeight(40)
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.setStyleSheet(RED_OUTLINE_BTN_QSS)
        self.btn_cancel.setVisible(False)
        self.btn_cancel.clicked.connect(self.cancel_active_process)

        self.btn_launch = QPushButton("Launch Zen")
        self.btn_launch.setMinimumHeight(40)
        self.btn_launch.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_launch.clicked.connect(self.launch_zen)
        self.set_launch_button_highlighted(False)

        btn_row.addWidget(self.btn_run, 1)
        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_launch)
        hl.addLayout(btn_row)

        # Inline Progress Bar (shown during updates / standalone backups)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setVisible(False)
        hl.addWidget(self.progress_bar)

        layout.addWidget(hero)

        # Preferences Card
        prefs = QFrame()
        prefs.setObjectName("surface")
        pl = QVBoxLayout(prefs)
        pl.setContentsMargins(18, 14, 18, 14)
        pl.setSpacing(10)

        lbl_prefs = QLabel("PREFERENCES")
        lbl_prefs.setStyleSheet("font-size: 9px; font-weight: 700; color: #8f8d88; letter-spacing: 0.7px; border: none; background: transparent;")
        pl.addWidget(lbl_prefs)

        self.chk_backup = ToggleSwitch(checked=True)
        self.btn_backup_help = QPushButton("?")
        self.btn_backup_help.setFixedSize(16, 16)
        self.btn_backup_help.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_backup_help.setStyleSheet(SMALL_HELP_BTN_QSS)
        self.btn_backup_help.clicked.connect(self.show_backup_info)
        pl.addLayout(
            self._make_switch_row(
                "Backup profiles before updating",
                "Recommended snapshot in ~/.zen-backups",
                self.chk_backup,
                extra_widget=self.btn_backup_help,
            )
        )

        self.chk_launch_after_update = ToggleSwitch(checked=self.load_launch_after_update_setting())
        self.chk_launch_after_update.setToolTip(
            "Automatically launch selected Zen profiles once an update or installation completes"
        )
        self.chk_launch_after_update.toggled.connect(self.on_launch_after_update_toggled)
        pl.addLayout(
            self._make_switch_row(
                "Auto-launch profiles after update",
                "Opens selected profiles once verified",
                self.chk_launch_after_update,
            )
        )

        self.chk_close_after_launch = ToggleSwitch(checked=self.load_close_after_launch_setting())
        self.chk_close_after_launch.setToolTip("Automatically close Zen Updater after launching selected profiles")
        self.chk_close_after_launch.toggled.connect(self.on_close_after_launch_toggled)
        pl.addLayout(
            self._make_switch_row(
                "Close updater after launch",
                "Quietly dismisses window after browser starts",
                self.chk_close_after_launch,
            )
        )

        layout.addWidget(prefs)

        # Profile Backups Card
        backups_card = QFrame()
        backups_card.setObjectName("surface")
        bl = QHBoxLayout(backups_card)
        bl.setContentsMargins(18, 13, 16, 13)
        bl.setSpacing(10)

        b_info = QVBoxLayout()
        b_info.setSpacing(2)
        b_title = QLabel("Profile Backups")
        b_title.setStyleSheet("font-size: 12px; font-weight: 600; color: #f0eee9; border: none; background: transparent;")
        self.lbl_backup_summary = QLabel("Checking ~/.zen-backups...")
        self.lbl_backup_summary.setStyleSheet("font-size: 10px; color: #8f8d88; border: none; background: transparent;")
        b_info.addWidget(b_title)
        b_info.addWidget(self.lbl_backup_summary)
        bl.addLayout(b_info, 1)

        self.btn_backup_now = QPushButton("Backup Now")
        self.btn_backup_now.setObjectName("chipBtn")
        self.btn_backup_now.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_backup_now.setToolTip("Create a profile snapshot in ~/.zen-backups without reinstalling")
        self.btn_backup_now.clicked.connect(self.run_backup_only)

        self.btn_open_backups = QPushButton("Folder")
        self.btn_open_backups.setObjectName("chipBtn")
        self.btn_open_backups.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_backups.setToolTip("Open ~/.zen-backups folder")
        self.btn_open_backups.clicked.connect(self.open_backups_folder)

        bl.addWidget(self.btn_backup_now)
        bl.addWidget(self.btn_open_backups)
        layout.addWidget(backups_card)

        layout.addStretch()
        return page

    def _build_profiles_page(self):
        """Build the Profiles tab for selecting launch profiles."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        card = QFrame()
        card.setObjectName("surface")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(18, 15, 18, 15)
        cl.setSpacing(12)

        hdr = QHBoxLayout()
        hdr.setSpacing(8)
        lbl_hdr = QLabel("LAUNCH PROFILES")
        lbl_hdr.setStyleSheet("font-size: 9px; font-weight: 700; color: #8f8d88; letter-spacing: 0.7px; border: none; background: transparent;")
        hdr.addWidget(lbl_hdr)

        self.btn_profile_help = QPushButton("?")
        self.btn_profile_help.setFixedSize(16, 16)
        self.btn_profile_help.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_profile_help.setToolTip("Click for Profile Migration & Default Setup guide")
        self.btn_profile_help.setStyleSheet(SMALL_HELP_BTN_QSS)
        self.btn_profile_help.clicked.connect(self.show_profile_help)
        hdr.addWidget(self.btn_profile_help)

        hdr.addStretch()

        self.btn_migration_badge = QPushButton("Migration Guide")
        self.btn_migration_badge.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_migration_badge.setToolTip("Click to view instructions on migrating existing profiles to this installation")
        self.btn_migration_badge.setStyleSheet(f"""
            QPushButton {{
                background-color: {THEME["red_soft_bg"]};
                color: {THEME["red_soft_fg"]};
                border: 1px solid {THEME["red_soft_border"]};
                border-radius: 10px;
                font-size: 10px;
                font-weight: 700;
                padding: 2px 9px;
            }}
            QPushButton:hover {{
                background-color: #991b1b;
                color: #ffffff;
            }}
        """)
        self.btn_migration_badge.clicked.connect(self.show_migration_dialog)
        self.btn_migration_badge.setVisible(False)
        hdr.addWidget(self.btn_migration_badge)
        cl.addLayout(hdr)

        lbl_sub = QLabel("Selected profiles launch together (staggered 250ms) when clicking Launch Zen or after auto-launch.")
        lbl_sub.setWordWrap(True)
        lbl_sub.setStyleSheet("font-size: 11px; color: #8f8d88; border: none; background: transparent;")
        cl.addWidget(lbl_sub)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        list_container = QWidget()
        list_container.setStyleSheet("background: transparent;")
        self.profile_checkboxes = {}
        self.profile_grid_layout = QVBoxLayout(list_container)
        self.profile_grid_layout.setContentsMargins(0, 0, 4, 0)
        self.profile_grid_layout.setSpacing(8)
        scroll.setWidget(list_container)
        cl.addWidget(scroll, 1)

        self._rebuild_profile_grid()

        foot = QHBoxLayout()
        self.lbl_profiles_count = QLabel("")
        self.lbl_profiles_count.setStyleSheet("font-size: 11px; color: #8f8d88; border: none; background: transparent;")
        foot.addWidget(self.lbl_profiles_count)
        foot.addStretch()

        btn_rescan = QPushButton("Rescan Profiles")
        btn_rescan.setObjectName("chipBtn")
        btn_rescan.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_rescan.clicked.connect(self.refresh_profiles)
        foot.addWidget(btn_rescan)
        cl.addLayout(foot)

        layout.addWidget(card, 1)
        return page

    def _build_schedule_page(self):
        """Build the Schedule tab containing systemd timer and updater self-update cards."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # Card 1: Background Auto-Check
        timer_card = QFrame()
        timer_card.setObjectName("surface")
        tl = QVBoxLayout(timer_card)
        tl.setContentsMargins(18, 15, 18, 15)
        tl.setSpacing(11)

        t_hdr = QHBoxLayout()
        lbl_t = QLabel("BACKGROUND AUTO-CHECK")
        lbl_t.setStyleSheet("font-size: 9px; font-weight: 700; color: #8f8d88; letter-spacing: 0.7px; border: none; background: transparent;")
        t_hdr.addWidget(lbl_t)
        t_hdr.addStretch()
        self.lbl_timer_status = QLabel("Checking timer...")
        self.lbl_timer_status.setStyleSheet("font-size: 10px; color: #8f8d88; border: none; background: transparent;")
        t_hdr.addWidget(self.lbl_timer_status)
        tl.addLayout(t_hdr)

        self.chk_timer_enable = ToggleSwitch(checked=False)
        self.chk_timer_enable.toggled.connect(self.on_timer_enable_toggled)
        tl.addLayout(
            self._make_switch_row(
                "Enable periodic update checks",
                "Uses a systemd user timer to notify when a new Zen release appears",
                self.chk_timer_enable,
            )
        )

        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(10)
        lbl_int = QLabel("Check Interval")
        lbl_int.setStyleSheet("font-size: 12px; color: #c8c5be; border: none; background: transparent;")
        ctrl_row.addWidget(lbl_int)

        self.combo_timer_interval = QComboBox()
        self.combo_timer_interval.addItem("Every 4 hours", "4h")
        self.combo_timer_interval.addItem("Every 12 hours", "12h")
        self.combo_timer_interval.addItem("Daily (Every 24 hours)", "24h")
        self.combo_timer_interval.addItem("Weekly (Every 7 days)", "7d")
        self.combo_timer_interval.currentIndexChanged.connect(self.on_timer_interval_changed)
        ctrl_row.addWidget(self.combo_timer_interval)
        ctrl_row.addStretch()

        self.btn_test_notification = QPushButton("Test Check Now")
        self.btn_test_notification.setObjectName("chipBtn")
        self.btn_test_notification.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_test_notification.clicked.connect(self.test_notification_now)
        ctrl_row.addWidget(self.btn_test_notification)
        tl.addLayout(ctrl_row)

        layout.addWidget(timer_card)

        # Card 2: Zen Updater Application Self-Update
        app_card = QFrame()
        app_card.setObjectName("surface")
        al = QVBoxLayout(app_card)
        al.setContentsMargins(18, 15, 18, 15)
        al.setSpacing(11)

        a_hdr = QHBoxLayout()
        lbl_a = QLabel("ZEN UPDATER APP")
        lbl_a.setStyleSheet("font-size: 9px; font-weight: 700; color: #8f8d88; letter-spacing: 0.7px; border: none; background: transparent;")
        a_hdr.addWidget(lbl_a)
        a_hdr.addStretch()

        self.btn_app_github = QPushButton()
        self.btn_app_github.setObjectName("iconBtn")
        self.btn_app_github.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_app_github.setToolTip("Open Zen Updater release on GitHub")
        self.btn_app_github.setIcon(get_github_icon())
        self.btn_app_github.setIconSize(QSize(13, 13))
        self.btn_app_github.setFixedSize(26, 26)
        self.btn_app_github.clicked.connect(self.open_app_github_release)
        self.btn_app_github.setVisible(False)
        a_hdr.addWidget(self.btn_app_github)
        al.addLayout(a_hdr)

        self.chk_auto_check_app = ToggleSwitch(checked=self.load_auto_check_app_setting())
        self.chk_auto_check_app.toggled.connect(self.on_auto_check_app_toggled)
        al.addLayout(
            self._make_switch_row(
                "Check for updater updates on startup",
                "Quietly checks PlasmaDrifter/Zen.updater.gui releases",
                self.chk_auto_check_app,
            )
        )

        ver_row = QHBoxLayout()
        ver_row.setSpacing(18)

        vc = QVBoxLayout()
        vc.setSpacing(2)
        lbl_vc_t = QLabel("Current")
        lbl_vc_t.setStyleSheet("font-size: 10px; color: #8f8d88; border: none; background: transparent;")
        self.lbl_app_cur_ver = QLabel(APP_VERSION)
        self.lbl_app_cur_ver.setStyleSheet("font-size: 15px; font-weight: 700; color: #f0eee9; border: none; background: transparent;")
        vc.addWidget(lbl_vc_t)
        vc.addWidget(self.lbl_app_cur_ver)

        arrow = QLabel("→")
        arrow.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {THEME['accent']}; border: none; background: transparent;")

        vl = QVBoxLayout()
        vl.setSpacing(2)
        lbl_vl_t = QLabel("Latest Release")
        lbl_vl_t.setStyleSheet("font-size: 10px; color: #8f8d88; border: none; background: transparent;")
        self.lbl_app_lat_ver = QLabel("Not checked yet")
        self.lbl_app_lat_ver.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {THEME['accent_soft_fg']}; border: none; background: transparent;")
        vl.addWidget(lbl_vl_t)
        vl.addWidget(self.lbl_app_lat_ver)

        ver_row.addLayout(vc)
        ver_row.addWidget(arrow, alignment=Qt.AlignmentFlag.AlignVCenter)
        ver_row.addLayout(vl)
        ver_row.addStretch()
        al.addLayout(ver_row)

        ab_row = QHBoxLayout()
        ab_row.setSpacing(10)
        self.btn_check_app_update = QPushButton("Check for Updates")
        self.btn_check_app_update.setObjectName("chipBtn")
        self.btn_check_app_update.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_check_app_update.clicked.connect(lambda: self.start_app_update_check(silent=False))
        ab_row.addWidget(self.btn_check_app_update)

        self.btn_apply_app_update = QPushButton("Update Zen Updater")
        self.btn_apply_app_update.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_apply_app_update.setEnabled(False)
        self.btn_apply_app_update.setStyleSheet(f"""
            QPushButton {{
                background-color: {THEME["accent"]};
                color: #ffffff;
                font-weight: 700;
                font-size: 11px;
                border: none;
                border-radius: 7px;
                padding: 6px 14px;
            }}
            QPushButton:hover {{
                background-color: {THEME["accent_hover"]};
            }}
            QPushButton:disabled {{
                background-color: #28282e;
                color: #6e6c67;
                border: 1px solid #35353c;
            }}
        """)
        self.btn_apply_app_update.clicked.connect(self.run_apply_app_update)
        ab_row.addWidget(self.btn_apply_app_update)
        ab_row.addStretch()

        self.btn_app_notes = QPushButton("Release Notes")
        self.btn_app_notes.setObjectName("chipBtn")
        self.btn_app_notes.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_app_notes.setToolTip("Open Zen Updater release notes in a reader window")
        self.btn_app_notes.setVisible(False)
        self.btn_app_notes.clicked.connect(self.show_app_release_notes)
        ab_row.addWidget(self.btn_app_notes)
        al.addLayout(ab_row)

        self.lbl_app_update_status = QLabel("")
        self.lbl_app_update_status.setStyleSheet("font-size: 11px; color: #8f8d88; border: none; background: transparent;")
        self.lbl_app_update_status.setWordWrap(True)
        al.addWidget(self.lbl_app_update_status)

        layout.addWidget(app_card)
        layout.addStretch()
        return page

    def _build_logs_page(self):
        """Build the Logs tab with full-height console output."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        card = QFrame()
        card.setObjectName("surface")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(10)

        hdr = QHBoxLayout()
        hdr.setSpacing(8)
        lbl_hdr = QLabel("ACTIVITY LOG")
        lbl_hdr.setStyleSheet("font-size: 9px; font-weight: 700; color: #8f8d88; letter-spacing: 0.7px; border: none; background: transparent;")
        hdr.addWidget(lbl_hdr)
        hdr.addStretch()

        btn_copy = QPushButton("Copy")
        btn_copy.setObjectName("chipBtn")
        btn_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_copy.clicked.connect(self._copy_log_to_clipboard)
        hdr.addWidget(btn_copy)

        btn_clear = QPushButton("Clear")
        btn_clear.setObjectName("chipBtn")
        btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_clear.clicked.connect(lambda: self.log_view.clear())
        hdr.addWidget(btn_clear)
        cl.addLayout(hdr)

        self.log_progress_bar = QProgressBar()
        self.log_progress_bar.setRange(0, 100)
        self.log_progress_bar.setValue(0)
        self.log_progress_bar.setTextVisible(True)
        self.log_progress_bar.setVisible(False)
        cl.addWidget(self.log_progress_bar)

        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setStyleSheet("""
            QTextEdit {
                background-color: #111113;
                color: #c8c5be;
                font-family: "JetBrains Mono", "Fira Code", monospace;
                font-size: 11px;
                border: 1px solid #28282e;
                border-radius: 10px;
                padding: 8px;
            }
        """)
        self.log_view.setPlaceholderText("Update details, backup logs, and timer output will appear here...")
        cl.addWidget(self.log_view, 1)

        layout.addWidget(card, 1)
        return page

    def _make_switch_row(self, title, subtitle, switch_widget, extra_widget=None):
        """Create a clean title/subtitle + right-aligned ToggleSwitch row."""
        row = QHBoxLayout()
        row.setSpacing(12)
        row.setContentsMargins(0, 2, 0, 2)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)

        title_row = QHBoxLayout()
        title_row.setSpacing(6)
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: #f0eee9; font-size: 12px; font-weight: 600; border: none; background: transparent;")
        lbl_title.setMinimumHeight(17)
        title_row.addWidget(lbl_title)
        if extra_widget is not None:
            title_row.addWidget(extra_widget, alignment=Qt.AlignmentFlag.AlignVCenter)
        title_row.addStretch()
        text_col.addLayout(title_row)

        if subtitle:
            lbl_sub = QLabel(subtitle)
            lbl_sub.setStyleSheet("color: #8f8d88; font-size: 10px; border: none; background: transparent;")
            lbl_sub.setMinimumHeight(14)
            text_col.addWidget(lbl_sub)

        row.addLayout(text_col, 1)
        row.addWidget(switch_widget, alignment=Qt.AlignmentFlag.AlignVCenter)
        return row

    def switch_tab(self, index):
        """Switch the active page and keep segmented tab buttons in sync."""
        if getattr(self, "_help_popover", None) is not None:
            self._help_popover.dismiss()
        if 0 <= index < self.pages.count():
            self.pages.setCurrentIndex(index)
            if index < len(self.tab_buttons):
                self.tab_buttons[index].setChecked(True)

    def _copy_log_to_clipboard(self):
        QApplication.clipboard().setText(self.log_view.toPlainText())

    def _set_progress(self, value=None, fmt=None, visible=None):
        """Keep Overview and Logs progress bars synchronized."""
        for bar in (self.progress_bar, getattr(self, "log_progress_bar", None)):
            if bar is None:
                continue
            if visible is not None:
                bar.setVisible(visible)
            if value is not None:
                bar.setValue(value)
            if fmt is not None:
                bar.setFormat(fmt)

    def _update_header_subtitle(self):
        """Update header subtitle with install type and selected profile count."""
        install_type = self.install_info.get("type", "none")
        type_map = {
            "tarball": "Portable tarball",
            "flatpak": "Flatpak",
            "system": "System package",
            "none": "Not installed",
        }
        kind = type_map.get(install_type, "Detecting")
        count = len(self.selected_profiles)
        noun = "profile" if count == 1 else "profiles"
        self.lbl_header_subtitle.setText(f"{kind}  |  {count} {noun} selected")

    def _update_backup_summary(self):
        """Display count and latest snapshot date from ~/.zen-backups."""
        count, last_date = get_backup_summary()
        if count == 0:
            self.lbl_backup_summary.setText("No snapshots yet  |  ~/.zen-backups")
        else:
            noun = "snapshot" if count == 1 else "snapshots"
            self.lbl_backup_summary.setText(f"{count} {noun} saved  |  Last: {last_date}")

    def _set_banner_state(self, text, style_key, clickable=False, tooltip="", detail=""):
        """Apply warm minimal pill styling and clickability to the hero status badge."""
        bg, fg, border, hover_bg, hover_border = BANNER_STYLES[style_key]
        self._banner_actionable = clickable
        self.status_banner.setText(text)
        self.status_banner.setToolTip(tooltip)
        self.status_banner.setCursor(Qt.CursorShape.PointingHandCursor if clickable else Qt.CursorShape.ArrowCursor)

        hover_css = ""
        if clickable and hover_bg and hover_border:
            hover_css = f"""
            QLabel:hover {{
                background-color: {hover_bg};
                border-color: {hover_border};
                color: #ffffff;
            }}
            """

        self.status_banner.setStyleSheet(f"""
            QLabel {{
                background-color: {bg};
                color: {fg};
                border: 1px solid {border};
                border-radius: 9px;
                font-size: 9px;
                font-weight: 700;
                letter-spacing: 0.6px;
                padding: 4px 10px;
            }}
            {hover_css}
        """)

        if hasattr(self, "lbl_banner_detail"):
            clean_detail = (detail or "").strip()
            self.lbl_banner_detail.setText(clean_detail)
            self.lbl_banner_detail.setVisible(bool(clean_detail))
            detail_color = "#fca5a5" if style_key == "error" else ("#fcd34d" if style_key == "warning" else "#a8a49c")
            self.lbl_banner_detail.setStyleSheet(
                f"font-size: 11px; color: {detail_color}; border: none; background: transparent;"
            )

    def _rebuild_profile_grid(self):
        """Populate or refresh the profile selection list with toggle switch cards."""
        while self.profile_grid_layout.count():
            item = self.profile_grid_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.profile_checkboxes.clear()

        if not self.profiles:
            lbl_empty = QLabel("No Zen profiles found yet. Launch Zen Browser once to initialize your default profile.")
            lbl_empty.setWordWrap(True)
            lbl_empty.setStyleSheet("color: #8f8d88; font-size: 12px; border: none; background: transparent; padding: 12px 2px;")
            self.profile_grid_layout.addWidget(lbl_empty)
            self.profile_grid_layout.addStretch()
            return

        for prof in self.profiles:
            pkey = prof["key"]
            row_card = QFrame()
            row_card.setObjectName("innerSurface")
            rl = QHBoxLayout(row_card)
            rl.setContentsMargins(13, 10, 13, 10)
            rl.setSpacing(10)

            info_col = QVBoxLayout()
            info_col.setSpacing(2)
            lbl_name = QLabel(prof["display_name"])
            lbl_name.setStyleSheet("color: #f0eee9; font-size: 12px; font-weight: 600; border: none; background: transparent;")
            short_path = prof.get("full_path", "").replace(os.path.expanduser("~"), "~")
            lbl_path = QLabel(short_path)
            lbl_path.setStyleSheet("color: #7d7b76; font-size: 10px; border: none; background: transparent;")
            info_col.addWidget(lbl_name)
            info_col.addWidget(lbl_path)
            rl.addLayout(info_col, 1)

            chk = ToggleSwitch(checked=(pkey in self.selected_profiles))
            chk.toggled.connect(lambda checked, key=pkey: self.on_profile_toggled(key, checked))
            self.profile_checkboxes[pkey] = chk
            rl.addWidget(chk, alignment=Qt.AlignmentFlag.AlignVCenter)

            self.profile_grid_layout.addWidget(row_card)

        self.profile_grid_layout.addStretch()

    def refresh_profiles(self):
        """Re-scan Zen profile registries and update profile toggles and counts."""
        self.profiles = self.profile_mgr.get_profiles()
        self.selected_profiles = self.profile_mgr.load_selected_profiles(self.profiles)
        self._rebuild_profile_grid()
        self.update_profiles_toggle_text()

    def set_launch_button_highlighted(self, highlighted):
        """Set normal or accented coral-glow style on the Launch Zen button."""
        if highlighted:
            self.btn_launch.setStyleSheet(f"""
                QPushButton {{
                    background-color: {THEME["accent_soft_bg"]};
                    color: {THEME["accent_soft_fg"]};
                    font-weight: 700;
                    font-size: 12px;
                    border: 1.5px solid {THEME["accent"]};
                    border-radius: 10px;
                    padding: 10px 18px;
                }}
                QPushButton:hover {{
                    background-color: {THEME["accent"]};
                    color: #ffffff;
                }}
                QPushButton:disabled {{
                    background-color: #1c1c20;
                    color: #5b5955;
                    border-color: #2a2a30;
                }}
            """)
            glow = QGraphicsDropShadowEffect(self)
            glow.setBlurRadius(18)
            glow.setColor(QColor(247, 111, 83, 180))
            glow.setOffset(0, 0)
            self.btn_launch.setGraphicsEffect(glow)
        else:
            self.btn_launch.setStyleSheet(SECONDARY_BTN_QSS)
            self.btn_launch.setGraphicsEffect(None)

    def _collapse_other_sections(self, _active_section):
        return

    def toggle_profiles_expanded(self):
        self.switch_tab(1)

    def update_profiles_toggle_text(self):
        count = len(self.selected_profiles)
        total = len(self.profiles)
        if hasattr(self, "lbl_profiles_count"):
            self.lbl_profiles_count.setText(f"{count} of {total} selected")
        if hasattr(self, "lbl_header_subtitle"):
            self._update_header_subtitle()

    def on_profile_toggled(self, key, checked):
        if checked:
            self.selected_profiles.add(key)
        else:
            self.selected_profiles.discard(key)
        self.profile_mgr.save_selected_profiles(self.selected_profiles, self.profiles)
        self.update_profiles_toggle_text()

    def toggle_timer_expanded(self):
        self.switch_tab(2)

    def update_timer_toggle_text(self):
        if not hasattr(self, "lbl_footer_status"):
            return
        if not self.timer_status.get("available", False):
            self.footer_dot.set_color(THEME["text_dim"])
            self.lbl_footer_status.setText("Systemd timer unavailable on this system")
        elif self.timer_status.get("active"):
            interval_text = self.timer_status.get("interval", DEFAULT_TIMER_INTERVAL)
            next_run = self.timer_status.get("next_run", "Unknown")
            self.footer_dot.set_color(THEME["green"])
            if next_run not in ("Unknown", "Checking..."):
                self.lbl_footer_status.setText(f"Background check every {interval_text}  |  Next in {next_run}")
            else:
                self.lbl_footer_status.setText(f"Background check every {interval_text}  |  Active")
        else:
            self.footer_dot.set_color(THEME["text_dim"])
            self.lbl_footer_status.setText("Background update checks disabled")

    def start_startup_timer_query(self):
        if self.startup_timer_worker and self.startup_timer_worker.isRunning():
            return
        self.startup_timer_worker = StartupStatusWorker()
        self.startup_timer_worker.finished.connect(self.apply_timer_status_to_ui)
        self.startup_timer_worker.start()

    def apply_timer_status_to_ui(self, status):
        self.timer_status = status
        if not self.timer_status.get("available", False):
            self.lbl_timer_status.setText("Systemd user services are not available on this system.")
            self.chk_timer_enable.setEnabled(False)
            self.combo_timer_interval.setEnabled(False)
            self.btn_test_notification.setEnabled(False)
            self.update_timer_toggle_text()
            return

        is_enabled = bool(self.timer_status.get("active") or self.timer_status.get("enabled"))
        self.chk_timer_enable.blockSignals(True)
        self.chk_timer_enable.setChecked(is_enabled)
        self.chk_timer_enable.blockSignals(False)

        cur_int = self.timer_status.get("interval", DEFAULT_TIMER_INTERVAL)
        self.combo_timer_interval.blockSignals(True)
        idx = self.combo_timer_interval.findData(cur_int)
        if idx < 0 and cur_int:
            self.combo_timer_interval.addItem(f"Custom ({cur_int})", cur_int)
            idx = self.combo_timer_interval.findData(cur_int)
        if idx >= 0:
            self.combo_timer_interval.setCurrentIndex(idx)
        self.combo_timer_interval.blockSignals(False)

        if self.timer_status.get("active"):
            next_run = self.timer_status.get("next_run", "Unknown")
            next_txt = f" · Next in {next_run}" if next_run not in ("Unknown", "Checking...") else ""
            self.lbl_timer_status.setText(f"Active{next_txt}")
            self.lbl_timer_status.setStyleSheet(f"font-size: 10px; color: {THEME['green_soft_fg']}; font-weight: 700; border: none; background: transparent;")
            self.combo_timer_interval.setEnabled(True)
        else:
            self.lbl_timer_status.setText("Inactive")
            self.lbl_timer_status.setStyleSheet("font-size: 10px; color: #8f8d88; border: none; background: transparent;")
            self.combo_timer_interval.setEnabled(False)

        self.update_timer_toggle_text()

    def refresh_timer_status_label(self):
        self.apply_timer_status_to_ui(self.timer_mgr.get_status())

    def on_timer_enable_toggled(self, checked):
        cur_int = self.combo_timer_interval.currentData() or DEFAULT_TIMER_INTERVAL
        success, msg = self.timer_mgr.set_timer(enabled=checked, interval=cur_int)
        self.append_log(f"\n[Background Timer] {msg}\n")
        if not success:
            self.chk_timer_enable.blockSignals(True)
            self.chk_timer_enable.setChecked(not checked)
            self.chk_timer_enable.blockSignals(False)
        self.refresh_timer_status_label()

    def on_timer_interval_changed(self, index):
        if not self.chk_timer_enable.isChecked():
            return
        cur_int = self.combo_timer_interval.itemData(index) or DEFAULT_TIMER_INTERVAL
        success, msg = self.timer_mgr.set_timer(enabled=True, interval=cur_int)
        if success:
            self.append_log(f"\n[Background Timer] Updated interval to every {cur_int}.\n")
        else:
            self.append_log(f"\n[Background Timer] Failed to update interval: {msg}\n")
        self.refresh_timer_status_label()

    def test_notification_now(self):
        if self.test_notify_process and self.test_notify_process.state() != QProcess.ProcessState.NotRunning:
            return
        check_script = find_helper_script("check_zen_update.sh")
        if not os.path.isfile(check_script):
            self.append_log(f"\n[Background Timer] Script not found: {check_script}\n")
            return

        self.btn_test_notification.setEnabled(False)
        self.append_log("\n[Background Timer] Running background check script now...\n")
        self.test_notify_process = QProcess(self)
        self.test_notify_process.finished.connect(self.on_test_notification_finished)
        self.test_notify_process.start("bash", [check_script])

    def on_test_notification_finished(self, exit_code, _exit_status):
        self.btn_test_notification.setEnabled(True)
        if exit_code == 0:
            nid_file = os.path.join(get_cache_dir(), "zen_update_notification_id")
            if os.path.isfile(nid_file):
                self.append_log("✓ Background check completed: update notification dispatched.\n")
            else:
                self.append_log("✓ Background check completed: Zen Browser is up to date (no notification needed).\n")
        else:
            self.append_log(f"Error: Background check script exited with code {exit_code}.\n")

    def load_auto_check_app_setting(self):
        return bool(load_app_settings().get("auto_check_app_updates", False))

    def on_auto_check_app_toggled(self, checked):
        save_app_setting("auto_check_app_updates", checked)
        status = "enabled" if checked else "disabled"
        self.append_log(f"\n[Zen Updater] Automatic update checks on startup {status}.\n")

    def load_close_after_launch_setting(self):
        return bool(load_app_settings().get("close_after_launch", False))

    def on_close_after_launch_toggled(self, checked):
        save_app_setting("close_after_launch", checked)
        status = "enabled" if checked else "disabled"
        self.append_log(f"\n[Zen Updater] Close after launch {status}.\n")

    def load_launch_after_update_setting(self):
        return bool(load_app_settings().get("launch_after_update", False))

    def on_launch_after_update_toggled(self, checked):
        save_app_setting("launch_after_update", checked)
        status = "enabled" if checked else "disabled"
        self.append_log(f"\n[Zen Updater] Launch profiles after update {status}.\n")

    def toggle_app_update_expanded(self):
        self.switch_tab(2)

    def update_app_update_toggle_text(self):
        has_upd = self.app_update_info.get("has_update", False)
        if len(self.tab_buttons) > 2:
            self.tab_buttons[2].setText("Schedule *" if has_upd else "Schedule")

    def on_app_update_badge_clicked(self):
        self.switch_tab(2)
        self.btn_apply_app_update.setFocus()

    def start_app_update_check(self, silent=False):
        if self.app_check_worker and self.app_check_worker.isRunning():
            return

        if not silent:
            self.btn_check_app_update.setEnabled(False)
            self.lbl_app_lat_ver.setText("Checking GitHub...")
            self.lbl_app_update_status.setText("Querying GitHub releases for Zen Updater updates...")

        self.app_check_worker = CheckAppReleaseWorker()
        self.app_check_worker.finished.connect(lambda res: self.on_app_update_check_finished(res, silent))
        self.app_check_worker.start()

    def open_app_github_release(self):
        url = self.app_update_info.get("release_url") or f"https://github.com/{APP_REPO}/releases"
        QDesktopServices.openUrl(QUrl(url))

    def open_zen_github_release(self):
        url = self.zen_update_info.get("release_url") or "https://github.com/zen-browser/desktop/releases"
        QDesktopServices.openUrl(QUrl(url))

    def show_zen_release_notes(self):
        notes = (self.zen_update_info.get("release_notes") or "").strip()
        if not notes:
            return
        ver = self.zen_update_info.get("latest_version", "")
        rel_date = self.zen_update_info.get("latest_date", "")
        url = self.zen_update_info.get("release_url", "")
        subtitle = f"Released {rel_date}" if rel_date and rel_date != "Unknown" else "Release Notes"
        dlg = ReleaseNotesDialog(f"Zen Browser {ver}".strip(), subtitle, notes, release_url=url, parent=self)
        dlg.exec()

    def show_app_release_notes(self):
        notes = (self.app_update_info.get("body") or "").strip()
        if not notes:
            return
        ver = self.app_update_info.get("latest_version", "")
        rel_date = self.app_update_info.get("release_date", "")
        url = self.app_update_info.get("release_url", "")
        subtitle = f"Released {rel_date}" if rel_date and rel_date != "Unknown" else "Release Notes"
        dlg = ReleaseNotesDialog(f"Zen Updater {ver}".strip(), subtitle, notes, release_url=url, parent=self)
        dlg.exec()

    def toggle_zen_notes(self):
        self.show_zen_release_notes()

    def on_app_update_check_finished(self, result, silent):
        self.btn_check_app_update.setEnabled(True)
        self.app_update_info = result

        if result.get("error"):
            if not silent:
                self.lbl_app_lat_ver.setText("Check failed")
                self.lbl_app_update_status.setText(f"Check failed: {result['error']}")
                self.btn_app_github.setVisible(False)
                self.btn_app_notes.setVisible(False)
            return

        latest_ver = result["latest_version"]
        pub_date = result["release_date"]
        self.lbl_app_lat_ver.setText(f"{latest_ver} ({pub_date})")
        self.btn_app_github.setVisible(bool(result.get("release_url")))

        notes = (result.get("body") or "").strip()
        self.btn_app_notes.setVisible(bool(notes))

        if result.get("has_update"):
            self.badge_app_update.setText(f"Update Available ({latest_ver})")
            self.badge_app_update.setVisible(True)
            self.btn_apply_app_update.setEnabled(True)
            self.lbl_app_update_status.setText(f"A new release ({latest_ver}) is available on GitHub Releases.")
        else:
            self.badge_app_update.setVisible(False)
            self.btn_apply_app_update.setEnabled(False)
            self.lbl_app_update_status.setText(f"Zen Updater is up to date ({APP_VERSION}).")
        self.update_app_update_toggle_text()

    def run_apply_app_update(self):
        target_ver = self.app_update_info.get("latest_version")
        if not target_ver or target_ver == "Unknown":
            QMessageBox.warning(self, "Unavailable", "Check for Zen Updater updates first to determine the target release.")
            return

        reply = QMessageBox.question(
            self,
            "Confirm Zen Updater Update",
            f"Do you want to update Zen Updater to release {target_ver}?\n\n"
            "This will download the official release files, update your installation, and restart the application.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self.btn_apply_app_update.setEnabled(False)
        self.btn_check_app_update.setEnabled(False)
        self.lbl_app_update_status.setText(f"Updating to {target_ver}... Please wait.")

        self.app_apply_worker = ApplyAppUpdateWorker(target_ver)
        self.app_apply_worker.progress.connect(self.on_apply_app_update_progress)
        self.app_apply_worker.finished.connect(self.on_apply_app_update_finished)
        self.app_apply_worker.start()

    def on_apply_app_update_progress(self, msg):
        self.lbl_app_update_status.setText(msg)
        self.append_log(f"[Zen Updater Self-Update] {msg}\n")

    def on_apply_app_update_finished(self, success, msg):
        self.btn_check_app_update.setEnabled(True)
        self.append_log(f"[Zen Updater Self-Update] {msg}\n")

        if success:
            if self.app_apply_worker and self.app_apply_worker.isRunning():
                self.app_apply_worker.wait(2000)
            QMessageBox.information(
                self,
                "Update Complete",
                f"{msg}\n\nThe application will now restart.",
            )
            installed_script = os.path.expanduser("~/.local/bin/zen_updater_gui.py")
            relaunch_target = installed_script if os.path.isfile(installed_script) else os.path.abspath(sys.argv[0])
            os.execv(sys.executable, [sys.executable, relaunch_target] + sys.argv[1:])
        else:
            self.btn_apply_app_update.setEnabled(bool(self.app_update_info.get("has_update")))
            QMessageBox.critical(
                self,
                "Update Failed",
                f"Failed to update Zen Updater:\n\n{msg}",
            )
            self.lbl_app_update_status.setText(f"Update failed: {msg}")

    def on_banner_clicked(self, _event):
        if self._banner_actionable and self.btn_run.isEnabled():
            self.run_update()

    def start_check(self):
        if self.check_worker and self.check_worker.isRunning():
            return

        self.btn_refresh.setEnabled(False)
        self.btn_run.setEnabled(False)
        self.btn_zen_notes.setEnabled(False)
        self._set_banner_state("CHECKING...", "checking")
        self.lbl_lat_ver.setText("Checking...")
        self.lbl_lat_ver.setStyleSheet("font-size: 24px; font-weight: 700; color: #b8b5ae; border: none; background: transparent;")
        self.lbl_lat_date.setText("Checking online...")

        self.check_worker = CheckVersionWorker()
        self.check_worker.finished.connect(self.on_check_finished)
        self.check_worker.start()

    def on_check_finished(self, result):
        self.btn_refresh.setEnabled(True)
        self.zen_update_info = result

        self.lbl_cur_ver.setText(result["current_version"])
        self.lbl_cur_date.setText(result["current_date"])
        self.lbl_lat_ver.setText(result["latest_version"])
        self.lbl_lat_date.setText(result["latest_date"])

        notes = (result.get("release_notes") or "").strip()
        self.btn_zen_notes.setVisible(bool(notes))
        self.btn_zen_notes.setEnabled(bool(notes))
        self.btn_zen_notes.setText("Release Notes")

        self.install_info = result.get("install_info") or self.install_info
        self._update_header_subtitle()
        self._update_backup_summary()

        if result["error"] and result["latest_version"] == "Unknown":
            self._set_banner_state("CHECK FAILED", "error", detail=result["error"])
            self.btn_run.setText("Check Failed")
            self.btn_run.setEnabled(False)
            return

        self.update_available = result["update_available"]
        install_type = self.install_info.get("type", "none")

        if install_type == "none":
            self.lbl_lat_ver.setStyleSheet("font-size: 24px; font-weight: 700; color: #ffffff; border: none; background: transparent;")
            self._set_banner_state(
                "NOT INSTALLED",
                "update",
                clickable=True,
                tooltip="Click to download and install Zen Browser",
                detail=f"Ready to install portable release {result['latest_version']}.",
            )
            self.btn_run.setText(f"Install {result['latest_version']}")
            self.btn_run.setStyleSheet(GREEN_BTN_QSS)
            self.btn_run.setEnabled(True)
        elif install_type == "flatpak":
            self.lbl_lat_ver.setStyleSheet(f"font-size: 24px; font-weight: 700; color: {THEME['blue_soft_fg']}; border: none; background: transparent;")
            self._set_banner_state(
                "FLATPAK DETECTED",
                "flatpak",
                clickable=False,
                tooltip="Flatpak installation detected. Use 'Install Portable' if you want to switch to the official portable release.",
                detail="Updates are managed via Flathub, or install a separate portable copy below.",
            )
            self.btn_run.setText("Install Portable")
            self.btn_run.setStyleSheet(BLUE_BTN_QSS)
            self.btn_run.setEnabled(True)
        elif install_type == "system":
            if result["current_version"] == "Unknown" and result.get("error"):
                self.lbl_lat_ver.setStyleSheet(f"font-size: 24px; font-weight: 700; color: {THEME['amber_soft_fg']}; border: none; background: transparent;")
                self._set_banner_state("SYSTEM PACKAGE", "warning", clickable=False, detail=result["error"])
                self.btn_run.setText("Install Portable")
                self.btn_run.setStyleSheet(AMBER_BTN_QSS)
                self.btn_run.setEnabled(True)
            elif result["update_available"]:
                self.lbl_lat_ver.setStyleSheet(f"font-size: 24px; font-weight: 700; color: {THEME['amber_soft_fg']}; border: none; background: transparent;")
                self._set_banner_state(
                    "SYSTEM UPDATE",
                    "warning",
                    clickable=True,
                    tooltip="Click to install a separate official portable release in your home directory",
                    detail="Update via your package manager, or install a separate portable release.",
                )
                self.btn_run.setText("Install Portable")
                self.btn_run.setStyleSheet(AMBER_BTN_QSS)
                self.btn_run.setEnabled(True)
            else:
                self.lbl_lat_ver.setStyleSheet(f"font-size: 24px; font-weight: 700; color: {THEME['green_soft_fg']}; border: none; background: transparent;")
                self._set_banner_state("UP TO DATE", "info", clickable=False, detail="System package matches the latest release.")
                self.btn_run.setText("Reinstall Portable")
                self.btn_run.setStyleSheet(RED_OUTLINE_BTN_QSS)
                self.btn_run.setEnabled(True)
        elif result["current_version"] == "Unknown":
            self.lbl_lat_ver.setStyleSheet(f"font-size: 24px; font-weight: 700; color: {THEME['amber_soft_fg']}; border: none; background: transparent;")
            err_detail = result.get("error") or "Could not determine installed Zen version from application.ini."
            self._set_banner_state(
                "VERSION UNKNOWN",
                "warning",
                clickable=True,
                tooltip="Click to reinstall Zen Browser",
                detail=f"{err_detail} Click Reinstall to restore {result['latest_version']}.",
            )
            self.btn_run.setText("Reinstall")
            self.btn_run.setStyleSheet(AMBER_BTN_QSS)
            self.btn_run.setEnabled(True)
        elif result["update_available"]:
            self.lbl_lat_ver.setStyleSheet("font-size: 24px; font-weight: 700; color: #ffffff; border: none; background: transparent;")
            self._set_banner_state(
                "UPDATE AVAILABLE",
                "update",
                clickable=True,
                tooltip="Click to install this update",
            )
            self.btn_run.setText(f"Update to {result['latest_version']}")
            self.btn_run.setStyleSheet(GREEN_BTN_QSS)
            self.btn_run.setEnabled(True)
        else:
            relinked = self.profile_mgr.sync_profile_binaries()
            if relinked:
                self.append_log(f"Auto-synced profile executables: {', '.join(relinked)}\n")
            self.lbl_lat_ver.setStyleSheet(f"font-size: 24px; font-weight: 700; color: {THEME['green_soft_fg']}; border: none; background: transparent;")
            self._set_banner_state("UP TO DATE", "info", clickable=False)
            self.btn_run.setText("Reinstall")
            self.btn_run.setStyleSheet(RED_OUTLINE_BTN_QSS)
            self.btn_run.setEnabled(True)

        has_ext_profiles = any(
            p.get("full_path") and not p.get("ini_file", "").endswith(os.path.join(".zen", "profiles.ini"))
            for p in self.profiles
        )
        is_alt_install = install_type in ("flatpak", "system")
        self.btn_migration_badge.setVisible((is_alt_install or has_ext_profiles) and len(self.profiles) > 0)

    def _set_busy_controls(self, busy):
        """Enable or disable interactive controls while update_zen.sh is running."""
        self.btn_refresh.setEnabled(not busy)
        self.btn_run.setEnabled(not busy)
        self.btn_launch.setEnabled(not busy)
        self.btn_backup_now.setEnabled(not busy)
        self.chk_backup.setEnabled(not busy)
        self.btn_apply_app_update.setEnabled(not busy and bool(self.app_update_info.get("has_update")))
        self.btn_cancel.setVisible(busy)

    def run_backup_only(self):
        if self.process and self.process.state() != QProcess.ProcessState.NotRunning:
            return
        if not os.path.isfile(UPDATE_SCRIPT):
            QMessageBox.critical(self, "Error", f"Update script not found at:\n{UPDATE_SCRIPT}")
            return

        self.active_process_mode = "backup"
        self._progress_in_extraction = False
        self._set_busy_controls(True)
        self._set_banner_state("BACKING UP", "checking", detail="Creating profile safety backup... Please wait.")
        self._set_progress(10, "Creating profile snapshot...", visible=True)
        self.log_view.clear()
        self.append_log("Starting standalone profile safety backup...\n")

        target_dir = self.install_info.get("path") if self.install_info.get("type") == "tarball" else DEFAULT_TARBALL_DIR
        self.process = QProcess(self)
        self.process.readyReadStandardOutput.connect(self.on_stdout)
        self.process.readyReadStandardError.connect(self.on_stderr)
        self.process.finished.connect(self.on_process_finished)
        self.process.start("bash", [UPDATE_SCRIPT, "--backup-only", "--install-dir", target_dir])

    def open_backups_folder(self):
        backup_dir = os.path.expanduser("~/.zen-backups")
        os.makedirs(backup_dir, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(backup_dir))

    def run_update(self):
        if self.process and self.process.state() != QProcess.ProcessState.NotRunning:
            return
        if not os.path.isfile(UPDATE_SCRIPT):
            QMessageBox.critical(self, "Error", f"Update script not found at:\n{UPDATE_SCRIPT}")
            return

        dismiss_zen_notification()

        install_type = self.install_info.get("type", "tarball")
        target_dir = self.install_info.get("path", "")
        if not target_dir or install_type != "tarball":
            target_dir = DEFAULT_TARBALL_DIR

        backup_note = "A safety backup of all your profiles will be created before updating.\n\n" if self.chk_backup.isChecked() else ""

        if install_type == "none":
            confirm_msg = (
                f"Zen Browser was not detected on your system.\n\n"
                f"This will download and install the official portable release to:\n{target_dir}\n\n"
                "Do you want to proceed with the installation?"
            )
        elif install_type == "flatpak":
            confirm_msg = (
                f"Zen Browser appears to be installed via Flatpak.\n\n"
                f"Flatpak versions are managed and updated through Flathub or your Software Center.\n\n"
                f"Proceeding here will install a separate portable copy of Zen Browser to:\n{target_dir}\n\n"
                f"Note: Your existing Flatpak profile will be detected in the Profiles tab. "
                f"You can launch it and set it as your default profile anytime in 'about:profiles'.\n\n"
                f"{backup_note}"
                "Do you want to proceed with installing a separate portable version?"
            )
        elif install_type == "system":
            confirm_msg = (
                f"Zen Browser appears to be installed via your system package manager.\n\n"
                f"It is recommended to update system packages through your distribution package manager.\n\n"
                f"Proceeding here will install a separate portable copy of Zen Browser in your user directory:\n{target_dir}\n\n"
                f"Note: Your existing profile will be detected in the Profiles tab. "
                f"You can launch it and set it as your default profile anytime in 'about:profiles'.\n\n"
                f"{backup_note}"
                "Do you want to proceed with installing a separate portable version?"
            )
        elif self.btn_run.text() == "Reinstall":
            confirm_msg = (
                f"Zen Browser is already on the latest version.\n\n"
                f"This will re-install core files into {target_dir}, re-link isolated profile binaries, and apply policy safeguards.\n\n"
                f"{backup_note}"
                "Do you want to proceed?"
            )
        else:
            confirm_msg = (
                f"This will download the update, close any running Zen Browser windows, and install into:\n{target_dir}\n\n"
                f"{backup_note}"
                "Do you want to proceed?"
            )

        suppress_confirm = bool(load_app_settings().get("suppress_update_confirmation", False))
        if not suppress_confirm:
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("Confirm Installation / Update")
            msg_box.setText(confirm_msg)
            msg_box.setIcon(QMessageBox.Icon.Question)
            msg_box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            msg_box.setDefaultButton(QMessageBox.StandardButton.Yes)

            chk_dont_show = QCheckBox("Do not show this warning again")
            chk_dont_show.setCursor(Qt.CursorShape.PointingHandCursor)
            chk_dont_show.setStyleSheet(get_checkbox_qss())
            msg_box.setCheckBox(chk_dont_show)

            reply = msg_box.exec()
            if reply != QMessageBox.StandardButton.Yes:
                return

            if chk_dont_show.isChecked():
                save_app_setting("suppress_update_confirmation", True)
                self.append_log("\n[Settings] Pre-update confirmation warning permanently disabled.\n")

        self.active_process_mode = "update"
        self._progress_in_extraction = False
        self._set_busy_controls(True)
        self.set_launch_button_highlighted(False)

        action_label = "Installing" if install_type == "none" else "Updating"
        self._set_banner_state(f"{action_label.upper()}...", "checking", detail=f"{action_label} Zen Browser... Please wait.")
        self._set_progress(5, f"Initializing {action_label.lower()}...", visible=True)
        self.log_view.clear()
        self.append_log(f"Starting {action_label.lower()} process for {target_dir}...\n")

        self.process = QProcess(self)
        self.process.readyReadStandardOutput.connect(self.on_stdout)
        self.process.readyReadStandardError.connect(self.on_stderr)
        self.process.finished.connect(self.on_process_finished)

        args = [UPDATE_SCRIPT, "--force", "--install-dir", target_dir]
        if self.chk_backup.isChecked():
            args.append("--backup")
        else:
            args.append("--no-backup")

        self.process.start("bash", args)

    def cancel_active_process(self):
        if not self.process or self.process.state() == QProcess.ProcessState.NotRunning:
            return
        self.btn_cancel.setEnabled(False)
        self.append_log("\n[Cancel] Terminating active process...\n")
        self.process.terminate()
        QTimer.singleShot(2500, self._force_kill_if_running)

    def _force_kill_if_running(self):
        if self.process and self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()

    def on_stdout(self):
        if not self.process:
            return
        data = self.process.readAllStandardOutput().data().decode("utf-8", errors="replace")
        self.process_output(data)

    def on_stderr(self):
        if not self.process:
            return
        data = self.process.readAllStandardError().data().decode("utf-8", errors="replace")
        self.process_output(data)

    def process_output(self, text):
        """Parse milestones and curl download percentages without spamming carriage-return progress lines."""
        clean_text = re.sub(r'\x1b\[[0-9;]*[mK]', '', text)

        # Check download milestone before parsing percentages so live % isn't clobbered
        if "[1/4] Downloading" in clean_text or "[1/3] Downloading" in clean_text:
            self._set_progress(max(self.progress_bar.value(), 15), "Starting download...")

        # Extract download percentages before stripping curl progress bar noise
        if not self._progress_in_extraction:
            pct_matches = re.findall(r'(\d+(?:\.\d+)?)%', clean_text)
            if pct_matches:
                try:
                    curl_pct = float(pct_matches[-1])
                    if 0.0 <= curl_pct <= 100.0:
                        mapped = int(15 + (curl_pct * 0.55))
                        if mapped >= self.progress_bar.value():
                            self._set_progress(value=mapped)
                        self._set_progress(fmt=f"Downloading: {curl_pct:.1f}%")
                except ValueError:
                    pass

        # Strip carriage-return curl progress bars from the visible console log
        filtered_lines = []
        for segment in clean_text.splitlines(keepends=True):
            if "\r" in segment:
                parts = [p for p in segment.split("\r") if p.strip()]
                for part in parts:
                    if not re.match(r'^[\s#=\-\.\d%]+$', part.strip()):
                        filtered_lines.append(part + ("\n" if not part.endswith("\n") else ""))
            else:
                if not re.match(r'^[\s#]+\s*\d+(?:\.\d+)?%\s*$', segment.strip()):
                    filtered_lines.append(segment)

        if filtered_lines:
            self.append_log("".join(filtered_lines))

        if "[2/4] Extracting" in clean_text or "[2/3] Extracting" in clean_text:
            self._progress_in_extraction = True
            self._set_progress(max(self.progress_bar.value(), 74), "Extracting archive...")
        if "Closing all running Zen" in clean_text:
            self._progress_in_extraction = True
            self._set_progress(max(self.progress_bar.value(), 78), "Closing browser instances...")
        if "[Safety Backup] Creating snapshot" in clean_text:
            self._progress_in_extraction = True
            self._set_progress(max(self.progress_bar.value(), 82), "Creating profile safety backup...")
        if "Safety backup created" in clean_text:
            self._set_progress(max(self.progress_bar.value(), 86), "Backup complete.")
        if "[3/4] Deploying" in clean_text or "Deploying files" in clean_text:
            self._progress_in_extraction = True
            self._set_progress(max(self.progress_bar.value(), 90), "Deploying files...")
        if "[4/4] Re-linking" in clean_text or "[3/3] Re-linking" in clean_text:
            self._progress_in_extraction = True
            self._set_progress(max(self.progress_bar.value(), 95), "Re-linking profile binaries...")
        if "successfully updated" in clean_text:
            self._progress_in_extraction = True
            self._set_progress(100, "Update Complete (100%)")

    def append_log(self, text):
        self.log_view.moveCursor(self.log_view.textCursor().MoveOperation.End)
        self.log_view.insertPlainText(text)
        self.log_view.moveCursor(self.log_view.textCursor().MoveOperation.End)

    def on_process_finished(self, exit_code, exit_status):
        self._set_busy_controls(False)
        self.btn_cancel.setEnabled(True)

        if self.active_process_mode == "backup":
            if exit_code == 0:
                self._set_progress(100, "Backup Complete (100%)")
                self._update_backup_summary()
                self._set_banner_state("BACKUP COMPLETE", "success", detail="Profile safety backup created successfully.")
                self.append_log("\n✓ Profile safety backup finished.\n")
                QTimer.singleShot(2500, self.start_check)
            else:
                self._set_banner_state("BACKUP FAILED", "error", detail=f"Backup exited with code {exit_code}.")
                self.append_log(f"\nError: Backup exited with code {exit_code}.\n")
            return

        if exit_code == 0 and exit_status == QProcess.ExitStatus.NormalExit:
            dismiss_zen_notification()
            self.profile_mgr.refresh_install_dir()
            relinked = self.profile_mgr.sync_profile_binaries()
            if relinked:
                self.append_log(f"Refreshed profile executables: {', '.join(relinked)}\n")
            self.refresh_profiles()
            self._set_progress(100, "Update Complete (100%)")
            self._update_backup_summary()
            self._set_banner_state("UPDATE COMPLETE", "success", detail="Zen Browser updated successfully.")
            self.set_launch_button_highlighted(True)
            auto_launch = self.chk_launch_after_update.isChecked()
            auto_close = self.chk_close_after_launch.isChecked()
            if auto_launch:
                self.append_log("\n✓ Update complete! Launching selected Zen profiles automatically...\n")
            else:
                self.append_log("\n✓ Update complete! You can now launch your Zen profiles.\n")
            if len(self.profiles) > 1:
                self.append_log(
                    "Tip: To make a profile your permanent default, launch it, navigate to\n"
                    "     about:profiles in the URL bar, and click 'Set as default profile'.\n"
                )
            if not (auto_launch and auto_close):
                self.start_check()
            if auto_launch:
                self._auto_launch_pending = True
                if auto_close:
                    self.btn_run.setEnabled(False)
                    self.btn_refresh.setEnabled(False)
                    self.btn_backup_now.setEnabled(False)
                QTimer.singleShot(250, self._run_scheduled_auto_launch)
        else:
            self.set_launch_button_highlighted(False)
            self._set_banner_state("UPDATE FAILED", "error", detail=f"Update failed or cancelled (exit code {exit_code}).")
            self.append_log(f"\nProcess ended with status code {exit_code}.\n")

    def _show_help_popover(self, anchor, title, html_body):
        if self._help_popover is None:
            self._help_popover = HelpPopover(self)
        self._help_popover.show_for(anchor, title, html_body)

    def show_backup_info(self):
        help_text = (
            "<p style='margin:0 0 6px 0;'>• <b>Location:</b> Stored in <code>~/.zen-backups/</code></p>"
            "<p style='margin:0 0 6px 0;'>• <b>Auto-Pruned:</b> Automatically retains only the <b>2 most recent</b> "
            "snapshots so backups never accumulate.</p>"
            "<p style='margin:0;'>• <b>Coverage:</b> Backs up profiles using multi-threaded <code>zstd</code> "
            "compression while excluding transient cache files.</p>"
        )
        self._show_help_popover(self.btn_backup_help, "Profile Safety Backup Details", help_text)

    def show_profile_help(self):
        help_text = (
            "<p style='margin:0 0 6px 0;'>• <b>Switching to Portable:</b> If you installed the portable version "
            "after using a Flatpak or repo package, toggle your previous profile on here to launch it.</p>"
            "<p style='margin:0 0 6px 0;'>• <b>Setting as Default:</b> Once Zen opens, type "
            "<code>about:profiles</code> in the address bar, find your preferred profile, and click "
            "<b>Set as default profile</b>.</p>"
            "<p style='margin:0;'>• <b>Multi-Profile:</b> Enabled profiles launch staggered by 250ms when "
            "clicking 'Launch Zen'.</p>"
        )
        self._show_help_popover(self.btn_profile_help, "Profile Management & Migration", help_text)

    def show_migration_dialog(self):
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Profile Migration Guide")
        msg_box.setIcon(QMessageBox.Icon.Information)
        msg_box.setTextFormat(Qt.TextFormat.RichText)
        msg_box.setText(
            "<h3>Migrating Existing Profiles to Portable Zen</h3>"
            "<p>An existing Flatpak or Linux distribution installation was detected on your system. "
            "Your existing bookmarks, logins, and tabs are fully preserved.</p>"
            "<p><b>How to set your existing profile as default:</b></p>"
            "<ol style='margin-left: -15px;'>"
            "<li>Under <b>Launch Profiles</b>, check your previous profile (e.g. <i>Default Profile [Flatpak]</i>).</li>"
            "<li>Click <b>Launch Zen</b>. Zen will open with your data safely loaded.</li>"
            "<li>In Zen's address bar, type <code>about:profiles</code> and hit Enter.</li>"
            "<li>Find your profile in the list and click <b>Set as default profile</b>.</li>"
            "</ol>"
            "<p>From now on, all application menu shortcuts and browser links will open your profile automatically!</p>"
        )
        msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg_box.exec()

    def _run_scheduled_auto_launch(self):
        """Execute post-update auto-launch only if it was not already triggered manually."""
        if not self._auto_launch_pending or self._closing_after_launch:
            return
        self.launch_zen()

    def launch_zen(self):
        if self._closing_after_launch:
            return
        self._auto_launch_pending = False
        self.set_launch_button_highlighted(False)
        dismiss_zen_notification()
        self.profile_mgr.refresh_install_dir()
        relinked = self.profile_mgr.sync_profile_binaries()
        if relinked:
            self.append_log(f"Auto-synced profile executables: {', '.join(relinked)}\n")

        zen_bin = os.path.join(self.profile_mgr.install_dir, "zen")
        if not os.path.isfile(zen_bin):
            sys_zen = shutil.which("zen") or shutil.which("zen-browser")
            if sys_zen:
                zen_bin = sys_zen
            else:
                self._set_busy_controls(False)
                QMessageBox.warning(self, "Warning", f"Zen binary not found at:\n{zen_bin}")
                return

        to_launch = [p for p in self.profiles if p["key"] in self.selected_profiles]
        if not to_launch:
            QProcess.startDetached(zen_bin, ["--allow-downgrade"])
            self.append_log("\nLaunched default Zen Browser instance.\n")
            self._maybe_close_after_launch(0)
            return

        self.append_log(f"\nLaunching {len(to_launch)} profile(s)...\n")

        for idx, prof in enumerate(to_launch):
            prog = zen_bin
            args = None

            if prof.get("exec_cmd") and not prof.get("is_flatpak_exec"):
                clean = re.sub(r'%[uUfF]', '', prof["exec_cmd"]).strip()
                try:
                    parts = shlex.split(clean)
                except ValueError:
                    parts = clean.split()
                if parts and os.path.isfile(parts[0]):
                    prog = parts[0]
                    args = parts[1:]

            if args is None:
                is_standard_ini = prof.get("ini_file", "").endswith(os.path.join(".zen", "profiles.ini"))
                if prof.get("full_path") and not is_standard_ini:
                    args = ["--allow-downgrade", "--no-remote", "--profile", prof["full_path"]]
                elif prof["is_default"]:
                    args = ["--allow-downgrade"]
                else:
                    args = ["--allow-downgrade", "--no-remote", "-P", prof["name"]]

            delay = idx * 250
            if delay == 0:
                self._do_launch(prog, args, prof["display_name"])
            else:
                QTimer.singleShot(
                    delay,
                    lambda prg=prog, arg=args, dname=prof["display_name"]: self._do_launch(prg, arg, dname),
                )

        max_delay = max(0, (len(to_launch) - 1) * 250)
        self._maybe_close_after_launch(max_delay)

    def _maybe_close_after_launch(self, max_delay_ms):
        """Schedule window close after all staggered profile launches finish when toggled."""
        if not self.chk_close_after_launch.isChecked():
            return
        self._closing_after_launch = True
        self.btn_launch.setEnabled(False)
        self.btn_run.setEnabled(False)
        self.btn_refresh.setEnabled(False)
        self.btn_backup_now.setEnabled(False)
        self.chk_close_after_launch.setEnabled(False)
        self.chk_launch_after_update.setEnabled(False)
        self.append_log("Closing Zen Updater after launching profiles...\n")
        QTimer.singleShot(max_delay_ms + 200, self.close)

    def _do_launch(self, prog, args, display_name):
        QProcess.startDetached(prog, args)
        self.append_log(f" - Launched {display_name}\n")

    def closeEvent(self, event):
        """Confirm before aborting an active update and cleanly wait on worker threads."""
        if self.process and self.process.state() != QProcess.ProcessState.NotRunning:
            reply = QMessageBox.question(
                self,
                "Operation in Progress",
                "An update or backup process is currently running. Stop it and exit?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.process.terminate()
            if not self.process.waitForFinished(2000):
                self.process.kill()
                self.process.waitForFinished(1000)

        for worker in (self.check_worker, self.app_check_worker, self.app_apply_worker, self.startup_timer_worker):
            if worker and worker.isRunning():
                worker.quit()
                worker.wait(1500)

        if self.test_notify_process and self.test_notify_process.state() != QProcess.ProcessState.NotRunning:
            self.test_notify_process.terminate()
            self.test_notify_process.waitForFinished(1000)

        if getattr(self, "_help_popover", None) is not None:
            self._help_popover.dismiss()
        super().closeEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            edges = self._chrome.edges_at(pos)
            if edges and self._chrome.start_resize(edges):
                event.accept()
                return
            if hasattr(self, "_header_bar") and self._header_bar.geometry().contains(pos):
                self._chrome.start_move(event.globalPosition().toPoint())
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        edges = self._chrome.edges_at(event.position().toPoint())
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._chrome.continue_move(event.globalPosition().toPoint())
        else:
            self.setCursor(self._chrome.cursor_for_edges(edges))
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._chrome.end_move()
        super().mouseReleaseEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Zen Browser Updater")
    app.setDesktopFileName("zen-updater")
    pal = app.palette()
    pal.setColor(QPalette.ColorRole.ToolTipBase, QColor("#232328"))
    pal.setColor(QPalette.ColorRole.ToolTipText, QColor(THEME["text"]))
    app.setPalette(pal)
    window = ZenUpdaterWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
