import os
import json
from model import InputMode

SETTINGS_FILE_PATH = "settings.json"

DEFAULT_SETTINGS = {
    "zen_typing": False,
    "finger_zones": False,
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

    # Validate input mode value
    valid_modes = (InputMode.MODE_A, InputMode.MODE_B, InputMode.MODE_C)
    if settings.get("default_input_mode") not in valid_modes:
        settings["default_input_mode"] = InputMode.MODE_A

    settings["zen_typing"] = bool(settings.get("zen_typing", False))
    settings["finger_zones"] = bool(settings.get("finger_zones", False))
    settings["use_punctuation"] = bool(settings.get("use_punctuation", False))
    settings["use_numbers"] = bool(settings.get("use_numbers", False))
    return settings


def save_settings(settings):
    """Persist settings dict to settings.json."""
    to_save = {k: settings.get(k, v) for k, v in DEFAULT_SETTINGS.items()}
    try:
        with open(SETTINGS_FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(to_save, f, indent=4)
    except Exception as e:
        print(f"Failed to save settings: {e}")
