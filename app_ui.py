import json
import tempfile
from pathlib import Path
import gradio as gr

from .character_registry import (
    CharacterProfile,
    list_saved_characters,
    load_character_profile,
    save_character_profile,
    slugify_character_id,
)
from .config import OUTPUTS_DIR, PipelineConfig
from .consolidator import build_prompt_from_master, consolidate_character_prompt
from .extractor import extract_traits_from_images
from .rembg_utils import batch_remove_background
from .translator_es import translate_es_fragment, translate_es_list
from .vision_engine import CharacterVisionEngine

_VISION_ENGINE = CharacterVisionEngine()


def _compose_final_prompt(
    master_obj: dict,
    outfit_mode: str,
    notes_es: str,
    companion_enabled: bool,
    companion_name: str,
    companion_notes_es: str,
) -> str:
    base = build_prompt_from_master(master_obj, outfit_mode)
    parts = [base] if base else []

    if notes_es.strip():
        translated_notes = translate_es_fragment(notes_es)
        if translated_notes:
            parts.append(translated_notes)

    if companion_enabled:
        comp_parts = ["with companion", "pet"]
        if companion_name.strip():
            comp_parts.append(companion_name.strip())
        if companion_notes_es.strip():
            comp_tags = translate_es_list([companion_notes_es])
            comp_parts.extend(comp_tags)
        parts.append(", ".join(comp_parts))

    return ", ".join(p.strip() for p in parts if p and p.strip())


def create_or_save_character(
    character_name,
    outfit_mode,
    min_consensus,
    notes_es,
    companion_enabled,
    companion_name,
    companion_notes_es,
    master_state,
):
    display = (character_name or "").strip() or "Personaje Nuevo"
    slug = slugify_character_id(display)
    existing = load_character_profile(slug)

    companion_tags = (
        translate_es_list([companion_notes_es])
        if (companion_enabled and companion_notes_es.strip())
        else []
    )

    profile = CharacterProfile(
        character_id=slug,
        display_name=display,
        outfit_mode=outfit_mode,
        min_consensus_ratio=float(min_consensus),
        notes_es=notes_es or "",
        companion_enabled=bool(companion_enabled),
        companion_name=(companion_name or "").strip(),
        companion_notes_es=companion_notes_es or "",
        companion_tags=companion_tags,
        master_data=master_state or existing.master_data,
    )
    path = save_character_profile(profile)
    choices = list_saved_characters()

    prompt_preview = ""
    if profile.master_data:
        prompt_preview = _compose_final_prompt(
            profile.master_data,
            outfit_mode,
            notes_es,
            companion_enabled,
            companion_name,
            companion_notes_es,
        )

    return (
        gr.Dropdown(choices=choices, value=slug),
        f"Perfil guardado en {path.name}. Ya puedes subir imágenes.",
        prompt_preview,
    )


def load_character_into_ui(selected_slug):
    if not selected_slug:
        return (
            "",
            "sin_atuendo",
            0.45,
            "",
            False,
            "",
            "",
            None,
            "",
            "Selecciona o crea un personaje.",
        )

    profile = load_character_profile(selected_slug)
    master_obj = profile.master_data or None
    prompt_preview = ""
    if master_obj:
        prompt_preview = _compose_final_prompt(
            master_obj,
            profile.outfit_mode,
            profile.notes_es,
            profile.companion_enabled,
            profile.companion_name,
            profile.companion_notes_es,
        )

    return (
        profile.display_name,
        profile.outfit_mode,
        profile.min_consensus_ratio,
        profile.notes_es,
        profile.companion_enabled,
        profile.companion_name,
        profile.companion_notes_es,
        master_obj,
        prompt_preview,
        f"Cargado: {profile.display_name} ({profile.character_id}).",
    )


