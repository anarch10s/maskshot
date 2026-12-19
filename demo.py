from PIL import Image, ImageDraw


with Image.new("RGB", (360, 100), "#f8f8f8") as canvas:
    draw = ImageDraw.Draw(canvas)
    draw.text((12, 12), "SYNTHETIC SCREENSHOT", fill="#303030")
    draw.text((12, 42), "Session: example_secret", fill="#303030")
    draw.text((12, 70), "HTTP 403 Forbidden", fill="#303030")
    with open("example.png", "xb") as file:
        canvas.save(file, "PNG")
