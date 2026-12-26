import re
from typing import Dict, Iterable, List

ES_TO_EN_MAP: Dict[str, str] = {
    "sin fondo": "no background, solid plain background, isolated subject",
    "solo personaje": "solo character",
    "personaje aislado": "isolated subject, solo character",
    "cabello largo": "long hair",
    "cabello corto": "short hair",
    "cabello plateado": "silver hair",
    "cabello rubio": "blonde hair",
    "cabello negro": "black hair",
    "ojos azules": "blue eyes",
    "ojos rojos": "red eyes",
    "ojos dorados": "amber eyes",
    "sin atuendo": "no outfit, bare identity",
    "con atuendo": "wearing outfit",
    "alta resolucion": "high resolution, sharp focus",
    "alta resolución": "high resolution, sharp focus",
    "estilo anime": "anime style",
}


def translate_es_fragment(text: str, extra_map: Dict[str, str] | None = None) -> str:
    """Traduce fragmentos comunes de español a etiquetas de prompt sin usar VRAM."""
    merged = dict(ES_TO_EN_MAP)
    if extra_map:
        merged.update({k.lower().strip(): v.strip() for k, v in extra_map.items()})

    normalized = text.strip().lower()
    if not normalized:
        return ""

    # Reemplazo por frases más largas primero para evitar colisiones parciales
    for es_key in sorted(merged.keys(), key=len, reverse=True):
        pattern = r"\b" + re.escape(es_key) + r"\b"
        normalized = re.sub(pattern, merged[es_key], normalized)

    return normalized


def translate_es_list(items: Iterable[str], extra_map: Dict[str, str] | None = None) -> List[str]:
    """Limpia y traduce una colección de etiquetas o notas en español."""
    translated: List[str] = []
    for item in items:
        out = translate_es_fragment(str(item), extra_map=extra_map)
        if out and out not in translated:
            translated.append(out)
    return translated
