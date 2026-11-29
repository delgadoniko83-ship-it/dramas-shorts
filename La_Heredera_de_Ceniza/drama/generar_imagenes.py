#!/usr/bin/env python3
"""Genera las 105 imágenes de la temporada (15 episodios x [gancho + 6 escenas]).

  python generar_imagenes.py                          # Cloudflare FLUX.1-schnell
  python generar_imagenes.py --solo 1-3               # episodios 1 a 3
  python generar_imagenes.py --solo 3:4 --forzar --semilla-extra 1   # rehacer una imagen
  python generar_imagenes.py --exportar-prompts       # prompts para generar a mano en la web
  python generar_imagenes.py --proveedor local --carpeta-local mis_imagenes
  python generar_imagenes.py --proveedor prueba       # tarjetas de relleno, sin internet
"""
import argparse, base64, io, json, os, sys, textwrap, time
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

RAIZ = Path(__file__).resolve().parent
EXTENSIONES = (".png", ".jpg", ".jpeg", ".webp")

class SinCuota(Exception):
    pass

class ErrorFatal(Exception):
    pass

def cargar_env():
    ruta = RAIZ / ".env"
    if ruta.exists():
        for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
            if "=" in linea and not linea.lstrip().startswith("#"):
                k, v = linea.split("=", 1)
                if v.strip():
                    os.environ.setdefault(k.strip(), v.strip().strip("\"'"))

def seleccionar(texto):
    """'1-3,7,9:4' -> {(episodio, escena o None)}"""
    if not texto:
        return None
    sel = set()
    for parte in texto.split(","):
        if ":" in parte:
            e, s = parte.split(":")
            sel.add((int(e), int(s)))
        else:
            a, _, b = parte.partition("-")
            sel.update((e, None) for e in range(int(a), int(b or a) + 1))
    return sel

def cloudflare(prompt, semilla, modelo):
    cuenta, token = os.getenv("CLOUDFLARE_ACCOUNT_ID"), os.getenv("CLOUDFLARE_API_TOKEN")
    if not cuenta or not token:
        raise ErrorFatal("Faltan CLOUDFLARE_ACCOUNT_ID y CLOUDFLARE_API_TOKEN en el archivo .env")
    if modelo == "sdxl":
        nombre = "@cf/stabilityai/stable-diffusion-xl-base-1.0"
        cuerpo = {"prompt": prompt, "seed": semilla, "width": 768, "height": 1344, "num_steps": 20,
                  "negative_prompt": "text, watermark, logo, deformed hands, extra fingers, blurry"}
    else:
        nombre = "@cf/black-forest-labs/flux-1-schnell"
        cuerpo = {"prompt": prompt[:2048], "seed": semilla, "steps": 4}
    r = requests.post(f"https://api.cloudflare.com/client/v4/accounts/{cuenta}/ai/run/{nombre}",
                      headers={"Authorization": f"Bearer {token}"}, json=cuerpo, timeout=180)
    if r.status_code != 200:
        detalle = r.text[:400]
        if "4006" in detalle or "daily free allocation" in detalle.lower():
            raise SinCuota(detalle)
        if r.status_code in (401, 403):
            raise ErrorFatal(f"Cloudflare rechazó las credenciales ({r.status_code}): {detalle}")
        raise RuntimeError(f"HTTP {r.status_code}: {detalle}")
    if r.headers.get("content-type", "").startswith("image/"):
        return r.content
    return base64.b64decode(r.json()["result"]["image"])

def huggingface(prompt, semilla):
    try:
        from huggingface_hub import InferenceClient
    except ImportError:
        raise ErrorFatal("Instala huggingface_hub: pip install huggingface_hub")
    token = os.getenv("HF_TOKEN")
    if not token:
        raise ErrorFatal("Falta HF_TOKEN en .env")
    try:
        img = InferenceClient(token=token).text_to_image(
            prompt, model="black-forest-labs/FLUX.1-schnell", width=768, height=1344, seed=semilla)
    except Exception as e:
        if "402" in str(e):
            raise SinCuota("Hugging Face: sin créditos. Usa --proveedor cloudflare o local.")
        raise
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()

def tarjeta_prueba(ep, num, texto):
    colores = [(60, 15, 25), (15, 25, 55), (50, 35, 10), (25, 45, 40)]
    img = Image.new("RGB", (768, 1344), colores[(ep + num) % 4])
    d = ImageDraw.Draw(img)
    for r in range(380, 40, -40):
        d.ellipse((384 - r, 600 - r, 384 + r, 600 + r), outline=(200, 170, 120), width=3)
    f = ImageFont.load_default(size=34)
    d.text((60, 120), f"PRUEBA EP{ep:02d} #{num}", font=ImageFont.load_default(size=56), fill="white")
    d.multiline_text((60, 520), "\n".join(textwrap.wrap(texto, 36)[:8]), font=f, fill="white")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()

