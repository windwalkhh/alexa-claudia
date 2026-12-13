"""Tests mit Attrappen für OpenRouter und ask_sdk, ohne Netz und ohne Pakete."""
import io
import json
import sys
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace as NS
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parent.parent


def stub(name, **attrs):
    module = ModuleType(name)
    module.__dict__.update(attrs)
    sys.modules[name] = module


stub("ask_sdk_core")
stub("ask_sdk_core.dispatch_components", AbstractExceptionHandler=object, AbstractRequestHandler=object)
stub("ask_sdk_core.skill_builder", SkillBuilder=MagicMock())
stub("ask_sdk_core.utils", get_intent_name=lambda h: h.intent, get_slot_value=lambda h, s: h.slot,
     is_intent_name=lambda n: lambda h: h.intent == n, is_request_type=lambda t: lambda h: True)

sys.path.insert(0, str(ROOT / "lambda"))
import lambda_function as skill  # noqa: E402


def answer(text, finish_reason="stop"):
    return {"finish_reason": finish_reason, "message": {"content": text}}


class SkillTest(unittest.TestCase):
    def setUp(self):
        self.complete = MagicMock(return_value=answer("**Weil** A & B."))
        patcher = patch.object(skill, "complete", self.complete)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_model_matches_code(self):
        model = json.loads((ROOT / "skill/de-DE.json").read_text(encoding="utf-8"))
        names = {i["name"] for i in model["interactionModel"]["languageModel"]["intents"]}
        self.assertEqual(set(skill.PREFIXES), {n for n in names if not n.startswith("AMAZON.")})

    def test_question_word_is_restored_and_answer_is_speakable(self):
        h = MagicMock(intent="WarumIntent", slot="ist der Himmel blau")
        h.attributes_manager.session_attributes = {}
        skill.QuestionHandler().handle(h)
        self.assertEqual(self.complete.call_args.args[0][-1]["content"], "Warum ist der Himmel blau")
        h.response_builder.speak.assert_called_with("Weil A &amp; B.")

    def test_history_is_capped_and_starts_with_user(self):
        history = []
        for i in range(10):
            _, history = skill.ask_llm(f"Frage {i}", history)
        self.assertEqual(len(history), skill.MAX_HISTORY)
        self.assertEqual(history[0]["role"], "user")

    def test_refusal_keeps_history(self):
        self.complete.return_value = answer(None, "content_filter")
        text, history = skill.ask_llm("x", [])
        self.assertIn("nicht helfen", text)
        self.assertEqual(history, [])

class RequestTest(unittest.TestCase):
    def call(self, payload, env):
        response = io.BytesIO(json.dumps(payload).encode())
        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "test", **env}, clear=True), \
                patch("urllib.request.urlopen", return_value=response) as urlopen:
            result = skill.complete([{"role": "user", "content": "x"}])
        return result, json.loads(urlopen.call_args.args[0].data)

    def test_request_body(self):
        result, body = self.call({"choices": [answer("ok")]}, {})
        self.assertEqual(result["message"]["content"], "ok")
        self.assertEqual(body["model"], "anthropic/claude-haiku-5.5")
        self.assertEqual(body["reasoning"], {"effort": "none"})
        _, body = self.call({"choices": [answer("ok")]}, {"OPENROUTER_MODEL": "other/model"})
        self.assertNotIn("reasoning", body)

    def test_error_in_200_response(self):
        with self.assertRaises(skill.LLMError) as caught:
            self.call({"error": {"code": 402, "message": "no credit"}}, {})
        self.assertEqual(caught.exception.status, 402)


if __name__ == "__main__":
    unittest.main()
