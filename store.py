"""JSON persistence for alarm records."""

import json
import os
from pathlib import Path


def load(path):
    """Load alarms from *path*, returning an empty list if it is absent.

    Damaged or invalid JSON is left untouched and reported with a clear error.
    """
    file_path = Path(path)
    try:
        with file_path.open("r", encoding="utf-8") as file:
            alarms = json.load(file)
    except FileNotFoundError:
        return []
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(f"Cannot read alarms from {file_path}: invalid JSON ({exc})") from exc

    if not isinstance(alarms, list):
        raise ValueError(f"Cannot read alarms from {file_path}: expected a JSON list")
    return alarms


def save(path, alarms):
    """Write alarms as JSON via a sibling temporary file, then replace target."""
    file_path = Path(path)
    temp_path = file_path.with_suffix(".tmp")
    try:
        with temp_path.open("w", encoding="utf-8", newline="\n") as file:
            json.dump(alarms, file, indent=2)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp_path, file_path)
    except BaseException:
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
