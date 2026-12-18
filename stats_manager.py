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

def compute_stats_summary(recent_limit=12, chart_limit=20):
    """Compute aggregate stats summary from session_logs.json."""
    logs = load_session_logs()
    if not logs:
        return {
            "total_tests": 0,
            "avg_wpm": 0.0,
            "top_wpm": 0.0,
            "avg_acc": 100.0,
            "top_errors": [],
            "error_counts": {},
            "recent_tests": [],
            "chart_tests": [],
        }

    total_tests = len(logs)
    wpms = [log.get("wpm", 0.0) for log in logs]
    accs = [log.get("accuracy", 100.0) for log in logs]

    avg_wpm = sum(wpms) / total_tests if total_tests > 0 else 0.0
    top_wpm = max(wpms) if wpms else 0.0
    avg_acc = sum(accs) / total_tests if total_tests > 0 else 100.0

    # Aggregate key error frequencies (normalize single chars to uppercase for heatmap accuracy)
    error_counts = {}
    for log in logs:
        err_map = log.get("error_map", {})
        for target, pressed_dict in err_map.items():
            cnt = sum(pressed_dict.values())
            norm_key = target.upper() if len(target) == 1 else target
            error_counts[norm_key] = error_counts.get(norm_key, 0) + cnt

    top_errors = sorted(
        [(k, v) for k, v in error_counts.items() if k != "[overflow]"],
        key=lambda item: item[1],
        reverse=True,
    )[:8]
    recent_tests = list(reversed(logs[-recent_limit:]))
    chart_tests = list(logs[-chart_limit:])

    return {
        "total_tests": total_tests,
        "avg_wpm": round(avg_wpm, 1),
        "top_wpm": round(top_wpm, 1),
        "avg_acc": round(avg_acc, 1),
        "top_errors": top_errors,
        "error_counts": error_counts,
        "recent_tests": recent_tests,
        "chart_tests": chart_tests,
    }
