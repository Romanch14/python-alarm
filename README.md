# CLI Alarm Clock

## Requirements

- Windows and Python 3.8 or newer.
- Standard library only.

## Scope

Manage one-shot alarms in a local JSON file. Each alarm uses a 24-hour `HH:MM` time and a label. A time already passed today is scheduled for tomorrow. The runner checks every second, starts the next upcoming alarm, and removes alarms more than five minutes late without ringing them. During ringing, press **S** to snooze for five minutes or **Q** to stop. Ringing stops automatically after 30 seconds.

## Run

From this directory:

```powershell
python cli.py add 09:30 --label Tea
python cli.py list
python cli.py remove ALARM_ID
python cli.py run
```

`list` displays each alarm's ID, scheduled date and time, and label. `run` stays in the foreground; press Ctrl+C to exit. Alarm data is saved in `alarms.json` beside `cli.py`.

## Design decisions

- Python standard library, with JSON for local storage.
- Writes use a temporary file and replace the JSON file. CLI updates use a Windows file lock to coordinate concurrent writers.
- Time calculations receive explicit datetimes in `alarm.py`, which keeps them independent of direct system-clock reads.

## Known limits

- The runner must remain open; alarms do not run as a background service.
- Alarm sound uses Windows `winsound`, and key input uses `msvcrt`.
- There are no recurring alarms, custom sounds, or GUI controls.
- The JSON file is checked for valid JSON and alarm record fields, but there is no recovery or backup system for damaged data.

## How AI was used

Codex helped draft the implementation, tests, and this README from the requested behavior. The listed commands and limits describe the current code.

## Next steps

- Add CLI and ringer tests.
- Decide how duplicate IDs and simultaneous `run` sessions should be handled.
- Try the commands and keyboard controls on the target Windows terminal.
