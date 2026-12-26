from pathlib import Path
from typing import Callable, Dict, List
from config import SUPPORTED_EXTENSIONS

def list_reference_images(folder: Path) -> List[Path]:
    return sorted(
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )

def extract_traits_from_images(
    image_paths: List[Path],
    vision_fn: Callable[[Path], Dict[str, object]],
) -> List[Dict[str, object]]:
    records = []
    for idx, path in enumerate(image_paths):
        traits = vision_fn(path)
        records.append({
            "index": idx,
            "file": path.name,
            "traits": traits,
        })
    return records
