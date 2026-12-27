import requests
from datetime import datetime, timezone

GOE_TOKEN  = "9je6uR58lSJVgsn9G9208HrZaJifG78B"
GOE_SERIAL = "278768"
GOE_URL    = f"https://{GOE_SERIAL}.api.v3.go-e.io/api/status"

def get_goe_snapshot():
    try:
        r = requests.get(GOE_URL, params={
            "token": GOE_TOKEN,
            "filter": "nrg,wh,car,alw,eto"
        }, timeout=3)
        d = r.json()
        if not r.ok or not d.get("eto"):
            # Ohne Zaehlerstand ist die Antwort unbrauchbar: nicht als Nullen weitergeben
            print(f"❌ Go-e liefert keine Daten: HTTP {r.status_code} {r.text[:150]}")
            return None
        nrg = d.get("nrg", [0]*16)
        power_w = float(nrg[11]) if len(nrg) > 11 else 0.0
        return {
            "timestamp":  datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            "car_status": int(d.get("car", 0)),
            "power_w":    power_w,
            "session_wh": float(d.get("wh", 0)),
            "total_kwh":  float(d.get("eto", 0)) / 1000.0,
            "allowed":    1 if d.get("alw") else 0,
        }
    except Exception as e:
        # Nur der Fehlertyp: der Text kann die Adresse mit dem Token enthalten
        print(f"❌ Go-e Fehler: {type(e).__name__}")
        return None
