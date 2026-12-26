"""Eingang fuer Google Cloud Run: nimmt Anfragen von Alexa an, aber nur vom eigenen Skill (SKILL_ID)."""
import os
from datetime import datetime, timezone

import functions_framework

from lambda_function import lambda_handler


@functions_framework.http
def alexa(anfrage):
    e = anfrage.get_json(silent=True)
    try:
        skill = e['context']['System']['application']['applicationId']
        alter = datetime.now(timezone.utc) - datetime.fromisoformat(e['request']['timestamp'].replace('Z', '+00:00'))
    except (KeyError, TypeError, ValueError):
        return 'Ungueltige Anfrage', 400
    if skill != os.environ.get('SKILL_ID') or abs(alter.total_seconds()) > 150:
        return 'Nicht erlaubt', 403
    return lambda_handler(e, None)
