from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class ImageInfo:
    path: Path
    width: int
    height: int
    mode: str


@dataclass(frozen=True)
class WallpaperAnalysis:
    subject_position: str = "center"
    needs_outpaint: bool = False
    outpaint_direction: Optional[str] = None
    crop_strategy: str = "center"


@dataclass(frozen=True)
class PipelineResult:
    success: bool
    source_path: Path
    output_path: Optional[Path] = None
    output_filename: Optional[str] = None
    output_dir: Optional[Path] = None
    preview_path: Optional[Path] = None
    preview_filename: Optional[str] = None
    mask_path: Optional[Path] = None
    mask_filename: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    error: Optional[str] = None
