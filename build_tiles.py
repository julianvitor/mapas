"""Generate a Deep Zoom Image (DZI) tile pyramid in WebP format from a TIFF image."""

import math
import sys
import time
from pathlib import Path
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

OUT_DIR = Path(__file__).resolve().parent
TILE_SIZE = 512
OVERLAP = 1
QUALITY = 88


def build_dzi(source_tif: Path, dzi_name: str, max_dim_cap: int | None = None) -> None:
    t0 = time.time()
    print(f"Abrindo {source_tif}...")
    with Image.open(source_tif) as src:
        width, height = src.size
        print(f"Dimensões originais: {width} x {height} ({src.mode})")

        if src.mode in ("RGBA", "LA", "PA"):
            bg = Image.new("RGB", src.size, (255, 255, 255))
            bg.paste(src, mask=src.split()[-1])
            img = bg
        elif src.mode != "RGB":
            img = src.convert("RGB")
        else:
            img = src.copy()

    if max_dim_cap and max(width, height) > max_dim_cap:
        scale = max_dim_cap / max(width, height)
        width = max(1, round(width * scale))
        height = max(1, round(height * scale))
        print(f"Redimensionando para {width} x {height} (limite {max_dim_cap}px)...")
        img = img.resize((width, height), Image.Resampling.LANCZOS)

    max_dim = max(width, height)
    max_level = math.ceil(math.log2(max_dim))
    dzi_path = OUT_DIR / f"{dzi_name}.dzi"
    dzi_path.parent.mkdir(parents=True, exist_ok=True)
    files_dir = OUT_DIR / f"{dzi_name}_files"
    files_dir.mkdir(parents=True, exist_ok=True)

    dzi_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<Image xmlns="http://schemas.microsoft.com/deepzoom/2008"\n'
        f'       Format="webp"\n'
        f'       Overlap="{OVERLAP}"\n'
        f'       TileSize="{TILE_SIZE}">\n'
        f'    <Size Width="{width}" Height="{height}"/>\n'
        f'</Image>\n'
    )
    dzi_path.write_text(dzi_xml, encoding="utf-8")

    total_tiles = 0
    cur_img = img
    cur_w, cur_h = width, height

    for level in range(max_level, -1, -1):
        level_dir = files_dir / str(level)
        level_dir.mkdir(exist_ok=True)

        cols = math.ceil(cur_w / TILE_SIZE)
        rows = math.ceil(cur_h / TILE_SIZE)

        for col in range(cols):
            x0 = col * TILE_SIZE
            x1 = min(cur_w, (col + 1) * TILE_SIZE + OVERLAP)
            if col > 0:
                x0 = max(0, x0 - OVERLAP)

            for row in range(rows):
                y0 = row * TILE_SIZE
                y1 = min(cur_h, (row + 1) * TILE_SIZE + OVERLAP)
                if row > 0:
                    y0 = max(0, y0 - OVERLAP)

                tile = cur_img.crop((x0, y0, x1, y1))
                tile.save(
                    level_dir / f"{col}_{row}.webp",
                    format="WEBP",
                    quality=QUALITY,
                    method=4,
                )
                total_tiles += 1

        print(f"Nível {level:2d}: {cur_w:5d}x{cur_h:5d} -> {cols}x{rows} ({cols * rows} tiles)")

        if level > 0:
            next_w = max(1, math.ceil(cur_w / 2))
            next_h = max(1, math.ceil(cur_h / 2))
            cur_img = cur_img.resize((next_w, next_h), Image.Resampling.LANCZOS)
            cur_w, cur_h = next_w, next_h

    elapsed = time.time() - t0
    print(f"Concluído [{dzi_name}]! {total_tiles} tiles gerados em {elapsed:.1f}s.")


if __name__ == "__main__":
    if len(sys.argv) >= 3:
        cap = int(sys.argv[3]) if len(sys.argv) >= 4 else None
        build_dzi(Path(sys.argv[1]), sys.argv[2], cap)
    else:
        build_dzi(Path(r"c:\Users\julian\Documents\Dev\daily\ajudinha\MAPA_BRASIL.tif"), "mapa")
