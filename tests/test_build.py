import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build_data.py"
DISPLAY_DATA = ROOT / "data" / "service-display-data.json"
HEADER = "service_id,name,duration_min,price,available_slot\n"
ROW = "TEST-0001,Test fixture,10,12,09:00\n"
DISPLAY_NAMES = [
    "Haircut & Styling", "AC Repair & Maintenance", "Car Washing",
    "Plumbing Service", "Electrical Repair", "Home Cleaning",
    "Laptop Repair", "Mobile Repair", "Bike Servicing",
    "Interior Painting", "Photography", "Refrigerator Repair",
    "Washing Machine Repair", "Furniture Repair", "Pest Control",
    "Water Purifier Service", "Garden Maintenance", "Sofa Cleaning",
    "CCTV Installation", "Computer Installation", "Fitness Training",
    "Beauty & Spa", "Event Decoration", "Home Appliance Repair",
]


class BuildDataTests(unittest.TestCase):
    def run_build(self, source, output, mock=None):
        command = [
            sys.executable,
            str(BUILD),
            "--input",
            str(source),
            "--output",
            str(output),
        ]
        if mock is not None:
            command.extend(["--mock", str(mock)])
        return subprocess.run(command, capture_output=True, text=True, check=False)

    def test_build_preserves_all_rows_and_verifies_reference(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "services.json"
            result = self.run_build(ROOT / "working" / "practice-data.csv", output)
            self.assertEqual(result.returncode, 0, result.stderr)
            actual = json.loads(output.read_text(encoding="utf-8"))
            reference = json.loads((ROOT / "original" / "mock-input.json").read_text(encoding="utf-8"))
            self.assertEqual(actual, reference)
            self.assertEqual(len(actual), 24)
            self.assertEqual(actual[0], {
                "service_id": "SERVICE-0001",
                "name": "Sample A",
                "duration_min": 84,
                "price": 306,
                "available_slot": "11:00",
            })
            self.assertIsInstance(actual[0]["service_id"], str)
            self.assertEqual(sum(row["name"] == "Sample A" for row in actual), 6)

    def test_synthetic_display_catalogue_covers_every_source_id(self):
        source = json.loads((ROOT / "original" / "mock-input.json").read_text(encoding="utf-8"))
        display = json.loads(DISPLAY_DATA.read_text(encoding="utf-8"))
        self.assertEqual(set(display), {row["service_id"] for row in source})
        self.assertEqual([display[row["service_id"]]["display_name"] for row in source], DISPLAY_NAMES)
        self.assertEqual(len({entry["display_name"] for entry in display.values()}), 24)
        for entry in display.values():
            self.assertTrue(entry["category"])
            self.assertTrue(entry["description"])
            self.assertTrue(entry["icon"])

    def test_invalid_fixtures_are_rejected_with_actionable_errors(self):
        cases = [
            ("missing file", None, "input file not found"),
            ("empty file", "", "empty or has no header"),
            ("header only", HEADER, "no service rows"),
            ("missing field", HEADER + "TEST-0001,Test fixture,10,12\n", "malformed row"),
            ("blank field", HEADER + "TEST-0001,,10,12,09:00\n", "blank required field"),
            ("duplicate ID", HEADER + ROW + ROW.replace("TEST-0001", "TEST-0001"), "duplicate service_id"),
            ("invalid time", HEADER + ROW.replace("09:00", "24:00"), "valid 24-hour"),
            ("zero duration", HEADER + ROW.replace(",10,", ",0,"), "greater than zero"),
            ("negative duration", HEADER + ROW.replace(",10,", ",-1,"), "greater than zero"),
            ("fractional duration", HEADER + ROW.replace(",10,", ",1.5,"), "whole number"),
            ("malformed CSV quoting", HEADER + 'TEST-0001,"Test fixture,10,12,09:00\n', "malformed CSV"),
            ("invalid price", HEADER + ROW.replace(",12,", ",free,"), "price must be"),
            ("negative price", HEADER + ROW.replace(",12,", ",-1,"), "nonnegative"),
            ("unexpected column", HEADER.rstrip() + ",extra\n" + ROW.rstrip() + ",x\n", "invalid CSV header"),
        ]
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            for name, content, message in cases:
                with self.subTest(case=name):
                    source = folder / "input.csv"
                    output = folder / "services.json"
                    if content is None:
                        source.unlink(missing_ok=True)
                    else:
                        source.write_text(content, encoding="utf-8")
                    result = self.run_build(source, output)
                    self.assertNotEqual(result.returncode, 0, result.stdout)
                    self.assertIn(message, result.stderr)
                    self.assertFalse(output.exists())

    def test_zero_duration_named_fixture_is_explicitly_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "services.json"
            result = self.run_build(ROOT / "tests" / "fixtures" / "duration-zero.csv", output)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("duration_min must be greater than zero", result.stderr)
            self.assertFalse(output.exists())

    def test_missing_mock_and_mismatched_mock_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            source = folder / "input.csv"
            source.write_text(HEADER + ROW, encoding="utf-8")
            output = folder / "services.json"
            missing = self.run_build(source, output, folder / "missing.json")
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn("comparison JSON not found", missing.stderr)
            mock = folder / "mock.json"
            mock.write_text(json.dumps([{
                "service_id": "TEST-0001",
                "name": "Different",
                "duration_min": 10,
                "price": 12,
                "available_slot": "09:00",
            }]), encoding="utf-8")
            mismatch = self.run_build(source, output, mock)
            self.assertNotEqual(mismatch.returncode, 0)
            self.assertIn("comparison mismatch", mismatch.stderr)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
