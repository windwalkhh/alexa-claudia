# Claude über Alexa fragen

Danach geht: "Alexa, frag Claudia, warum der Himmel blau ist" oder "Alexa, öffne Claudia".

## Du brauchst

- Ein Konto auf https://openrouter.ai mit Guthaben und einem API-Schlüssel.
- Ein AWS-Konto (verlangt eine Kreditkarte).
- Ein Konto auf https://developer.amazon.com, mit derselben E-Mail wie dein Echo.

## 1. Paket bauen

Im Terminal, in diesem Ordner:

```bash
./build.sh
```

## 2. Skill anlegen (developer.amazon.com, Alexa Developer Console)

1. Create Skill: Name "Claudia", Sprache German (DE), Typ Custom, Hosting "Provision your own".
2. Build > Interaction Model > JSON Editor: Inhalt von `skill/de-DE.json` einfügen, speichern, Build.
3. Build > Endpoint: AWS Lambda ARN wählen und die Skill-ID kopieren.

## 3. Lambda anlegen (AWS-Konsole, Region Europa (Irland) eu-west-1)

1. Funktion erstellen: Python 3.13, x86_64.
2. Code > Upload from > .zip file: `lambda.zip`.
3. Configuration > General: Timeout 8 Sekunden, Speicher 512 MB.
4. Configuration > Environment variables: `OPENROUTER_API_KEY` = dein Schlüssel. Optional `OPENROUTER_MODEL` = anderes Modell.
5. Add trigger > Alexa (Alexa Skills Kit), Skill-ID aus Schritt 2.3 eintragen.
6. Die ARN der Funktion kopieren und in der Alexa Console unter Endpoint eintragen, speichern.

## 4. Testen

Alexa Console > Test: auf "Development" stellen. Tippen: "frag claudia warum der himmel blau ist".
Danach funktioniert es auch auf deinen Echos. Veröffentlichen musst du den Skill nicht.

## Gut zu wissen

- Die Frage muss mit was, wie, wer, wo, wann, warum, welche(r/s), ob, erkläre, frage oder "sag mir" beginnen.
- Standardmodell ist `anthropic/claude-haiku-5.5`, weil Alexa nach etwa 8 Sekunden abbricht. Ein anderes Modell von https://openrouter.ai/models stellst du mit `OPENROUTER_MODEL` ein; es muss schnell sein.
- Das Modell hat hier keinen Internetzugriff, also kein Wetter und keine Nachrichten.
- Fehler stehen in AWS unter CloudWatch Logs.

## Nur "Alexa, sag mal Claudia" sagen (Routine)

Alexa-App > Mehr > Routinen > neue Routine:
- Wenn: Sprache, "sag mal Claudia"
- Aktion: Skills > "Claudia" (falls der Skill dort fehlt: Aktion "Benutzerdefiniert" mit "öffne claudia")

Dann "Alexa, sag mal Claudia" sagen, die Begrüßung abwarten und die Frage stellen.

## Änderungen ausrollen (Kommandozeile)

Braucht die AWS CLI (`aws login`) und die ASK CLI (`ask configure`, AWS-Verknüpfung mit "n" ablehnen).

Tests und Lambda-Code:

```bash
python3 tests/test_skill.py
```

```bash
./build.sh && aws lambda update-function-code --region eu-west-1 --function-name claudia-alexa --zip-file fileb://lambda.zip
```

Sprachmodell (`SKILL_ID` steht in der Alexa Console):

```bash
python3 skill/build_model.py && ask smapi set-interaction-model -s SKILL_ID -g development -l de-DE --interaction-model file:skill/de-DE.json
```

`skill/skill.json` enthält den Platzhalter `<AWS-KONTO-ID>`. Vor einem `ask smapi update-skill-manifest` die eigene ID einsetzen.
