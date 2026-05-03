from PIL import Image


def center_crop_to_aspect_ratio(image: Image.Image, target_width: int, target_height: int) -> Image.Image:
    source_width, source_height = image.size
    source_ratio = source_width / source_height
    target_ratio = target_width / target_height

    if source_ratio > target_ratio:
        crop_height = source_height
        crop_width = int(crop_height * target_ratio)
        left = (source_width - crop_width) // 2
        upper = 0
    else:
        crop_width = source_width
        crop_height = int(crop_width / target_ratio)
        left = 0
        upper = (source_height - crop_height) // 2

    right = left + crop_width
    lower = upper + crop_height
    return image.crop((left, upper, right, lower))
