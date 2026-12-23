"""JSON persistence for alarm records."""

import json
import msvcrt
import os
from pathlib import Path
import time
from contextlib import contextmanager


def load(path):
    """Load alarms from *path*, returning an empty list if it is absent.

    Damaged or invalid JSON is left untouched and reported with a clear error.
    """
    file_path = Path(path)
    try:
        # utf-8-sig accepts ordinary UTF-8 and strips a leading BOM written by
        # tools such as Windows PowerShell's Set-Content.
        with file_path.open("r", encoding="utf-8-sig") as file:
            alarms = json.load(file)
    except FileNotFoundError:
        return []
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(f"Cannot read alarms from {file_path}: invalid JSON ({exc})") from exc

    if not isinstance(alarms, list):
        raise ValueError(f"Cannot read alarms from {file_path}: expected a JSON list")
    return alarms


@contextmanager
def _exclusive_lock(path):
    """Hold a Windows cross-process lock associated with a JSON file."""
    file_path = Path(path)
    lock_path = file_path.with_suffix(file_path.suffix + ".lock")
    with lock_path.open("a+b") as lock_file:
        lock_file.seek(0, os.SEEK_END)
        if lock_file.tell() == 0:
            lock_file.write(b"\0")
            lock_file.flush()
        while True:
            lock_file.seek(0)
            try:
                msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                time.sleep(0.05)
        try:
            yield
        finally:
            lock_file.seek(0)
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)


def _save_unlocked(path, alarms):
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


def save(path, alarms):
    """Write alarms via a temporary file while excluding concurrent writers."""
    with _exclusive_lock(path):
        _save_unlocked(path, alarms)


def update(path, updater):
    """Atomically load, modify, and save alarms under a cross-process lock.

    ``updater`` receives the current list and returns true if it changed it.
    The return value from this function is that same changed flag.
    """
    with _exclusive_lock(path):
        alarms = load(path)
        changed = bool(updater(alarms))
        if changed:
            _save_unlocked(path, alarms)
        return changed
