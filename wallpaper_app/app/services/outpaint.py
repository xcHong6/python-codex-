from pathlib import Path


def outpaint_image(image_path: Path, *args, **kwargs) -> Path:
    """Return the original image path in the first local version.

    Future OpenAI integration point:
    call an image model here to extend canvas edges when the planner determines
    that center cropping would remove important content.
    """
    return image_path
