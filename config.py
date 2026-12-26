from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
OUTPUTS_DIR = BASE_DIR / "outputs"
PRESETS_DIR = BASE_DIR / "presets"

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}

@dataclass
class PipelineConfig:from dataclasses import dataclass
from pathlib import Path
from typing import Literal

BASE_DIR = Path(__file__).resolve().parent
OUTPUTS_DIR = BASE_DIR / "outputs"
PRESETS_DIR = BASE_DIR / "presets"

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
OutfitMode = Literal["sin_atuendo", "con_atuendo"]

ISOLATION_PROMPT = (
    "solo character, isolated subject, plain solid background, no background"
)
NEGATIVE_ISOLATION = (
    "background, scenery, landscape, environment, room, crowd, "
    "multiple characters, lowres, bad anatomy, extra limbs, blurry, watermark"
)

@dataclass
class PipelineConfig:
    character_id: str = "personaje_custom"
    outfit_mode: OutfitMode = "sin_atuendo"
    min_consensus_ratio: float = 0.45
    max_batch_size: int = 8
    remove_bg_after_render: bool = True  # Limpieza opcional de fondo en PNG

    character_id: str = "personaje_custom"
    min_consensus_ratio: float = 0.45   # Frecuencia mínima para fijar un rasgo
    max_batch_size: int = 8             # Seguro para evitar picos en Colab T4
    target_style: str = "anime"         # "anime" | "semi_realistic" | "photoreal"
    output_resolution_hint: str = "highres_tiled"
