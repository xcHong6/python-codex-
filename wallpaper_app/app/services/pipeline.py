from pathlib import Path

from PIL import Image

from app.config import OUTPUT_DIR, TARGET_HEIGHT, TARGET_WIDTH
from app.schemas import PipelineResult
from app.services.cropper import center_crop_to_aspect_ratio
from app.services.image_utils import unique_output_path
from app.services.outpaint import outpaint_image
from app.services.planner import analyze_image_for_wallpaper
from app.services.resizer import resize_and_save_png


def process_image_to_wallpaper(source_path: Path) -> PipelineResult:
    try:
        analysis = analyze_image_for_wallpaper(source_path)
        working_path = source_path

        if analysis.needs_outpaint:
            working_path = outpaint_image(source_path)

        with Image.open(working_path) as image:
            original_width, original_height = image.size
            has_alpha = image.mode in ("RGBA", "LA") or (
                image.mode == "P" and "transparency" in image.info
            )
            normalized = image.convert("RGBA" if has_alpha else "RGB")
            cropped = center_crop_to_aspect_ratio(normalized, TARGET_WIDTH, TARGET_HEIGHT)
            output_path = unique_output_path(OUTPUT_DIR, source_path)
            resize_and_save_png(cropped, output_path, TARGET_WIDTH, TARGET_HEIGHT)

        return PipelineResult(
            success=True,
            source_path=source_path,
            output_path=output_path,
            output_filename=output_path.name,
            width=original_width,
            height=original_height,
        )
    except Exception as error:
        return PipelineResult(success=False, source_path=source_path, error=str(error))
