"""Paquete de extracción y consolidación de prompts de personaje (sin fondo)."""

from .character_registry import (
    CHARACTERS_DIR,
    CharacterProfile,
    list_saved_characters,
    load_character_profile,
    save_character_profile,
    slugify_character_id,
)
from .config import PipelineConfig
from .consolidator import build_prompt_from_master, consolidate_character_prompt
from .extractor import extract_traits_from_images, list_reference_images
from .pipeline import run_character_pipeline
from .translator_es import translate_es_fragment, translate_es_list
from .vision_engine import CharacterVisionEngine

__all__ = [
    "CHARACTERS_DIR",
    "CharacterProfile",
    "CharacterVisionEngine",
    "PipelineConfig",
    "build_prompt_from_master",
    "consolidate_character_prompt",
    "extract_traits_from_images",
    "list_reference_images",
    "list_saved_characters",
    "load_character_profile",
    "run_character_pipeline",
    "save_character_profile",
    "slugify_character_id",
    "translate_es_fragment",
    "translate_es_list",
]
