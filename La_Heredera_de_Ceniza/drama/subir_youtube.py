#!/usr/bin/env python3
"""Sube los episodios a YouTube (Data API v3, OAuth 2.0), en orden y sin duplicar.

  python subir_youtube.py --simular
  python subir_youtube.py --solo 1                       # sube el 1 en privado
  python subir_youtube.py --programar "2026-12-05 18:00" --cada-horas 24
  python subir_youtube.py --privacidad public --esperar-cuota
"""
import argparse, json, random, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
ESTADO = RAIZ / "estado_subidas.json"
PACIFICO = "America/Los_Angeles"

class Parar(Exception):
    def __init__(self, motivo, mensaje):
        super().__init__(mensaje)
        self.motivo = motivo

def leer_estado():
    return json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {"videos": {}}

def guardar_estado(e):
    tmp = ESTADO.with_suffix(".tmp")
    tmp.write_text(json.dumps(e, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(ESTADO)

def autenticar():
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    token, secreto = RAIZ / "token.json", RAIZ / "client_secret.json"
    cred = Credentials.from_authorized_user_file(token, SCOPES) if token.exists() else None
    if cred and not cred.valid and cred.refresh_token:
        try:
            cred.refresh(Request())
        except RefreshError:
            print("El permiso caducó o fue revocado; vuelve a autorizar.")
            cred = None
    if not cred or not cred.valid:
        if not secreto.exists():
            sys.exit("Falta client_secret.json (ver LEEME.md, paso YouTube).")
        flujo = InstalledAppFlow.from_client_secrets_file(secreto, SCOPES)
        cred = flujo.run_local_server(port=0, prompt="consent", access_type="offline")
    token.write_text(cred.to_json(), encoding="utf-8")
    try:
        token.chmod(0o600)
    except OSError:
        pass
    return build("youtube", "v3", credentials=cred, cache_discovery=False)

def motivo_error(err):
    try:
        return json.loads(err.content.decode())["error"]["errors"][0]["reason"]
    except Exception:
        return ""

def subir(yt, video, cuerpo):
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    medio = MediaFileUpload(str(video), mimetype="video/mp4", chunksize=4 * 1024 * 1024, resumable=True)
    peticion = yt.videos().insert(part="snippet,status", body=cuerpo, media_body=medio)
    intentos, respuesta = 0, None
    while respuesta is None:
        try:
            progreso, respuesta = peticion.next_chunk()
            if progreso:
                print(f"   {int(progreso.progress() * 100)}%", flush=True)
            intentos = 0
            continue
        except HttpError as e:
            motivo = motivo_error(e)
            if motivo in ("quotaExceeded", "dailyLimitExceeded", "uploadLimitExceeded"):
                raise Parar(motivo, str(e))
            if e.resp.status not in (429, 500, 502, 503, 504) and motivo not in ("rateLimitExceeded", "userRateLimitExceeded"):
                raise
            fallo = e
        except (OSError, ConnectionError, TimeoutError) as e:
            fallo = e
        intentos += 1
        if intentos > 8:
            raise Parar("red", f"Demasiados fallos seguidos: {fallo}")
        espera = min(300, 2 ** intentos) + random.random()
        print(f"   error temporal, reintento en {espera:.0f} s")
        time.sleep(espera)
    return respuesta

def esperar_reinicio():
    ahora = datetime.now(ZoneInfo(PACIFICO))
    objetivo = datetime.combine(ahora.date() + timedelta(days=1), datetime.min.time(), ZoneInfo(PACIFICO))
    seg = objetivo.timestamp() - ahora.timestamp() + 300
    print(f"Cuota agotada. Espero {seg / 3600:.1f} h (medianoche del Pacífico). Ctrl+C para salir.")
    time.sleep(seg)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--guiones", default=RAIZ / "guiones_15_episodios.json", type=Path)
    ap.add_argument("--videos", default=RAIZ / "salida_shorts", type=Path)
    ap.add_argument("--solo", help="ej: 1 | 1-5")
    ap.add_argument("--privacidad", choices=["private", "unlisted", "public"], default="private")
    ap.add_argument("--programar", help='fecha del EP1: "AAAA-MM-DD HH:MM"')
    ap.add_argument("--cada-horas", type=float, default=24)
    ap.add_argument("--zona", default="America/Bogota")
    ap.add_argument("--max", type=int, default=15, help="máximo de subidas en esta ejecución")
    ap.add_argument("--esperar-cuota", action="store_true")
    ap.add_argument("--simular", action="store_true", help="muestra el plan sin subir nada")
    a = ap.parse_args()
    datos = json.loads(a.guiones.read_text(encoding="utf-8"))
    estado = leer_estado()
    quiero = None
    if a.solo:
        x, _, y = a.solo.partition("-")
        quiero = set(range(int(x), int(y or x) + 1))
    inicio = None
    if a.programar:
        inicio = datetime.strptime(a.programar, "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo(a.zona))

    plan = []
    for ep in datos["episodios"]:
        n = ep["episodio"]
        if (quiero and n not in quiero) or str(n) in estado["videos"]:
            continue
        video = a.videos / f"ep{n:02d}.mp4"
        if not video.exists():
            print(f"Falta {video.name}: me detengo ahí para no publicar en desorden.")
            break
        status = {"privacyStatus": a.privacidad, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}
        if inicio:
            cuando = inicio + timedelta(hours=a.cada_horas * (n - 1))
            if cuando <= datetime.now(timezone.utc) + timedelta(minutes=15):
                sys.exit(f"La fecha del EP{n} ({cuando:%Y-%m-%d %H:%M}) ya pasó o es demasiado próxima.")
            status["privacyStatus"] = "private"           # requisito de publishAt
            status["publishAt"] = cuando.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        snippet = {"title": ep["youtube"]["titulo"][:100], "description": ep["youtube"]["descripcion"],
                   "tags": ep["youtube"]["etiquetas"], "categoryId": "24",
                   "defaultLanguage": "es", "defaultAudioLanguage": "es"}
        plan.append((n, video, {"snippet": snippet, "status": status}))
    plan = plan[:a.max]
    if not plan:
        print("No hay nada pendiente.")
        return 0
    for n, video, c in plan:
        print(f"EP{n:02d} {c['status']['privacyStatus']:8} {c['status'].get('publishAt', ''):22} {c['snippet']['title']}")
    if a.simular:
        print("(simulación: no se subió nada)")
        return 0

    yt = autenticar()
    i = 0
    while i < len(plan):
        n, video, cuerpo = plan[i]
        print(f"Subiendo EP{n:02d}...")
        try:
            r = subir(yt, video, cuerpo)
        except Parar as p:
            if p.motivo in ("quotaExceeded", "dailyLimitExceeded") and a.esperar_cuota:
                esperar_reinicio()
                yt = autenticar()
                continue
            if p.motivo == "uploadLimitExceeded":
                print("Tu canal alcanzó su límite de subidas. Reintenta en unas 24 horas.")
            elif p.motivo == "red":
                print(p)
            else:
                print("Cuota de la API agotada. Reintenta mañana (se reinicia a medianoche del Pacífico).")
            return 2
        real = r.get("status", {}).get("privacyStatus")
        estado["videos"][str(n)] = {"id": r["id"], "privacidad": real,
                                    "publishAt": cuerpo["status"].get("publishAt"),
                                    "subido": datetime.now(timezone.utc).isoformat()}
        guardar_estado(estado)
        print(f"   OK https://youtu.be/{r['id']} ({real})")
        if real != cuerpo["status"]["privacyStatus"]:
            print("   AVISO: YouTube dejó una privacidad distinta a la pedida. Revisa YouTube Studio.")
        i += 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
