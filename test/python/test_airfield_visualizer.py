"""An SVG generated from a layout preserves literal labels."""
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.airfield_visualizer import generate_airfield_svg


class AirfieldVisualizerTests(unittest.TestCase):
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
