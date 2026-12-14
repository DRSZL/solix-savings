"""Inkrementelle Gesamtsummen ueber anker_snapshots und goe_snapshots.

Statt bei jedem Dashboard-Refresh die komplette Tabelle zu scannen, wird beim
ersten Aufruf einmal alles summiert und danach nur noch ueber die neuen Zeilen
(id > zuletzt verarbeitete id) addiert. Die Ergebnisse sind identisch mit den
frueheren Full-Scan-Abfragen. Es wird nichts in die Datenbank geschrieben,
der Zwischenstand liegt nur im Speicher des Dashboard-Prozesses.
"""
import os
import threading
from datetime import datetime

from database.db import get_connection

_lock = threading.Lock()


def _interval_case():
    sw = os.getenv("INTERVAL_SWITCH_TS", "2026-03-17 13:00:00")
    sb = int(os.getenv("INTERVAL_BEFORE_S", 30))
    sa = int(os.getenv("INTERVAL_AFTER_S", 15))
    return f"CASE WHEN timestamp >= '{sw}' THEN {sa} ELSE {sb} END"


# -- Anker: Anzahl Snapshots + Energie-Summen --------------------------------
_anker = {"last_id": 0, "count": 0, "pv": 0.0, "grid_to_bat": 0.0,
          "discharge": 0.0, "pv1": 0.0, "pv2": 0.0, "pv3": 0.0, "pv4": 0.0}


def anker_totals():
    """Gibt Anzahl und Wattsekunden-Summen aller anker_snapshots zurueck."""
    iv = _interval_case()
    with _lock:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute(f'''SELECT COUNT(*), MAX(id),
                    SUM((pv1_w+pv2_w+pv3_w+pv4_w) * {iv}),
                    SUM(grid_to_bat_w   * {iv}),
                    SUM(bat_discharge_w * {iv}),
                    SUM(pv1_w * {iv}), SUM(pv2_w * {iv}),
                    SUM(pv3_w * {iv}), SUM(pv4_w * {iv})
                FROM anker_snapshots WHERE id > ?''', (_anker["last_id"],))
            row = c.fetchone()
        finally:
            conn.close()
        if row and row[0]:
            _anker["count"]       += row[0]
            _anker["last_id"]      = row[1]
            _anker["pv"]          += row[2] or 0
            _anker["grid_to_bat"] += row[3] or 0
            _anker["discharge"]   += row[4] or 0
            _anker["pv1"]         += row[5] or 0
            _anker["pv2"]         += row[6] or 0
            _anker["pv3"]         += row[7] or 0
            _anker["pv4"]         += row[8] or 0
        return dict(_anker)


# -- go-e: kumulierte Ladekosten + laufende Session --------------------------
_goe = {"last_id": 0, "total_cost": 0.0, "session_cost": 0.0, "last_ts": None}


def goe_costs(goe_interval_s):
    """Kumulierte Ladekosten und Kosten der aktuellen Session.

    Gleiche Logik wie vorher in /api/goe: jede Ladezeile (power_w > 0) wird mit
    dem zum Zeitpunkt gueltigen Tibber-Preis bewertet; eine Pause > 180 s
    beginnt eine neue Session. Zeilen, fuer die noch kein Preis existiert,
    werden beim naechsten Aufruf erneut versucht.
    """
    with _lock:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute('''SELECT id, timestamp, power_w FROM goe_snapshots
                         WHERE id > ? AND power_w > 0 ORDER BY id ASC''',
                      (_goe["last_id"],))
            # ORDER BY id nutzt den Primaerschluessel (kein Index-Scan); danach
            # wie bisher nach Zeit sortieren.
            rows = sorted(c.fetchall(), key=lambda r: r[1])
            if rows:
                c.execute('''SELECT timestamp, price_eur_kwh FROM tibber_prices
                             WHERE timestamp <= ? ORDER BY timestamp DESC LIMIT 1''',
                          (rows[0][1],))
                first = c.fetchone()
                c.execute('''SELECT timestamp, price_eur_kwh FROM tibber_prices
                             WHERE timestamp > ? ORDER BY timestamp ASC''',
                          (first[0] if first else '',))
                prices = ([first] if first else []) + c.fetchall()
            else:
                prices = []
        finally:
            conn.close()

        import bisect
        p_ts = [p[0] for p in prices]
        p_pr = [p[1] for p in prices]
        for r_id, r_ts, r_power in rows:
            # Nur Zeilen festschreiben, fuer die schon ein spaeterer Preis existiert.
            # So ist sicher, dass der gueltige Preis fuer diesen Zeitpunkt bereits
            # gespeichert ist; der Rest wird beim naechsten Aufruf verarbeitet.
            if not p_ts or r_ts >= p_ts[-1]:
                break
            idx = bisect.bisect_right(p_ts, r_ts) - 1
            if idx < 0:
                # Vor dem ersten bekannten Preis: wie bisher ignorieren
                _goe["last_id"] = max(_goe["last_id"], r_id)
                continue
            kwh = (r_power * goe_interval_s) / 3_600_000.0
            cost = kwh * p_pr[idx]
            _goe["total_cost"] += cost
            if _goe["last_ts"] is None:
                _goe["session_cost"] = cost
            else:
                diff = (datetime.strptime(r_ts, '%Y-%m-%d %H:%M:%S') -
                        datetime.strptime(_goe["last_ts"], '%Y-%m-%d %H:%M:%S')).total_seconds()
                _goe["session_cost"] = cost if diff > 180 else _goe["session_cost"] + cost
            _goe["last_ts"] = r_ts
            _goe["last_id"] = max(_goe["last_id"], r_id)
        return dict(_goe)
