#!/usr/bin/env python3
"""Diagnóstico de GPU para notebooks gratuitos. No descarga modelos ni abre imágenes."""
import json
import platform
import shutil
import subprocess
import sys

def ejecutar(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return {"returncode": p.returncode, "stdout": p.stdout.strip(), "stderr": p.stderr.strip()}
    except Exception as exc:
        return {"error": str(exc)}

def main():
    resultado = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "nvidia_smi_available": shutil.which("nvidia-smi") is not None,
    }
    if resultado["nvidia_smi_available"]:
        resultado["nvidia_smi"] = ejecutar([
            "nvidia-smi",
            "--query-gpu=name,memory.total,memory.free,driver_version",
            "--format=csv,noheader"
        ])
    try:
        import torch
        resultado["pytorch"] = torch.__version__
        resultado["cuda_available"] = torch.cuda.is_available()
        if torch.cuda.is_available():
            resultado["cuda_version"] = torch.version.cuda
            resultado["gpus"] = []
            for i in range(torch.cuda.device_count()):
                props = torch.cuda.get_device_properties(i)
                resultado["gpus"].append({
                    "index": i,
                    "name": props.name,
                    "vram_total_gib": round(props.total_memory / (1024 ** 3), 2),
                })
    except Exception as exc:
        resultado["pytorch_error"] = str(exc)
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
