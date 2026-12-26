# Alexa-Skill „Solix"

Zeigt die Energie-Landschaft mit Live-Werten auf einem Echo Show: „Alexa, öffne mein Energiehaus".

- `modell-de-DE.json`: Sprachbefehle, in der Alexa Developer Console unter „JSON Editor" einfügen
- `dienst/`: Programmteil, läuft als Google-Cloud-Run-Dienst und liest die Werte von der Solix-Seite

## Einrichten

1. In der [Alexa Developer Console](https://developer.amazon.com/alexa/console/ask) einen Custom Skill auf Deutsch anlegen („Provision your own"), unter „Interfaces" die „Alexa Presentation Language" einschalten.
2. `dienst/adresse.py` anlegen (bleibt lokal, steht in `.gitignore`):
   ```python
   BASIS = "http://DEINE-ADRESSE:5000"
   ```
3. In der Google Cloud Shell im Ordner `dienst` bauen und starten:
   ```bash
   I=us-central1-docker.pkg.dev/PROJEKT/REPOSITORY/solix-alexa:1
   docker build -t $I . && docker push $I
   gcloud run deploy solix-alexa --image $I --region us-central1 --allow-unauthenticated \
     --max-instances 1 --memory 256Mi --timeout 10 --set-env-vars SKILL_ID=DEINE-SKILL-ID
   ```
4. Die Adresse des Dienstes im Skill unter „Endpoint" als HTTPS eintragen (Zertifikat: Sub-Domain mit Wildcard-Zertifikat), „Build skill" klicken und unter „Test" auf „Development" stellen.
