import gc
import hashlib
import json
from pathlib import Path
from typing import Dict, Optional
from PIL import Image

from .config import OUTPUTS_DIR
from .consolidator import IDENTITY_KEYS, OUTFIT_KEYS

SCHEMA_VERSION = "v1_no_bg"
CACHE_DIR = OUTPUTS_DIR / "vision_cache"
ALL_KEYS = IDENTITY_KEYS + OUTFIT_KEYS

NEUTRAL_FALLBACK = {
    "body_build": ["balanced build"],
    "proportions": ["neutral proportions"],
}

SCHEMA_PROMPT = (
    "Analiza el personaje (ignora fondos y escenarios; describe proporciones de forma "
    "neutral y no explícita). Devuelve solo JSON válido con estas claves como listas "
    "cortas de etiquetas en inglés: "
    + ", ".join(ALL_KEYS)
)


def _image_cache_key(path: Path, model_id: str) -> str:
    payload = hashlib.sha256(path.read_bytes()).hexdigest()
    meta = f"{SCHEMA_VERSION}:{model_id}:{payload}".encode("utf-8")
    return hashlib.sha256(meta).hexdigest()[:16]


def _normalize_traits(raw: Dict[str, object]) -> Dict[str, list]:
    clean: Dict[str, list] = {}
    for k in ALL_KEYS:
        val = raw.get(k, [])
        if isinstance(val, list):
            clean[k] = [str(x).strip() for x in val if str(x).strip()]
        elif isinstance(val, str) and val.strip():
            clean[k] = [t.strip() for t in val.split(",") if t.strip()]
        else:
            clean[k] = []
    return clean


def _safe_parse_json(raw_text: str) -> Dict[str, object]:
    cleaned = raw_text.replace("```json", "").replace("```", "").strip()
    start, end = cleaned.find("{"), cleaned.rfind("}") + 1
    if start == -1 or end <= start:
        return {}
    try:
        data = json.loads(cleaned[start:end])
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


class CharacterVisionEngine:
    def __init__(self, model_id: str = "Qwen/Qwen2.5-VL-3B-Instruct", load_4bit: bool = True):
        self.model_id = model_id
        self.load_4bit = load_4bit
        self._model = None
        self._processor = None
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    def unload(self) -> None:
        self._model = None
        self._processor = None
        gc.collect()
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except Exception:
            pass

    def _load(self) -> None:
        if self._model is not None:
            return
        import torch
        from transformers import AutoProcessor, BitsAndBytesConfig, Qwen2_5_VLForConditionalGeneration

        q_cfg: Optional[BitsAndBytesConfig] = (
            BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16)
            if self.load_4bit
            else None
        )
        self._processor = AutoProcessor.from_pretrained(self.model_id)
        self._model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            self.model_id,
            quantization_config=q_cfg,
            device_map="auto",
        )

    def extract(self, image_path: Path) -> Dict[str, list]:
        cache_file = CACHE_DIR / f"{_image_cache_key(image_path, self.model_id)}.json"
        if cache_file.exists():
            try:
                cached = json.loads(cache_file.read_text(encoding="utf-8"))
                if isinstance(cached, dict):
                    return _normalize_traits(cached)
            except json.JSONDecodeError:
                pass

        self._load()
        import torch

        with Image.open(image_path) as img:
            image = img.convert("RGB")

        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": image},
                    {"type": "text", "text": SCHEMA_PROMPT},
                ],
            }
        ]
        text = self._processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        inputs = self._processor(
            text=[text], images=[image], padding=True, return_tensors="pt"
        ).to(self._model.device)

        with torch.inference_mode():
            out_ids = self._model.generate(**inputs, max_new_tokens=256, do_sample=False)

        trimmed = out_ids[0][inputs["input_ids"].shape[1] :]
        raw_text = self._processor.decode(trimmed, skip_special_tokens=True)
        traits = _normalize_traits(_safe_parse_json(raw_text))

        if not any(traits.values()):
            for k, fallback_vals in NEUTRAL_FALLBACK.items():
                if k in traits:
                    traits[k] = list(fallback_vals)

        cache_file.write_text(
            json.dumps(traits, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return traits
