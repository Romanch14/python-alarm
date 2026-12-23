import unittest
from datetime import datetime, timedelta

from alarm import next_fire, snooze, status


class NextFireTests(unittest.TestCase):
    def test_past_time_means_tomorrow(self):
        now = datetime(2026, 6, 1, 10, 30, 45)
        self.assertEqual(next_fire("10:30", now), datetime(2026, 6, 2, 10, 30))

    def test_exactly_now_is_today(self):
        now = datetime(2026, 6, 1, 10, 30)
        self.assertEqual(next_fire("10:30", now), now)

    def test_invalid_time_is_rejected(self):
        now = datetime(2026, 6, 1, 10, 30)
        for value in ("24:00", "12:60", "7:05", "noon"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                next_fire(value, now)

    def test_past_time_rolls_over_year(self):
        now = datetime(2026, 12, 31, 23, 59)
        self.assertEqual(next_fire("00:01", now), datetime(2027, 1, 1, 0, 1))


class StatusTests(unittest.TestCase):
    def test_waiting_due_and_missed_boundary(self):
        fire_at = datetime(2026, 6, 1, 10, 30)
        self.assertEqual(status(fire_at, fire_at - timedelta(seconds=1)), "waiting")
        self.assertEqual(status(fire_at, fire_at), "due")
        self.assertEqual(status(fire_at, fire_at + timedelta(minutes=5)), "due")
        self.assertEqual(status(fire_at, fire_at + timedelta(minutes=5, microseconds=1)), "missed")

    def test_snooze_is_five_minutes(self):
        now = datetime(2026, 6, 1, 10, 30, 12)
        self.assertEqual(snooze(now), now + timedelta(minutes=5))


if __name__ == "__main__":
    unittest.main()
