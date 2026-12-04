#!/usr/bin/env python3
"""Valida un episodio exportado antes de considerarlo listo para revisión."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

def probe(path):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format",
        "-of", "json", str(path)
    ], text=True)
    return json.loads(raw)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episodio", type=int, default=1)
    ap.add_argument("--video-dir", type=Path, default=Path("salida_prueba"))
    ap.add_argument("--image-dir", type=Path, default=Path("imagenes"))
    ap.add_argument("--min-seconds", type=float, default=46)
    ap.add_argument("--max-seconds", type=float, default=59)
    args = ap.parse_args()

    n = args.episodio
    video = args.video_dir / f"ep{n:02d}.mp4"
    srt = args.video_dir / f"ep{n:02d}.srt"
    image_dir = args.image_dir / f"ep{n:02d}"
    errors = []
    checks = []

    def check(label, ok, detail):
        checks.append((label, bool(ok), detail))
        if not ok:
            errors.append(label)

    check("MP4 existe", video.is_file() and video.stat().st_size > 100_000,
          f"{video} ({video.stat().st_size if video.exists() else 0} bytes)")
    check("Subtítulos SRT existen", srt.is_file() and srt.stat().st_size > 0,
          str(srt))

    images = sorted(image_dir.glob(f"ep{n:02d}_*")) if image_dir.exists() else []
    check("Siete imágenes de escena", len(images) == 7,
          f"{len(images)} encontradas en {image_dir}")

    if video.is_file() and video.stat().st_size:
        try:
            info = probe(video)
            streams = info.get("streams", [])
            v = next((s for s in streams if s.get("codec_type") == "video"), {})
            a = next((s for s in streams if s.get("codec_type") == "audio"), {})
            duration = float(info.get("format", {}).get("duration", 0))
            check("Video vertical 1080x1920",
                  v.get("width") == 1080 and v.get("height") == 1920,
                  f"{v.get('width')}x{v.get('height')}")
            check("Audio presente", bool(a), a.get("codec_name", "sin pista"))
            check("Duración entre límites",
                  args.min_seconds <= duration <= args.max_seconds,
                  f"{duration:.2f} segundos")
            check("Códec H.264", v.get("codec_name") == "h264",
                  v.get("codec_name", "desconocido"))
            check("Códec AAC", a.get("codec_name") == "aac",
                  a.get("codec_name", "desconocido"))
        except Exception as exc:
            check("Lectura técnica con ffprobe", False, str(exc))

    print(f"\nCONTROL DE CALIDAD · EPISODIO {n:02d}")
    for label, ok, detail in checks:
        print(f"[{'OK' if ok else 'FALLO'}] {label}: {detail}")
    if errors:
        print(f"\nNO APROBADO: {len(errors)} comprobación(es) fallaron.")
        return 1
    print("\nAPROBADO PARA REVISIÓN HUMANA. No se publica automáticamente.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
