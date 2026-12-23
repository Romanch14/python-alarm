"""Windows console alarm ringer."""

import msvcrt
import time
import winsound


def ring(label: str) -> str:
    """Ring for up to 30 seconds; return ``s`` to snooze or ``q`` to stop.

    Keys other than ``s`` and ``q`` are ignored. The alarm tone is emitted in
    short beeps so keyboard input is checked regularly.
    """
    print(f"Alarm: {label} — press S to snooze or Q to stop.")
    deadline = time.monotonic() + 30

    while time.monotonic() < deadline:
        while msvcrt.kbhit():
            key = msvcrt.getwch().lower()
            if key == "s":
                return "s"
            if key == "q":
                return "q"

        remaining_ms = int((deadline - time.monotonic()) * 1000)
        if remaining_ms <= 0:
            break
        winsound.Beep(880, min(500, remaining_ms))

    return "q"
