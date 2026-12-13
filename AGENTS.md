# AGENTS.md

Privater Alexa-Skill "Claudia" (de-DE): gesprochene Fragen gehen über AWS Lambda an ein LLM bei OpenRouter.
Mit dem Nutzer auf Deutsch sprechen. Einrichtung und Befehle stehen in `README.md`.

## Aufbau

- `lambda/lambda_function.py`: Skill-Code. Für OpenRouter nur die Standardbibliothek.
- `skill/build_model.py`: Quelle des Sprachmodells, erzeugt `skill/de-DE.json`.
- `skill/skill.json`: Manifest mit Platzhalter `<AWS-KONTO-ID>`.
- `tests/test_skill.py`: Tests ohne Netz und ohne Pakete (`python3 tests/test_skill.py`).

## Regeln

- `de-DE.json` nicht von Hand ändern, sondern `build_model.py` ausführen.
- Alexa schneidet das Fragewort vor dem Slot ab. Jedes Fragewort braucht einen Intent und einen Eintrag in `PREFIXES`.
- Alexa bricht nach etwa 8 Sekunden ab: nur schnelle Modelle, Zeitlimit 6 Sekunden, keine Wiederholungen.
- Keine Schlüssel und keine AWS-Konto-ID committen.
- Amazons Webseiten erlauben keine unautorisierten KI-Agenten. Nicht per Browser fernsteuern, sondern ASK CLI nutzen oder den Nutzer selbst klicken lassen.
- Alexa-hosted Skills lassen sich seit dem 8.12.2026 nicht mehr neu anlegen.

## Bestehende Einrichtung

- Lambda `claudia-alexa`, Region `eu-west-1`, Rolle `claudia-alexa-role`.
- Umgebungsvariablen: `OPENROUTER_API_KEY` (setzt der Nutzer selbst), optional `OPENROUTER_MODEL`.
- Skill "Claudia", Stage `development`, Aufrufname `claudia`.
- Die Skill-ID mit `ask smapi list-skills-for-vendor` nachschlagen. Nicht ungefragt einen zweiten Skill anlegen und andere Skills im Konto nicht anfassen.

## Neuer Rechner

Der Nutzer meldet sich selbst an: `aws login --region eu-west-1` und `ask configure` (AWS-Verknüpfung mit "n" ablehnen, keine Access Keys anlegen).
