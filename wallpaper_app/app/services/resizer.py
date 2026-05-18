from pathlib import Path

from PIL import Image


def resize_and_save_png(image: Image.Image, output_path: Path, width: int, height: int) -> Path:
    if image.mode not in ("L", "RGB", "RGBA"):
        image = image.convert("RGBA" if "A" in image.getbands() else "RGB")

    if image.size == (width, height):
        resized = image
    else:
        resized = image.resize((width, height), Image.Resampling.LANCZOS)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    resized.save(output_path, format="PNG")
    return output_path
