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
    _validate_records(records)
    return records


def _validate_records(records):
    for record in records:
        if not isinstance(record, dict) or not all(
            isinstance(record.get(key), str) for key in ("id", "label", "fire_at")
        ):
            raise ValueError("alarm file contains an invalid alarm record")
        try:
            datetime.fromisoformat(record["fire_at"])
        except ValueError as exc:
            raise ValueError("alarm file contains an invalid fire time") from exc


def _add(args):
    now = datetime.now()
    fire_at = alarm.next_fire(args.time, now)
    if not args.label:
        raise ValueError("add requires --label LABEL")
    record = {"id": uuid4().hex[:8], "label": args.label, "fire_at": fire_at.isoformat()}

    def add_record(records):
        _validate_records(records)
        records.append(record)
        return True

    store.update(ALARMS_PATH, add_record)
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
    def remove_record(records):
        _validate_records(records)
        remaining = [record for record in records if record["id"] != args.id]
        if len(remaining) == len(records):
            raise ValueError(f"no alarm with id {args.id!r}")
        records[:] = remaining
        return True

    store.update(ALARMS_PATH, remove_record)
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
            missed_times = {
                record["id"]: record["fire_at"]
                for record in records
                if record["id"] in missed
            }

            def remove_missed(latest):
                _validate_records(latest)
                kept = [
                    item for item in latest
                    if not (
                        item["id"] in missed_times
                        and item["fire_at"] == missed_times[item["id"]]
                    )
                ]
                changed = len(kept) != len(latest)
                latest[:] = kept
                return changed

            store.update(ALARMS_PATH, remove_missed)
            continue

        if upcoming:
            fire_at, record = min(upcoming, key=lambda pair: pair[0])
            if alarm.status(fire_at, now) == "due":
                action = ringer.ring(record["label"])
                outcome = {"changed": False, "snoozed_until": None}

                def apply_ring_result(latest):
                    _validate_records(latest)
                    current = next(
                        (item for item in latest if item["id"] == record["id"]), None
                    )
                    if current is None or current["fire_at"] != record["fire_at"]:
                        return False
                    if action == "s":
                        new_fire = alarm.snooze(datetime.now())
                        current["fire_at"] = new_fire.isoformat()
                        outcome["snoozed_until"] = new_fire
                    else:
                        latest.remove(current)
                    outcome["changed"] = True
                    return True

                store.update(ALARMS_PATH, apply_ring_result)
                if outcome["snoozed_until"] is not None:
                    print(f"Snoozed until {outcome['snoozed_until']:%Y-%m-%d %H:%M:%S}.")
                elif outcome["changed"]:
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
