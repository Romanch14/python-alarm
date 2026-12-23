"""Command line interface for the Windows alarm clock."""

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import alarm
import ringer
import store


ALARMS_PATH = Path(__file__).with_name("alarms.json")


def _read_alarms():
    records = store.load(ALARMS_PATH)
    for record in records:
        if not isinstance(record, dict) or not all(
            isinstance(record.get(key), str) for key in ("id", "label", "fire_at")
        ):
            raise ValueError("alarm file contains an invalid alarm record")
        try:
            datetime.fromisoformat(record["fire_at"])
        except ValueError as exc:
            raise ValueError("alarm file contains an invalid fire time") from exc
    return records


def _add(args):
    now = datetime.now()
    fire_at = alarm.next_fire(args.time, now)
    if not args.label:
        raise ValueError("add requires --label LABEL")
    records = _read_alarms()
    records.append({"id": uuid4().hex[:8], "label": args.label, "fire_at": fire_at.isoformat()})
    store.save(ALARMS_PATH, records)
    print(f"Added {args.label!r} for {fire_at:%Y-%m-%d %H:%M}.")


def _list(_args):
    records = _read_alarms()
    if not records:
        print("No alarms.")
        return
    for record in sorted(records, key=lambda item: item["fire_at"]):
        fire_at = datetime.fromisoformat(record["fire_at"])
        print(f"{record['id']}  {fire_at:%Y-%m-%d %H:%M}  {record['label']}")


def _remove(args):
    records = _read_alarms()
    remaining = [record for record in records if record["id"] != args.id]
    if len(remaining) == len(records):
        raise ValueError(f"no alarm with id {args.id!r}")
    store.save(ALARMS_PATH, remaining)
    print(f"Removed alarm {args.id}.")


def _run(_args):
    print("Watching for the next alarm. Press Ctrl+C to exit.")
    while True:
        records = _read_alarms()
        if not records:
            print("No alarms to run.")
            return

        now = datetime.now()
        upcoming = []
        missed = []
        for record in records:
            fire_at = datetime.fromisoformat(record["fire_at"])
            state = alarm.status(fire_at, now)
            if state == "missed":
                missed.append(record["id"])
            else:
                upcoming.append((fire_at, record))

        if missed:
            # Reload before saving so records added while this process waited
            # are retained.
            latest = _read_alarms()
            store.save(ALARMS_PATH, [r for r in latest if r["id"] not in missed])
            continue

        if upcoming:
            fire_at, record = min(upcoming, key=lambda pair: pair[0])
            if alarm.status(fire_at, now) == "due":
                action = ringer.ring(record["label"])
                # Ringing can last 30 seconds. Merge the result into a fresh
                # read so alarms added during that time are not overwritten.
                latest = _read_alarms()
                if any(item["id"] == record["id"] for item in latest):
                    if action == "s":
                        new_fire = alarm.snooze(datetime.now())
                        for item in latest:
                            if item["id"] == record["id"]:
                                item["fire_at"] = new_fire.isoformat()
                        store.save(ALARMS_PATH, latest)
                        print(f"Snoozed until {new_fire:%Y-%m-%d %H:%M:%S}.")
                    else:
                        store.save(ALARMS_PATH, [item for item in latest if item["id"] != record["id"]])
                        print("Alarm stopped and removed.")
                continue
        time.sleep(1)


def build_parser():
    parser = argparse.ArgumentParser(description="Manage one-shot local alarms.")
    commands = parser.add_subparsers(dest="command", required=True)

    add_parser = commands.add_parser("add", help="add an alarm at HH:MM")
    add_parser.add_argument("time", help="24-hour time, for example 07:30")
    add_parser.add_argument("--label", help="alarm label")
    add_parser.set_defaults(handler=_add)

    list_parser = commands.add_parser("list", help="list alarms")
    list_parser.set_defaults(handler=_list)

    remove_parser = commands.add_parser("remove", help="remove an alarm by ID")
    remove_parser.add_argument("id")
    remove_parser.set_defaults(handler=_remove)

    run_parser = commands.add_parser("run", help="wait for the next alarm")
    run_parser.set_defaults(handler=_run)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.handler(args)
    except KeyboardInterrupt:
        print("\nAlarm runner stopped.")
        return 130
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
