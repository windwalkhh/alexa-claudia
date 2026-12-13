"""Erzeugt de-DE.json, das Sprachmodell des Skills."""
import json
from pathlib import Path

SAMPLES = {
    "WasIntent": ["was {frage}"],
    "WieIntent": ["wie {frage}"],
    "WerIntent": ["wer {frage}"],
    "WoIntent": ["wo {frage}"],
    "WannIntent": ["wann {frage}"],
    "WarumIntent": ["warum {frage}"],
    "WelcheIntent": ["welche {frage}"],
    "WelcherIntent": ["welcher {frage}"],
    "WelchesIntent": ["welches {frage}"],
    "ObIntent": ["ob {frage}"],
    "ErklaerIntent": ["erkläre {frage}", "erklär {frage}"],
    "FrageIntent": ["frage {frage}", "sag mir {frage}"],
}
BUILTIN = ["Cancel", "Help", "Stop", "NavigateHome", "Fallback"]

intents = [
    {"name": name, "slots": [{"name": "frage", "type": "AMAZON.SearchQuery"}], "samples": samples}
    for name, samples in SAMPLES.items()
]
intents += [{"name": f"AMAZON.{n}Intent", "samples": []} for n in BUILTIN]
model = {"interactionModel": {"languageModel": {"invocationName": "claudia", "intents": intents, "types": []}}}

Path(__file__).with_name("de-DE.json").write_text(
    json.dumps(model, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
