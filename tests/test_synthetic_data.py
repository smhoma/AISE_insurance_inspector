from __future__ import annotations

import json
import unittest
from pathlib import Path

from PIL import Image


class SyntheticDataTests(unittest.TestCase):
    def test_synthetic_dataset_has_10_cases_and_5_images_each(self):
        root = Path("synthetic_data")
        scenarios_path = root / "scenarios.json"
        self.assertTrue(scenarios_path.exists())

        scenarios = json.loads(scenarios_path.read_text(encoding="utf-8"))
        self.assertEqual(len(scenarios), 10)

        expected_angles = {"front", "rear", "left", "right", "top"}
        for scenario in scenarios:
            case_dir = root / scenario["case_id"]
            self.assertTrue((case_dir / "scenario.json").exists())
            self.assertTrue((case_dir / "transcript_en.txt").exists())
            self.assertTrue((case_dir / "transcript_fa.txt").exists())
            self.assertEqual({image["angle"] for image in scenario["images"]}, expected_angles)
            self.assertEqual(len(scenario["images"]), 5)

            for image_record in scenario["images"]:
                image_path = Path(image_record["path"])
                self.assertTrue(image_path.exists(), image_path)
                with Image.open(image_path) as image:
                    self.assertEqual(image.size, (1024, 1024))
                    self.assertEqual(image.mode, "RGB")
                self.assertEqual(image_record.get("generation", {}).get("provider"), "avalai")


if __name__ == "__main__":
    unittest.main()
