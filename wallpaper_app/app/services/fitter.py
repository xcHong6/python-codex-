from dataclasses import dataclass
from typing import Tuple

from PIL import Image, ImageDraw, ImageFilter

from app.config import (
    SMART_FIT_ENABLE_ZOOM_LIMITS,
    SMART_FIT_LANDSCAPE_ASPECT_MIN,
    SMART_FIT_PORTRAIT_ASPECT_MAX,
    SMART_FIT_RATIO_PROFILES,
    SMART_FIT_TEST_FROM_CONTAIN,
)


@dataclass(frozen=True)
class SmartFitPlan:
    scale: float
    scaled_width: int
    scaled_height: int
    paste_x: int
    paste_y: int
    visible_box: Tuple[int, int, int, int]
    empty_area_ratio: float
    crop_ratio: float
    ratio_category: str
    zoom_bias: float
    max_zoom: float
    max_crop_ratio: float


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def classify_input_ratio(input_width: int, input_height: int) -> str:
    """Classify image proportions before applying ratio-aware zoom bias."""
    input_aspect = input_width / input_height
    if input_aspect <= SMART_FIT_PORTRAIT_ASPECT_MAX:
        return "portraitLike"
    if input_aspect >= SMART_FIT_LANDSCAPE_ASPECT_MIN:
        return "landscapeLike"
    return "neutral"


def get_ratio_zoom_profile(
    ratio_category: str,
    fallback_max_zoom: float,
    fallback_max_crop_ratio: float,
) -> Tuple[float, float, float]:
    profile = SMART_FIT_RATIO_PROFILES.get(ratio_category, SMART_FIT_RATIO_PROFILES["neutral"])
    return (
        float(profile.get("zoom_bias", 1.0)),
        float(profile.get("max_zoom", fallback_max_zoom)),
        float(profile.get("max_crop_ratio", fallback_max_crop_ratio)),
    )


def compute_fit_size(
    original_width: int,
    original_height: int,
    target_width: int,
    target_height: int,
) -> Tuple[int, int]:
    scale = min(target_width / original_width, target_height / original_height)
    new_width = max(1, int(original_width * scale + 0.5))
    new_height = max(1, int(original_height * scale + 0.5))
    return new_width, new_height


def sample_edge_average_color(image: Image.Image, edge_size: int = 12) -> Tuple[int, int, int]:
    rgba_image = image.convert("RGBA")
    width, height = rgba_image.size
    sample_size = max(1, min(edge_size, width, height))

    edge_regions = [
        rgba_image.crop((0, 0, width, sample_size)),
        rgba_image.crop((0, height - sample_size, width, height)),
        rgba_image.crop((0, 0, sample_size, height)),
        rgba_image.crop((width - sample_size, 0, width, height)),
    ]

    red_total = 0
    green_total = 0
    blue_total = 0
    alpha_total = 0

    for region in edge_regions:
        for red, green, blue, alpha in region.getdata():
            if alpha == 0:
                continue
            red_total += red * alpha
            green_total += green * alpha
            blue_total += blue * alpha
            alpha_total += alpha

    if alpha_total == 0:
        return (242, 242, 242)

    return (
        round(red_total / alpha_total),
        round(green_total / alpha_total),
        round(blue_total / alpha_total),
    )


def create_background_canvas(
    target_width: int,
    target_height: int,
    fill_color: Tuple[int, int, int],
) -> Image.Image:
    return Image.new("RGB", (target_width, target_height), fill_color)


def calculate_crop_ratio(
    scaled_width: float,
    scaled_height: float,
    target_width: int,
    target_height: int,
) -> float:
    """Return the fraction of scaled source pixels that would be outside canvas."""
    visible_width = min(scaled_width, target_width)
    visible_height = min(scaled_height, target_height)
    visible_area = visible_width * visible_height
    scaled_area = scaled_width * scaled_height
    if scaled_area <= 0:
        return 0.0
    return clamp(1.0 - (visible_area / scaled_area), 0.0, 1.0)


def constrain_scale_by_crop_ratio(
    proposed_scale: float,
    contain_scale: float,
    input_width: int,
    input_height: int,
    target_width: int,
    target_height: int,
    max_crop_ratio: float,
) -> float:
    """Lower smart zoom until the cropped-away source area is within budget."""
    crop_ratio = calculate_crop_ratio(
        input_width * proposed_scale,
        input_height * proposed_scale,
        target_width,
        target_height,
    )
    if crop_ratio <= max_crop_ratio:
        return proposed_scale

    low = contain_scale
    high = proposed_scale
    for _ in range(32):
        middle = (low + high) / 2
        middle_crop_ratio = calculate_crop_ratio(
            input_width * middle,
            input_height * middle,
            target_width,
            target_height,
        )
        if middle_crop_ratio <= max_crop_ratio:
            low = middle
        else:
            high = middle
    return low


