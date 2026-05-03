"""Prompt placeholders for future AI planning.

The first local version does not call any OpenAI APIs. Future visual-analysis
and image-generation prompts can live here so API integration stays isolated
from the watcher and image-processing pipeline.
"""

WALLPAPER_ANALYSIS_PROMPT = """
Analyze the image for conversion into a 1440x3200 phone wallpaper.
Identify subject position, safe crop area, and whether AI outpainting is needed.
"""
