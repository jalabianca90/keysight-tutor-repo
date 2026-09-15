import os
import json
import datetime

LOGS_FILE_PATH = "session_logs.json"

def load_session_logs():
    """Load session logs from json file."""
    if not os.path.exists(LOGS_FILE_PATH):
        return []
    try:
        with open(LOGS_FILE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def save_test_result(wpm, accuracy, duration_sec, error_map=None, test_category="time", target_val=15):
    """Save a completed test result into session_logs.json."""
    logs = load_session_logs()
    entry = {
        "test_category": test_category,
        "target_val": target_val,
        "duration_sec": round(float(duration_sec), 2),
        "wpm": round(float(wpm), 2),
        "accuracy": round(float(accuracy), 2),
        "errors": sum(sum(pressed.values()) for pressed in error_map.values()) if error_map else 0,
        "error_map": error_map or {},
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    logs.append(entry)
    try:
        with open(LOGS_FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(logs, f, indent=4)
    except Exception as e:
        print(f"Failed to save session log: {e}")

def compute_stats_summary():
    """Compute aggregate stats summary from session_logs.json."""
    logs = load_session_logs()
    if not logs:
        return {
            "total_tests": 0,
            "avg_wpm": 0.0,
            "top_wpm": 0.0,
            "avg_acc": 100.0,
            "top_errors": [],
            "recent_tests": []
        }

    total_tests = len(logs)
    wpms = [log.get("wpm", 0.0) for log in logs]
    accs = [log.get("accuracy", 100.0) for log in logs]

    avg_wpm = sum(wpms) / total_tests if total_tests > 0 else 0.0
    top_wpm = max(wpms) if wpms else 0.0
    avg_acc = sum(accs) / total_tests if total_tests > 0 else 100.0

    # Aggregate key error frequencies
    error_counts = {}
    for log in logs:
        err_map = log.get("error_map", {})
        for target, pressed_dict in err_map.items():
            cnt = sum(pressed_dict.values())
            error_counts[target] = error_counts.get(target, 0) + cnt

    top_errors = sorted(error_counts.items(), key=lambda item: item[1], reverse=True)[:5]
    recent_tests = list(reversed(logs[-5:]))

    return {
        "total_tests": total_tests,
        "avg_wpm": round(avg_wpm, 1),
        "top_wpm": round(top_wpm, 1),
        "avg_acc": round(avg_acc, 1),
        "top_errors": top_errors,
        "recent_tests": recent_tests
    }
