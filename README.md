# Landesbanken News Agent

Ein FastAPI-Service, der frei zugängliche Nachrichten und Pressemeldungen zu deutschen Landesbanken sammelt und eine **deutsche Zusammenfassung** sowie eine Markdown-Tabelle zurückgibt.

## Voraussetzungen
- Python 3.11+
- Optional: Docker

## Lokaler Start
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Dann öffne: `http://localhost:8000/landesbanken-news?days=14`

## Docker
```bash
docker build -t landesbanken-news .
docker run -p 8000:8000 landesbanken-news
```

## Copilot Studio Integration
- Lade `openapi.yaml` in Copilot Studio hoch.
- Setze die URL auf deine Deployment-Adresse.
- Teste mit Prompts wie:
  - "Zeige die neuesten Nachrichten zu LBBW und BayernLB der letzten 10 Tage."

## Nächste Schritte
- CSS-Selektoren für Presseseiten optimieren.
- Caching und Scheduler hinzufügen.
- Optional: Übersetzungen für englische Artikel.