def calculate_smart_fit_plan(
    input_width: int,
    input_height: int,
    target_width: int,
    target_height: int,
    empty_area_threshold: float = 0.25,
    max_crop_ratio: float = 0.18,
    max_zoom: float = 1.45,
    ratio_aware_zoom: bool = True,
    enable_zoom_limits: bool = SMART_FIT_ENABLE_ZOOM_LIMITS,
    test_from_contain: bool = SMART_FIT_TEST_FROM_CONTAIN,
    subject_anchor_x: float = 0.5,
    subject_anchor_y: float = 0.5,
) -> SmartFitPlan:
    """Choose V3 smart fit / smart zoom scale and placement.

    The plan starts from normal contain fit. When contain leaves a large empty
    area, it moves partway toward cover fit to reduce blank space. The selected
    scale is capped by maxZoom and by a maxCropRatio budget, so V3 can crop a
    little edge content without turning into an aggressive center crop.

    V3.1 adds ratio-aware bias after the original V3 base scale is calculated.
    Portrait-like images are already close to phone wallpaper composition, so
    they get a small boost for a fuller frame. Landscape-like images usually
    create large top/bottom blanks, so they get a stronger boost plus a larger
    zoom/crop budget, trading some side edges for a more wallpaper-like result.
    Neutral/square-like inputs keep the original conservative V3 behavior.

    subject_anchor_x/y are kept for future subject detection; V3 uses centered
    anchors by default.
    """
    ratio_category = classify_input_ratio(input_width, input_height)
    if ratio_aware_zoom:
        zoom_bias, dynamic_max_zoom, dynamic_max_crop_ratio = get_ratio_zoom_profile(
            ratio_category,
            fallback_max_zoom=max_zoom,
            fallback_max_crop_ratio=max_crop_ratio,
        )
    else:
        zoom_bias = 1.0
        dynamic_max_zoom = max_zoom
        dynamic_max_crop_ratio = max_crop_ratio

    scale_contain = min(target_width / input_width, target_height / input_height)
    contain_width = input_width * scale_contain
    contain_height = input_height * scale_contain
    empty_area_ratio = 1.0 - (
        (contain_width * contain_height) / (target_width * target_height)
    )

    scale_cover = max(target_width / input_width, target_height / input_height)
    alpha = clamp((empty_area_ratio - empty_area_threshold) / 0.45, 0.0, 1.0)

    if test_from_contain and not enable_zoom_limits:
        # Temporary tuning mode: first do a true contain fit, then let zoom_bias
        # control the extra enlargement directly. This makes visual testing
        # intuitive and avoids the V3 cover-leaning base scale hiding the bias.
        base_smart_scale = scale_contain
    else:
        base_smart_scale = scale_contain + alpha * (scale_cover - scale_contain)

    # Apply the ratio-aware bias after the original V3 scale is known. During
    # test tuning, enable_zoom_limits can be disabled so zoom_bias changes are
    # visible directly. Later, maxZoom and maxCropRatio can be re-enabled as
    # guardrails against excessive cropping.
    smart_scale = base_smart_scale * zoom_bias
    if enable_zoom_limits:
        smart_scale = min(smart_scale, scale_contain * dynamic_max_zoom)
        smart_scale = constrain_scale_by_crop_ratio(
            smart_scale,
            scale_contain,
            input_width,
            input_height,
            target_width,
            target_height,
            dynamic_max_crop_ratio,
        )

    scaled_width = max(1, int(input_width * smart_scale + 0.5))
    scaled_height = max(1, int(input_height * smart_scale + 0.5))

    anchor_x = clamp(subject_anchor_x, 0.0, 1.0)
    anchor_y = clamp(subject_anchor_y, 0.0, 1.0)
    paste_x = int((target_width - scaled_width) * anchor_x + 0.5)
    paste_y = int((target_height - scaled_height) * anchor_y + 0.5)

    left = max(0, paste_x)
    upper = max(0, paste_y)
    right = min(target_width, paste_x + scaled_width)
    lower = min(target_height, paste_y + scaled_height)
    crop_ratio = calculate_crop_ratio(scaled_width, scaled_height, target_width, target_height)

    return SmartFitPlan(
        scale=smart_scale,
        scaled_width=scaled_width,
        scaled_height=scaled_height,
        paste_x=paste_x,
        paste_y=paste_y,
        visible_box=(left, upper, right, lower),
        empty_area_ratio=empty_area_ratio,
        crop_ratio=crop_ratio,
        ratio_category=ratio_category,
        zoom_bias=zoom_bias,
        max_zoom=dynamic_max_zoom,
        max_crop_ratio=dynamic_max_crop_ratio,
    )


