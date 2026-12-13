"""Alexa-Skill, der gesprochene Fragen über OpenRouter an ein LLM weitergibt."""
import json
import logging
import os
import re
import urllib.error
import urllib.request
from xml.sax.saxutils import escape

from ask_sdk_core.dispatch_components import AbstractExceptionHandler, AbstractRequestHandler
from ask_sdk_core.skill_builder import SkillBuilder
from ask_sdk_core.utils import get_intent_name, get_slot_value, is_intent_name, is_request_type

API_URL = "https://openrouter.ai/api/v1/chat/completions"
# Über die Umgebungsvariable OPENROUTER_MODEL austauschbar.
DEFAULT_MODEL = "anthropic/claude-haiku-5.5"

SYSTEM = (
    "Du antwortest über einen Alexa-Lautsprecher. Antworte auf Deutsch in höchstens "
    "drei kurzen, gut sprechbaren Sätzen. Kein Markdown, keine Listen, keine Links, "
    "keine Emojis. Die Frage stammt aus Spracherkennung und kann Hörfehler enthalten. "
    "Du hast keinen Zugriff auf Internet, Uhrzeit oder aktuelle Daten; sag das, wenn "
    "danach gefragt wird."
)

# Alexa schneidet das Wort vor dem Slot ab. Darum hat jedes Fragewort einen
# eigenen Intent und wird hier wieder vorangestellt.
PREFIXES = {
    "WasIntent": "Was",
    "WieIntent": "Wie",
    "WerIntent": "Wer",
    "WoIntent": "Wo",
    "WannIntent": "Wann",
    "WarumIntent": "Warum",
    "WelcheIntent": "Welche",
    "WelcherIntent": "Welcher",
    "WelchesIntent": "Welches",
    "ObIntent": "Sag mir, ob",
    "ErklaerIntent": "Erkläre",
    "FrageIntent": "",
}

# So viele Nachrichten (Frage und Antwort) bleiben als Gesprächsverlauf erhalten.
MAX_HISTORY = 6

logger = logging.getLogger()
logger.setLevel(logging.INFO)

class LLMError(Exception):
    def __init__(self, status, message):
        super().__init__(f"OpenRouter {status}: {message}")
        self.status = status


def complete(messages):
    """Schickt die Anfrage an OpenRouter und gibt die erste Antwortoption zurück."""
    model = os.environ.get("OPENROUTER_MODEL") or DEFAULT_MODEL
    body = {"model": model, "max_tokens": 600, "messages": messages}
    if model.startswith("anthropic/"):
        # Ohne Nachdenken antwortet Claude schneller. Andere Modelle erlauben das nicht immer.
        body["reasoning"] = {"effort": "none"}
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
            "Content-Type": "application/json",
        },
    )
    try:
        # Alexa bricht nach etwa 8 Sekunden ab: kurzes Zeitlimit, keine Wiederholung.
        with urllib.request.urlopen(request, timeout=6) as response:
            data = json.load(response)
    except urllib.error.HTTPError as e:
        raise LLMError(e.code, e.read().decode("utf-8", "replace")[:500]) from e
    except urllib.error.URLError as e:
        if isinstance(e.reason, TimeoutError):
            raise TimeoutError from e
        raise
    # OpenRouter meldet manche Fehler auch mit Status 200.
    if "error" in data:
        raise LLMError(data["error"].get("code"), data["error"].get("message"))
    return data["choices"][0]


def ask_llm(question, history):
    """Gibt (Antworttext, neuer Verlauf) zurück."""
    messages = history + [{"role": "user", "content": question}]
    choice = complete([{"role": "system", "content": SYSTEM}] + messages)
    if choice.get("finish_reason") == "content_filter":
        return "Dabei kann ich leider nicht helfen.", history

    text = re.sub(r"[*_#`]", "", choice["message"].get("content") or "").strip()
    if not text:
        return "Darauf habe ich keine Antwort bekommen.", history

    new_history = messages + [{"role": "assistant", "content": text}]
    return text, new_history[-MAX_HISTORY:]


def reply(handler_input, text, reprompt="Noch eine Frage?"):
    builder = handler_input.response_builder.speak(escape(text))
    if reprompt:
        return builder.ask(reprompt).response
    return builder.set_should_end_session(True).response


class LaunchHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_request_type("LaunchRequest")(handler_input)

    def handle(self, handler_input):
        return reply(handler_input, "Claudia hört zu. Was möchtest du wissen?", "Was möchtest du wissen?")


class QuestionHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return (
            is_request_type("IntentRequest")(handler_input)
            and get_intent_name(handler_input) in PREFIXES
        )

    def handle(self, handler_input):
        rest = get_slot_value(handler_input, "frage")
        if not rest:
            return reply(handler_input, "Das habe ich nicht verstanden. Stell deine Frage noch einmal.")

        question = f"{PREFIXES[get_intent_name(handler_input)]} {rest}".strip()
        session = handler_input.attributes_manager.session_attributes
        text, session["history"] = ask_llm(question, session.get("history", []))
        return reply(handler_input, text)


class HelpHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_intent_name("AMAZON.HelpIntent")(handler_input)

    def handle(self, handler_input):
        return reply(handler_input, "Frag zum Beispiel: Warum ist der Himmel blau?")


class FallbackHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_intent_name("AMAZON.FallbackIntent")(handler_input)

    def handle(self, handler_input):
        return reply(
            handler_input,
            "Beginne deine Frage bitte mit einem Fragewort, oder sag: Frage, und dann dein Anliegen.",
        )


class StopHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return any(
            is_intent_name(name)(handler_input)
            for name in ("AMAZON.StopIntent", "AMAZON.CancelIntent", "AMAZON.NavigateHomeIntent")
        )

    def handle(self, handler_input):
        return reply(handler_input, "Bis bald.", reprompt=None)


class SessionEndedHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_request_type("SessionEndedRequest")(handler_input)

    def handle(self, handler_input):
        return handler_input.response_builder.response


class ErrorHandler(AbstractExceptionHandler):
    def can_handle(self, handler_input, exception):
        return True

    def handle(self, handler_input, exception):
        logger.error("Fehler im Skill", exc_info=exception)
        status = getattr(exception, "status", None)
        if isinstance(exception, TimeoutError):
            text = "Die Antwort hat zu lange gedauert. Versuch es noch einmal."
        elif status == 401:
            text = "Der A P I Schlüssel ist ungültig."
        elif status == 402:
            text = "Dein Open Router Guthaben ist aufgebraucht."
        elif status == 429:
            text = "Gerade sind zu viele Anfragen unterwegs. Warte kurz."
        else:
            text = "Da ist etwas schiefgegangen."
        return reply(handler_input, text)


sb = SkillBuilder()
for handler in (
    LaunchHandler(),
    QuestionHandler(),
    HelpHandler(),
    FallbackHandler(),
    StopHandler(),
    SessionEndedHandler(),
):
    sb.add_request_handler(handler)
sb.add_exception_handler(ErrorHandler())

lambda_handler = sb.lambda_handler()
