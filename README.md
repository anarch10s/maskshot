# maskshot

Cover the parts of a screenshot you don't want to send. The exported PNG
stores black pixels, not a removable layer or a blur.

```console
$ python -m pip install .
$ python demo.py
$ maskshot example.png -o share.png --box 9 37 200 21
wrote a 360x100 PNG with 1 masked region(s)
```

![Before and after: maskshot covers the session line in a synthetic screenshot](maskshot-demo.png)

Use `maskshot image.jpg --size` to see the dimensions after EXIF rotation.
Coordinates are `x y width height` from the top left after rotation.
Repeat `--box` for more regions. PNG/JPEG input, one frame only, up to
25 MiB and 20 megapixels. The command flattens transparency and leaves
out the source metadata. It writes a new PNG without overwriting a file.
The destination filesystem must support hard links.

No network calls. It does not find sensitive text for you; inspect the
output before sharing. Run the tests with `python -m unittest -v`.