def analyze_images(
    files,
    character_name,
    outfit_mode,
    min_consensus,
    load_4bit,
    export_nobg_png,
    alpha_matting,
    notes_es,
    companion_enabled,
    companion_name,
    companion_notes_es,
):
    if not files:
        return None, "Sube al menos una imagen de referencia.", "", None, [], gr.Dropdown()

    if _VISION_ENGINE.load_4bit != load_4bit:
        _VISION_ENGINE.unload()
        _VISION_ENGINE.load_4bit = load_4bit

    display = (character_name or "").strip() or "Personaje Nuevo"
    slug = slugify_character_id(display)
    image_paths = [Path(f.name) if hasattr(f, "name") else Path(f) for f in files]

    cfg = PipelineConfig(
        character_id=slug,
        outfit_mode=outfit_mode,
        min_consensus_ratio=float(min_consensus),
        remove_bg_after_render=bool(export_nobg_png),
    )

    records = extract_traits_from_images(image_paths, _VISION_ENGINE.extract)
    master_obj = consolidate_character_prompt(records, cfg)

    cutout_files = []
    cutout_msg = ""
    if export_nobg_png:
        try:
            cutout_dir = OUTPUTS_DIR / "cutouts" / slug
            cutout_paths = batch_remove_background(
                image_paths,
                cutout_dir,
                alpha_matting=bool(alpha_matting),
            )
            cutout_files = [str(p) for p in cutout_paths]
            master_obj["cutout_paths"] = cutout_files
            cutout_msg = f" + {len(cutout_files)} PNG(s) sin fondo"
        except Exception as exc:
            cutout_msg = f" (aviso: falló rembg: {exc})"

    companion_tags = (
        translate_es_list([companion_notes_es])
        if (companion_enabled and companion_notes_es.strip())
        else []
    )

    master_obj["display_name"] = display
    master_obj["notes_es"] = notes_es or ""
    master_obj["companion"] = {
        "enabled": bool(companion_enabled),
        "name": (companion_name or "").strip(),
        "notes_es": companion_notes_es or "",
        "tags_en": companion_tags,
    }

    final_prompt = _compose_final_prompt(
        master_obj,
        outfit_mode,
        notes_es,
        companion_enabled,
        companion_name,
        companion_notes_es,
    )
    master_obj["active_mode"] = outfit_mode
    master_obj["master_prompt"] = final_prompt

    profile = CharacterProfile(
        character_id=slug,
        display_name=display,
        outfit_mode=outfit_mode,
        min_consensus_ratio=float(min_consensus),
        notes_es=notes_es or "",
        companion_enabled=bool(companion_enabled),
        companion_name=(companion_name or "").strip(),
        companion_notes_es=companion_notes_es or "",
        companion_tags=companion_tags,
        master_data=master_obj,
    )
    save_character_profile(profile)

    tmp_dir = Path(tempfile.gettempdir()) / "character_descriptor_ui"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    out_path = tmp_dir / f"{slug}_master.json"
    out_path.write_text(
        json.dumps(master_obj, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    choices = list_saved_characters()
    return (
        master_obj,
        f"Listo: {len(image_paths)} imágenes procesadas para {display}{cutout_msg}.",
        final_prompt,
        str(out_path),
        cutout_files,
        gr.Dropdown(choices=choices, value=slug),
    )


def refresh_prompt_preview(
    master_state,
    outfit_mode,
    notes_es,
    companion_enabled,
    companion_name,
    companion_notes_es,
):
    if not master_state:
        return ""
    return _compose_final_prompt(
        master_state,
        outfit_mode,
        notes_es,
        companion_enabled,
        companion_name,
        companion_notes_es,
    )


def build_ui():
    saved_choices = list_saved_characters()

    with gr.Blocks(title="Descriptor Maestro de Personaje") as demo:
        gr.Markdown("## Descriptor Maestro de Personaje (Personajes libres + mascota, sin fondo)")

        master_state = gr.State(None)

        with gr.Row():
            saved_selector = gr.Dropdown(
                label="Personajes guardados (opcional)",
                choices=saved_choices,
                value=saved_choices[0] if saved_choices else None,
            )
            character_name = gr.Textbox(
                label="Nombre del personaje (crea uno nuevo si no existe)",
                placeholder="Ej. Lyra, Kael, Mochi...",
            )
            save_profile_btn = gr.Button("Crear / Guardar personaje")

        with gr.Row():
            outfit_mode = gr.Radio(
                choices=["sin_atuendo", "con_atuendo"],
                value="sin_atuendo",
                label="Modo de ropa",
            )
            min_consensus = gr.Slider(
                minimum=0.2,
                maximum=1.0,
                step=0.05,
                value=0.45,
                label="Consenso mínimo",
            )
            load_4bit = gr.Checkbox(
                label="Cuantización 4-bit (recomendado en T4)",
                value=True,
            )

        with gr.Row():
            export_nobg_png = gr.Checkbox(
                label="Exportar PNG sin fondo (rembg)",
                value=False,
            )
            alpha_matting = gr.Checkbox(
                label="Alpha matting (bordes más finos, más lento)",
                value=False,
            )

        notes_es = gr.Textbox(
            label="Notas extra del personaje (español)",
            placeholder="Ej. cabello plateado, expresión serena, pose neutral",
        )

        with gr.Group():
            companion_enabled = gr.Checkbox(
                label="Incluir mascota / acompañante",
                value=False,
            )
            with gr.Row():
                companion_name = gr.Textbox(
                    label="Nombre de la mascota",
                    placeholder="Ej. Pip, Zorrito, Cubo",
                )
                companion_notes_es = gr.Textbox(
                    label="Configuración de la mascota (español)",
                    placeholder="Ej. zorro pequeño, collar azul, flotando",
                )

        images_input = gr.File(
            file_count="multiple",
            file_types=["image"],
            label="Imágenes de referencia (sin límite)",
        )

        run_btn = gr.Button("Analizar imágenes y generar prompt maestro", variant="primary")
        status_out = gr.Textbox(label="Estado", interactive=False)
        prompt_out = gr.Textbox(label="Prompt Maestro (sin fondo)", lines=5)
        with gr.Row():
            json_file_out = gr.File(label="Descargar JSON maestro")
            cutouts_out = gr.File(
                label="Descargar PNG(s) sin fondo",
                file_count="multiple",
            )

        save_profile_btn.click(
            fn=create_or_save_character,
            inputs=[
                character_name,
                outfit_mode,
                min_consensus,
                notes_es,
                companion_enabled,
                companion_name,
                companion_notes_es,
                master_state,
            ],
            outputs=[saved_selector, status_out, prompt_out],
        )

        saved_selector.change(
            fn=load_character_into_ui,
            inputs=[saved_selector],
            outputs=[
                character_name,
                outfit_mode,
                min_consensus,
                notes_es,
                companion_enabled,
                companion_name,
                companion_notes_es,
                master_state,
                prompt_out,
                status_out,
            ],
        )

        run_btn.click(
            fn=analyze_images,
            inputs=[
                images_input,
                character_name,
                outfit_mode,
                min_consensus,
                load_4bit,
                export_nobg_png,
                alpha_matting,
                notes_es,
                companion_enabled,
                companion_name,
                companion_notes_es,
            ],
            outputs=[
                master_state,
                status_out,
                prompt_out,
                json_file_out,
                cutouts_out,
                saved_selector,
            ],
        )

        for ctrl in [outfit_mode, notes_es, companion_enabled, companion_name, companion_notes_es]:
            ctrl.change(
                fn=refresh_prompt_preview,
                inputs=[
                    master_state,
                    outfit_mode,
                    notes_es,
                    companion_enabled,
                    companion_name,
                    companion_notes_es,
                ],
                outputs=[prompt_out],
            )

    return demo


if __name__ == "__main__":
    ui = build_ui()
    ui.launch(share=True)
