"""
Tiny logging helper. Every pipeline step calls log() so you have a
timestamped trace of what the app did — which queries it ran, how many
sources it found, when extraction started/finished, and any errors.
This trace is written both to the console and to run.log.
"""

import datetime
import os

LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "run.log")


def log(step: str, message: str):
    """Print a log line and append it to run.log."""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] [{step}] {message}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")
