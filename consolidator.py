from collections import Counter
from typing import Dict, List

from .config import ISOLATION_PROMPT, NEGATIVE_ISOLATION, PipelineConfig

IDENTITY_KEYS = [
    "hair_color",
    "hair_style",
    "eye_color",
    "skin_tone",
    "proportions",
    "face_features",
    "accessories",
]


def consolidate_character_prompt(samples: List[dict], config: PipelineConfig) -> dict:
    counts: Dict[str, Counter] = {key: Counter() for key in IDENTITY_KEYS}
    outfit_items: List[str] = []

    total = max(len(samples), 1)
    for sample in samples:
        traits = sample.get("traits", {})
        for key in IDENTITY_KEYS:
            for item in traits.get(key, []):
                counts[key][item] += 1
        if config.outfit_mode != "sin_atuendo":
            for item in traits.get("clothing", []):
                if item not in outfit_items:
                    outfit_items.append(item)

    selected: List[str] = []
    for key in IDENTITY_KEYS:
        for token, count in counts[key].items():
            if (count / total) >= config.min_consensus_ratio and token not in selected:
                selected.append(token)

    if config.outfit_mode != "sin_atuendo":
        selected.extend(outfit_items)

    master_prompt = ", ".join(selected)
    return {
        "character_id": config.character_id,
        "outfit_mode": config.outfit_mode,
        "master_prompt": master_prompt,
        "isolation_prompt": ISOLATION_PROMPT,
        "negative_isolation": NEGATIVE_ISOLATION,
    }


def build_prompt_from_master(master_prompt: str, extra_tags: List[str] | None = None) -> str:
    parts = [p.strip() for p in [master_prompt, *(extra_tags or [])] if p and p.strip()]
    return ", ".join(parts)
