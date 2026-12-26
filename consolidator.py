from collections import Counter
from typing import Dict, List
from .config import ISOLATION_PROMPT, NEGATIVE_ISOLATION, PipelineConfig

IDENTITY_KEYS = [
    "face_shape",
    "eye_color",
    "hair_color",
    "hair_style",
    "skin_tone",
    "body_build",
    "proportions",
    "permanent_marks",
]

OUTFIT_KEYS = [
    "clothing",
    "accessories",
]


def _vote_keys(records: List[Dict[str, object]], keys: List[str], ratio: float) -> Dict[str, List[str]]:
    total = max(len(records), 1)
    result: Dict[str, List[str]] = {}
    for key in keys:
        counter = Counter()
        for rec in records:
            traits = rec.get("traits", {})
            val = traits.get(key)
            if isinstance(val, list):
                counter.update(str(v).strip() for v in val if str(v).strip())
            elif isinstance(val, str) and val.strip():
                counter[val.strip()] += 1
        result[key] = [
            item for item, count in counter.most_common()
            if (count / total) >= ratio
        ]
    return result


def build_prompt_from_master(master: Dict[str, object], outfit_mode: str) -> str:
    parts: List[str] = [str(master.get("isolation_prompt", ISOLATION_PROMPT))]

    identity = master.get("identity_core", {})
    for vals in identity.values():
        if isinstance(vals, list):
            parts.extend(str(v) for v in vals if str(v).strip())

    if outfit_mode == "con_atuendo":
        outfit = master.get("outfit", {})
        for vals in outfit.values():
            if isinstance(vals, list):
                parts.extend(str(v) for v in vals if str(v).strip())

    return ", ".join(p.strip() for p in parts if p and p.strip())


def consolidate_character_prompt(
    records: List[Dict[str, object]],
    cfg: PipelineConfig,
) -> Dict[str, object]:
    identity_core = _vote_keys(records, IDENTITY_KEYS, cfg.min_consensus_ratio)
    outfit = _vote_keys(records, OUTFIT_KEYS, cfg.min_consensus_ratio)

    master_obj = {
        "character_id": cfg.character_id,
        "reference_count": len(records),
        "remove_bg_after_render": cfg.remove_bg_after_render,
        "isolation_prompt": ISOLATION_PROMPT,
        "identity_core": identity_core,
        "outfit": outfit,
        "negative_prompt": NEGATIVE_ISOLATION,
    }
    master_obj["active_mode"] = cfg.outfit_mode
    master_obj["master_prompt"] = build_prompt_from_master(master_obj, cfg.outfit_mode)
    return master_obj
