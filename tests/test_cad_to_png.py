"""Run with Python, ezdxf, matplotlib and Pillow in an isolated environment."""

import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image
import numpy as np

SCRIPT = Path(__file__).resolve().parents[1] / "skills/my-cad-to-png/scripts/cad_to_png.py"


class CadExportTest(unittest.TestCase):
    def test_giant(self):
        with TemporaryDirectory() as tmp:
            env = patch.dict(os.environ, MPLCONFIGDIR=tmp, XDG_CACHE_HOME=tmp)
            env.start()
            self.addCleanup(env.stop)
            import ezdxf

            source = Path(tmp) / "细节 图.dxf"
            output = source.with_suffix(".png")
            doc = ezdxf.new()
            model = doc.modelspace()
            model.add_lwpolyline([(0, 0), (1000, 0), (1000, 10), (0, 10)], close=True)
            model.add_line((0, 5), (1000, 5))
            model.add_line((500, 0), (500, 10))
            for x in (900, 900.2):
                model.add_line((x, 6), (x, 9))
            model.add_point((100, 8))
            model.add_circle((200, 8), 1)
            model.add_text("A12", height=1, dxfattribs={"insert": (300, 7)})
            doc.saveas(source)

            command = [sys.executable, str(SCRIPT), str(source), str(output)]
            subprocess.run(command + ["--giant"], check=True)
            with Image.open(output) as image:
                self.assertEqual(image.size, (40000, 400))
                pixels = np.asarray(image.convert("L"))
                # Continuous strokes across both tile axes, including partial tiles.
                self.assertTrue((pixels[198:202, 1820:38180].max(axis=0) > 50).all())
                self.assertTrue((pixels[20:380, 19998:20002].max(axis=1) > 50).all())
                # Fixed-size point, curved outline and filled glyphs in separate regions.
                self.assertGreater(pixels[87:95, 5450:5460].max(), 0)
                self.assertGreater(np.count_nonzero(pixels[48:132, 9040:9140]), 100)
                self.assertGreater(np.count_nonzero(pixels[48:132, 12720:12860]), 100)
                # Two strokes only 0.02% of the drawing width apart.
                strokes = np.flatnonzero(pixels[100, 34530:34570] > 50)
                self.assertEqual(np.count_nonzero(np.diff(strokes) > 1), 1)

            original = output.read_bytes()
            result = subprocess.run(command, capture_output=True)
            self.assertIn(b"already exists", result.stderr)
            self.assertEqual(original, output.read_bytes())
            subprocess.run(command[:3] + [str(Path(tmp) / "small.png"), "--width", "1234"],
                           check=True)
            with Image.open(Path(tmp) / "small.png") as small:
                self.assertEqual(small.size, (1234, 12))

            for name, width in [(None, 10000), ("small", 2000), ("medium", 5000),
                                ("large", 10000), ("detail", 20000), ("giant", 40000)]:
                with self.subTest(size=name):
                    target = Path(tmp) / f"preset-{name}.png"
                    options = ["--size", name] if name else []
                    subprocess.run(command[:3] + [str(target)] + options, check=True)
                    with Image.open(target) as image:
                        self.assertEqual(image.size, (width, width // 100))
                        image.verify()

            for options in (["--size", "invalid"], ["--size", "small", "--giant"],
                            ["--size", "medium", "--width", "5000"]):
                target = Path(tmp) / "invalid.png"
                result = subprocess.run(command[:3] + [str(target)] + options, capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
