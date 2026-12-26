# Character Descriptor

Herramienta modular para crear personajes sin límite fijo, analizar un número indefinido de imágenes de referencia y consolidar un **prompt maestro** (sujeto aislado, sin fondo) con soporte para modos **`sin_atuendo`** y **`con_atuendo`**, notas en español y mascota/acompañante opcional en **Google Colab (GPU T4)**.

## Estructura actual del paquete

```text
character_descriptor/
├── __init__.py            # Exports públicos del paquete (incluye character_registry)
├── config.py              # Rutas, constantes de aislamiento y PipelineConfig
├── character_registry.py  # Registro dinámico de personajes y perfiles con mascota
├── extractor.py           # Listado y extracción de rasgos por imagen
├── consolidator.py        # Votación por consenso (identity_core + proportions + outfit)
├── vision_engine.py       # Motor Qwen2.5-VL-3B (4-bit), caché versionada y fallback neutro
├── translator_es.py       # Traductor ligero ES -> etiquetas de prompt (sin VRAM)
├── pipeline.py            # Ejecución por lotes / CLI sin interfaz
├── app_ui.py              # Interfaz Gradio con enlace público y cambio en vivo de modo
├── rembg_utils.py         # Recorte de fondo opcional (rembg)
├── colab_runner.ipynb     # Arranque rápido en Google Colab
├── requirements.txt       # Dependencias del entorno
├── presets/
│   └── estilo_base.json   # Reglas base de aislamiento sin fondo
└── outputs/               # Generado en ejecución (no se requiere archivo marcador)
    ├── characters/        # Perfiles guardados (<slug>.json)
    ├── vision_cache/      # Caché por hash (imagen + modelo + SCHEMA_VERSION)
    └── <slug>_master.json # Último prompt maestro consolidado
