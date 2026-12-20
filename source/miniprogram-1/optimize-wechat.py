"""Compress only generated WeChat PNG assets; never change uni-app source images."""
from io import BytesIO
from pathlib import Path
import json
import sys
from PIL import Image

root = Path(__file__).resolve().parent / "wechat"
if len(sys.argv) != 1 or not (root / "app.json").is_file():
    raise SystemExit("Expected generated wechat/app.json; no arbitrary target is allowed")
rows = []
for file in sorted((root / "static").rglob("*.png")):
    original = file.read_bytes()
    with Image.open(BytesIO(original)) as image:
        rgba = image.convert("RGBA")
        # Keep icon resolution, reduce only oversized illustrative material.
        cap = 192 if "tabbar" in file.parts or "icons" in file.parts else 512
        if any(name in file.name for name in ("banner", "hero")):
            cap = 768
        before_size = list(rgba.size)
        rgba.thumbnail((cap, cap), Image.Resampling.LANCZOS)
        palette = rgba.quantize(colors=128, method=Image.Quantize.FASTOCTREE,
                                dither=Image.Dither.NONE)
        buffer = BytesIO()
        palette.save(buffer, format="PNG", optimize=True)
        candidate = buffer.getvalue()
        if len(candidate) < len(original):
            file.write_bytes(candidate)
            rows.append({"file": file.relative_to(root).as_posix(),
                         "before": len(original), "after": len(candidate),
                         "originalSize": before_size, "size": list(rgba.size)})
print(json.dumps({"changed": len(rows),
                  "savedBytes": sum(row["before"] - row["after"] for row in rows),
                  "lossyPalette": True, "sourceImagesChanged": False,
                  "assets": rows}, ensure_ascii=False))
