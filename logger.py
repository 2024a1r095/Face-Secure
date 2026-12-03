import csv, os
from datetime import datetime
import config

def log_entry(name, status, snapshot=""):
    os.makedirs(os.path.dirname(config.LOG_FILE), exist_ok=True)
    new = not os.path.exists(config.LOG_FILE)
    with open(config.LOG_FILE, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "time", "name", "status", "snapshot"])
        now = datetime.now()
        w.writerow([now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S"), name, status, snapshot])
