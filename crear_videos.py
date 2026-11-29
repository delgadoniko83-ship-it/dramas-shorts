#!/usr/bin/env python3
"""Monta los Shorts 1080x1920: voz (edge-tts), Ken Burns, fundidos, música y subtítulos.

  python crear_videos.py                    # los 15 episodios
  python crear_videos.py --solo 1           # solo el episodio 1
  python crear_videos.py --solo 1 --tts simulado   # prueba sin internet (sin voz real)
"""
import argparse, asyncio, hashlib, json, random, shutil, subprocess, sys, time, wave
from pathlib import Path
import numpy as np
from PIL import Image

RAIZ = Path(__file__).resolve().parent
W, H, FPS, SR = 1080, 1920, 30, 48000
DUR_MIN, DUR_MAX = 46.0, 59.0
PAUSA, COLA, FUNDIDO = 0.22, 1.0, 9          # FUNDIDO en fotogramas

def correr(cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, errors="replace", **kw)
    if r.returncode:
        raise RuntimeError(f"Falló {cmd[0]}:\n{r.stderr[-2000:]}")
    return r.stdout

# ---------- Voz ----------
async def _edge(texto, voz, mp3):
    import edge_tts
    com = edge_tts.Communicate(texto, voz["nombre"], rate=voz["velocidad"], pitch=voz["tono"],
                               boundary="WordBoundary")
    palabras = []
    with open(mp3, "wb") as f:
        async for trozo in com.stream():
            if trozo["type"] == "audio":
                f.write(trozo["data"])
            elif trozo["type"] == "WordBoundary":
                ini = trozo["offset"] / 1e7
                palabras.append([ini, ini + trozo["duration"] / 1e7, trozo["text"]])
    return palabras

def sintetizar(texto, voz, base, modo):
    """Devuelve (wav, palabras). Usa caché si el texto y la voz no cambiaron."""
    clave = hashlib.sha1(json.dumps([texto, voz, modo]).encode()).hexdigest()[:10]
    wav, meta = Path(f"{base}_{clave}.wav"), Path(f"{base}_{clave}.json")
    if wav.exists() and meta.exists():
        return wav, json.loads(meta.read_text(encoding="utf-8"))
    if modo == "simulado":
        palabras, t = [], 0.05
        for p in texto.split():
            d = 0.16 + 0.035 * len(p)
            palabras.append([t, t + d, p.strip("¿?¡!.,:;«»")])
            t += d + 0.04
        x = np.zeros(int((t + 0.1) * SR), np.float32)
        for ini, fin, _ in palabras:
            n = int((fin - ini) * SR)
            x[int(ini * SR):int(ini * SR) + n] = 0.12 * np.sin(2 * np.pi * 190 * np.arange(n) / SR) * np.hanning(n)
        escribir_wav(wav, x)
    else:
        mp3 = Path(f"{base}_{clave}.mp3")
        for intento in range(4):
            try:
                palabras = asyncio.run(_edge(texto, voz, mp3))
                if not palabras:
                    raise RuntimeError("edge-tts no devolvió marcas de palabra")
                break
            except ImportError:
                raise SystemExit("Falta edge-tts: pip install -r requirements.txt")
            except Exception as e:
                if intento == 3:
                    raise
                print(f"   edge-tts reintento {intento + 1}: {e}")
                time.sleep(3 * 2 ** intento)
        correr(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-ar", SR, "-ac", 1, "-c:a", "pcm_s16le", wav])
    meta.write_text(json.dumps(palabras, ensure_ascii=False), encoding="utf-8")
    return wav, palabras

def leer_wav(ruta):
    with wave.open(str(ruta), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768

def escribir_wav(ruta, x):
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())

# ---------- Música ----------
def musica_sintetica(ruta):
    """Colchón ambiental original generado por código (sin derechos de terceros)."""
    acordes = [(110.0, 130.81, 164.81), (87.31, 110.0, 130.81), (130.81, 164.81, 196.0), (98.0, 123.47, 146.83)]
    largo = 8 * SR
    t = np.arange(largo) / SR
    env = np.minimum(1, np.minimum(t / 1.5, (8 - t) / 1.5))
    bloques = []
    for ac in acordes:
        s = sum(np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2.003 * f * t) for f in ac)
        pulso = np.sin(2 * np.pi * ac[0] / 2 * t) * np.exp(-6 * (t % 1.0))     # latido grave
        bloques.append((0.12 * s * (0.85 + 0.15 * np.sin(2 * np.pi * 0.25 * t)) + 0.25 * pulso) * env)
    escribir_wav(ruta, np.concatenate(bloques * 2).astype(np.float32))

