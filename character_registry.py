import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List

from .config import OUTPUTS_DIR

CHARACTERS_DIR = OUTPUTS_DIR / "characters"


def slugify_character_id(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", name.strip().lower()).strip("_")
    return cleaned or "personaje_custom"


@dataclass
class CharacterProfile:
    character_id: str
    display_name: str
    outfit_mode: str = "sin_atuendo"
    min_consensus_ratio: float = 0.45
    notes_es: str = ""
    companion_enabled: bool = False
    companion_name: str = ""
    companion_notes_es: str = ""
    companion_tags: List[str] = field(default_factory=list)
    master_data: Dict[str, object] = field(default_factory=dict)


def list_saved_characters() -> List[str]:
    CHARACTERS_DIR.mkdir(parents=True, exist_ok=True)
    return sorted(p.stem for p in CHARACTERS_DIR.glob("*.json"))


def load_character_profile(name_or_id: str) -> CharacterProfile:
    slug = slugify_character_id(name_or_id)
    path = CHARACTERS_DIR / f"{slug}.json"
    if not path.exists():
        return CharacterProfile(character_id=slug, display_name=name_or_id.strip() or slug)

    data = json.loads(path.read_text(encoding="utf-8"))
    return CharacterProfile(
        character_id=data.get("character_id", slug),
        display_name=data.get("display_name", name_or_id.strip() or slug),
        outfit_mode=data.get("outfit_mode", "sin_atuendo"),
        min_consensus_ratio=float(data.get("min_consensus_ratio", 0.45)),
        notes_es=data.get("notes_es", ""),
        companion_enabled=bool(data.get("companion_enabled", False)),
        companion_name=data.get("companion_name", ""),
        companion_notes_es=data.get("companion_notes_es", ""),
        companion_tags=list(data.get("companion_tags", [])),
        master_data=dict(data.get("master_data", {})),
    )


def save_character_profile(profile: CharacterProfile) -> Path:
    CHARACTERS_DIR.mkdir(parents=True, exist_ok=True)
    slug = slugify_character_id(profile.character_id or profile.display_name)
    profile.character_id = slug
    path = CHARACTERS_DIR / f"{slug}.json"
    path.write_text(
        json.dumps(asdict(profile), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path
