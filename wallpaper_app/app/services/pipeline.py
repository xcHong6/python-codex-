from pathlib import Path

from app.config import (
    BACKGROUND_FILL_MODE,
    MASK_FEATHER_RADIUS,
    MASK_FILENAME,
    OUTPUT_DIR,
    PREVIEW_FILENAME,
    SAVE_PREVIEW_NO_MASK,
    SMART_FIT_EMPTY_AREA_THRESHOLD,
    SMART_FIT_MAX_CROP_RATIO,
    SMART_FIT_MAX_ZOOM,
    TARGET_HEIGHT,
    TARGET_WIDTH,
    WALLPAPER_PROCESS_MODE,
)
from app.schemas import PipelineResult
from app.services.cropper import center_crop_to_aspect_ratio
from app.services.fitter import create_v3_preview_and_mask
from app.services.image_utils import open_image_with_safe_preprocessing, unique_output_dir
from app.services.outpaint import outpaint_image
from app.services.planner import analyze_image_for_wallpaper
from app.services.resizer import resize_and_save_png


def process_image_to_wallpaper(source_path: Path) -> PipelineResult:
    try:
        # V3 starts by opening a safe working copy so oversized inputs are
        # downsampled before any resize/crop/mask rendering touches pixels.
        safe_image, original_width, original_height = open_image_with_safe_preprocessing(source_path)

        analysis = analyze_image_for_wallpaper(source_path)
        working_path = source_path

        if analysis.needs_outpaint:
            working_path = outpaint_image(source_path)
            safe_image, _working_original_width, _working_original_height = open_image_with_safe_preprocessing(
                working_path
            )

        output_dir = unique_output_dir(OUTPUT_DIR, source_path)

        if WALLPAPER_PROCESS_MODE == "fit":
            preview_path = output_dir / PREVIEW_FILENAME
            mask_path = output_dir / MASK_FILENAME
            preview, mask, _plan = create_v3_preview_and_mask(
                safe_image,
                TARGET_WIDTH,
                TARGET_HEIGHT,
                background_fill_mode=BACKGROUND_FILL_MODE,
                feather_radius=MASK_FEATHER_RADIUS,
                empty_area_threshold=SMART_FIT_EMPTY_AREA_THRESHOLD,
                max_crop_ratio=SMART_FIT_MAX_CROP_RATIO,
                max_zoom=SMART_FIT_MAX_ZOOM,
            )
            if SAVE_PREVIEW_NO_MASK:
                resize_and_save_png(preview, preview_path, TARGET_WIDTH, TARGET_HEIGHT)
            else:
                preview_path = None
            resize_and_save_png(mask, mask_path, TARGET_WIDTH, TARGET_HEIGHT)
            output_path = mask_path
        elif WALLPAPER_PROCESS_MODE == "crop":
            preview_path = output_dir / PREVIEW_FILENAME
            cropped = center_crop_to_aspect_ratio(safe_image, TARGET_WIDTH, TARGET_HEIGHT)
            resize_and_save_png(cropped, preview_path, TARGET_WIDTH, TARGET_HEIGHT)
            output_path = preview_path
            mask_path = None
        else:
            raise ValueError(f"Unsupported wallpaper process mode: {WALLPAPER_PROCESS_MODE}")

        return PipelineResult(
            success=True,
            source_path=source_path,
            output_path=output_path,
            output_filename=output_path.name,
            output_dir=output_dir,
            preview_path=preview_path,
            preview_filename=preview_path.name if preview_path else None,
            mask_path=mask_path,
            mask_filename=mask_path.name if mask_path else None,
            width=original_width,
            height=original_height,
        )
    except Exception as error:
        return PipelineResult(success=False, source_path=source_path, error=str(error))
