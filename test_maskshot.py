import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from PIL import Image, PngImagePlugin

from maskshot import main, redact, save_new


class MaskshotTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.src = Path(self.folder.name) / "in.png"
        self.out = Path(self.folder.name) / "out.png"
        data = PngImagePlugin.PngInfo()
        data.add_text("note", "example private field")
        Image.new("RGB", (8, 8), "red").save(self.src, pnginfo=data)

    def test_redaction_is_opaque_and_metadata_is_gone(self):
        before = self.src.read_bytes()
        save_new(redact(self.src, [(1, 1, 2, 3)]), self.out)
        with Image.open(self.out) as result:
            self.assertEqual(result.mode, "RGB")
            self.assertEqual(result.getpixel((2, 3)), (0, 0, 0))
            self.assertEqual(result.getpixel((3, 3)), (255, 0, 0))
            self.assertEqual(result.info, {})
        self.assertEqual(self.src.read_bytes(), before)

    def test_original_cannot_be_overwritten(self):
        before = self.src.read_bytes()
        with self.assertRaises(FileExistsError):
            save_new(redact(self.src, [(0, 0, 1, 1)]), self.src)
        self.assertEqual(self.src.read_bytes(), before)

    def test_out_of_bounds(self):
        with self.assertRaises(ValueError):
            redact(self.src, [(7, 7, 2, 2)])

    def test_transparent_pixels_are_flattened(self):
        Image.new("RGBA", (8, 8), (12, 34, 56, 0)).save(self.src)
        result = redact(self.src, [(0, 0, 1, 1)])
        self.assertEqual(result.getpixel((7, 7)), (255, 255, 255))
        self.assertEqual(result.getpixel((0, 0)), (0, 0, 0))

    def test_size_reports_exif_oriented_dimensions_without_output(self):
        jpeg = self.src.with_suffix(".jpg")
        image = Image.new("RGB", (8, 5), "red")
        exif = image.getexif()
        exif[274] = 6
        image.save(jpeg, exif=exif)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main([str(jpeg), "--size"]), 0)
        self.assertEqual(output.getvalue(), "5x8\n")
        self.assertEqual(redact(jpeg, [(4, 7, 1, 1)]).getpixel((4, 7)), (0, 0, 0))
