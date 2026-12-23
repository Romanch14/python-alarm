import multiprocessing
import tempfile
import unittest
from pathlib import Path

from store import load, save


def _append_concurrently(path, worker_id, count):
    from store import update

    for number in range(count):
        record = {"id": f"{worker_id}-{number}"}

        def append_record(alarms):
            alarms.append(record)
            return True

        update(path, append_record)


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "alarms.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_missing_file_means_no_alarms(self):
        self.assertEqual(load(self.path), [])

    def test_save_and_load_json(self):
        alarms = [{"id": "a1", "time": "08:30"}]
        save(self.path, alarms)
        self.assertEqual(load(self.path), alarms)
        self.assertFalse(self.path.with_suffix(".tmp").exists())

    def test_damaged_file_reports_error_and_stays_unchanged(self):
        original = b'{"alarms": [broken json\n'
        self.path.write_bytes(original)

        with self.assertRaisesRegex(ValueError, "Cannot read alarms.*invalid JSON"):
            load(self.path)

        self.assertEqual(self.path.read_bytes(), original)

    def test_valid_json_with_wrong_top_level_type_reports_error_unchanged(self):
        original = b'{"time": "08:30"}'
        self.path.write_bytes(original)

        with self.assertRaisesRegex(ValueError, "expected a JSON list"):
            load(self.path)

        self.assertEqual(self.path.read_bytes(), original)

    def test_concurrent_updates_preserve_every_alarm(self):
        worker_count = 3
        alarms_per_worker = 8
        workers = [
            multiprocessing.Process(
                target=_append_concurrently,
                args=(str(self.path), worker_id, alarms_per_worker),
            )
            for worker_id in range(worker_count)
        ]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(15)

        self.assertTrue(all(not worker.is_alive() for worker in workers))
        self.assertTrue(all(worker.exitcode == 0 for worker in workers))
        alarms = load(self.path)
        self.assertEqual(len(alarms), worker_count * alarms_per_worker)


if __name__ == "__main__":
    unittest.main()
