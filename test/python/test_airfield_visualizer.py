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

    def test_malformed_layout_shape_fails_with_cli_diagnostic(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"layout.json"
            output=Path(tmp)/"drawing.svg"
            output.write_text("previous drawing")
            for layout in ([],None,{"runways":{}},{"runways":[1]},{"stands":None}):
                with self.subTest(layout=layout):
                    source.write_text(json.dumps(layout))
                    result=subprocess.run([sys.executable,str(ROOT/"tools/airfield_visualizer.py"),
                        str(source),str(output)],capture_output=True,text=True,timeout=10)
                    self.assertEqual(result.returncode,1)
                    self.assertIn("layout",result.stderr)
                    self.assertNotIn("Traceback",result.stderr)
                    self.assertEqual(output.read_text(),"previous drawing")

    def test_rejects_invalid_target_position_before_rendering(self):
        for field in ("x", "y"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, f"target.*{field}"):
                generate_airfield_svg({}, [{field: float("nan")}])

    def test_viewport_requires_positive_dimensions(self):
        for axis in ("width", "height"):
            for invalid in (0, -1, float("nan"), float("inf"), True):
                with self.subTest(axis=axis, value=invalid):
                    with self.assertRaisesRegex(ValueError, axis):
                        generate_airfield_svg({}, **{axis: invalid})

    def test_custom_viewport_matches_svg_canvas_and_target_origin(self):
        root = ElementTree.fromstring(generate_airfield_svg({}, [{"x": 0, "y": 0}], width=640, height=480))
        self.assertEqual(root.attrib["viewBox"], "0 0 640 480")
        self.assertEqual((root.attrib["width"], root.attrib["height"]), ("640", "480"))
        target = root.find(".//{http://www.w3.org/2000/svg}circle")
        self.assertEqual((target.attrib["cx"], target.attrib["cy"]), ("320.0", "240.0"))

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
