import argparse
import io
import os
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageOps

VERSION = "0.1.0"
INPUT_LIMIT = 25 * 1024 * 1024
PIXEL_LIMIT = 20_000_000


def load_picture(source):
    with source.open("rb") as file:
        raw = file.read(INPUT_LIMIT + 1)
    if len(raw) > INPUT_LIMIT:
        raise ValueError("input exceeds 25 MiB")
    with Image.open(io.BytesIO(raw), formats=("PNG", "JPEG")) as original:
        if original.width * original.height > PIXEL_LIMIT:
            raise ValueError("image exceeds 20 megapixels")
        if getattr(original, "n_frames", 1) != 1:
            raise ValueError("animated images are not supported")
        return ImageOps.exif_transpose(original)


def redact(source, boxes):
    with load_picture(source) as oriented:
        width, height = oriented.size
        if not 1 <= len(boxes) <= 100:
            raise ValueError("provide between 1 and 100 boxes")
        for x, y, w, h in boxes:
            if min(x, y) < 0 or min(w, h) <= 0 or x + w > width or y + h > height:
                raise ValueError(f"box outside {width}x{height} image")
        rgba = oriented.convert("RGBA")
        result = Image.new("RGB", oriented.size, "white")
        result.paste(rgba, (0, 0), rgba.getchannel("A"))
        for x, y, w, h in boxes:
            result.paste((0, 0, 0), (x, y, x + w, y + h))
        return result


def save_new(image, destination):
    temp = tempfile.NamedTemporaryFile(dir=destination.parent, suffix=".png", delete=False)
    staging = Path(temp.name)
    try:
        with temp:
            image.save(temp, format="PNG")
        os.link(staging, destination)
    finally:
        staging.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="maskshot", description="Cover screenshot regions with solid pixels.")
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("image", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--size", action="store_true", help="print dimensions after EXIF rotation without writing a file")
    parser.add_argument("--box", type=int, nargs=4, metavar=("X", "Y", "W", "H"),
                        action="append")
    args = parser.parse_args(argv)
    if args.size and (args.output or args.box):
        parser.error("--size cannot be combined with --output or --box")
    if not args.size and (not args.output or not args.box):
        parser.error("provide --output and at least one --box, or use --size")
    if args.output and args.output.suffix.lower() != ".png":
        parser.error("output filename must end in .png")
    try:
        if args.size:
            with load_picture(args.image) as picture:
                print(f"{picture.width}x{picture.height}")
            return 0
        picture = redact(args.image, args.box)
        save_new(picture, args.output)
    except FileExistsError:
        print("maskshot: output already exists", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"maskshot: {error}", file=sys.stderr)
        return 1
    except (OSError, Image.DecompressionBombError, SyntaxError):
        print("maskshot: could not read the image or write a new PNG", file=sys.stderr)
        return 1
    print(f"wrote a {picture.width}x{picture.height} PNG with {len(args.box)} masked region(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