def elegir_musica(carpeta, trabajo, episodio):
    pistas = sorted(p for p in carpeta.glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg", ".flac"))
    if pistas:
        return pistas[(episodio - 1) % len(pistas)]
    ruta = trabajo / "musica_sintetica.wav"
    if not ruta.exists():
        musica_sintetica(ruta)
    return ruta

# ---------- Subtítulos ----------
def palabras_visibles(texto, marcas):
    """Recupera la puntuación original alrededor de cada palabra marcada por el TTS."""
    pos, cursor = [], 0
    for _, _, p in marcas:
        i = texto.find(p, cursor)
        if i >= 0:
            cursor = i + len(p)
            while i > 0 and texto[i - 1] in "¿¡«\"(":
                i -= 1
        pos.append(i)
    res = []
    for k, (ini, fin, p) in enumerate(marcas):
        sig = next((x for x in pos[k + 1:] if x >= 0), len(texto))
        visible = texto[0 if k == 0 else pos[k]:sig].strip() if pos[k] >= 0 else p
        res.append((ini, fin, visible or p))
    return res

def agrupar(palabras, desfase, fin_escena):
    """Bloques de 1-4 palabras, cortando en la puntuación y repartiendo de forma pareja."""
    clausulas, actual = [], []
    for p in palabras:
        actual.append(p)
        if p[2][-1] in ".,;?!:":
            clausulas.append(actual)
            actual = []
    if actual:
        clausulas.append(actual)
    grupos = []
    for c in clausulas:
        letras = len(" ".join(x[2] for x in c))
        partes = min(len(c), max(-(-len(c) // 4), -(-letras // 22), 1))
        cortes = [round(i * len(c) / partes) for i in range(partes + 1)]
        grupos += [c[x:y] for x, y in zip(cortes, cortes[1:])]
    cues = []
    for k, g in enumerate(grupos):
        ini = desfase + g[0][0]
        fin = desfase + (grupos[k + 1][0][0] if k + 1 < len(grupos) else g[-1][1] + 0.25)
        cues.append((ini, min(fin, fin_escena), " ".join(x[2] for x in g)))
    return cues

def t_ass(t):
    c = int(round(t * 100))
    return f"{c // 360000}:{c // 6000 % 60:02d}:{c // 100 % 60:02d}.{c % 100:02d}"

def t_srt(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

def escribir_subtitulos(ruta_ass, ruta_srt, cues, ep, total, total_eps, serie, fuente):
    estilo = "Style: {},{},{},{},&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{},2,{},70,70,{},1"
    lineas = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "",
              "[V4+ Styles]",
              "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,"
              "Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
              estilo.format("Sub", fuente, 78, "&H00FFFFFF", 6, 2, 520),
              estilo.format("Gancho", fuente, 112, "&H0000E5FF", 8, 8, 330),
              estilo.format("Marca", fuente, 40, "&H00FFFFFF", 3, 8, 170),
              estilo.format("Final", fuente, 76, "&H0000E5FF", 6, 8, 330),
              "", "[Events]", "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
    def ev(ini, fin, est, txt):
        lineas.append(f"Dialogue: 0,{t_ass(ini)},{t_ass(fin)},{est},,0,0,0,,{txt}")
    limpio = lambda s: s.replace("{", "(").replace("}", ")")
    ev(0, total, "Marca", f"{serie.upper()} · EP {ep['episodio']}")
    ev(0, 3, "Gancho", r"{\fad(0,200)\fscx80\fscy80\t(0,180,\fscx100\fscy100)}" + limpio(ep["gancho"]["texto_pantalla"]))
    ev(total - 1.6, total, "Final", r"{\fad(250,0)}" + ("FIN DE TEMPORADA" if ep["episodio"] == total_eps else "CONTINUARÁ..."))
    for ini, fin, txt in cues:
        ev(ini, fin, "Sub", limpio(txt))
    ruta_ass.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    ruta_srt.write_text("".join(f"{i}\n{t_srt(a)} --> {t_srt(b)}\n{t}\n\n"
                                for i, (a, b, t) in enumerate(cues, 1)), encoding="utf-8")

# ---------- Animación ----------
def cargar_imagen(ruta):
    img = Image.open(ruta).convert("RGB")
    # Pre-escalado una sola vez: la imagen siempre cubre 1080x1920
    k = max(W / img.width, H / img.height)
    if k > 1:
        img = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    return img

def fotograma(img, mov, p):
    """p en [0,1]. Recorte con coordenadas decimales para un movimiento sin vibración."""
    p = p * p * (3 - 2 * p) * 0.7 + p * 0.3
    bh = min(img.height, img.width * H / W)
    bw = bh * W / H
    z = {"zoom_in": 1.001 + 0.14 * p, "zoom_out": 1.14 - 0.14 * p}.get(mov, 1.14)
    cw, ch = bw / z, bh / z
    cx, cy = img.width / 2, img.height / 2
    rx = min((img.width - cw) / 2, 0.14 * bw)
    ry = (img.height - ch) / 2
    if mov == "pan_left":
        cx += rx * (1 - 2 * p)
    elif mov == "pan_right":
        cx -= rx * (1 - 2 * p)
    elif mov == "pan_up":
        cy += ry * (1 - 2 * p)
    elif mov == "pan_down":
        cy -= ry * (1 - 2 * p)
    x = max(0.0, min(cx - cw / 2, img.width - cw))
    y = max(0.0, min(cy - ch / 2, img.height - ch))
    return img.resize((W, H), Image.BICUBIC, box=(x, y, x + cw, y + ch))

# ---------- Montaje ----------
def montar(ep, datos, a):
    n = ep["episodio"]
    escenas = [ep["gancho"], *ep["escenas"]]
    imagenes = []
    for e in escenas:
        carpeta = a.imagenes / f"ep{n:02d}"
        ruta = next((carpeta / f"ep{n:02d}_{e['numero']:02d}{x}" for x in (".png", ".jpg", ".jpeg", ".webp")
                     if (carpeta / f"ep{n:02d}_{e['numero']:02d}{x}").exists()), None)
        if ruta is None:
            raise RuntimeError(f"Falta la imagen ep{n:02d}_{e['numero']:02d} (ejecuta generar_imagenes.py)")
        imagenes.append(ruta)
    trabajo = (a.trabajo / f"ep{n:02d}").resolve()
    trabajo.mkdir(parents=True, exist_ok=True)
    voces = [sintetizar(e["narracion"], datos["voz"], trabajo / f"voz{e['numero']:02d}", a.tts) for e in escenas]

    # Ajuste de duración a 46-59 s
    audios = [leer_wav(w) for w, _ in voces]
    habla = sum(len(x) for x in audios) / SR
    fijo = PAUSA * len(escenas) + COLA
    tempo = 1.0
    if habla + fijo > DUR_MAX:
        tempo = habla / (DUR_MAX - fijo - 0.2)
        if tempo > 1.3:
            raise RuntimeError(f"Narración demasiado larga ({habla:.1f}s). Acorta el texto o sube la velocidad.")
        for i, (w, _) in enumerate(voces):
            rapido = w.with_name(w.stem + "_rapido.wav")
            correr(["ffmpeg", "-y", "-v", "error", "-i", w, "-af", f"atempo={tempo:.4f}", "-c:a", "pcm_s16le", rapido])
            audios[i] = leer_wav(rapido)
        habla = sum(len(x) for x in audios) / SR
    extra = max(0.0, DUR_MIN - (habla + fijo)) / len(escenas)

    limites, t = [0], 0.0
    for i, x in enumerate(audios):
        t += len(x) / SR + PAUSA + extra + (COLA if i == len(audios) - 1 else 0)
        limites.append(round(t * FPS))
    total = limites[-1] / FPS
    spf = SR // FPS
    pista = np.zeros(limites[-1] * spf, np.float32)
    cues = []
    for i, (x, (_, marcas)) in enumerate(zip(audios, voces)):
        ini = limites[i] * spf
        pista[ini:ini + len(x)] = x[:len(pista) - ini]
        marcas = [(p / tempo, q / tempo, s) for p, q, s in marcas]
        cues += agrupar(palabras_visibles(escenas[i]["narracion"], marcas), limites[i] / FPS, limites[i + 1] / FPS)
    voz_wav = trabajo / "voz_completa.wav"
    escribir_wav(voz_wav, pista)

    salida = a.salida.resolve()
    salida.mkdir(parents=True, exist_ok=True)
    escribir_subtitulos(trabajo / "subs.ass", salida / f"ep{n:02d}.srt", cues, ep, total,
                        len(datos["episodios"]), datos["serie"], a.fuente)
    correr(["ffmpeg", "-y", "-v", "error", "-i", voz_wav, "-b:a", "192k", salida / f"ep{n:02d}.mp3"])
    musica = elegir_musica(a.musica, a.trabajo.resolve(), n).resolve()
    parcial = salida / f"ep{n:02d}.parcial.mp4"
    filtro = (f"[0:v]ass=subs.ass,format=yuv420p[v];"
              f"[1:a]aresample={SR},asplit=2[voz][llave];"
              f"[2:a]aresample={SR},aformat=channel_layouts=mono,volume={a.volumen_musica},"
              f"afade=t=in:d=1,afade=t=out:st={total - 1.5:.2f}:d=1.5[mus];"
              f"[mus][llave]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[bajo];"
              f"[voz][bajo]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,"
              f"aresample={SR}[a]")
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
           "-i", str(voz_wav), "-stream_loop", "-1", "-i", str(musica),
           "-filter_complex", filtro, "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}",
           "-c:v", "libx264", "-preset", a.preset, "-crf", "20", "-r", str(FPS),
           "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-movflags", "+faststart", str(parcial)]
    log = trabajo / "ffmpeg.log"
    with open(log, "wb") as err:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=err, cwd=trabajo)
        try:
            anterior = None
            for i, ruta in enumerate(imagenes):
                img = cargar_imagen(ruta)
                cuantos = limites[i + 1] - limites[i]
                for f in range(cuantos):
                    cuadro = fotograma(img, escenas[i]["movimiento"], f / max(1, cuantos - 1))
                    if anterior is not None and f < FUNDIDO:
                        cuadro = Image.blend(anterior, cuadro, (f + 1) / (FUNDIDO + 1))
                    if i == len(imagenes) - 1 and f >= cuantos - FUNDIDO:
                        cuadro = Image.blend(cuadro, Image.new("RGB", (W, H)), (f - cuantos + FUNDIDO + 1) / FUNDIDO)
                    proc.stdin.write(cuadro.tobytes())
                anterior = fotograma(img, escenas[i]["movimiento"], 1.0)
            proc.stdin.close()
        except (BrokenPipeError, OSError):
            pass
        except BaseException:
            proc.kill()
            raise
        codigo = proc.wait()
    if codigo:
        raise RuntimeError("FFmpeg falló:\n" + log.read_text(errors="replace")[-2000:])
    final = salida / f"ep{n:02d}.mp4"
    parcial.replace(final)
    return final, total

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--guiones", default=RAIZ / "guiones_15_episodios.json", type=Path)
    ap.add_argument("--imagenes", default=RAIZ / "imagenes", type=Path)
    ap.add_argument("--musica", default=RAIZ / "musica", type=Path, help="tus pistas libres de derechos")
    ap.add_argument("--salida", default=RAIZ / "salida_shorts", type=Path)
    ap.add_argument("--trabajo", default=RAIZ / "trabajo", type=Path)
    ap.add_argument("--solo", help="ej: 1 | 1-5 | 2,7")
    ap.add_argument("--tts", choices=["edge", "simulado"], default="edge")
    ap.add_argument("--voz", help="ej: es-CO-SalomeNeural")
    ap.add_argument("--fuente", default="Arial")
    ap.add_argument("--volumen-musica", type=float, default=0.22)
    ap.add_argument("--preset", default="medium", help="x264: ultrafast ... slow")
    ap.add_argument("--forzar", action="store_true")
    a = ap.parse_args()
    for prog in ("ffmpeg", "ffprobe"):
        if not shutil.which(prog):
            sys.exit(f"No encuentro {prog}. Instala FFmpeg (ver LEEME.md).")
    if "ass" not in correr(["ffmpeg", "-hide_banner", "-filters"]).split():
        sys.exit("Tu FFmpeg no incluye libass; instala una compilación completa.")
    datos = json.loads(a.guiones.read_text(encoding="utf-8"))
    if a.voz:
        datos["voz"]["nombre"] = a.voz
    if a.tts == "simulado" and a.salida == RAIZ / "salida_shorts":
        a.salida = RAIZ / "salida_prueba"
    quiero = None
    if a.solo:
        quiero = set()
        for parte in a.solo.split(","):
            x, _, y = parte.partition("-")
            quiero.update(range(int(x), int(y or x) + 1))
    fallos = []
    for ep in datos["episodios"]:
        n = ep["episodio"]
        if quiero and n not in quiero:
            continue
        if (a.salida / f"ep{n:02d}.mp4").exists() and not a.forzar:
            print(f"EP{n:02d} ya existe (usa --forzar para rehacer)")
            continue
        print(f"EP{n:02d} {ep['titulo']}...", flush=True)
        try:
            ruta, dur = montar(ep, datos, a)
            print(f"   OK {ruta} ({dur:.1f} s)")
        except Exception as e:
            fallos.append(n)
            print(f"   ERROR: {e}")
    if fallos:
        print("Episodios con error:", fallos)
    return 1 if fallos else 0

if __name__ == "__main__":
    sys.exit(main())