def choose_background_color(image: Image.Image, background_fill_mode: str) -> Tuple[int, int, int]:
    if background_fill_mode == "neutral_gray":
        return (242, 242, 242)
    if background_fill_mode == "white":
        return (255, 255, 255)
    if background_fill_mode == "edge_average":
        return sample_edge_average_color(image)
    raise ValueError(f"Unsupported background fill mode: {background_fill_mode}")


def create_mask_from_visible_box(
    target_width: int,
    target_height: int,
    visible_box: Tuple[int, int, int, int],
    feather_radius: int = 0,
) -> Image.Image:
    """Create an inpainting mask that matches the preview exactly.

    White means future AI should fill that area. Black means the visible real
    source pixels must be preserved. The feather_radius parameter is reserved
    for later soft edges; when enabled it blurs the hard keep/fill boundary into
    a gray transition band without changing canvas size.
    """
    mask = Image.new("L", (target_width, target_height), 255)
    draw = ImageDraw.Draw(mask)
    left, upper, right, lower = visible_box
    if right > left and lower > upper:
        draw.rectangle((left, upper, right - 1, lower - 1), fill=0)

    if feather_radius > 0:
        mask = mask.filter(ImageFilter.GaussianBlur(radius=feather_radius))
    return mask


def create_v3_preview_and_mask(
    image: Image.Image,
    target_width: int,
    target_height: int,
    background_fill_mode: str = "neutral_gray",
    feather_radius: int = 0,
    subject_anchor_x: float = 0.5,
    subject_anchor_y: float = 0.5,
    empty_area_threshold: float = 0.25,
    max_crop_ratio: float = 0.18,
    max_zoom: float = 1.45,
    ratio_aware_zoom: bool = True,
    enable_zoom_limits: bool = SMART_FIT_ENABLE_ZOOM_LIMITS,
    test_from_contain: bool = SMART_FIT_TEST_FROM_CONTAIN,
) -> Tuple[Image.Image, Image.Image, SmartFitPlan]:
    """Render the V3 wallpaper preview and its matching AI-ready mask."""
    input_width, input_height = image.size
    plan = calculate_smart_fit_plan(
        input_width,
        input_height,
        target_width,
        target_height,
        empty_area_threshold=empty_area_threshold,
        max_crop_ratio=max_crop_ratio,
        max_zoom=max_zoom,
        ratio_aware_zoom=ratio_aware_zoom,
        enable_zoom_limits=enable_zoom_limits,
        test_from_contain=test_from_contain,
        subject_anchor_x=subject_anchor_x,
        subject_anchor_y=subject_anchor_y,
    )

    fill_color = choose_background_color(image, background_fill_mode)
    preview = create_background_canvas(target_width, target_height, fill_color)
    resized = image.resize((plan.scaled_width, plan.scaled_height), Image.Resampling.LANCZOS)

    if resized.mode == "RGBA":
        preview.paste(resized, (plan.paste_x, plan.paste_y), resized)
    else:
        preview.paste(resized, (plan.paste_x, plan.paste_y))

    mask = create_mask_from_visible_box(
        target_width,
        target_height,
        plan.visible_box,
        feather_radius=feather_radius,
    )
    return preview, mask, plan


def fit_image_to_canvas(
    image: Image.Image,
    target_width: int,
    target_height: int,
    background_fill_mode: str = "neutral_gray",
) -> Image.Image:
    """Backward-compatible contain fit helper used by older call sites."""
    preview, _mask, _plan = create_v3_preview_and_mask(
        image,
        target_width,
        target_height,
        background_fill_mode=background_fill_mode,
        max_zoom=1.0,
        max_crop_ratio=0.0,
        ratio_aware_zoom=False,
        enable_zoom_limits=False,
        test_from_contain=True,
    )
    return preview