def guardar(datos, destino):
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(datos))).convert("RGB")
    if min(img.size) < 512:
        raise RuntimeError(f"Imagen demasiado pequeña: {img.size}")
    if max(hi for _, hi in img.getextrema()) < 8:
        raise RuntimeError("Imagen completamente negra (posible filtro de contenido)")
    tmp = destino.with_suffix(".tmp")
    img.save(tmp, "PNG")
    tmp.replace(destino)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--guiones", default=RAIZ / "guiones_15_episodios.json", type=Path)
    ap.add_argument("--proveedor", default="cloudflare",
                    choices=["cloudflare", "cloudflare-sdxl", "huggingface", "local", "prueba"])
    ap.add_argument("--salida", default=RAIZ / "imagenes", type=Path)
    ap.add_argument("--carpeta-local", default=RAIZ / "imagenes_locales", type=Path)
    ap.add_argument("--solo", help="ej: 1  |  1-5  |  3:4  |  1,2,9:0")
    ap.add_argument("--forzar", action="store_true", help="regenerar aunque exista")
    ap.add_argument("--semilla-extra", type=int, default=0, help="cambia la semilla al rehacer")
    ap.add_argument("--pausa", type=float, default=1.0, help="segundos entre peticiones")
    ap.add_argument("--exportar-prompts", action="store_true")
    a = ap.parse_args()
    cargar_env()
    datos = json.loads(a.guiones.read_text(encoding="utf-8"))
    sel = seleccionar(a.solo)
    tareas = []
    for ep in datos["episodios"]:
        for esc in [ep["gancho"], *ep["escenas"]]:
            e, n = ep["episodio"], esc["numero"]
            if sel is None or (e, None) in sel or (e, n) in sel:
                tareas.append((e, n, esc["prompt_imagen"]))
    if a.exportar_prompts:
        txt = "\n\n".join(f"### ep{e:02d}_{n:02d}.png\n{p}. aspect ratio 9:16" for e, n, p in tareas)
        (RAIZ / "prompts_manuales.txt").write_text(txt, encoding="utf-8")
        print(f"{len(tareas)} prompts guardados en prompts_manuales.txt")
        return 0
    fallos = []
    for i, (e, n, prompt) in enumerate(tareas, 1):
        destino = a.salida / f"ep{e:02d}" / f"ep{e:02d}_{n:02d}.png"
        etiqueta = f"[{i}/{len(tareas)}] {destino.name}"
        if destino.exists() and not a.forzar:
            print(etiqueta, "ya existe")
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        base = datos["semilla_base"] + e * 100 + n + a.semilla_extra * 10000
        if a.proveedor == "local":
            origen = next((p for p in sorted(a.carpeta_local.glob(f"ep{e:02d}_{n:02d}.*"))
                           if p.suffix.lower() in EXTENSIONES), None)
            if origen is None:
                fallos.append(destino.stem)
                print(etiqueta, "falta en", a.carpeta_local)
                continue
            try:
                guardar(origen.read_bytes(), destino)
                print(etiqueta, "importada")
            except Exception as err:
                fallos.append(destino.stem)
                print(etiqueta, "ERROR:", err)
            continue
        for intento in range(4):
            semilla = base + intento * 7919
            try:
                if a.proveedor == "prueba":
                    bruto = tarjeta_prueba(e, n, prompt)
                elif a.proveedor == "huggingface":
                    bruto = huggingface(prompt, semilla)
                else:
                    bruto = cloudflare(prompt, semilla, "sdxl" if a.proveedor.endswith("sdxl") else "flux")
                guardar(bruto, destino)
                print(etiqueta, "OK")
                break
            except SinCuota as err:
                print(f"\nCuota agotada: {err}\nLa cuota gratuita de Cloudflare se reinicia a las 00:00 UTC "
                      "(19:00 en Colombia). Vuelve a ejecutar: se continúa donde quedó.")
                return 2
            except ErrorFatal as err:
                print("ERROR:", err)
                return 1
            except Exception as err:
                espera = 5 * 2 ** intento
                print(f"{etiqueta} intento {intento + 1} falló: {err}")
                if intento < 3:
                    time.sleep(espera)
        else:
            fallos.append(destino.stem)
        if a.proveedor != "prueba":
            time.sleep(a.pausa)
    if fallos:
        print(f"\nPendientes ({len(fallos)}): {', '.join(fallos)}")
        return 1
    print("\nImágenes listas.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
