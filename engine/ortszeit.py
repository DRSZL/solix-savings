"""Deutsche Ortszeit (Sommerzeit nach EU-Regel) fuer die in UTC gespeicherten Zeitstempel."""
from datetime import datetime, timedelta

FORMAT = '%Y-%m-%d %H:%M:%S'


def _umstellung(jahr, monat):
    """Letzter Sonntag im Maerz oder Oktober, 01:00 UTC."""
    d = datetime(jahr, monat, 31, 1)
    return d - timedelta(days=(d.weekday() + 1) % 7)


def utc_offset_h(utc):
    """Stunden zwischen UTC und Ortszeit zum Zeitpunkt utc (datetime in UTC)."""
    utc = utc.replace(tzinfo=None)
    return 2 if _umstellung(utc.year, 3) <= utc < _umstellung(utc.year, 10) else 1


def tag_grenzen(tag):
    """Beginn und Ende des Ortstags 'JJJJ-MM-TT' als UTC-Zeitstempel (Ende exklusiv)."""
    def mitternacht(d):
        return (d - timedelta(hours=utc_offset_h(d - timedelta(hours=1)))).strftime(FORMAT)
    d = datetime.strptime(tag, '%Y-%m-%d')
    return mitternacht(d), mitternacht(d + timedelta(days=1))


def sql_ortszeit(jahr):
    """SQL-Ausdruck, der die Spalte timestamp in Ortszeit umrechnet (Daten aus diesem Jahr)."""
    a, e = _umstellung(jahr, 3).strftime(FORMAT), _umstellung(jahr, 10).strftime(FORMAT)
    return (f"datetime(timestamp, CASE WHEN timestamp >= '{a}' AND timestamp < '{e}' "
            f"THEN '+2 hours' ELSE '+1 hours' END)")
