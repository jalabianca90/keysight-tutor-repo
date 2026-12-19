import os
import json
from model import InputMode
import theme

SETTINGS_FILE_PATH = "settings.json"

DEFAULT_SETTINGS = {
    "theme": "monkey_dark",
    "zen_typing": False,
    "finger_zones": True,
    "live_heatmap": False,
    "heat_bars": False,
    "flash_release_ms": 280,
    "other_flash_release_ms": 0,
    "pulse_target": False,
    "error_shake": True,
    "caret_style": "line",
    "default_input_mode": InputMode.MODE_A,
    "use_punctuation": False,
    "use_numbers": False,
}


def load_settings():
    """Load persisted user settings from settings.json, falling back to defaults."""
    settings = dict(DEFAULT_SETTINGS)
    if os.path.exists(SETTINGS_FILE_PATH):
        try:
            with open(SETTINGS_FILE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                for key, default_val in DEFAULT_SETTINGS.items():
                    if key in data:
                        settings[key] = data[key]
        except Exception:
            pass

    # Validate theme
    if settings.get("theme") not in theme.THEMES:
        settings["theme"] = "monkey_dark"

    # Validate input mode value
    valid_modes = (InputMode.MODE_A, InputMode.MODE_B, InputMode.MODE_C)
    if settings.get("default_input_mode") not in valid_modes:
        settings["default_input_mode"] = InputMode.MODE_A

    # Validate caret style
    valid_carets = ("line", "block", "underline")
    if settings.get("caret_style") not in valid_carets:
        settings["caret_style"] = "line"

    for bool_key in (
        "zen_typing", "finger_zones", "live_heatmap", "heat_bars",
        "pulse_target", "error_shake", "use_punctuation", "use_numbers",
    ):
        settings[bool_key] = bool(settings.get(bool_key, DEFAULT_SETTINGS[bool_key]))

    try:
        settings["flash_release_ms"] = max(0, min(1500, int(settings.get("flash_release_ms", 280))))
    except Exception:
        settings["flash_release_ms"] = 280
    try:
        settings["other_flash_release_ms"] = max(0, min(1500, int(settings.get("other_flash_release_ms", 0))))
    except Exception:
        settings["other_flash_release_ms"] = 0
    return settings


def save_settings(settings):
    """Persist settings dict to settings.json."""
    to_save = {k: settings.get(k, v) for k, v in DEFAULT_SETTINGS.items()}
    try:
        with open(SETTINGS_FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(to_save, f, indent=4)
    except Exception as e:
        print(f"Failed to save settings: {e}")
