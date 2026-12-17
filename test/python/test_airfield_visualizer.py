"""An SVG generated from a layout preserves literal labels."""
import json
from pathlib import Path
import subprocess
import tempfile
import sys
import unittest
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.airfield_visualizer import generate_airfield_svg


class AirfieldVisualizerTests(unittest.TestCase):
    def test_invalid_runway_geometry_does_not_replace_the_existing_svg(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "layout.json"
            output = Path(tmp) / "airfield.svg"
            output.write_text("<svg>saved drawing</svg>", encoding="utf-8")
            for runway, field in (
                ({"heading": float("nan")}, "heading"),
                ({"lengthMeters": -1}, "lengthMeters"),
                ({"lengthMeters": float("inf")}, "lengthMeters"),
            ):
                with self.subTest(runway=runway):
                    source.write_text(json.dumps({"runways": [runway]}), encoding="utf-8")
                    result = subprocess.run(
                        [sys.executable, str(ROOT / "tools/airfield_visualizer.py"),
                         str(source), str(output)], cwd=tmp, capture_output=True,
                        text=True, timeout=10,
                    )
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn(field, result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertEqual(output.read_text(encoding="utf-8"), "<svg>saved drawing</svg>")

    def test_rejects_invalid_target_position_before_rendering(self):
        for field in ("x", "y"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, f"target.*{field}"):
                generate_airfield_svg({}, [{field: float("nan")}])

    def test_labels_are_svg_text(self):
        layout = {
            "name": "West & North",
            "icao": "A < B",
            "runways": [{"designator": "09 & 27"}],
            "stands": [{"id": "Gate < 5"}],
        }
        targets = [{"callsign": "T > 1"}]
        svg = ElementTree.fromstring(generate_airfield_svg(layout, targets))
        namespace = {"s": "http://www.w3.org/2000/svg"}
        actual = [node.text for node in svg.findall(".//s:text", namespace)]
        self.assertEqual(
            actual,
            ["West & North (A < B)", "09 & 27", "Gate < 5", "T > 1"],
        )


if __name__ == "__main__":
    unittest.main()
