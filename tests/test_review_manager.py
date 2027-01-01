import json
import os
import unittest
from unittest.mock import patch

import httpx

from core.llm_agent import review_file_content
from core.review_manager import MergeRequest, process_merge_request


class ReviewTest(unittest.TestCase):
    def setUp(self):
        self.requests = []
        self.answer = {"choices": [{"message": {
            "role": "assistant", "content": "ligne: 2 | commentaire: Nom peu clair"
        }}]}
        self.status = 200
        env = patch.dict(os.environ, {
            "OPENAI_API_KEY": "test-a",
            "OPENAI_PROJECT_ID": "test-project",
            "OPENAI_ORG_ID": "test-org",
            "MISTRAL_API_KEY": "test-b",
            "DEFTROUTER_API_KEY": "test-c",
        }, clear=True)
        env.start()
        self.addCleanup(env.stop)

        def respond(request):
            self.requests.append(request)
            return httpx.Response(self.status, json=self.answer,
                                  headers={"Location": "https://example.org/other"})

        transport = patch.object(httpx.HTTPTransport, "handle_request", side_effect=respond)
        transport.start()
        self.addCleanup(transport.stop)

    def test_destination_modele_et_identifiants(self):
        routes = [
            ({}, "https://api.openai.com", "gpt-4", "test-a"),
            ({"LLM_PROVIDER": "mistral", "LLM_MODEL": "mistral-small-latest"},
             "https://api.mistral.ai", "mistral-small-latest", "test-b"),
            ({"LLM_PROVIDER": "ollama", "LLM_MODEL": "llama3.2"},
             "http://127.0.0.1:11434", "llama3.2", None),
            ({"LLM_PROVIDER": "deftrouter", "LLM_MODEL": "openai-gpt-5-4-mini"},
             "https://api.deftrouter.com", "openai-gpt-5-4-mini", "test-c"),
        ]
        content = "  # Français 日本語 🌍\n" * 128
        for settings, host, model, key in routes:
            with self.subTest(host=host), patch.dict(os.environ, settings):
                self.requests.clear()
                self.assertEqual(review_file_content("exemple.py", content), {2: "Nom peu clair"})
                self.assertEqual(len(self.requests), 1)
                request = self.requests[0]
                self.assertEqual(str(request.url), host + "/v1/chat/completions")
                self.assertEqual(request.headers.get("Authorization"), "Bearer " + key if key else None)
                if settings:
                    self.assertNotIn("OpenAI-Project", request.headers)
                    self.assertNotIn("OpenAI-Organization", request.headers)
                payload = json.loads(request.content)
                self.assertEqual(payload["model"], model)
                self.assertIn(content, payload["messages"][1]["content"])

    def test_configuration_incomplete_sans_repli(self):
        for settings in [
            {"OPENAI_BASE_URL": "https://example.org/v1"},
            {"LLM_PROVIDER": "inconnu", "LLM_MODEL": "test"},
            {"LLM_PROVIDER": "ollama"},
            {"LLM_PROVIDER": "mistral", "LLM_MODEL": "test", "MISTRAL_API_KEY": ""},
        ]:
            with self.subTest(settings=settings), patch.dict(os.environ, settings):
                with self.assertLogs(level="ERROR"):
                    self.assertEqual(review_file_content("a.py", "x = 1"), {})
        self.assertEqual(self.requests, [])

    def test_pas_de_renvoi_ni_de_contenu_dans_les_journaux(self):
        self.answer = {"error": {"message": "extrait confidentiel"}}
        for provider in ("openai", "mistral", "ollama", "deftrouter"):
            os.environ.update(LLM_PROVIDER=provider, LLM_MODEL="test")
            for self.status in (307, 503):
                self.requests.clear()
                with self.assertLogs(level="ERROR") as logs:
                    self.assertEqual(review_file_content("a.py", "extrait confidentiel"), {})
                self.assertEqual(len(self.requests), 1)
                self.assertNotIn("extrait confidentiel", str(logs.output))

    def test_modele_et_destination_par_defaut_apres_retrait(self):
        with patch.dict(os.environ, {"LLM_PROVIDER": "deftrouter", "LLM_MODEL": "autre-modele"}):
            review_file_content("a.py", "x = 1")
        review_file_content("a.py", "x = 1")
        self.assertEqual(
            [(r.url.host, json.loads(r.content)["model"]) for r in self.requests],
            [("api.deftrouter.com", "autre-modele"), ("api.openai.com", "gpt-4")],
        )

    def test_aucun_commentaire_invente_si_reponse_incomplete(self):
        self.answer = {"choices": []}
        with self.assertLogs(level="ERROR"):
            self.assertEqual(review_file_content("a.py", "x = 1"), {})

    @patch("core.review_manager.post_diff_comment")
    @patch("core.review_manager.get_file_content", return_value="def nom():\n    x = 1")
    @patch("core.review_manager.get_changed_files", return_value=[{"new_path": "a.py"}])
    def test_commentaire_sur_la_bonne_ligne(self, changes, content, comment):
        mr = MergeRequest(1, "branche", "base", "start", "head")
        process_merge_request(mr)
        comment.assert_called_once_with(mr, "a.py", 2, "Nom peu clair")
