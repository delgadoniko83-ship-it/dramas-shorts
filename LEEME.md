# La Heredera de Ceniza — guía rápida

## 1. Instalar
- Python 3.10 o superior.
- FFmpeg con libass: Windows `winget install Gyan.FFmpeg` · macOS `brew install ffmpeg-full` o una compilación que incluya libass · Linux `sudo apt install ffmpeg`.
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Imágenes (105 en total)
**Cloudflare Workers AI (recomendado):** crea una cuenta gratuita, entra en *Workers AI → Use REST API*, copia el Account ID y crea un API Token. Pégalos en `.env` (copia de `.env.example`). No actives el plan de pago.
```bash
python generar_imagenes.py --solo 1     # revisa el estilo primero
python generar_imagenes.py
```
- Cuota gratuita: 10 000 neuronas al día, reinicio 00:00 UTC (19:00 en Colombia). Según la tarifa publicada, una imagen FLUX de 4 pasos ronda 58 neuronas, así que las 105 deberían caber en un día. Es un cálculo: si se agota, vuelve a ejecutar tras el reinicio.
- FLUX entrega imagen cuadrada y el montaje la recorta a 9:16 por el centro. `--proveedor cloudflare-sdxl` pide formato vertical (modelo distinto; no mezcles ambos en una temporada).
- **Hugging Face:** opcional. Su página de precios indica que las cuentas gratuitas no incluyen créditos mensuales, así que no sirve como vía de costo cero.
- **A mano en la web:** `python generar_imagenes.py --exportar-prompts`, guarda cada imagen con el nombre indicado en `imagenes_locales/` y ejecuta `--proveedor local`.
- Rehacer una imagen: `--solo 3:4 --forzar --semilla-extra 1`

## 3. Videos
```bash
python crear_videos.py --solo 1
python crear_videos.py
```
Salida en `salida_shorts/`: `epNN.mp4`, `.mp3`, `.srt`.
- Rehacer: añade `--forzar`. Otra voz: `--voz es-CO-SalomeNeural`.
- Música: pon pistas libres de derechos en `musica/` (por ejemplo, de la Biblioteca de audio de YouTube) y revisa su licencia. Sin archivos, se usa un fondo sintético sencillo creado por el script.
- `edge-tts` es gratuito y sin clave, pero usa un servicio no oficial de Microsoft: puede fallar o cambiar. Actualiza con `pip install -U edge-tts`.
- Prueba sin internet: `python generar_imagenes.py --proveedor prueba --salida imagenes_prueba` y luego `python crear_videos.py --imagenes imagenes_prueba --tts simulado --solo 1`.

## 4. YouTube
1. En https://console.cloud.google.com crea un proyecto y activa **YouTube Data API v3**.
2. Configura la pantalla de consentimiento OAuth (externa) y añade tu correo como usuario de prueba.
3. Crea una credencial **ID de cliente OAuth → App de escritorio**, descarga el JSON y renómbralo `client_secret.json`.
4. Ejecuta:
```bash
python subir_youtube.py --simular
python subir_youtube.py --solo 1
python subir_youtube.py --programar "AAAA-MM-DD 18:00"   # el resto, uno por día
```
- Por defecto sube en **privado** para que revises. Con `--programar`, la fecha es la del EP1 y cada episodio se separa 24 h; usa la misma fecha en todas las ejecuciones.
- Un video ya subido (registrado en `estado_subidas.json`) no se vuelve a subir ni a reprogramar: para el EP1 de prueba, cambia su visibilidad en YouTube Studio.
- Cuota: la documentación indica un cupo propio de 100 llamadas diarias a `videos.insert`. Tu canal puede tener además un límite menor.
- Privados forzados: la documentación vigente dice que los proyectos sin verificar ya no quedan restringidos a privado, pero hay textos antiguos que dicen lo contrario. Comprueba con el primer video.
- Con la app en estado "Testing", Google caduca el permiso a los 7 días; el script te pedirá autorizar de nuevo.
- Los videos se marcan como contenido sintético y no dirigidos a niños.
