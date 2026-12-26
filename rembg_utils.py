from pathlib import Path
from typing import List, Optional
from PIL import Image


def remove_background(
    input_path: Path,
    output_path: Optional[Path] = None,
    alpha_matting: bool = False,
) -> Path:
    """Elimina el fondo de una imagen de personaje y guarda un PNG con transparencia."""
    from rembg import remove

    if output_path is None:
        output_path = input_path.with_name(f"{input_path.stem}_nobg.png")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(input_path) as img:
        img_rgba = img.convert("RGBA")
        result = remove(img_rgba, alpha_matting=alpha_matting)
        result.save(output_path, format="PNG")

    return output_path


def batch_remove_background(
    image_paths: List[Path],
    output_dir: Path,
    alpha_matting: bool = False,
) -> List[Path]:
    """Procesa un lote de imágenes de referencia y devuelve las rutas sin fondo."""
    output_dir.mkdir(parents=True, exist_ok=True)
    results: List[Path] = []
    for path in image_paths:
        out_path = output_dir / f"{path.stem}_nobg.png"
        results.append(remove_background(path, out_path, alpha_matting=alpha_matting))
    return results
