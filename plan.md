# CLI Alarm Clock Plan

## Scope
Build a standard-library-only Windows CLI alarm clock. Users can add multiple one-shot alarms, list them, remove them, and run the next upcoming alarm. Only one alarm runs at a time. Check the clock every second. Input format is `HH:MM`; a time already passed today means tomorrow. Snooze is 5 minutes. An alarm more than 5 minutes late is missed. Store alarms as JSON; no database or web access.

## Decisions and reasons
- One-shot alarms in a list: supports multiple reminders while keeping each alarm simple.
- `run` chooses the next upcoming alarm: avoids requiring an ID to start the common case.
- One active alarm: keeps ringing and snooze behavior unambiguous.
- One-second checks: matches requested timing without extra dependencies.
- JSON file storage: simple local persistence using the standard library.
- Separate alarm, storage, ringer, and CLI modules: keeps responsibilities clear and fits the short build window.

## Known limits
- Alarm runs only while the CLI process is open; no background service or startup scheduling.
- Sleep, shutdown, or clock changes can delay or affect alarms; missed alarms are identified using the 5-minute rule.
- Terminal/beep audio availability depends on Windows and terminal settings.
- No recurring alarms, custom sounds, or multiple simultaneous active alarms.

## Build order
1. `store.py`: load/save JSON safely; initialize empty storage.
2. `alarm.py`: parse times, calculate next occurrence, choose next alarm, apply missed and snooze rules.
3. `ringer.py`: ring and stop behavior.
4. `cli.py`: add/list/remove/run commands and user-facing validation.
5. `test_store.py` and `test_alarm.py`: cover persistence, time parsing, next-up selection, snooze, and missed alarms.

## Files
- `alarm.py`
- `store.py`
- `ringer.py`
- `cli.py`
- `test_alarm.py`
- `test_store.py`
- `alarms.json` (initially empty list)
- `alarms.tmp` (temporary storage file placeholder)
- `.gitignore` (ignores Python cache files)
