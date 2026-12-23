import json
import tempfile
import unittest
from pathlib import Path

from store import load, save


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


if __name__ == "__main__":
    unittest.main()
