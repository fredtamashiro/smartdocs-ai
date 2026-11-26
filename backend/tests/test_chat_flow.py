"""Characterization tests for chat decisions without database or model calls."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi import HTTPException

from app.api.routes import chat
from app.schemas.chat import ChatRequest


class ChatFlowTests(unittest.TestCase):
    def setUp(self):
        self.request = SimpleNamespace(client=SimpleNamespace(host="test-ip"))
        self.payload = ChatRequest(
            document_id="00000000-0000-0000-0000-000000000001",
            question="  Como funciona?  ",
        )
        self.settings = SimpleNamespace(
            chat_answer_cache_enabled=False,
            chat_answer_cache_semantic_enabled=False,
            openai_chat_model="test-model",
        )

    def test_rate_limit_blocks_before_question_guard_and_records_reason(self):
        rate_limit = {
            "allowed": False, "reason": "ip_daily_limit_exceeded",
            "ip_count": 31, "ip_limit": 30, "global_count": 31, "global_limit": 300,
        }
        usage_log = Mock()
        guard = Mock()
        with patch.object(chat, "get_settings", return_value=self.settings), patch.object(
            chat, "check_chat_rate_limit", return_value=rate_limit
        ), patch.object(chat, "validate_question_safety", guard), patch.object(
            chat, "create_usage_log", usage_log
        ):
            with self.assertRaises(HTTPException) as raised:
                chat._ask_question_impl(self.request, self.payload)

        self.assertEqual(raised.exception.status_code, 429)
        self.assertEqual(raised.exception.detail["reason"], "ip_daily_limit_exceeded")
        guard.assert_not_called()
        self.assertEqual(usage_log.call_args.kwargs["event_type"], chat.EVENT_RATE_LIMIT_BLOCKED)
        self.assertEqual(usage_log.call_args.kwargs["metadata"]["question_length"],
                         len(self.payload.question.strip()))

    def test_rejected_question_is_logged_without_text_and_never_reaches_cache(self):
        self.settings.chat_answer_cache_enabled = True
        usage_log = Mock()
        cache = Mock()
        with patch.object(chat, "get_settings", return_value=self.settings), patch.object(
            chat, "check_chat_rate_limit", return_value={"allowed": True}
        ), patch.object(chat, "validate_question_safety", return_value={
            "allowed": False, "reason": "email_detected", "message": "blocked",
        }), patch.object(chat, "create_usage_log", usage_log), patch.object(
            chat, "find_exact_cached_answer", cache
        ):
            with self.assertRaises(HTTPException) as raised:
                chat._ask_question_impl(self.request, self.payload)

        self.assertEqual(raised.exception.status_code, 400)
        self.assertEqual(raised.exception.detail["reason"], "email_detected")
        cache.assert_not_called()
        metadata = usage_log.call_args.kwargs["metadata"]
        self.assertEqual(usage_log.call_args.kwargs["event_type"], chat.EVENT_CHAT_QUESTION_BLOCKED)
        self.assertEqual(metadata["reason"], "email_detected")
        self.assertNotIn("question", metadata)

    def test_enriched_search_falls_back_to_original_and_combines_timings(self):
        document = {
            "collection_name": "original", "enriched_collection_name": "enriched",
            "retrieval_mode": "enriched", "theme_id": "generic_pdf",
        }
        theme = {"theme_id": "generic_pdf", "name": "Generic"}
        graph = Mock(side_effect=[
            {"sources": [], "timings": {"retrieval_ms": 3, "answer_generation_ms": 5}},
            {"question": "Como funciona?", "answer": "Resposta", "sources": [{"page": 1}],
             "timings": {"retrieval_ms": 7, "answer_generation_ms": 2}},
        ])
        usage_log = Mock()
        with patch.object(chat, "get_settings", return_value=self.settings), patch.object(
            chat, "check_chat_rate_limit", return_value={"allowed": True}
        ), patch.object(chat, "validate_question_safety", return_value={
            "allowed": True, "sanitized_question": "Como funciona?",
        }), patch.object(
            chat, "find_registered_document_by_id", return_value=document
        ), patch.object(
            chat, "get_theme_or_default", return_value=theme
        ), patch.object(chat, "format_theme_rules", return_value=""), patch.object(
            chat, "extract_document_search_terms", return_value=[]
        ), patch.object(chat, "answer_question_with_manual_graph", graph), patch.object(
            chat, "create_usage_log", usage_log
        ):
            response = chat._ask_question_impl(self.request, self.payload)

        self.assertEqual(response.answer, "Resposta")
        self.assertEqual([call.kwargs["collection_name"] for call in graph.call_args_list],
                         ["enriched", "original"])
        timings = usage_log.call_args.kwargs["metadata"]["timings"]
        self.assertEqual(timings["retrieval_ms"], 10)
        self.assertEqual(timings["answer_generation_ms"], 7)

    def test_semantic_cache_hit_reuses_embedding_without_graph(self):
        self.settings.chat_answer_cache_enabled = True
        self.settings.chat_answer_cache_semantic_enabled = True
        self.settings.chat_answer_cache_similarity_threshold = 0.06
        cached = {"id": "cache-1", "question": "Outra pergunta?", "answer": "Resposta",
                  "sources": [{"page": 2}], "distance": 0.03}
        embedding = Mock(return_value=[0.1])
        semantic_cache = Mock(return_value=cached)
        graph = Mock()
        usage_log = Mock()
        with patch.object(chat, "get_settings", return_value=self.settings), patch.object(
            chat, "check_chat_rate_limit", return_value={"allowed": True}
        ), patch.object(chat, "validate_question_safety", return_value={
            "allowed": True, "sanitized_question": "Como funciona?",
        }), patch.object(chat, "find_exact_cached_answer", return_value=None), patch.object(
            chat, "get_question_embedding", embedding
        ), patch.object(chat, "find_semantic_cached_answer", semantic_cache), patch.object(
            chat, "mark_cache_hit"
        ) as mark_hit, patch.object(chat, "answer_question_with_manual_graph", graph), patch.object(
            chat, "create_usage_log", usage_log
        ):
            response = chat._ask_question_impl(self.request, self.payload)

        self.assertEqual(response.answer, "Resposta")
        self.assertEqual(response.sources, [{"page": 2}])
        embedding.assert_called_once_with("Como funciona?")
        self.assertEqual(semantic_cache.call_args.kwargs["threshold"], 0.06)
        mark_hit.assert_called_once_with("cache-1")
        graph.assert_not_called()
        metadata = usage_log.call_args.kwargs["metadata"]["cache"]
        self.assertEqual((metadata["type"], metadata["distance"]), ("semantic", 0.03))


if __name__ == "__main__":
    unittest.main()
