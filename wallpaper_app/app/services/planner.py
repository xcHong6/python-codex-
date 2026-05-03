from pathlib import Path

from app.schemas import WallpaperAnalysis


def analyze_image_for_wallpaper(image_path: Path) -> WallpaperAnalysis:
    """Return a default local analysis result.

    Future OpenAI integration point:
    call a vision model here to locate the subject, estimate safe crop bounds,
    and decide whether AI outpainting is needed before final resizing.
    """
    return WallpaperAnalysis()
