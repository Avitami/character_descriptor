import json
from pathlib import Path
from typing import Callable
from config import OUTPUTS_DIR, PipelineConfig
from consolidator import consolidate_character_prompt
from extractor import extract_traits_from_images, list_reference_images

def run_character_pipeline(
    images_dir: Path,
    vision_fn: Callable[[Path], dict],
    cfg: PipelineConfig,
) -> Path:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    paths = list_reference_images(images_dir)
    records = extract_traits_from_images(paths, vision_fn)
    master_payload = consolidate_character_prompt(records, cfg)

    out_path = OUTPUTS_DIR / f"{cfg.character_id}_master.json"
    out_path.write_text(
        json.dumps(master_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return out_path
