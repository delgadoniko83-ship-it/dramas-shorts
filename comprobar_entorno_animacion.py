#!/usr/bin/env python3
"""Inspecciona capacidad local para inferencia; no descarga modelos ni inicia generación."""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def ejecutar(comando):
    try:
        resultado = subprocess.run(comando, capture_output=True, text=True, timeout=8, check=False)
        return resultado.stdout.strip() if resultado.returncode == 0 else ""
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""


def detectar_gpu():
    salida = ejecutar(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"])
    if not salida:
        return {"disponible": False, "dispositivo": None, "memoria_vram_mb": 0}
    primera = salida.splitlines()[0]
    partes = [p.strip() for p in primera.split(",")]
    try:
        memoria = int(float(partes[-1]))
    except (ValueError, IndexError):
        memoria = 0
    return {"disponible": True, "dispositivo": ",".join(partes[:-1]).strip(), "memoria_vram_mb": memoria}


def detectar_cuda_python():
    try:
        import torch
        disponible = bool(torch.cuda.is_available())
        memoria = int(torch.cuda.get_device_properties(0).total_memory / (1024 * 1024)) if disponible else 0
        nombre = torch.cuda.get_device_name(0) if disponible else None
        return {"torch_instalado": True, "cuda_disponible": disponible,
                "dispositivo": nombre, "memoria_vram_mb": memoria}
    except ImportError:
        return {"torch_instalado": False, "cuda_disponible": False,
                "dispositivo": None, "memoria_vram_mb": 0}
    except Exception as exc:
        return {"torch_instalado": True, "cuda_disponible": False,
                "dispositivo": None, "memoria_vram_mb": 0, "error": str(exc)}


def evaluar(ruta_modelos=None, minimo_vram_mb=9000):
    gpu = detectar_gpu()
    cuda = detectar_cuda_python()
    try:
        disco = shutil.disk_usage(Path.cwd())
        libre_gb = round(disco.free / (1024 ** 3), 2)
    except OSError:
        libre_gb = None
    modelos = Path(ruta_modelos).expanduser() if ruta_modelos else None
    hay_modelos = bool(modelos and modelos.exists() and any(modelos.iterdir()))
    vram = max(gpu["memoria_vram_mb"], cuda["memoria_vram_mb"])
    compatible = bool(cuda["cuda_disponible"] and vram >= minimo_vram_mb)
    return {
        "herramienta": "DramaShorts GPU preflight",
        "solo_inspeccion": True,
        "descarga_modelos": False,
        "inicia_generacion": False,
        "gpu_nvidia": gpu,
        "cuda_python": cuda,
        "disco_libre_gb": libre_gb,
        "directorio_modelos_configurado": str(modelos) if modelos else None,
        "archivos_modelo_detectados": hay_modelos,
        "umbral_vram_mb": minimo_vram_mb,
        "vram_detectada_mb": vram,
        "apto_para_prueba_local": compatible,
        "resultado": "GPU_COMPATIBLE" if compatible else "SIN_GPU_COMPATIBLE",
        "nota": "La compatibilidad no garantiza que el modelo quepa en memoria ni autoriza descargarlo."
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", help="Directorio local de modelos; solo se inspecciona.")
    parser.add_argument("--min-vram-mb", type=int, default=9000)
    parser.add_argument("--output", type=Path, help="Ruta opcional para guardar el informe JSON.")
    args = parser.parse_args()
    if args.min_vram_mb <= 0:
        parser.error("--min-vram-mb debe ser mayor que cero")
    informe = evaluar(args.model_dir, args.min_vram_mb)
    contenido = json.dumps(informe, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(contenido, encoding="utf-8")
    print(contenido, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
