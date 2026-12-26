from typing import Callable, List, Optional

from .config import OUTPUTS_DIR, PipelineConfig
from .consolidator import consolidate_character_prompt
from .extractor import extract_traits_from_images, list_reference_images


def run_character_pipeline(
    image_paths: Optional[List[str]] = None,
    config: Optional[PipelineConfig] = None,
    vision_engine=None,
    on_progress: Optional[Callable[[str], None]] = None,
) -> dict:
    cfg = config or PipelineConfig(character_id="default")
    paths = image_paths if image_paths is not None else list_reference_images(cfg.character_id)

    if on_progress:
        on_progress(f"Extrayendo rasgos de {len(paths)} referencia(s)...")

    samples = extract_traits_from_images(paths, vision_engine=vision_engine)
    result = consolidate_character_prompt(samples, cfg)
    result["outputs_dir"] = str(OUTPUTS_DIR)

    if on_progress:
        on_progress("Consolidación completada.")

    return result
