"""Tests for intent classification."""

import pytest
from app.intent_classifier import (
    Intent,
    classify_with_keywords,
    ClassificationResult,
)


class TestKeywordClassification:
    """Tests for keyword-based intent classification."""

    def test_password_reset_intent(self):
        """Test classification of password reset queries."""
        queries = [
            "I forgot my password",
            "Can you reset my password?",
            "I can't log in to my account",
            "My credentials are not working",
            "I'm locked out of my account",
        ]

        for query in queries:
            result = classify_with_keywords(query)
            assert result.intent == Intent.PASSWORD_RESET, f"Failed for: {query}"
            assert result.confidence > 0

    def test_software_request_intent(self):
        """Test classification of software request queries."""
        queries = [
            "I need to install Visual Studio Code",
            "Can I get a license for JetBrains?",
            "I want to download the Docker application",
            "Please install Postman on my machine",
            "I need the PyCharm IDE",
        ]

        for query in queries:
            result = classify_with_keywords(query)
            assert result.intent == Intent.SOFTWARE_REQUEST, f"Failed for: {query}"
            assert result.confidence > 0

    def test_hr_leave_query_intent(self):
        """Test classification of HR leave queries."""
        queries = [
            "How many vacation days do I have left?",
            "I want to request time off",
            "What's my leave balance?",
            "Can I take sick leave tomorrow?",
            "I need to check my PTO",
        ]

        for query in queries:
            result = classify_with_keywords(query)
            assert result.intent == Intent.HR_LEAVE_QUERY, f"Failed for: {query}"
            assert result.confidence > 0

    def test_general_help_fallback(self):
        """Test that unrecognized queries fall back to general help."""
        queries = [
            "What's the weather like?",
            "Tell me a joke",
            "Random unrelated query",
        ]

        for query in queries:
            result = classify_with_keywords(query)
            assert result.intent == Intent.GENERAL_HELP, f"Failed for: {query}"

    def test_classification_result_structure(self):
        """Test that classification returns proper structure."""
        result = classify_with_keywords("reset my password")

        assert isinstance(result, ClassificationResult)
        assert isinstance(result.intent, Intent)
        assert isinstance(result.confidence, float)
        assert 0 <= result.confidence <= 1
        assert isinstance(result.reasoning, str)

    def test_mixed_intent_keywords(self):
        """Test queries with mixed keywords prioritize correctly."""
        # Password-heavy query
        result = classify_with_keywords("forgot password can't login locked")
        assert result.intent == Intent.PASSWORD_RESET

        # Leave-heavy query
        result = classify_with_keywords("vacation days time off leave balance")
        assert result.intent == Intent.HR_LEAVE_QUERY


class TestIntentEnum:
    """Tests for Intent enum."""

    def test_intent_values(self):
        """Test that all expected intents exist."""
        assert Intent.PASSWORD_RESET.value == "password_reset"
        assert Intent.SOFTWARE_REQUEST.value == "software_request"
        assert Intent.HR_LEAVE_QUERY.value == "hr_leave_query"
        assert Intent.GENERAL_HELP.value == "general_help"

    def test_intent_count(self):
        """Test that we have exactly 4 intents."""
        assert len(Intent) == 4
